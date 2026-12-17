# ai_hub 集成方案（公开摘要）

用途：记录 AIHub 作为“多级 harness 控制面”的候选集成方案、可复用开源模块、许可证边界和改造顺序。本目录只做架构与选型说明，不包含产品实现。已落地的代码在 `ops/aihub-harness-contract/`（契约层）、`ops/aihub-adapters/`（P0 叶子 DSH/OpenHands adapter）与 `ops/aihub-control-plane/`（P1 最小控制面，离线测试）；公开 AIHub 总览与交接子页已于 2026-12-17 更新为“P1 最小控制面已实现并离线验证，§4.8 的完整生产级多级调度器、在线重规划与配对交付时延仍为设计 N（未实现/未测量）”；P2 交付时延改善未实现/未证明。

## 1. 定位

AIHub 不自研 durable execution、agent harness、通用网关、追踪或评测底座；它们已有成熟开源实现。AIHub 的自建缺口是：`EndpointResourceProfile`、严格子任务验收契约、资源感知 DAG 调度策略（HEFT/oracle 基线）、预算 reservation/lease/fencing、审批等待、`ScheduleDecision`/`PlanEvidence` 证据链、在线重规划与交付时延基准。2026-12-17 P1 最小控制面已落地其中 schema、预算/lease/fencing/审批、证据、执行引擎 SPI 的离线最小版本（见 §1.2 与 §5.1）；HEFT/oracle 策略、在线重规划与 P2 交付时延基准仍未实现。

## 1.1 Harness-of-harnesses 契约层

AIHub 的调度对象是**逻辑 harness**，不是某个具体 agent SDK 实例：`harness_id` 是稳定身份，`backend`/`implementation_digest` 是可由控制面替换的实现元数据；调度可见字段仅来自 `HarnessDescriptor` 与 `SubtaskContract`。每个 harness 只接收一个 `TaskEnvelope` 小任务，经 `Harness` 协议返回归一化 `RunEvent`/`HarnessResult`；DSH、OpenHands、LangGraph 等（当前已实现 DSH 与 OpenHands）只提供 adapter，不把 SDK 类型泄漏给上层。具体契约与替换测试见 [../aihub-harness-contract/README.md](../aihub-harness-contract/README.md)。当前仓库已落地两个叶子级 adapter：`DshHarnessAdapter`（headless CLI）与 `OpenHandsHarnessAdapter`（SDK `Conversation`），共享 `aihub.leaf.coding.v1` descriptor，覆盖进程内幂等、输入/事件 JSON 快照、并发状态机与终态原子写入、取消竞争、DSH 与 OpenHands 秘密环境值脱敏、OpenHands 有界取消宽限/残留任务清理/事件循环收尾，以及 `budget_usd` 在 OpenHands 中的单次 run 透传；实现、边界与测试证据见 [../aihub-adapters/README.md](../aihub-adapters/README.md)。它们不包含任务图/调度策略，幂等与运行状态仅在进程内存（进程重启或新建 adapter 实例后丢失），无 adapter 级 `close()`/shutdown 且 run/事件历史在实例生命周期内无上限累积；只用本地 stub 模型验证且无真实凭据，仅覆盖已安装 DSH `0.3.0-rc.2`（vendor 快照 `d87fa15e` 未验证）与 OpenHands `1.71.1` 两个后端，也未接入真实模型 provider 或生产调度。

这条边界意味着：更换 harness 实现（例如 DSH → OpenHands）只替换 registry 中的实现引用，不修改调度策略；契约兼容性由 `assert_replacement_compatible` 检查（稳定 `harness_id`、契约版本、输入输出 schema，保留旧 task kinds/capability tags）。

## 1.2 P1 最小控制面落地状态（2026-12-17）

`ops/aihub-control-plane/` 已实现并离线验证 P1 最小控制面回路：七类冻结 schema（`EndpointResourceProfile`/`SubtaskContract`/`ScheduleDecision`/`PlanEvidence`/`ResourceLease`/`BudgetLedger`/`ApprovalEvent`，版本与 SHA-256 指纹可重放）、DAG 编译/能力匹配/硬过滤/确定性基线策略（仅 `capability_greedy` 与 `round_robin`，无 HEFT/oracle）、`BudgetLedger`/`ResourceLease` fencing/`ApprovalGate`/`IdempotencyStore`、结构化验收 evaluator 与 `HarnessRegistry`、追加式 `EvidenceSink` 与本地 OTel 兼容 trace 元数据、`ExecutionEngine` SPI + Temporal 适配器、`ControlPlane` 最小 submit/run 循环，以及单机 SQLite `StateStore`/`DurableControlPlane` 重启恢复层。

