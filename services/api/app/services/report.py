"""DOCX export of the review report with source references."""
import io

import docx
from docx.shared import Pt, RGBColor

from app.core.db import conn

DISCLAIMER = ("AI-assisted review to support, not replace, the conveyancer's professional judgment. "
              "Every finding must be verified against the cited source before reliance.")


def _loc(s):
    """Human-readable locator: page and clause, falling back to segment number."""
    parts = []
    if s["page"]:
        parts.append(f"p.{s['page']}")
    if s["clause"]:
        parts.append(f"cl. {s['clause']}")
    return ", ".join(parts) or f"segment {s['idx'] + 1}"


def build(matter_id: int, base_url: str) -> bytes:
    with conn() as c:
        m = c.execute("SELECT * FROM matters WHERE id=?", (matter_id,)).fetchone()
        docs = c.execute("SELECT * FROM documents WHERE matter_id=?", (matter_id,)).fetchall()
        finds = c.execute(
            "SELECT * FROM findings WHERE matter_id=? ORDER BY CASE severity WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, id",
            (matter_id,)).fetchall()
        cites = {}
        for f in finds:
            cites[f["id"]] = c.execute(
                "SELECT ci.*, s.page, s.clause, s.idx, d.filename, d.id AS doc_id FROM citations ci "
                "JOIN segments s ON s.id=ci.segment_id JOIN documents d ON d.id=s.document_id WHERE ci.finding_id=?",
                (f["id"],)).fetchall()
        enq = c.execute("SELECT * FROM enquiries WHERE matter_id=? AND status!='rejected' ORDER BY id", (matter_id,)).fetchall()

    d = docx.Document()
    d.add_heading("Conveyancing Review Report", 0)
    d.add_paragraph(f"Matter: {m['reference']}\nProperty: {m['address']}\nClient: {m['client']} ({m['side']})")
    p = d.add_paragraph(DISCLAIMER)
    p.runs[0].italic = True

    d.add_heading("Documents reviewed", 1)
    for x in docs:
        d.add_paragraph(f"{x['filename']} - {x['doc_type'] or 'unclassified'}", style="List Bullet")

    for cat, title in (("risk", "Title and contract risks"), ("discrepancy", "Cross-document discrepancies")):
        d.add_heading(title, 1)
        items = [f for f in finds if f["category"] == cat]
        if not items:
            d.add_paragraph("None identified.")
        for f in items:
            h = d.add_paragraph()
            r = h.add_run(f"[{f['severity'].upper()}] {f['title']}")
            r.bold = True
            if f["severity"] == "high":
                r.font.color.rgb = RGBColor(0xB0, 0x00, 0x20)
            if f["detail"]:
                d.add_paragraph(f["detail"])
            if f["recommendation"]:
                d.add_paragraph(f"Recommendation: {f['recommendation']}")
            for ci in cites[f["id"]]:
                # Source reference: file, page/clause, quote, and a link back to the in-app viewer
                para = d.add_paragraph(style="List Bullet")
                run = para.add_run(f"{ci['filename']}, {_loc(ci)}")
                run.bold = True
                para.add_run(f' - "{ci["quote"]}"')
                para.add_run(f"  [{base_url}/documents/{ci['doc_id']}/view?seg={ci['segment_id']}]").font.size = Pt(8)
                if not ci["verified"]:
                    para.add_run("  (QUOTE NOT VERIFIED - check source)").bold = True

    d.add_heading("Draft additional enquiries", 1)
    for i, e in enumerate(enq, 1):
        d.add_paragraph(f"{i}. {e['text']}")
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()
