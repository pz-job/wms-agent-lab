"""Deterministic counts and symptom grouping for a snapshot."""

from collections import defaultdict
from dataclasses import dataclass


# 类似带构造器和 getter 的 Java 8 数据类。frozen=True 可防止普通字段赋值。
@dataclass(frozen=True)
class Attempt:
    """表示异步任务的一次执行。

    同一个 task_id 可以关联多条 Attempt，attempt_no 是任务内的执行序号。
    fingerprint 为 None 表示这次执行成功。
    """

    attempt_id: str
    task_id: str
    object_id: str
    attempt_no: int
    occurred_at: str
    fingerprint: str | None


@dataclass(frozen=True)
class Counts:
    """保存一批失败执行的三个统计值。

    失败尝试按记录计数，失败任务和受影响业务对象分别按各自的 ID 去重。
    """

    failed_attempts: int
    unique_failed_tasks: int
    unique_affected_objects: int


def count_failures(failures: list[Attempt]) -> Counts:
    # len(failures) 保留重试次数。花括号生成集合，类似用 HashSet 对 ID 去重。
    return Counts(
        len(failures),
        len({row.task_id for row in failures}),
        len({row.object_id for row in failures}),
    )


def cluster_failures(failures: list[Attempt]) -> dict[str, dict[str, list[Attempt]]]:
    # 外层键是异常指纹，内层键是任务 ID。缺少键时自动创建容器，类似 Map.computeIfAbsent。
    # 多次失败归到同一个任务的列表里，每次尝试仍保留，方便追查证据。
    grouped = defaultdict(lambda: defaultdict(list))
    for row in sorted(failures, key=lambda row: (row.task_id, row.attempt_no)):
        if row.fingerprint is None:
            raise ValueError("Clustering requires failed attempts.")
        grouped[row.fingerprint][row.task_id].append(row)
    # 先按组内唯一任务数降序，再按指纹升序，保证同一快照的输出顺序一致。
    ordered = sorted(grouped, key=lambda key: (-len(grouped[key]), key))
    return {key: dict(grouped[key]) for key in ordered}
