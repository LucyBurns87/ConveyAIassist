"""SQLite connection helper."""
import sqlite3
from contextlib import contextmanager

from app.core.config import DB_PATH
from app.models.tables import SCHEMA


@contextmanager
def conn():
    """Short-lived connection that commits on success. Do not nest: SQLite allows one writer."""
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with conn() as c:
        c.executescript(SCHEMA)
