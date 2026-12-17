---
title: AIHub 详细：交接与继续开发
lead: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
description: 交接入口、GitLab 代码、3FS 数据、已完成/未完成事项与下一步。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 17 交接与继续开发（新机器）

本节是给后续 agent 的交接入口，不是新的产品承诺；新机器应以 GitLab 代码与 3FS 数据为准，不依赖 hadoop6 的本地工作树。当前主线是 **harness of harnesses**：AIHub 负责调度与选择，叶级 harness 只实现 `Harness` 协议，实现可替换；多级 AIHub 调度器仍为 §4.8 设计 N，未实现、未测量。

### 表 37：交接入口与数据位置（口径：2026-12-16 交接时点；验证数据保留在 3FS，代码以 GitLab 为唯一共享源）

| 用途 | 位置 | 说明 |
| --- | --- | --- |
| 主代码 | `ssh://git@192.168.1.206:2222/mch/ai_hub.git`，`main` | AIHub 文档、页面生成器、`ops/aihub-harness-contract/`、`ops/dsh-multiagent-delivery/`；新机器从 GitLab clone，不使用本机 `/data/dev/ai_hub`。 |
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

**完成状态。** `ops/aihub-harness-contract/` 已定义 `HarnessDescriptor`、`TaskEnvelope`、`RunEvent`、`HarnessResult` 与 `Harness` 协议，并有 9 个替换/协议测试；`backend` 与 `implementation_digest` 不属于 `scheduler_view`，更换实现时通过 `assert_replacement_compatible` 检查。另有单级 DSH 策略闸门和 2026-12-16 候选模块验证摘要。

**继续顺序。** 先为 DSH 与 OpenHands SDK 实现 `Harness` 协议的真实 adapter（固定源码版本/摘要，不在调度层 import provider SDK）；再实现 TaskEnvelope/SubtaskContract/EndpointResourceProfile 等控制面 schema 与预算/lease/审批测试；随后接入 Temporal 或 Hatchet 的持久执行适配并在 3FS 落盘证据；最后再做固定工作负载的 HEFT/round-robin/fastest/capability-greedy/oracle 配对交付时延实验。不要跳过契约测试直接写多级调度。

**已知阻塞。** AGT 的未知策略名部分动作 fail-open 必须先修补；Hatchet CLI 自定义端口自检异常需用 SDK 显式 endpoint；LoopForge Go 单测 18 失败且 Docker registry 受限；SWE-bench 真实镜像需要预加载或代理；Paperclip/Multica 仅静态检查；Arize Phoenix 为 ELv2，不进入核心默认依赖。

**验证边界。** 以上模块验证只证明模块级最小/深度路径，未接真实模型，未完成多级 AIHub 控制面串联，不能作为交付时延已改善的证据；完整报告与已知限制见 `aihub-vendor@handoff-20261216` 的 `HANDOFF.md`、`verification/` 与 `research/`。
