---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: SOTA benchmark 调研、质量标准、30 分钟快速基准与 DSH 评测基线的统一入口。
description: AIHub Benchmark 入口：SOTA 调研与质量标准、30 分钟快速基准、DSH 首版评测基线。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## Benchmark

本页是 AIHub 评测基准的统一入口，详细内容按下列子页展开。调研/任务/原始结果数据存放在 3FS；runner、verifier 与标准文档代码在 GitLab（`ops/aihub-benchmark/`、`ops/aihub-baseline/`、`ops/aihub-benchmarks/`）。

- [SOTA Benchmark 与质量标准（v1）](../benchmarks/index.html)：SOTA agent benchmark 地图与 harness-of-harnesses 判据——质量硬门 + 配对质量非劣 + 最短交付 T\*；含证据等级 E0–E5。
- [30 分钟快速基准（aihub-fast-30min-v1）](../benchmark-30min/index.html)：8 类 × 8 个去重任务 = 64 个任务、每任务 1 次 = 64 episodes，单 episode 120s、全局 1800s 硬上限；DSH headless/deepseek-flash 基线：原始完整 run 64/64 执行、63/64 通过（98.44%）、makespan 1685.517s（28.09 分钟）；唯一失败 migration-04 经查为隐藏测试字面 token 断言过严（已移除并重校验 64/64，定向重跑 migration-04 通过、Q 5.0）；原始 run 质量门记录保留为失败；参考解验证 64/64 通过。
- [六臂并行测试（aihub-fast-30min-v1）](./sixarm/index.html)：pi、opencode、claude-code、dsh、codex、antigravity 并发跑 64 个去重任务；384 episodes，总墙钟 733.559s（12.23 分钟），380/384 通过。
- [六臂交叉验证（AIHub vs harness.html v032）](./sixarm/crossvalidation/index.html)：原始 JSON 核验与排序差异解释——任务集/协议/超时/版本/测量伪影；不作跨基准排名。
- [DSH 评测基线（首版）](../baseline/index.html)：3 个编码任务的 E1 参考臂（总墙钟 38.672s，3/3 通过；不构成“最快/更好”结论）。

**当前状态。** 现有证据仍是快速参考臂（E1）；要声明“质量优先的最短交付”，需按质量标准补齐 E2–E4：固定公开 benchmark 锚点、≥2 harness 经 AIHub 控制面真实 provider 配对、独立 verifier 执行与配对交付时延试验。
