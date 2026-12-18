---
title: AIHub 详细：参考架构与产品 · DSH 评测基线（首版）
lead: DSH 单一固定配置在 3 个编码任务上的首版评测基线：墙钟时间、独立验收质量与限制。
description: DSH 首版评测基线：3 个编码任务的墙钟时间与独立验收质量，含配置、证据与限制。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## DSH 评测基线（首版，2026-12-18）

**定义。** 评测基线（evaluation baseline / reference arm）是在冻结的单一 `model × harness × protocol × environment × constraints` 配置下，对固定任务集执行并以独立验收判定的质量与墙钟时间测量。它是后续模型、harness 与调度方案对照的参考臂，不构成“更快/更好”的结论；成本与合规不作为门控，token/费用仅作非门控观测。

**配置。** `@deepseek-ai/dsh` **0.3.0-rc.2**（profile `headless`，Node v24.23.0）；provider `modelhub`、model `deepseek-flash`、API `openai-responses`、`reasoningEffort=max`；每次在全新 git 工作区执行；命令 `dsh --profile headless --json - < prompts/<task>.txt`。单任务墙钟从 DSH 进程派发到退出（不含事后验收），超时 600s；验收由仓库测试、独立隐藏测试、protected 文件 SHA256 校验与允许修改路径检查组成；质量分 0–5。

**结果。** 3/3 任务退出 0、仓库测试与隐藏测试全部通过、修改范围均在允许路径内、质量均为 5/5。

| 任务 | 类型 | 墙钟 | 仓库测试 | 隐藏测试 | 质量 | 修改 |
| --- | --- | ---: | --- | --- | ---: | --- |
| `task1-bugfix-intervals` | 带单元测试的 bug 修复 | 7.046s | 9/9 PASS | 13/13 PASS | 5/5 | `intervals.py` |
| `task2-feature-csvstats` | 带验收测试的小功能 | 15.137s | 4/4 PASS | 8/8 PASS | 5/5 | `csvstats.py` |
| `task3-migration-config` | INI → TOML 迁移与文档更新 | 16.489s | 6/6 PASS | 5/5 PASS | 5/5 | `app/config.py`、`docs/configuration.md`、`README.md`、配置迁移 |

**汇总。** 总墙钟 **38.672s**，均值 **12.891s**，中位数 **15.137s**（最短 7.046s，最长 16.489s）；31 次工具调用；token 观测：input 10,102 / output 8,145 / total 199,751（cache-read 181,504），仅作非门控观测。

**限制。** n=3 的小型合成单次任务，仅测一个模型/配置（`modelhub/deepseek-flash`、`reasoningEffort=max`）；DSH 包未嵌入源码 commit，仅记录版本与 package-lock 完整性；headless 继承宿主机 `danger-full-access` preset，适用范围由 git diff/路径检查约束；可见测试对 agent 可见，隐藏测试与 protected 校验用于降低篡改风险；墙钟不含事后验收；未测 GUI、多轮交互、真实 AIHub 控制面集成与成本/合规维度。

**复现与证据。** 代码见仓库 `ops/aihub-baseline/`；任务、prompt、隐藏测试与原始结果存内部 3FS 数据目录；研究口径与质量判据见 [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html)；新的 30 分钟快速基准见 [30 分钟快速基准（v1）](../benchmark-30min/index.html)。
