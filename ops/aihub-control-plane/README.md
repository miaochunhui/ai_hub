# AIHub P1 最小控制面（ops/aihub-control-plane）

**状态（2026-12-17）**：P1 最小控制面回路已实现并在本机离线验证：`python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v` 运行 **333 项全部通过**（`Ran 333 tests in 131.285s`、`OK`，无跳过；2026-12-17 18:11:23–18:13:45 +08:00 最终复核，证据 `/hf3fs-jd/data/tmp/aihub-p1-20261217/P1_FINAL3_EVIDENCE.md`）。实现包含七类 schema、DAG 编译/硬过滤/能力匹配/确定性基线策略、BudgetLedger/ResourceLease fencing/ApprovalGate/IdempotencyStore、结构化验收评估与 HarnessRegistry、追加式 EvidenceSink 与本地 OTel 兼容 trace 元数据、ExecutionEngine SPI + Temporal 适配器、最小控制面循环，以及基于本机 SQLite 的 StateStore/DurableControlPlane 恢复层；并包含最终复核修复的恢复层证据/治理对账、Temporal 已完成/已拒绝/冲突路径的审批重启重放/冲突与持久全局幂等键绑定、预算币种/最小单位一致性校验。已知限制（R1，未修复）：审批已批准后被取消的 Temporal workflow 在全新 engine 实例上丢失持久审批决定（详见 §7.2/§9）。

**边界（先读）**：
- 仅有 P0 叶子 adapter（`ops/aihub-adapters/` 的 DSH/OpenHands）与 P1 最小控制面；**不是**生产级多级调度器，**没有**生产 HA、吞吐、多节点、TLS/认证或多租户验证。
- P2 未实现/未证明：没有 HEFT、oracle/lower-bound、CP-SAT 或配对交付时延基准；不能声称交付时延改善。
- 无真实模型凭据、无外部网络/生产服务操作；DSH 端到端测试只用本地 OpenAI-compatible stub 与隔离的 `DSH_HOME`。
- Temporal 只验证单机 `temporal server start-dev --db-filename <sqlite>` + 本地 worker；`start-dev` 不是生产部署；Hatchet 未运行（见第 7 节 preflight 阻塞）；AGT（Agent Governance Toolkit）未集成。
- `ControlPlane`/`DurableControlPlane` 目前通过 `Harness` 协议直接调用注入的实现；`ExecutionEngine` SPI（含 Temporal）尚未接入该循环，二者是并列组件。
- 公开 AIHub 总览与交接子页已于 2026-12-17 同步更新：页面写明 P1 最小控制面已实现并离线验证，同时 §4.8 的完整生产级多级调度器、在线重规划与配对交付时延仍为设计 N（未实现/未测量）；`harness-multilayer-module/module.json` 版本已升至 `2026-12-17.6`。

## 1. 模块与文件

| 文件 | 职责 |
| --- | --- |
| `aihub_control_plane/schemas.py` | 七类冻结 schema、canonical JSON、SHA-256 指纹与错误体系 |
| `aihub_control_plane/scheduler.py` | DAG 编译、能力匹配、硬过滤、`capability_greedy`/`round_robin` 基线、decision/evidence/dispatch plan |
| `aihub_control_plane/governance.py` | `BudgetLedger`、`ResourceLease`、`ApprovalGate`、`IdempotencyStore` |
| `aihub_control_plane/acceptance.py` | 结构化验收谓词解析与评估、`AcceptanceEvaluator` |
| `aihub_control_plane/registry.py` | `HarnessRegistry`（逻辑 harness 注册/替换/生命周期，不导入实现） |
| `aihub_control_plane/evidence.py` | `EvidenceSink`、事件游标、脱敏、JSONL 持久化、W3C/OTel 兼容本地 trace/span |
| `aihub_control_plane/engine.py` | provider-neutral `ExecutionEngine` SPI、`WorkflowSpec`/`ExecutionRecord`、`InMemoryExecutionEngine` |
| `aihub_control_plane/temporal_engine.py` | Temporal 适配器（条件导入 `temporalio`） |
| `aihub_control_plane/state_store.py` | SQLite 持久状态、fingerprint 校验、治理快照恢复、dispatch CAS、trace 持久化 |
| `aihub_control_plane/control_plane.py` | `ControlPlane` 最小 submit/run 循环 |
| `aihub_control_plane/control_plane_recovery.py` | `DurableControlPlane`：持久尝试日志、未知结果 fail-closed、reconciliation、只读重试 |
| `aihub_control_plane/__init__.py` | 仅导出 schema 层符号；其余组件从子模块导入 |

依赖约束：除可选引擎 SDK 外只用 Python 标准库、同级 `ops/aihub-harness-contract`（契约版本 `aihub.harness.v1`）与 P1 schema；schema/scheduler/governance/acceptance/registry/evidence/control-plane 不导入 provider SDK 或 adapter。`temporal_engine.py` 是唯一导入 `temporalio` 的模块，且在缺少 `temporalio` 的系统 Python 中仍可导入（真实运行需 3FS 上的 Python 3.12 venv）。import 边界由测试强制检查。

## 2. P1 schemas（七类）

七类 schema 均为 `@dataclass(frozen=True)`，可 JSON 序列化，带 `schema_version`，提供 `to_dict()`/`from_dict()` 与确定性的 `fingerprint`（对 canonical JSON 做 SHA-256，格式 `sha256:<64 位小写 hex>`）。

