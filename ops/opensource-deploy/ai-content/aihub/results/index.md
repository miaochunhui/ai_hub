---
title: AIHub 详细：测评结果
lead: 正式公平重测采用 k=5、300s 安全上限、5/5 质量门硬门槛；只做 challenger 与 SOTA 基线的一对一配对耗时/显著性比较；10m/30m 七臂并行、4 worker/臂。
description: 测评结果：七臂 10m/30m k=5 正式重测（300s 安全超时、5/5 质量门、一对一 SOTA 配对显著性）、失败归因与历史对照。
asof: 2026-12-22
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html)

**测评口径。** 遵循 [测评标准](../standards/index.html)：模型 `modelhub/deepseek-flash` max、同一独立 verifier、同一任务集；**10m 24 题/30m 64 题 × k=5**；每臂 4 worker、七臂并行（28 并发）；单题 300s 安全上限；10m/30m 每重复全局 cap 600s/1800s；2026-12-22 重测，共 10 个 run、3,080 episode。**所有 run 超时数均为 0**；绝对耗时/mean rank 仅作辅助，完整记录见证据 `comparison.json`。

## 1. 单 Agent

**质量门与 SOTA 基线。** 正式质量门要求 5 次重复全部通过（每次全部题 pass/Q5、无超时/异常）；未通过 5/5 者不参与速度排名。

- **10m：7/7 臂通过 5/5**（均 24/24 Q5×5）；SOTA 基线 = `pi`（mean rank 1.350，gmean 6.088s）。
- **30m：仅 pi、dsh、codex 通过 5/5**（均 64/64 Q5×5）；SOTA 基线 = `pi`（mean rank 1.434，gmean 6.509s）；其余 4 臂不参与速度比较。

### 10m challenger 对 SOTA pi（一对一配对，任务×重复 N=120）

| Challenger | SOTA 更快 / challenger 更快 / tie | challenger/pi 几何平均耗时（bootstrap 95% CI） | sign p | 结论 |
| --- | --- | --- | ---: | --- |
| claude-code | 103 / 17 / 0 | 1.315× [1.234, 1.398] | <1e-15 | 显著慢于 pi |
| opencode | 107 / 13 / 0 | 1.318× [1.221, 1.410] | <1e-15 | 显著慢于 pi |
| antigravity | 111 / 9 / 0 | 1.512× [1.431, 1.589] | <1e-15 | 显著慢于 pi |
| OpenWorker | 117 / 3 / 0 | 2.039× [1.841, 2.211] | <1e-15 | 显著慢于 pi |
| dsh | 120 / 0 / 0 | 2.587× [2.360, 2.914] | <1e-15 | 显著慢于 pi |
| codex | 120 / 0 / 0 | 5.402× [4.954, 5.861] | <1e-15 | 显著慢于 pi |

结论：**10m 没有任何 challenger 显著优于 SOTA pi**；pi 保持 10m SOTA 基线。

### 30m challenger 对 SOTA pi（仅通过 5/5 质量门的臂；N=320）

| Challenger | SOTA 更快 / challenger 更快 / tie | challenger/pi 几何平均耗时（95% CI） | sign p | 结论 |
| --- | --- | --- | ---: | --- |
| dsh | 319 / 1 / 0 | 2.833× [2.624, 3.072] | <1e-90 | 显著慢于 pi |
| codex | 320 / 0 / 0 | 6.106× [5.809, 6.403] | <1e-90 | 显著慢于 pi |

结论：**30m 没有任何 challenger 显著优于 SOTA pi**；pi 保持 30m SOTA 基线。

### 30m 未通过 5/5 质量门（仅报告质量，不参与速度排名；全部非超时失败）

- `claude-code`：63/64、64/64、64/64、64/64、64/64（r1 `cli-tool-08` 隐藏测试失败）
- `opencode`：64/64、62/64、62/64、64/64、64/64（r2 `data-structures-04`/`log-summary`、r3 `log-summary`/`migration-03` 隐藏测试失败）
- `antigravity`：63/64、63/64、64/64、64/64、64/64（r1/r2 `log-summary` 隐藏测试失败）
- `OpenWorker`：63/64、64/64、64/64、63/64、64/64（r1 `bugfix-05` 可见+隐藏测试失败、r4 `cli-tool-08` 隐藏测试失败）

### 历史与 SLA

k=3 公平重测为初步/历史证据（10m 7/7、30m pi/dsh/codex；claude-code k=3 时仅 r1 失败，k=5 确认 4/5）；历史 120s 结果不混算。100m 的 6000s cap 是 [测评标准](../standards/index.html) 中已接受的超长测试例外，不参与 10m/30m 排名。SLA deadline Q5 交付率仅作辅助指标，不用于速度排名。

**复现与证据。** 按 [测评标准](../standards/index.html) 复制共享数据到可写 `$W`，`run_sixarm.py --tier 10m|30m --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 600|1800` 跑 k=5 五次独立 run；证据在 `/hf3fs-jd/shared/aihub/aihub-fair300-20261221/`（`report.md`、`comparison.json`、10 个 run 的 summary/results、日志；完整 episode 在 `/hf3fs-jd/data/tmp/aihub-fair300-20261221/`）。

**两层架构/Agent Teams（独立历史实验，不参与本次 k=5 排名）。** 两层架构 10m 为历史 120s 协议（双方 3/3 质量门）；30m mesh 未过 3/3，耗时对比无效；Agent Teams 3m 4 题与外部 Collab16 为不同协议/任务集，不混算。
