"""Evidence records tied to stable fixture keys."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    # 用表名和记录键组成 ID，报告里的推断可用它回查事实。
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
    # 单独记下查不到下游响应的尝试，供报告提示证据缺口。
    missing_downstream_attempts: tuple[str, ...]
