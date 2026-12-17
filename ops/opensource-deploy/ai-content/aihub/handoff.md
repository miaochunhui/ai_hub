---
title: AIHub 详细：交接与继续开发
lead: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
description: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 17 交接与继续开发（新机器）

本节是给后续 agent 的交接入口，不是新的产品承诺；新机器应以 GitLab 代码与 3FS 数据为准，不依赖 hadoop6 的本地工作树。当前主线是 **harness of harnesses**：AIHub 负责调度与选择，叶级 harness 只实现 `Harness` 协议，实现可替换；P0 叶子 adapter 已落地（`ops/aihub-adapters/`），但多级 AIHub 调度器仍为 §4.8 设计 N，未实现、未测量，P1 预算/lease/审批与 P2 交付时延基准同样未实现。

### 表 37：交接入口与数据位置（口径：2026-12-16 交接时点；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）

| 用途 | 位置 | 说明 |
| --- | --- | --- |
| 主代码 | `ssh://git@192.168.1.206:2222/mch/ai_hub.git`，`main` | AIHub 文档、页面生成器、`ops/aihub-harness-contract/`、`ops/aihub-adapters/`、`ops/dsh-multiagent-delivery/`；新机器从 GitLab clone，不使用本机 `/data/dev/ai_hub`。 |
| 完整交接与源码归档 | `ssh://git@192.168.1.206:2222/mch/aihub-vendor.git`，分支 `handoff-20261216` | `HANDOFF.md`（完整交接）、`sources/`（从 GitHub 下载的 DSH、OpenHands SDK、SWE-agent、Hive、LoopForge、Omnigent、Paperclip、Multica 源码归档）、`verification/`、`research/`。该仓 `main` 目前只有占位 README，必须 checkout 交接分支。 |
| 3FS 验证数据 | `/hf3fs-jd/data/tmp/aihub-module-tests-20261216/` | 模块验证证据、venv、日志和镜像 tar；新机器只读写 3FS，不复制到本机代码目录。 |
| 3FS 调研数据 | `/hf3fs-jd/data/tmp/aihub-sota-20261216/` | SOTA 调研、模块清单、集成方案和原始检索数据。 |
| 交接指针 | `ai_hub/HANDOFF.md`、`aihub-vendor/HANDOFF.md` | 前者是公开入口；后者是包含原机细节、测试报告与继续顺序的完整交接。 |

```bash
# 新机器上拉取代码（GitLab）
git clone ssh://git@192.168.1.206:2222/mch/ai_hub.git
git clone -b handoff-20261216 ssh://git@192.168.1.206:2222/mch/aihub-vendor.git

# 验证数据从 3FS 读取；不要依赖 hadoop6 本地路径
ls /hf3fs-jd/data/tmp/aihub-module-tests-20261216/
ls /hf3fs-jd/data/tmp/aihub-sota-20261216/
```

**完成状态。** `ops/aihub-harness-contract/` 已定义 `HarnessDescriptor`、`TaskEnvelope`、`RunEvent`、`HarnessResult` 与 `Harness` 协议，并有 9 个替换/协议测试；`backend` 与 `implementation_digest` 不属于 `scheduler_view`，更换实现时通过 `assert_replacement_compatible` 检查。P0 叶子 adapter 已落地：`ops/aihub-adapters/` 提供真实 DSH headless CLI 与 OpenHands SDK（`Conversation`）两个 `Harness` 实现，共享逻辑 descriptor，覆盖幂等、取消、终态不可变与本地工作区执行；系统 Python 与 Python 3.12 + `openhands-sdk` 1.71.1 两阶段离线测试均通过（各 50 项，系统 Python 跳过 5 项 OpenHands SDK 用例），但未接真实模型 provider（DSH 真实路径用本地 stub/关闭端口，OpenHands 用 `TestLLM`），也未验证生产调度。另有单级 DSH 策略闸门和 2026-12-16 候选模块验证摘要。**未实现**：多级 AIHub 调度器（§4.8 仍为设计 N）、P1 的预算/lease/审批与控制面 schema、持久执行接入，以及 P2 的固定负载配对交付时延基准；adapter 边界与证据见 `ops/aihub-adapters/README.md` 第 9–10 节。

**继续顺序。** P0 adapter 已完成（固定源码版本/摘要，不在调度层 import provider SDK）；下一步实现 TaskEnvelope/SubtaskContract/EndpointResourceProfile 等控制面 schema 与 P1 的预算/lease/审批测试，并在此基础上实现多级 AIHub 调度器；随后接入 Temporal 或 Hatchet 的持久执行适配并在 3FS 落盘证据；最后再做 P2 固定工作负载的 HEFT/round-robin/fastest/capability-greedy/oracle 配对交付时延实验。不要跳过契约测试直接写多级调度。

**已知阻塞。** P0 adapter 仅离线验证且仅支持本地工作区：DSH 已测 `0.3.0-rc.2`、OpenHands 已测 `1.71.1`，无真实模型凭据测试、无持久化/恢复；adapter 不产生 `approval_required` 事件；两个 adapter 都不执行 `deadline_unix_s`，DSH 不读取 `budget_usd`，OpenHands 仅将 `budget_usd` 透传为 SDK `Conversation(max_budget_per_run=...)` 的单次 run 上限（`<=0` 映射为最小正数 `1e-9`），两者都没有 `BudgetLedger`/lease/fencing/审批；adapter 无 `close()`/shutdown，run 与事件历史在实例内存无上限累积；DSH 的 `--approval-policy`/`--permission-mode` 只是 CLI 透传。AGT 的未知策略名部分动作 fail-open 必须先修补；Hatchet CLI 自定义端口自检异常需用 SDK 显式 endpoint；LoopForge Go 单测 18 失败且 Docker registry 受限；SWE-bench 真实镜像需要预加载或代理；Paperclip/Multica 仅静态检查；Arize Phoenix 为 ELv2，不进入核心默认依赖。

**验证边界。** 以上模块验证与 P0 adapter 离线测试只证明模块级最小/深度路径和单叶子 adapter 协议/生命周期/取消路径，未接真实模型 provider，未完成多级 AIHub 控制面串联，不能作为多级调度已实现或交付时延已改善的证据；完整报告与已知限制见 `aihub-vendor@handoff-20261216` 的 `HANDOFF.md`、`verification/` 与 `research/`。
