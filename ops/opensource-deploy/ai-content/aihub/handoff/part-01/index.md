---
title: AIHub 详细：交接与继续开发 · 17 交接与继续开发（新机器）
lead: 17 交接与继续开发（新机器）
description: 17 交接与继续开发（新机器）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

## 17 交接与继续开发（新机器）

本节是给后续 agent 的交接入口，不是新的产品承诺；新机器应以 GitLab 代码与 3FS 数据为准，不依赖 hadoop6 的本地工作树。当前主线是 **harness of harnesses**：AIHub 负责调度与选择，叶级 harness 只实现 `Harness` 协议，实现可替换。P0 叶子 adapter 已落地（`ops/aihub-adapters/`）；P1 最小控制面已实现并离线验证（`ops/aihub-control-plane/`），2026-12-17 18:11:23–18:13:45 +08:00 最终复核（`P1_FINAL3_EVIDENCE.md`）`Ran 333 tests in 131.285s`、333 项测试全部通过、无跳过：七类 schema、DAG 编译/硬过滤/能力匹配与确定性基线调度（`capability_greedy`/`round_robin`，非 HEFT/oracle）、`BudgetLedger`/`ResourceLease` fencing/`ApprovalGate`/幂等、结构化验收/evaluator/`HarnessRegistry`、追加式证据与本地 OTel 兼容 trace 元数据、`ExecutionEngine` SPI + Temporal 适配器、最小 submit/run 循环与单机 SQLite `StateStore`/`DurableControlPlane` 恢复层；恢复层支持证据追加领先快照与治理快照落后 outcome 的对账；Temporal 审批决策持久重放/冲突（已完成/已拒绝/冲突路径：重启后同决策重放幂等、冲突重放 `EngineConflictError`、审批后冲突 signal 使进行中的 workflow fail-closed；已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定，query `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError`）与持久全局 idempotency-key（仅同一 Temporal 命名空间内、受 workflow retention 限制）；预算账本强制币种/最小单位精确匹配（不做汇率换算）。Temporal 仅单机 `start-dev` + SQLite 离线验证，Hatchet 因主机无 Docker/Postgres 未运行，AGT 未集成。**未实现/未测量**：§4.8 的完整生产级多级 AIHub 调度器、HEFT/CP-SAT/oracle 基线、在线重规划、将 `ExecutionEngine`/Temporal 接入 `ControlPlane` 循环、生产 HA/多节点/TLS/认证、P2 固定负载配对交付时延基准；无真实模型凭据。

### 表 37：交接入口与数据位置（口径：2026-12-17/18 更新；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）

| 用途 | 位置 | 说明 |
| --- | --- | --- |
| 主代码 | `ssh://git@192.168.1.206:2222/mch/ai_hub.git`，`main` | AIHub 文档、页面生成器、`ops/aihub-harness-contract/`、`ops/aihub-adapters/`、`ops/aihub-control-plane/`、`ops/dsh-multiagent-delivery/`、`ops/aihub-integration/`；新机器从 GitLab clone，不使用本机 `/data/dev/ai_hub`。 |
| 完整交接与源码归档 | `ssh://git@192.168.1.206:2222/mch/aihub-vendor.git`，分支 `handoff-20261216` | `HANDOFF.md`（完整交接）、`sources/`（**59** 个 scoped 竞品源码归档，2026-12-17/18 归档，source-only：8 个 2026-12-16 legacy 归档保留 + 51 个新增，分层为 41 个 `curated_evaluated` + 2 个显式控制面 + 13 个 strategy.md 表15 竞品 + 3 个相邻模型路由；清单与校验见 `SOURCES.md`/`SOURCES.sha256`；经代理传输的归档另做 PAX commit + GitHub tree 哈希校验，闭源/商业 SaaS 与无公开源码仓库的产品不在范围内，归档源码不等同于可生产运行）、`verification/`、`research/`。该仓 `main` 目前只有占位 README，必须 checkout 交接分支。 |
| 3FS 验证数据（P0 模块与 adapter） | `/hf3fs-jd/data/tmp/aihub-module-tests-20261216/` | 模块验证证据、venv、日志、镜像 tar 与 Temporal CLI/SDK venv；新机器只读写 3FS，不复制到本机代码目录。 |
