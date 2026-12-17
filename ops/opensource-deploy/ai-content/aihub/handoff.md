---
title: AIHub 详细：交接与继续开发
lead: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
description: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 17 交接与继续开发（新机器）

本节是给后续 agent 的交接入口，不是新的产品承诺；新机器应以 GitLab 代码与 3FS 数据为准，不依赖 hadoop6 的本地工作树。当前主线是 **harness of harnesses**：AIHub 负责调度与选择，叶级 harness 只实现 `Harness` 协议，实现可替换。P0 叶子 adapter 已落地（`ops/aihub-adapters/`）；P1 最小控制面已实现并离线验证（`ops/aihub-control-plane/`），2026-12-17 18:11:23–18:13:45 +08:00 最终复核（`P1_FINAL3_EVIDENCE.md`）`Ran 333 tests in 131.285s`、333 项测试全部通过、无跳过：七类 schema、DAG 编译/硬过滤/能力匹配与确定性基线调度（`capability_greedy`/`round_robin`，非 HEFT/oracle）、`BudgetLedger`/`ResourceLease` fencing/`ApprovalGate`/幂等、结构化验收/evaluator/`HarnessRegistry`、追加式证据与本地 OTel 兼容 trace 元数据、`ExecutionEngine` SPI + Temporal 适配器、最小 submit/run 循环与单机 SQLite `StateStore`/`DurableControlPlane` 恢复层；恢复层支持证据追加领先快照与治理快照落后 outcome 的对账；Temporal 审批决策持久重放/冲突（已完成/已拒绝/冲突路径：重启后同决策重放幂等、冲突重放 `EngineConflictError`、审批后冲突 signal 使进行中的 workflow fail-closed；已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定，query `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError`）与持久全局 idempotency-key（仅同一 Temporal 命名空间内、受 workflow retention 限制）；预算账本强制币种/最小单位精确匹配（不做汇率换算）。Temporal 仅单机 `start-dev` + SQLite 离线验证，Hatchet 因主机无 Docker/Postgres 未运行，AGT 未集成。**未实现/未测量**：§4.8 的完整生产级多级 AIHub 调度器、HEFT/CP-SAT/oracle 基线、在线重规划、将 `ExecutionEngine`/Temporal 接入 `ControlPlane` 循环、生产 HA/多节点/TLS/认证、P2 固定负载配对交付时延基准；无真实模型凭据。

### 表 37：交接入口与数据位置（口径：2026-12-17 更新；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）

| 用途 | 位置 | 说明 |
| --- | --- | --- |
| 主代码 | `ssh://git@192.168.1.206:2222/mch/ai_hub.git`，`main` | AIHub 文档、页面生成器、`ops/aihub-harness-contract/`、`ops/aihub-adapters/`、`ops/aihub-control-plane/`、`ops/dsh-multiagent-delivery/`、`ops/aihub-integration/`；新机器从 GitLab clone，不使用本机 `/data/dev/ai_hub`。 |
| 完整交接与源码归档 | `ssh://git@192.168.1.206:2222/mch/aihub-vendor.git`，分支 `handoff-20261216` | `HANDOFF.md`（完整交接）、`sources/`（从 GitHub 下载的 DSH、OpenHands SDK、SWE-agent、Hive、LoopForge、Omnigent、Paperclip、Multica 源码归档）、`verification/`、`research/`。该仓 `main` 目前只有占位 README，必须 checkout 交接分支。 |
| 3FS 验证数据（P0 模块与 adapter） | `/hf3fs-jd/data/tmp/aihub-module-tests-20261216/` | 模块验证证据、venv、日志、镜像 tar 与 Temporal CLI/SDK venv；新机器只读写 3FS，不复制到本机代码目录。 |
| 3FS 验证数据（P1 控制面） | `/hf3fs-jd/data/tmp/aihub-p1-20261217/` | P1 首轮证据 `P1_EVIDENCE.md`、`p1-results.json`、`p1-logs/`；最终复核 `P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`（前一轮 `P1_FINAL2_EVIDENCE.md` 等保留）；执行引擎预检 `preflight-engine.md`、`temporal-smoke/`、`engine-e2e/`。 |
| 3FS 调研数据 | `/hf3fs-jd/data/tmp/aihub-sota-20261216/` | SOTA 调研、模块清单、集成方案和原始检索数据。 |
| 交接指针 | `ai_hub/HANDOFF.md`、`aihub-vendor/HANDOFF.md` | 前者是公开入口；后者是包含原机细节、测试报告与继续顺序的完整交接。 |

