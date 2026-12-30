"""Registration, login and logout."""
import re

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.api.deps import COOKIE, csrf_check, render
from app.core import config, db, security

router = APIRouter()


def _start_session(user_id):
    resp = RedirectResponse("/matters", 303)
    resp.set_cookie(COOKIE, security.create_session(user_id), httponly=True, samesite="lax",
                    secure=config.COOKIE_SECURE, max_age=config.SESSION_HOURS * 3600)
    return resp


@router.get("/register")
def register_form(request: Request):
    return render(request, "auth.html", mode="register", error=None, allow=config.ALLOW_REGISTRATION)


@router.post("/register")
def register(request: Request, name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    if not config.ALLOW_REGISTRATION:
        raise HTTPException(403)
    email = email.strip().lower()
    err = None
    if len(password) < 10:
        err = "Password must be at least 10 characters."
    elif not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        err = "Invalid email."
    uid = None
    if not err:
        with db.conn() as c:
            if c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                err = "Unable to register with these details."  # generic: avoids account enumeration
            else:
                uid = c.execute("INSERT INTO users(email,name,pw_hash) VALUES(?,?,?)",
                                (email, name.strip()[:100], security.hash_password(password))).lastrowid
    if uid:  # session is created after the write connection closes (SQLite single writer)
        return _start_session(uid)
    return render(request, "auth.html", mode="register", error=err, allow=True)


@router.get("/login")
def login_form(request: Request):
    return render(request, "auth.html", mode="login", error=None, allow=config.ALLOW_REGISTRATION)


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...)):
    with db.conn() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if u and security.verify_password(password, u["pw_hash"]):
        return _start_session(u["id"])
    return render(request, "auth.html", mode="login", error="Invalid email or password.",
                  allow=config.ALLOW_REGISTRATION)


@router.post("/logout")
def logout(request: Request, user=Depends(csrf_check)):
    security.delete_session(request.cookies.get(COOKIE))
    resp = RedirectResponse("/login", 303)
    resp.delete_cookie(COOKIE)
    return resp