| Schema | `schema_version` | 关键内容 |
| --- | --- | --- |
| `EndpointResourceProfile` | `aihub.endpoint_resource_profile.v1` | 逻辑 harness/endpoint/backend、`max_concurrency`、币种与最小单位、每次运行成本、`harness_contract_version`、capability tags、p50/p95 延迟 |
| `SubtaskContract` | `aihub.subtask_contract.v1` | task/subtask、`task_kind`、输入、非空验收标准字符串、必填 `VerifierMetadata`、依赖、deadline、预算（金额+币种+最小单位三者一致） |
| `ScheduleDecision` | `aihub.schedule_decision.v1` | `scheduled`/`deferred`/`rejected`、原因、策略/估计器版本、选中的 endpoint、evidence 指纹、replan 轮次 |
| `PlanEvidence` | `aihub.plan_evidence.v1` | evidence id、plan 版本、决策集合、预算账本/lease/审批指纹、replan 上限、`exploration_enabled` |
| `ResourceLease` | `aihub.resource_lease.v1` | lease/task/holder/resource、严格单调 fencing token（>=1）、获取/到期时间 |
| `BudgetLedger` | `aihub.budget_ledger.v1` | task/currency/最小单位、limit、reserved、spent；不变量 `reserved + spent <= limit` |
| `ApprovalEvent` | `aihub.approval_event.v1` | approval id/task/seq/state/actor/action 指纹/时间/原因/前序事件指纹；状态链校验 |

`VerifierMetadata` 是 `SubtaskContract.verifier` 的嵌套结构：`verifier_id`/`verifier_version`、`kind`（`command`/`test_suite`/`rubric`/`human`/`schema`）、`entrypoint`、正 `timeout_s`、`deterministic`、JSON `parameters`。

验证与 round-trip：
- 必填字段缺失、未知字段、错误 `schema_version`/`harness_contract_version`、非法类型/范围/币种/指纹、非有限数或不可 JSON 化值均拒绝并抛具体错误类型（`MissingFieldError`、`UnknownFieldError`、`SchemaVersionError`、`FingerprintMismatchError`、`LeaseFencingError`、`ApprovalAuditError` 等）。
- `from_dict` 拒绝未知字段与错误版本并重建对象；`to_dict` 往返保持内容与指纹稳定。
- `ApprovalEvent.follows` 校验 seq+1、前序指纹与状态迁移；状态为 `pending`/`approved`/`denied`/`revoked`/`expired`，迁移仅 `pending -> approved|denied|expired`、`approved -> revoked|expired`，其余终态。
- `canonical_json`（键排序、紧凑分隔符、拒绝 NaN/Infinity）与 `compute_fingerprint`/`verify_fingerprint` 支持跨进程重放比对；`assert_fencing_token_monotonic` 拒绝不递增 token。
- 冻结的 `SubtaskContract` 没有 approval/isolation/resource 字段：控制面用 `SubtaskOptions` 传 `approval_class`/`workspace_ref`/重试策略/requirements，scheduler 用 `SchedulingRequirements` 传 capability/schema/isolation/资源约束。

## 3. Scheduler（确定性 baseline）

`scheduler.py` 只依赖标准库、`schemas` 与 `harness_contract` 的调度面类型。

- **DAG 编译** `compile_subtask_dag`：校验重复 subtask_id、缺失依赖、循环依赖、空/重复依赖，返回字典序确定性的拓扑序（Kahn + 最小堆，与输入顺序无关）、`subtask_digests`、`input_digest`、`graph_digest`（`aihub.subtask_dag.v1`）。
- **能力匹配** `match_capabilities`/`capability_matching`：只读取 `HarnessDescriptor.scheduler_view` 的 capability tags/task kinds；提供 `tag_vocabulary` 时未知必需 tag 直接 fail-closed；`backend`/`implementation_digest`/`notes` 仅进入 descriptor snapshot digest，从不作为过滤谓词。
- **硬过滤** `hard_filter_endpoints`：对每个 profile 绑定的 endpoint 记录逐项 `RejectionReason`（机器可读 code）。谓词包括契约版本、task_kind、必需 capability tags、input/output schema、profile enabled/healthy、`max_concurrency` 与 active runs、isolation/`network_egress`/`workspace_locality`/required_profile_tags（未知资源约束 fail-closed）、非空验收标准与 verifier、deadline 未过期且可行、预算币种/最小单位匹配；可传入上一版 descriptor 检查替换兼容性。`eligible = 无任何 rejection`。**预算谓词口径**：若 subtask 声明 `budget_limit_minor_units`，要求 `budget_currency=USD` 且所选 profile 的 `currency` 与 `currency_minor_unit` 完全一致（否则拒绝，不做跨最小单位 1:1 预占）；仅当 `require_budget_cap=True` 或显式声明 `budget_cap_usd` 时才要求预算上限存在且换算为 USD 后 `>0`；未要求上限时允许未设预算或 `budget_limit_minor_units=0`（零预算可通过硬过滤，`TaskEnvelope.budget_usd` 为 `0.0` 或 `None`；已设预算的 subtask 若 profile 单次成本 `>0` 且预占超过可用额度，仍会在派发前 fail-closed，未设预算的 subtask 不预占）。
- **基线策略** `schedule_baseline` 仅支持两种确定性策略（不是 HEFT/oracle）：
  - `capability_greedy`（policy version `aihub.scheduler.capability_greedy.v1`）：descriptor capability tag 数量最多优先，再按 profile 每次运行成本、p50 延迟、endpoint/profile/harness id 排序。
  - `round_robin`（`aihub.scheduler.round_robin.v1`）：按排序后的 endpoint 顺序轮转，跳过被硬过滤（含容量耗尽）的候选。
