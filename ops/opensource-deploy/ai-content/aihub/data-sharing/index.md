---
title: AIHub 详细：数据共享
lead: 项目共享数据统一放在 3FS `/hf3fs-jd/shared/aihub/`，所有用户可读不可写；说明目录、获取/复制、校验、权限、边界与更新流程。
description: AIHub 数据共享：3FS 只读共享目录、内容、获取与校验、权限边界、更新申请。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [测评标准](../standards/index.html) · [全量测试](../standards/full-tests/index.html)

**入口。** `/hf3fs-jd/shared/aihub/`。共享根 `root:root` 555；数据目录/文件属主 `mch`，目录 555、文件 444/555，**所有用户只读**。旧 `/hf3fs-jd/data/tmp/<name>` 为兼容链接；新使用走共享路径。先读 `README.md`、`manifests/MANIFEST.json`、`manifests/SHA256SUMS`。

## 目录内容

- `aihub-benchmark-30min-v1/`：3m/10m/30m 共用 `manifest.json`、`tasks/`、校验报告与 `runs/`（七款 harness k=3、稳定性、mesh MVP、OpenWorker）；30m=64 题、10m=24 题、3m=8 题。
- `aihub-benchmark-100m-v1/`：100m 组合 88 题（fast 64+hard 24）`manifest.json`/`tasks/`/`validation-report.json`；`aihub-benchmark-hard-v1/`：hard 24 题与 k=2 基线报告。
- `aihub-benchmark-research-20261218/`：SOTA benchmark 调研报告/来源快照；`aihub-benchmarks-full-20261219/`：外部题库镜像 `data/{mmlu,mmlu-pro,swe-bench,aime,humaneval,gpqa,osworld,webarena,terminal-bench,tau2-bench,gaia,folded}/` 与 `assets-manifest.json`（代码在 GitLab `mch/aihub-vendor:benchmarks/`）。
- `aihub-openworker-20261218/`：OpenWorker 证据/脚本/源码；凭证 token 与 browser 运行时已移出，`node_modules` 不共享；`aihub-skills-full-20261219/`：skills 元数据（代码在 GitLab `mch/aihub-vendor:skills/`）。
- `aihub-skills-test-20261220/`：Skills 系统化测试证据（静态评估、pilot1/pilot2 原始结果、工程评估、测试计划与日志）；只读。
- 历史/工具目录：2026-12-04 起各阶段调研、同步、基线、适配器、mesh、skills、harness 与 A4 证据（原目录名/只读）。
- 历史目录：`aihub-mesh-10m/30m-20261220/21`、`aihub-skills-full-20261221`、`aihub-harness-highstar/useful-20261221`、`aihub-multibank-30m-20261222`、`aihub-fair300-20261221` 等为各阶段历史证据（只读）。
- `aihub-project-20261223/`：2026-12-23 项目级整档交付证据（3m cap 180s、10m cap 600s；7 臂×k=5；整体交付耗时按全部 run，超时 cap 右删失；完整性并列）；只读；结果见 [测评结果](../results/index.html)。
- `aihub-model-opencode-20261223/`：2026-12-23 固定 harness opencode 的 4 模型 30m 证据（k=5；GPT-6.2-Sol 329.50s/1.0000、Flash 354.86s/0.9969、V4-Flash 380.28s/0.9938、GPT-6.3-Astra 387.61s/1.0000）；含重跑披露；只读。
- `aihub-openworker-30m-20261223/`：openworker 30m 修复后重跑证据（长 prompt → PROJECT_TASKS.md；k=5、415.16s/2/5/0.975；旧 rc=1 保留历史）。
- `aihub-skills-20261223/`：Soft Skills 日志提炼/反死记硬背审计/10m A/B 证据（A k=5 -3.8% 噪声、B held-out k=1）。
- `aihub-harness-30m-20261223/`：2026-12-23 30m 正交 Harness 轴（固定 deepseek-flash）项目级整档交付证据（bank-A 64 题、cap 1800s、7 臂×k=5=35 run，含 summary/result、comparison、report、runner、日志与 EVIDENCE_MANIFEST）；openworker 旧 5/5 rc=1 为长 prompt 被 harness 拒绝（非 ModelHub API 故障），已修复重跑并见 `aihub-openworker-30m-20261223/`；dsh r4 超时但 64/64 单列；antigravity r4/r5 重跑已披露。
- `manifests/`：`MANIFEST.json`、`benchmarks-assets-manifest.json`、`skills-manifest.json`、`SHA256SUMS`（**权威索引**）。

## 获取、复制与校验

```bash
D=/hf3fs-jd/shared/aihub
ls -la "$D/" "$D/manifests/"
export AIHUB_WORK="$HOME/aihub-data"   # 可写副本
mkdir -p "$AIHUB_WORK"
cp -a "$D/aihub-benchmark-30min-v1" "$AIHUB_WORK"/
chmod -R u+w "$AIHUB_WORK/aihub-benchmark-30min-v1"   # 副本可写
cd "$D" && sha256sum -c manifests/SHA256SUMS
```

- 共享区只读；运行基准或改数据请复制到自己的可写目录，并传 `--data-dir <副本>`。
- `SHA256SUMS` 覆盖 manifests、README/MANIFEST、各数据根关键 manifest/report 与外部题库 `data/`；原始 runs/ 与 OpenWorker 运行产物未逐一哈希。校验 `OK` 才通过；不符时停用并联系维护者。
- 只读环境运行 Python 加 `python3 -B` 或设 `PYTHONDONTWRITEBYTECODE=1`；不要写 `runs/`、缓存或 `__pycache__`。

## 权限、边界与缺口

- **权限：** 所有人只读；勿改权限或绕过；仅维护者以 root 发布，不是上传区。
- **不含：** 模型权重、API 密钥、凭证、个人数据；OpenWorker token 已移出；`browser` 运行时已移出（A4 工具在 `aihub-a4-browser/`）；`node_modules` 不共享；唯一未共享 aihub-* 为 `/hf3fs-jd/data/tmp/aihub-private-quarantine-20261220/`（root-only 600/700，含凭证隔离，因安全保留私有）。
- **受限/缺口：** GAIA/GPQA HF gated（GAIA 仅 README，GPQA 公开 CSV 已解压）；OSWorld 仅配置（VM 未镜像）；WebArena config/environment_docker/media（站点运行资产未镜像）；Terminal-Bench 代码/元数据（完整 tasks/ 未镜像）；τ²-bench 部分数据 8 文件；折叠题库 BFCL、SWE-bench Pro、BIG-bench、LiveCodeBench/RepoBench/CodeContests/MT-Bench（部分仅 README）、GSM8K、MATH-500、MBPP 等已镜像，大体积/超时项未镜像。许可/条款由使用者核对；详见 [全量测试](../standards/full-tests/index.html)。
- **代码/页面：** 在 GitLab `mch/ai_hub`、`mch/aihub-vendor`（benchmark/skills）；数据只在 3FS 共享区；旧 `/hf3fs-jd/data/tmp/...` 为兼容链接，新文档走共享路径。

## 更新与联系

需要新增/更新数据：在 [mch/ai_hub](https://gitlab.ai4everyone.top/mch/ai_hub) 提 Issue/MR（标题 `[data-sharing] 数据集/动作`），写明目标目录、来源/commit、许可、文件清单与 sha256、影响范围、验证命令。维护者审核后以 root 发布并更新 `manifests/`；未列入 `manifests/` 视为未发布。
