---
title: AIHub 详细：两层架构标准 10m 实测
lead: 两层架构 LLM mesh 与 SOTA 方案 pi 在标准 10m（24 题、120s/题、600s cap、k=3、4 worker）下均 72/72 通过 Q5；mesh 均值 175.19s，是 SOTA pi 55.32s 的 3.17 倍，尚无速度或质量优势。
description: 两层架构 LLM mesh 标准 10m benchmark 实测与 SOTA pi 同协议对比、开销分解与结论。
asof: 2026-12-20
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [技术方案](../index.html) · [测评结果](../../results/index.html) · [测评标准](../../standards/index.html) · [数据共享](../../data-sharing/index.html)

**历史协议说明。** 本页为 2026-12-20 的 120s 协议实测；2026-12-22 起 SOTA 相对排名采用 300s 安全超时的七臂公平重测（见 [测评结果](../../results/index.html) 与 [测评标准](../../standards/index.html)），本页两层架构结果不参与该排名。

**口径。** 标准 10m 档：24 个 fast 任务（8 类×3）、单题 120s、全局 600s、4 worker、`modelhub/deepseek-flash`（reasoning max）、同一独立 verifier、k=3 独立重复。任务 prompt 原样保留（含 `Do not use subagents or workflows`）。**SOTA 方案**取当前 10m 均值第 1 的 `pi`，按同一独立协议本轮复测；已发布七臂公平 10m SOTA（七臂并行、每臂 4 worker、28 并发、k=3）列作参考。

## 1. 实测结果

| 方案 | 3 次 makespan（s） | 均值 | 通过 | Quality | 3/3 质量门 |
| --- | --- | ---: | ---: | ---: | --- |
| **SOTA pi（本轮同协议复测）** | 56.60 / 56.97 / 52.41 | **55.32s** | 72/72 | 5.00 | 是 |
| **两层架构 LLM mesh**（LLM planner + LLM supervisor + DSH child） | 169.36 / 181.59 / 174.60 | **175.19s** | 72/72 | 5.00 | 是 |

- **结论：** 两者均 3×24 全部通过、Q5；mesh 均值耗时 **175.19s**，是 SOTA pi **55.32s 的 3.17 倍**；通过率/质量相同，没有速度或质量优势。
- **Mesh 开销（3 次均值）：** planner 6.12s、setup 26.92s、dispatch 142.05s、supervisor 合计 20.83s；每次 24 个 child 全部一次成功（无 retry）。
- **与已发布 SOTA 七臂参考：** pi 57.1s、opencode 64.5s、antigravity 67.1s、claude-code 70.1s、OpenWorker 95.9s、dsh 181.1s、codex 255.4s；均 24/24 Q5（codex 两次 23/24）。该表为七臂并行（28 并发）；本轮 pi 与 mesh 为独立单臂 4 worker，本轮 pi 55.32s 与已发布 pi 57.1s 接近。mesh 与 dsh 的 181.1s 数值接近，但并发协议不同，不能直接排名。

## 2. 解释与局限

- **为什么没更快：** 10m 简单任务上通过/质量饱和（72/72 Q5），pi 单 harness 已很快；mesh 的 setup（27s）+ planner（6s）+ supervisor（21s）固定开销约 54s，dispatch 142s 由较慢的 DSH child 主导；两层架构当前只有 DSH child adapter，异构/更快 child（pi/OpenWorker）尚未接入。
- **已验证：** LLM 拆解器可对 24 个 10m 任务生成 24 个独立工作包（0 次 invalid）；LLM supervisor 对 72 个 child 结果全部决定 accept；24 个任务均通过独立 verifier；全局 600s cap 内完成（实际 169–182s）。
- **局限：** k=3 小样本、仅重测 SOTA 代表 pi（非七臂全量重跑）；独立单臂 4 worker 与已发布七臂 28 并发不是同一并发协议；10m 任务对质量区分度低；未测 30m/100m、混合 child adapter、复杂依赖/集成、成本/token 细分。
- **下一步：** 接入 pi/OpenWorker 等更快 child adapter、压缩 setup/planner/supervisor 开销、提高并发与任务分解粒度；在 10m 复测后再进行 30m/100m 与 k≥5 的确认；对速度、成本、质量分别报告。
- **证据：** 共享数据 `/hf3fs-jd/shared/aihub/aihub-mesh-10m-20261220/`（`report.md`、`comparison.json`、`runs/standard-10m-sota-pi-r1..r3-20261220/`、`runs/standard-10m-mesh-llm-r1..r3-20261220/`、`mesh.log`、`run.log`）；仓库副本 `ops/aihub-mesh-10m/`。
