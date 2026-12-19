---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 四档按 DSH 运行时间分级：3m / 10m / 30m / 100m。当前 SOTA 公平实测结果与复现方式如下。
description: AIHub Benchmark：四档简介、公平重测 SOTA 结果、复现命令。
asof: 2026-12-19
---

## 分级

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务×1；快速验证 | 实测 149.469s |
| `10m` | L1 | 24 个 fast 子集任务×1；快速检查 | 校准约 9.6 分钟，未端到端 |
| `30m` | L2 | 64 个 fast 任务×1；标准回归 | 实测 1685.517s（28.09 分钟） |
| `100m` | L3 | 88 题 = fast 64 + hard 24，×1；长时综合 | 按分量估算 95–99 分钟，未端到端 |

## SOTA 测试结果（公平重测，2026-12-19）

模型 `modelhub/deepseek-flash`、effort `max`；OpenWorker 经 loopback 代理注入 max。30m 档 64 题、k=1，七臂并行、每臂 **4 worker**（28 并发）、同超时/verifier/日期；总墙钟 716.28s；总时间为该臂 makespan。

| 档位/范围 | 系统与协议 | 结果 | 总时间/用时 |
| --- | --- | --- | --- |
| `30m` 公平重测 | 七款 harness（pi/opencode/claude-code/dsh/codex/antigravity/OpenWorker），64 题×1，同 4 worker/臂 | pi、claude-code、dsh、codex、antigravity、OpenWorker 均 **64/64（100%）Q5.0**；opencode 63/64 | pi **141.508s**；claude-code 167.219s；opencode 184.105s；antigravity 186.113s；**OpenWorker 245.410s**；dsh 381.937s；codex 713.803s |
| `3m` 公平快测 | 同上七款 harness，8 题×1，同 4 worker/臂 | 全部 **8/8（100%）Q5.0** | OpenWorker **55.691s**；antigravity 62.493s；pi 82.842s；dsh 83.823s；claude-code 86.404s；opencode 89.654s；codex 118.316s；总墙钟 119.754s |
| `10m` | — | 尚未端到端测试 | — |
| `100m`（hard 24 题部分） | DSH 24 题×k=2 | 44/48 通过（91.67%），Q4.76 | 1182.022s（8 并发，历史） |
| `3m`（4 题子集） | OpenWorker B，原生 Agent Teams | 4/4（100%），Q5.0 | 合计 626.091s（历史，协议不同） |

**结论。** 30m 公平重测中 OpenWorker 总时间快于 dsh（245.410s vs 381.937s，低 35.7%），但慢于 pi、claude-code、opencode、antigravity；质量与六款一致，非全面最优；速度显著性（任务级配对 p=0.0001）与完整表见 [测评结果](../../results/index.html)。`10m`/`100m` 完整档未端到端；B 与单 Agent 不等价。

## 如何复现

代码在 GitLab `ops/aihub-benchmark/`，任务与结果数据在 3FS，档位配置见 `tiers.json`。

```bash
python3 ops/aihub-benchmark/run_benchmark.py --list-tiers
python3 ops/aihub-benchmark/run_benchmark.py --tier 30m --run-id my-30m
# 七臂并行需先启动 OpenWorker max 代理：/hf3fs-jd/data/tmp/aihub-openworker-20261218/modelhub-max-proxy.py
python3 ops/aihub-benchmark/run_sixarm.py --tier 30m --run-id my-sixarm
```

DSH 使用 `--profile headless`；结果写入数据根 `runs/<run-id>/summary.json` 与 `results.jsonl`；`30m` 数据根 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`，`100m` 为 `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/`。
