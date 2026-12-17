# aihub-adapters

用途：为 AIHub 的叶子级 harness 提供两个具体实现：`DshHarnessAdapter` 通过真实 DSH headless CLI（`dsh --profile headless --json`）执行单个任务；`OpenHandsHarnessAdapter` 通过 OpenHands Software Agent SDK 的公开 `Agent` / `Conversation` API 执行单个任务。两者都实现 [../aihub-harness-contract/README.md](../aihub-harness-contract/README.md) 定义的 `Harness` 协议，并共享同一个稳定逻辑 descriptor。

**边界（P0 adapter boundary）**：本目录只实现叶子级 adapter（当前仅 DSH 与 OpenHands 两个后端）、契约测试与离线测试夹具。它**不是** AIHub 多级调度器或控制面实现，不包含任务图、路由、队列、持久执行、证据库、沙箱、预算/lease/审批或服务端；幂等表、事件与 run 状态都只在进程内存中。AIHub 第 4.8 节仍为**设计 N（未实现、未测量）**；本目录不提供多级调度能力，也没有交付时延改善证据。这里的测试只证明协议、生命周期、取消、并发状态机不变式和本地工作区执行路径，不代表已接入生产模型或生产调度。

## 1. 范围与设计约束

- 调度层/控制面只应依赖 `harness_contract` 的类型（`HarnessDescriptor`、`TaskEnvelope`、`RunEvent`、`HarnessResult`、`Harness`）；本包提供实现，不把 provider SDK 对象或类型放进 `describe()`、`RunEvent.payload` 或 `HarnessResult`。
- 每个 run 只接收一个 `TaskEnvelope`，对应一个叶子级 DSH headless 进程或一个 OpenHands SDK `Conversation`；不实现 AIHub 子任务编排、HEFT/CP-SAT、重规划或跨 run 调度。
- 每次 `start()` 在进程内启动后台 worker 线程并即刻返回 `run_id`；事件与结果由 adapter 归一化。run 注册表是内存态，不是持久化运行时。
- 代码中不包含真实模型凭据；离线测试不接真实模型 provider：使用本地 OpenAI-compatible stub、fake DSH 或已安装 DSH CLI + 本地 stub、OpenHands `TestLLM`/fake `Conversation` 和临时工作区。
- 状态机与取消路径有 hardening 覆盖：并发 start/事件追加/终态写入、输入 JSON 快照、不可序列化 payload 拒绝、自然完成与取消竞争的终态判定、DSH 与 OpenHands 秘密环境值脱敏、OpenHands 有界取消宽限、残留任务/进程清理与事件循环收尾（见第 4、5、6、7 节与第 9 节）。

## 2. 包布局

```text
ops/aihub-adapters/
├── README.md
├── run_offline_tests.sh       # 两阶段离线测试包装脚本
├── aihub_adapters/
│   ├── __init__.py            # 导出常量、异常与两个 adapter
│   ├── common.py              # BaseHarnessAdapter 状态机、共享 descriptor、digest、异常
│   ├── dsh.py                 # DshHarnessAdapter
│   └── openhands.py           # OpenHandsHarnessAdapter
└── tests/
    ├── support.py             # 本地模型 stub、fake DSH、临时 DSH_HOME/profile、进程探测辅助
    ├── test_adapter_contract.py
    ├── test_dsh_adapter.py
    ├── test_dsh_real.py
    ├── test_dsh_real_failures.py
    ├── test_openhands_adapter.py
    ├── test_openhands_hardening.py
    ├── test_openhands_tool_flow.py
    └── test_state_machine_hardening.py
```

- 当前 `tests/` 共 8 个文件、50 项 unittest（2026-12-17 discovery）：`test_adapter_contract.py` 8、`test_dsh_adapter.py` 12、`test_dsh_real.py` 2、`test_dsh_real_failures.py` 4、`test_openhands_adapter.py` 4、`test_openhands_hardening.py` 11、`test_openhands_tool_flow.py` 1、`test_state_machine_hardening.py` 8。
- `aihub_adapters/__init__.py` 导出 `ADAPTER_VERSION`、`LOGICAL_HARNESS_ID`、`TASK_KINDS`、`INPUT_SCHEMA`、`OUTPUT_SCHEMA`、`CAPABILITY_TAGS`、`HarnessAdapterError`、`HarnessConflictError`、`HarnessConfigurationError`、`DshHarnessAdapter`、`OpenHandsHarnessAdapter`。
- 本目录没有 `pyproject.toml` 或安装元数据，不打包发行；调用方需将 `ops/aihub-adapters` 加入 `sys.path`（测试还会加入 `ops/aihub-harness-contract` 和 `tests`）。`common.py` 在 `import harness_contract` 失败时会回退到同级目录 `../aihub-harness-contract`。
- 导入 `aihub_adapters` 只需要 Python 标准库。`dsh.py` 只通过子进程调用 dsh CLI 并解析 NDJSON，不导入 DSH/Node 模块；`openhands.py` 在执行路径内用 `importlib` 懒加载 OpenHands SDK（见第 7 节）。

