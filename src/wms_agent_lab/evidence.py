"""Evidence records tied to stable fixture keys."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source: str
    task_id: str
    object_id: str
    attempt_id: str | None
    occurred_at: str | None
    observation: str


@dataclass(frozen=True)
class TaskEvidence:
    records: tuple[Evidence, ...]
    missing_downstream_attempts: tuple[str, ...]
