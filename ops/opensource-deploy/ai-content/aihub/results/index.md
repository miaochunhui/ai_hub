---
title: AIHub 详细：测评结果
lead: 采用 300s 安全超时的公平重测：正确性优先（3/3 质量门硬门槛），只在通过方案间按逐任务配对耗时排名；10m/30m×k=3、七臂并行、4 worker/臂。
description: 测评结果：七臂 10m/30m 公平重测（300s 安全超时、3/3 质量门、配对耗时排名）、失败归因与历史对照。
asof: 2026-12-22
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html)

**测评口径。** 遵循 [测评标准](../standards/index.html)：模型 `modelhub/deepseek-flash` max、同一独立 verifier、同一任务集；10m 24 题/30m 64 题×k=3；每臂 4 worker、七臂并行（28 并发）；单题 **300s 安全上限**；10m/30m 每重复全局 cap 600s/1800s；2026-12-21 23:46—12-22 00:35 重测，6 个 run 共 1,848 episode。旧 120s 结果保留历史协议，不混算。

## 1. 单 Agent

**公平重测结论（300s 下所有 run 超时数=0）。**

- **10m：7/7 臂通过 3/3 质量门**（均 3 次 24/24 Q5；0 超时）。按 mean rank 排序：pi（1.403）> claude-code（2.722）> opencode（2.806）> antigravity（3.389）> OpenWorker（5.139）> dsh（5.722）> codex（6.819）。**10m SOTA 基线 = pi**；对 claude-code/opencode/antigravity/OpenWorker/dsh/codex 的配对几何平均耗时倍数分别为 1.302×/1.332×/1.519×/2.056×/2.475×/5.513×（均慢于 pi）；配对胜率 21/23/24/23/24/24（分母 24）。
- **30m：仅 pi、dsh、codex 通过 3/3 质量门**（均 3 次 64/64 Q5；0 超时）。按 mean rank/配对耗时排序：**pi（1.500）> dsh（5.630）> codex（6.896）**；pi 对 dsh、codex 配对胜率均 64/64，dsh/codex 相对 pi 的几何平均耗时为 2.715×/6.094×。**30m SOTA 基线 = pi**；其余 4 臂不参与速度排名。

**10m 有效对比（7/7 通过 3/3 质量门；按 mean rank 排序）。**

| Harness | mean rank | 成功耗时 gmean | p50 | 相对 pi 耗时 |
| --- | ---: | ---: | ---: | ---: |
| pi | 1.403 | 6.054s | 5.505s | 1.000× |
| claude-code | 2.722 | 7.966s | 7.412s | 1.302× |
| opencode | 2.806 | 7.831s | 7.433s | 1.332× |
| antigravity | 3.389 | 8.945s | 8.504s | 1.519× |
| OpenWorker | 5.139 | 12.353s | 11.671s | 2.056× |
| dsh | 5.722 | 15.050s | 13.521s | 2.475× |
| codex | 6.819 | 29.614s | 30.665s | 5.513× |

**30m 有效对比（仅 3/3 质量门通过臂）。**

| Harness | 3/3 门 | mean rank | gmean | p50 | 相对 pi 耗时 |
| --- | --- | ---: | ---: | ---: | ---: |
| pi | 64/64×3，0 超时 | 1.500 | 6.418s | 6.134s | 1.000× |
| dsh | 64/64×3，0 超时 | 5.630 | 17.592s | 15.634s | 2.715× |
| codex | 64/64×3，0 超时 | 6.896 | 38.233s | 36.029s | 6.094× |

**30m 未通过 3/3 质量门（仅报告质量，不参与速度排名；全部非超时失败）。** claude-code 63/64、64/64、64/64（r1 `cli-tool-08` 隐藏测试）；opencode 64/64、62/64、62/64（r2 `data-structures-04`/`log-summary`、r3 `log-summary`/`migration-03` 隐藏测试）；antigravity 63/64、63/64、64/64（r1/r2 `log-summary` 隐藏测试）；OpenWorker 63/64、64/64、64/64（r1 `bugfix-05` 可见+隐藏测试）。

**与历史 120s 协议对照。** 120s 下 30m 有 12 个超时且仅 claude-code 3/3；300s 下超时全部消失，pi/dsh/codex 以 3/3 Q5 成为可比较臂，claude-code 因 r1 `cli-tool-08` 非超时隐藏失败未过 3/3。结论以 300s 重测为准；120s 结果保留历史、不混算。**SLA 辅助**（120s/300s deadline Q5 交付率）仅作产品指标，不用作速度排名主指标。

**复现。** 按 [测评标准](../standards/index.html) 复制共享数据到可写目录，`run_sixarm.py --tier 10m|30m --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 600|1800 --run-id fair300-...`，k=3 跑三次；证据在共享 `aihub-fair300-20261221/`（`report.md`、`comparison.json`、`runs/fair300-*`）。

**两层架构/Agent Teams（独立历史实验，不参与本次 300s 排名）。** 两层架构 10m 为历史 120s 协议结果（双方均 3/3 质量门，可比）；30m mesh 未过 3/3，耗时对比无效；Agent Teams 3m 4 题与外部 Collab16 为不同协议/任务集，不混算；详见各自技术页。
