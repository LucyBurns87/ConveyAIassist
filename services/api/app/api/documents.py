"""Original-file download and the source viewer that citations link to."""
import re
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from markupsafe import Markup, escape

from app.api.deps import current_user, own_doc, render
from app.core import config, db

router = APIRouter()


@router.get("/documents/{did}/file")
def doc_file(did: int, user=Depends(current_user)):
    with db.conn() as c:
        d = own_doc(c, did, user)
    mt = "application/pdf" if d["kind"] == "pdf" else "application/octet-stream"
    return FileResponse(config.UPLOADS / d["stored_name"], media_type=mt,
                        headers={"Content-Disposition": f'inline; filename="{uuid.uuid4().hex}.{d["kind"]}"'})


def _highlight(text: str, quote: str | None):
    """Wrap the cited quote in <mark>; everything else is HTML-escaped (XSS-safe)."""
    if quote:
        words = [re.escape(w) for w in quote.split()]
        m = re.search(r"\s+".join(words), text, re.I) if words else None
        if m:
            return Markup(escape(text[:m.start()])) + Markup("<mark>") + escape(text[m.start():m.end()]) + \
                Markup("</mark>") + escape(text[m.end():])
    return escape(text)


@router.get("/documents/{did}/view")
def doc_view(did: int, request: Request, seg: int | None = None, user=Depends(current_user)):
    """Show extracted text by page/clause, highlighting the cited segment; PDFs also embed the original."""
    with db.conn() as c:
        d = own_doc(c, did, user)
        segs = c.execute("SELECT * FROM segments WHERE document_id=? ORDER BY idx", (did,)).fetchall()
        quote = None
        if seg:
            q = c.execute("SELECT quote FROM citations WHERE segment_id=? ORDER BY verified DESC LIMIT 1", (seg,)).fetchone()
            quote = q["quote"] if q else None
    target = next((s for s in segs if s["id"] == seg), None)
    rows = [{"s": s, "html": _highlight(s["text"], quote if s["id"] == seg else None)} for s in segs]
    return render(request, "document.html", d=d, rows=rows, seg=seg, target=target)
