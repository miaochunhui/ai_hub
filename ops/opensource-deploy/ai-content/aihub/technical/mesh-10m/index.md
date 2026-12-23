---
title: AIHub 详细：两层架构标准 10m 实测（旧逐题协议历史参考）
lead: 历史参考：2026-12-20 旧 10m 逐题协议（24 题、120s/题、600s cap、k=3、4 worker）下，两层架构 LLM mesh 与旧协议参照方案 pi 均 72/72 通过 Q5；mesh 均值 175.19s，是参照 pi 55.32s 的 3.17 倍，无速度或质量优势。当前 10m 为项目级小档诊断（24 题=1 项目、k=5、cap 600s），30m 为正式正交主档。
description: 历史参考：两层架构 LLM mesh 在旧 10m 逐题协议下的实测与参照 pi 同协议对比、开销分解与结论；不参与当前 30m 正交主档排名。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [技术方案](../index.html) · [测评结果](../../results/index.html) · [测评标准](../../standards/index.html) · [数据共享](../../data-sharing/index.html)

**历史协议说明。** 本页为 2026-12-20 旧 10m 逐题（120s/题）协议实测。当前为五档 3m/10m/30m/100m/full：**30m 为项目级正交主档**（bank-A 64 题=1 项目；固定 deepseek-flash 测评 harness，固定 dsh 模型轴待重跑；整体交付耗时+完整性、k=5、cap 1800s）；**3m/10m 为项目级小档诊断**（10m：24 题=1 项目、k=5、cap 600s；见 [测评结果](../../results/index.html) 与 [测评标准](../../standards/index.html)）。本页仅为历史/参考，不参与当前 30m 主档或项目级 10m 诊断排名。

**口径（旧逐题历史协议）。** 24 个 fast 任务（8 类×3）、单题 120s、全局 600s、4 worker、`modelhub/deepseek-flash`（reasoning max）、同一独立 verifier、k=3 独立重复；任务 prompt 原样保留（含 `Do not use subagents or workflows`）。**旧协议参照方案**为当时 10m 均值第 1 的 `pi`，按同一协议本轮复测；已发布旧七臂 10m 参考（七臂并行、每臂 4 worker、28 并发、k=3）仅历史参考，非当前主档排名。

## 1. 实测结果

| 方案 | 3 次 makespan（s） | 均值 | 通过 | Quality | 3/3 质量门 |
| --- | --- | ---: | ---: | ---: | --- |
| **旧协议参照 pi（本轮同协议复测）** | 56.60 / 56.97 / 52.41 | **55.32s** | 72/72 | 5.00 | 是 |
| **两层架构 LLM mesh**（LLM planner + LLM supervisor + DSH child） | 169.36 / 181.59 / 174.60 | **175.19s** | 72/72 | 5.00 | 是 |

- **结论：** 两者均 3×24 全部通过、Q5；mesh 均值耗时 **175.19s**，是旧协议参照 pi **55.32s 的 3.17 倍**；通过率/质量相同，没有速度或质量优势（旧协议历史结论，不参与当前主档排名）。
- **Mesh 开销（3 次均值）：** planner 6.12s、setup 26.92s、dispatch 142.05s、supervisor 合计 20.83s；每次 24 个 child 全部一次成功（无 retry）。
- **与已发布旧七臂 10m 参考（历史）：** pi 57.1s、opencode 64.5s、antigravity 67.1s、claude-code 70.1s、OpenWorker 95.9s、dsh 181.1s、codex 255.4s；均 24/24 Q5（codex 两次 23/24）。该表为七臂并行（28 并发）；本轮 pi 与 mesh 为独立单臂 4 worker，本轮 pi 55.32s 与已发布 pi 57.1s 接近。mesh 与 dsh 的 181.1s 数值接近，但并发协议不同，不能直接排名。

## 2. 解释与局限

- **为什么没更快：** 10m 简单任务上通过/质量饱和（72/72 Q5），pi 单 harness 已很快；mesh 的 setup（27s）+ planner（6s）+ supervisor（21s）固定开销约 54s，dispatch 142s 由较慢的 DSH child 主导；两层架构当前只有 DSH child adapter，异构/更快 child（pi/OpenWorker）尚未接入。
- **已验证：** LLM 拆解器可对 24 个 10m 任务生成 24 个独立工作包（0 次 invalid）；LLM supervisor 对 72 个 child 结果全部决定 accept；24 个任务均通过独立 verifier；全局 600s cap 内完成（实际 169–182s）。
- **局限：** 旧逐题协议 k=3 小样本、仅重测参照 pi（非七臂全量重跑）；独立单臂 4 worker 与已发布七臂 28 并发不是同一并发协议；10m 任务对质量区分度低；不构成当前项目级 10m 诊断或 30m 正交主档结论；未测 30m/100m、混合 child adapter、复杂依赖/集成、成本/token 细分。
- **下一步：** 接入 pi/OpenWorker 等更快 child adapter、压缩 setup/planner/supervisor 开销、提高并发与任务分解粒度；按当前协议在 30m 正交主档（k=5）与 100m 端到端验证，3m/10m 仅作小档诊断；对速度、成本、质量分别报告。
- **证据：** 共享数据 `/hf3fs-jd/shared/aihub/aihub-mesh-10m-20261220/`（`report.md`、`comparison.json`、`runs/standard-10m-sota-pi-r1..r3-20261220/`、`runs/standard-10m-mesh-llm-r1..r3-20261220/`、`mesh.log`、`run.log`）；仓库副本 `ops/aihub-mesh-10m/`。
