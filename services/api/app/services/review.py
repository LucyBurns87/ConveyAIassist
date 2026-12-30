"""Review pipeline: classify/extract -> risk + discrepancy review -> enquiries, with citation verification."""
import json
import re

from app.core.db import conn
from app.schemas.review import ReviewResult
from app.services import ai
from app.services.rules import RULES, TYPE_KEYWORDS


def _norm(s: str) -> str:
    """Normalise for quote matching: case, punctuation and whitespace insensitive."""
    return re.sub(r"\W+", " ", (s or "").lower()).strip()


def _segments(c, doc_id):
    return c.execute("SELECT * FROM segments WHERE document_id=? ORDER BY idx", (doc_id,)).fetchall()


def analyse_document(doc_id: int):
    """Classify one document and extract key fields (AI, or keyword rules in demo mode)."""
    with conn() as c:
        doc = c.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        segs = [dict(s) for s in _segments(c, doc_id)]
        if not segs:
            c.execute("UPDATE documents SET status='error', note=? WHERE id=?",
                      ("No extractable text (scanned PDF? OCR required).", doc_id))
            return
        by_id = {s["id"]: s for s in segs}
        if ai.enabled():
            r = ai.call_json(ai.classify_prompt(doc["filename"], segs), 3000)
            fields = r.get("fields", {})
            sources = {}
            for k, v in (r.get("field_sources") or {}).items():
                s = by_id.get(v.get("segment_id"))  # ignore ids the model invented
                if s:
                    sources[k] = {"segment_id": s["id"], "quote": v.get("quote", ""),
                                  "verified": _norm(v.get("quote", "")) in _norm(s["text"])}
            fields["_sources"] = sources
            dtype, conf = r.get("doc_type", "Other"), float(r.get("confidence", 0))
            if dtype not in ai.DOC_TYPES:
                dtype = "Other"
        else:
            blob = " ".join(s["text"] for s in segs[:60]).lower()
            dtype, conf = "Other", 0.3
            for t, rx in TYPE_KEYWORDS:
                if re.search(rx, blob):
                    dtype, conf = t, 0.6
                    break
            m = re.search(r"title number[:\s]+([A-Z]{0,3}\d{3,8})", blob, re.I)
            fields = {"title_number": m.group(1).upper() if m else None}
        c.execute("UPDATE documents SET doc_type=?, doc_conf=?, fields=?, status='classified', note=NULL WHERE id=?",
                  (dtype, conf, json.dumps(fields), doc_id))


def _add_finding(c, matter_id, f, valid_ids, seg_text):
    """Store a finding and its citations; a citation is 'verified' only if its quote is in the segment."""
    cur = c.execute(
        "INSERT INTO findings(matter_id,category,severity,title,detail,recommendation) VALUES(?,?,?,?,?,?)",
        (matter_id, f.get("category") if f.get("category") in ("risk", "discrepancy") else "risk",
         f.get("severity") if f.get("severity") in ("high", "medium", "low") else "medium",
         str(f.get("title", ""))[:300], str(f.get("detail", ""))[:3000], str(f.get("recommendation", ""))[:2000]))
    fid = cur.lastrowid
    for ct in f.get("citations", []):
        sid = ct.get("segment_id")
        if sid in valid_ids:  # drop citations pointing outside this matter
            q = str(ct.get("quote", ""))[:400]
            ok = int(bool(q) and _norm(q) in _norm(seg_text[sid]))
            c.execute("INSERT INTO citations(finding_id,segment_id,quote,verified) VALUES(?,?,?,?)", (fid, sid, q, ok))
    return fid


def _rule_review(c, matter_id, docs, all_segs, seg_text):
    """Demo-mode review: keyword rules plus a title-number consistency check."""
    ids = set(seg_text)
    for rx, sev, title, rec, enq in RULES:
        hits = [s for s in all_segs if re.search(rx, s["text"], re.I)][:4]
        if not hits:
            continue
        cits = []
        for s in hits:
            m = re.search(rx, s["text"], re.I)
            a = max(0, m.start() - 40)
            cits.append({"segment_id": s["id"], "quote": s["text"][a:m.end() + 80]})
        fid = _add_finding(c, matter_id, {"category": "risk", "severity": sev, "title": title,
                           "detail": "Keyword match (demo mode, no AI configured); verify against source.",
                           "recommendation": rec, "citations": cits}, ids, seg_text)
        c.execute("INSERT INTO enquiries(matter_id,finding_id,text) VALUES(?,?,?)", (matter_id, fid, enq))
    nums = {}
    for d in docs:
        tn = (json.loads(d["fields"] or "{}")).get("title_number")
        if tn:
            nums[d["filename"]] = tn
    if len(set(nums.values())) > 1:
        fid = _add_finding(c, matter_id, {"category": "discrepancy", "severity": "high",
                           "title": "Title number differs between documents",
                           "detail": "; ".join(f"{k}: {v}" for k, v in nums.items()),
                           "recommendation": "Confirm the correct title number.", "citations": []}, ids, seg_text)
        c.execute("INSERT INTO enquiries(matter_id,finding_id,text) VALUES(?,?,?)",
                  (matter_id, fid, "Please confirm the correct title number; documents refer to differing numbers."))


def analyse_matter_documents(matter_id: int):
    """Classify every document, then run the matter-wide review. Replaces earlier results."""
    with conn() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM documents WHERE matter_id=?", (matter_id,))]
    for i in ids:
        analyse_document(i)
    with conn() as c:
        matter = c.execute("SELECT * FROM matters WHERE id=?", (matter_id,)).fetchone()
        docs = c.execute("SELECT * FROM documents WHERE matter_id=? AND status='classified'", (matter_id,)).fetchall()
        all_segs, parts, ftxt = [], [], []
        for d in docs:
            segs = [dict(s) for s in _segments(c, d["id"])]
            all_segs += segs
            label = f"{d['doc_type']} - {d['filename']}"
            parts.append(ai.fmt_segments(label, segs, 60000))
            ftxt.append(f"{label}: " + json.dumps({k: v for k, v in json.loads(d["fields"] or "{}").items() if k != "_sources"}))
        seg_text = {s["id"]: s["text"] for s in all_segs}
        c.execute("DELETE FROM citations WHERE finding_id IN (SELECT id FROM findings WHERE matter_id=?)", (matter_id,))
        c.execute("DELETE FROM findings WHERE matter_id=?", (matter_id,))
        c.execute("DELETE FROM enquiries WHERE matter_id=?", (matter_id,))
        if ai.enabled() and docs:
            r = ReviewResult.model_validate(
                ai.call_json(ai.review_prompt(matter["side"], "\n".join(parts), "\n".join(ftxt)), 12000))
            fids = [_add_finding(c, matter_id, f.model_dump(), set(seg_text), seg_text) for f in r.findings]
            for e in r.enquiries:
                i = e.finding_index
                fid = fids[i] if isinstance(i, int) and 0 <= i < len(fids) else None
                c.execute("INSERT INTO enquiries(matter_id,finding_id,text) VALUES(?,?,?)",
                          (matter_id, fid, e.text[:3000]))
        else:
            _rule_review(c, matter_id, docs, all_segs, seg_text)
