---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析：DSH 与 OpenWorker A/B 对比、六臂并行、其他五款 harness 对照，以及 OpenWorker 是否显著优于 DSH 的判断。
description: 测评结果：DSH/OpenWorker A/B、六臂并行、五款 harness 对比与显著性分析。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。以下均为 2026-12-18/19 单次运行（k=1）的描述性结果；除明确说明外不作统计排名。

## 1. A：单 Agent 同条件对比（DSH vs OpenWorker）

| 档位 | 系统 | 通过 | Quality | Makespan | p50 / p95 |
| --- | --- | ---: | ---: | ---: | ---: |
| 3m（8 题） | DSH | 8/8（100%） | 5.0 | 149.469s | 14.643 / 26.402s |
| 3m（8 题） | OpenWorker A | 8/8（100%） | 5.0 | **130.454s** | 14.587 / 17.735s |
| 30m（64 题） | DSH | 63/64（98.44%） | 4.995 | 1685.517s | 16.33 / 72.125s |
| 30m（64 题） | OpenWorker A | 63/64（98.44%） | 4.995 | **1193.255s** | 15.076 / 33.636s |

**OpenWorker 是否显著优于 DSH？不能这么说。** 通过率与 quality 均值完全相同（3m 均 8/8、5.0；30m 均 63/64、4.995）；OpenWorker 仅在总耗时上描述性更快（3m -12.7%，30m -29.2%）。30m 的任务级配对分析：每个任务平均差（DSH − OpenWorker）为 +7.753s（bootstrap 95% 区间 2.47–13.90），中位差仅 +0.641s（区间 -1.556–3.657，跨 0），29 个任务 DSH 更快、35 个 OpenWorker 更快，符号检验 p=0.53（3m 档 p=1.0）。速度优势来自少数长尾任务，不是逐题稳定优势；且 DSH 基线为 2026-12-18 旧运行，OpenWorker 为 2026-12-19 代理运行，单次 k=1、无 run-level 重复，因此不能声称“显著优于”。失败也不同：DSH 30m 失败 `migration-04`（历史隐藏测试缺陷，后已修复定向重跑通过）；OpenWorker A 30m 失败 `log-summary`（隐藏测试要求保留消息末尾空格，可见测试通过，属真实行为差异）。

## 2. B：OpenWorker 原生 Agent Teams（3m 4 题子集）

| 任务 | 结果 | 耗时 |
| --- | --- | ---: |
| task1-bugfix-intervals | 通过，Q5.0 | 154.643s |
| task2-feature-csvstats | 通过，Q5.0 | 168.044s |
| json-to-env | 通过，Q5.0 | 182.299s |
| log-summary | 通过，Q5.0 | 121.105s |
| **合计/均值** | **4/4（100%），Q5.0** | **626.091s / 156.523s** |

同 4 题：DSH 合计 70.219s（4/4），OpenWorker A 合计 61.261s（4/4）。B 全部通过但耗时约为 DSH 的 8.9 倍、OpenWorker A 的 10.2 倍。B 使用 600s/题（A/DSH 为 120s）、移除“Do not use subagents or workflows”约束、4 题中 3 题独立并发；B 未跑完整 8 题 3m 档或 30m 档，协议不等价。

## 3. 其他五款 harness 对照

同一 30m 档（64 个 fast 任务，k=1）六臂并行结果如下（24 并发，总墙钟 733.559s；p50/p95 为单 episode harness 耗时）：

| Harness | 通过 | Quality | p50 | p95 |
| --- | ---: | ---: | ---: | ---: |
| pi | 64/64（100%） | 5.0 | 6.443s | 12.043s |
| opencode | 63/64（98.44%） | 4.9922 | 8.353s | 12.271s |
| claude-code | 63/64（98.44%） | 4.9922 | 7.552s | 12.371s |
| dsh | 63/64（98.44%） | 4.9353 | 18.042s | 45.538s |
| codex | 63/64（98.44%） | 5.0 | 37.169s | 85.162s |
| antigravity | 64/64（100%） | 5.0 | 8.022s | 17.553s |
| OpenWorker A（顺序单臂） | 63/64（98.44%） | 4.995 | 15.076s | 33.636s |

**分析。** 在这套 30m 自建题上，pi 与 antigravity 通过率最高（100%），其余四臂与 OpenWorker A 均为 63/64；OpenWorker A 的 p50 快于 DSH 和 codex，但慢于 pi、opencode、claude-code、antigravity，处于中游而非明显领先。六臂是 24 并发、OpenWorker A 是顺序单臂，p50 只能作描述性参考。

**参考 harness.html v032（外部六臂，协议不同）。** 该页使用 24 个 Terminal-Bench 单题 × k=2、Collab16 多 Agent 团队、1800s 惩罚，task-mean reward 为：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0（OpenWorker 未参加）。与我们的单 Agent 自建题结果排序明显不同（例如 codex 在该页居前、在这里最慢；opencode 在该页最低、在这里 63/64），原因是任务集、多 Agent 协议、超时/指标与版本不同，不能混算；v032 本身也声明不能据此排序。详见 [六臂交叉验证](../architecture/benchmark/sixarm/crossvalidation/index.html)。

**结论。** OpenWorker 在单 Agent 同条件下速度更快、质量不劣；其他五款 harness 中 pi/antigravity 在我们的 30m 档更强，OpenWorker 不是明显最优；由于单次运行、口径和版本差异，不能声称 OpenWorker 显著优于 DSH，也不能把任何一套结果当作跨 benchmark 排名。
