"""Application entry point: `uvicorn app.main:app` from services/api."""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.api import auth, documents, matters
from app.core import config, db

app = FastAPI(title="AI Conveyancing Review")
db.init()

# Static assets and client scripts are served from apps/web
app.mount("/static", StaticFiles(directory=config.WEB / "public"), name="static")
app.mount("/lib", StaticFiles(directory=config.WEB / "lib"), name="lib")

app.include_router(auth.router)
app.include_router(matters.router)
app.include_router(documents.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-src 'self'; object-src 'self'")
    return resp
