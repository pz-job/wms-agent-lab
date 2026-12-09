"""Assemble the structured output for the single-pass mock demonstration."""

from dataclasses import asdict

from .domain import cluster_failures, count_failures
from .infrastructure import list_attempts, open_snapshot
from .model import MockModelClient
from .tools import read_task_evidence


def build_mock_report() -> dict:
    model = MockModelClient()
    with open_snapshot() as (snapshot_id, db):
        attempts = list_attempts(db)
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
            **asdict(count_failures(failures)),
            "anomaly_clusters": len(clusters),
        },
        "clusters": clusters,
    }
