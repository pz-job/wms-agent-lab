"""Evidence records tied to stable fixture keys."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    """表示一条可回查的观测记录。

    记录包含来源、关联任务、业务对象和观测值。尝试与下游记录还带有
    执行标识和事件时间。报告用 evidence_id 引用这些观测。
    """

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
    """汇总一个任务在某个异常簇内的取证结果。

    records 保存已查到的事实，missing_downstream_attempts 保存缺少
    下游响应的执行标识。两者一起交给模型接口做判断。
    """

    records: tuple[Evidence, ...]
    # 单独记下查不到下游响应的尝试，供报告提示证据缺口。
    missing_downstream_attempts: tuple[str, ...]
