# 3m / 10m 项目级结果独立复核（EVIDENCE_VERIFY）

复核时间：2026-12-23 11:26 +0800（10m r5 summary.json 于 11:23:59 出现后，基于完整 5 repeats 工作）
复核范围：只读结果 `/hf3fs-jd/data/tmp/aihub-project-20261223/` 与现有页面/报告；本文件为唯一写入。
数据规模：3m 5 repeats × 7 arms × 8 tasks + 10m 5 repeats × 7 arms × 24 tasks = **70 runs / 1,120 task_results**。

## 1. 独立计算方法

不依赖 `comparison.json`，直接读取 70 个 `result.json` 和 10 个 `summary.json` 重算并交叉校验：

- `tasks_passed = sum(task.passed)`，`completeness = round(tasks_passed / tasks_planned, 4)`；
- `complete(strict) = (tasks_passed == tasks_planned) and (not timed_out) and (not run_error)`；
- 严格完整交付 makespan 只取 `complete=true` 的 `wall_s`（min / median / max）；
- 另单独统计 `timed_out=true 且 completeness=1.0` 的 deadline-full-timeout run，不纳入 complete 计数与严格 makespan；
- 全量校验：`result.json` 与 `summary.json` 10 个字段逐项一致；`complete` 标志与重算一致；`tasks_passed`/`completeness`/`quality_mean` 可复算；任务集合与 `run_project.py` 的 3m(8)/10m(24) 定义完全一致、无重复/缺失；非超时 `wall_s <= cap`；超时 `returncode=-9` 且 `wall_s` 为 cap+0.043～0.080s；`started_at/ended_at` 差值与 `wall_s` 误差 ≤1.5s；全部 1,120 个 verify 目录存在且含 `repo/` 与 `baseline.json`；0 `run_error`，0 verify exception。

## 2. 独立复核结果

### 3m（8 题，cap 180s，k=5）

| arm | complete/5 | completeness mean (min–max) | 严格完整交付 makespan min/med/max (s) | 超时（其中 comp=1.0） | 失败任务 |
|---|---:|---|---:|---:|---|
| pi | 4/5 | 0.9750 (0.875–1.0) | 36.224 / 44.269 / 71.528 | 0 (0) | r1 `log-summary` Q4.67 hidden tests failed |
| opencode | 5/5 | 1.0000 (1.0–1.0) | 28.210 / 33.270 / 40.387 | 0 (0) | 无 |
| claude-code | 5/5 | 1.0000 (1.0–1.0) | 28.212 / 40.449 / 72.644 | 0 (0) | 无 |
| dsh | 1/5 | 1.0000 (1.0–1.0) | 140.682 / 140.682 / 140.682（仅 r4） | 4 (4) | 无 |
| codex | 3/5 | 1.0000 (1.0–1.0) | 164.061 / 175.244 / 178.298 | 2 (2) | 无 |
| antigravity | 4/5 | 0.9750 (0.875–1.0) | 82.559 / 98.521 / 103.795 | 0 (0) | r4 `log-summary` Q4.67 hidden tests failed |
| openworker | 5/5 | 1.0000 (1.0–1.0) | 55.662 / 65.608 / 78.346 | 0 (0) | 无 |

- 3m 合计：完整交付 **27/35**；超时 **6**（全部 `completeness=1.0`，全部 `complete=false`）：dsh r1/r2/r3/r5（wall 180.043–180.047s）、codex r3/r4（180.046–180.048s）；内容不完整 2（pi r1、antigravity r4）；`run_error` 0。

### 10m（24 题，cap 600s，k=5）

| arm | complete/5 | completeness mean (min–max) | 严格完整交付 makespan min/med/max (s) | 超时（其中 comp=1.0） | 失败任务 |
|---|---:|---|---:|---:|---|
| pi | 5/5 | 1.0000 (1.0–1.0) | 141.491 / 253.741 / 282.130 | 0 (0) | 无 |
| opencode | 5/5 | 1.0000 (1.0–1.0) | 129.372 / 157.413 / 232.898 | 0 (0) | 无 |
| claude-code | 5/5 | 1.0000 (1.0–1.0) | 259.974 / 333.043 / 432.610 | 0 (0) | 无 |
| dsh | 1/5 | 1.0000 (1.0–1.0) | 489.349 / 489.349 / 489.349（仅 r3） | 4 (4) | 无 |
| codex | 4/5 | 0.9917 (0.9583–1.0) | 370.293 / 396.361 / 397.455 | 0 (0) | r2 `bugfix-03` Q4.4 hidden tests failed |
| antigravity | 5/5* | 1.0000 (1.0–1.0) | 262.526 / 343.083 / 407.664 | 0 (0) | 无（*r2 `returncode=-7` SIGBUS，见 §4.1） |
| openworker | 5/5 | 1.0000 (1.0–1.0) | 172.136 / 322.591 / 513.437 | 0 (0) | 无 |

