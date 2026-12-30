"""Password hashing and server-side session storage."""
import hashlib
import hmac
import secrets
import time

from app.core import config
from app.core.db import conn


def hash_password(pw: str) -> str:
    """scrypt with a per-user random salt; stored as 'salt$hash' (hex)."""
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + h.hex()


def verify_password(pw: str, stored: str) -> bool:
    try:
        salt, h = stored.split("$")
        calc = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
        return hmac.compare_digest(calc.hex(), h)  # constant-time compare
    except ValueError:
        return False


def _th(token: str) -> str:
    # Only a hash of the session token is stored, so a DB leak cannot be replayed.
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with conn() as c:
        c.execute("DELETE FROM sessions WHERE expires < ?", (time.time(),))
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?,?)",
            (_th(token), user_id, secrets.token_urlsafe(24), time.time() + config.SESSION_HOURS * 3600),
        )
    return token


def get_session(token: str | None):
    """Return the user row (with CSRF token) for a valid, unexpired session, else None."""
    if not token:
        return None
    with conn() as c:
        return c.execute(
            "SELECT u.id, u.name, u.email, s.csrf FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token_hash=? AND s.expires>?",
            (_th(token), time.time()),
        ).fetchone()


def delete_session(token: str | None):
    if token:
        with conn() as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?", (_th(token),))