## 3. 稳定共享 descriptor

`common.leaf_descriptor()` 为两个后端生成相同的调度视图；`harness_id` 是逻辑身份，`backend` 与 `implementation_digest` 只用于实现审计：

| 字段 | 值 / 语义 |
|---|---|
| `harness_id` | `aihub.leaf.coding.v1`（两个 backend 相同） |
| `contract_version` | `aihub.harness.v1` |
| `task_kinds` | `("leaf_coding_task",)` |
| `input_schema` | `aihub://schemas/leaf-coding-task-input/v1` |
| `output_schema` | `aihub://schemas/leaf-coding-task-output/v1` |
| `capability_tags` | `("coding-agent", "local-workspace", "text-output")` |
| `backend` | `"dsh"` 或 `"openhands"`；不属于 `scheduler_view` |
| `implementation_digest` | `sha256:<64 位十六进制>`；不属于 `scheduler_view` |
| `notes` | 供审计的版本/配置说明，例如 `AIHub leaf adapter for DSH headless CLI; dsh_version=0.3.0-rc.2; profile=headless; adapter=0.1.0` |

- `ADAPTER_VERSION = "0.1.0"`。
- DSH 默认 digest 由 `("aihub-adapters:dsh", "0.1.0", profile, version)` 计算；`version` 来自 `<dsh_bin> --version` 输出的第一行（超时或失败记为 `unavailable`）。`notes` 含 `dsh_version`、`profile` 和 adapter 版本。
- OpenHands 默认 digest 由 `("aihub-adapters:openhands", "0.1.0", version)` 计算；`version` 来自已安装发行包的 `importlib.metadata.version("openhands-sdk")`（缺失记为 `unavailable`）。`notes` 含 `openhands_sdk_version` 和 adapter 版本。
- 两个 adapter 都接受 `implementation_digest=` 显式固定审计 digest；此时跳过版本探测，`notes` 标记 `implementation_digest=explicit`。
- `scheduler_view` 只包含 `harness_id`、`task_kinds`、`capability_tags`、`input_schema`、`output_schema`；切换 `backend` 或 `implementation_digest` 不改变调度视图，替换兼容性由 `assert_replacement_compatible` 检查（测试覆盖双向替换、digest 变化以及删除/修改稳定字段的拒绝）。

## 4. 输入契约、幂等与冲突

`start(task)` 的输入与校验：

- `task` 必须是 `TaskEnvelope`；否则抛 `ContractViolation`。`TaskEnvelope` 自身会校验 `contract_version == "aihub.harness.v1"`、非空 `task_id`/`idempotency_key` 以及 `input` 为 mapping。
- `task.task_kind` 必须是 `leaf_coding_task`，否则抛 `ContractViolation`。
- `task.input` 必须包含非空字符串字段 `prompt`（`{"prompt": "..."}`）；缺失、空串、纯空白、非字符串都抛 `ContractViolation`。
- 整个 `input` 必须是 JSON 可序列化对象；不可序列化（例如含自定义对象）抛 `ContractViolation`。
- 当前只把 `input["prompt"]` 传给后端；其它 input 字段不转发，但会参与规范化 input 的幂等比较。`TaskEnvelope.deadline_unix_s` 在两个 adapter 中都**不读取、不执行**；`TaskEnvelope.budget_usd` 仅在 OpenHands adapter 中作为 SDK `Conversation(max_budget_per_run=...)` 的单次 run 预算上限透传（见第 7 节），DSH 不读取；两者都不参与幂等规范化，也没有跨 run 的预算账本、租约、fencing 或强制终止。
- 规范化 input 是 `json.dumps(input, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`；不包含 `deadline_unix_s`/`budget_usd`。
- `start()` 入口对 `input` 做一次 JSON 深拷贝快照（`json.dumps`/`loads`，`ensure_ascii=False`）；校验、规范化与已保存的 task 都基于该快照，调用方之后修改原 mapping 不影响已启动任务。

幂等与冲突语义（进程内、线程安全）：

| 情形 | 行为 |
|---|---|
| 同一 `task_id`，且 `idempotency_key`、`task_kind` 与规范化 `input` 全部相同 | 返回已有 `run_id`，不再次启动后端；并发相同 `start()` 共享同一个 run |
| 同一 `task_id`，但 `idempotency_key`、`task_kind` 或规范化 `input` 任一不同 | 抛 `HarnessConflictError`（不返回已有 `run_id`，也不会把新 key 绑定到该 task） |
| 新 `task_id` 复用已被其他 task 绑定的 `idempotency_key` | 抛 `HarnessConflictError` |
| `events(run_id)` / `result(run_id)` / `cancel(run_id)` 使用未知 `run_id` | 抛 `KeyError` |