```bash
# 新机器上拉取代码（GitLab）
git clone ssh://git@192.168.1.206:2222/mch/ai_hub.git
git clone -b handoff-20261216 ssh://git@192.168.1.206:2222/mch/aihub-vendor.git

# 验证数据从 3FS 读取；不要依赖 hadoop6 本地路径
ls /hf3fs-jd/data/tmp/aihub-module-tests-20261216/
ls /hf3fs-jd/data/tmp/aihub-sota-20261216/
ls /hf3fs-jd/data/tmp/aihub-p1-20261217/
```

**完成状态。** `ops/aihub-harness-contract/` 已定义 `HarnessDescriptor`、`TaskEnvelope`、`RunEvent`、`HarnessResult` 与 `Harness` 协议，并有 9 个替换/协议测试；`backend` 与 `implementation_digest` 不属于 `scheduler_view`，更换实现时通过 `assert_replacement_compatible` 检查。P0 叶子 adapter 已落地：`ops/aihub-adapters/` 提供真实 DSH headless CLI 与 OpenHands SDK（`Conversation`）两个 `Harness` 实现，共享逻辑 descriptor，覆盖幂等、取消、终态不可变与本地工作区执行；系统 Python 与 Python 3.12 + `openhands-sdk` 1.71.1 两阶段离线测试均通过（各 50 项，系统 Python 跳过 5 项 OpenHands SDK 用例），但未接真实模型 provider（DSH 真实路径用本地 stub/关闭端口，OpenHands 用 `TestLLM`），也未验证生产调度。P1 最小控制面已落地（`ops/aihub-control-plane/`，详见其 `README.md`）：七类冻结 schema（`EndpointResourceProfile`/`SubtaskContract`/`ScheduleDecision`/`PlanEvidence`/`ResourceLease`/`BudgetLedger`/`ApprovalEvent`）、DAG 编译/硬过滤/能力匹配与 `capability_greedy`/`round_robin` 确定性基线调度（非 HEFT/oracle）、`BudgetLedger`/`ResourceLease` fencing/`ApprovalGate`/`IdempotencyStore`、结构化验收 evaluator 与 `HarnessRegistry`、追加式 `EvidenceSink` 与本地 OTel 兼容 trace 元数据（非 OTel SDK、无 OTLP 网络导出）、`ExecutionEngine` SPI + Temporal 适配器、`ControlPlane` 最小 submit/run 循环，以及单机 SQLite `StateStore`/`DurableControlPlane` 恢复层。2026-12-17 18:11:23–18:13:45 +08:00 最终复核（从仓库根 `python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v`）：`Ran 333 tests in 131.285s`、`OK`、无跳过（13 个测试模块；分项计数见 `ops/aihub-control-plane/README.md` §10），含 `ControlPlane` + 真实 P0 DSH adapter + 本地 OpenAI-compatible stub 的离线 E2E（2 个 subtask 均 accepted、2 次 DSH run、lease fencing token [1, 2]、审批 [pending, approved]、预算账本 5 条、reserved=0/spent=200、32 条证据、无残留 DSH 进程）；Temporal 仅单机 `temporal server start-dev` + SQLite 离线验证（引擎级 E2E 12/12 检查为 true，含 server-side dedup、已完成/已拒绝/冲突审批重启重放与持久全局 idempotency-key（已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定，query `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError`；见 `ops/aihub-control-plane/README.md` §7.2）；SDK 耐久 8 个场景 93/93 布尔检查为 true），Hatchet 未运行（本机无 Docker/Postgres/远端 server），AGT 未集成。最终复核前修复：恢复层证据追加领先快照与治理快照落后 outcome 的对账（已有前缀按规范化 JSON 逐条相等可补齐，非原始字节比对；其他分歧 fail-closed）、Temporal 审批决策持久重放/冲突（覆盖已完成/已拒绝/冲突路径；已批准后被取消的 workflow 见 R1 限制）与持久全局幂等键（受 workflow retention 限制）、预算币种/最小单位一致性校验（不做汇率换算；`require_budget_cap=False` 时零/未设预算可通过硬过滤，执行时已设预算的 subtask 若单次成本预占超限仍 fail-closed、未设预算不预占）。**未实现/未测量**：§4.8 的完整生产级多级 AIHub 调度器（P1 最小控制面只是确定性基线控制面回路，不是 §4.8 的完整多级调度器）、HEFT/CP-SAT/oracle 基线、在线重规划、将 `ExecutionEngine`/Temporal 接入 `ControlPlane` 循环、生产 HA/多节点/TLS/认证/多租户，以及 P2 固定负载配对交付时延基准；无真实模型凭据。adapter 边界与证据见 `ops/aihub-adapters/README.md` 第 9–10 节，控制面边界与证据见 `ops/aihub-control-plane/README.md`。

