"""Load the packaged synthetic snapshot into an isolated SQLite database."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from importlib.resources import files
import json
import sqlite3

from .domain import Attempt


SCHEMA = """
CREATE TABLE business_object (
    id TEXT PRIMARY KEY, state TEXT NOT NULL
);
CREATE TABLE async_task (
    id TEXT PRIMARY KEY, object_id TEXT NOT NULL REFERENCES business_object(id)
);
CREATE TABLE attempt (
    id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES async_task(id),
    attempt_no INTEGER NOT NULL CHECK (attempt_no > 0), occurred_at TEXT NOT NULL,
    fingerprint TEXT, UNIQUE (task_id, attempt_no)
);
CREATE TABLE downstream (
    attempt_id TEXT PRIMARY KEY REFERENCES attempt(id),
    occurred_at TEXT NOT NULL, result TEXT NOT NULL
);
"""


@contextmanager
def open_snapshot() -> Iterator[tuple[str, sqlite3.Connection]]:
    fixture = files("wms_agent_lab").joinpath("fixtures", "p0.json")
    data = json.loads(fixture.read_text(encoding="utf-8"))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        with db:
            db.executemany("INSERT INTO business_object VALUES (?, ?)", data["objects"])
            db.executemany("INSERT INTO async_task VALUES (?, ?)", data["tasks"])
            db.executemany("INSERT INTO attempt VALUES (?, ?, ?, ?, ?)", data["attempts"])
            db.executemany("INSERT INTO downstream VALUES (?, ?, ?)", data["downstream"])
        db.execute("PRAGMA query_only = ON")
        yield data["snapshot_id"], db


def list_attempts(db: sqlite3.Connection) -> list[Attempt]:
    rows = db.execute("""
        SELECT a.id, a.task_id, t.object_id, a.attempt_no, a.occurred_at, a.fingerprint
        FROM attempt a JOIN async_task t ON t.id = a.task_id
        ORDER BY a.occurred_at, a.id
    """)
    return [Attempt(*row) for row in rows]