`run_id` 格式为 `dsh-<uuid hex>` 或 `openhands-<uuid hex>`。幂等记录与 run 状态只保存在 adapter 实例内存中：进程重启后全部丢失，新建 adapter 实例（包括切换 backend）也不会共享，且不做跨进程协调；它不是带持久证据的 exactly-once 机制。

## 5. 事件、结果、取消与终态不可变

- **事件**：`events(run_id)` 返回 `RunEvent` 元组快照。同一 run 的 `seq` 从 0 开始严格连续递增；并发追加由实例锁串行化，`seq` 保持连续且唯一。首个事件是 `started`，随后是 `progress`，终态事件为 `completed` / `failed` / `cancelled`。每个 `payload` 都是 JSON 原生值（字符串、数字、布尔、null、数组、对象）的独立副本，不允许 SDK 对象进入；每次 `events()` 返回深拷贝，调用方修改返回的 payload 不会影响已存事件。
- 当前 adapter 只发出 `started`、`progress`、`completed`、`failed`、`cancelled`。不发出 `approval_required` 或 `artifact`；`HarnessResult.artifacts` 当前恒为空元组。没有产物上传/登记路径。
- **结果**：`result(run_id)` 会阻塞直到 run 到达终态；如构造时设置 `result_timeout_s`，超时抛 `TimeoutError`。终态 `status` 为 `succeeded`、`failed` 或 `cancelled`；成功时 `error` 为 `None`，失败时 `error` 非空。`output` 是 JSON 对象，当前可包含 `backend`、`backend_run_id`、`text`、`execution_status`、`reason` 等后端字段；每次 `result()` 返回独立深拷贝（`output` 被深拷贝），修改返回值不影响已存结果。
- **终态不可变与原子写入**：状态转换在实例锁内串行化。`_finish` 先校验 `status`（只接受 `succeeded`/`failed`/`cancelled`）并对 `output` 做 JSON 深拷贝/序列化，全部成功后才写入终态事件、结果与 `done`；非法 status 或不可 JSON 序列化的 payload 会抛错，不会留下“有终态事件但无终态结果”的半状态。并发 `_finish` 只有第一个生效，后续为 no-op；首次写入终态后，后续 `_finish`、事件追加与 `cancel` 都是 no-op，`events()`/`result()` 重复读取返回同一快照内容（测试在成功、失败、取消路径及并发 finish 上断言；终态后重复 `start` 也返回同一 `run_id` 且不再触发后端）。
- **取消与竞争**：对运行中的 run，`cancel(run_id)` 记录取消请求并调用后端停止；对已终态 run 直接返回 `None`。终态由 worker 决定；基类 `_finish` 只写入调用方显式给出的终态，不因取消请求自动改写状态或清空 `error`；是否进入 `cancelled` 由各 adapter worker 判定并显式传入。**自然完成优先于竞争到达的取消**：DSH 返回码为 0 且收到 `final` 且 `final.reason.kind == "completed"` 时判成功，OpenHands `execution_status == "finished"` 时判成功，即使此前已调用 `cancel()`；只有没有完成结果且取消请求已记录时才判 `cancelled`（OpenHands 还需 `execution_status` 为 `paused`/`cancelled`）。取消钩子抛出的异常只记录在内部 backend 状态，不伪造结果。
- **失败归一化**：启动/执行异常不会伪造成功；缺失 DSH 可执行文件、未知或非法 DSH profile、无法连接本地模型 stub、OpenHands SDK 不可用、`agent_factory` 抛错、缺少 OpenHands 模型配置、Conversation 构造/`arun()` 抛错等情况都产生 `failed` 终态与 `error` 文本（已请求取消时按取消规则归一）。

## 6. DshHarnessAdapter（DSH headless CLI）

```python
DshHarnessAdapter(
    workspace, *,
    dsh_bin="dsh", profile="headless", dsh_home=None,
    env=None, inherit_env=True, launcher_args=(),
    permission_mode=None, approval_policy="never", add_dirs=(), extra_args=(),
    implementation_digest=None, result_timeout_s=None, cancel_grace_s=2.0,
)
```

- `workspace` 必须是已存在的目录（构造时解析为绝对路径），作为子进程 `cwd`。`dsh_bin` 默认 `dsh`（按 PATH 查找），可用绝对路径，例如 `/opt/dsh/app/node_modules/.bin/dsh`。`launcher_args` 放在 `--profile` 之前，`extra_args` 放在权限参数之后、`-` 之前。
- 实际启动命令为：

