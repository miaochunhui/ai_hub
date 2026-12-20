---
title: AIHub 详细：Skills 系统化测试
lead: 对《Skill》专栏开源 skills 的静态评估与两轮 DSH 实测 pilot：20 个 episodes、4 个技能条件全部通过 Q5；技能主要改变验证过程与 token 成本，未改变简单任务结果。
description: Skills 系统化测试：静态评估、DSH pilot1/pilot2、过程/成本指标、局限与扩展测试计划。
asof: 2026-12-20
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [竞品分析（Skill 专栏）](../index.html) · [数据共享](../../data-sharing/index.html)

**方法。** 独立下属 DSH worker 分别完成：① 静态评估（解压归档、读取来源与 SKILL.md、评分/风险）；② 两轮 DSH headless 实测（4 个 3m 任务；模型 `deepseek-flash` max；同 verifier；120s/任务；隔离 fixture/git；记录 pass/quality、token、工具、思考量、修改、失败）。

## 1. 静态评估

| 仓库 | 版本/技能数/许可 | 清晰/可执行/验证/可移植/风险（1–5） | 结论 |
| --- | --- | --- | --- |
| **obra/superpowers** | v7.1.0 / 15 / MIT | 4/5/5/5/风险 4 | 综合 4.35/5；强制型工程方法论：验证闭环、TDD、系统调试、计划、子代理编排（SDD/并行/worktree）与评审最强；成本高、行为覆盖强、需适配 SessionStart/工作区/遥测开关。 |
| **mattpocock/skills** | v1.3.2 / 39 / MIT | 5/4/4/3/风险 3 | 综合 3.90/5；组合式工程纪律库：清晰度、上下文工程、触发式 description、双轴评审；24/39 为 user-invoked，部分依赖 `gh`/`glab` 与 repo setup。 |
| **addyosmani/agent-skills** | 26 / MIT | — | 生产工程规范：API/接口、上下文工程、代码评审、测试、调试、文档/ADRs、CI/CD；含多 harness 适配与 slash commands。 |
| **anthropics/skills** | 20 / Apache-2.0 | — | 官方 Agent Skills 格式与规范/template；docx/pdf/pptx/xlsx、mcp-builder、frontend-design、claude-api；18/20 有逐技能许可。 |
| **wshobson/agents** | 186 / MIT | — | 94 plugins、162 带 references、199 agents、103 commands；全栈工程技能最广，非递归发现需 2 层目录支持。 |

**高价值技能（静态建议）：** `obra verification-before-completion` → `mp tdd` → `mp diagnosing-bugs` → `mp writing-for-agents` → `obra writing-plans` → `mp code-review` → `obra dispatching-parallel-agents` → `mp grilling`。**策略：** obra 做骨架、mp 做刀刃；先短小零硬依赖技能，再计划/评审/并行，最后 SDD/worktree/tracker；不直接全量导入。三库 232 个 SKILL.md name 全部 kebab-case、无重名。**DSH 缺口：** SessionStart hook 缺失使自动触发退化；user-invoked 的 slash/disable-model-invocation 需映射；缺 `gh`/`glab`/`uv` 时 tracker/evals 退化；需限制 worktree/commit/PR 写入、遥测（`SUPERPOWERS_DISABLE_TELEMETRY=1`）、子代理递归与高 token 成本。

## 2. DSH 实测（4 个 3m 任务，20 episodes）

任务：`task1-bugfix-intervals`、`task2-feature-csvstats`、`task3-migration-config`、`lru-cache`。**Pilot 1**：baseline、`karpathy-guidelines`、`obra systematic-debugging`（各 4 runs，共 12）；**Pilot 2**：`obra verification-before-completion`、`mattpocock tdd`（各 4 runs，共 8；baseline 复用 pilot1，未重跑）。

| 条件 | 通过/Quality | 首次编辑前测试 | output tokens | total tokens | 工具/思考 | wall 均值* |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| baseline（pilot1） | 4/4，Q5.0 | 0/4 | 2,139 | 63,443 | 9.0 tools / 3,363 | 78.2s |
| karpathy-guidelines | 4/4，Q5.0 | 2/4 | 1.27× | 1.19× | — | 80.0s |
| systematic-debugging | 4/4，Q5.0 | 4/4 | 2.68×（5,724） | 1.92× | 1.42× tools / 3.74× think | 91.0s |
| verification-before-completion | 4/4，Q5.0 | 1/4 | 2.02×（4,323） | 1.38×（87,392） | 10.0 tools / 8,136 think | 20.7s* |
| mattpocock tdd | 4/4，Q5.0 | 4/4 | 2.46×（5,256） | 2.20×（139,511） | 12.25 tools / 8,874 think；unittest 2.5/run | 23.2s* |

\* Wall 受并发/队列混杂：pilot1 是 12 run 波次，pilot2 是 8 run 波次（baseline 复用）；不能把 pilot2 较低墙钟当作技能延迟效应。**结果：** 20/20 episodes 通过、Q5、0 超时；所有技能未改变已饱和简单任务的结果，但 `systematic-debugging` 4/4 先测试、`tdd` 4/4 先测试且 unittest 2.5×、`karpathy` 2/4 先测试；输出/总 token 上升 1.2–2.7×。

## 3. 结论、局限与下一步

- **结论：** 简单任务上 skills 主要改变过程保真与成本（先验证、先写测试、更多工具/思考/token），没有带来结果提升；应按任务难度/风险按需启用并设预算；高价值验证必须换成非饱和任务（10m/30m）与 k≥3。
- **局限：** pilot 只覆盖 4 个 3m 简单任务与 4 个技能，k=1；baseline 复用；wall 队列混杂；未测 TDD 与现有 edit-only 约束的冲突（pilot2 在测试受限下仍 4/4 先测试）；未测原生 DSH skill 加载 vs prompt 注入；未测多技能组合/多模型/harness。
- **下一步（见 `skill-test-plan.md`）：** 8 技能 × 5 任务族（bugfix/feature/migration/cli/data-structures）× baseline+长度匹配 placebo；pilot→扩展(k=2)→确认(k≥3/5)；指标含 pass/quality、pass^k、过程保真、token/成本、墙钟 p50/p95、失败/违规；先加任务变体解决 TDD/子代理/计划/评审与任务约束冲突。
- **证据：** 共享数据 `/hf3fs-jd/shared/aihub/aihub-skills-test-20261220/`（`workers/skill-methodology/report.md|json`、`workers/empirical-pilot/pilot-results.md|json`、`workers2/empirical-pilot-2/pilot2-results.md|json`、`workers2/skill-engineering-v2/report.md`、`workers2/skill-test-plan-v2/skill-test-plan.md`）；仓库副本 `ops/aihub-skills-test/`。