**继续顺序。** P0 adapter 已完成（固定源码版本/摘要，不在调度层 import provider SDK）；P1 最小控制面已实现并经离线测试（schema、预算/lease/审批、验收/registry、证据/本地 trace、引擎 SPI、Temporal 适配器、最小循环、SQLite 恢复），详见 `ops/aihub-control-plane/README.md` 与 `/hf3fs-jd/data/tmp/aihub-p1-20261217/P1_FINAL3_EVIDENCE.md`（首轮证据 `P1_EVIDENCE.md` 与 `P1_FINAL2_EVIDENCE.md` 保留）。下一步（如获授权）：将 `ExecutionEngine`/Temporal 接入 `ControlPlane`/`DurableControlPlane` 循环并补齐生产持久执行；在补齐在线重规划与必要治理后，再实现 §4.8 的完整生产级多级 AIHub 调度器；Hatchet 在具备 Docker 或可达 server 后再复评；AGT 的 fail-open 修复后再评估策略集成；最后做 P2 固定工作负载的 HEFT/round-robin/fastest/capability-greedy/oracle 配对交付时延实验。不要跳过契约测试直接写多级调度。

**已知阻塞。** 完整生产级多级调度器（§4.8）、在线重规划与 P2 交付时延基准未实现/未测量；`ExecutionEngine`/Temporal 适配器尚未接入 `ControlPlane` 循环，二者是并列组件；Temporal 只验证单机 `start-dev` + SQLite，无 Postgres/HA/多节点/TLS/认证或吞吐测试；Hatchet 未运行（主机无 Docker/Podman/containerd/Postgres，`hatchet server start` 依赖 Docker 容器，3FS 上镜像 tar 无法加载，也无远端 server；CLI 自定义端口自检缺陷需 SDK 显式配置）；AGT 未集成；无真实模型凭据。P1 恢复层仅单机 SQLite：证据对账只接受追加文件领先快照且已有前缀按规范化 JSON 逐条相等（非原始字节比对），前缀分歧/游标回退/快照领先证据 fail-closed；治理快照可依据已记录 outcome 对账，冲突则 fail-closed。P1 账本按币种/最小单位精确匹配，不做汇率换算；硬过滤仅在 `require_budget_cap=True` 或显式 `budget_cap_usd` 时要求正预算，零/未设预算可调度（执行时已设预算的 subtask 若单次成本预占超限仍 fail-closed；未设预算不预占）。Temporal 全局 idempotency-key 登记仅在同一命名空间内有效、受 workflow retention 限制；审批决策持久重放/冲突（覆盖已完成/已拒绝/冲突路径）与全局幂等键只在引擎组件层验证，未接入 ControlPlane；已知限制 R1：审批已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定（query `approval_decision=None`；同决策/冲突重放均抛 `EngineStateError`，而非幂等 no-op/`EngineConflictError`）。P0 adapter 仅离线验证且仅支持本地工作区：DSH 已测 `0.3.0-rc.2`、OpenHands 已测 `1.71.1`；adapter 不产生 `approval_required` 事件；两个 adapter 都不执行 `deadline_unix_s`，DSH 不读取 `budget_usd`，OpenHands 仅将 `budget_usd` 透传为 SDK `Conversation(max_budget_per_run=...)` 的单次 run 上限（`<=0` 映射为最小正数 `1e-9`）；adapter 无 `close()`/shutdown，run 与事件历史在实例内存无上限累积；DSH 的 `--approval-policy`/`--permission-mode` 只是 CLI 透传。P1 最小循环的 deadline 只在 checkpoint 检查（无后台定时器，无法抢占阻塞中的 harness 调用），审批仅 pre-dispatch，不执行 verifier 的 `entrypoint`。AGT 的未知策略名部分动作 fail-open 必须先修补；LoopForge Go 单测 18 失败且 Docker registry 受限；SWE-bench 真实镜像需要预加载或代理；Paperclip/Multica 仅静态检查；Arize Phoenix 为 ELv2，不进入核心默认依赖。

**验证边界。** 以上模块验证、P0 adapter 离线测试与 P1 最小控制面离线测试只证明模块级/最小控制面回路路径与单叶子 adapter 协议/生命周期/取消路径（含 `ControlPlane` + 真实 DSH adapter + 本地 stub 的离线 E2E），Temporal 仅单机 dev server + SQLite 的引擎层验证，未接真实模型 provider，未验证生产级多级调度、生产 HA/多节点、在线重规划或 P2 交付时延改善；不能作为 §4.8 完整多级调度已实现或交付时延已改善的证据。P1 证据在 `/hf3fs-jd/data/tmp/aihub-p1-20261217/`（`P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`、前一轮 `P1_FINAL2_EVIDENCE.md`/`p1-final2-results.json`/`p1-final2-logs/`、首轮 `P1_EVIDENCE.md`/`p1-results.json`/`p1-logs/`、`preflight-engine.md`、`temporal-smoke/`、`engine-e2e/`）；完整报告与已知限制见 `aihub-vendor@handoff-20261216` 的 `HANDOFF.md`、`verification/` 与 `research/`。