```text
<dsh_bin> [launcher_args...] --profile <profile> --json \
  [--approval-policy <approval_policy>] \
  [--permission-mode <permission_mode>] \
  [--add-dir <resolved-dir> ...] \
  [extra_args...] -
```

  prompt 通过 stdin 写入；末尾 `-` 是 DSH headless 从 stdin 读取任务文本的公开约定。`--approval-policy` / `--permission-mode` / `--add-dir` 与 `--json` 均为公开 `dsh --profile headless --help` 列出的 CLI 参数。这些标志只是透传：adapter 不实现审批流程，也没有 `approval_required` 事件。
- `profile` 默认 `headless`；adapter 不创建 profile，也不检查 profile 名。profile 不存在或非法时由 DSH 报错，子进程失败被归一化为 `failed`（测试覆盖 `../escape` 与不存在的 profile）。`dsh_home` 设置时，将其解析为绝对路径并强制写入子进程 `DSH_HOME`；不传时沿用有效环境中的 `DSH_HOME` 或 DSH 自身默认。隔离运行应显式传 `dsh_home`，并使用独立的环境与 `profiles/<profile>` 配置。
- 环境隔离：`inherit_env=True`（默认）时从当前进程环境复制后合并 `env`；`inherit_env=False` 时从空环境开始再合并 `env`。`dsh_home` 最后覆盖 `DSH_HOME`。真实 DSH 测试使用 `inherit_env=False`、临时 `DSH_HOME`、临时 workspace，并在临时 profile 的 `cordis.patch.yml` 中把模型 provider 指向本地 `127.0.0.1` stub；不会使用真实模型凭据。
- **秘密环境值脱敏（尽力而为）**：从有效子进程环境中收集变量名包含 `KEY`、`TOKEN`、`SECRET` 或 `PASSWORD` 且值长度 ≥ 6 的值（最长优先），在事件 payload、成功 `text`、错误文本、stderr 与 `parse_error` 中替换为 `[REDACTED]`。这是防止配置泄漏的尽力措施，不是通用 DLP：短值、变量名不含这些标记的值，以及模型/后端自行输出的其它敏感内容不在保证范围内；脱敏不影响子进程实际收到的环境。
- `approval_policy` 默认 `"never"`；设为 `None` 则不传 `--approval-policy`。`permission_mode` 默认 `None`，仅显式设置时传 `--permission-mode`。`add_dirs` 的元素解析为绝对路径并逐个传 `--add-dir`。adapter 不传 `--session-id`，也不尝试恢复/继续既有 DSH session。
- 版本探测在构造时执行 `<dsh_bin> [launcher_args...] --version`（5 秒超时，取输出第一行）；探测失败只把版本记为 `unavailable`，不阻止构造。
- 子进程以 UTF-8、行缓冲、`start_new_session=True` 启动；stdout 按 NDJSON 逐行解析：

| DSH stdout `type` | 归一化处理 |
|---|---|
| `session` | 记录 `sessionId` 为 `backend_run_id`，发出 `progress`（`phase=session`、`session_id`、`cwd`） |
| `text` / `thinking` | 发出 `progress`，带 `stream` 与 `text` |
| `status` | 发出 `progress`，带 `phase` 及出现的 `turn`、`step`、`reason`、`usage` |
| `tool_call` / `tool_result` | 发出 `progress`，带 `tool`、`call_id`、`input` 或 `call_id`、`status`、`result`、`error` |
| `error` | 记录错误文本并发出 `progress` |
| `final` | 保存用于终态判定，不转成 `progress` |
| 其它/未知类型 | 以 `progress` + `raw` 保留原始 JSON 对象 |

  无法解析或非对象的 stdout 行只记录到内部 `parse_error`，被跳过，不会伪造终态；stderr 单独排空（最多保留 400 行）仅用于失败时的错误信息。
- 成功条件严格为：返回码为 0 **且** 收到 `final` 事件且 `final.reason.kind == "completed"`。成功时 `output` 包含 `backend="dsh"`、`backend_run_id`（sessionId）、`reason` 与 `text`（`final.text` 或空串）。该条件成立时即使已请求取消也判 `succeeded`；否则若已请求取消则判 `cancelled`，不再进入错误提取。失败时错误文本按 `final.reason.error.message` → 流内 `error` → stderr 尾部（最多 4000 字符）→ `final.reason.kind` → 退出码的顺序提取；没有 `final` 不会算成功。
- 取消/子进程清理：`start()` 后、子进程创建前收到取消的 run 不会启动 DSH，直接判 `cancelled`。运行中取消对独立进程组发 SIGTERM，在 `cancel_grace_s`（默认 2.0 秒）后发 SIGKILL；`finally` 中兜底清理进程组（leader 已退出时对残留后代发 SIGKILL）；leader 退出后 stdout 最多再排空 0.5 秒，持有管道的后代不会阻塞完成；返回终态前等待子进程退出并回收进程组（测试覆盖 fake 进程被杀、后代持管道仍能完成、真实 DSH 失败路径无残留进程）。