- 容量按依赖 wave 建模：wave 为最长依赖路径深度，每个 endpoint/profile 每 wave 最多分配 `max_concurrency - 外部 active_runs` 个任务；依赖未成功调度的任务为 `deferred/dependency_unresolved`，仅容量不足为 `deferred/max_concurrency_exhausted`，其他无可用候选为 `rejected`。默认 `exploration_enabled=False`。
- **证据**：每个任务生成 `ScheduleDecision`（`reason` 是完整 JSON 载荷，内嵌 graph/input/subtask digests、策略/估计器版本、wave、候选集、逐项拒绝原因、选中项与 attempt 信息；因为冻结的 `ScheduleDecision` 没有专用字段）；整次调度生成 `PlanEvidence`（带决策、预算账本/lease/审批指纹与 replan 字段）。`replan_round`/`replan_limit` 只做记录，**没有在线重规划控制器**。
- **DispatchPlan**：确定性 attempt task id `<subtask_id>:a<attempt_no>` 与 idempotency key（`aihub.idempotency.v1`，对 task graph id、`task_id`、`subtask_id`、attempt number、输入摘要、契约版本做 SHA-256），信封字段为 `task_id`、`task_kind`、`contract_version=aihub.harness.v1`、JSON input、`idempotency_key`、`deadline_unix_s`（来自 subtask deadline）、`budget_usd`（由预算上限推导；零预算为 `0.0`，未设预算为 `None`）。

## 4. Governance

- **`BudgetLedger`**（线程安全）：按 `(task_id, currency)` 开账本并记录 `currency_minor_unit`；所有金额为指定币种的最小单位整数，不同币种账本相互独立，不做汇率或最小单位换算。`reserve` 预占、`release` 释放、`commit` 按实际金额结算、`settle_fallback` 显式按预占额兜底、`settle` 只接受显式实际金额或 `fallback=True`（拒绝静默结算为 0）、`charge` 直接记账。超额预占/扣费、未知 reservation、冲突复用 settlement key 均抛类型化错误且不静默修改；保留仅追加事件日志与带指纹的 `snapshot()`。
- **`ResourceLease`**：按资源引用授予独占 lease；每次 acquire 为同一资源签发严格递增 fencing token（并接入 `assert_fencing_token_monotonic`）。validate/renew/settle 要求当前 token 与活动且未过期的 lease；release/cancel 对已过期 lease 可返回幂等终态回执，但所有操作都先校验当前 token，旧 token 一律拒绝。到期可惰性/显式标记；release/cancel/settle 生成幂等终态回执，重复调用返回同一回执。
- **`ApprovalGate`**：按 `(task_id, canonical task digest, policy_version)` 建键，请求绑定 task digest 与 policy version；事件是 `ApprovalEvent` 的指纹链，支持 request/approve/reject/deny/expire/revoke/authorize/require_approved/wait_for_decision。决策一次性，重复/冲突决策拒绝，自审批拒绝，过期自动转 `expired`，被拒（schema 状态 `denied`）与过期是终态。
- **`IdempotencyStore`**：一个 key 只能绑定一个 task_id 和一个 canonical payload 指纹；dispatch 是从 `pending` 到 `dispatched` 的 CAS，第二次 dispatch 抛 `DuplicateDispatchError`；重试必须新 task_id + 新 key，否则 `IdempotencyConflictError`。同样提供事件日志、带指纹快照与恢复。
- 以上管理器的 JSON 快照可由 `StateStore` 持久化/恢复（见第 8 节），恢复失败或指纹不符 fail-closed。

## 5. Acceptance evaluator 与 HarnessRegistry

`acceptance.py`：
- 验收标准是结构化谓词：`selector` 为对 `HarnessResult.output` 的小型 JSONPath 风格路径（如 `text`、`$.result.items[0].score`、`$['key']`），可加 `artifact_ids`（只检查 `HarnessResult.artifacts` 中是否存在，不读实时工作区）。操作符：`eq/ne/gt/gte/lt/lte/exists/not_exists/in/not_in/contains/not_contains`（支持别名）；每个 criterion 有 `criterion_id`、`required`、evaluator 名/版本，`required=true` 的标准必须通过。
- 无 selector 的 artifact-only 标准只允许 `exists`。P0 adapter 当前 `artifacts=()`，任何依赖 artifact 的标准因此 fail-closed。
- verdict：`harness_status=succeeded` 且没有失败必需标准和缺失必需 artifact -> `accepted`；`succeeded` 但有失败标准/缺失 artifact -> `acceptance_failed`（任务失败而非 harness 失败）；`failed -> harness_failed`；`cancelled -> cancelled`。`AcceptanceVerdict` 含 result/criteria 摘要、逐项评估、失败标准/缺失 artifact、内容寻址的 `evidence_id`，可 `to_dict`/`from_dict`。
- `AcceptanceEvaluator.evaluate` 按 `(task_id, run_id, evaluator_version)` 幂等存储；相同输入重放返回原 verdict，不同输入复用同一 key 抛 `AcceptanceConflictError`。
- `SubtaskContract.acceptance_criteria` 在控制面内必须是“每个字符串为一个 JSON object 编码的结构化谓词”；自由文本标准在 `ControlPlane.submit` 阶段被拒绝，不会静默当作通过。注意：`VerifierMetadata` 在 schema/调度层必填并校验，但 **P1 控制面循环不执行 verifier 的 `entrypoint`**；验收只对 `HarnessResult` 做结构化谓词评估。

`registry.py`：
- `HarnessRegistry` 以稳定逻辑 `harness_id` 保存 descriptor 不可变快照与不透明的 `implementation_ref`；不导入、不调用、不实例化实现。
- `register`/`update`/`disable`/`enable`/`remove`/`resolve`/`descriptor`；替换必须通过 `assert_replacement_compatible`（保留 `harness_id`、契约版本、input/output schema、原有 task kinds/capability tags），不兼容替换拒绝；disabled/removed/unknown fail-closed。
- 每次注册有完整 descriptor 快照摘要（包含 backend/implementation_digest/notes，backend 替换可见于证据）和仅调度面字段的 scheduler-view 摘要；历史保留 revision。

