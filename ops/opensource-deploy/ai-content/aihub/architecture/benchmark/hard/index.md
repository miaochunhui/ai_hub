---
title: AIHub 详细：参考架构与产品 · Hard 基准与 DSH 历史实测（已并入 100m）
lead: 24 个多文件/多步任务（8 类×3），k=2，DSH 0.3.0-rc.4 + modelhub/deepseek-flash effort max 实测：44/48 通过（91.67%），总墙钟 1182.022s（19.70 分钟）。
description: 历史参考：旧 L2 hard 基准（已并入 100m）24 个多文件/多步任务，DSH deepseek-flash max k=2 并行实测 44/48（91.67%）；质量均值 4.76；p50 141.519s；两个 cli 任务持续失败；高于 40–80% 校准目标，需加深。
asof: 2026-12-23
---

**说明（2026-12-23 更新）。** 运行时体系为五档 `3m` / `10m` / `30m` / `100m` / `full`：30m 为统一 64 题项目级正交主档（整体交付耗时+完整性、k=5、cap 1800s）；3m/10m 为小档诊断；100m（88 题=fast 64+hard 24）保留 6000s 已接受超长例外；full 为 full-tests Top 30 外部题库分桶。本页 24 个 hard 任务包已并入 100m 档；本页 DSH k=2 基线（44/48、91.67%）为历史/参考，不与当前项目级主档混算。

**所属总览。** [返回 AIHub 总览](../../../index.html) · [参考架构与产品](../../index.html) · [Benchmark](../index.html)

## 旧 L2 Hard 基准与 DSH 实测（aihub-hard-v1，已并入 100m）

**数据集。** 24 个多文件/多步任务 = 8 类 × 3（bugfix、feature、migration、algorithm、data-processing、config-migration、data-structures、cli-tool）；3FS 数据根 `/hf3fs-jd/data/tmp/aihub-benchmark-hard-v1/`；`manifest.json`：repeats=2、per-episode timeout 1800s、global cap 7200s。参考解验证 24/24 通过；fixture 按预期失败；protected 未改、仅 allowed_paths。

**实测协议。** run `dsh-hard-baseline-k2-20261219-final`；DSH 0.3.0-rc.4，profile headless；provider modelhub，model deepseek-flash，reasoningEffort max；24 任务 × k=2 = 48 episodes；8 个 DSH worker 并行（每 episode 独立工作区与临时 HOME，HOME 路径含 repeat）；单 episode 超时 1800s、全局上限 7200s；独立 verifier 检查可见/隐藏测试、protected 与 allowed_paths；成本/合规不设门。

**结果。**

| 指标 | 实测 |
| --- | ---: |
| 计划/执行 | 48 / 48 |
| 通过 / 失败 | **44 / 4**（通过率 **91.67%**） |
| quality 均值 | 4.7604 / 5 |
| 严格质量门 | 未通过（4 个失败 episode） |
| 总墙钟 / 臂跨度 | 1182.022s（19.70 分钟） / 1172.928s |
| p50 / p95 | 141.519s / 370.928s |
| DHR(120s) | 37.5% |
| 超时 / run error / verifier error | 0 / 0 / 0 |

**分类（每类 3 题×k=2=6 episodes）。** algorithm、bugfix、config-migration、data-processing、data-structures、feature、migration 均 6/6；**cli-tool 2/6**。

**失败。** `cli-tool-hard-02` 两次重复均隐藏测试失败（quality 4.25，可见 9/9）；`cli-tool-hard-03` 两次均可见+隐藏失败（quality 0.0，`packctl/cli.py` 的 `main` 仍为 `NotImplementedError`）。其余 22 个任务两次重复均通过。

**校准判断。** 观测通过率 91.67% **高于 hard 档 40–80% 目标**：该旧 hard 档对 DSH 偏容易，但有 2 个 cli 任务稳定失败（k=2 两次都失败，提供区分信号）；需进一步加深/重校准后再作为区分度排名档。该结果是基线测量，不作排名。

**无效尝试。** 早期 run `dsh-hard-baseline-k2-20261219` 因 `run_sixarm.py` 的临时 HOME 未含 repeat、并发 k=2 重复共享 DSH_HOME 出现 MISSING_CREDENTIAL/ENOENT，已判定无效；已在 GitLab `run_sixarm.py` 修复 HOME 路径包含 repeat。`dsh-hard-baseline-k2-20261219-rerun` 中断仅 3 episodes。仅 `...-final` 有效。

**数据与代码。** 运行产物：3FS `/hf3fs-jd/data/tmp/aihub-benchmark-hard-v1/runs/dsh-hard-baseline-k2-20261219-final/`；报告 `hard-baseline-k2-report.md/.json`；代码 GitLab `ops/aihub-benchmark/`；历史 hard 任务包运行命令：`--data-dir /hf3fs-jd/data/tmp/aihub-benchmark-hard-v1`；历史 hard 包已并入 100m，五档见 [Benchmark 入口](../index.html)。

**边界。** 本页为旧逐题历史协议参考，不参与当前 30m 项目级正交主档；单一模型/配置；8 并行 worker；k=2；24 任务；无置信区间/排名；质量门失败时速度仅诊断；成本/合规不设门；校准目标未达需加深。