## 7. OpenHandsHarnessAdapter（OpenHands Software Agent SDK）

```python
OpenHandsHarnessAdapter(
    workspace, *,
    agent_factory=None, implementation_digest=None,
    result_timeout_s=None, persistence_dir=None, max_iteration_per_run=500,
    cancel_grace_s=5.0,
)
```

- `workspace` 必须是已存在的目录，作为 SDK `Conversation` 的本地工作区路径。
- **懒加载**：导入 `aihub_adapters`、构造 `OpenHandsHarnessAdapter` 以及调用 `describe()` 都不会导入 `openhands`；只有执行任务时 `_load_sdk()` 才用 `importlib.import_module` 导入公开 API：`openhands.sdk` 的 `Agent`、`Conversation`、`LLM`、`Tool`，`openhands.tools.terminal.TerminalTool`，以及 `pydantic.SecretStr`。SDK 不可用时 run 以 `failed` 结束（错误含 `OpenHands SDK unavailable`），不会影响包导入或其它 adapter。
- **离线环境默认值**：在导入 SDK 之前用 `os.environ.setdefault` 设置 `LITELLM_LOCAL_MODEL_COST_MAP=True` 与 `OPENHANDS_SUPPRESS_BANNER=1`（已有值不会被覆盖；测试命令也显式设置）。
- **预算透传（单次 run SDK 上限）**：若 `TaskEnvelope.budget_usd` 是有限数值（契约保证非负），则作为 `Conversation(max_budget_per_run=...)` 传给 SDK；正值直接透传，`<= 0` 映射为最小正数 `1e-9`；`None`、非数值或非有限值不传。该值不进入幂等规范化、不写事件/descriptor，也没有跨 run 的 `BudgetLedger`、租约、fencing 或硬性终止对账；DSH adapter 不传递也不执行 `budget_usd`。`deadline_unix_s` 在两个 adapter 中都不读取、不执行。
- **秘密环境值脱敏（尽力而为）**：与 DSH 相同，从执行环境收集变量名包含 `KEY`、`TOKEN`、`SECRET` 或 `PASSWORD` 且值长度 ≥ 6 的值（最长优先），在 progress 事件 payload、成功 `text`、失败 `error` 与 `output` 字段（`_brief` 截断前）替换为 `[REDACTED]`。这是尽力措施：短值、变量名不含这些标记的值以及模型/后端自行输出的其它敏感内容不在保证范围内；OpenHands 不把 `OPENHANDS_API_KEY` 写入 descriptor、事件或结果，也不对对话文本做通用秘密扫描，脱敏不影响 SDK 实际收到的环境或凭据。
- **Agent 配置**：
  - 传入 `agent_factory` 时，执行路径调用 `agent_factory(task)`（参数是 `TaskEnvelope`），返回值作为 `Conversation` 的 agent；此时不要求环境变量模型配置（OpenHands SDK 仍需已安装，因为执行路径在调用 factory 前加载 SDK）。测试使用该入口注入 OpenHands `TestLLM`。
  - 未传 `agent_factory` 时，读取进程环境变量 `OPENHANDS_MODEL` 与 `OPENHANDS_API_KEY`（必需），以及可选的 `OPENHANDS_BASE_URL`；构造 `LLM(model=..., api_key=SecretStr(...), num_retries=0, [base_url=...])` 和 `Agent(llm=..., tools=[Tool(name=TerminalTool.name)])`。环境变量在执行任务时读取，不满足时 run 以 `failed` 结束，错误文本包含 `OpenHands adapter requires agent_factory or OPENHANDS_MODEL and OPENHANDS_API_KEY`。adapter 不把 API key 写入 descriptor、事件或结果，也不做重试或回退。
- 每个 run 使用独立守护线程和新建的 asyncio 事件循环。创建 `Conversation(agent=..., workspace=str(workspace), callbacks=[...], visualizer=None, delete_on_close=False, max_iteration_per_run=..., [persistence_dir=...], [max_budget_per_run=...])`，调用 `conversation.send_message(prompt)`，再 `await conversation.arun()`；无论成功、失败、取消或异常，`finally` 都会调用 `conversation.close()`。worker 退出前会取消残留异步任务并在 1 秒上限内等待其收尾（吞掉 `CancelledError` 的任务不会阻塞退出）、对 `shutdown_asyncgens()` 与 `shutdown_default_executor()` 各施加 5 秒上限，最后关闭事件循环；若 worker 结束仍无终态（例如取消与收尾竞争），会按取消请求补写 `cancelled`，否则写 `failed`（`OpenHands worker stopped without a terminal result`）。
- SDK 回调事件归一化为 `progress`：

