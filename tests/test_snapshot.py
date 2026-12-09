import sqlite3

import pytest

from wms_agent_lab.domain import Counts, cluster_failures, count_failures
from wms_agent_lab.infrastructure import list_attempts, open_snapshot


def test_load_snapshot():
    with open_snapshot() as (snapshot_id, db):
        assert snapshot_id == "synthetic-p0-v2"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert len(list_attempts(db)) == 9
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("DELETE FROM attempt")


def test_failure_counts_and_retry_clustering():
    with open_snapshot() as (_, db):
        failed = [attempt for attempt in list_attempts(db) if attempt.fingerprint]
    # 类似 JUnit 的 assertEquals。这里明确验收三个不同的统计口径。
    assert count_failures(failed) == Counts(7, 5, 4)
    clusters = cluster_failures(failed)
    assert list(clusters) == ["CALL_FAILED", "CALL_TIMEOUT"]
    assert list(clusters["CALL_FAILED"]) == ["TASK-SHIPMENT-NOTIFY-001", "TASK-SHIPMENT-NOTIFY-002", "TASK-SHIPMENT-NOTIFY-003", "TASK-SHIPMENT-NOTIFY-004"]
    assert [row.attempt_no for row in clusters["CALL_FAILED"]["TASK-SHIPMENT-NOTIFY-001"]] == [1, 2]
    assert list(clusters["CALL_TIMEOUT"]) == ["TASK-SHIPMENT-NOTIFY-005"]