## 6. Evidence sink 与本地 OTel 兼容 trace

- `EvidenceSink` 是追加式、线程安全的证据存储，内置 kind 去重键：`schedule_decision`、`plan_evidence`、`run_event`（按 `run_id, seq`）、`harness_result`（按 `task_id, run_id`）、`budget_ledger`、`resource_lease`、`approval_event`、`evaluation`（按 `task_id, run_id, evaluator_version`）；也支持显式 dedupe key。相同键相同内容幂等 no-op，相同键不同内容 `DuplicateEvidenceConflict`。
- 每个 `run_id` 维护事件游标：只接受连续递增 seq；gap -> `EventGapError`；已存储 `(run_id, seq)` 的完全相同内容重放幂等去重（no-op），同 seq 不同内容 -> `DuplicateEvidenceConflict`；未见过的 seq <= last_seq（回退）-> `NonMonotonicEventError`；`ingest_events` 原子地预检整批游标后再写入。
- `SecretScrubber` 对键名/环境变量样式文本、Bearer/Authorization、URL 凭据等做尽力脱敏；这是纵深防御，不保证清除任意未知秘密格式，调用方仍不得把凭据写入 input/events/evidence。
- 支持内存导出、JSON/JSONL 导出与可选本地 JSONL 文件持久化；快照可恢复。
- 本地 trace 层：`TraceContext` 使用 32 位 hex trace id、16 位 span id、W3C `traceparent`（版本 00）、`trace_state`、`trace_flags`；`Tracer`/`Span`/`SpanExporter` 记录带 name/kind/service/timestamps/attributes/events/status 的 JSON span，支持确定性 id（给定 seed）与脱敏。
- **边界**：这是“OTel 兼容的本地 trace 元数据与 JSON span 记录”，**不依赖也不导入 `opentelemetry` SDK，不导出 OTLP、不联网**；不是完整 OTel 后端。

## 7. ExecutionEngine SPI、Temporal 选型与 Hatchet 阻塞

### 7.1 SPI（`engine.py`）
- `ExecutionEngine` 抽象方法：`submit_workflow`/`start_workflow`、`query`、`await_result`、`signal_approval`、`cancel`、`start_timer`/`await_timer`、`retry`、`resume`、`recover`，以及 `capabilities`。
- `WorkflowSpec` 以 `(workflow_id, attempt_id)` 标识一次提交并带确定性 `idempotency_key`；`submission_fingerprint` 覆盖完整规范，同 key+同指纹幂等，同 key+不同内容 fail-closed。`retry` 生成**新 attempt id 和新 idempotency key**（`derive_retry_spec`），不会在旧 key 下重放副作用；`next_attempt_id` 形如 `a1 -> a1.r1 -> a1.r2`。
- 状态：`pending`/`waiting_approval`/`running`/`completed`/`failed`/`canceled`/`timed_out`；支持 durable timer、approval decision 绑定 approval key+action digest、deadline、cancel、恢复报告与能力声明。
- `InMemoryExecutionEngine` 是手工时钟驱动的确定性参考实现（非持久；仅 `export_state`/`from_state` 快照），用于单元测试。

### 7.2 选定 Temporal（离线可运行）
- 预检结论（`/hf3fs-jd/data/tmp/aihub-p1-20261217/preflight-engine.md`）：选 **Temporal**。本机复用 3FS 产物：`temporal` CLI 1.10.2（内嵌 Server 1.32.3、UI 2.56.4，路径 `/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/bin/temporal`）与已安装 `temporalio==1.38.0` 的 Python 3.12.16 venv（`/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/venv/bin/python`）。
- 离线路径无 Docker/Postgres/网络：`temporal server start-dev --ip 127.0.0.1 --port ... --http-port ... --metrics-port ... --db-filename <sqlite.db> --headless` + Python workflow/worker。预检已冒烟验证 workflow（含 1s durable timer + activity）完成、停止/重启 server 后同一 workflow 结果可查询；证据在 `temporal-smoke/`。
- `TemporalExecutionEngine` 每个 SPI 提交使用一个 workflow ID（`<prefix>:<workflow_id>:<attempt_id>`，`WorkflowIDReusePolicy.REJECT_DUPLICATE`），在 Temporal memo 保存 spec 指纹实现服务端去重/冲突检测。启动 run workflow 前先启动确定性 claim workflow（`<prefix>-idem:<sha256(idempotency_key)>`，类型 `AihubIdempotencyClaimWorkflow`，`REJECT_DUPLICATE`），memo 将 `idempotency_key` 绑定到唯一 `(workflow_id, attempt_id, spec_fingerprint)`；新 engine 实例把同一 key 复用到不同 workflow/attempt/spec 时在启动 run workflow 前 fail-closed 抛 `EngineConflictError`。**幂等键范围/限制**：该持久登记与 run workflow ID 去重一样受 Temporal workflow retention 约束，仅在同一 Temporal 命名空间/集群内有效，不是永久或跨集群的 exactly-once。通用 workflow 处理可选审批 signal 等待、可选 durable timer、然后一个带 SPI `RetryPolicy` 的 activity；取消/截止使用 Temporal cancellation/timeout；独立 timer 用单独 workflow；同步 SPI 由后台 asyncio loop 线程驱动。**审批重放/冲突**：审批决策持久在 workflow history；批准的 run 返回携带 activity 结果与 `approval_decision` 的 envelope，被拒或冲突的 run 以携带决策信息的 ApplicationError 失败，二者都可在无在线 worker 时通过 `handle.result()` 读取。对已完成/已拒绝/已因冲突失败的审批 workflow，重启后（含全新 engine 实例）同决策重放是幂等 no-op，冲突重放抛 `EngineConflictError`；审批后（包括 durable timer/activity 进行中）收到冲突 signal 会使 workflow fail-closed。**已知限制（R1，未修复）**：已批准随后被取消（canceled）的 workflow 在全新 engine 实例上丢失持久 `approval_decision`：`query` 返回 `approval_decision=None`；同决策 `signal_approval` 重放抛 `EngineStateError`（`cannot signal approval for terminal execution (status=canceled)`）而非幂等 no-op；冲突重放同样抛 `EngineStateError` 而非 `EngineConflictError`（见 `P1_FINAL3_EVIDENCE.md` §5/§7）。
- 真实引擎测试（`test_engine_temporal_real.py`，1 个测试内含 12 项检查）覆盖：idempotent submit、server-side dedup、durable timer、approval signals、activity retry、cancel、deadline timeout、engine retry hook、停 worker 与 server 后在同一 SQLite db 上 resume/recover、echo 幂等、durable global idempotency key、approval restart replay/conflict；结果 `checks` 12 项全 `true`（`approval_restart_replay_conflict` 与 `durable_global_idempotency_key` 为最终复核新增；测试未覆盖已批准后被取消的审批重放路径，见 R1）。原始 SDK 耐久测试（`test_temporal_durable.py`，8 项）覆盖 durable timer/activity、幂等 start、server 重启保留 history/result/query、worker 在线/离线和 SIGKILL 恢复、跨 worker 的 activity retry 与心跳超时恢复、审批 signal 持久化、server 重启清理；8 个场景报告共 93/93 布尔检查为 true。

