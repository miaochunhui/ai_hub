# 公平重测：七臂 10m/30m × k=3（300s 安全超时）

日期：2026-12-21 23:46 — 2026-12-22 00:35（Asia/Shanghai）；模型 `modelhub/deepseek-flash`、effort=max；独立 verifier；任务数据 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/` 复制到可写工作根；每臂 4 worker、七臂并行、k=3 独立重复；单题 300s 安全超时；10m 全局 600s/repeat，30m 全局 1800s/repeat。

## 结论

- 10m：7/7 臂通过 3/3 质量门（均 3 次 24/24 Q5，0 超时）。按任务-重复平均名次与配对耗时，**pi 最快**（mean rank 1.403），其次 claude-code 2.722、opencode 2.806、antigravity 3.389、OpenWorker 5.139、dsh 5.722、codex 6.819；pi 相对其余臂的配对几何平均耗时比 0.768/0.751/0.658/0.486/0.404/0.181。
- 30m：仅 **pi、dsh、codex** 通过 3/3 质量门（3 次均 64/64 Q5，0 超时）；按平均名次与配对耗时排序 **pi > dsh > codex**（mean rank 1.500 / 5.630 / 6.896；pi vs dsh 64/64 胜、几何平均比值 0.368；pi vs codex 64/64 胜、0.164）。
- 300s 安全超时下所有 6 个 run 的超时数均为 **0**；相对历史 120s 协议，30m 的 12 个超时失败全部消失；剩余 30m 失败 8 个 episode 均为非超时功能/可见/隐藏测试失败。
- 未通过 3/3 质量门（不参与速度排名）：claude-code（r1 `cli-tool-08` 隐藏测试）、opencode（r2 `data-structures-04`/`log-summary`、r3 `log-summary`/`migration-03` 隐藏测试）、antigravity（r1/r2 `log-summary` 隐藏测试）、OpenWorker（r1 `bugfix-05` 可见+隐藏测试）。

## 10m（24 题 × 3 = 72 episode/臂；3/3 质量门全部通过）

| Harness | 3/3 质量门 | mean rank | 成功耗时 gmean | p50 | p90 | vs pi（耗时倍数） |
|---|---|---:|---:|---:|---:|---:|
| pi | 是（24/24×3，0 超时） | 1.403 | 6.054s | 5.505s | 9.174s | 1.000 |
| claude-code | 是（24/24×3，0 超时） | 2.722 | 7.966s | 7.412s | 11.789s | 1.302× |
| opencode | 是（24/24×3，0 超时） | 2.806 | 7.831s | 7.433s | 10.956s | 1.332× |
| antigravity | 是（24/24×3，0 超时） | 3.389 | 8.945s | 8.504s | 14.579s | 1.519× |
| openworker | 是（24/24×3，0 超时） | 5.139 | 12.353s | 11.671s | 15.861s | 2.056× |
| dsh | 是（24/24×3，0 超时） | 5.722 | 15.050s | 13.521s | 29.635s | 2.475× |
| codex | 是（24/24×3，0 超时） | 6.819 | 29.614s | 30.665s | 57.812s | 5.513× |

10m 配对胜率：pi 对 claude-code 21/24、opencode 23/24、antigravity 24/24、OpenWorker 23/24、dsh 24/24、codex 24/24（pi 更快）。

## 30m（64 题 × 3 = 192 episode/臂）

### 3/3 质量门通过臂（可比较耗时）

| Harness | 3/3 质量门 | mean rank | 成功耗时 gmean | p50 | p90 | vs pi（耗时倍数） |
|---|---|---:|---:|---:|---:|---:|
| pi | 是（64/64×3，0 超时） | 1.500 | 6.418s | 6.134s | 9.817s | 1.000 |
| dsh | 是（64/64×3，0 超时） | 5.630 | 17.592s | 15.634s | 37.765s | 2.715× |
| codex | 是（64/64×3，0 超时） | 6.896 | 38.233s | 36.029s | 62.632s | 6.094× |

30m 配对胜率：pi 对 dsh 64/64、对 codex 64/64（pi 更快；几何平均比值 0.368 / 0.164）。

### 未通过 3/3 质量门（只报告质量，不参与速度排名）

| Harness | 三次通过数 | 3/3 门 | 失败（全部非超时） |
|---|---|---|---|
| claude-code | [[63, 64, False, 0, 164.99], [64, 64, True, 0, 167.268], [64, 64, True, 0, 165.494]] | 否 | r1 `cli-tool-08` 隐藏测试失败 |
| opencode | [[64, 64, True, 0, 159.538], [62, 64, False, 0, 161.761], [62, 64, False, 0, 166.402]] | 否 | r2 `data-structures-04`/`log-summary`、r3 `log-summary`/`migration-03` 隐藏测试失败 |
| antigravity | [[63, 64, False, 0, 191.927], [63, 64, False, 0, 190.723], [64, 64, True, 0, 210.188]] | 否 | r1/r2 `log-summary` 隐藏测试失败 |
| openworker | [[63, 64, False, 0, 226.498], [64, 64, True, 0, 232.718], [64, 64, True, 0, 230.146]] | 否 | r1 `bugfix-05` 可见+隐藏测试失败 |

## 方法学说明

- 质量门：每重复全部计划题 pass、quality_score=5.0、无超时/运行/验证异常；3 次重复均过才通过 3/3；未通过者不参与速度排名。
- 速度：在通过 3/3 质量门的臂间，按任务-重复配对计算均值名次（mean rank）及逐任务中位耗时比/几何平均比值、配对胜率；成功的耗时只取正确完成 episode 的 harness_wall_s。
- 超时是安全上限而非主排名阈值；本次 300s 下超时为 0；无把超时时间当作完成时间。历史 120s 结果保留但不混算。
- 限制：k=3 小样本，精确名次与 CI 需 k≥5 复核；两轮结果均受模型/环境非确定性影响（例如 claude-code 在 120s 历史轮 3/3、新 300s 轮 r1 失败 `cli-tool-08`）。

## 证据

- 工作根（运行后保留）：`/hf3fs-jd/data/tmp/aihub-fair300-20261221/`
- 共享证据：`/hf3fs-jd/shared/aihub/aihub-fair300-20261221/`（`report.md`、`comparison.json`、`runs/fair300-10m-r1..r3`、`runs/fair300-30m-r1..r3`、日志与 manifest/tasks，只读）
- 历史 120s：`/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/runs/fair-7harness-{10m,30m}-*`
