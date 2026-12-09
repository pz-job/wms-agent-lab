# Java 8 开发者的 Python 项目导读

沿着一次 `demo`，看仓库发货后如何通过异步任务发送通知。示例主角是**发货通知任务 001**。Java 代码片段用于对照 Python 写法。

## 1. 先看懂数据里三个标识

| 数据字段 | 示例 | 中文含义 |
| --- | --- | --- |
| `object_id` | `SHIPMENT-001` | 发货单 001 |
| `task_id` | `TASK-SHIPMENT-NOTIFY-001` | 发货通知任务 001，关联发货单 001 |
| `attempt_id` | `TASK-SHIPMENT-NOTIFY-001/ATTEMPT-02` | 发货通知任务 001 的第 2 次执行 |

任务编号和发货单编号分别计数。两个任务可以关联同一张发货单。斜杠后的 `ATTEMPT-02` 是**任务内**的第 2 次执行。

## 2. 先运行，找到要追的任务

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

## 3. 从 main 找到执行链

| 阅读顺序 | Python 文件 | 对应 Java 8 的职责 |
| --- | --- | --- |
| 1 | [`__main__.py`](../src/wms_agent_lab/__main__.py) → [`cli.py`](../src/wms_agent_lab/cli.py) | `main(String[] args)` 入口，解析子命令，输出结果 |
| 2 | [`infrastructure.py`](../src/wms_agent_lab/infrastructure.py) | 数据源初始化，执行 SQL，把查询行转成数据对象 |
| 3 | [`domain.py`](../src/wms_agent_lab/domain.py) | 领域统计，按异常指纹和任务 ID 归并 |
| 4 | [`tools.py`](../src/wms_agent_lab/tools.py) → [`evidence.py`](../src/wms_agent_lab/evidence.py) | DAO 参数化查询，将观测记录整理成证据对象 |
| 5 | [`model.py`](../src/wms_agent_lab/model.py) → [`report.py`](../src/wms_agent_lab/report.py) | 接口与模拟实现，报告编排，将结果转成可序列化的字典 |

实际执行时，`cli.main` 在解析 `demo` 后调用 `build_mock_report()`，由报告函数把第 2–5 步串起来。`doctor` 和 `demo` 还会调用 [`config.py`](../src/wms_agent_lab/config.py) 检查配置，Python 的 `os.environ` 可类比 Java 的 `System.getenv()`。

## 4. 对照读懂几个 Python 写法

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

## 5. 跑一条测试，把统计口径讲出来

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_snapshot.py::test_failure_counts_and_retry_clustering
```

打开 [测试源码](../tests/test_snapshot.py)，找到 `assert count_failures(failed) == Counts(7, 5, 4)`。可以把它当作 JUnit 的 `assertEquals` 来读。这个断言验收同一份快照的三个计数，后面的断言验收簇顺序，以及 `TASK-SHIPMENT-NOTIFY-001` 的两次失败仍然能逐条回查。

读完试着复述：**为什么发货通知任务 001 会贡献 2 次失败、1 个失败任务？为什么任务 001 和任务 004 的错误码相同，模拟判断却不同？** 用快照、统计函数和证据记录各指出一个对应位置。
