---
title: AIHub 详细：数据共享
lead: 项目共享数据统一放在 3FS `/hf3fs-jd/shared/aihub/`，所有用户可读不可写；说明目录、获取/复制、校验、权限、边界与更新流程。
description: AIHub 数据共享：3FS 只读共享目录、内容、获取与校验、权限边界、更新申请。
asof: 2026-12-20
---

**所属总览。** [返回 AIHub 总览](../index.html) · [测评标准](../standards/index.html) · [全量测试](../standards/full-tests/index.html)

**入口。** `/hf3fs-jd/shared/aihub/`。共享根 `root:root` 555；各数据目录/文件属主 `mch`，已设为目录 555、文件 444/555——**所有用户可读，不可写、删、改名**。旧路径 `/hf3fs-jd/data/tmp/<name>` 现为兼容符号链接；新使用请走共享路径。先读 `README.md`、`manifests/MANIFEST.json` 与 `manifests/SHA256SUMS`。

## 目录内容

- `aihub-benchmark-30min-v1/`：3m/10m/30m 共用 `manifest.json`、`tasks/`、校验报告与 `runs/`（七款 harness k=3、稳定性、mesh MVP、OpenWorker）；30m=64 题、10m=24 题、3m=8 题。
- `aihub-benchmark-100m-v1/`：100m 组合 88 题（fast 64+hard 24）`manifest.json`/`tasks/`/`validation-report.json`；`aihub-benchmark-hard-v1/`：hard 24 题与 k=2 基线报告。
- `aihub-benchmark-research-20261218/`：SOTA benchmark 调研报告/来源快照；`aihub-benchmarks-full-20261219/`：外部题库镜像 `data/{mmlu,mmlu-pro,swe-bench,aime,humaneval,gpqa,osworld,webarena,terminal-bench,tau2-bench,gaia,folded}/` 与 `assets-manifest.json`（代码在 GitLab `mch/aihub-vendor:benchmarks/`）。
- `aihub-openworker-20261218/`：OpenWorker 证据/脚本/源码；凭证 token 与 browser 运行时已移出，`node_modules` 不共享；`aihub-skills-full-20261219/`：skills 元数据（代码在 GitLab `mch/aihub-vendor:skills/`）。
- `aihub-skills-test-20261220/`：Skills 系统化测试证据（静态评估、pilot1/pilot2 原始结果、工程评估、测试计划与日志）；只读。
- 历史/研究与工具目录：`aihub-competitive-research-20261204/`、`aihub-competitor-sync-20261217/`、`aihub-dsh-baseline-20261218/`、`aihub-p0-adapters-20261217/`、`aihub-p1-20261217/`、`aihub-page-integration-20261205/`、`aihub-repo-sync-20261204/`、`aihub-research-20261204/`（证据/日志/staging）与 `aihub-a4-browser/`（A4 Chromium 只读执行工具）。
- `aihub-mesh-10m-20261220/`：两层架构标准 10m 实测与 SOTA pi 同协议对比证据（`report.md`、`comparison.json`、`runs/`、运行日志）。
- `aihub-mesh-30m-20261221/`：两层架构 pi child 标准 30m 实测与 SOTA pi 同协议对比证据（`report.md`、`comparison.json`、`runs/`、日志）。
- `aihub-skills-full-20261221/`：18 个跟踪仓库全量 skills 清单/校验（归档 tar.gz 在 GitLab `mch/aihub-vendor:skills/`，commit `dd2c206`）。
- `aihub-harness-highstar-20261221/`：高星 harness/agent 框架扩展元数据（新增 19 个，累计 78 个 scoped sources；归档 tar.gz 在 GitLab `mch/aihub-vendor:sources/` commit `a897d5a`）。
- `aihub-harness-useful-20261221/`：交付效率工具/UI/应用/技能 + OpenWorker 统一归档元数据（新增 24 GitHub + OpenWorker；累计 103 个 sources；归档在 GitLab `mch/aihub-vendor:sources/` commit `181f44a`）。
- `aihub-multibank-30m-20261222/` 与 `aihub-30m-banks-20261222.tar.gz`：30m 五题库（A–E 各 64 题，validator 64/64）与 k=5 结果证据（25 run、11,200 episodes、报告/comparison/validation/logs；只读）。
- `aihub-fair300-20261221/`：2026-12-22 k=5 正式公平重测证据（七臂 10m/30m×k=5，300s 安全超时，Wilson 95% CI 下界≥95% 可靠性门槛，所有 7 臂纳入；`report.md`、`comparison.json`、10 个 run 的 `summary.json`/`results.jsonl` 与日志；只读；工作根 `/hf3fs-jd/data/tmp/aihub-fair300-20261221/` 保留完整 episode 目录）。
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
- **不含：** 模型权重、API 密钥、凭证、个人数据；OpenWorker token 已移出；`browser` 运行时移出 OpenWorker（A4 工具在 `aihub-a4-browser/`）；`node_modules` 不纳入共享；唯一未纳入共享的 aihub-* 是 `/hf3fs-jd/data/tmp/aihub-private-quarantine-20261220/`（root-only 600/700，含凭证隔离文件，因安全原因保留私有）。
- **受限/缺口：** GAIA HF gated（仅 README）；GPQA HF gated（公开 repo CSV 已解压）；OSWorld 仅任务配置（VM 未镜像）；WebArena config+environment_docker+media（站点运行资产未镜像）；Terminal-Bench 代码/元数据（完整 tasks/ 未镜像）；τ²-bench 部分数据 8 文件；折叠题库中 BFCL、SWE-bench Pro、BIG-bench、LiveCodeBench/RepoBench/CodeContests/MT-Bench（部分仅 README）、GSM8K、MATH-500、MBPP 等已镜像，大体积/超时项未镜像。外部题库许可与条款由使用者核对；详见 [全量测试](../standards/full-tests/index.html)。
- **代码/页面：** 在 GitLab `mch/ai_hub`、`mch/aihub-vendor`（benchmark/skills）；数据只在 3FS 共享区；旧 `/hf3fs-jd/data/tmp/...` 为兼容链接，新文档走共享路径。

## 更新与联系

需要新增/更新数据：在 [mch/ai_hub](https://gitlab.ai4everyone.top/mch/ai_hub) 提 Issue/MR（标题 `[data-sharing] 数据集/动作`），写明目标目录、来源/commit、许可、文件清单与 sha256、影响范围、验证命令。维护者审核后以 root 发布并更新 `manifests/`；未列入 `manifests/` 视为未发布。
