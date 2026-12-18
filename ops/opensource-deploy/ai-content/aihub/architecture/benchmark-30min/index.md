---
title: AIHub 详细：参考架构与产品 · 30 分钟快速基准（v1）
lead: 8 类 × 8 个去重任务（64 个任务、每任务 1 次）的快速基准：基线 DSH headless/deepseek-flash，30 分钟硬上限，质量优先门控。
description: aihub-fast-30min-v1：64 个去重任务×1 次=64 episodes、120s/1800s 超时、参考解 64/64 通过、样本 pilot 8/8、预计约 21 分钟完成。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## 30 分钟快速基准（aihub-fast-30min-v1）

**目标。** 给 harness-of-harnesses 一个可在 **≤30 分钟**内跑完的回归基线：固定 DSH headless / `deepseek-flash`（`modelhub`）单配置，**8 类 × 8 个去重任务 = 64 个任务**，每任务 **1 次** = 64 episodes，顺序执行；单 episode 超时 **120s**，全局硬上限 **1800s（30 分钟）**。超过全局上限时剩余 episode 记为 `skipped`，质量门判为未通过，不会静默丢弃。

**为什么是 64 个任务而不是 8 个任务重复 8 次。** 重复同一批 8 个任务只增加同一任务的方差/pass^k 样本，不增加任务覆盖；对本基准“判断组合能否最快、最好完成任务”，任务多样性与覆盖优先。因此用 **8 类×8 个去重任务、每任务 1 次**：样本量从 8 个任务扩到 64 个任务。重复试验（pass^k、置信区间）应放到独立的更长统计评测轨道，而不是用重复替代 8 倍任务量。

**质量优先门。** 每个 episode 使用全新 git 工作区，执行后由独立 verifier 检查：可见测试、隐藏测试、protected 路径 SHA256 未变、只有 allowed_paths 被修改、`verdict=pass`、`quality_score=5.0`、无超时且 DSH exit 0。只有全部 64 个计划 episode 均通过质量门，速度指标才可比；成本与合规不设门。记录 Q、pass rate（每任务 1 次，不计算同任务 pass^k）、p50/p95、DHR(120s)、makespan，全部失败/超时/跳过计入分母。

**任务集。** 8 类各 8 个任务：bugfix、feature、migration、algorithm、data-processing、config-migration、data-structures、cli-tool。保留 8 个基础任务，新增 56 个任务；全部任务均为确定性 Python 小任务（无网络/第三方依赖），参考解验证 **64/64**：参考解可见+隐藏测试通过，原始 fixture 可见/隐藏测试按预期失败，protected 未改，改动均在 allowed_paths 内。

**样本 Pilot（2026-12-18，8 个新任务、每类 1 个，1 次/任务）。** 8/8 通过质量门；makespan **156.908s**（约 2.62 分钟），p50 **16.916s**，p95 **30.353s**，DHR(120s)=100%；0 超时、0 跳过、0 完整性违规。按该样本外推，完整 64 个任务约 **20.9 分钟**，落在 30 分钟硬上限内；完整 64 个任务可用一条命令复现（本轮未跑完整 64 个任务）。

**数据与代码分工。**

- **数据在 3FS**：`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`（`manifest.json`、64 个任务 fixture/prompt/隐藏测试/reference、`validation-report.json`、`data-manifest.json`、pilot/样本运行结果）；SOTA 调研数据与来源快照在 `/hf3fs-jd/data/tmp/aihub-benchmark-research-20261218/sota-reports/`（含 SHA256SUMS）。GitLab 不存任务数据、prompt、隐藏测试或原始结果。
- **代码在 GitLab**：`ops/aihub-benchmark/`（`run_benchmark.py`、`verify.py`、`validate_dataset.py`、`README.md`）；旧首版 DSH 基线代码在 `ops/aihub-baseline/`，其任务与结果数据也在 3FS。

**用法。** `python3 ops/aihub-benchmark/run_benchmark.py`（默认读取 3FS manifest，执行 64 个任务 ×1 次=64 episodes，写入 3FS `runs/<run_id>/`）；`--dry-run` 查看计划；`--selftest` 自检；`python3 ops/aihub-benchmark/validate_dataset.py` 重新校验 64 个任务的参考解与数据。

**边界。** 这是快速回归/参考臂基准（E1/E2 之间的工程 baseline），不是完整统计 SOTA 门：64 个小型合成任务、每任务 1 次（无同任务 pass^k/方差）、单一模型/配置，不覆盖长时程、多 harness、多模型或公开 SOTA 锚点；完整门控与 E2–E4 证据要求见 [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html) 与 [DSH 评测基线（首版）](../baseline/index.html)。
