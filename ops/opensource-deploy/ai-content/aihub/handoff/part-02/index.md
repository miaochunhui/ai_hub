---
title: AIHub 详细：交接与继续开发 · 表 37：交接入口与数据位置（口径：2026-12-17/18 更新；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）（续）
lead: 表 37：交接入口与数据位置（口径：2026-12-17/18 更新；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）（续）
description: 表 37：交接入口与数据位置（口径：2026-12-17/18 更新；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 37（续）**

| 用途 | 位置 | 说明 |
| --- | --- | --- |
| 3FS 验证数据（P1 控制面） | `/hf3fs-jd/data/tmp/aihub-p1-20261217/` | P1 首轮证据 `P1_EVIDENCE.md`、`p1-results.json`、`p1-logs/`；最终复核 `P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`（前一轮 `P1_FINAL2_EVIDENCE.md` 等保留）；执行引擎预检 `preflight-engine.md`、`temporal-smoke/`、`engine-e2e/`。 |
| 3FS 调研数据 | `/hf3fs-jd/data/tmp/aihub-sota-20261216/` | SOTA 调研、模块清单、集成方案和原始检索数据。 |
| 3FS 实测数据（OpenWorker 竞品） | `/hf3fs-jd/data/tmp/aihub-openworker-20261218/` | 2026-12-18 OpenWorker 下载与实测：源码 tarball、`OPENWORKER_TEST_SUMMARY.md`、Agent Teams/Claude Code+Codex/Harness SDK/Skill 报告、本地 CLI 安装与日志；结论与边界见[竞品分析](../../competitive/index.html)第 18 章与表 38。 |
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
