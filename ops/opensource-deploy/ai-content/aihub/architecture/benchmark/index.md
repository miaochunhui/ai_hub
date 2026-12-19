---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 四档按 DSH 运行时间分级：3m / 10m / 30m / 100m。当前 SOTA 实测结果与复现方式如下。
description: AIHub Benchmark：3m/10m/30m/100m 四档简介、SOTA 测试结果、复现命令。
asof: 2026-12-19
---

## 分级

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务（每类 1 个）×1；快速验证接入与管线 | 实测 2.49 分钟（149.469s） |
| `10m` | L1 | 24 个 fast 子集任务（8 类×3）×1；快速检查 | 校准约 9.6 分钟（未端到端实跑） |
| `30m` | L2 | 64 个 fast 任务（8 类×8）×1；标准回归 | 实测 28.09 分钟（1685.517s） |
| `100m` | L3 | 88 个任务 = fast 64 + hard 24，×1；长时综合 | 按分量估算约 95–99 分钟（未端到端实跑） |

## SOTA 测试结果（当前实测）

模型均为 `modelhub/deepseek-flash`、reasoning effort `max`。

| 档位/范围 | 系统与协议 | 结果 | 用时 |
| --- | --- | --- | --- |
| `3m` | DSH，单臂，8 题×1 | **8/8 通过（100%）**，Q 5.0 | 149.469s |
| `10m` | — | 尚未端到端测试 | — |
| `30m` | DSH，单臂，64 题×1 | **63/64 通过（98.44%）** | 1685.517s（28.09 分钟） |
| `3m` | OpenWorker（A，单 Agent），8 题×1 | **8/8 通过（100%）**，Q 5.0 | 130.454s |
| `30m` | OpenWorker（A，单 Agent），64 题×1 | **63/64 通过（98.44%）**，Q 4.995 | 1193.255s（19.89 分钟） |
| `30m` | 六臂并行：pi / opencode / claude-code / dsh / codex / antigravity | **380/384 通过（98.96%）**；pi、antigravity 64/64，其余四臂 63/64 | 733.559s（24 并发） |
| `100m`（hard 24 题部分） | DSH，24 题×k=2 | **44/48 通过（91.67%）**；quality 均值 4.76 | 1182.022s（8 并发） |
| `3m`（4 题子集） | OpenWorker（B，原生 Agent Teams） | **4/4 通过（100%）**，Q 5.0 | 平均 156.5s/题（合计 626.091s） |


OpenWorker A 使用 `owteams run` 单 Agent，经本机 loopback 代理注入 `reasoning_effort=max`；B 为原生 Agent Teams 4 题子集、600s/题、移除“Do not use subagents”约束、3 题并行，与 DSH 单 Agent 不等价；详见 `ops/aihub-benchmark/OPENWORKER_COMPARISON.md`。

`3m`、`30m` 为已完成的单臂实测；`30m` 六臂并行与 `100m` 的 hard 分量结果来自历史运行；`10m` 和 `100m` 完整档尚无端到端 SOTA 运行。

## 如何复现

代码在 GitLab `ops/aihub-benchmark/`，任务与结果数据在 3FS，档位配置见 `ops/aihub-benchmark/tiers.json`。

```bash
# 查看四档与别名
python3 ops/aihub-benchmark/run_benchmark.py --list-tiers

# 单臂 DSH 复现（以 30m 为例，换 --tier 可选 3m/10m/30m/100m）
python3 ops/aihub-benchmark/run_benchmark.py --tier 30m --run-id my-30m

# 六臂并行复现（以 30m 为例）
python3 ops/aihub-benchmark/run_sixarm.py --tier 30m --run-id my-sixarm
```

DSH 使用 `--profile headless`；每轮结果写入数据根 `runs/<run-id>/summary.json` 与 `results.jsonl`。`30m` 数据根为 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`，`100m` 为 `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/`。
