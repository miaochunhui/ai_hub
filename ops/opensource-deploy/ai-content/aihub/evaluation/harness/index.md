---
title: AIHub 详细：Harness 轴测评
lead: 正交测评的 Harness 轴：固定模型 deepseek-flash，在统一 30m 题库（64 题、单项目约 30 分钟题量）上以单个项目交付测评 7 款 harness，主指标为整体交付耗时与完整性；历史 harness.html v035 六臂横评作为参考归档，不混算。
description: AIHub Harness 轴测评：固定 deepseek-flash、统一 30m 64 题项目级交付（k=5、cap 1800s、整体交付耗时+完整性）；历史 v035 参考。
asof: 2026-12-23
---

**所属总览。** [Soft Skills 实验](../harness/index.html) · [返回 AIHub 总览](../../index.html) · [测评标准](../../standards/index.html) · [测评结果](../../results/index.html) · [Model 轴](../model-compare/index.html) · [历史完整页](https://docs.miaochunhui.cn/projects/opensource/harness.html)

## 1. 统一 Harness 轴测评（正式）

- **固定模型**：ModelHub `deepseek-flash`（max）；只改变 harness，避免模型差异污染 harness 排名。
- **统一题库与口径**：30m 档 = 64 题（8 categories ×8）作为一个完整项目，由 harness 一次交付；每个（harness×repeat）一个独立项目工作区/HOME/进程组，不按单题拆沙箱/逐题 timeout；项目全局 cap **1800s**。
- **重复**：k=5；7 臂：`pi`、`opencode`、`claude-code`、`dsh`、`codex`、`antigravity`、`openworker`；同项目包/工具链/模型/版本/cap。
- **主指标**：整体交付耗时（每次项目交付 wall-clock，5 次全部纳入，超时 cap 右删失标 `*`，5 次均值+明细）与完整性（完整/5、`completeness`、独立 verifier 交付后校验）并列；complete-only makespan 仅辅助。
- **当前 30m 结果（k=5，整体交付耗时均值 / completeness 均值（passed/planned））**：openworker 415.16s / 0.9750（312/320，修复后单独同协议补跑，`PROJECT_TASKS.md` 短指针，非原 7 臂同轮，不宣称 SOTA）；opencode 518.02s / 0.9906（317/320）；pi 850.58s / 0.9969（319/320）；antigravity 916.43s / 0.9969；claude-code 940.63s / 0.9969；codex 1021.65s / 0.9969；dsh 1446.75s* / 0.9969（1 次 cap 右删失）。completeness 均值 = 全部 5 次 run 的 Σpassed/Σplanned，不过滤失败/超时、每题等权；定义见 [测评标准](../../standards/index.html)。当前统一 30m 题库为 bank-A 64 题；旧 5-bank 逐题研究仅历史/domain 诊断；模型轴固定 dsh 的正交测评待统一 30m 重跑。

## 2. 历史参考：多 Agent Harness 横向评测 v035

> 完整归档：[harness.html](https://docs.miaochunhui.cn/projects/opensource/harness.html)（v035 · 六臂 · k=3 · effort=high；24 题 Terminal-Bench 类任务，32 并发/16GB；与 AIHub 30m 项目级协议不同，**不能混算或直接排名**）。

v035 公平对照（每臂 72 job，432 job；24 题×k=3）关键点：

| 臂 | effective full | reward 率 | timeout | 3/3 题 | 成功任务耗时(s) | 惩罚墙钟(s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pi | 68/72 | 94.4% | 3 | 21/24 | 658.3 | 730.6 |
| opencode | 46/72 | 63.9% | 26 | 9/24 | 890.8 | 1234.2 |
| claude-code | 63/72 | 87.5% | 9 | 18/24 | 611.9 | 779.9 |
| dsh | 64/72 | 88.9% | 7 | 20/24 | 652.6 | 789.8 |
| codex | 66/72 | 91.7% | 5 | 19/24 | 662.5 | 770.5 |
| antigravity | 67/72 | 93.1% | 2 | 19/24 | 552.7 | 624.5 |

- 历史结论：没有单臂在所有指标上同时占优；综合效率首选 `antigravity`，成功率点估计首选 `pi`；仅限该页协议（24 题、Flash、固定镜像、全 high、k=3），不能据此声称通用 Harness 排名。
- 与 AIHub 新口径差异：v035 是 24 题 Terminal-Bench 类、k=3、effort/容量对照；AIHub Harness 轴是 30m 64 题完整项目、k=5、整体交付耗时+完整性。