- 测试：`python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v`（仓库根；模块根 `cd ops/aihub-control-plane && python3 -B -m unittest discover -s tests -v` 等价）；2026-12-17 18:11:23–18:13:45 +08:00 最终复核 `Ran 333 tests in 131.285s`、`OK`、无跳过（13 个测试文件；分项计数为 schema 52、scheduler 52、governance 38、acceptance+registry 39、evidence 46、engine 20、Temporal fake 10、Temporal real 1、Temporal durable 8、StateStore 25、control plane 27、durable recovery 14、control plane + DSH e2e 1；边界见模块 README §10–11）。
- 引擎：选用 Temporal，仅在单机 `temporal server start-dev` + SQLite（`temporalio 1.38.0`/Python 3.12）上验证；真实引擎 E2E 12/12 检查为 true（含 server-side dedup、durable global idempotency key、已完成/已拒绝/冲突审批重启重放），SDK 耐久 8 场景 93/93 布尔检查为 true。审批决策持久在 workflow history：对已完成/已拒绝/冲突路径，重启后同决策重放幂等、冲突重放 `EngineConflictError`、审批后冲突 signal 使进行中的 workflow fail-closed；已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定（query `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError` 而非幂等 no-op/`EngineConflictError`）；持久全局 idempotency-key 仅在同一 Temporal 命名空间内有效且受 workflow retention 限制。Hatchet 本轮未运行，因本机无 Docker/Postgres/远端 server（`hatchet server start` 依赖 Docker，详见 preflight）；`ExecutionEngine` 尚未接入 `ControlPlane`/`DurableControlPlane` 循环。
- 恢复与边界：单机 SQLite `StateStore`/`DurableControlPlane` 支持追加式证据领先快照的对账并持久化（仅已有前缀按规范化 JSON 逐条相等，非原始字节比对；分歧/回退/快照领先证据 fail-closed）和治理快照落后于已记录 attempt outcome 的修复；预算账本强制币种/最小单位精确匹配（不做汇率换算），profile 与 subtask 必须一致，`require_budget_cap=False` 时零/未设预算可通过硬过滤（执行时对已设预算的 subtask，若 profile 单次成本 >0 且预占超限仍 fail-closed；未设预算不预占）。AGT 未集成（fail-open 未修）；无生产 HA/吞吐、多节点、TLS/认证或多租户；无真实模型凭据或外部生产操作；无 P2 HEFT/oracle 配对交付时延基准；最小循环的 deadline 仅在 checkpoint 检查（无后台定时器），审批只做 pre-dispatch，P0 adapter 的预算/deadline 限制仍适用。
- 公开页：AIHub 总览与交接子页已于 2026-12-17 更新，§4.8 完整生产级多级调度/在线重规划/配对交付时延仍为设计 N；`harness-multilayer-module/module.json` 版本已升至 `2026-12-17.6`。
- 证据：`/hf3fs-jd/data/tmp/aihub-p1-20261217/`（`P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`、`preflight-engine.md`、`temporal-smoke/`、`engine-e2e/`；前一轮 `P1_FINAL2_EVIDENCE.md` 等保留）。

## 2. 候选模块与复用方式

表 1：候选模块（公开仓库/许可证按 2026-12-16 调研；实际集成前需重新核对版本与许可证）。

