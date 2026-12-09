# Java 8 开发者的 Python 项目导读

沿着一次 `demo`，看仓库发货后如何通过异步任务发送通知。示例主角是**发货通知任务 001**。Java 代码片段用于对照 Python 写法。

## 1. 项目地图

在 Java 8 项目里，你可能从 `src/main/java` 找应用代码、从 `src/test/java` 找测试。这个 Python 项目可以按下面的方式找。

| 目录 | 放什么 | 什么时候打开 |
| --- | --- | --- |
| `src/` | 可安装的 Python 源码目录 | 查应用入口或业务实现时，从这里进入 |
| `src/wms_agent_lab/` | 主应用包，有 CLI、配置、查库、聚合和报告 | 追 `python -m wms_agent_lab` 的执行路径 |
| `src/wms_agent_lab/fixtures/` | 应用随包读取的合成数据，类似 Java 的 classpath 资源 | 想知道一张发货单、一个任务和一次执行如何关联时，打开 `p0.json` |
| `tests/` | pytest 回归测试，类似 JUnit 测试目录 | 想用样例确认统计口径或 CLI 行为 |
| `docs/` | 面向读代码的人写的导读 | 第一次接触项目，从本篇开始 |
| `labs/` | 独立个人练习 | 想练习某项机制时，先读对应目录的说明 |
| `labs/LAB-001/` | 真实模型 API 实验和适配器预留 | 选定 SDK 后，在这里亲手实现请求和解析 |
| `eval/` | 后续独立诊断评测的规划 | 想了解如何比较不同调查策略 |
| `decisions/` | ADR，记录选型理由和复审条件 | 想知道为什么首版选择 CLI、SQLite 和单进程 |

根目录的 `README.md` 是安装和运行入口，`pyproject.toml` 管项目元数据、构建和测试配置，作用类似项目 `pom.xml` 的一部分。安装后生成的 `.venv/` 保存这个项目专用的 Python 环境和依赖，GitHub 上看到的是源码和依赖清单。

**读类时先看 docstring。** 它是 `class` 定义下一段三引号字符串，作用类似类的 JavaDoc。类级说明负责讲这个对象代表什么、由哪一层使用。行内中文注释再解释某一处实现或业务口径。比如在项目根目录运行：

```powershell
.\.venv\Scripts\python.exe -c "from wms_agent_lab.domain import Attempt; print(Attempt.__doc__)"
```

## 2. 先看懂数据里三个标识

| 数据字段 | 示例 | 中文含义 |
| --- | --- | --- |
| `object_id` | `SHIPMENT-001` | 发货单 001 |
| `task_id` | `TASK-SHIPMENT-NOTIFY-001` | 发货通知任务 001，关联发货单 001 |
| `attempt_id` | `TASK-SHIPMENT-NOTIFY-001/ATTEMPT-02` | 发货通知任务 001 的第 2 次执行 |

任务编号和发货单编号分别计数。两个任务可以关联同一张发货单。斜杠后的 `ATTEMPT-02` 是**任务内**的第 2 次执行。

## 3. 先运行，找到要追的任务