| SDK 事件类名 | `payload` 字段 |
|---|---|
| `MessageEvent` | `source`、`role`（来自 `llm_message.role`）与 `text` |
| `ActionEvent` | `source`、`tool_name`、`tool_call_id` |
| `ObservationEvent` / `ObservationBaseEvent` | `source`、`tool_name`、`tool_call_id` 与 `text`（observation） |
| `ConversationErrorEvent` / `AgentErrorEvent` | `source` 与 `error`（取可用的 `error`/`message`/`detail`） |
| 其它事件类 | `backend` 与事件类名 `event`（有 `source` 时附带） |

  payload 固定含 `backend="openhands"` 与事件类名 `event`；文本字段经 `_brief()` 截断（默认 4096 字符，工具名/调用 id 为 256 字符）。回调内部异常被吞掉，避免打断 SDK 执行。
- 终态判定：读取 `conversation.state.execution_status`；仅当其字符串值为 `"finished"` 时判定成功（即使此前已请求取消，自然完成仍保留为 `succeeded`）。成功时 `output` 含 `backend="openhands"`、`backend_run_id`（Conversation id）、`execution_status` 与 `text`（最后一个 `source=agent` 的 `MessageEvent` 文本）。否则仅当已请求取消且状态为 `paused`/`cancelled` 时判 `cancelled`；其余情况从最后的 `ConversationErrorEvent`/`AgentErrorEvent` 提取错误，找不到则使用 `OpenHands conversation ended with execution_status=...`，结果为 `failed`。
- 取消：运行中在事件循环线程设置取消事件，并调用 `conversation.interrupt()`（事件循环运行中时经 `loop.call_soon_threadsafe`，否则直接调用）。取消与 `arun()` 竞争时，`interrupt()` 后最多等待 `cancel_grace_s`（默认 5.0 秒）让 conversation 自然收尾；期间若 `execution_status == "finished"` 仍判成功；宽限到期才取消 `arun()` 任务，并在最多 1 秒的强制等待后判定 `cancelled`（即使 `arun()` 吞掉取消也不会阻塞终态）；`asyncio.CancelledError` 也归为 `cancelled`。无论如何都会关闭 Conversation 并清理事件循环。
- 本 adapter 只使用进程内 SDK `Conversation`；不启动/连接 OpenHands Agent Server，也不使用 Docker 或远程 workspace。

## 8. 版本与源码参考

以下为本机 2026-12-17 核对值；升级或替换前请重新核对版本、commit、许可证与快照哈希。

| 组件 | 本机安装/验证版本 | 源码快照 | 说明 |
|---|---|---|---|
| DSH | `/opt/dsh/app` → `/opt/dsh/app-0.3.0-rc.2`；`dsh --version` = `0.3.0-rc.2`；Node `v24.23.0-linux-x64` | `aihub-vendor/sources/deepseek-harness-d87fa15e.tar.gz`，commit `d87fa15ef2c744cab21b4684eb7bd3d882c36a39`，包版本 `0.3.0-rc.3` | 已安装并测试的是 `0.3.0-rc.2`（developer preview）；vendor 快照较新，**不等同于**已安装/已验证版本。上游 https://github.com/deepseek-ai/deepseek-harness（MIT，按 `SOURCES.md`） |
| OpenHands SDK | `1.71.1`，位于 3FS 复用的 Python 3.12.16 venv | `aihub-vendor/sources/openhands-software-agent-sdk-9df2299e.tar.gz`，commit `9df2299e7174e7cd527bfb5e42c96ee18d3a0584`，`pyproject.toml` 版本 `1.71.1` | 仅验证公开 SDK `Agent`/`Conversation` 路径；未接入 Agent Server。上游 https://github.com/OpenHands/software-agent-sdk（MIT，按 `SOURCES.md`） |
| Python | 系统 `python3` = `3.14.4`；复用 venv = Python `3.12.16` | — | 系统 Python 可运行纯标准库/DSH 测试及使用 fake `Conversation` 的 OpenHands hardening 测试；依赖真实 SDK 的 OpenHands 测试需要在装有 `openhands-sdk==1.71.1` 的 Python 3.12 venv 中运行 |

- DSH 节点二进制路径：本机 `/opt/dsh/node-v24.23.0-linux-x64/bin`（测试辅助在存在时把它加入子进程 `PATH`，否则使用当前 `PATH`）。DSH 源码快照与校验值见 `aihub-vendor/SOURCES.md` / `SOURCES.sha256`。
- OpenHands 复用 venv 的 Python 路径：`/hf3fs-jd/data/tmp/aihub-module-tests-20261216/thorough/openhands_sweagent/openhands-venv/bin/python`（Python 3.12.16；`openhands-sdk` 1.71.1）。该路径依赖 3FS 上已有环境，其他机器可能不存在；可自备 Python 3.12 venv 并安装同一 SDK 版本后替换命令中的解释器路径。
- 上游源码许可与快照清单以 `aihub-vendor/SOURCES.md` 和 `aihub-vendor/SOURCES.sha256` 为准；`d87fa15e` 快照是后续 clone 到的较新 DSH 版本，不能据此声称 adapter 已在 `0.3.0-rc.3` 上验证。

