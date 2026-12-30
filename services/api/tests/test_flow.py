"""End-to-end smoke test in keyword-rule demo mode (no AI key needed)."""
import io
import os
import re
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()  # isolated DB and uploads
os.environ["ANTHROPIC_API_KEY"] = ""

import docx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_full_flow():
    c = TestClient(app, follow_redirects=True)
    r = c.post("/register", data={"name": "T", "email": "t@x.com", "password": "longpassword1"})
    assert "A fresh start awaits." in r.text
    assert 'for="matter-reference"' in r.text
    home = c.get("/")
    assert "Go to workspace" in home.text
    assert 'action="/login"' not in home.text
    csrf = re.search(r'name="csrf" value="(.+?)"', r.text).group(1)
    c.post("/matters", data={"csrf": csrf, "reference": "M1", "address": "1 High St", "client": "A", "side": "buyer"})
    dashboard = c.get("/matters")
    assert 'href="/matters/1"' in dashboard.text
    assert "1 High St" in dashboard.text
    assert "Not started" in dashboard.text

    d = docx.Document()
    d.add_paragraph("Title number: AB12345")
    d.add_paragraph("1. The property is subject to a restrictive covenant not to build.")
    buf = io.BytesIO()
    d.save(buf)
    c.post("/matters/1/upload", data={"csrf": csrf}, files={"files": ("a.docx", buf.getvalue())})
    c.post("/matters/1/analyse", data={"csrf": csrf})

    assert "Complete" in c.get("/matters").text

    page = c.get("/matters/1").text
    assert "Restrictive covenants" in page
    assert "quote not verified" not in page  # every citation quote exists in its source segment
    assert c.get("/matters/1/report.docx").status_code == 200
    assert "<mark>" in c.get("/documents/1/view?seg=2").text


def test_requires_login():
    r = TestClient(app, follow_redirects=False).get("/matters")
    assert r.status_code == 303


def test_home_page_and_login():
    c = TestClient(app, follow_redirects=False)
    home = c.get("/")
    assert home.status_code == 200
    assert "ConveyAIassist" in home.text
    assert 'action="/login"' in home.text
    assert 'href="/register"' in home.text
    failed = c.post("/login", data={"email": "unknown@example.com", "password": "wrong"})
    assert "Invalid email or password." in failed.text
