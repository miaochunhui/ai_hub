---
title: AIHub 详细：测评标准 · 全量测试 · Domain 聚类
lead: 对 full-tests Top 30（101,318 题/任务/实例）按主能力划为 7 个 domain，给出题量加权与等权 benchmark 覆盖两种口径，并标注子域、跨切面能力标签、集中度与方法边界。
description: full-tests Top 30 domain 聚类：7 个 domain 的题量加权计数/占比与等权 benchmark 数/占比、子域、跨切面能力、Top5 集中度、方法边界。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [测评标准](../../index.html) · [全量测试](../index.html)

## 口径与总计

- 数据源：[全量测试 Top 30](../index.html) 收录口径，**31 条 benchmark 条目 / 101,318 题/任务/实例**（名义 Top 30；MMLU 与 MMLU-Pro 并列 #1，各计 1 条）。每条 benchmark 仅归一个主 domain，合计校验 101,318 / 31。
- **题量加权** = 域内题/任务/实例数 ÷ 101,318，反映样本池规模；**等权** = 域内 benchmark 条目数 ÷ 31，反映覆盖广度。两者均非难度/能力重要性权重；统计单位含题/任务/实例/配置，非同质样本量。
- **Top5 集中度**：RepoBench 23,561、WorkArena-L1 19,912、MMLU 14,042、CodeContests 13,328、MMLU-Pro 12,032，合计 **82,875（81.80%）**；Top3 domain 加权 **92.05%**、等权 **74.19%**。

## 7 个 domain：题量加权与等权

| Domain | 题量加权 | 加权占比 | 等权 benchmark | 等权占比 |
| --- | ---: | ---: | ---: | ---: |
| 软件工程与代码 | 42,762 | 42.21% | 10 | 32.26% |
| 知识与 STEM/数学 | 28,151 | 27.78% | 6 | 19.35% |
| Agentic 桌面/Web/终端/SaaS | 22,348 | 22.06% | 7 | 22.58% |
| 工具调用与对话 | 6,731 | 6.64% | 4 | 12.90% |
| 数据/SQL | 1,034 | 1.02% | 1 | 3.23% |
| ML/研究 | 88 | 0.09% | 2 | 6.45% |
| 综合多域 | 204 | 0.20% | 1 | 3.23% |
| **合计** | **101,318** | **100%** | **31** | **100%** |

注：占比四舍五入，个别行相加可能有 0.01 个百分点误差；以未舍入值为准。

## 子域构成与主域归属

- **软件工程与代码（10 项）**：仓库/修复 SWE-bench Verified 500、SWE-bench Pro 642、SWE-Lancer 1,488、RepoBench v1.1 23,561；函数/竞赛/多语言 HumanEval 164、MBPP 974、LiveCodeBench 880、Aider Polyglot 225、CodeContests 13,328；数据科学代码 DS-1000 1,000。RepoBench+CodeContests 占本域 86.27%。
- **知识与 STEM/数学（6 项）**：MMLU 14,042、MMLU-Pro 12,032（占本域 92.62%）；GPQA Diamond 198；AIME 60；GSM8K 1,319；MATH-500 500。
- **Agentic 桌面/Web/终端/SaaS（7 项）**：WorkArena-L1 19,912（占本域 89.10%）；WebArena 812、WebVoyager 643、MiniWoB++ 100；OSWorld 368；Terminal-Bench 47；GAIA 466。
- **工具调用与对话（4 项）**：BFCL v3 5,251（占本域 78.01%）；tau2 900；Arena-Hard 500；MT-Bench 80。
- **数据/SQL（1 项）**：Spider 1,034。**ML/研究（2 项）**：MLE-bench 75、MLAgentBench 13。**综合多域（1 项）**：BIG-bench 204 tasks。
- **归属边界**：按任务对象/输出/环境/verifier/交互主能力单一归属；GAIA→Agentic，Spider→数据/SQL，MT-Bench/Arena-Hard→工具对话，DS-1000→软件代码；跨切面标签可重复。

## 跨切面能力聚类（正交标签，不重复计数）

- **环境**：纯文本无环境（MMLU、AIME、GSM8K）→ 自包含代码（HumanEval、MBPP）→ 仓库/长上下文（RepoBench、SWE-bench、SWE-Lancer）→ 终端（Terminal-Bench）→ OS/浏览器/SaaS（OSWorld、WebArena、WorkArena、tau2）。
- **Verifier**：精确匹配/规则（知识/数学）；单测/编译/执行（HumanEval、MBPP、RepoBench、DS-1000、CodeContests）；隐藏补丁测试（SWE-bench、SWE-Lancer）；API AST/schema（BFCL）；状态/任务校验（OSWorld、WebArena、WorkArena、tau2）；SQL 执行（Spider）；LLM judge（MT-Bench、Arena-Hard）；ML 指标（MLE-bench、MLAgentBench）。
- **交互**：单轮作答/提交（MMLU、GPQA、AIME、HumanEval）与多轮工具/环境交互（BFCL、tau2、WebArena、OSWorld、WorkArena、Terminal-Bench、GAIA）并存；需记录轮次、权限、预算。
- **长程**：短题/单文件（MMLU、GSM8K、HumanEval）→ 长上下文仓库补全（RepoBench）→ 多步修复/交付（SWE-bench Pro、SWE-Lancer、WorkArena-L1、OSWorld、WebArena、MLE-bench）；与 cap/预算强相关。
- **Tool/动作空间**：无工具、函数/API、shell、浏览器 DOM、GUI/OS、SaaS 操作对应不同 harness 能力，不能按 domain 题量外推。

## 等权 vs 题量加权

- **偏离最大**：ML/研究 0.09% vs 6.45%（约 72×）、综合多域 0.20% vs 3.23%、数据/SQL 1.02% vs 3.23%、工具对话 6.64% vs 12.90%；小体量独立 benchmark 在等权放大。反向：知识 27.78% vs 19.35%、软件 42.21% vs 32.26%，被 MMLU 家族与 RepoBench/CodeContests 等大集放大；Agentic 22.06% vs 22.58% 接近。
- **使用**：加权描述样本规模/题池与成本；等权描述覆盖广度（macro 平均）；并列报告，不把 101,318 当同质同难度题池，不对跨 benchmark 原始分直接相加求均分。

## 方法与边界

- **方法**：主能力分 7 域，再以环境/verifier/交互/长程/tool 五个跨切面补充可多选标签；domain 单标签穷尽互斥并校验 101,318 / 31；属编辑分析，不是心理测量/难度分层。
- **单位/版本**：题/任务/实例/配置（tau2 6 语言×3 域×50）/多 split（RepoBench v1.1 三项）混计；版本变化改总量（SWE-bench 完整 test 2,294、Terminal-Bench v4.1.0 68），不与旧口径直接比较。
- **覆盖边界**：仅 Top 30 收录条目（含并列 31 条），折叠题库未计；不构成效果排名；外部题库未全量跑分，不与自建 3m/10m/30m/100m/5-bank 混算。接入需固定版本/许可、隔离环境、独立 verifier，记录 harness/模型/超时/并发/预算，先 pilot 再分层对比。
