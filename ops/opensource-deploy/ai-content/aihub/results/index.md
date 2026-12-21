---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析，按《单 Agent》与《Agent Teams》两部分组织；单 Agent 的 SOTA 采用 10m/30m × k=3 重复结果，3m 仅冒烟不展示排名。
description: 测评结果：单 Agent（10m/30m k=3 SOTA、排名稳定性、显著性）与 Agent Teams。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。OpenWorker 是一个 harness，与 pi/opencode/claude-code/dsh/codex/antigravity 同等对比。以下为 2026-12-19 当天的 k=3 独立重复、同协议结果（同一 verifier、120s 超时、同日版本）。

## 1. 单 Agent

**SOTA（10m / 30m × k=3，七臂并行，每臂 4 worker、28 并发）。** 3m（8 题）仅作冒烟；因 3m 排名不稳定（重复间 Spearman 低、首轮明显偏慢），**不作为排名依据，不在 SOTA 中展示**。总时间为该臂 makespan，取 3 次重复列示与均值；p50/p95 为 3 次中位数；排名按总时间均值；总墙钟 10m 195.2–303.9s、30m 653.6–833.4s。

| Harness | 10m 总时间 3 次（均/名） | 10m p50/p95 | 30m 总时间 3 次（均/名） | 30m p50/p95 | 30m 通过 3 次 | 3/3 质量门 |
| --- | --- | --- | --- | --- | --- | --- |
| pi | 54.4/51.7/65.1（57.1，1.33） | 6.0/11.4 | 141.5/148.0/182.5（157.4，1.00） | 6.5/14.0 | 64,63,64 | 否 |
| opencode | 65.9/66.5/61.1（64.5，2.33） | 8.4/12.9 | 184.1/175.8/202.7（187.5，3.33） | 8.8/12.9 | 63,64,64 | 否 |
| claude-code | 68.4/64.8/77.0（70.1，3.00） | 8.2/17.9 | 167.2/178.3/199.1（181.5，3.00） | 8.2/14.3 | 64,64,64 | 是 |
| dsh | 142.1/235.7/165.4（181.1，6.00） | 17.4/57.4 | 381.9/519.0/424.6（441.9，6.00） | 17.0/91.2 | 64,60,63 | 否 |
| codex | 301.2/271.3/193.6（255.4，7.00） | 31.2/81.3 | 713.8/652.1/832.0（732.6，7.00） | 36.9/69.9 | 64,64,61 | 否 |
| antigravity | 70.0/65.7/65.4（67.1，3.33） | 8.7/13.2 | 186.1/174.2/190.8（183.7，2.67） | 8.7/15.7 | 64,63,64 | 否 |
| **OpenWorker** | 93.3/96.5/98.0（95.9，5.00） | 12.6/18.0 | 245.4/360.1/317.7（307.7，5.00） | 12.5/22.4 | 64,62,61 | 否 |

**两层架构（LLM mesh）标准 10m/30m 同协议 k=3。** task prompt 原样保留、4 worker、120s/题：10m（24 题，DSH child）SOTA pi 55.32s vs mesh 175.19s，均 72/72 Q5；30m（64 题，pi child）SOTA pi 165.76s vs mesh 293.25s，pi 192/192 Q5、mesh 190/192 Q4.9965（log-summary 隐藏测试重试未修复）。详见 [10m](../technical/mesh-10m/index.html)、[30m](../technical/mesh-30m/index.html)。

**排名稳定性（只有 10m/30m 参与 SOTA）。** 10m 重复间总时间 Spearman 0.893/0.929/0.750、30m 0.857/0.893/0.964；粗分组稳定：10m/30m 中 OpenWorker 三次均第 5、dsh 均第 6、codex 均第 7；30m 中 pi/claude-code/opencode/antigravity 占前 4，pi 三次均第 1。但精确排名不稳：10m 最好从 pi 变 opencode、10m/30m 第 2–4 名在 pi/opencode/claude-code/antigravity 间交换；3m 仅冒烟。质量门也不稳：30m 只有 claude-code 三次 64/64 Q5；10m 除 codex（两次 `algorithm-04` 超时，23/24）外均 24/24 Q5；30m 其余臂至少一次失败（pi/opencode/antigravity 191/192、codex 189/192、dsh 187/192、OpenWorker 187/192）。失败主要来自 `log-summary` 隐藏测试与 120s 超时；OpenWorker 超时还出现 `.openworker-coding.lock` 残留完整性失败（adapter 产物，已记录）。

**OpenWorker vs DSH。** 10m：均 24/24 且三次全过质量门；总时间均值 OpenWorker 95.9s vs dsh 181.1s（排名 5 vs 6）。30m：通过率同为 187/192（OpenWorker 64/62/61 vs dsh 64/60/63），质量门均未 3/3 通过；总时间均值 307.7s vs 441.9s（低 30.4%），排名 5 vs 6。30m 按任务平均的配对差（dsh−OpenWorker）均值 +8.252s（bootstrap 95% CI 4.216–12.849），中位 +4.468s（CI 2.453–5.913），50/64 题 OpenWorker 更快、14 题 dsh 更快，符号检验 p=1e-5。**结论：OpenWorker 在 10m/30m 的速度维度显著更快，但通过/质量没有优势，且 30m 质量门不稳；只能表述为“更快、质量不劣”，不能表述为全面显著优于。** 3m 仅冒烟，不用于排名。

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

**外部参考：harness.html v032（Collab16 多 Agent 团队）。** 24 个 Terminal-Bench 单题 × k=2、1800s 惩罚，task-mean reward：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0（effective full 分别为 42/48、30/48、39/48、42/48、43/48、48/48）；OpenWorker 未参加。该页与我们的单 Agent 自建题结果排序不同（如 codex 在该页居前、在这里总时间最慢；opencode 在该页最低、在这里 10m 第 1 次），原因是任务集、多 Agent 协议、超时/指标与版本不同，不能混算；v032 本身也声明不能据此排序（见 [六臂交叉验证](../architecture/benchmark/sixarm/crossvalidation/index.html)）。

**结论。** 单 Agent 下 10m/30m 的粗分组较稳定，但精确名次与 30m 质量门不稳；OpenWorker 速度显著快于 DSH 但质量持平，非全面最优。Agent Teams 下 B 在 4 题子集全过但显著更慢；外部 Collab16 团队结果与自建题单 Agent 不可混算。要判断全面强弱，需要统一协议、完整档位与更多重复（建议 k≥5）及置信区间。