在项目根目录执行以下 PowerShell 命令。如果还没有 `.venv`，先按 [README 的安装步骤](../README.md#环境与安装) 创建环境。

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m wms_agent_lab doctor
$report = & $python -m wms_agent_lab demo --mode mock | ConvertFrom-Json
$report.summary
$task = $report.clusters | ForEach-Object { $_.tasks } | Where-Object { $_.task_id -eq 'TASK-SHIPMENT-NOTIFY-001' }
$task.failed_attempt_ids
$task.facts | Format-Table source, attempt_id, observation
$task.assessment
```

在 [合成快照](../src/wms_agent_lab/fixtures/p0.json) 搜索 `TASK-SHIPMENT-NOTIFY-001`。

| 记录 | 读到什么 |
| --- | --- |
| 任务 `TASK-SHIPMENT-NOTIFY-001` | 对应业务对象 `SHIPMENT-001` |
| 尝试 `TASK-SHIPMENT-NOTIFY-001/ATTEMPT-01`、`TASK-SHIPMENT-NOTIFY-001/ATTEMPT-02` | 都发生 `CALL_FAILED` |
| 尝试 `TASK-SHIPMENT-NOTIFY-001/ATTEMPT-03` | 异常指纹为 JSON `null`，这次成功 |
| `TASK-SHIPMENT-NOTIFY-001/ATTEMPT-01`、`TASK-SHIPMENT-NOTIFY-001/ATTEMPT-02` 的下游响应 | 都是 `RATE_LIMITED` |

所以 `TASK-SHIPMENT-NOTIFY-001` 对应 **3 次总尝试、2 次失败、1 个失败任务**。后一次成功不抹掉历史失败。全快照有 9 次尝试、7 次失败、5 个唯一失败任务、4 个唯一受影响业务对象。两个失败任务可以关联同一个业务对象，比如 `TASK-SHIPMENT-NOTIFY-001` 和 `TASK-SHIPMENT-NOTIFY-002` 都关联 `SHIPMENT-001`。

## 4. 从 main 找到执行链

| 阅读顺序 | Python 文件 | 对应 Java 8 的职责 |
| --- | --- | --- |
| 1 | [`__main__.py`](../src/wms_agent_lab/__main__.py) → [`cli.py`](../src/wms_agent_lab/cli.py) | `main(String[] args)` 入口，解析子命令，输出结果 |
| 2 | [`infrastructure.py`](../src/wms_agent_lab/infrastructure.py) | 数据源初始化，执行 SQL，把查询行转成数据对象 |
| 3 | [`domain.py`](../src/wms_agent_lab/domain.py) | 领域统计，按异常指纹和任务 ID 归并 |
| 4 | [`tools.py`](../src/wms_agent_lab/tools.py) → [`evidence.py`](../src/wms_agent_lab/evidence.py) | DAO 参数化查询，将观测记录整理成证据对象 |
| 5 | [`model.py`](../src/wms_agent_lab/model.py) → [`report.py`](../src/wms_agent_lab/report.py) | 接口与模拟实现，报告编排，将结果转成可序列化的字典 |

实际执行时，`cli.main` 在解析 `demo` 后调用 `build_mock_report()`，由报告函数把第 2–5 步串起来。`doctor` 和 `demo` 还会调用 [`config.py`](../src/wms_agent_lab/config.py) 检查配置，Python 的 `os.environ` 可类比 Java 的 `System.getenv()`。

## 5. 对照读懂几个 Python 写法

### 数据类与 None

`Attempt` 里的 `@dataclass(frozen=True)` 可以类比 Java 8 中有 `private final` 字段、构造器和 getter 的数据类。Python 一般用 `row.fingerprint` 直接读属性，`str | None` 表示此字段可以是字符串或 `None`。在这里，JSON 的 `null` 读进 Python 后成为 `None`，在 Java 对照中是 `null`。

### 筛选失败与统计唯一任务

Python 中方括号的写法是列表推导式。先遍历 `attempts`，按右边的条件筛选，再把左边的 `row` 放进结果列表。

```python
failures = [row for row in attempts if row.fingerprint is not None]
task_ids = {row.task_id for row in failures}
```

假设 Java 的 `Attempt` 已提供 `getFingerprint()`、`getTaskId()`，对应的 Java 8 片段可以写成：

```java
// imports 放在文件顶部
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

// 以下语句放在方法体内
List<Attempt> failures = attempts.stream()
    .filter(row -> row.getFingerprint() != null)
    .collect(Collectors.toList());

Set<String> taskIds = failures.stream()
    .map(Attempt::getTaskId)
    .collect(Collectors.toSet());
```

`len(failures)` 对应 `failures.size()`，`len(task_ids)` 对应 `taskIds.size()`。看 `cluster_failures` 时，把 `defaultdict` 想成自动补齐空容器的 `Map.computeIfAbsent`。归并结构可以用 Java 类型表示为 `Map<String, Map<String, List<Attempt>>>`。外层键是异常指纹，内层键是任务 ID，列表留着该任务在这个异常簇内的每次失败。

### 连接生命周期与 SQL 参数

`with closing(sqlite3.connect(...)) as db` 类似 JDBC 的 `try-with-resources`，离开作用域会关连接。里面的 `with db` 负责事务，种子插入失败时回滚。初始化完成后，SQLite 开启 `query_only`。工具层 SQL 中的 `?` 和 JDBC `PreparedStatement` 一样，用绑定参数传入任务 ID 和指纹。

### 模型接口与报告

把 `ModelClient(Protocol)` 理解为 Java 的 `interface`。Python 这处只要求方法签名匹配，Java 的实现类通常会显式声明 `implements`。这条 CLI 流程直接使用 `MockModelClient`，根据合成证据运行固定规则。真实 API 调用预留在 [LAB-001](../labs/LAB-001/README.md)。

JSON 的 `facts` 记录查到的事实，`assessment` 存放模拟判断及引用，`evidence_gaps` 列出缺失项。对比两个任务：

- `TASK-SHIPMENT-NOTIFY-001` 有两条下游限流记录，模拟判断是 `SUSPECTED`。
- `TASK-SHIPMENT-NOTIFY-004` 只有本地失败记录，缺少 `TASK-SHIPMENT-NOTIFY-004/ATTEMPT-01` 的下游响应，所以判断是 `UNKNOWN`。

## 6. 跑一条测试，把统计口径讲出来

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_snapshot.py::test_failure_counts_and_retry_clustering
```

打开 [测试源码](../tests/test_snapshot.py)，找到 `assert count_failures(failed) == Counts(7, 5, 4)`。可以把它当作 JUnit 的 `assertEquals` 来读。这个断言验收同一份快照的三个计数，后面的断言验收簇顺序，以及 `TASK-SHIPMENT-NOTIFY-001` 的两次失败仍然能逐条回查。

读完试着复述：**为什么发货通知任务 001 会贡献 2 次失败、1 个失败任务？为什么任务 001 和任务 004 的错误码相同，模拟判断却不同？** 用快照、统计函数和证据记录各指出一个对应位置。
