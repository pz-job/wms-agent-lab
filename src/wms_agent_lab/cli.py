"""Command line entry point."""

import argparse
import json
import platform
import sqlite3
import sys

from .config import ConfigError, load_settings
from .infrastructure import open_snapshot
from .report import build_mock_report


def main(argv: list[str] | None = None) -> int:
    # argparse 把终端输入拆成命令和选项，类似 Java main(String[] args) 后的参数解析。
    parser = argparse.ArgumentParser(prog="python -m wms_agent_lab")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Check Python, SQLite, fixture and configuration")
    demo = commands.add_parser("demo", help="Run the synthetic mock demonstration")
    demo.add_argument("--mode", choices=("mock",), required=True)
    args = parser.parse_args(argv)

    # help 由 argparse 处理。doctor 和 demo 都会先检查环境变量格式。
    try:
        load_settings()
        if args.command == "doctor":
            if sys.version_info < (3, 11):
                raise ConfigError("Python 3.11 or newer is required.")
            with open_snapshot() as (snapshot_id, db):
                db.execute("SELECT 1 FROM attempt LIMIT 1").fetchone()
            print(f"OK Python {platform.python_version()}, SQLite {sqlite3.sqlite_version}")
            print(f"OK fixture {snapshot_id} and mock configuration")
        else:
            print(json.dumps(build_mock_report(), ensure_ascii=True, indent=2))
    # stderr 用于错误信息，stdout 可以保留给正常 JSON 输出。
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
        print(f"Snapshot or report error: {type(exc).__name__}.", file=sys.stderr)
        return 1
    return 0