## 9. 离线测试

从仓库根目录执行。测试不配置真实模型凭据；先清除可能存在的 provider 环境变量，再运行：

系统 `python3`（未安装 OpenHands SDK 时，依赖真实 SDK 的 5 项 OpenHands 用例自动跳过；hardening 用例使用 fake Conversation 照常运行）：

```bash
cd /home/mch/ai_hub
env -u OPENHANDS_MODEL -u OPENHANDS_API_KEY -u OPENHANDS_BASE_URL \
    -u DEEPSEEK_API_KEY -u OPENAI_API_KEY -u ANTHROPIC_API_KEY \
  python3 -B -m unittest discover -s ops/aihub-adapters/tests -p 'test_*.py' -v
```

复用的 Python 3.12 + OpenHands SDK 1.71.1 venv（运行包括 OpenHands 用例在内的完整套件）：

```bash
cd /home/mch/ai_hub
env -u OPENHANDS_MODEL -u OPENHANDS_API_KEY -u OPENHANDS_BASE_URL \
    -u DEEPSEEK_API_KEY -u OPENAI_API_KEY -u ANTHROPIC_API_KEY \
    LITELLM_LOCAL_MODEL_COST_MAP=True OPENHANDS_SUPPRESS_BANNER=1 \
  /hf3fs-jd/data/tmp/aihub-module-tests-20261216/thorough/openhands_sweagent/openhands-venv/bin/python \
  -B -m unittest discover -s ops/aihub-adapters/tests -p 'test_*.py' -v
```

也可以使用包装脚本（会按同样内容清除凭据类环境变量并依次运行两个阶段；若 3FS venv 不存在则跳过第二阶段）：

```bash
bash ops/aihub-adapters/run_offline_tests.sh
```

测试夹具与跳过条件：

- 全部测试使用 `ops/aihub-adapters/tests/support.py` 中的本地 OpenAI-compatible stub（`127.0.0.1` 临时端口）、fake DSH 脚本、临时 workspace 与临时 `DSH_HOME`；`test_openhands_adapter.py` 使用 `TestLLM`（以及一个本地 stub LLM 的取消用例），`test_openhands_tool_flow.py` 使用真实 SDK `Conversation` + `TestLLM`。
- `test_state_machine_hardening.py` 与 `test_openhands_hardening.py` 不需要 DSH 可执行文件或 OpenHands SDK：前者用内存 stub adapter 测试共享状态机的并发/原子性，后者通过替换 `_load_sdk` 注入 fake `Conversation` 测试取消宽限/强制取消、竞争终态、残留任务与事件循环有界清理、`Conversation.close()`、budget 透传与秘密环境值脱敏。
- `test_dsh_real.py` / `test_dsh_real_failures.py` 需要 DSH 可执行文件；查找顺序为 `AIHUB_DSH_BIN` → `/opt/dsh/app/node_modules/.bin/dsh` → `PATH` 中的 `dsh`，找不到则跳过。真实 DSH 用例在临时 profile 中把模型指向本地 stub 或关闭的本地端口，不访问外部模型服务。
- 依赖真实 SDK 的 OpenHands 用例（`test_openhands_adapter.py` 4 项 + `test_openhands_tool_flow.py` 1 项）在无法 import `openhands` 时跳过。`test_openhands_tool_flow.py` 使用真实 SDK `Conversation` + `TestLLM` 驱动终端工具调用；需要本机具备 tmux 等终端工具运行环境。
- 验证记录（2026-12-17，本机）：系统 Python 阶段 `Ran 50 tests`、`OK (skipped=5)`（5 项为 `test_openhands_adapter.py` 4 项 + `test_openhands_tool_flow.py` 1 项）；Python 3.12 + `openhands-sdk` 1.71.1 venv 阶段 `Ran 50 tests`、`OK`（无 skipped）；两个阶段退出码均为 0。50 项构成：契约 8、DSH adapter 12、DSH real 2、DSH real failures 4、OpenHands adapter 4、OpenHands hardening 11、OpenHands tool flow 1、状态机 hardening 8。

## 10. 已知限制

