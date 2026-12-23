# AIHub 项目级整档交付基准报告（3m / 10m，k=5，七臂）

日期：2026-12-23；工作根：`/hf3fs-jd/data/tmp/aihub-project-20261223/`；数据规模：3m 8 题×5 repeats×7 臂 + 10m 24 题×5 repeats×7 臂 = **70 个整项目交付 run、1,120 次交付后独立 verifier 校验**；全部 7 臂、k=5 均为正式/辅助结果，未排除任何臂。

## 1. 正式口径

- **交付单元是整个档位项目**：每个（harness×档位×repeat）一个独立项目工作区/HOME/进程组，一次交付 8（3m）或 24（10m）题；不按单题拆容器/沙箱/cgroup 或逐题 timeout，仅设档位级 cap（3m=180s、10m=600s）。
- **整体交付耗时（主指标）**：每个项目交付 run 从开始到进程结束的 wall-clock；**k=5 全部 run 纳入**，每臂报告 5 次均值和 5 次明细/范围；超时/未退出 run 在全局 cap 时刻**右删失**并标 `*`，cap 不是实际完成时间。
- **完整性（并列主指标）**：独立 verifier 交付后对产物快照逐题校验可见/隐藏测试、完整性/允许路径；`completeness=通过题数/计划题数`；`complete`=全部题 pass、完整性通过、`returncode==0`、未超时/无 run_error；报告 `完整/5` 与 completeness 均值/范围。
- **辅助指标**：`time_to_complete`（仅完整交付）、`completeness@deadline`、complete-only makespan、quality/失败明细。整体交付耗时与完整性并列看；不把 cap 或部分完成时间当成完整交付耗时，不宣称不完整/超时交付比完整交付更快。
- 旧逐题协议（逐题 300s、cgroup/目录、4 worker/臂、28 并发、5-bank 逐题排名）仅历史/诊断；旧 30m 五题库逐题结果不能冒充项目级结论。

## 2. 方法与环境

- 模型 ModelHub `deepseek-flash` max；7 臂：`pi`、`opencode`、`claude-code`、`dsh`、`codex`、`antigravity`、`openworker`；同日期/初始项目包/工具链/cap；每 repeat 7 臂并行，repeat 间顺序执行。
- 数据根 `/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A`；3m/10m 从同一 manifest 过滤 8/24 题；独立 verifier `ops/aihub-benchmark/verify.py`；运行器 `ops/aihub-benchmark/run_project.py`。
- 3m/10m 共享 `lru-cache`、`task3-migration-config`（10m 独立题 22/24），预先存在。
- 3m 运行 10:18:34–10:33:59；10m 运行 10:34:07–11:23:21（均为 2026-12-23 +08:00）；10m r2 antigravity 首次 SIGBUS 后整次重跑替换。

## 3. 每臂整体交付耗时与完整性

### 3m（8 题/项目，cap 180s，k=5）

| Harness | 整体交付耗时均值(s) | 5次整体交付耗时 r1–r5 (s) | 完整/5 | completeness 均值(min–max) | 超时 | 失败任务 |
| --- | ---: | --- | ---: | --- | ---: | --- |
| opencode | **33.44** | 33.27 / 40.39 / 31.91 / 33.42 / 28.21 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| claude-code | 46.33 | 72.64 / 28.21 / 54.43 / 40.45 / 35.91 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| pi | 52.10 | 64.22 / 45.79 / 42.75 / 36.22 / 71.53 | 4/5 | 0.975 (0.875–1.000) | 0 | log-summary r1 |
| openworker | 66.01 | 64.37 / 55.66 / 66.06 / 78.35 / 65.61 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| antigravity | 88.84 | 95.42 / 101.62 / 82.56 / 60.79 / 103.80 | 4/5 | 0.975 (0.875–1.000) | 0 | log-summary r4 |
| dsh | 172.17* | 180.05* / 180.04* / 180.05* / 140.68 / 180.05* | 1/5 | 1.000 (1.000–1.000) | 4 | 无 |
| codex | 175.54* | 175.24 / 164.06 / 180.05* / 180.05* / 178.30 | 3/5 | 1.000 (1.000–1.000) | 2 | 无 |

\* cap 右删失；含 * 的均值受 cap 影响，不能当实际完成时间。

### 10m（24 题/项目，cap 600s，k=5）

| Harness | 整体交付耗时均值(s) | 5次整体交付耗时 r1–r5 (s) | 完整/5 | completeness 均值(min–max) | 超时 | 失败任务 |
| --- | ---: | --- | ---: | --- | ---: | --- |
| opencode | **164.98** | 157.41 / 129.37 / 171.21 / 232.90 / 133.98 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| pi | 227.59 | 275.75 / 184.81 / 282.13 / 141.49 / 253.74 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| openworker | 328.72 | 513.44 / 323.08 / 322.59 / 172.14 / 312.35 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| antigravity | 334.24 | 343.08 / 213.43 / 319.56 / 387.45 / 407.66 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| claude-code | 341.07 | 386.87 / 259.97 / 292.84 / 333.04 / 432.61 | 5/5 | 1.000 (1.000–1.000) | 0 | 无 |
| codex | 389.38 | 396.72 / 386.44 / 396.00 / 370.29 / 397.46 | 4/5 | 0.992 (0.958–1.000) | 0 | bugfix-03 r2 |
| dsh | 577.93* | 600.08* / 600.08* / 489.35 / 600.08* / 600.08* | 1/5 | 1.000 (1.000–1.000) | 4 | 无 |

