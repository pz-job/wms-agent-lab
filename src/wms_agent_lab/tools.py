"""Fixed, parameterized, read-only evidence query for the demo."""

import sqlite3

from .evidence import Evidence, TaskEvidence


def read_task_evidence(
    db: sqlite3.Connection, task_id: str, fingerprint: str
) -> TaskEvidence:
    rows = db.execute("""
        SELECT a.id, a.occurred_at AS local_time, o.id AS object_id, o.state,
               d.occurred_at AS downstream_time, d.result
        FROM attempt a
        JOIN async_task t ON t.id = a.task_id
        JOIN business_object o ON o.id = t.object_id
        LEFT JOIN downstream d ON d.attempt_id = a.id
        WHERE t.id = ? AND a.fingerprint = ?
        ORDER BY a.attempt_no
    """, (task_id, fingerprint)).fetchall()
    if not rows:
        return TaskEvidence((), ())

    object_id = rows[0]["object_id"]
    records = [Evidence(
        f"business_object:{object_id}", "sqlite.business_object",
        task_id, object_id, None, None, rows[0]["state"],
    )]
    missing = []
    for row in rows:
        attempt_id = row["id"]
        records.append(Evidence(
            f"attempt:{attempt_id}", "sqlite.attempt",
            task_id, object_id, attempt_id, row["local_time"], fingerprint,
        ))
        if row["result"] is None:
            missing.append(attempt_id)
            continue
        records.append(Evidence(
            f"downstream:{attempt_id}", "sqlite.downstream",
            task_id, object_id, attempt_id, row["downstream_time"], row["result"],
        ))
    return TaskEvidence(tuple(records), tuple(missing))
