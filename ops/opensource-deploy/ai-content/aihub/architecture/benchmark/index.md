---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 五档：3m/10m/30m/100m 自建 + full 外部全量；3m/10m/30m/100m 按 DSH 运行时间分级：3m / 10m / 30m / 100m。正式 30m SOTA 采用 5 个独立题库（A–E，各 64 题）× k=5、300s 安全上限、固定 28 并发；所有 7 臂纳入，以 Wilson 可靠性门槛、质量包容交付对比、条件耗时比与跨 bank/domain 稳定性判定；100m 为已接受的超长例外。
description: AIHub Benchmark：四档简介、30m 五题库 k=5 结果、跨 bank/domain 排名稳定性、失败与复现。
asof: 2026-12-23
---

## 分级（含 full 外部全量档）

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务×1；仅冒烟测试，不参与排名 | 仅冒烟 |
| `10m` | L1 | 24 个 fast 子集任务×1；快速检查 | 旧单次校准约 9.6 分钟 |
| `30m` | L2 | **5 banks × 64 题 × k=5**；多题库标准 | 5 banks，固定 28 并发顺序执行 |
| `100m` | L3 | 88 题 = fast 64 + hard 24，×1；长时综合 | 按分量估算 95–99 分钟，未端到端 |
| `full` | 外部全量 | full-tests Top 30 外部 benchmark（101,318 题/任务/实例）；按 benchmark 分桶、固定官方协议 | 非自建排名档 |

## SOTA 测试结果（30m 五题库 k=5，2026-12-23）

**口径：** 详见 [测评标准](../../standards/index.html)。30m 用 5 个独立题库 A–E（各 64 题，validator 64/64）；k=5；7 臂、4 worker/臂、固定 28 并发（单 bank 顺序；70 并发 RPM 429 pilot 已作废）；300s/题、1800s/run；25 run、11,200 episodes、0 run/verify error；267 失败、13 超时（dsh 11、codex 2）；7 臂全纳入，可靠性门槛 Wilson 95% 下界≥95%，并报告 per-bank/per-domain。

| 档位 | 结果 | 结论 |
| --- | --- | --- |
| `30m` 五题库 | 聚合正确交付率 97.31%–97.88%，7 臂 Wilson 下界均>96%；pi 质量包容交付对比显著占优（挑战者胜率 0.69%–38.37%） | **pi 为聚合交付/可靠性基线**；条件速度 opencode 1.052× CI [0.964,1.169]、claude-code 1.064× [0.984,1.164] 不显著慢于 pi，无 challenger 显著快于 pi；per-bank 条件 mean-rank：pi 第一在 A/D/E，opencode 第一在 B/C；domain 层面 claude/opencode 在 config-migration/data-processing/migration 等更快且交付胜率>50% → **无跨全部 bank/domain 的稳定 SOTA** |
| `10m` 单题库（历史参考） | 7/7 臂 120/120；k=5 | pi 基线；不参与 30m 多题库排名 |
| `100m`（hard 24 题部分） | DSH 24 题×k=2：44/48（91.67%），Q4.76 | 历史 1182.022s；6000s 为已接受超长例外，不参与 30m 排名 |
| `3m`（4 题子集） | OpenWorker B 原生 Agent Teams：4/4（100%），Q5.0 | 历史 626.091s（协议不同，不参与排名） |

**失败与限制。** 失败按 bank：A 6、B 9、C 70、D 177、E 5；Bank D 全部 7 臂 per-bank Wilson 下界<95%，Bank C 除 opencode 外<95%；失败非基础设施错误，计入交付率与交付对比。

## 如何复现

代码在 GitLab `mch/ai_hub/ops/aihub-benchmark/`；30m 五题库共享包 `/hf3fs-jd/shared/aihub/aihub-30m-banks-20261222.tar.gz`；10m 使用 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/`；100m 用 `/hf3fs-jd/shared/aihub/aihub-benchmark-100m-v1/`。**共享区只读，必须先复制到可写目录**：

命令：`run_sixarm.py --data-dir <bank> --tier 30m --arms <7臂> --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 --run-id mb5-<bank>-r<rep>`；每 bank 独立、固定 28 并发；数据包 `aihub-30m-banks-20261222.tar.gz`，复现细节见 [测评标准](../../standards/index.html)。

- 结果：`$W/bank-<A-E>/runs/mb5-<bank>-r<rep>/`；分析用 `ops/aihub-multibank/analyze_multibank.py`。
- 环境：`run_sixarm.py` 的 `BIN` 为当前机器安装路径，新环境按实际安装位置调整；七臂中的 OpenWorker 还需本机 `owteams` 与 `modelhub-max-proxy` loopback max 代理（脚本/data 不放在共享只读区）；模型统一 `modelhub/deepseek-flash`、effort=max。DSH 使用 `--profile headless`。
