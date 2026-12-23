# AIHub 30m 正交测评报告

> 后续更新：openworker 长 prompt 问题已修复（`PROJECT_TASKS.md` 回退）并重跑 k=5：均值 415.16s、complete 2/5、completeness 0.975；详见 `ops/aihub-openworker-30m/REPORT.md` 与共享 `aihub-openworker-30m-20261223/`。本报告原 openworker infra 段保留历史记录。（Harness 轴，固定 deepseek-flash，k=5）

日期 2026-12-23；数据根 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/`（原 6 臂）+ `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/`（修复后补跑），日志同前缀 `_full.log`；仅汇总 5 份 `summary.json` 齐全后的正式结果（r1 13:16 → tier 完成 15:20:28 +08:00）。

## 1. 正交口径与主指标

- **Harness 轴（本报告）**：固定模型 ModelHub `deepseek-flash`（max），只换 harness：`pi`、`opencode`、`claude-code`、`dsh`、`codex`、`antigravity`、`openworker`。**Model 轴（未出结论）**：固定 harness `dsh` 换模型，标准相同，**待统一重跑**；两轴不同时改变模型与 harness。
- **30m 正式主档**：bank-A 64 题（8 categories×8）作为**一个完整项目一次交付**（单项目约 30 分钟题量）；每（harness×repeat）独立工作区/HOME/进程组，不拆逐题沙箱/cgroup 或逐题 timeout，仅项目级 cap **1800s**；k=5；每 repeat 7 臂并行、repeat 间顺序。
- **整体交付耗时**：每次项目交付 wall-clock，**5 次全纳入**，超时在 cap 右删失标 `*`（cap 非实际完成时间）。**完整性**：独立 verifier 交付后逐题校验可见/隐藏测试与允许路径，`completeness`=通过/64，`完整/5`=64 题全过且 `returncode==0`、无超时/run_error。语义同 `ops/aihub-project/analyze_project.py`（`--root <根> --tiers 30m --out <json>`）。

## 2. 每臂整体交付耗时与完整性（30m，k=5）

| Harness | 均值(s) | r1–r5 明细(s) | 完整/5 | completeness 均值(min–max) | 失败/超时 |
| --- | ---: | --- | ---: | --- | --- |
| opencode | **518.02** | 430.8/425.3/540.5/504.8/688.8 | 3/5 | 0.991 (0.969–1.0) | log-summary r4；cli-tool-08 r4；feature-04 r5 |
| pi | 850.58 | 652.7/879.9/792.4/634.0/1293.9 | 4/5 | 0.997 (0.984–1.0) | log-summary r4 |
| antigravity | 916.43 | 841.9/787.6/727.1/1106.8/1118.8† | 4/5 | 0.997 (0.984–1.0) | bugfix-03 r2（†见 §4） |
| claude-code | 940.63 | 649.0/739.4/908.1/1368.4/1038.3 | 4/5 | 0.997 (0.984–1.0) | log-summary r3 |
| codex | 1021.65 | 638.8/816.7/1191.8/1330.3/1130.7 | 4/5 | 0.997 (0.984–1.0) | log-summary r4 |
| dsh | 1446.75* | 1073.4/1262.4/1679.7/1800.1*/1418.2 | 3/5 | 0.997 (0.984–1.0) | log-summary r2；超时 1（r4*，见下） |
| openworker（修复后补跑） | **415.16** | 421.0/385.6/400.2/438.6/430.4 | 2/5 | 0.975 | 80KB prompt 被 harness 拒绝→`PROJECT_TASKS.md` 短指针修复；8 题次失败，0 超时 |

`*` dsh r4 `timed_out=true`（1800.081s、rc=-9、交付快照 completeness=1.0、64/64）：**不计 strict 完整**，单列 deadline-full-timeout；均值含 cap 右删失，不能当实际完成时间。
† antigravity r5 为另一 worker 事后重跑替换值（1118.81s、64/64）；首轮为 882.83s、63/64（0.9844、`complete=false`、rc=0）。若保留首轮：均值 869.24s、完整 3/5、completeness 0.994。重跑已覆盖 r5 run 目录，首轮失败题 ID 不可回溯；本表按现有文件汇总并如实披露。quality：通过题 5.0，失败题 log-summary 4.67、bugfix-03 4.4、cli-tool-08 4.8、feature-04 4.25，openworker 0.7766 为未改动基线得分。

- 耗时序（含 openworker 修复后补跑）：openworker 415.16 < opencode 518.02 < pi 850.58 < antigravity 916.43 < claude-code 940.63 < codex 1021.65 < dsh 1446.75*；完整性：pi/claude-code/codex/antigravity 4/5，openworker 2/5，opencode 3/5，dsh 3/5（另 1 次 deadline-full timeout）。openworker 均值最低但完整仅 2/5；**无臂在耗时与完整性同时领先**，单题库 k=5、同机无隔离配额，**不宣称 SOTA 或跨档排名**。

## 3. 与历史/相邻口径边界（禁止混算）

- **旧 3m/10m 项目级**（`.../aihub-project-20261223`）：同协议但题量小（3m 8 题 cap 180s、10m 24 题 cap 600s），定位小档诊断，不与 30m 合并排名或外推。**旧 30m 五题库逐题**（`.../aihub-multibank-30m-20261222`，5 banks×64×k=5、11,200 episodes）：逐题协议（300s/题、4 worker/臂、28 并发、逐题 Wilson/交付对比排名），非整项目交付，仅历史/难度诊断。
- **旧 `harness.html` v035**（24 题 Terminal-Bench 类、六臂、k=3、effort=high、32 并发/16GB）与 **`model-compare` v006**（固定 dsh 0.3.0-rc.4、24 题×k=1、90 模型面、360 job）：仅历史参考，不作 Model 轴新结论。**100m/full**：100m 88 题、6000s 为已接受例外；full=full-tests Top 30（101,318 题）外部题库分桶，均不在本报告范围。

## 4. 异常归因、限制与证据

- **openworker 根因更正**：旧 5/5 rc=1（6–7s）是 80KB prompt 被 OpenWorker harness 拒绝，非 ModelHub API 故障；旧报告中的 proxy `model_not_found` 说法不准确；修复后单独同协议补跑 k=5（`PROJECT_TASKS.md` 短指针）得 415.16s/2/5/0.975/0 超时，见 `ops/aihub-openworker-30m/REPORT.md` 与共享 `aihub-openworker-30m-20261223/`；旧失败保留历史。
- **dsh r4**：SIGKILL（rc=-9），cap 时刻交付 64/64 通过但严格 `complete=false`，未计入 complete-only makespan。**antigravity r4/r5 重跑**：r4 首次 882.871s、r5 首次 882.833s，均因 antigravity CLI `--print-timeout 880s`（runner 参数）被截断；按异常/基础设施处理，分别整次重跑替换为 r4 1106.751s/rc0/64-64、r5 1118.805s/rc0/64-64，并重写 r4/r5 summary；r1–r3 未重跑；r4/r5 首轮 result.json 已被覆盖，原 r5 首轮 rc 无法从结果文件恢复（审计缺口），已在此披露；runner 已将 antigravity print-timeout 改为 1810s。
- **失败题归因**：多臂集中 `log-summary`（隐藏测试要求 message 去尾部空白、保留内部双空格，题面未文档化，属规范歧义，已列修订项）；`cli-tool-08`、`feature-04`、`bugfix-03` 为隐藏测试失败，均严格计入 completeness，未改题。
- **隔离/配额**：同机独立工作区/HOME/进程组，非容器/cgroup；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发；隐藏测试在同机数据根可读，依赖独立 verifier + 事后扫描（无越界证据，但无内核级隔离）。
- **样本/可观测性**：35 run = 单题库 bank-A 64 题×k=5×7 臂（有效能力样本 30 run），不构成跨题库/跨模型结论；`result.json` 无 harness 版本、prompt/manifest sha256、verify 耗时；超时 run 真实完成时间不可得。
- **证据**：`.../30m/r{1..5}/<arm>/result.json`（含 `task_results`/`verify_dir`）、`summary.json`（5/5）、openworker `stderr.log`、日志 `..._full.log` 与 `..._rerun_ag_r4/r5.log`；`ops/aihub-benchmark/run_project.py`、`verify.py`、`ops/aihub-project/analyze_project.py`；口径 `ai-content/aihub/standards/index.md`、`evaluation/harness|model-compare/index.md`；旧报告 `ops/aihub-project/report.md`、`ops/aihub-multibank/report.md`。