- 10m 合计：`complete=true` **30/35**（其中 1 个为 SIGBUS 异常，见 §4.1；干净退出口径为 **29/35**）；超时 **4**（全部 `completeness=1.0`，全部 `complete=false`）：dsh r1/r2/r4/r5（wall 600.076–600.080s）；内容不完整 1（codex r2）；`run_error` 0。
- 全量归因：70 runs = 56 干净完整（rc=0, `complete=true`）+ 1 SIGBUS 完整内容（antigravity 10m r2, rc=-7, `complete=true`）+ 10 超时但内容完整（`complete=false`）+ 3 内容不完整（`complete=false`, rc=0）。

### 超时但 `completeness=1.0` 的 run 未被误报为“cap 内完整交付”

独立逐条核对 10 个 deadline-full-timeout run，全部满足 `timed_out=true`、`returncode=-9`（SIGKILL）、`complete=false`，且均**未**出现在任何 complete 计数或严格完整交付 makespan 中：

- 3m：dsh r1 (180.047s)、r2 (180.043s)、r3 (180.046s)、r5 (180.046s)；codex r3 (180.048s)、r4 (180.046s)。
- 10m：dsh r1 (600.079s)、r2 (600.076s)、r4 (600.080s)、r5 (600.076s)。
- 所有臂严格完整交付 makespan 最大值均低于 cap（3m 最大 178.298s < 180s；10m 最大 513.437s < 600s），说明没有把 cap/被杀时刻混入严格 makespan。

## 3. 与 analyze_project / report / comparison 输出对比

- **`analyze_project.py --no-write`（11:24 运行，完整 5 repeats）**：与本文独立重算逐项一致（complete 计数、completeness、严格 makespan min/med/max、timeout/to_full 计数、失败明细、ranking、notes；仅 analysis 字段名 `deadline_full_timeout_runs` 与本文表述不同）。同为 3m/10m status=`complete`、preliminary=`false`。3m 排名 opencode(5/5, 33.270s) → claude-code(5/5, 40.449s) → openworker(5/5, 65.608s) → pi(4/5) → antigravity(4/5) → codex(3/5) → dsh(1/5)；10m 排名 opencode(5/5, 157.413s) → pi(5/5, 253.741s) → openworker(5/5, 322.591s) → claude-code(5/5, 333.043s) → antigravity(5/5*, 343.083s) → codex(4/5) → dsh(1/5)。
- **`ops/aihub-project/report.md`（11:24）**：数值表与本文独立重算一致（含失败明细、超时墙钟、严格 makespan）；但该报告把 antigravity 10m 记为 5/5 完整交付（见 §4.1 差异），且文末将 `comparison.json` 作为聚合证据链接，而该文件当前仍为旧快照（见 §4.2）。
- **`ops/aihub-project/comparison.json`（mtime/生成时间 10:46:14）**：**滞后/不完整**——10m 仅含 r1（status=`in_progress`, preliminary=`true`, pending=[2,3,4,5]），3m 数值正确。本文复核时的 10m 完整 5-repeat 结果以 70 个原始 `result.json` 与 11:24 新鲜 `analyze_project --no-write` 为准；该文件需要重新生成后才会与 report/本文一致。
- **页面**：标准页 `ops/opensource-deploy/ai-content/aihub/standards/index.md`（mtime 10:46）已切到项目级口径；结果页 `ops/.../aihub/results/index.md`（mtime 01:10）在本次复核快照时尚未写入项目级 3m/10m 结果，不构成数值冲突，但需确认后续只引用本次新结果、旧逐题结果仅标历史/旧协议。

## 4. 差异与风险清单

