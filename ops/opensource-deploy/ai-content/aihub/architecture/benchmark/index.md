---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 4 档按 DSH 运行时间分级（3m / 10m / 30m / 100m）与 SOTA 标准、快速基准、六臂并行测试、DSH 评测基线的统一入口。
description: AIHub Benchmark 入口：4 档 DSH 运行时间基准 3m/10m/30m/100m（L0–L3），SOTA 标准、30 分钟基准、六臂并行测试、hard 任务包与交叉验证。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## Benchmark

## 分级与短名

族名 `aihub-bench`。4 档按 **DSH 单臂顺序运行时间** 命名：`3m` / `10m` / `30m` / `100m`（`L0–L3` 与 `smoke`/`quick`/`fast`/`deep` 为别名；旧 `hard` 24 题任务包已并入 `100m`）。注册表 `ops/aihub-benchmark/tiers.json`，用 `--list-tiers` 查看。

| 短名 | 目标 DSH 时间 | 规模与协议 | 实测/估算 | 用法 |
| --- | --- | --- | --- | --- |
| `3m` | 3 分钟 | 8 个基础任务（每类 1 个）×1；120s/episode、180s 上限 | DSH 实测 makespan **149.469s（2.49 分钟）** | `--tier 3m`（别名 `smoke`） |
| `10m` | 10 分钟 | 24 个 fast 子集任务（8 类×3）×1；120s/episode、600s 上限 | 按历史 DSH 单题耗时合计 540s + 开销估算 **≈578s（9.63 分钟）** | `--tier 10m`（别名 `quick`） |
| `30m` | 30 分钟 | 64 个 fast 任务（8 类×8）×1；120s/episode、1800s 上限 | DSH 实测 makespan **1685.517s（28.09 分钟）** | `--tier 30m`（别名 `fast`/`standard`） |
| `100m` | 100 分钟 | 88 个任务 = fast 64 + hard 24；1800s/episode、6000s 上限 | 分量实测合计 5651.8s（94.2 分钟），估算 makespan ≈95–99 分钟；**未端到端实跑** | `--tier 100m`（别名 `deep`） |

数据根：`3m`/`10m`/`30m` 复用 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`；`100m` 使用 `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/`（由 fast 64 + hard 24 复制组成，参考解 88/88 校验通过）。`3m` 已在 DSH 实测 8/8、Q 5.0、149.469s；`30m` 为既有 DSH 28.09 分钟基线；`10m` 与 `100m` 时间来自实测分量校准/估算，尚未做完整单臂端到端 DSH 运行。原 L2 hard 24 题的 k=2 DSH 基线（44/48、91.67%）保留在 [L2 Hard 与 DSH 实测](./hard/index.html)，该 24 题任务包现作为 `100m` 档组成部分。

本页是 AIHub 评测基准的统一入口，详细内容按下列子页展开。调研/任务/原始结果数据存放在 3FS；runner、verifier 与标准文档代码在 GitLab（`ops/aihub-benchmark/`、`ops/aihub-baseline/`、`ops/aihub-benchmarks/`）。

- [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html)：SOTA agent benchmark 地图与 harness-of-harnesses 判据——质量硬门 + 配对质量非劣 + 最短交付 T\*；含证据等级 E0–E5。
- [30 分钟快速基准（aihub-fast-30min-v1）](../benchmark-30min/index.html)：8 类 × 8 个去重任务 = 64 个任务、每任务 1 次 = 64 episodes，单 episode 120s、全局 1800s 硬上限；DSH headless/deepseek-flash 基线：原始完整 run 64/64 执行、63/64 通过（98.44%）、makespan 1685.517s（28.09 分钟）；唯一失败 migration-04 经查为隐藏测试字面 token 断言过严（已移除并重校验 64/64，定向重跑 migration-04 通过、Q 5.0）；原始 run 质量门记录保留为失败；参考解验证 64/64 通过。
- [六臂并行测试（aihub-fast-30min-v1）](./sixarm/index.html)：pi、opencode、claude-code、dsh、codex、antigravity 并发跑 64 个去重任务；384 episodes，总墙钟 733.559s（12.23 分钟），380/384 通过。
- [六臂交叉验证（AIHub vs harness.html v032）](./sixarm/crossvalidation/index.html)：原始 JSON 核验与排序差异解释——任务集/协议/超时/版本/测量伪影；不作跨基准排名。
- [DSH 评测基线（首版）](../baseline/index.html)：3 个编码任务的 E1 参考臂（总墙钟 38.672s，3/3 通过；不构成“最快/更好”结论）。

**当前状态。** 现有证据仍是快速参考臂（E1）；要声明“质量优先的最短交付”，需按质量标准补齐 E2–E4：固定公开 benchmark 锚点、≥2 harness 经 AIHub 控制面真实 provider 配对、独立 verifier 执行与配对交付时延试验。