### 7.3 Hatchet 阻塞（preflight 结论）
- 当前主机没有 Docker（也无 Podman/nerdctl/containerd/Postgres）；`hatchet server start` 明确依赖 Docker 容器（Postgres + Hatchet Lite）。Hatchet CLI 0.123.4、SDK 2.1.1 与两个镜像 tar 存在于 3FS，但无法在无容器运行时下加载/启动；本机无 `~/.hatchet` profile，8888/7077/7233/8233 端口均无 Hatchet；已知 CLI 自定义端口存在自检仍访问 `localhost:8888` 的缺陷，需 SDK 显式配置。
- 解除条件：获得主机变更安装 Docker（或提供可达 Hatchet server）后 `docker load` 镜像并用 SDK 显式 host/port/TLS 配置复测；P1 **未运行 Hatchet**，也没有把 2026-12-16 的旧验证当作本次 P1 结果。

### 7.4 引擎边界
- 只验证单机 `start-dev` + SQLite：无 Postgres 持久化后端、无 HA/failover、无多节点/命名空间/TLS/鉴权、无吞吐/性能测试。原始耐久测试中 server 重启是优雅停止再启动（不是 server SIGKILL 崩溃一致性），worker SIGKILL 仅针对独立 worker 子进程。
- `ExecutionEngine` 尚未接入 `ControlPlane`/`DurableControlPlane`：最小控制面循环直接调用注入的 `Harness`，持久恢复由 `StateStore`/`DurableControlPlane` 提供。Temporal 的已完成/已拒绝/冲突审批重放与持久全局幂等键只在引擎组件层验证（已批准后被取消的路径见 §7.2 R1 限制），控制面审批仍是 pre-dispatch `ApprovalGate`。
- 引擎级幂等键的持久全局唯一性受 Temporal workflow retention 限制；不构成跨 Temporal 命名空间/集群或永久 exactly-once。

## 8. 最小控制面循环与持久恢复

### 8.1 `ControlPlane`（`control_plane.py`）
流程：
1. `submit(task_id, subtasks, options={subtask_id: SubtaskOptions(...)}, ...)`：校验任务与结构化验收标准 -> `compile_subtask_dag` -> `schedule_baseline` -> 追加 `ScheduleDecision`/`PlanEvidence` 证据；任一 subtask 未 `scheduled` 抛 `ControlPlaneSchedulingError`（带证据，不派发）。成功后按币种打开任务预算账本（limit 为该 DAG 中各 subtask `budget_limit_minor_units` 之和，账本记录该币种的 `currency_minor_unit`；同一币种下各 subtask 的最小单位必须一致，且每个有预算 subtask 的已调度 profile 币种/最小单位必须与合同完全一致，否则在打开任何账本前 fail-closed），追加账本证据。**不创建 approval、不预占预算、不取 lease、不登记 dispatch、不调用 harness**。同 `plan_id` 重放相同输入返回原 submission；不同输入 `ControlPlaneConflictError`。
2. `run(submission|plan_id)`：已完成 submission 返回缓存结果（幂等，不再 start/预占/追加证据）。按拓扑序遍历 subtask；依赖未 accepted 得 `dependency_failed`。
3. 每个 attempt（`attempt_no` 从 1 开始）执行：
   - 计算有效 deadline（`min(contract.deadline_unix_s, now + policy.attempt_timeout_s)`）；若已过期，记录 `deadline_exceeded`，不触发 harness/预算/lease。
   - 若 `approval_class != none`：按当前 attempt 的精确 envelope 走 `ApprovalGate.authorize`，没有已批准且绑定 task digest/policy version 的记录则抛错（`ApprovalRequiredError`/`ApprovalPendingError`/`ApprovalRejectedError` 等），无副作用。
   - `IdempotencyStore.register`（绑定 key/task/payload 指纹）与 `dispatch`（CAS `pending -> dispatched`）；重复 dispatch 抛错。
   - 若 subtask 有预算上限且 profile 单次成本 > 0：`BudgetLedger.reserve` 预占 `profile.cost_per_run_minor_units`。
   - 按 `workspace_ref`（默认 `workspace:<task_id>:<subtask_id>`）`ResourceLease.acquire` 取独占租约和 fencing token；冲突则释放预算预占并 fail-closed。
   - `harness.start(dispatch.envelope)`（实现由 registry `implementation_ref` 或显式 `harnesses` 注入；`describe()` 的 scheduler view 与 registry 不符 fail-closed）→ 游标式摄取 `RunEvent` 到 `EvidenceSink` → deadline/lease 检查 → 等待并校验 `HarnessResult`（必须匹配 attempt task id 与 run_id）→ 再检查 deadline/lease → `AcceptanceEvaluator.evaluate` → 释放 lease → 预算结算 → 追加 `harness_result` 与 `evaluation` 证据。
   - `HarnessResult.output["cost_minor_units"]` 若是合法非负整数则按实际金额 commit（按合同币种最小单位解释；币种/最小单位不匹配已在预占前 fail-closed）；无该字段或非法则 `settle_fallback` 全额预占（绝不静默结算为 0）；实际成本超过可用额度触发 fallback 结算并标记 `budget_overrun`。
   - 失败清理：取消 harness（可取消路径）、fallback 结算预算、cancel lease、记录 evaluation。结果身份不匹配、lease 失效/被抢、过期等记录 `fenced_stale`/`deadline_exceeded`，不记为 harness_result、不接受。
