---
title: AIHub 详细：测评标准 · 全量测试
lead: 外部知名 benchmark 题库 Top 30 清单、聚类与本地资产路径；Top 10 合计 29,589 题/任务，Top 11–30 合计 71,729，Top 30 合计 101,318（单位含题/任务/实例，口径见下）；其余题库折叠。
description: 全量测试题库：Top 30 benchmark 排序、题量合计 101,318（Top10 29,589）、聚类分析与 GitLab/3FS 资产路径。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [测评标准](../index.html) · [Domain 聚类](./domains/index.html) · [数据共享](../../data-sharing/index.html)

**口径与合计。** 按页面收录版本/快照统计规范评测集；**Top 10 合计 29,589**，**Top 11–30 合计 71,729**，**Top 30 合计 101,318** 题/任务/实例。统计单位随 benchmark 语义不同（题/任务/实例/配置数），不是统一难度单位；版本/子集变化会改变总量（例如 SWE-bench 完整 test 2,294、Terminal-Bench v4.1.0 68 会分别改变合计）。本页只做覆盖统计，不构成效果排名；外部题库尚未全量跑分，当前实测仍为自建 3m/10m/30m/多题库 套件（[测评结果](../../results/index.html)）。

## Top 30 benchmark 题库

## Top 30 benchmark 题库

**Top 10（29,589）**

| # | Benchmark | 题量 | 口径/版本 |
| ---: | --- | ---: | --- |
| 1 | MMLU | 14,042 | test |
| 1 | MMLU-Pro | 12,032 | test |
| 2 | HumanEval / HumanEval+ | 164 | 同一 164 prompt；+ 严格测试 |
| 3 | SWE-bench Verified | 500 | Verified 子集 |
| 4 | GAIA | 466 | validation+test；gated |
| 5 | GPQA Diamond | 198 | Diamond |
| 6 | AIME 2024/2025 | 60 | 每年 30 |
| 7 | OSWorld | 368 | test_all（旧 369） |
| 8 | WebArena | 812 | test.raw.json |
| 9 | Terminal-Bench | 47 | 快照 bcbb24f5；v4.1.0=68 |
| 10 | τ²-bench / tau2-bench | 900 | text-v1：6 语言×3 域×50 |

**Top 11–30（71,729）**

| # | Benchmark | 题量 | # | Benchmark | 题量 |
| ---: | --- | ---: | ---: | --- | ---: |
| 11 | BFCL v3 | 5,251 | 12 | SWE-bench Pro | 642 |
| 13 | SWE-Lancer | 1,488 | 14 | LiveCodeBench | 880 |
| 15 | Aider Polyglot | 225 | 16 | BIG-bench | 204 |
| 17 | GSM8K | 1,319 | 18 | MATH-500 | 500 |
| 19 | MBPP | 974 | 20 | DS-1000 | 1,000 |
| 21 | MLE-bench | 75 | 22 | MLAgentBench | 13 |
| 23 | MT-Bench | 80 | 24 | Arena-Hard-Auto | 500 |
| 25 | WebVoyager | 643 | 26 | MiniWoB++ | 100 |
| 27 | WorkArena-L1 | 19,912 | 28 | CodeContests | 13,328 |
| 29 | RepoBench v1.1 | 23,561 | 30 | Spider 1.0 | 1,034 |

口径：BFCL v3 本地 JSONL；SWE-bench Pro V2=642（v1 731）；BIG-bench 为 204 tasks；WorkArena-L1 19,912 instances/33 任务；RepoBench v1.1 三项 splits 合计（8033+7618+7910）；其余为公开 eval/test 题数；详细版本见 3FS manifest。

## 聚类与本地资产

- **聚类**：知识/数学（MMLU/MMLU-Pro、GPQA、AIME、GSM8K、MATH-500）、编码/仓库（HumanEval、SWE-bench、SWE-Lancer、LiveCodeBench、Aider、MBPP、DS-1000、CodeContests、RepoBench）、终端/网页/桌面（Terminal-Bench、OSWorld、WebArena、WebVoyager、MiniWoB++、WorkArena）、工具调用（τ²-bench、BFCL）、ML（MLE-bench、MLAgentBench）、综合（BIG-bench、MT-Bench、Arena-Hard、Spider）。
- **本地资产**：3FS `/hf3fs-jd/shared/aihub/aihub-benchmarks-full-20261219/`（`data/`、`assets-manifest.json`、`folded-manifest.json`）；GitLab `mch/aihub-vendor:benchmarks/`；多数只镜像代码/元数据，GAIA/Terminal-Bench tasks/OSWorld VM/WebArena 站点/tau2 部分数据等未完整镜像，需按官方版本补齐。
- **边界**：Top 30 为编辑排序（覆盖度/知名度），非严格计量；折叠其他题库未计入；外部题库尚未全量跑分，不与自建 3m/10m/30m/100m/5-bank 混算；接入需固定版本/快照/许可、隔离环境、独立 verifier，记录 harness/模型/超时/并发/预算，先 pilot 再聚类对比。
- **单位提醒**：合计跨题/任务/实例/配置，不能当同质样本量；按 benchmark 分别报告，不把 101,318 当作同难度题池。
