"""Deterministic counts and symptom grouping for a snapshot."""

from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    task_id: str
    object_id: str
    attempt_no: int
    occurred_at: str
    fingerprint: str | None


@dataclass(frozen=True)
class Counts:
    failed_attempts: int
    unique_failed_tasks: int
    unique_affected_objects: int


def count_failures(failures: list[Attempt]) -> Counts:
    return Counts(
        len(failures),
        len({row.task_id for row in failures}),
        len({row.object_id for row in failures}),
    )


def cluster_failures(failures: list[Attempt]) -> dict[str, dict[str, list[Attempt]]]:
    grouped = defaultdict(lambda: defaultdict(list))
    for row in sorted(failures, key=lambda row: (row.task_id, row.attempt_no)):
        if row.fingerprint is None:
            raise ValueError("Clustering requires failed attempts.")
        grouped[row.fingerprint][row.task_id].append(row)
    ordered = sorted(grouped, key=lambda key: (-len(grouped[key]), key))
    return {key: dict(grouped[key]) for key in ordered}
