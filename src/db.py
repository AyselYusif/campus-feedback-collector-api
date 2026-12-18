"""SQLite gateway with parameterized statements and bounded lock timeout."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY,
    owner_id TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('service','event','platform','other')),
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    message TEXT NOT NULL CHECK(length(message) BETWEEN 1 AND 1000),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_feedback_owner ON feedback(owner_id,id);
CREATE INDEX IF NOT EXISTS ix_feedback_category ON feedback(category,id);
"""


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=2.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript(SCHEMA)

    def health(self):
        with self.connection() as conn:
            conn.execute("SELECT 1 FROM feedback LIMIT 1").fetchone()

    def create(self, owner, category, rating, message):
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.connection() as conn:
            cur = conn.execute(
                "INSERT INTO feedback(owner_id,category,rating,message,created_at) "
                "VALUES (?,?,?,?,?)", (owner, category, rating, message, created_at)
            )
            return dict(conn.execute("SELECT * FROM feedback WHERE id=?", (cur.lastrowid,)).fetchone())

    def get(self, feedback_id):
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM feedback WHERE id=?", (feedback_id,)).fetchone()
            return dict(row) if row else None

    def list(self, *, owner=None, category=None, limit=20, offset=0):
        conditions, args = [], []
        if owner is not None:
            conditions.append("owner_id=?")
            args.append(owner)
        if category is not None:
            conditions.append("category=?")
            args.append(category)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with self.connection() as conn:
            result = conn.execute(
                "SELECT * FROM feedback" + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
                (*args, limit, offset),
            )
            return [dict(row) for row in result]