- **仅两个叶级 adapter**：当前只实现并验证 DSH headless CLI 与 OpenHands SDK（`Conversation`）两个叶子级 `Harness` 后端；没有 LangGraph、SWE-agent、Omnigent 等其它 harness adapter，也没有多级 harness 编排。
- **仅离线 stub 验证**：没有接入真实 LLM provider，没有真实模型凭据或端到端测试；DSH 真实路径只用本地 OpenAI-compatible stub/关闭端口，OpenHands 只用 `TestLLM`、本地 stub 与 fake `Conversation`。adapter 未验证模型质量、provider 兼容性、生产并发、吞吐或安全评审。
- **不是多级调度/控制面**：未实现 AIHub 任务图、HEFT/CP-SAT 调度、路由、资源画像、证据链、outbox、多级 AIHub 串联、控制面 schema、在线重规划或交付时延基准；AIHub 第 4.8 节仍为设计 N，不能把本目录测试当作交付时延改善证据。
- **未实现审批/预算/lease**：adapter 没有 `approval_required` 事件、审批等待/重放或策略执行；不执行 `TaskEnvelope.deadline_unix_s`，没有 `BudgetLedger`/`ResourceLease`/fencing。`budget_usd` 仅在 OpenHands adapter 中作为 `Conversation(max_budget_per_run=...)` 的单次 run 上限透传（正值透传，`<= 0` 映射为 `1e-9`，非有限/非数值忽略），DSH 不读取；该透传不是跨 run 预算账本、硬性计费约束或拒绝调度依据。DSH 的 `--approval-policy`/`--permission-mode` 只是 CLI 透传（默认 `approval_policy="never"` 只表示不询问）；OpenHands 的 confirmation policy/risk analyzer 未配置。
- **仅本地工作区**：两个 adapter 都在调用方提供的本地目录执行，不做容器/VM/微 VM 隔离、远程 workspace、Agent Server 或网络 egress 控制；DSH 子进程的权限取决于 DSH profile/`--permission-mode` 与宿主用户权限，OpenHands 终端工具也在本机执行。adapter 不对同一 workspace 的并发 run 加锁或隔离，多个 run 同时修改相同文件可能互相干扰；DSH 默认 `inherit_env=True` 会继承调用方环境，需要隔离时应显式使用 `inherit_env=False` 与独立 `DSH_HOME`。
- **无持久化/恢复（幂等为进程内）**：run 注册表、幂等表、事件与结果都在 adapter 实例的进程内存中；进程重启、新建 adapter 实例或切换 backend 后全部丢失，不提供持久幂等、崩溃恢复、重放、跨进程协调或证据持久化。adapter 不恢复 DSH session，也不恢复/迁移 OpenHands Conversation（`persistence_dir` 只传给 SDK）。
- **无 adapter 级 `close()`/shutdown，内存历史无上限**：两个 adapter 只有每 run 的内部清理（DSH 进程组回收；OpenHands 每次 run 的 `Conversation.close()` 与事件循环收尾），没有 `close()`、`shutdown()` 或资源释放 API；run 注册表、幂等表、事件、结果和内部 backend 状态在 adapter 实例生命周期内持续累积，没有容量上限、淘汰或 TTL，长时间运行会无界占用内存。
- **事件映射不完整**：DSH 只解析上述 headless JSON 事件，未知类型放 `raw`，非法行跳过；OpenHands 只对部分 SDK 事件类做结构化映射，文本经 `_brief` 截断。当前不产生 `artifact`/`approval_required`，`artifacts` 为空；本目录没有宣称任何 conformance 分数或完整协议认证。
- **脱敏为尽力而为**：DSH 与 OpenHands 都只替换有效环境中变量名含 `KEY`/`TOKEN`/`SECRET`/`PASSWORD` 且长度 ≥ 6 的值；OpenHands 在事件 payload、成功 text、错误与 output 字段中使用同一规则。短值、其它命名或模型/后端自行输出的秘密不会被自动脱敏；OpenHands 不把 API key 写入 descriptor/事件/结果，但不对对话文本做通用秘密扫描。
- **版本脆弱性与未验证快照**：已安装并测试的 DSH 为 `0.3.0-rc.2`（developer preview），vendor 快照 `d87fa15e`（`0.3.0-rc.3` 系列）更新且**未验证**；OpenHands 仅在 `1.71.1` 验证。CLI flags、NDJSON 字段或 SDK 事件类变化都可能导致解析失效，替换前需重新跑测试并固定版本/digest。3FS 上的 Python 3.12 venv 路径是本机既有环境，不保证其他机器可用。
- **凭据**：仓库和测试不包含真实凭据；`OPENHANDS_API_KEY` 仅作为运行时环境变量名出现。真实模型运行需要调用方自行提供凭据与预算控制，且不在当前验证范围内。

## 相关文档

- [Harness 契约与替换兼容性](../aihub-harness-contract/README.md)
- [AIHub 集成方案与 §4.8 边界](../aihub-integration/README.md)
