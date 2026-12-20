---
title: AIHub 详细：数据共享
lead: 项目共享数据在 3FS /hf3fs-jd/shared/aihub/：root 所有、所有用户只读。先读 manifests/，复制到可写目录校验 sha256 后使用。
description: AIHub 数据共享：目录内容、读取/复制、sha256 校验、权限、更新申请、受限数据及与 GitLab/网页的关系。
asof: 2026-12-20
---

**所属总览。** [返回 AIHub 总览](../index.html) · [测评标准](../standards/index.html) · [全量测试](../standards/full-tests/index.html)

**一句话。** 共享数据在 3FS `/hf3fs-jd/shared/aihub/`，只读（属主 `root`，所有用户可读不可写）：先看 `manifests/`，复制到自己的可写目录并校验 `sha256` 后使用；更新只由数据维护者发布（GitLab Issue/MR）。

**发布状态。** 截至 2026-12-20，可用数据与校验值以 `ls /hf3fs-jd/shared/aihub/` 与 `manifests/` 为准；未出现项视为未发布，`Permission denied` 或空目录请联系维护者，勿改权限或绕过。

## 1. 目录内容

路径相对 `/hf3fs-jd/shared/aihub/`；带版本/日期的目录是冻结快照，修订优先新增目录并更新清单。

| 目录 | 内容、用途与边界 |
| --- | --- |
| `aihub-benchmark-30min-v1/` | 3m/10m/30m 共用：`manifest.json`、`tasks/`、校验报告、`runs/`；30m=fast 64 题（8 类×8），10m=24 题子集，3m=8 基础题；参考解 64/64。 |
| `aihub-benchmark-100m-v1/` | 100m 组合：88 题 = fast 64 + hard 24；`repeats=1`、1800s/题、6000s 上限；参考解 88/88；端到端未实跑。 |
| `aihub-benchmark-hard-v1/` | hard 24 题（8 类×3，多文件）；`repeats=2`、1800s/题、7200s 上限；参考解 24/24；DSH k=2 基线 44/48；已并入 100m，旧 `hard` 非顶层 tier。 |
| `aihub-benchmark-research-20261218/` | SOTA 调研报告与来源快照（`bench-*`、`sota-reports/` 含 `SHA256SUMS`）；见 [SOTA 标准与研究](../architecture/benchmarks/index.html)。 |
| `aihub-benchmarks-full-20261219/` | Top 10 题库与 `data/folded/` 镜像、`assets-manifest.json` 等；代码在 GitLab `mch/aihub-vendor:benchmarks/`；未全量跑分，受限项见第 4 节。 |
| `aihub-openworker-20261218/` | 实测报告与清洗后证据（`OPENWORKER_TEST_SUMMARY.md` 等）；已清洗：排除浏览器/桌面运行时、`node_modules`、代理脚本/日志与凭证；不含可运行安装包。 |
| `manifests/` | 文件清单/版本/来源/排除项、`SHA256SUMS` 或 `*.sha256`；**权威索引**：先看这里，与目录不一致时停用并联系维护者。 |

## 2. 读取、复制与 sha256 校验

共享区只读，可 `ls`/`less`/`cat`（先读 `manifests/README.md` 与各 `DATA_README.md`）；runner 写 `runs/`、`validate_dataset.py` 写校验报告，故运行/改写须在自己的可写目录（如 `$HOME/aihub-data/`）进行。按数据集复制后校验，`manifests/` 是校验真源。

```bash
D=/hf3fs-jd/shared/aihub
ls -la "$D/" "$D/manifests/"
export AIHUB_WORK="$HOME/aihub-data"    # 改成自己的可写目录
mkdir -p "$AIHUB_WORK"
cp -a "$D/aihub-benchmark-30min-v1" "$AIHUB_WORK"/
chmod -R u+w "$AIHUB_WORK/aihub-benchmark-30min-v1"
cd "$D" && sha256sum -c manifests/SHA256SUMS   # 清单名/路径基准见说明
sha256sum "$AIHUB_WORK/aihub-benchmark-30min-v1/manifest.json"
```

`OK` 才通过；单文件/复制件按清单值逐字比对；`FAILED`、缺失或路径不符时停用，记录路径、期望/实际值与时间并联系维护者，勿改清单或共享区。校验只证明与清单一致，不替代许可/受限判断（第 4 节）。

## 3. 权限与使用边界

