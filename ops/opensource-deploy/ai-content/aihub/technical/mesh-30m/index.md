---
title: AIHub 详细：两层架构标准 30m 实测
lead: 历史参考：两层架构 LLM mesh（pi child）旧 30m 逐题 k=3 协议（非当前项目级主档）：mesh 190/192 Q4.9965（r1/r3 63/64），未通过 3/3 质量门；按质量门优先口径不做 30m 耗时对比（旧七臂 30m 逐题参考中仅 claude-code 3/3 64/64 Q5，撤回此前 1.77× 对比；当前 30m 主档见 results）。
description: 两层架构 LLM mesh（pi child）标准 30m benchmark 原始结果、质量门失败分析、开销拆解及适用条件。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [技术方案](../index.html) · [测评结果](../../results/index.html) · [测评标准](../../standards/index.html) · [数据共享](../../data-sharing/index.html)

**历史协议说明。** 本页为 2026-12-21 的旧 30m 逐题（120s/题、k=3）历史协议实测；旧 30m/5-bank 逐题与旧逐题 300s 协议重测均为历史/参考。当前五档 3m/10m/30m/100m/full 中，30m 为项目级正交主档（bank-A 64 题=1 项目、整体交付耗时+完整性、k=5、cap 1800s；固定 deepseek-flash 测评 harness，固定 dsh 模型轴待重跑），3m/10m 为小档诊断，100m 6000s 例外，full 外部 Top30（见 [测评结果](../../results/index.html) 与 [测评标准](../../standards/index.html)）。其 30m 未通过 3/3 质量门，耗时对比无效。

**口径（旧逐题历史协议）。** 64 个 fast 任务（8 类×8）、单题 120s、全局 1800s cap、4 worker、`modelhub/deepseek-flash` max、同一独立 verifier、k=3 独立重复；task prompt 原样保留（含 `Do not use subagents or workflows`）；两层架构使用 **pi 作为 child harness**（`--child-arm pi --preserve-constraints`）。参照方案 `pi` 按同协议复测（仅历史记录，非当前主档基线）；旧七臂 30m 逐题参考中仅 claude-code 通过 3/3（64/64 Q5，181.5s，历史参考，非当前主档排名）；七臂 28 并发 k=3 仅历史参考。

## 1. 实测结果

| 方案 | 3 次 makespan（s） | 均值 | 通过 | Quality | 3/3 质量门 |
| --- | --- | ---: | ---: | ---: | --- |
| 参照 pi（同协议 k=3，历史记录） | 145.19 / 183.16 / 168.93 | 165.76s | 192/192 | 5.00 | 是 |
| **两层架构 LLM mesh（pi child）** | 319.52 / 274.20 / 286.02 | **293.25s** | 190/192 | 4.9965 | 否（r2 64/64，r1/r3 63/64） |

- **质量门结论：** mesh 190/192、Quality 4.9965，r1/r3 在 `log-summary` 隐藏测试失败（Q4.67），未通过 3/3 质量门；旧七臂 30m 逐题参考中仅 claude-code 通过 3/3（64/64 Q5，181.5s，历史参考）；本轮未运行 claude-code mesh 对照。双方未同时通过 3/3 质量门，按质量门优先口径 **不能比较耗时**，撤回此前“mesh 慢 1.77×”的对比结论；原始 makespan（pi 165.76s、mesh 293.25s）仅作历史记录、不参与当前主档排名。
- **失败与重试：** r1、r3 均在 `log-summary` 隐藏测试失败（Q4.67），LLM supervisor 各触发 1 次 retry（attempts 65/64/65），重试仍失败；r2 64/64 Q5。失败不是超时或可恢复的可见测试失败，盲重试无法修复。
- **Mesh 均值开销：** planner 24.47s、setup 79.18s、dispatch 189.34s、supervisor 合计 67.12s；相对 pi 的额外均值约 127s/批。
- **旧七臂 30m 逐题参考（历史）：** 仅 claude-code 通过 3/3 质量门（3 次 64/64 Q5，均 181.5s）；其余臂（pi 64/63/64、opencode 63/64/64、antigravity 64/63/64、OpenWorker 64/62/61、dsh 64/60/63、codex 64/64/61）均未过 3/3，按口径只报告质量结果、不参与耗时排名。本轮 pi 独立复测 192/192 Q5 仅作历史记录，不构成当前 30m 正交主档排名。

## 2. 两层架构在什么情况下更有效

- **长任务/困难任务。** 30m fast 单题约 6–10s（p50），mesh 额外开销约 127s/批；在 100m/hard 单题可达 1800s 的场景，约 150s 编排开销占比 <10%，监督/重试/分解才有机会覆盖成本。
- **失败可恢复且反馈可操作。** 超时、未完成、可见测试失败、flaky/环境问题等可由 retry 或修正提示恢复；30m 的失败是隐藏测试不匹配，盲重试无法修复（本次 2 次重试都失败）。
- **任务可分解或超出单 session 容量。** 30m 的 64 个任务互相独立，mesh 仍是 1 task=1 package，无任务内分解收益；多模块/大任务可拆成独立子包并行、缩短关键路径，并突破单 session 上下文/子代理上限。
- **异构 child 路由/fallback。** 旧协议下 pi 在 10m 最快、30m 独立复测 192/192 Q5，但旧七臂 30m pi 64/63/64；claude-code 旧 30m 3/3 64/64（均为历史参考）。mesh 可把易错任务（如 log-summary）路由给 claude-code/OpenWorker，或失败后换 child 重试，以质量/可靠性换时间；纯 pi child 无法体现这一优势。
- **并发/配额与规模。** 当前 30m 不满足双方 3/3 质量门前提，无法确认速度优势；若允许更高并发、任务可拆分或 child 单任务很长，调度/并行收益才会显现。更多任务仅摊薄 planner 固定成本，setup/supervisor 仍按任务线性增长（本次约 2.3s/任务）。
- **不适合：** 短、简单、单 harness 已接近/达到 100% Q5 且失败不可恢复的饱和任务；严格延迟/成本敏感；任务不可分解、无异构 fallback、固定 4 worker 的场景。

## 3. 改进方向

- **Lazy supervisor：** 仅失败或 verifier 不通过时调用 supervisor（当前 64 次调用约 67s 合计），预计可省去大部分监督开销；**并行 setup**（79s → 预计 ~10–20s）；简化 planner 输出（24s）；隐藏测试不可见时避免无效重试。
- **异构 fallback：** pi 为默认 child；对 `log-summary` 等已知/可识别失败任务 fallback 到 claude-code 或其他参考 child；需要多 child 对照数据验证收益与成本。
- **验证层次：** 当前 30m 正交主档（k=5）与 100m 端到端按项目级交付口径验证；lazy supervisor 与 fallback 消融再在 100m/hard、多模块大任务上验证质量/可靠性收益；旧 10m/30m fast 饱和逐题任务不作为 mesh 速度收益场景。
- **证据：** 共享数据 `/hf3fs-jd/shared/aihub/aihub-mesh-30m-20261221/`（`report.md`、`comparison.json`、`runs/standard-30m-sota-pi-r1..r3-20261221/`、`runs/standard-30m-mesh-llm-pi-r1..r3-20261221/`、`run.log`）；仓库副本 `ops/aihub-mesh-30m/`。
