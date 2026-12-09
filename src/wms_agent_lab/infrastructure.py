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
    # 从 Python 包里加载合成数据，类似 Java 从 classpath 读取资源文件。
    fixture = files("wms_agent_lab").joinpath("fixtures", "p0.json")
    data = json.loads(fixture.read_text(encoding="utf-8"))
    # 每次重建内存数据库。closing 负责退出时关连接，类似 JDBC 的 try-with-resources。
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        # 在一个事务中按外键依赖顺序插入，失败时回滚种子数据。
        with db:
            db.executemany("INSERT INTO business_object VALUES (?, ?)", data["objects"])
            db.executemany("INSERT INTO async_task VALUES (?, ?)", data["tasks"])
            db.executemany("INSERT INTO attempt VALUES (?, ?, ?, ?, ?)", data["attempts"])
            db.executemany("INSERT INTO downstream VALUES (?, ?, ?)", data["downstream"])
        # 写入合成快照后启用只读。yield 把快照交给调用方的 with 代码块使用。
        db.execute("PRAGMA query_only = ON")
        yield data["snapshot_id"], db


def list_attempts(db: sqlite3.Connection) -> list[Attempt]:
    rows = db.execute("""
        SELECT a.id, a.task_id, t.object_id, a.attempt_no, a.occurred_at, a.fingerprint
        FROM attempt a JOIN async_task t ON t.id = a.task_id
        ORDER BY a.occurred_at, a.id
    """)
    # *row 将一行按列顺序展开为构造参数，类似从 ResultSet 读取各列后 new Attempt(...)。
    return [Attempt(*row) for row in rows]
