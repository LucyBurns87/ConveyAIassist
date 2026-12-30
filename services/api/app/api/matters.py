"""Matter management, uploads, analysis trigger, enquiry editing and report export."""
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Request, UploadFile
from fastapi.responses import RedirectResponse, Response

from app.api.deps import csrf_check, current_user, own_matter, render
from app.core import config, db
from app.services import ai, ingest, report
from app.workers.analysis import run_matter_analysis

router = APIRouter()


@router.get("/")
def home(request: Request):
    return render(request, "home.html", allow=config.ALLOW_REGISTRATION)


@router.get("/matters")
def matters(request: Request, user=Depends(current_user)):
    with db.conn() as c:
        rows = c.execute("SELECT * FROM matters WHERE owner_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    return render(request, "matters.html", matters=rows)


@router.post("/matters")
def create_matter(reference: str = Form(...), address: str = Form(...), client: str = Form(...),
                  side: str = Form("buyer"), user=Depends(csrf_check)):
    side = side if side in ("buyer", "seller") else "buyer"
    with db.conn() as c:
        mid = c.execute("INSERT INTO matters(owner_id,reference,address,client,side) VALUES(?,?,?,?,?)",
                        (user["id"], reference[:100], address[:300], client[:150], side)).lastrowid
    return RedirectResponse(f"/matters/{mid}", 303)


@router.get("/matters/{mid}")
def matter(mid: int, request: Request, user=Depends(current_user)):
    with db.conn() as c:
        m = own_matter(c, mid, user)
        docs = c.execute("SELECT * FROM documents WHERE matter_id=? ORDER BY id", (mid,)).fetchall()
        finds = c.execute("SELECT * FROM findings WHERE matter_id=? ORDER BY CASE severity WHEN 'high' THEN 0 "
                          "WHEN 'medium' THEN 1 ELSE 2 END, id", (mid,)).fetchall()
        # Citations carry the document/page/clause needed to link back to the source
        cites = {f["id"]: c.execute(
            "SELECT ci.*, s.page, s.clause, s.idx, d.filename, d.id AS doc_id FROM citations ci JOIN segments s "
            "ON s.id=ci.segment_id JOIN documents d ON d.id=s.document_id WHERE ci.finding_id=?", (f["id"],)).fetchall()
            for f in finds}
        enq = c.execute("SELECT * FROM enquiries WHERE matter_id=? ORDER BY id", (mid,)).fetchall()
    return render(request, "matter.html", m=m, docs=docs, finds=finds, cites=cites, enq=enq, ai_on=ai.enabled())


@router.post("/matters/{mid}/upload")
async def upload(mid: int, files: list[UploadFile], user=Depends(csrf_check)):
    with db.conn() as c:
        own_matter(c, mid, user)
    for f in files:
        if not f.filename:
            continue
        data = await f.read(config.MAX_UPLOAD + 1)
        if len(data) > config.MAX_UPLOAD or not data:
            continue  # oversize or empty files are skipped
        stored = uuid.uuid4().hex  # random on-disk name; the client filename is never used for paths
        path = config.UPLOADS / stored
        path.write_bytes(data)
        kind = ingest.sniff(path)
        if kind is None or (kind == "docx" and not f.filename.lower().endswith(".docx")):
            path.unlink()
            continue
        try:
            segs = ingest.parse(path, kind)
        except Exception:
            segs = []
        with db.conn() as c:
            did = c.execute("INSERT INTO documents(matter_id,filename,stored_name,kind,status,note) VALUES(?,?,?,?,?,?)",
                            (mid, Path(f.filename).name[:200], stored, kind, "uploaded" if segs else "error",
                             None if segs else "No extractable text (scanned PDF? OCR required).")).lastrowid
            c.executemany("INSERT INTO segments(document_id,idx,page,clause,text) VALUES(?,?,?,?,?)",
                          [(did, i, p, cl, t) for i, (p, cl, t) in enumerate(segs)])
    return RedirectResponse(f"/matters/{mid}", 303)


@router.post("/matters/{mid}/analyse")
def analyse(mid: int, bg: BackgroundTasks, user=Depends(csrf_check)):
    with db.conn() as c:
        own_matter(c, mid, user)
        c.execute("UPDATE matters SET review_status='processing' WHERE id=?", (mid,))
    bg.add_task(run_matter_analysis, mid)
    return RedirectResponse(f"/matters/{mid}", 303)


@router.post("/matters/{mid}/enquiries/{eid}")
def update_enquiry(mid: int, eid: int, text: str = Form(...), status: str = Form("draft"), user=Depends(csrf_check)):
    status = status if status in ("draft", "approved", "rejected") else "draft"
    with db.conn() as c:
        own_matter(c, mid, user)
        c.execute("UPDATE enquiries SET text=?, status=? WHERE id=? AND matter_id=?", (text[:3000], status, eid, mid))
    return RedirectResponse(f"/matters/{mid}#enquiries", 303)


@router.get("/matters/{mid}/report.docx")
def export(mid: int, request: Request, user=Depends(current_user)):
    with db.conn() as c:
        m = own_matter(c, mid, user)
    data = report.build(mid, str(request.base_url).rstrip("/"))
    name = re.sub(r"[^\w.-]+", "_", m["reference"]) or "report"
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="review_{name}.docx"'})
