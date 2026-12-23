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

交付单元是**整个档位项目**：每（harness×档位×repeat）一个完整项目环境，全题一次性交付，不按单题拆容器/沙箱/cgroup/逐题 timeout，仅设档位级 cap，超时杀进程组；每 repeat 7 臂并行（非 28 逐题 worker）。`completeness=tasks_passed/tasks_planned`（独立 verifier 交付后校验快照，0 异常）；`complete`=全 pass、完整性通过、rc=0、未超时；主指标为**整体交付耗时**（每次项目交付 wall-clock，k=5 全部 run 纳入，超时/未退出按 cap 右删失并标 *），与完整性并列展示；complete-only makespan 仅辅助，cap 时刻≠实际完成耗时。旧逐题协议仅历史、不混算。

## 3m / 10m 项目级正式结果（k=5×7 臂，2026-12-23）

数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r1-r5`（runner `run_project.py`，analysis `ops/aihub-project/analyze_project.py`）：各 35 次整档交付，同模型/初始包/cap，0 verify 异常、0 run_error；整体交付耗时为**全部 5 次**均值(s)，`*` 表示含 cap 右删失超时。

| 臂 | 3m 整体交付耗时均值(s) | 3m 完整/5 | 10m 整体交付耗时均值(s) | 10m 完整/5 |
| --- | ---: | ---: | ---: | ---: |
| opencode | 33.44 | 5/5 | 164.98 | 5/5 |
| pi | 52.10 | 4/5 | 227.59 | 5/5 |
| openworker | 66.01 | 5/5 | 328.72 | 5/5 |
| antigravity | 88.84 | 4/5 | 334.24 | 5/5 |
| claude-code | 46.33 | 5/5 | 341.07 | 5/5 |
| codex | 175.54* | 3/5 | 389.38 | 4/5 |
| dsh | 172.17* | 1/5 | 577.93* | 1/5 |

**超时** dsh 3m/10m 各 4、codex 3m 2；超时 run 的 cap 时刻为右删失，不冒充实际完成时间。**失败** 3m log-summary r1 pi/r4 antigravity 7/8（hidden 规范歧义）、10m codex r2 bugfix-03 23/24。**重跑** antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0, 213.433s）。**结论** 按整体交付耗时均值：3m opencode 33.44s、10m opencode 164.98s 最低且两档 5/5；`claude-code`/`openworker` 两档 5/5；`pi` 3m 4/5、10m 5/5；`dsh` 超时多（均值含 cap）。完整性与整体耗时并列看，不宣称不完整交付更快。

## 30m 五题库：历史/旧协议，待项目级重跑

旧 30m 五题库 A-E×64×k=5×7 臂**逐题协议**（300s/题、4 worker/臂、28 并发；25 run、11,200 episodes、267 失败、13 超时；聚合正确交付率 97.31%-97.88%、pi 聚合基线、per-bank 翻转与 domain 反转见 `ops/aihub-multibank/`）**仅历史/旧协议**，不作项目级结论；**30m 项目级重跑待做**。

## 100m 例外与 full 档分桶

**100m**：6000s **已接受超长例外**（88 题=fast 64+hard 24，未端到端；旧 hard k=2 为历史），不参与排名。**full**：Top 30 合计 **101,318**=Top10 29,589+Top11-30 71,729（题/任务/实例，非同质）；按 benchmark 分桶、固定官方版本/verifier，不混算单一 SOTA，也不与自建 3m-100m 混算；尚未全量跑分。

## 复现与限制

`run_project.py` 一次交付全题、仅档位级 cap，交付后独立 `verify.verify_episode` 校验；分析与报告见 `ops/aihub-project/`，协议见 [测评标准](../../standards/index.html)。限制：k=5、单题库，不作跨题库/domain 或显著性结论。

**执行环境限制**：同机工作区/HOME/进程组（非容器/cgroup、无硬配额）；隐藏测试同机可读，依赖 verifier+事后扫描。
