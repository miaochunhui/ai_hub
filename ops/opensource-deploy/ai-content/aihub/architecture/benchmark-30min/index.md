---
title: AIHub 详细：参考架构与产品 · 30 分钟快速基准（v1）
lead: 8 个编码任务 × 8 次重复的快速基准：基线 DSH headless/deepseek-flash，30 分钟硬上限，质量优先门控。
description: aihub-fast-30min-v1：8×8=64 episodes、120s/1800s 超时、8/8 pilot 通过、预计约 20 分钟完成。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## 30 分钟快速基准（aihub-fast-30min-v1）

**目标。** 给 harness-of-harnesses 一个可在 **≤30 分钟**内跑完的重复回归基线：固定 DSH headless / `deepseek-flash`（`modelhub`）单配置，8 个小型编码任务 × 8 次重复 = **64 episodes**，顺序执行；单 episode 超时 **120s**，全局硬上限 **1800s（30 分钟）**。超过全局上限时剩余 episode 记为 `skipped`，质量门判为未通过，不会静默丢弃。

**质量优先门。** 每个 episode 使用全新 git 工作区，执行后由独立 verifier 检查：可见测试、隐藏测试、protected 路径 SHA256 未变、只有 allowed_paths 被修改、`verdict=pass`、`quality_score=5.0`、无超时且 DSH exit 0。只有全部 64 个计划 episode 均通过质量门，速度指标才可比；成本与合规不设门。记录 Q、pass^k、p50/p95、DHR(120s)、makespan，全部失败/超时/跳过计入分母。

**任务集。** 8 个任务 8/8 参考解均通过可见+隐藏测试、原始 fixture 均按预期失败、protected 未改、改动均在 allowed_paths：

| 任务 | 类别 | 参考解可见/隐藏测试 |
| --- | --- | --- |
| `task1-bugfix-intervals` | bugfix | 9 / 13 |
| `task2-feature-csvstats` | feature | 4 / 8 |
| `task3-migration-config` | migration | 6 / 5 |
| `dedupe-events` | algorithm | 7 / 11 |
| `gradebook` | data-processing | 6 / 11 |
| `json-to-env` | config-migration | 6 / 6 |
| `lru-cache` | data-structures | 6 / 11 |
| `log-summary` | cli-tool | 6 / 9 |

**Pilot 校准（1 次重复，8 episodes，2026-12-18）。** 8/8 通过质量门；makespan **147.775s**（约 2.46 分钟），每 episode 平均约 18.47s，p50 **14.317s**，p95 **28.386s**，DHR(120s)=100%；0 超时、0 跳过、0 完整性违规。按 pilot 线性外推，完整 8 次重复约 **19.7 分钟**，落在 30 分钟硬上限内；完整 64-episode 运行可用一条命令复现。

**数据与代码分工。**

- **数据在 3FS**：`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`（`manifest.json`、8 个任务 fixture/prompt/隐藏测试/reference、`validation-report.json`、`data-manifest.json`、pilot 运行结果 `runs/pilot-1/`）；SOTA 调研数据与来源快照在 `/hf3fs-jd/data/tmp/aihub-benchmark-research-20261218/sota-reports/`（含 SHA256SUMS）。GitLab 不存任务数据、prompt、隐藏测试或原始结果。
- **代码在 GitLab**：`ops/aihub-benchmark/`（`run_benchmark.py`、`verify.py`、`README.md`）；旧首版 DSH 基线代码在 `ops/aihub-baseline/`，其任务与结果数据也在 3FS。

**用法。** `python3 ops/aihub-benchmark/run_benchmark.py`（默认读取 3FS manifest，执行 8×8=64 episodes，写入 3FS `runs/<run_id>/`）；`--repeats 1` 做快速校准，`--selftest` 自检；`verify.py --snapshot` 建立基线哈希。

**边界。** 这是快速回归/参考臂基准（E1/E2 之间的工程 baseline），不是完整统计 SOTA 门：8 个小任务、单一模型/配置、8 次重复用于稳定性与延迟分布，不覆盖长时程、多 harness、多模型或公开 SOTA 锚点；完整门控与 E2–E4 证据要求见 [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html) 与 [DSH 评测基线（首版）](../baseline/index.html)。
