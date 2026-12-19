---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 分级基准（smoke / fast / hard / sota）与 SOTA 标准、30 分钟快速基准、六臂并行测试、DSH 评测基线的统一入口。
description: AIHub Benchmark 入口：短名分级 smoke/fast/hard/sota（L0–L3）、SOTA 调研与标准、30 分钟基准、六臂并行测试与交叉验证。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## Benchmark

## 分级与短名

族名 `aihub-bench`。短名为小写单词，`L0–L3` 可作别名；注册表在 `ops/aihub-benchmark/tiers.json`，用 `--list-tiers` 查看。

| 短名 | 级别 | 状态 | 规模与用途 | 用法 |
| --- | --- | --- | --- | --- |
| `smoke` | L0 | 可用 | 8 个基础任务（每类 1 个）×1；120s/episode、600s 上限；快速冒烟/管线验证（约 2–4 分钟/单臂） | `run_benchmark.py --tier smoke`；六臂 `run_sixarm.py --tier smoke` |
| `fast` | L1 | 可用 | 64 个去重任务（8 类×8）×1；120s/episode、1800s 上限；快速回归/分诊，**不作区分度排名** | `--tier fast`（即当前 `aihub-fast-30min-v1`） |
| `hard` | L2 | 可用 | 24 个多文件/多步任务（8 类×3）；k=2、1800s/episode、7200s 上限；参考解 24/24 验证；DSH deepseek-flash max k=2 实测 **44/48（91.67%）**，高于 40–80% 目标需加深 | `--tier hard`；详见 [L2 Hard 与 DSH 实测](./hard/index.html) |
| `sota` | L3 | 规划中 | 公开/SOTA 锚点（如 24 个 Terminal-Bench 类难题），固定版本与协议，k≥2 | 尚未构建 |

`smoke` 已用 DSH 实测：8/8 通过、Q 5.0、makespan 149.469s（约 2.49 分钟，run `tier-smoke-20261218`）；`fast` 即 64 任务快速基准（六臂并行 733.559s）。

短名直接用于 `--tier <name>` 和 run id；`smoke` 与 `fast` 复用 3FS 数据根 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`（`smoke` 取 8 个基础任务子集），`hard` 使用 `/hf3fs-jd/data/tmp/aihub-benchmark-hard-v1/`，`hard`/`sota` 名称已预留，后续数据就绪后无需改名。

本页是 AIHub 评测基准的统一入口，详细内容按下列子页展开。调研/任务/原始结果数据存放在 3FS；runner、verifier 与标准文档代码在 GitLab（`ops/aihub-benchmark/`、`ops/aihub-baseline/`、`ops/aihub-benchmarks/`）。

- [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html)：SOTA agent benchmark 地图与 harness-of-harnesses 判据——质量硬门 + 配对质量非劣 + 最短交付 T\*；含证据等级 E0–E5。
- [30 分钟快速基准（aihub-fast-30min-v1）](../benchmark-30min/index.html)：8 类 × 8 个去重任务 = 64 个任务、每任务 1 次 = 64 episodes，单 episode 120s、全局 1800s 硬上限；DSH headless/deepseek-flash 基线：原始完整 run 64/64 执行、63/64 通过（98.44%）、makespan 1685.517s（28.09 分钟）；唯一失败 migration-04 经查为隐藏测试字面 token 断言过严（已移除并重校验 64/64，定向重跑 migration-04 通过、Q 5.0）；原始 run 质量门记录保留为失败；参考解验证 64/64 通过。
- [六臂并行测试（aihub-fast-30min-v1）](./sixarm/index.html)：pi、opencode、claude-code、dsh、codex、antigravity 并发跑 64 个去重任务；384 episodes，总墙钟 733.559s（12.23 分钟），380/384 通过。
- [六臂交叉验证（AIHub vs harness.html v032）](./sixarm/crossvalidation/index.html)：原始 JSON 核验与排序差异解释——任务集/协议/超时/版本/测量伪影；不作跨基准排名。
- [DSH 评测基线（首版）](../baseline/index.html)：3 个编码任务的 E1 参考臂（总墙钟 38.672s，3/3 通过；不构成“最快/更好”结论）。

**当前状态。** 现有证据仍是快速参考臂（E1）；要声明“质量优先的最短交付”，需按质量标准补齐 E2–E4：固定公开 benchmark 锚点、≥2 harness 经 AIHub 控制面真实 provider 配对、独立 verifier 执行与配对交付时延试验。
