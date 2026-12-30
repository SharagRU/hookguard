import sqlite3
from contextlib import contextmanager
from .config import DATABASE_PATH, DATABASE_URL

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
 next_attempt_at DOUBLE PRECISION,
 last_status_code INTEGER,
 latency_ms DOUBLE PRECISION,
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
 latency_ms DOUBLE PRECISION NOT NULL,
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

class ConnectionAdapter:
    """Keep the project's existing qmark SQL compatible with SQLite and Postgres."""
    def __init__(self, raw, postgres=False):
        self.raw = raw
        self.postgres = postgres

    def execute(self, sql, params=()):
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.raw.execute(sql, params)

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
        finally:
            self.close()
        return False

def connect():
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row
        raw = psycopg.connect(
            DATABASE_URL,
            row_factory=dict_row,
            connect_timeout=8,
        )
        return ConnectionAdapter(raw, postgres=True)

    raw = sqlite3.connect(DATABASE_PATH, timeout=15, check_same_thread=False)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys=ON")
    raw.execute("PRAGMA journal_mode=WAL")
    return ConnectionAdapter(raw)

def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)

@contextmanager
def transaction():
    conn = connect()
    try:
        if not DATABASE_URL:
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
