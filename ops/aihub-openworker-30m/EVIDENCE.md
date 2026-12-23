# OpenWorker 30m & Skills 10m 共享证据打包记录（2026-12-23）

写入范围：仅更新 `/hf3fs-jd/shared/aihub/` 下新增目录与共享根清单，并写 `/tmp/shared_updated` 与本文件；未修改其他 worker/root 负责的仓库文件，未修改结果/标准页面，未 git commit/push，未读取或打印密钥/凭证，未纳入任何 `home/` 或隐藏测试内容。

## 1. 等待完成标记

- `/tmp/openworker_30m_done`（`openworker 30m k=5 done`）与 `/tmp/skills_10m_done`（`skills 10m pilot done; A k=5; B k=1 (stopped after r1 due time)`）均已出现后才开始打包；所有数值均来自实际 `result.json` / `summary.json`，未补造 B 的 r2。
- 来源工作根：
  - `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/`（驱动全量日志另见 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223_full.log`）
  - `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`

## 2. 新增共享目录

### `/hf3fs-jd/shared/aihub/aihub-openworker-30m-20261223/`（27 文件，目录 555/文件 444，mch:mch）

- `30m/r1..r5/summary.json`（5 份）与 `30m/r1..r5/openworker/result.json`（5 份）：OpenWorker 单臂 30m bank-A 64 题、cap 1800s、k=5 结果。
- `runner/run_project.py`、`runner/run_sixarm.py`、`runner/owteams_shim.py`、`runner/verify.py`。
- `logs/full.log`（驱动全量日志）、`logs/openworker_r1..r5.stdout.log`（逐 run 完整 stdout）、`logs/openworker_r1..r5.stderr.log`（5 份均为 0 字节）。
- `report.md`、`comparison.json`（来自仓库 `ops/aihub-openworker-30m/`，原样纳入）。
- 关键事实：旧 5/5 rc=1 已诊断/修复为 OpenWorker harness 拒绝约 80KB 单次长 prompt（**非** ModelHub API 故障）；`owteams_shim.py` 将 prompt 原样写入 workspace `PROJECT_TASKS.md` 并发送短指针。修复后 5/5 `rc=0`、stderr 空、无 proxy 404，wall 385.586–438.596s（均值 **415.162s**，零超时），完整交付 **2/5**（r1/r4 均 64/64），累计 312/320 任务通过，completeness 均值 **0.97502**，mean quality 4.93122。
- 未纳入：`home/`、`workspace/`、`prompt.txt`、`baseline.json`、`verify/` 快照与任何密钥/凭证。

### `/hf3fs-jd/shared/aihub/aihub-skills-20261223/`（12 文件，目录 555/文件 444，mch:mch）

- `README.md`、`analysis.json`（30m bank-A 基线日志分析）、`compare_skills.py`、`comparison-10m.json`、`RESULTS_10M.md`、`SKILL_AUDIT.md`。
- `skills/`：`global/01-contract-and-scope.md`、`global/02-time-budget-and-batching.md`、`global/03-edge-cases-and-contracts.md`、`global/04-verify-before-finish.md`、`domains/checklists.md`、`pack.md`（注入包 sha256 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`）。
- 关键事实（真实数据，10m 诊断档）：`A_base` n=5、均值 wall 246.302s；`A_skill` n=5、均值 wall 236.912s（表观 -9.39s / -3.8%，统计上不可确认）；`B_base` n=1、600.079s（cap 右删失、timed_out/complete=false、任务 24/24）；`B_skill` n=1、488.662s（complete=true、24/24）。B 计划 k=5 但仅完成 r1，`B_base/r2` 与 `B_skill/r2` 仅有部分目录（无 `result.json`）已排除、未补造。10m 为诊断档，不外推正式 30m 主档；无 hidden 答案/密钥。

## 3. 共享根更新

- `/hf3fs-jd/shared/aihub/README.md`：目录表新增上述两目录说明（含 B 仅 k=1、openworker 修复后口径）。sha256 `39f648de8a4fa4b623a27657130410edfafbdf4cdcddb027ad24633375de994f`。
- `/hf3fs-jd/shared/aihub/MANIFEST.json`：`dirs` 新增 `aihub-openworker-30m-20261223`、`aihub-skills-20261223` 两项，`updated` 保持 `2026-12-23`。sha256 `ca2d25da4ff6760ffa1e4cda63b932f5b813f89441a8e59dce125c960778e5c5`。
- `/hf3fs-jd/shared/aihub/manifests/SHA256SUMS`：重算 README/MANIFEST 并追加两个新目录全部 39 个文件条目，共 **833** 条。`cd /hf3fs-jd/shared/aihub && sudo -n sha256sum -c manifests/SHA256SUMS` 结果 **833/833 OK，0 FAILED**。sha256 `d74c3f6835572a4ac56ed3a983af02f8d2fe6c0e26894a7e45ba999bd3493f11`。
- 权限保持：共享根文件 `README.md`/`MANIFEST.json`/`manifests/SHA256SUMS` 为 `root:root 444`；新增目录 `mch:mch 555`、文件 `mch:mch 444`；共享根保持只读 `root:root 555`。
- 敏感项检查：两个新目录无 `home`/`workspace`/`*key*`/`*token*`/`*.env`；openworker 逐 run stdout/stderr 与 skills 日志密钥样式扫描 0 命中；stdout 无 `hidden` 命中。

## 4. 完成标记

- `/tmp/shared_updated` 已写入（包含本次打包摘要、目录计数与 SHA 校验结果）。