4. 重试：`RetryPolicy(max_attempts, retryable_classes)` 默认 `max_attempts=1`、`retryable_classes=("harness_failed",)`；允许重试失败类为 `harness_failed`、`acceptance_failed`、`cancelled`、`deadline_exceeded`、`harness_error`；`fenced_stale`、`dependency_failed`、`budget_overrun` 永不重试。重试 attempt 生成新的 task_id（`s1:a2`）和新 idempotency key，保留已调度的 harness/profile/endpoint，并在 `approval_class != none` 时要求按新 envelope 重新审批。
5. 结果：所有 subtask accepted 则 `accepted`，否则 `failed`；fatal governance/contract 异常（审批缺失/待决/被拒、预算超限、idempotency 冲突等）向上抛出并清理当前 attempt 资源，修复条件后可再次 `run`。

### 8.2 `StateStore` + `DurableControlPlane`（可选持久恢复层）
- `StateStore`：本机 SQLite 文件（不接受 `:memory:`），`synchronous=FULL`、显式 `BEGIN IMMEDIATE` 事务、`quick_check` 完整性检查；追加式去重记录、治理快照、单调 fencing token、run 游标、trace 与 dispatch CAS 记录；读取时校验 JSON 与 SHA-256 指纹，损坏 fail-closed。
- `DurableControlPlane` 继承 `ControlPlane`：每次 attempt 先写持久 `dispatched` 标记再 `harness.start`，终态再写 `terminal` 结果；提交、审批状态、治理快照与证据快照持久化并在重载时恢复，submission 按原始时间戳重放以保持证据/预算摘要一致。
- 重启后已 dispatch 但无终态的尝试：默认（`read_only_task_kinds` 为空）视为 `unknown_outcome`，`run` 抛 `UnknownOutcomeError`，需显式 `record_reconciliation(decision=approve_retry|approve_fail, approver_id, reason)`；只有显式列入 `read_only_task_kinds` 的 task kind 才可自动以新 task id/key 重试：未知结果按 `harness_error` 解析，因此除 `max_attempts > 1` 外，还要求 `harness_error` 显式包含在 `RetryPolicy.retryable_classes` 中（默认只有 `harness_failed`；仅提高 `max_attempts` 不会自动重试该结果）。`record_reconciliation` 决策写入持久记录（`control_plane_reconciliation`），同一 attempt 重放相同决策幂等，不同决策 fail-closed；`approve_retry` 仍要求按新 attempt envelope 重新审批（若需审批）。
- **证据对账**：追加式证据文件可能领先于持久证据快照（崩溃发生在证据追加后、快照保存前）。重载时若证据源只比快照多出追加项、已有前缀逐条规范化 JSON（canonical JSON）值相等（不是原始 JSONL 字节一致）且游标未回退，则对账并原子持久化新证据快照，后续重启一致；若前缀任一不同、游标回退、快照领先于证据文件或追加序列非法，则 fail-closed，不丢弃或改写证据。
- **治理对账**：若终端/放弃 outcome 已写入 attempt 日志但治理快照未保存，重载时以日志 outcome 为准，补记 budget reservation 的 commit/fallback/release 与 lease 的 release/cancel，并原子保存全部快照；与已恢复治理状态冲突时 fail-closed。
- 该层提供的是**单机 SQLite 重启恢复**，不是 Temporal/多节点持久执行；未与 `ExecutionEngine` 接线。

## 9. 幂等、重试、fencing、deadline 与审批语义汇总

