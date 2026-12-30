"""Shared request dependencies: auth, CSRF, ownership checks, template rendering."""
import hmac

from fastapi import Form, HTTPException, Request
from fastapi.templating import Jinja2Templates

from app.core import config, security

COOKIE = "sid"

# Pages live in apps/web/app; shared layout and partials in apps/web/components.
templates = Jinja2Templates(directory=[config.WEB / "app", config.WEB / "components"])


def current_user(request: Request):
    """Require a valid session, otherwise redirect to the login page."""
    u = security.get_session(request.cookies.get(COOKIE))
    if not u:
        raise HTTPException(303, headers={"Location": "/login"})
    return u


def csrf_check(request: Request, csrf: str = Form("")):
    """Authenticate and verify the per-session CSRF token on every state-changing form."""
    u = current_user(request)
    if not hmac.compare_digest(csrf, u["csrf"]):
        raise HTTPException(403, "Bad CSRF token")
    return u


def render(request: Request, name: str, **ctx):
    u = security.get_session(request.cookies.get(COOKIE))
    return templates.TemplateResponse(request, name, {"user": u, "csrf": u["csrf"] if u else "", **ctx})


def own_matter(c, matter_id, user):
    """Fetch a matter only if the user owns it (404 otherwise, to avoid leaking existence)."""
    m = c.execute("SELECT * FROM matters WHERE id=? AND owner_id=?", (matter_id, user["id"])).fetchone()
    if not m:
        raise HTTPException(404)
    return m


def own_doc(c, doc_id, user):
    d = c.execute("SELECT d.* FROM documents d JOIN matters m ON m.id=d.matter_id WHERE d.id=? AND m.owner_id=?",
                  (doc_id, user["id"])).fetchone()
    if not d:
        raise HTTPException(404)
    return d
