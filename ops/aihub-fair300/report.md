# 公平重测（k=5 正式）：七臂 10m/30m × k=5，300s 安全上限

日期：2026-12-22；协议：模型 `modelhub/deepseek-flash` max、独立 verifier、同一任务集；10m 24 题/30m 64 题 × k=5；每臂 4 worker、七臂并行（28 并发）；单题 300s 安全上限；10m/30m 每重复全局 cap 600s/1800s；共 10 个 run、10m 840 + 30m 2240 = 3,080 episode。**所有 run 超时数均为 0。**

## 正式质量门与 SOTA 基线

- 质量门：k=5 中 5 次独立重复全部通过（每次全部计划题 pass/Q5、无超时/异常）；未通过 5/5 者不参与速度排名。
- 10m：7/7 臂通过 5/5（均 24/24 Q5×5）；SOTA 基线 = `pi`（mean rank 1.350，成功耗时 gmean 6.088s）。
- 30m：仅 `pi`、`dsh`、`codex` 通过 5/5（均 64/64 Q5×5）；SOTA 基线 = `pi`（mean rank 1.434，成功耗时 gmean 6.509s）；其余 4 臂未通过，不参与速度比较。

## 10m：challenger 对 SOTA（pi）一对一配对

| Challenger | SOTA更快/挑战者更快/tie（任务×重复，N=120） | challenger/pi 几何平均耗时（95% CI） | sign p | 结论 |
|---|---|---|---:|---|
| claude-code | 103/17/0 | 1.315× [1.234, 1.398] | 3.4e-16 | SOTA pi 显著更快；challenger 慢 1.31× |
| opencode | 107/13/0 | 1.318× [1.221, 1.410] | 1.5e-19 | SOTA pi 显著更快；challenger 慢 1.32× |
| antigravity | 111/9/0 | 1.512× [1.431, 1.589] | 1.7e-23 | SOTA pi 显著更快；challenger 慢 1.51× |
| openworker | 117/3/0 | 2.039× [1.841, 2.211] | 4.3e-31 | SOTA pi 显著更快；challenger 慢 2.04× |
| dsh | 120/0/0 | 2.587× [2.360, 2.914] | 1.5e-36 | SOTA pi 显著更快；challenger 慢 2.59× |
| codex | 120/0/0 | 5.402× [4.954, 5.861] | 1.5e-36 | SOTA pi 显著更快；challenger 慢 5.40× |

10m 所有 7 臂均通过 5/5 质量门；绝对耗时辅助：pi/claude-code/opencode/antigravity/OpenWorker/dsh/codex 的 gmean 为 6.088/8.008/8.023/9.203/12.414/15.747/32.882s。

## 30m：通过 5/5 质量门的 challenger 对 SOTA（pi）一对一配对

| Challenger | SOTA更快/挑战者更快/tie（N=320） | challenger/pi 几何平均耗时（95% CI） | sign p | 结论 |
|---|---|---|---:|---|
| dsh | 319/1/0 | 2.833× [2.624, 3.072] | 3e-94 | SOTA pi 显著更快；challenger 慢 2.83× |
| codex | 320/0/0 | 6.106× [5.809, 6.403] | 9.4e-97 | SOTA pi 显著更快；challenger 慢 6.11× |

30m 未通过 5/5 质量门（仅报告质量，不参与速度排名；9 个失败全部非超时）：
- claude-code: 通过数 63, 64, 64, 64, 64/64；5/5 门 False
- opencode: 通过数 64, 62, 62, 64, 64/64；5/5 门 False
- antigravity: 通过数 63, 63, 64, 64, 64/64；5/5 门 False
- openworker: 通过数 63, 64, 64, 63, 64/64；5/5 门 False
- 失败明细：antigravity r1/r2 `log-summary` 隐藏测试；claude-code r1 `cli-tool-08` 隐藏测试；opencode r2 `data-structures-04`/`log-summary`、r3 `log-summary`/`migration-03` 隐藏测试；openworker r1 `bugfix-05` 可见+隐藏测试、r4 `cli-tool-08` 隐藏测试。

## 与 k=3 初步重测/历史 120s 的关系

- 旧 k=3 公平重测保留为初步/历史证据；正式结论以本 k=5 结果为准（10m 7/7 通过 5/5；30m pi/dsh/codex 通过 5/5；k=3 时 claude-code 曾仅因 r1 失败未过，k=5 进一步确认其 4/5）。
- 历史 120s 结果保留历史协议，不混算；300s 安全上限下本次超时数为 0，失败均为功能/可见/隐藏测试。
- 100m 6000s 全局 cap 为已接受的超长测试例外，不参与 10m/30m 排名。

## 证据

- 工作根：`/hf3fs-jd/data/tmp/aihub-fair300-20261221/`（10 个 run 完整目录）
- 共享：`/hf3fs-jd/shared/aihub/aihub-fair300-20261221/`（report/comparison、10 个 run 的 summary/results、日志；只读）