- **幂等**：`plan_id`+请求指纹阻止不同输入复用；idempotency key 由 `(task graph/task/subtask/attempt, input digest, contract version)` 确定性导出；`IdempotencyStore` 一 key 一义 + dispatch CAS；attempt task id 与 key 在重试时同时更新；证据按内容键去重；预算 settlement key 幂等；lease 终态回执幂等。Temporal 引擎另有持久全局 idempotency-key claim workflow（同一 Temporal 命名空间内，受 workflow retention 限制）；它与控制面/StateStore 的本地幂等层不是联合事务。
- **重试**：控制面只对显式允许的失败类重试并有 `max_attempts` 上限；attempt 级重试与 Temporal activity 级 `RetryPolicy` 是两套独立机制，后者由引擎适配器交给 Temporal；重试不会复用旧 task id/key；审批绑定每个 attempt 的精确 envelope。
- **Fencing**：每个 `workspace_ref` 独占 lease；fencing token 严格单调递增；validate/结果接受前/释放时校验 token；旧 token 或过期 lease 上的完成结果被拒绝并记录 `fenced_stale`，不进入验收/结果证据。
- **Deadline**：控制面在派发前、派发后事件摄取后、结果接受前等 checkpoint 检查有效 deadline；超时调用 `harness.cancel`（若已启动）、fallback 结算、cancel lease 并记录 `deadline_exceeded`。**限制**：最小循环没有后台定时器/取消线程；`harness.start/events/result` 是同步调用，若 harness 阻塞不返回，控制面无法在 deadline 到点时抢占；P0 adapter 自身也不执行 `deadline_unix_s`。`attempt_timeout_s` 只作为控制面有效 deadline 参与 checkpoint 检查，不回写到 `TaskEnvelope`（envelope 只带 contract 的 `deadline_unix_s`）。引擎层的 durable timer/deadline 仅在 `ExecutionEngine` 组件内验证。
- **审批**：控制面只实现 **pre-dispatch** 审批门。`approval_class != none` 的 subtask 在创建 lease/预占预算/调用 `start` 前必须有绑定精确 envelope task id、canonical digest 与 `approval_policy_version` 的批准记录；审批 single-shot、防自审批、可过期/撤销，事件链写证据；重试需新审批。**没有**运行时等待 adapter `approval_required` 事件并恢复执行的状态机（P0 adapter 也不发出该事件）；`ApprovalGate.wait_for_decision` 存在但最小循环未使用阻塞等待。引擎级 Temporal 审批决策持久在 workflow history：对已完成/已拒绝/冲突路径，重启后同决策重放幂等、冲突重放 `EngineConflictError`、审批后冲突 signal 使 workflow fail-closed；**已知限制（R1）**：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定（`query` 的 `approval_decision=None`），同决策与冲突重放均抛 `EngineStateError`（分别应为幂等 no-op 与 `EngineConflictError`）；仅在 `ExecutionEngine`/Temporal 组件层验证，未接入控制面循环。
- **预算**：预占发生在派发前，基于 profile `cost_per_run_minor_units`，且 profile 与 subtask 的币种及 `currency_minor_unit` 必须精确一致（硬过滤与预算设置/预占前双重 fail-closed，不做汇率或单位换算）；结算是显式实际金额（`cost_minor_units` 按合同币种最小单位解释）或显式 fallback，拒绝静默 0；超额结算标记 `budget_overrun`；账本限制按 task/currency 打开，USD 是 scheduler 将预算映射进 `TaskEnvelope.budget_usd` 的表示要求。未设预算或零预算在 `require_budget_cap=False` 时允许通过硬过滤（`budget_usd` 为 `None`/`0.0`）；对已设预算的 subtask，若 profile 单次成本 `>0` 且可用额度不足（含零预算），会在派发前因预占超限 fail-closed；未设预算的 subtask 不预占。P0 adapter 对预算的执行能力有限（见 `ops/aihub-adapters/README.md`），控制面不依赖 adapter 强制。

## 10. 测试命令、计数与证据

### 10.1 命令与本机结果
2026-12-17 最终复核在仓库根执行（`P1_FINAL3_EVIDENCE.md` 记录的实际全量命令）：

```bash
python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v
```

等价地可在模块根执行（同样发现 13 个测试模块）：

```bash
cd ops/aihub-control-plane
python3 -B -m unittest discover -s tests -v
```

本机最终复核（2026-12-17 18:11:23–18:13:45 +08:00；系统 Python 3.14.4；主机存在已安装 DSH CLI 与 3FS 上的 Temporal CLI/venv）：`Ran 333 tests in 131.285s`、`OK`、无 skip，333 条结果行全部 `... ok`。证据：`/hf3fs-jd/data/tmp/aihub-p1-20261217/P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`；同次复核的 P0 基线为 contract 9、delivery 12、policy_gate checks=48、gen_ai_pages pages=8 stale=0。前置条件缺失时：`test_engine_temporal_real.py`、`test_temporal_durable.py` 会在 Temporal CLI/venv 不存在时跳过（可用 `AIHUB_SKIP_REAL_TEMPORAL=1`、`AIHUB_SKIP_TEMPORAL_DURABLE=1` 显式跳过）；`test_control_plane_dsh_e2e.py` 在无 DSH binary 时跳过；`test_engine_temporal_fake.py` 的 SDK 环境用例按 3FS venv/系统 Python 情况跳过。

