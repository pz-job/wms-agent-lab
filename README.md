# WMS Agent Lab

面向仓储业务的领域证据驱动型异常根因诊断 Agent 实验项目。首轮旗舰场景是 P0 async_task 高频异常聚类与根因诊断。数据、标识和业务规则均为独立设计的合成样例。

## 技术栈与目录

Python 3.11+、单进程 CLI、标准库 SQLite 和 pytest。Windows 初始化基线为 CPython 3.12.16。

| 路径 | 职责 |
| --- | --- |
| `docs/` | 项目目录导览、Java 8 对照和动手阅读步骤 |
| `src/wms_agent_lab/` | CLI、配置、SQLite 快照、确定性领域分析、只读取证、模型接口和 JSON 报告 |
| `src/wms_agent_lab/fixtures/` | 随包安装的版本化合成数据 |
| `labs/LAB-001/` | 个人真实模型 API 实验与适配预留 |
| `eval/` | 后续独立评测边界 |
| `tests/` | 数据、统计、配置和 CLI 测试 |
| `decisions/` | 架构决策记录 |

## Java 8 开发者阅读入口

从 [Java 8 开发者的 Python 项目导读](docs/java8-to-python.md) 开始。导读跟着任务 `TASK-SHIPMENT-NOTIFY-001` 看数据、读 Python、对照 Java 8 写法，再跑一条测试。

## 环境与安装

准备可运行的 Python 3.11 或以上版本。已有 uv 时，在项目根目录运行 `uv sync`，随后使用 `uv run python` 代替下面的 `python`。本次 Windows 验证使用 venv + pip。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

也可直接调用 `.\.venv\Scripts\python.exe`。Mock 所需配置默认为空，`.env.example` 记录了 LAB-001 的环境变量名称。由调用方导出环境变量，CLI 不读取 dotenv 文件。

## 启动与测试

```powershell
python -m wms_agent_lab --help
python -m wms_agent_lab doctor
python -m wms_agent_lab demo --mode mock
python -m pytest -q
```

`doctor` 检查 Python、SQLite、合成快照和配置格式。每次 demo 都初始化一份内存快照，种子加载后开启 SQLite query-only。stdout 输出结构化 JSON，可用 `ConvertFrom-Json` 检查，错误信息发往 stderr。

## 当前能力与统计口径

- 全快照按失败尝试、唯一失败任务、唯一受影响业务对象分别计数。后续尝试成功的任务仍贡献历史失败。
- 以合成错误码为异常指纹，按指纹分组并在组内归并重复的任务尝试。全局唯一数跨组去重。同一指纹可对应多种疑似根因。
- 固定只读查询关联任务、业务对象状态、本地尝试和下游响应。来源与记录键可用于回查。业务对象状态是快照观测，下游和执行尝试带事件时间。
- JSON 按任务分列观测事实、推断、疑似根因和证据缺口。下游行缺失的案例保守输出 `UNKNOWN`。
- `mode=mock` 和 `simulated=true` 标记模拟结果。固定取证与规则替身用于工程连接及数据流验证。

## 待实现与路线

真实模型适配、有界 Agent 循环、动态工具选择、权限和预算、Trace、完整证据充分性校验及独立评测均留待后续阶段。先由本人完成 [LAB-001](labs/LAB-001/README.md)，再进行 LAB-002 工具调用、LAB-003 最小手写循环与评测对照，之后再考虑 LangGraph 与官方 MCP SDK。RAG 独立实验后置。
