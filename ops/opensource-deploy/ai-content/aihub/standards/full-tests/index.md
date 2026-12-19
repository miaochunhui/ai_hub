---
title: AIHub 详细：测评标准 · 全量测试
lead: 按知名度排序的 Top 10 benchmark 题库、简要分析与聚类映射；其余题库折叠，供后续按类测试最佳 harness×model 方案。
description: 全量测试题库：Top 10 benchmark 排序与简要分析、聚类维度映射、其余题库折叠与边界。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [测评标准](../index.html)

**口径。** Top 10 按公开知名度（论文/榜单/社区与企业使用）与覆盖广度编辑排序，非严格计量；版本/题量/许可以各官方来源为准。本页是**题库目录与测试规划**，外部 benchmark 尚未在 AIHub 全量运行；当前实测仍为自建 3m/10m/30m 套件（见 [测评结果](../../results/index.html)）。

## Top 10 高知名度 benchmark 题库

| # | Benchmark（类型） | 简要分析 | 聚类标签 |
| ---: | --- | --- | --- |
| 1 | **MMLU / MMLU-Pro**（知识/学科选择题） | 知名度极高的学科知识与推理基线；选择题、覆盖广；对 harness 工具/调度差异不敏感。 | 知识 QA、学科推理 |
| 2 | **HumanEval / HumanEval+**（函数级代码） | 知名度极高的短代码生成与单测基准；验证直接，但不代表多文件工程。 | 函数编码、算法 |
| 3 | **SWE-bench / Verified**（软件工程） | 知名度极高的 issue→仓库补丁基准；定位、多文件修改、测试验证；环境与上下文管理重。 | 仓库修复、多文件 |
| 4 | **GAIA**（通用助手/工具网页） | 知名度极高的 agent 基准；网页检索、工具、多步推理、难度分级；需本地化环境/verifier。 | 通用助手、网页检索 |
| 5 | **GPQA（Diamond）**（研究生科学） | 知名度高的博士级科学选择题；抗搜索、难验证；非工具型，需固定评分口径。 | 科学知识、深度推理 |
| 6 | **AIME（2024/2025）**（竞赛数学） | 知名度高的短答案数学竞赛题；推理长、验证简单；规模小，注意污染/记忆效应。 | 数学推理、竞赛题 |
| 7 | **OSWorld**（桌面 GUI） | 知名度高的真实桌面应用多步操作；适合 computer-use/长程规划；VM/权限成本高。 | 桌面 GUI、computer use |
| 8 | **WebArena**（网页导航） | 知名度高的自托管多站点浏览器任务；适合 web agent/检索/表单流程；站点快照重。 | Web 导航、浏览器 |
| 9 | **Terminal-Bench**（终端/CLI） | 知名度高的真实 shell/工具/环境任务；适合 CLI/运维与 harness 能力；版本更新快，需固定版本/镜像。 | 终端操作、CLI |
| 10 | **τ²-bench / tau2-bench**（工具对话） | 知名度高的对话+函数调用+领域策略基准；适合客服/交易/多轮工具；领域/环境需固定。 | 工具对话、函数调用 |

## 聚类维度与后续测试

| 聚类大类 | 代表题库 | 主要能力维度 | 重点比较 |
| --- | --- | --- | --- |
| 知识与学科 QA | MMLU、GPQA | 知识、推理、抗搜索 | 模型/effort、检索上下文 |
| 数学/形式推理 | AIME | 长链推理、符号/计算 | reasoning effort、代码执行工具 |
| 函数级编码 | HumanEval | 短代码、单测 | 模型代码能力；harness 差异小 |
| 仓库软件工程 | SWE-bench | 定位、多文件、测试、长上下文 | harness 工具、规划、验证 |
| 终端/网页/桌面 | Terminal-Bench、WebArena、GAIA、OSWorld | shell/浏览器/桌面操作、多步 | 工具面、环境、权限与成本 |
| 工具对话/策略 | τ²-bench | 函数调用、多轮状态、策略 | 工具协议、对话状态、约束 |

**聚类特征建议：** 为每道题记录 `模态`（文本/代码/网页/桌面/工具）、`工具需求`、`交互步数`、`写操作范围`（无/单文件/多文件/环境）、`验证方式`（精确答案/单测/状态断言/人工）、`时间敏感`、`数据污染风险`；按类型分别汇总 pass/quality、makespan/p95、token/成本，避免跨类型混算。

::: details 其余常用 benchmark 题库与来源（展开）
- **其他常用题库：** AgentBench、WebVoyager、MiniWoB++、WorkArena/BrowserGym、BFCL、LiveCodeBench、Codeforces、Aider Polyglot、SWE-bench Pro、SWE-Lancer、MLE-bench、MLAgentBench、HELM、BIG-bench、MT-Bench、Arena-Hard/Chatbot Arena、MMLU-Pro、GPQA 子集、AIME 往年、MATH/GSM8K/Math500、MBPP、RepoBench、DS-1000、Spider/Text-to-SQL、ToolBench、τ²-bench 其他领域与 WebArena 变体。
- **现有 AIHub 资料：** [SOTA Benchmark 调研与质量标准](../../architecture/benchmarks/index.html)、[自建 3m/10m/30m 基准](../../architecture/benchmark/index.html)、[交叉验证](../../architecture/benchmark/sixarm/crossvalidation/index.html)。
- **接入要求：** 固定版本/数据快照/许可；每题隔离环境与独立 verifier；记录 harness/模型/超时/并发/预算；先 pilot，再做聚类对比；外部榜单与本页自建结果不得混算。
:::

**边界。** Top 10 为编辑判断；外部题库尚未在 AIHub 运行，不构成效果排名；接入后需按聚类与统一协议重新测试并标注版本、失败/超时与证据。