| 测试文件 | 本机项数 | 覆盖重点 |
| --- | ---: | --- |
| `test_schemas.py` | 52 | 七类 schema、必填/未知字段/版本、round-trip、指纹、冻结、导入边界 |
| `test_scheduler.py` | 52 | DAG 编译/环、能力匹配、硬过滤（含预算币种/最小单位与零预算口径）、替换兼容、dispatch plan、baseline 策略/证据、导入边界 |
| `test_governance.py` | 38 | BudgetLedger、ResourceLease/fencing、ApprovalGate、IdempotencyStore |
| `test_acceptance_registry.py` | 39 | 验收操作符/标准校验/artifact、evaluator、registry 注册/替换/生命周期、导入边界 |
| `test_evidence.py` | 46 | 脱敏、确定性 id、trace context/tracer、trace 元数据、游标、记录追加、导出/持久化 |
| `test_engine.py` | 20 | SPI 规范/记录、内存参考引擎、导入隔离 |
| `test_engine_temporal_fake.py` | 10 | fake async client 下的 Temporal 适配器、审批持久重放/冲突、持久全局幂等键绑定、SDK 环境检查 |
| `test_engine_temporal_real.py` | 1 | 真实 Temporal dev server + SQLite 的引擎级 e2e（12 项检查） |
| `test_temporal_durable.py` | 8 | 原始 Temporal SDK 的 timer/重试/重启/worker 崩溃/审批信号耐久场景 |
| `test_state_store.py` | 25 | SQLite 记录/游标/trace/fencing/治理恢复/快照/dispatch/崩溃安全/校验 |
| `test_control_plane.py` | 27 | 正常路径、调度失败、审批、预算（含币种/最小单位不匹配在副作用前 fail-closed）、fencing/deadline、幂等、重试、导入隔离 |
| `test_control_plane_recovery.py` | 14 | 重启重放、证据追加领先快照对账、分歧/回退 fail-closed、治理快照落后 outcome 修复、unknown_outcome/reconciliation、只读重试、治理重载一致、导入隔离 |
| `test_control_plane_dsh_e2e.py` | 1 | `ControlPlane` + 真实 P0 DSH adapter + 本地 OpenAI-compatible stub 的离线 e2e |
| **合计** | **333** | |

其中 e2e 报告（`test_control_plane_dsh_e2e.py`，结果标记 `DSH_P1_LOOP_E2E_OK_9f3a`）验证：两 subtask 均 accepted、2 次 DSH run、lease fencing token [1, 2]、审批状态 [pending, approved]、预算账本 5 条、预算 reserved=0、spent=200、32 条证据、证据 trace id 与 plan 一致、无残留 DSH 进程。

### 10.2 证据路径（`/hf3fs-jd/data/tmp/aihub-p1-20261217/`）
- `P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`：2026-12-17 18:11:23–18:13:45 +08:00 最终复核（`Ran 333 tests in 131.285s`、`OK`、无跳过；P1 333 项测试、真实 Temporal 12/12 检查、SDK 耐久 8 场景 93/93 检查、DSH E2E、P0 基线与仓库无改动证明；`p1-final3-logs/SHA256SUMS.txt` 可校验）。
- `P1_FINAL2_EVIDENCE.md`、`p1-final2-results.json`、`p1-final2-logs/`：2026-12-17 18:00–18:02 +08:00 前一轮最终复核（历史材料，保留上一轮 333 项测试记录；最新以 `P1_FINAL3_EVIDENCE.md` 为准）。
- `preflight-engine.md`：执行引擎只读预检（Temporal 可离线运行；Hatchet 因无 Docker/Postgres/远端 server 阻塞；环境事实与版本）。
- `/hf3fs-jd/data/tmp/aihub-p1-20261217/control-plane-interface.md`：P1 控制面与 P0 adapter 的接口/不变量设计说明（设计输入，不是实现证据）。
- `/hf3fs-jd/data/tmp/aihub-p1-20261217/temporal_offline_smoke.sh`、`temporal_smoke.py`、`temporal-smoke/`：dev server 启动、workflow run、重启后查询、server 日志与 SQLite db。
- `/hf3fs-jd/data/tmp/aihub-p1-20261217/engine-e2e/real-e2e-result.json`、`temporal-e2e.db`、`unit-tests.log`：首轮引擎预检 e2e 结果（当时 10 项检查全 true，历史材料；最终复核以 `P1_FINAL3_EVIDENCE.md` 的 12/12 检查为准）、SQLite db 与 engine 测试日志（`Ran 30 tests ... OK`）。
- 本 README 的测试计数与结果来自 `P1_FINAL3_EVIDENCE.md` 的 2026-12-17 最终复核；单元测试自身在临时目录创建 SQLite/工作区，不依赖或写入生产路径。

## 11. 明确不宣称的内容

- 不宣称生产级多级调度器、HEFT/oracle 或任何 P2 调度策略已实现，不宣称 P2 固定任务族配对交付时延改善、质量非劣、成本/尾延迟结论。
- 不宣称生产 HA、吞吐、多节点、TLS/认证、多租户、外部生产运维、真实模型 provider 凭据或真实模型效果。
- 不宣称 Hatchet 在本轮 P1 运行/验证；不宣称 AGT 策略集成（AGT 的 fail-open 问题未修复前不接入）。
- 不宣称 `ControlPlane` 已使用 Temporal 或任何 `ExecutionEngine`；不宣称 P0 adapter 具备跨重启幂等、预算强制或 deadline 执行。
- 不宣称公开 AIHub 页面第 4.8 节的完整生产级多级调度器、在线重规划或配对交付时延已实现/已测量；页面已更新为“P1 最小控制面已实现并离线验证，§4.8 完整设计仍为设计 N”，本目录只记录已落地代码与离线测试事实。
- 不宣称 Temporal 持久全局幂等键是永久或跨 Temporal 命名空间/集群的 exactly-once；其唯一性登记受 workflow retention 限制。不宣称账本支持汇率换算或跨币种预算；账本只接受精确币种/最小单位匹配。不宣称证据对账可修复任意证据损坏；只支持追加文件领先快照且前缀一致的对账，其他分歧/回退 fail-closed。
- 不宣称 Temporal 审批重放/冲突语义覆盖已批准后被取消的 workflow；该路径存在已知 R1 限制（全新 engine 丢失持久审批决定、同决策/冲突重放均抛 `EngineStateError`），详见 §7.2 与 §9。
