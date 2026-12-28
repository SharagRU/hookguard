import sqlite3
from contextlib import contextmanager
from .config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
 id TEXT PRIMARY KEY,
 event_key TEXT NOT NULL UNIQUE,
 event_type TEXT NOT NULL,
 payload TEXT NOT NULL,
 headers TEXT NOT NULL,
 signature_valid INTEGER NOT NULL,
 received_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deliveries (
 id TEXT PRIMARY KEY,
 event_id TEXT NOT NULL REFERENCES events(id),
 target_url TEXT NOT NULL,
 status TEXT NOT NULL,
 attempts INTEGER NOT NULL DEFAULT 0,
 max_attempts INTEGER NOT NULL,
 next_attempt_at REAL,
 last_status_code INTEGER,
 latency_ms REAL,
 last_error TEXT,
 created_at TEXT NOT NULL,
 updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_deliveries_due ON deliveries(status, next_attempt_at);
CREATE TABLE IF NOT EXISTS delivery_attempts (
 id TEXT PRIMARY KEY,
 delivery_id TEXT NOT NULL REFERENCES deliveries(id),
 attempt_number INTEGER NOT NULL,
 status_code INTEGER,
 latency_ms REAL NOT NULL,
 error_category TEXT,
 error_snippet TEXT,
 attempted_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_logs (
 id TEXT PRIMARY KEY,
 delivery_id TEXT NOT NULL REFERENCES deliveries(id),
 action TEXT NOT NULL,
 actor TEXT NOT NULL,
 reason TEXT,
 previous_state TEXT,
 new_state TEXT,
 created_at TEXT NOT NULL
);
"""

def connect():
    conn = sqlite3.connect(DATABASE_PATH, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)

@contextmanager
def transaction():
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def rowdict(row):
    return dict(row) if row else None
