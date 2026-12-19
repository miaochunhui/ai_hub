---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析，按《单 Agent》与《Agent Teams》两部分组织；单 Agent 已按公平协议重测七款 harness 并增加总时间。
description: 测评结果：单 Agent（公平七臂重测、总时间/p50/p95、显著性）与 Agent Teams（OpenWorker B、外部参考）。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。OpenWorker 是一个 harness，以下与 pi/opencode/claude-code/dsh/codex/antigravity 同等对比。

## 1. 单 Agent

**公平重测（2026-12-19）**：30m 档 64 个 fast 任务，k=1；七臂并行，每臂 **4 个 worker**（共 28 并发）；同一模型、同一 episode 超时 120s、同一 verifier、同一天与版本记录；总墙钟 716.28s，0 超时。**总时间 = 该臂从首任务到末任务的 makespan（同并发）**；p50/p95 为单 episode harness 时间。

| Harness | 版本 | 通过 | Quality | 总时间 | p50 | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| pi | 1.6.0 | 64/64（100%） | 5.0 | **141.508s** | 6.312s | 14.044s |
| opencode | 2.5.1 | 63/64（98.44%） | 4.9948 | 184.105s | 8.908s | 12.451s |
| claude-code | 2.1.330 | 64/64（100%） | 5.0 | 167.219s | 8.414s | 12.557s |
| dsh | 0.3.0-rc.4 | 64/64（100%） | 5.0 | 381.937s | 17.049s | 45.644s |
| codex | 0.179.0 | 64/64（100%） | 5.0 | 713.803s | 36.881s | 69.937s |
| antigravity | 1.6.0 | 64/64（100%） | 5.0 | 186.113s | 8.797s | 15.744s |
| **OpenWorker** | 0.1.0-beta.10 | **64/64（100%）** | **5.0** | **245.410s** | **12.309s** | **20.636s** |

**分析。** 公平重测下 pi 总时间最快（141.508s）；claude-code、opencode、antigravity、OpenWorker 居中（167–245s）；dsh 381.937s、codex 713.803s 较慢。OpenWorker 与 pi、claude-code、dsh、codex、antigravity 一样 64/64、Q5.0；opencode 唯一失败 `log-summary`（隐藏测试，Q4.9948）。OpenWorker 总时间快于 dsh 和 codex，但慢于 pi、claude-code、opencode、antigravity；p50/p95 同样处于中游，**并非全面最优**。3m 档公平快测（8 题、同 4 worker/臂）：七臂全部 8/8 Q5.0，总时间 OpenWorker 55.691s 最快，antigravity 62.493s、pi 82.842s、dsh 83.823s、claude-code 86.404s、opencode 89.654s、codex 118.316s（总墙钟 119.754s）。

**OpenWorker 是否显著优于 DSH？** 公平协议下：通过率与 quality 相同（64/64、Q5.0）；OpenWorker 总时间 245.410s vs DSH 381.937s（低 35.7%），p50 12.309s vs 17.049s，p95 20.636s vs 45.644s。任务级配对分析：均值差（DSH−OpenWorker）+7.904s（bootstrap 95% CI 4.691–12.048），中位差 +4.392s（CI 1.995–6.259），48/64 题 OpenWorker 更快、16 题 DSH 更快，符号检验 **p=0.0001**。因此：**在速度维度 OpenWorker 显著更快（总时间与逐题耗时），但质量/通过率没有优势**；只能表述为“更快、质量不劣”，不能表述为全面“显著优于”。仍是单次 k=1（任务级配对），无 run-level 重复/CI；旧 2026-12-18 顺序单臂结果（3m 149.469s vs 130.454s；30m 1685.517s vs 1193.255s）已归档，不再用于混合比较。

### 排名稳定性（3m / 10m / 30m × k=3）

按标准对三档各重复 3 次（七臂、每臂 4 worker、同协议）：3m 排名不稳定（重复间 Spearman 0.143/0.179/0.964；最好总时间 OpenWorker→pi→pi）；10m/30m 粗分组稳定（OpenWorker 在 10m/30m 三次均第 5、dsh 第 6、codex 第 7；pi 在 30m 三次总时间第 1）。但精确排名与质量门不稳定：只有 claude-code 在 30m 三次均 64/64 Q5，OpenWorker 为 64/62/61；10m 最好从 pi 变为 opencode。3m 只作冒烟；10m/30m 可作粗分组，不能根据单次精确名次下结论。详见 [排名稳定性子页](./stability/index.html)。

## 2. Agent Teams

**OpenWorker 原生 Agent Teams（3m 档 4 题子集）。** 原生 Lead + implementer/verifier 流程，集成分支由 shim 合并回工作区后交给独立 verifier。

| 任务 | 结果 | 耗时 |
| --- | --- | ---: |
| task1-bugfix-intervals | 通过，Q5.0 | 154.643s |
| task2-feature-csvstats | 通过，Q5.0 | 168.044s |
| json-to-env | 通过，Q5.0 | 182.299s |
| log-summary | 通过，Q5.0 | 121.105s |
| **合计/均值** | **4/4（100%），Q5.0** | **626.091s / 156.523s** |

同一 4 题在公平单 Agent 30m 重测中：DSH 4/4、合计 62.48s；OpenWorker A 4/4、合计 47.88s。B 全部通过，但耗时约为 DSH 的 10.0 倍、OpenWorker A 的 13.1 倍。B 使用 600s/题（单 Agent 为 120s）、移除 prompt 中“Do not use subagents or workflows”约束、4 题中 3 题独立并发；B 未跑完整 3m/30m 档，不能与单 Agent 直接比较。

**外部参考：harness.html v032（Collab16 多 Agent 团队）。** 24 个 Terminal-Bench 单题 × k=2、1800s 惩罚，task-mean reward：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0（effective full 分别为 42/48、30/48、39/48、42/48、43/48、48/48）；OpenWorker 未参加。该页与我们的单 Agent 自建题结果排序不同（如 codex 在该页居前、在这里总时间最慢；opencode 在该页最低、在这里 63/64），原因是任务集、多 Agent 协议、超时/指标与版本不同，不能混算；v032 本身也声明不能据此排序（见 [六臂交叉验证](../architecture/benchmark/sixarm/crossvalidation/index.html)）。

**结论。** 单 Agent 公平重测中 OpenWorker 速度显著快于 DSH（p=0.0001）但质量持平；在七款 harness 中 pi 总时间最快，OpenWorker 居中游，非全面最优。Agent Teams 下 B 在 4 题子集全过但显著更慢；外部 Collab16 团队结果与自建题单 Agent 不可混算。要判断全面强弱，需要统一协议、完整档位与 k≥3 重复。