| 层次 | 模块 | 复用方式 | 说明 |
|---|---|---|---|
| 持久执行 | [Temporal](https://github.com/temporalio/temporal) | 依赖/服务 | MIT；durable workflow、重试、timer/signal；本地 workflow/重启查询已验证 |
| 队列/调度 | [Hatchet](https://github.com/hatchet-dev/hatchet) | 依赖/服务 | MIT；DAG、durable task、priority、worker affinity、Postgres；本地 workflow/崩溃恢复/重启已验证；CLI 自定义端口有自检缺陷，需 SDK 配置 |
| 工作流 | [Conductor](https://github.com/conductor-oss/conductor) | 可选服务 | Apache-2.0；本地 workflow/retry 已验证；重启持久化未测 |
| 图/agent | [LangGraph](https://github.com/langchain-ai/langgraph) | Embed/适配 | MIT；state graph、checkpoint、interrupt；SQLite 跨进程恢复已验证 |
| agent 框架 | [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | 适配/后续 | MIT；AutoGen 继任者；workflow/FileCheckpoint/fan-out/HITL；新仓库成熟度待观察 |
| agent 框架 | [Google ADK](https://github.com/google/adk-python) | 适配/后续 | Apache-2.0；workflow runtime、nested workflow、SqliteSession；本地 fake LLM 已验证 |
| agent 框架 | [CrewAI](https://github.com/crewAIInc/crewAI) | 参考/可选 | MIT；Crews/Flows 与工具/context 已验证；缺资源画像调度 |
| agent 框架 | [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | 适配/可选 | MIT；handoff/guardrail/tracing；本地 stub 已验证 |
| 叶级 harness | [DSH](https://github.com/deepseek-ai/deepseek-harness) | 适配/插件 | MIT；插件化 harness；当前已安装/CLI 验证；developer preview，需固定 digest |
| 叶级 harness | [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) | 适配 | MIT；Agent Server/Conversation/工具/SDK；安装/最小运行/健康检查已验证 |
| 叶级 harness | [SWE-agent](https://github.com/SWE-agent/SWE-agent) | 评测/适配 | MIT；coding task agent；安装/CLI/25 tests 已验证；Docker/slow 测试未跑 |
| meta-harness | [Omnigent](https://github.com/omnigent-ai/omnigent) | 适配/参考 | Apache-2.0；多 harness、sub-agents、policy/budget；安装/配置/server 已验证，完整 agent turn 未测 |
| 动态 fanout | [Hive](https://github.com/aden-hive/hive) | 参考/模式 | Apache-2.0；worker budget/approval/tracker；构建/治理测试已验证；完整服务未启动 |
| 交付工作流 | [LoopForge](https://github.com/Tencent/LoopForge) | 参考（暂缓） | LICENSE 文本为 MIT（第三方除外），API 元数据 NOASSERTION；前端 685 tests、Go 构建/服务健康通过，但 Go 单测 18 失败、Docker registry 阻塞 |
| 治理 | [Microsoft Agent Governance Toolkit](https://github.com/microsoft/agent-governance-toolkit) | 适配/参考 | MIT；策略/身份/审计/沙箱；25/25 深测通过，但未知策略名对非全局审批动作存在 fail-open，使用前必须包裹/修复 |
| 观测 | OpenTelemetry；[Langfuse](https://github.com/langfuse/langfuse) | Adopt/可选 | OTel 为规范入口；Langfuse OSS 核心可作可选 UI/后端，ee/ 目录另许可；本地 OTLP/stub 已验证 |
| 评测 | [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai)、[SWE-bench](https://github.com/SWE-bench/SWE-bench) | Adopt/参考 | MIT；mock 任务/本地合成 SWE-bench 流程已验证；真实 SWE-bench 镜像需要预加载/代理 |
| 许可受限 | Restate (BSL-1.1)、Inngest (SSPL)、Arize Phoenix (ELv2)、Multica (附加条件 Apache)、Claude Code (专有) | Reference/法务审查 | 不进入核心默认依赖，除非有明确许可/法务结论 |

P1 选型与复测状态（2026-12-17）：P1 选择 Temporal，在单机 `temporal server start-dev` + SQLite + `temporalio 1.38.0`（Python 3.12 venv）上完成 ExecutionEngine 集成测试；Hatchet 本轮**未运行**——当前主机无 Docker/Postgres 也无远端 Hatchet server，`hatchet server start` 依赖 Docker 容器，3FS 上已有镜像 tar 也无法加载；详细 preflight 见 `/hf3fs-jd/data/tmp/aihub-p1-20261217/preflight-engine.md`。表中 Temporal/Hatchet 的“已验证”是 2026-12-16 在其它环境的记录，不代表本轮 P1 复测了 Hatchet。

## 3. 集成架构

```text
AIHub Control Plane
  Registry/Passport     自定义 schema + 版本/ACL
  Planner               Task Graph Compiler -> 硬过滤 -> 关键路径/HEFT/CP-SAT(可选) -> 预算/lease 预占
  Policy/Govern         AGT 策略能力 + AIHub 自建 BudgetLedger/Lease/Approval
  Evidence/Observe      ScheduleDecision/PlanEvidence/RunEvent + OTel
  Evaluation            Inspect AI + SWE-bench/AIHub delivery-time benchmark

ExecutionEngine SPI  -> Temporal / Hatchet / Conductor 适配器
HarnessAdapter SPI   -> DSH / OpenHands SDK / 其他 harness
PolicyEngine SPI     -> AGT / OPA 类策略
EvidenceSink SPI     -> 追加式事件 + OTel trace
EvalAdapter SPI      -> Inspect / SWE-bench / 自定义质量基准
```

关键自建数据：`EndpointResourceProfile`、`SubtaskContract`、`RunEvent`、`ScheduleDecision`、`PlanEvidence`、`ResourceLease`、`BudgetLedger`、`ApprovalEvent`。核心不变量：缺验收字段不得调度；预算/租约/审批 wait 入证据；重试/重规划有上限；策略/估计器版本可重放；默认关闭探索。

## 4. 改造清单

表 2：阶段化改造清单（P0 契约/测试；P1 底座/适配；P2 调度与基准）。

| 阶段 | 改动 | 验收 |
|---|---|---|
| P0 | 明确参考实现包位置（不污染页面生成器）；更新 README/页面状态，保持“设计 N”未实现声明 | 生成器 `--selftest/--check` PASS；文档不夸大 |
| P0 | 新增 `schemas/`：EndpointResourceProfile、SubtaskContract、RunEvent、ScheduleDecision、PlanEvidence、ResourceLease、BudgetLedger、ApprovalEvent | 缺字段拒绝；schema round-trip；版本/指纹可重放 |
| P0 | 扩展 `ops/dsh-multiagent-delivery` 的 leaf gate/夹具到统一 evidence 结构；保留现有 unittest | 测试/`policy_gate --selftest` PASS |
| P0 | 许可/依赖门清单：MIT/Apache 优先；Restate/Inngest/Phoenix/Multica/Claude Code 例外需 owner/到期/回滚 | 核心依赖许可审查通过 |
| P1 | 实现 ExecutionEngine SPI；先接 Temporal 或 Hatchet（二选一）；对接前验证 priority/affinity/恢复/运维 | crash/retry/resume/timer/signal 集成测试通过 |
| P1 | 实现 HarnessAdapter SPI；先接 DSH 与 OpenHands SDK；统一事件/取消/导出/审批/模型指纹 | 两 harness 跑同一最小任务；状态迁移标有损 |
| P1 | 接 OTel；实现 BudgetLedger/Lease/Fencing/Approval 基础；策略可接 AGT（先修 fail-open） | 超预算/并发/旧 token/审批重放否定测试 |
| P2 | 实现 Task Graph Compiler + 硬过滤 + HEFT 列表调度 + 小图 oracle/lower-bound；CP-SAT 可选并标 fallback | fixed/round-robin/fastest/capability-greedy/HEFT/oracle 配对比较 |
| P2 | 从 trace/eval 校准 EndpointResourceProfile；建立固定任务族交付时延基准 | 预注册阈值/停止规则；质量非劣、成本/尾延迟、配对 CI |
| P2 | 页面/README 只写入已落地能力与证据；更新模块版本与 license/attribution | 页面生成校验 PASS；无手改 HTML |
| P3 | 在线重规划、审批等待、跨 harness 扩展（DeerFlow/ADK/MSAF/Omnigent 按需）；默认关闭探索 | 预注册 canary、预算恢复/熔断、回滚 |

**P1 执行状态（2026-12-17）**：
- ExecutionEngine SPI + Temporal 适配器已实现并经离线集成测试（停启恢复/retry/resume/timer/signal/approval 场景的引擎层测试；真实引擎 12/12 检查含已完成/已拒绝/冲突审批重启重放与持久全局幂等键，后者受 workflow retention 限制）；Hatchet 未运行，故 P1 的“Temporal 或 Hatchet 二选一”实际选择 Temporal。
- HarnessAdapter SPI 已有 P0 DSH/OpenHands 两个叶子 adapter；P1 控制面通过注入的 `Harness` 协议调用，DSH 端到端已用本地 OpenAI-compatible stub 验证，OpenHands 未在 P1 端到端中复测。
- 七类 schema、BudgetLedger/Lease/Fencing/Approval/Idempotency 基础、EvidenceSink 与本地 OTel 兼容 trace 元数据已实现并入离线测试（预算按币种/最小单位精确校验；恢复层支持证据/治理对账）；**策略层未接 AGT**（AGT fail-open 未修）。
- P2 各行（Task Graph Compiler + HEFT/oracle、trace/eval 校准、固定任务族配对交付时延基准）**未实现/未证明**；P3 在线重规划同样未实现。
- 公开页与 module.json 已于 2026-12-17 更新：P1 最小控制面状态已写入页面，§4.8 完整生产级多级调度/在线重规划/交付时延仍为设计 N；module 版本 `2026-12-17.6`。

## 5. 当前验证结论

详见 [ops/dsh-multiagent-delivery/VERIFICATION.md](../dsh-multiagent-delivery/VERIFICATION.md)：Temporal、Hatchet、Conductor、LangGraph、MSAF、ADK、CrewAI、OpenAI Agents、DSH、OpenHands SDK、SWE-agent、Hive、Omnigent、AGT、OTel、Langfuse SDK、Inspect、SWE-bench 的最小/深度路径已验证；LoopForge（Go 测试/Docker）及 Paperclip/Multica 仍为部分/静态；AGT fail-open、Hatchet CLI 自定义端口、SWE-bench 真实镜像代理、Python≥3.11 是集成前必须处理的事项。

P0 叶子 adapter（`ops/aihub-adapters/`）已于 2026-12-17 落地并完成并发/取消/脱敏 hardening；离线测试在两个阶段均为 50 项：系统 Python `Ran 50 tests`、`OK (skipped=5)`（未安装 OpenHands SDK 时跳过 5 项 OpenHands 用例），Python 3.12 + `openhands-sdk` 1.71.1 venv `Ran 50 tests`、`OK`（无跳过）；测试文件与计数为契约 8、DSH adapter 12、DSH real 2、DSH real failures 4、OpenHands adapter 4、OpenHands hardening 11、OpenHands tool flow 1、状态机 hardening 8。DSH 真实路径只用本地 OpenAI-compatible stub/关闭端口，OpenHands 只用 `TestLLM`/本地 stub 与 fake Conversation，无真实模型凭据；仅证明协议、生命周期、并发状态机、取消与本地工作区执行路径，未接入真实模型 provider。已实现范围仅 DSH（已安装 `0.3.0-rc.2`；vendor 快照 `d87fa15e` 的 `0.3.0-rc.3` 系列未验证）与 OpenHands `1.71.1` 两个叶级 adapter；adapter 无 `close()`/shutdown，run 与事件历史在实例生命周期内无上限驻留内存；两个 adapter 都不执行 `deadline_unix_s`，DSH 不读取 `budget_usd`，OpenHands 仅将 `budget_usd` 透传为 SDK `Conversation(max_budget_per_run=...)` 单次 run 上限；adapter 自身未实现多级调度器/控制面、预算账本/lease/fencing/审批、跨重启持久幂等/恢复、在线重规划或交付时延基准（P1 最小控制面另见 §5.1）。边界与证据见 [ops/aihub-adapters/README.md](../aihub-adapters/README.md) 第 9–10 节。

### 5.1 P1 最小控制面（2026-12-17 落地，离线验证）

`ops/aihub-control-plane/` 已实现 P1 最小控制面回路：`schemas.py` 七类冻结 schema（带版本、canonical JSON、SHA-256 指纹与 round-trip 校验）；`scheduler.py` 的 DAG 编译、能力匹配、fail-closed 硬过滤与两种确定性 baseline 策略（`capability_greedy`/`round_robin`，非 HEFT/oracle）；`governance.py` 的 `BudgetLedger`/`ResourceLease` fencing/`ApprovalGate`/`IdempotencyStore`；`acceptance.py` 的结构化验收 evaluator 与 `registry.py` 的 `HarnessRegistry`；`evidence.py` 的追加式证据 sink、事件游标、脱敏与本地 OTel 兼容 trace 元数据（非 OTel SDK、无 OTLP 网络导出）；`engine.py`/`temporal_engine.py` 的 ExecutionEngine SPI + Temporal 适配器；`control_plane.py` 的最小 submit/run 循环；`state_store.py`/`control_plane_recovery.py` 的单机 SQLite 持久恢复层。详细接口、语义、边界与证据见 [ops/aihub-control-plane/README.md](../aihub-control-plane/README.md)。

- 测试命令：`python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v`（仓库根；模块根命令等价）。2026-12-17 18:11:23–18:13:45 +08:00 最终复核（Python 3.14.4，存在已安装 DSH CLI 与 3FS 上的 Temporal CLI/venv）结果：`Ran 333 tests in 131.285s`、`OK`、无跳过；13 个测试文件分项为 schema 52、scheduler 52、governance 38、acceptance+registry 39、evidence 46、engine 20、Temporal fake 10、Temporal real 1、Temporal durable 8、StateStore 25、control plane 27、durable recovery 14、control plane + DSH e2e 1。证据：`/hf3fs-jd/data/tmp/aihub-p1-20261217/P1_FINAL3_EVIDENCE.md`。
- 引擎边界：仅验证单机 Temporal `start-dev` + SQLite 与本地 worker；`start-dev` 非生产部署，未验证生产 HA/吞吐、多节点、Postgres、TLS/认证；`ExecutionEngine` SPI 尚未接入 `ControlPlane`/`DurableControlPlane`，二者是并列组件；最小控制面循环的 deadline 只在 checkpoint 检查（无后台定时器），审批只做 pre-dispatch，无运行时 `approval_required` 等待状态机。Temporal 审批决策持久在 workflow history：对已完成/已拒绝/冲突路径，重启后同决策重放幂等、冲突重放 `EngineConflictError`、审批后冲突 signal 使进行中的 workflow fail-closed；已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定（query `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError` 而非幂等 no-op/`EngineConflictError`）；持久全局 idempotency-key 仅在同一 Temporal 命名空间内有效且受 workflow retention 限制；这些能力仅在引擎组件层验证。
- 预算与恢复边界：账本按币种/`currency_minor_unit` 精确匹配，不做汇率或单位换算；`require_budget_cap=False` 时零/未设预算可调度通过硬过滤，执行时对已设预算的 subtask，profile 单次成本预占超过可用额度仍 fail-closed（未设预算不预占）；恢复层仅单机 SQLite，可对账追加式证据领先快照（已有前缀按规范化 JSON 逐条相等才补齐，非原始字节比对）与治理快照落后于已记录 outcome，其他分歧/回退 fail-closed。
- 其他边界：无真实模型凭据或外部生产操作；DSH e2e 只用本地 OpenAI-compatible stub；OpenHands 未在 P1 e2e 中复测；Hatchet 未运行（无 Docker/Postgres/远端 server）；AGT 未集成；无 P2 HEFT/oracle 配对交付时延基准；无在线重规划。
- 公开页状态：AIHub 总览与交接子页已于 2026-12-17 更新；页面写明 P1 最小控制面回路已实现并离线测试，§4.8 的完整生产级多级调度器、在线重规划与 P2 交付时延改善仍未实现/未证明；module 版本 `2026-12-17.6`。
- 证据路径：`/hf3fs-jd/data/tmp/aihub-p1-20261217/`（`P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`、`preflight-engine.md`、`control-plane-interface.md`、`temporal-smoke/`、`engine-e2e/`；前一轮 `P1_FINAL2_EVIDENCE.md` 等保留）。

**不要把上述模块验证、P0 叶子 adapter 离线测试或 P1 最小控制面离线测试当作完整生产级多级调度器、生产 HA/多节点持久执行、P2 HEFT/oracle 配对交付时延改善、真实模型凭据或外部生产运维已实现的证据。** 下一步（如获授权）：评估是否将 ExecutionEngine/Temporal 接入控制面循环、在具备 Docker 或可达 server 后复评 Hatchet、修复 AGT fail-open 后再评估策略集成，并做固定 workload 的 P2 配对 A/B；公开页与 module.json 已于 2026-12-17 同步，后续只在能力/证据变化时更新。
