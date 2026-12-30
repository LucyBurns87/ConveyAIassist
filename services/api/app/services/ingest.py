"""Parse PDF/DOCX into addressable segments (page + clause) used for citations."""
import re
from pathlib import Path

# Matches clause markers at line start: "1.", "4.2.1", "(a)", "(iv)", "Schedule 2", "A1."
CLAUSE_RE = re.compile(
    r"^\s*((?:Schedule|SCHEDULE|Part|PART)\s+\w+|\d+(?:\.\d+)*\.?|\([a-z]{1,3}\)|\([ivx]+\)|[A-Z]\d?\.)\s+\S"
)
MAX_SEG = 1500  # characters per segment, keeps citations precise and prompts small


def sniff(path: Path) -> str | None:
    """Identify file type from magic bytes, never from the client-supplied name."""
    head = path.read_bytes()[:8]
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"PK"):
        return "docx"
    return None


def _clause_of(line: str, current: str | None) -> str | None:
    m = CLAUSE_RE.match(line)
    if not m:
        return current
    tok = m.group(1).rstrip(".")
    if tok.startswith("(") and current:
        # Sub-clause such as (a) is attached to its parent number, e.g. 4.2(a)
        base = current.split(" ")[0] if current[0].isdigit() else current
        return f"{base}{tok}"
    return tok


def _segment_lines(lines, page):
    """Yield (page, clause, text); a new clause marker or length overflow starts a new segment."""
    clause, buf, buf_clause = None, [], None
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        starts_new = bool(CLAUSE_RE.match(line))
        if buf and (starts_new or sum(map(len, buf)) > MAX_SEG):
            yield page, buf_clause, " ".join(buf)
            buf = []
        if starts_new:
            clause = _clause_of(line, clause)
        if not buf:
            buf_clause = clause
        buf.append(line)
    if buf:
        yield page, buf_clause, " ".join(buf)


def parse_pdf(path: Path):
    from pypdf import PdfReader

    out = []
    for i, page in enumerate(PdfReader(str(path)).pages, start=1):
        text = page.extract_text() or ""
        out.extend(_segment_lines(text.splitlines(), i))
    return out


def parse_docx(path: Path):
    import docx

    d = docx.Document(str(path))
    lines = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            lines.append(" | ".join(c.text.strip() for c in row.cells))
    # DOCX has no fixed pagination; page is left unset and the clause is the locator.
    return list(_segment_lines(lines, None))


def parse(path: Path, kind: str):
    return parse_pdf(path) if kind == "pdf" else parse_docx(path)