1. **`10m/r2/antigravity` SIGBUS 被计为 complete（关键差异）**：该 run `returncode=-7`（日志末尾 `Raising signal 7`），stdout/stderr 均 0 字节，未超时、`run_error=null`，交付快照 24/24 通过、`completeness=1.0`、Q5.0。`run_project.py` 的 `complete` 只看 `passed==planned && !timed_out && !run_error`，**未检查 `returncode==0`**，故 `result.json` 标 `complete=true`；`analyze_project.py` 与 `report.md` 据此计为 5/5 完整交付，并把其 262.526s 纳入 antigravity 10m 完整交付 makespan（min=262.526）。这与标准页“complete delivery 要求…无基础设施异常”以及 `RUNNER_REVIEW.md` 将其归为 `infra_error`、建议单列并重跑的口径不一致。若剔除该样本：antigravity 10m 干净完成为 4/5，makespan 中位数 365.267s、范围 319.556–407.664s（仍非 SOTA，但数值会变）。**建议：报告/页面明确标注为信号级异常样本（或按约定重跑），`complete` 判据补充 `returncode==0`。**
2. **`analyze_project.py` 的 `full_delivery_count` / `makespan_full_delivery_*` 语义易被误读**：dsh 的 5/5 “full delivery”包含 4 个 cap 被杀的超时 run；`makespan_full_delivery_{min,median,max}` 会包含 180.04x / 600.08x 的 cap 截断墙钟。虽然 `analyze_project` 同时给出严格 `complete`/`makespan_complete` 与独立 `deadline_full_timeout_*` 字段和 notes，但字段名易被引用为“完整交付耗时”，与标准页“全局 cap 超时记为不完整/失败，不把 cap 当真实完成时间”有冲突风险；ranking 的 tie-break 也使用了 `full_delivery_count`（本次未改变名次）。**建议：不要用 `makespan_full_delivery` 做速度排名，或将字段改名/拆分。**
3. **`comparison.json` 滞后**：当前文件仍为 10:46 的 10m 1/5 preliminary 版本，与完整 5-repeat 原始结果、11:24 `analyze_project --no-write`、`report.md` 不一致；需重新生成 `comparison.json` 后再作为正式产物引用。
4. **报告与页面同步**：`report.md` 已含完整 5-repeat 正确数值并披露 SIGBUS 情况，但对 SIGBUS 的处理是“保留 complete/5/5”而非单列剔除；结果页在快照时仍是旧内容，需按新口径更新且旧逐题结果只标历史/旧协议。

## 5. 429 / rate-limit 污染核查

- 扫描全部 260 个运行日志/结果文件（`stdout.log`、`stderr.log`、antigravity/opencode 内部日志、`result.json`、`summary.json`），针对 `too many requests`、`rate limit`、`resource_exhausted`、`overloaded`、`HTTP 429`、`status 429`、`error code 429`、`quota_exceeded`、`insufficient_quota` 等模式：**0 命中**。
- 直接 grep `429` 的命中均为误匹配：pi 的 token 用量字段（`"input":429`）、时间戳/UUID/callId/数字编号，以及源码/测试/模型思考文本中的数字；无任何 429 HTTP 状态或限流错误。
- 结构化 JSON 错误事件核查：无 provider/API 级错误或重试记录；仅见模型自身工具错误（dsh 读不存在路径/补丁冲突、claude-code/pi 自测 bash 退出码 1 等），属正常执行过程。文本扫描 `401/403/5xx/unauthorized/invalid api key` 仅 1 条误匹配（模型思考 “no unauthorized modifications”）。
- `stderr` 均为无害提示：`[claude-code:unrecognized_model] {"model":"deepseek-flash"...}`、codex `Reading prompt from stdin...` 与 apply_patch 校验失败；无鉴权/限流报错。antigravity 10m r2 日志显示正常 Gateway streaming 请求持续到结束时 SIGBUS，无限流/429 记录。
- 结论：**本次 3m/10m 70 runs 无 429/rate-limit 污染证据**；并行运行下的资源/服务竞争仍属未单独控制的噪声因素，但未表现为 rate-limit 错误。

## 6. 一句话结论

独立复核确认：3m complete 统计为 opencode/claude-code/openworker 5/5、pi/antigravity 4/5、codex 3/5、dsh 1/5（严格 makespan 中位 33.270/40.449/65.608/44.269/98.521/175.244/140.682s）；10m 为 pi/opencode/claude-code/antigravity/openworker 5/5、codex 4/5、dsh 1/5（中位 253.741/157.413/333.043/343.083/322.591/396.361/489.349s），10 个 timeout 且 completeness=1.0 的 run 均正确记为 `complete=false` 且未混入严格 makespan，无 429/rate-limit 污染；主要差异是 `10m/r2/antigravity` 以 `returncode=-7` SIGBUS 却被计为 complete、`comparison.json` 仍是 10m 1/5 的滞后快照，以及 `makespan_full_delivery` 含 cap 截断墙钟的语义风险。