- **权限。** 属主 `root:root`，普通用户只读：可列出、读取、复制，不可写入、删除、改名或改权限；模式以 `ls -ld /hf3fs-jd/shared/aihub` 为准（典型目录 `755`/文件 `644`，或更严 `555/444`）。勿 `chmod`/`chown`/`sudo`，勿写 `runs/`、缓存或 `__pycache__`（用 `python3 -B` 或 `PYTHONDONTWRITEBYTECODE=1`）。
- **边界。** 共享区仅由维护者以 root 发布，不是上传/备份区；个人实验、临时结果、未清洗源码与凭证不得写入；需发布按第 5 节申请。发现疑似密钥/凭证勿打开、复制或传播，停用并私下联系维护者；勿改共享文件权限/时间戳，引用时记录数据集、清单版本/日期与校验值。

## 4. 未包含与受限外部数据

仅发布可公开再分发或已获许可的数据；引用前核对上游条款，勿绕过 gated/登录/加密。

| 范围 | 状态与处理 |
| --- | --- |
| GAIA | HF gated（403）：不含题目数据（仅可能留 README），需自行申请。 |
| GPQA | HF gated；`data/gpqa/repo-data/` 仅公开 repo 的 CSV 部分，非完整 gated 数据。 |
| OSWorld / WebArena | OSWorld 仅 `evaluation_examples/` 配置（449 文件），VM 未镜像；WebArena 仅 config/`environment_docker`/media，站点资产未镜像。 |
| Terminal-Bench / τ²-bench | Terminal-Bench 仅代码/元数据，`tasks/` 未镜像；tau2-bench 仅 8 个数据文件；均非完整环境。 |
| 折叠题库与其它 | AgentBench、MiniWoB++、LiveCodeBench repo、Arena-Hard、Spider、HELM/BIG-bench repo/ToolBench 等超时或过大未镜像；已镜像项见 `data/folded/` 与 [全量测试](../standards/full-tests/index.html)。不含模型权重、vendor 账号/密钥/凭证、个人数据；旧 `/hf3fs-jd/data/tmp/` 未列入 `manifests/` 的不自动等于已共享。 |

## 5. 申请更新与联系数据维护者

**联系维护者。** `mch/ai_hub` 仓库维护者（GitLab `mch`，`mch@ai4everyone.top`；以仓库主页为准）以 root 发布/下架数据并更新清单；参与者无写权限。**申请更新：** 在 [`mch/ai_hub`](https://gitlab.ai4everyone.top/mch/ai_hub) 提 Issue（`[data-sharing] 数据集/动作`）或 MR，写明数据集/目标目录/动作与原因、影响范围，文件清单/大小/sha256、来源 URL 与 commit/tag、许可与 gated/受限/个人信息情况，验证命令与结果（`validate_dataset.py`、`sha256sum`、`--dry-run`）、期望时间与负责人。维护者审核来源/许可/脱敏/校验后以 root 发布（新版本优先、不原位覆盖），更新 `manifests/` 与页面变更记录；未列入 `manifests/` 视为未生效。凭证误入/安全事件勿公开贴出密钥，直接邮件维护者说明路径/时间，要求下架与轮换。

## 6. 与 GitLab 代码、网页文档的关系

**代码与页面源在 GitLab，数据与清单在 3FS 共享区。**

- **主仓：** `mch/ai_hub`（`main`）：页面 Markdown 源、生成器、`ops/aihub-benchmark/`（runner/verifier/validator、`tiers.json`）、变更记录；在线文档 `https://docs.ai4everyone.top/projects/opensource/aihub/` 由此生成。克隆 `ssh://git@192.168.1.206:2222/mch/ai_hub.git`；Web：[gitlab.ai4everyone.top/mch/ai_hub](https://gitlab.ai4everyone.top/mch/ai_hub)。
- **归档仓：** `mch/aihub-vendor`（`handoff-20261216` 分支）：`HANDOFF.md`、59 个竞品源码 `sources/`（`SOURCES.sha256`）、`verification/`、`research/`、代码快照 `benchmarks/`、`skills/` 镜像。克隆 `git clone -b handoff-20261216 ssh://git@192.168.1.206:2222/mch/aihub-vendor.git`；Web：[gitlab.ai4everyone.top/mch/aihub-vendor](https://gitlab.ai4everyone.top/mch/aihub-vendor)。
- **数据边界：** 评测任务、fixture、prompt、隐藏测试、原始结果、外部题库与大体积证据只在 3FS，不提交 GitLab；GitLab 只留代码、页面源与小型来源/校验清单。
- **旧路径与网页：** 既有页面、`tiers.json` 与 runner 默认值仍多引用 `/hf3fs-jd/data/tmp/<name>/`（历史证据根）；共享区是参与者只读入口。用共享副本跑基准请传 `--data-dir <副本>`（`--tier` 下 `AIHUB_BENCHMARK_DATA` 不覆盖 tier 的 `data_root`，`--data-dir` 优先；校验脚本会写数据根，先复制）。文档以 GitLab Markdown 生成页为准，数据以共享区 `manifests/` 为准；过期/缺失请按第 5 节提 Issue/MR，勿手改 HTML。
