"""Fixed, parameterized, read-only evidence query for the demo."""

import sqlite3

from .evidence import Evidence, TaskEvidence


def read_task_evidence(
    db: sqlite3.Connection, task_id: str, fingerprint: str
) -> TaskEvidence:
    # 类似 JDBC PreparedStatement，参数单独绑定。LEFT JOIN 保留下游行缺失的本地尝试。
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

    # 业务对象状态来自快照，尝试和下游响应则各自带事件时间。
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
        # SQLite 的 NULL 在 Python 中是 None。缺少记录只支持报告证据不足。
        if row["result"] is None:
            missing.append(attempt_id)
            continue
        records.append(Evidence(
            f"downstream:{attempt_id}", "sqlite.downstream",
            task_id, object_id, attempt_id, row["downstream_time"], row["result"],
        ))
    return TaskEvidence(tuple(records), tuple(missing))
