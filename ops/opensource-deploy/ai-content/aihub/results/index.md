---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析，按《单 Agent》与《Agent Teams》两部分组织：DSH/OpenWorker A、六款 harness + OpenWorker 对比、OpenWorker B，以及显著性判断。
description: 测评结果：单 Agent 与 Agent Teams 两部分，OpenWorker 作为 harness 纳入对比，含显著性分析。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。以下为 2026-12-18/19 单次运行（k=1）的描述性结果；除明确说明外不作统计排名。OpenWorker 是一个 harness，以下与 pi/opencode/claude-code/dsh/codex/antigravity 同等对比。

## 1. 单 Agent

同一 30m 档（64 个 fast 任务，k=1）的 harness 对比。六款参考 harness 来自 24 并发六臂并行（总墙钟 733.559s）；OpenWorker A 为顺序单臂（总墙钟 1193.255s）；p50/p95 为单 episode harness 耗时。

| Harness | 通过 | Quality | p50 | p95 | 运行方式 |
| --- | ---: | ---: | ---: | ---: | --- |
| pi | 64/64（100%） | 5.0 | 6.443s | 12.043s | 六臂并行 |
| opencode | 63/64（98.44%） | 4.9922 | 8.353s | 12.271s | 六臂并行 |
| claude-code | 63/64（98.44%） | 4.9922 | 7.552s | 12.371s | 六臂并行 |
| dsh | 63/64（98.44%） | 4.9353 | 18.042s | 45.538s | 六臂并行 |
| codex | 63/64（98.44%） | 5.0 | 37.169s | 85.162s | 六臂并行 |
| antigravity | 64/64（100%） | 5.0 | 8.022s | 17.553s | 六臂并行 |
| **OpenWorker（A，单 Agent）** | **63/64（98.44%）** | **4.995** | **15.076s** | **33.636s** | **顺序单臂** |

**分析。** 在这套自建题上 pi 与 antigravity 通过率最高（100%）；opencode、claude-code、dsh、codex 与 OpenWorker 同为 63/64。OpenWorker 的 p50 快于 `dsh`（六臂并行 18.042s、顺序基线 16.33s）和 `codex`，但慢于 pi、opencode、claude-code、antigravity；考虑六臂并行的并发负载差异，只能作描述性参考。

**DSH vs OpenWorker（3m/30m 直接对比）。** 3m（8 题）：DSH 8/8、Q5.0、149.469s vs OpenWorker 8/8、Q5.0、130.454s；30m（64 题）：DSH 63/64、Q4.995、1685.517s vs OpenWorker 63/64、Q4.995、1193.255s（p50 16.33s vs 15.076s；p95 72.125s vs 33.636s）。**OpenWorker 是否显著优于 DSH？不能这么说。** 通过率与质量均值相同；总耗时优势来自少数长尾任务：30m 任务级配对均值差（DSH−OpenWorker）+7.753s（bootstrap 95% CI 2.47–13.90），中位差仅 +0.641s（CI -1.556–3.657，跨 0），29 题 DSH 更快、35 题 OpenWorker 更快，符号检验 p=0.53（3m 档 p=1.0）。单次 k=1、DSH 为 2026-12-18 旧基线、OpenWorker 为 2026-12-19 代理运行，无 run-level 重复；失败也不同（DSH `migration-04` 为历史隐藏测试缺陷、后修复重跑通过；OpenWorker `log-summary` 为保留末尾空格的真实行为差异）。

## 2. Agent Teams

**OpenWorker 原生 Agent Teams（3m 档 4 题子集）。** 原生 Lead + implementer/verifier 流程，集成分支由 shim 合并回工作区后交给独立 verifier。

| 任务 | 结果 | 耗时 |
| --- | --- | ---: |
| task1-bugfix-intervals | 通过，Q5.0 | 154.643s |
| task2-feature-csvstats | 通过，Q5.0 | 168.044s |
| json-to-env | 通过，Q5.0 | 182.299s |
| log-summary | 通过，Q5.0 | 121.105s |
| **合计/均值** | **4/4（100%），Q5.0** | **626.091s / 156.523s** |

同 4 题：DSH 70.219s（4/4），OpenWorker A 61.261s（4/4）。B 全部通过但约为 DSH 的 8.9 倍、OpenWorker A 的 10.2 倍耗时。B 使用 600s/题（单 Agent 为 120s）、移除 prompt 中“Do not use subagents or workflows”约束、4 题中 3 题独立并发；B 未跑完整 3m/30m 档，不能与单 Agent 直接比较。

**外部参考：harness.html v032（Collab16 多 Agent 团队）。** 24 个 Terminal-Bench 单题 × k=2、1800s 惩罚，task-mean reward：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0（effective full 分别为 42/48、30/48、39/48、42/48、43/48、48/48）；OpenWorker 未参加。该页与我们的单 Agent 自建题结果排序不同（如 codex 在该页居前、在这里最慢；opencode 在该页最低、在这里 63/64），原因是任务集、多 Agent 协议、超时/指标与版本不同，不能混算；v032 本身也声明不能据此排序（见 [六臂交叉验证](../architecture/benchmark/sixarm/crossvalidation/index.html)）。

**结论。** 单 Agent 下 OpenWorker 是合格 harness：通过率与质量与中游四臂相同、总耗时优于 DSH/codex，但无显著优于 DSH 的证据；Agent Teams 下 OpenWorker B 在 4 题子集全部通过但明显更慢，且 harness.html 的 Collab16 团队结果与自建题单 Agent 结果不可混算。要判断 harness 强弱，需要统一任务集、协议、版本与 k≥3 重复。
