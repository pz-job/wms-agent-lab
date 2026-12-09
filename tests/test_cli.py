import json
import os
import subprocess
import sys

import pytest

from wms_agent_lab.config import ConfigError, load_settings


def run_cli(*args, **settings):
    env = dict(os.environ)
    env.pop("WMS_MODEL_TIMEOUT_SECONDS", None)
    env.update(settings)
    return subprocess.run(
        [sys.executable, "-m", "wms_agent_lab", *args],
        env=env, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("args", "needle"), [
    (("--help",), "doctor"),
    (("doctor",), "OK fixture synthetic-p0-v2"),
])
def test_cli_startup(args, needle):
    result = run_cli(*args)
    assert result.returncode == 0, result.stderr
    assert needle in result.stdout


def test_mock_pipeline():
    # 启动真实 CLI 子进程，检查退出码并解析 stdout，覆盖从入口到报告的流程。
    result = run_cli("demo", "--mode", "mock")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["simulated"] is True
    assert report["mode"] == "mock"
    assert report["summary"] == {
        "total_attempts": 9, "failed_attempts": 7, "unique_failed_tasks": 5,
        "unique_affected_objects": 4, "anomaly_clusters": 2,
    }
    tasks = {
        task["task_id"]: task
        for cluster in report["clusters"] for task in cluster["tasks"]
    }
    assert tasks["TASK-SHIPMENT-NOTIFY-001"]["assessment"]["suspected_root_cause"] == "DEPENDENCY_RATE_LIMIT"
    assert tasks["TASK-SHIPMENT-NOTIFY-003"]["assessment"]["suspected_root_cause"] == "BUSINESS_PRECONDITION"
    for task in tasks.values():
        assert set(task["assessment"]["evidence_ids"]) <= {
            fact["evidence_id"] for fact in task["facts"]
        }
    for task_id in ("TASK-SHIPMENT-NOTIFY-004", "TASK-SHIPMENT-NOTIFY-005"):
        assert tasks[task_id]["assessment"]["status"] == "UNKNOWN"
        assert tasks[task_id]["assessment"]["suspected_root_cause"] is None
        assert tasks[task_id]["evidence_gaps"][0]["missing_source"] == "sqlite.downstream"


@pytest.mark.parametrize("timeout", ["bad", "nan", "inf", "0", "-1"])
def test_invalid_timeout(timeout):
    with pytest.raises(ConfigError, match="WMS_MODEL_TIMEOUT_SECONDS"):
        load_settings({"WMS_MODEL_TIMEOUT_SECONDS": timeout})


def test_model_configuration_is_optional_and_redacted():
    with pytest.raises(ConfigError, match="WMS_MODEL_PROVIDER"):
        load_settings({}).require_real_model()
    settings = load_settings({
        "WMS_MODEL_PROVIDER": "fixture-provider",
        "WMS_MODEL_NAME": "fixture-model",
        "WMS_MODEL_API_KEY": "synthetic-secret-for-test",
    })
    settings.require_real_model()
    assert "synthetic-secret-for-test" not in repr(settings)


def test_cli_configuration_error():
    result = run_cli("doctor", WMS_MODEL_TIMEOUT_SECONDS="bad")
    assert result.returncode == 1
    assert "Configuration error" in result.stderr
    assert "Traceback" not in result.stderr


def test_unsupported_mode():
    result = run_cli("demo", "--mode", "real")
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
