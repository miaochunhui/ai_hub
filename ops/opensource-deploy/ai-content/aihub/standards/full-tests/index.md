---
title: AIHub 详细：测评标准 · 全量测试
lead: Top 10 benchmark 题库、简要分析、聚类映射与本地资产路径（GitLab 代码 + 3FS 数据）；其余题库折叠。
description: 全量测试题库：Top 10 benchmark 排序、简要分析、聚类维度与 GitLab/3FS 资产路径。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [测评标准](../index.html) · [数据共享](../../data-sharing/index.html)

**口径。** Top 10 按公开知名度与覆盖广度编辑排序，非严格计量；版本/许可/题量以官方为准。外部题库已尽量下载（路径见下），但尚未在 AIHub 全量跑分；当前实测仍为自建 3m/10m/30m 套件（[测评结果](../../results/index.html)）。

## Top 10 高知名度 benchmark 题库

| # | Benchmark | 简要分析 | 聚类标签 |
| ---: | --- | --- | --- |
| 1 | **MMLU / MMLU-Pro**（知识/学科） | 学科知识与推理基线；选择题，harness 差异不敏感。 | 知识 QA |
| 2 | **HumanEval / HumanEval+**（函数级代码） | 短代码生成与单测；验证直接，非多文件工程。 | 函数编码 |
| 3 | **SWE-bench / Verified**（软件工程） | issue→仓库补丁；定位、多文件、测试；环境/上下文重。 | 仓库修复 |
| 4 | **GAIA**（通用助手/工具网页） | 网页检索、工具、多步推理、难度分级；需本地化环境。 | 通用助手 |
| 5 | **GPQA（Diamond）**（研究生科学） | 博士级科学选择题；抗搜索、难验证；非工具型。 | 科学推理 |
| 6 | **AIME（2024/2025）**（竞赛数学） | 短答案数学竞赛；推理长、验证简单；规模小/污染风险。 | 数学推理 |
| 7 | **OSWorld**（桌面 GUI） | 真实桌面应用多步操作；computer-use/长程；VM 成本高。 | 桌面 GUI |
| 8 | **WebArena**（网页导航） | 自托管多站点浏览器任务；web agent/检索/表单。 | Web 导航 |
| 9 | **Terminal-Bench**（终端/CLI） | 真实 shell/工具/环境任务；CLI/运维与 harness 能力。 | 终端操作 |
| 10 | **τ²-bench / tau2-bench**（工具对话） | 对话+函数调用+领域策略；客服/交易/多轮工具。 | 工具对话 |

## 本地资产路径

**3FS 根：** `/hf3fs-jd/shared/aihub/aihub-benchmarks-full-20261219/`；**GitLab：** `mch/aihub-vendor:benchmarks/`（`https://gitlab.ai4everyone.top/mch/aihub-vendor/-/tree/main/benchmarks`，commit `82479fe`/`3c805c4`）；完整清单见 3FS `assets-manifest.json` 与 GitLab `benchmarks/BENCHMARKS.md`。

| # | Benchmark | 3FS 数据（相对根） | GitLab 代码（相对 benchmarks/） | 状态/边界 |
| ---: | --- | --- | --- | --- |
| 1 | MMLU / MMLU-Pro | `data/mmlu/`、`data/mmlu-pro/` | `mmlu-code/`（MMLU-Pro 无代码库） | MMLU canonical all/ + 数据已下 |
| 2 | HumanEval / HumanEval+ | `data/humaneval/` | `humaneval/`、`humanevalplus/` | 数据/代码已下 |
| 3 | SWE-bench / Verified | `data/swe-bench/princeton-nlp__SWE-bench_Verified/` | `swe-bench-code/` | Verified 数据 |
| 4 | GAIA | `data/gaia/gaia-benchmark__GAIA/` | — | HF gated（仅 README） |
| 5 | GPQA | `data/gpqa/repo-data/` | `gpqa/` | HF gated；repo dataset.zip 已解压 CSV |
| 6 | AIME 2024/2025 | `data/aime/` | — | AIME 数据已下 |
| 7 | OSWorld | `data/osworld/repo-data/evaluation_examples/` | `osworld/` | 配置 449 文件；VM 未镜像 |
| 8 | WebArena | `data/webarena/repo-data/` | `webarena/` | config+environment_docker+media；站点运行资产未镜像 |
| 9 | Terminal-Bench | `data/terminal-bench/repo-data/` | `terminal-bench/` | 代码/元数据；tasks/ 未镜像 |
| 10 | τ²-bench | `data/tau2-bench/repo-data/data/` | `tau2-bench/` | 部分 8 文件；代码已下 |

## 聚类维度与后续测试

**聚类：** 知识/数学（MMLU/MMLU-Pro、GPQA、AIME；比较模型/effort、检索与代码执行）；编码（HumanEval、SWE-bench；比较工具/规划/验证/上下文）；终端/网页/桌面（Terminal-Bench、WebArena、GAIA、OSWorld；比较工具面/环境/权限/成本）；工具对话/策略（τ²-bench；协议/多轮状态/约束）。每题记录模态、工具需求、交互步数、写操作范围、验证方式、时间敏感、污染风险；按类分别汇总 pass/quality、makespan/p95、token/成本，避免跨类型混算。

::: details 其余常用 benchmark 题库与来源（展开）
- **其他常用题库：** AgentBench、WebVoyager、MiniWoB++、WorkArena/BrowserGym、BFCL、LiveCodeBench、Codeforces、Aider Polyglot、SWE-bench Pro、SWE-Lancer、MLE-bench、MLAgentBench、HELM、BIG-bench、MT-Bench、Arena-Hard/Chatbot Arena、MMLU-Pro、GPQA 子集、AIME 往年、MATH/GSM8K/Math500、MBPP、RepoBench、DS-1000、Spider/Text-to-SQL、ToolBench、τ²-bench 其他领域与 WebArena 变体。
- **现有 AIHub 资料：** [SOTA Benchmark 调研与质量标准](../../architecture/benchmarks/index.html)、[自建基准](../../architecture/benchmark/index.html)、[交叉验证](../../architecture/benchmark/sixarm/crossvalidation/index.html)。
- **折叠题库 best-effort 镜像：** 代码（GitLab `benchmarks/`）：`browsergym/`、`aider-polyglot/`、`ds-1000/`、`mle-bench/`、`workarena/`；数据（3FS `data/folded/`）：`bfcl/`、`swe-bench-pro/`、`bigbench/`、`livecodebench/`、`repobench/`、`code-contests/`、`mt-bench/`（README/部分）、`gsm8k/`、`math-500/`、`mbpp/`。大体积/超时未镜像：AgentBench、MiniWoB++、LiveCodeBench repo、Arena-Hard、Spider、MT-Bench/CodeContests/RepoBench/LiveCodeBench test 全量、HELM/BIG-bench repo/ToolBench 等。
- **接入要求：** 固定版本/数据快照/许可；每题隔离环境与独立 verifier；记录 harness/模型/超时/并发/预算；先 pilot，再做聚类对比；外部榜单与本页自建结果不得混算。
:::

**边界。** Top 10 为编辑判断；受限/大体积项未完整镜像（GAIA gated；OSWorld/Terminal-Bench/tau2 环境资产；WebArena 站点资产；大体积折叠集），尚未全量跑分，不构成效果排名。
