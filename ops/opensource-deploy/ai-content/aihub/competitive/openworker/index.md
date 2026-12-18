---
title: AIHub 详细：竞品分析 · OpenWorker 实测
lead: OpenWorker 实测（2026-12-18，deepseek-flash max）：结论、口径、启示与边界（第 18 章）。
description: OpenWorker 实测结论与边界。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [竞品分析](../index.html)

[返回竞品分析](index.html)

## 18 竞品分析：OpenWorker 实测（2026-12-18，deepseek-flash max）

**结论。** 对文章《吴恩达出手，又一个 Agent 神器开源！》中的 `andrewyng/openworker`（MIT；main commit `5cc16c23c8dd9f196f26d341b825fac956fc9e7a`；抓取时 23,847 stars）做了源码下载与端到端实测。核心能力真实可跑：Agent Teams 多 Agent 协调、真实 Claude Code → Codex 协作、Harness SDK 与文件整理示例、Claude/Codex Skill 安装器均验证通过；但存在安装摩擦、模型接入与 effort 透传缺口、以及应用层权限边界，不能等同于“开箱即用”或官方 vendor 账号/模型验证。

**实测口径。** 本机 Linux x64、Node v24.23.0；模型统一为 ModelHub `deepseek-flash`，通过本机 loopback 代理向 OpenAI Responses / Chat Completions 请求注入 `reasoning_effort: "max"`（Claude Code 走 Anthropic `/v1/messages`，代理同样注入并返回 thinking，但最高档映射未独立证实）。测试客户端只使用 dummy key，真实 `MODELHUB_API_KEY` 由代理读取；未使用真实 vendor 凭证，未修改 `ai_hub` 或 `aihub-vendor`。完整证据在 3FS `/hf3fs-jd/data/tmp/aihub-openworker-20261218/`（`OPENWORKER_TEST_SUMMARY.md`、`agent-teams-vendor-flow-report.md`、`external-workers-analysis.md`、`harness-organizer-test-report.md`、`skill-install-test-report.md`、`agent-teams-teamflow-report.md`、`model-preflight.md`）。

## 表 38 分页

表 38 的 6 个特性按 Agent Teams 与 SDK/Skill 分两页展示：

- [Agent Teams 实测（表 38 1/2）](./agent-teams/index.html)：真实 Claude Code → Codex 流程、native 团队流、基础 CLI/provider。
- [Harness SDK 与 Skill 安装器（表 38 2/2）](./sdk-skill/index.html)：文件整理示例、Skill 安装器、外部 runtime 与上游测试。

**对 AIHub 的启示。** OpenWorker 验证了多 Agent 分工、独立验证、worktree 隔离与本地集成的工程可行性，也印证“编排 + 工具 + 审批”层正在快速商品化；其审批与权限仍是应用层 scope，不是硬沙箱，且没有跨模型×harness 的统一证据、可迁移治理或合规交付能力。AIHub 的差异仍在跨 harness 的受测矩阵证据、运行时强制治理、可导出与回滚 SLA，以及受监管私有化交付；OpenWorker 可作为 Agent Teams / Harness SDK 类工具的上游对照与集成对象，而不是被直接替换的同类控制面。

**边界。** 本次实测不是安全审计或性能 benchmark；不验证真实 Claude/GPT 模型额度与 vendor 策略，不验证 Desktop App（macOS/Windows 安装包）、Chrome 预览、完整浏览器 Board UI 或交互式审批；`deepseek-flash` 在 Claude `/v1/messages` 路径的 `max` 档位映射未独立证明；所有测试目录与安装保留在 3FS，未修改 `ai_hub` 或 `aihub-vendor` 源码归档。
