"""Database schema.

segments are the unit of citation: every finding links to segments (document + page + clause),
which is what lets the UI jump back to the exact source text.
"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  pw_hash TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, csrf TEXT NOT NULL,
  expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS matters(
  id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, reference TEXT NOT NULL,
  address TEXT NOT NULL, client TEXT NOT NULL, side TEXT NOT NULL DEFAULT 'buyer',
  review_status TEXT NOT NULL DEFAULT 'none', review_error TEXT,
  created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS documents(
  id INTEGER PRIMARY KEY, matter_id INTEGER NOT NULL, filename TEXT NOT NULL,
  stored_name TEXT NOT NULL, kind TEXT NOT NULL, doc_type TEXT, doc_conf REAL,
  fields TEXT, status TEXT NOT NULL DEFAULT 'uploaded', note TEXT,
  created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS segments(
  id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL, idx INTEGER NOT NULL,
  page INTEGER, clause TEXT, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_seg_doc ON segments(document_id);
CREATE TABLE IF NOT EXISTS findings(
  id INTEGER PRIMARY KEY, matter_id INTEGER NOT NULL, category TEXT NOT NULL,
  severity TEXT NOT NULL, title TEXT NOT NULL, detail TEXT, recommendation TEXT);
CREATE TABLE IF NOT EXISTS citations(
  id INTEGER PRIMARY KEY, finding_id INTEGER NOT NULL, segment_id INTEGER NOT NULL,
  quote TEXT, verified INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS enquiries(
  id INTEGER PRIMARY KEY, matter_id INTEGER NOT NULL, finding_id INTEGER,
  text TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft');
"""
