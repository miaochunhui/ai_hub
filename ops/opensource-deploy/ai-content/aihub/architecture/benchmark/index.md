---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 五档：3m/10m/30m/100m 自建 + full 外部全量；正式口径为项目级整档交付（每 harness×档位×repeat 一个完整项目环境，completeness 优先、整档 makespan 次之，独立 verifier 交付后校验）；3m/10m k=5 已出，30m 逐题结果仅历史/旧协议，100m 已接受超长例外，full Top30 101,318 分桶。
description: 五档、项目级整档交付口径、3m/10m k=5 结果、30m 旧逐题历史、100m 例外、full 分桶。
asof: 2026-12-23
---

## 分级（含 full）

| 档位 | 内容 | cap |
| --- | --- | --- |
| `3m` L0 | 8 题，冒烟 | 180s |
| `10m` L1 | 24 题（Bank A fast 子集） | 600s |
| `30m` L2 | 5 banks×64 题，**项目级重跑待做** | 1800s/bank |
| `100m` L3 | 88 题，**已接受超长例外** | 6000s |
| `full` | full-tests Top 30（101,318 题/任务/实例），按 benchmark 分桶、官方协议 | 官方 |

## 正式口径：项目级整档交付

交付单元是**整个档位项目**：每（harness×档位×repeat）一个完整项目环境，全题一次性交付，不按单题拆容器/沙箱/cgroup/逐题 timeout，仅设档位级 cap，超时杀进程组；每 repeat 7 臂并行（非 28 逐题 worker）。`completeness=tasks_passed/tasks_planned`（独立 verifier 交付后校验快照，0 异常）；`complete`=全 pass 且未超时、无 run_error；makespan 仅在 complete 交付间比较，cap 时刻≠完成耗时。旧逐题协议仅历史、不混算。

## 3m / 10m 项目级正式结果（k=5×7 臂，2026-12-23）

数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r1-r5`（runner `run_project.py`，analysis `ops/aihub-project/analyze_project.py`）：各 35 次整档交付，同模型/初始包/cap，0 verify 异常、0 run_error，通过题 Q5.0；makespan 为**仅完整交付**中位数(最小-最大,秒)。

| 臂 | 3m 完整/5 | 3m completeness | 3m makespan | 10m 完整/5 | 10m completeness | 10m makespan |
| --- | ---: | --- | --- | ---: | --- | --- |
| opencode | 5/5 | 1.0000 | 33.270(28.210-40.387) | 5/5 | 1.0000 | 157.413(129.372-232.898) |
| pi | 4/5 | 0.9750(0.875-1.0) | 44.269(36.224-71.528) | 5/5 | 1.0000 | 253.741(141.491-282.130) |
| openworker | 5/5 | 1.0000 | 65.608(55.662-78.346) | 5/5 | 1.0000 | 322.591(172.136-513.437) |
| claude-code | 5/5 | 1.0000 | 40.449(28.212-72.644) | 5/5 | 1.0000 | 333.043(259.974-432.610) |
| antigravity | 4/5 | 0.9750(0.875-1.0) | 98.521(82.559-103.795) | 5/5 | 1.0000 | 343.083(213.433-407.664) |
| codex | 3/5 | 1.0000 | 175.244(164.061-178.298) | 4/5 | 0.9917(0.9583-1.0) | 396.361(370.293-397.455) |
| dsh | 1/5 | 1.0000 | 140.682(仅 r4) | 1/5 | 1.0000 | 489.349(仅 r3) |

**超时** dsh 3m/10m 各 4、codex 3m 2；超时 run 快照 completeness 均 1.0，记不完整且 cap 时刻不作完成耗时。**失败** 3m log-summary r1 pi/r4 antigravity 7/8（hidden 规范歧义）、10m codex r2 bugfix-03 23/24。**重跑** antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0, 213.433s）。**结论** 3m opencode/claude-code/openworker 5/5、pi/antigravity 4/5、codex 3/5、dsh 1/5；10m 五臂 5/5，中位 opencode 157.413s<pi 253.741s<openworker 322.591s<claude-code 333.043s<antigravity 343.083s（k=5 样本，不作 SOTA）；未完整臂不与 5/5 比速度。

## 30m 五题库：历史/旧协议，待项目级重跑

旧 30m 五题库 A-E×64×k=5×7 臂**逐题协议**（300s/题、4 worker/臂、28 并发；25 run、11,200 episodes、267 失败、13 超时；聚合正确交付率 97.31%-97.88%、pi 聚合基线、per-bank 翻转与 domain 反转见 `ops/aihub-multibank/`）**仅历史/旧协议**，不作项目级结论；**30m 项目级重跑待做**。

## 100m 例外与 full 档分桶

**100m**：6000s **已接受超长例外**（88 题=fast 64+hard 24，未端到端；旧 hard k=2 为历史），不参与排名。**full**：Top 30 合计 **101,318**=Top10 29,589+Top11-30 71,729（题/任务/实例，非同质）；按 benchmark 分桶、固定官方版本/verifier，不混算单一 SOTA，也不与自建 3m-100m 混算；尚未全量跑分。

## 复现与限制

`run_project.py` 一次交付全题、仅档位级 cap，交付后独立 `verify.verify_episode` 校验；分析与报告见 `ops/aihub-project/`，协议见 [测评标准](../../standards/index.html)。限制：k=5、单题库，不作跨题库/domain 或显著性结论。

**执行环境限制**：同机工作区/HOME/进程组（非容器/cgroup、无硬配额）；隐藏测试同机可读，依赖 verifier+事后扫描。
