---
title: AIHub 详细：测评标准
lead: 四档按 DSH 单臂顺序运行时间分级（3m / 10m / 30m / 100m）；质量硬门、独立 verifier、证据等级与复现规则统一适用。
description: AIHub 测评标准：四档定义、质量门、验证协议、统计与证据要求。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)

## 四档基准

| 档位 | 目标 DSH 时间 | 任务集 | 协议与上限 | 状态 |
| --- | --- | --- | --- | --- |
| `3m` | 3 分钟 | 8 个基础任务（分类各 1）×1 | 单臂顺序；120s/episode，180s 上限 | 实测 149.469s |
| `10m` | 10 分钟 | 24 个 fast 子集任务（8 类×3）×1 | 单臂顺序；120s/episode，600s 上限 | 按历史耗时校准约 9.6 分钟，未端到端实跑 |
| `30m` | 30 分钟 | 64 个 fast 任务（8 类×8）×1 | 单臂顺序；120s/episode，1800s 上限 | 实测 1685.517s（28.09 分钟） |
| `100m` | 100 分钟 | 88 个任务 = fast 64 + hard 24，×1 | 单臂顺序；1800s/episode，6000s 上限 | 参考解 88/88 校验；按分量估算约 95–99 分钟，未端到端实跑 |

外部高知名度题库清单、Top 10 排序、简要分析与聚类映射见 [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)。

档位按 **DSH 单臂、顺序运行** 时间命名；`smoke`/`quick`/`fast`/`deep` 为别名。不同 harness 使用相同任务集和 verifier，但墙钟时间不强制相同；多 Agent 协议必须单列，不能与单 Agent 混算。

## 验证与质量门

- 每个 episode 使用全新 fixture/git 工作区；独立 verifier 运行可见测试与隐藏测试。
- **严格通过**：verifier 通过 + 无超时 + 完整性通过；隐藏测试失败、`changed_paths` 越界、protected 路径变化均判失败。
- **质量分**：0–5；质量硬门要求全部 planned episodes 通过；任一失败即使速度更快也不能宣称“最短交付”。
- **证据等级**：E1 参考臂（单 harness 小任务）→ E2 公开 benchmark 锚点 → E3 至少 2 个 harness 经同一控制面配对 → E4 配对交付时延；当前基准结果多为 E1 描述性证据。

## 统计与报告规则

- 当前档位默认 k=1；需要统计比较时使用 k≥3 独立重复、任务级配对/聚类 bootstrap 置信区间，并报告失败与超时策略。
- 禁止将不同任务集、协议、超时/惩罚、harness 版本的结果混算排名；结果只覆盖已测矩阵并标注日期、版本与失效期。
- 成本与合规不设门；许可/合规资料仅作背景，不构成法律意见。

## 复现

```bash
python3 ops/aihub-benchmark/run_benchmark.py --list-tiers
python3 ops/aihub-benchmark/run_benchmark.py --tier 30m --run-id my-30m
python3 ops/aihub-benchmark/run_sixarm.py --tier 30m --run-id my-sixarm
```

代码在 GitLab `ops/aihub-benchmark/`；任务与结果数据在 3FS（`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/` 与 `aihub-benchmark-100m-v1/`）；档位注册表 `tiers.json`；详细标准见 [Benchmark 入口](../architecture/benchmark/index.html) 与 [SOTA 标准与研究](../architecture/benchmarks/index.html)。
