"""Assemble the structured output for the single-pass mock demonstration."""

from dataclasses import asdict

from .domain import cluster_failures, count_failures
from .infrastructure import list_attempts, open_snapshot
from .model import MockModelClient
from .tools import read_task_evidence


def build_mock_report() -> dict:
    # 演示使用固定的查询顺序和规则替身，便于复现整条数据流。
    model = MockModelClient()
    with open_snapshot() as (snapshot_id, db):
        attempts = list_attempts(db)
        # 类似 Java 8 Stream.filter。成功尝试的 fingerprint 是 None，仅计入总尝试数。
        failures = [row for row in attempts if row.fingerprint is not None]
        clusters = []
        for fingerprint, task_groups in cluster_failures(failures).items():
            tasks = []
            for task_id, rows in task_groups.items():
                evidence = read_task_evidence(db, task_id, fingerprint)
                assessment = model.assess(evidence)
                gaps = [
                    {"missing_source": "sqlite.downstream", "attempt_id": attempt_id}
                    for attempt_id in evidence.missing_downstream_attempts
                ]
                # asdict 把 dataclass 转成字典，类似把 Java DTO 映射为 JSON 字段。
                # 观测事实、模拟判断和缺口分别放在独立字段里。
                tasks.append({
                    "task_id": task_id,
                    "object_id": rows[0].object_id,
                    "failed_attempt_ids": [row.attempt_id for row in rows],
                    "facts": [asdict(record) for record in evidence.records],
                    "assessment": asdict(assessment),
                    "evidence_gaps": gaps,
                })
            cluster_rows = [row for rows in task_groups.values() for row in rows]
            clusters.append({
                "fingerprint": fingerprint,
                "counts": asdict(count_failures(cluster_rows)),
                "tasks": tasks,
            })

    return {
        "schema_version": 1,
        "mode": "mock",
        "simulated": True,
        "notice": "SIMULATED pipeline demonstration. No real model or agent was used.",
        "scope": {
            "snapshot_id": snapshot_id,
            "source": "packaged synthetic fixture",
            "coverage": "full snapshot",
            "first_attempt_at": attempts[0].occurred_at,
            "last_attempt_at": attempts[-1].occurred_at,
        },
        "summary": {
            "total_attempts": len(attempts),
            # ** 将统计字典的键值展开到 summary，类似 Map.putAll。
            **asdict(count_failures(failures)),
            "anomaly_clusters": len(clusters),
        },
        "clusters": clusters,
    }
