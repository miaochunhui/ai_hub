---
title: AIHub 详细：参考架构与产品 · 30 分钟快速基准（v1）
lead: 历史参考：旧 30m 逐题快速基准（8 类×8 个去重任务、每任务 1 次）：基线 DSH headless/deepseek-flash，30 分钟硬上限，质量优先门控；不与当前 30m 项目级正交主档混算。
description: 历史参考 aihub-fast-30min-v1：旧 30m 逐题协议 64 个去重任务×1 次=64 episodes；DSH 实测 63/64 通过（98.44%）、makespan 1685.517s（28.09 分钟），质量门因 migration-04 隐藏测试失败。
asof: 2026-12-23
---

**历史协议说明（2026-12-23 更新）。** 本页是 2026-12-18 的旧 30m 逐题/质量门基线（64 题×1、120s/题、1800s cap）。当前五档 3m/10m/30m/100m/full 中，30m 为统一 64 题项目级正交主档（整体交付耗时+完整性、k=5、cap 1800s；固定 deepseek-flash 测评 harness；固定 dsh 模型轴待统一重跑），3m/10m 为小档诊断，100m 为 6000s 已接受超长例外，full 为外部 Top30 分桶（见 [测评标准](../../standards/index.html) 与 [测评结果](../../results/index.html)）。本页数据仅历史/参考。

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## 30 分钟快速基准（aihub-fast-30min-v1）

**目标。** 给 harness-of-harnesses 一个可在 **≤30 分钟**内跑完的回归基线：固定 DSH headless / `deepseek-flash`（`modelhub`）单配置，**8 类 × 8 个去重任务 = 64 个任务**，每任务 **1 次** = 64 episodes，顺序执行；单 episode 超时 **120s**，全局硬上限 **1800s（30 分钟）**。超过全局上限时剩余 episode 记为 `skipped`，质量门判为未通过，不会静默丢弃。

**为什么是 64 个任务而不是 8 个任务重复 8 次。** 重复同一批 8 个任务只增加同一任务的方差/pass^k 样本，不增加任务覆盖；对本基准“判断组合能否最快、最好完成任务”，任务多样性与覆盖优先。因此用 **8 类×8 个去重任务、每任务 1 次**：样本量从 8 个任务扩到 64 个任务。重复试验（pass^k、置信区间）应放到独立的更长统计评测轨道，而不是用重复替代 8 倍任务量。

**质量优先门。** 每个 episode 使用全新 git 工作区，执行后由独立 verifier 检查：可见测试、隐藏测试、protected 路径 SHA256 未变、只有 allowed_paths 被修改、`verdict=pass`、`quality_score=5.0`、无超时且 DSH exit 0。只有全部 64 个计划 episode 均通过质量门，速度指标才可比；成本与合规不设门。记录 Q、pass rate（每任务 1 次，不计算同任务 pass^k）、p50/p95、DHR(120s)、makespan，全部失败/超时/跳过计入分母。

**任务集。** 8 类各 8 个任务：bugfix、feature、migration、algorithm、data-processing、config-migration、data-structures、cli-tool。保留 8 个基础任务，新增 56 个任务；全部任务均为确定性 Python 小任务（无网络/第三方依赖），参考解验证 **64/64**：参考解可见+隐藏测试通过，原始 fixture 可见/隐藏测试按预期失败，protected 未改，改动均在 allowed_paths 内。

**DSH 实测（2026-12-18，run `baseline-64-20261218`，64 个去重任务 ×1 次）。** 64/64 episodes 全部执行；**63/64 通过（98.44%）**；makespan **1685.517s（约 28.09 分钟）**，在 1800s 硬上限内；total DSH 1585.414s；Q **4.995/5**；p50 **16.33s**，p95 **72.125s**，DHR(120s)=100%；0 超时、0 跳过、0 完整性违规。唯一失败 `migration-04` 经查为**隐藏测试缺陷**：`test_source_declares_new_names` 要求源码字面出现 `SERVICE_HOST`，但 prompt 只要求行为迁移；DSH 用动态 `f"SERVICE_{name}"` 实现并通过全部行为测试（可见 4/4、隐藏 8/9，quality 4.67）。已移除该白盒断言并重新校验 **64/64** 任务；定向重跑 `migration-04`（run `migration-04-fix-20261218`，1/1）通过质量门（Q 5.0，DSH 15.829s，makespan 17.189s）。原始完整 run 的 63/64 与质量门失败记录保留在 `runs/baseline-64-20261218/`；本轮未重新跑完整 64 任务。分类（原始 run）：bugfix、feature、algorithm、data-processing、config-migration、data-structures、cli-tool 各 8/8；migration 7/8。证据：3FS `runs/baseline-64-20261218/`、`runs/migration-04-fix-20261218/`、`baseline-64-report.md/.json`。

**六臂并行测试。** 参考 harness.html 的六臂在相同 64 个任务上的并行实测结果见 [六臂并行测试（v1）](../benchmark/sixarm/index.html)（6 臂×64 任务，384 episodes，总墙钟 733.559s，380/384 通过）。

**数据与代码分工。**

- **数据在 3FS**：`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`（`manifest.json`、64 个任务 fixture/prompt/隐藏测试/reference、`validation-report.json`、`data-manifest.json`、pilot/样本运行结果）；历史 SOTA 调研数据与来源快照在 `/hf3fs-jd/data/tmp/aihub-benchmark-research-20261218/sota-reports/`（含 SHA256SUMS）。GitLab 不存任务数据、prompt、隐藏测试或原始结果。
- **代码在 GitLab**：`ops/aihub-benchmark/`（`run_benchmark.py`、`verify.py`、`validate_dataset.py`、`README.md`）；旧首版 DSH 基线代码在 `ops/aihub-baseline/`，其任务与结果数据也在 3FS。

**用法。** `python3 ops/aihub-benchmark/run_benchmark.py`（默认读取 3FS manifest，执行 64 个任务 ×1 次=64 episodes，写入 3FS `runs/<run_id>/`）；`--dry-run` 查看计划；`--selftest` 自检；`python3 ops/aihub-benchmark/validate_dataset.py` 重新校验 64 个任务的参考解与数据。

**边界。** 这是快速回归/参考臂基准（E1/E2 之间的工程 baseline），不是完整统计 SOTA 门：64 个小型合成任务、每任务 1 次（无同任务 pass^k/方差）、单一模型/配置，不覆盖长时程、多 harness、多模型或公开 SOTA 锚点；完整门控与 E2–E4 证据要求见 [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html) 与 [DSH 评测基线（首版）](../baseline/index.html)。