\* cap 右删失；含 * 的均值受 cap 影响，不能当实际完成时间。

## 4. 失败、超时与异常归因

- **超时**：3m dsh 4 次（r1/r2/r3/r5，wall≈180s，rc=-9）、codex 2 次（r3/r4，≈180s）；10m dsh 4 次（r1/r2/r4/r5，≈600s）；超时 run 的交付快照 completeness 均为 1.0，但按协议记 `complete=false`，cap 时刻只作右删失、不作实际完成时间。
- **3m log-summary 失败**：pi r1、antigravity r4 各 7/8（Q4.67）；hidden `test_message_spacing_preserved` 要求 message 去尾部空白并保留内部双空格，prompt/README 未文档化，属任务规范歧义；当前严格计入 completeness，未静默改题，已列题面修订项。
- **10m codex bugfix-03 r2**：23/24（Q4.4）；hidden `from_roman("M D")` 触发 `KeyError: ' '`，prompt/README 明确要求 unknown characters 抛 `ValueError`，属真实实现缺陷。
- **antigravity 10m r2 重跑**：首次 `returncode=-7`（SIGBUS）、24/24、213.433s；按标准异常样本不计 complete，已整次重跑替换为 `returncode=0`、213.433s、24/24；最终结果无异常退出；`run_project.py` 的 `complete` 已要求 `returncode==0`。
- **quality**：通过题 Q5.0；失败题 Q4.67（log-summary）或 Q4.4（bugfix-03）。

## 5. 结论

- 按**整体交付耗时均值（全部 5 次，含 cap 右删失）**：3m `opencode` 33.44s 最低，其后 claude-code 46.33s、pi 52.10s、openworker 66.01s、antigravity 88.84s、dsh 172.17s*、codex 175.54s*；10m `opencode` 164.98s 最低，其后 pi 227.59s、openworker 328.72s、antigravity 334.24s、claude-code 341.07s、codex 389.38s、dsh 577.93s*。
- 完整性并列：`opencode`、`claude-code`、`openworker` 两档均 5/5；`pi` 3m 4/5、10m 5/5；`antigravity` 3m 4/5、10m 5/5；`codex` 3m 3/5、10m 4/5；`dsh` 两档均 1/5（4 次超时）。`dsh`/`codex` 3m 的整体均值包含 cap，不能解读为真实更快；不完整/超时交付不宣称比完整交付更快。
- 本报告只覆盖 3m/10m 项目级数据，未给出 30m/100m/full 项目级结论；30m 旧逐题结果仅历史/诊断，30m 项目级正交 Harness 轴已完成（见 `ops/aihub-orthogonal/report.md` 与共享 `aihub-harness-30m-20261223/`；Model 轴固定 dsh 待统一重跑）；100m 6000s 为已接受例外，full 为外部 Top 30 分桶、尚未全量跑分。

## 6. 限制

- **隔离缺口**：本次为同机独立工作区/HOME/进程组，非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发；隐藏测试位于同机数据根可读，依赖独立 verifier 与事后扫描（70 个 stdout/stderr 扫描未发现 hidden_tests/429/越界）。
- **样本与任务**：3m 仅 8 题、10m 24 题；k=5；3m/10m 重叠 `lru-cache`、`task3-migration-config`；不扩展为跨档/全题库 SOTA。
- **可观测性**：`result.json` 记录 wall/rc/timed_out/tasks/verify 结果，但未完整记录 harness 版本、prompt/manifest sha256、verify 耗时；`verify.json` 未落盘，完整性依赖 verifier 结果与事后审计；cap 时刻为右删失，无法得到超时 run 的真实完成时间。
- **执行环境**：本机同 uid 并发、无容器网络/磁盘配额；需在未来加入容器/cgroup/网络隔离并重跑以提升公平性。

## 7. 证据

- 原始结果：`/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/{arm}/result.json`、`summary.json`；分析脚本 `ops/aihub-project/analyze_project.py`；聚合 `ops/aihub-project/comparison.json`（含 `overall_delivery_mean_s` 与 `overall_delivery_values`）。
- 独立复核：`ops/aihub-project/EVIDENCE_VERIFY.md`；审计与修复：`FINAL_AUDIT.md`、`FIX_RESOLUTION.md`、`RUNNER_REVIEW.md`；共享只读证据：`/hf3fs-jd/shared/aihub/aihub-project-20261223/`。
- 运行器/verifier：`ops/aihub-benchmark/run_project.py`、`verify.py`；口径见 [测评标准](https://docs.miaochunhui.cn/projects/opensource/aihub/standards/index.html)。
