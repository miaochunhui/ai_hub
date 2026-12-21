---
title: AIHub 详细：测评标准
lead: 四档按 DSH 单臂顺序运行时间分级；SOTA 相对排名采用“正确性优先 + 3/3 质量门 + 300s 安全超时”，只在通过正确性门槛的方案间比较真实完成时间。
description: AIHub 测评标准：四档定义、正确性门槛、超时语义、相对排名指标、公平性、SLA 辅助指标与复现。
asof: 2026-12-22
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)

## 四档与 SOTA 协议

| 档位 | 任务集 | 协议与上限 | 状态 |
| --- | --- | --- | --- |
| `3m` | 8 题×1 | 仅冒烟；不参与 SOTA 排名 | 历史 149.469s |
| `10m` | 24 题×k=3 | 300s/题安全超时；600s 全局 cap；4 worker/臂、7 臂并行 | 公平重测协议 |
| `30m` | 64 题×k=3 | 300s/题安全超时；1800s 全局 cap；4 worker/臂、7 臂并行 | 公平重测协议 |
| `100m` | 88 题×1 | 1800s/题、6000s cap；未端到端；不参与 SOTA 排名 | 参考档位 |

档位名称沿用 DSH 单臂顺序运行时间的历史校准；**多 harness SOTA 相对排名只看 10m/30m 的统一协议**；不同任务集、harness 版本、超时或并发协议不得混算。

## 1. 正确性优先与 3/3 质量门

- 每个 episode 使用全新 fixture/git 工作区；独立 verifier 运行可见测试、隐藏测试、完整性与路径检查。
- **单次通过**：verifier 全部通过、`quality_score=5.0`、无超时、无 run/verify 异常、无越界/保护路径变更。
- **3/3 质量门**：同一方案 3 次独立重复中，每次全部计划题通过且满足单次通过条件；任一次失败、超时或异常即不通过。
- **正确性硬门槛**：未通过 3/3 质量门者只报告通过/质量与失败原因，**不参与速度排名、不得称 SOTA 基线**。若同一档位不足 2 个方案通过 3/3 质量门，则不做跨方案速度排名；唯一通过者为该档基线。

## 2. 超时语义（安全上限，不是主排名指标）

- 单题 **300s 是安全上限**，用于防止卡死；不是速度主阈值。60/120/300s 的 deadline 指标只作 SLA 辅助报告。
- 超时记为**失败**并按右删失处理：不能把 300s 当作真实完成时间，也不能因超时给最终交付 Q5；若 verifier 检查了部分产物，可另记 `partial_quality` 诊断分，但**不计入通过或速度排名**。
- 真实耗时只取**正确完成**任务的 `harness_wall_s`；失败/超时臂的耗时不得用于与通过臂比较。
- 旧 120s 结果保留为历史协议 `30m-120s`；新协议 `30m-300s` 必须全量重跑，禁止把两种协议的结果相加、替换或混排。

## 3. 相对速度排名指标

- **主指标：配对任务完成时间**。对双方都正确完成的任务，计算逐任务耗时比 `t_A/t_B`，报告几何平均耗时比（speed ratio）、A 更快任务胜率（win rate）和配对 bootstrap 置信区间。
- **辅助指标**：按任务/重复平均名次（Borda/Friedman）、正确完成任务的 p50/p90/p99 时延、batch makespan、goodput（成功题/分钟）。
- **deadline Q5 通过率不是速度主指标**：它二值化耗时并改变排名，仅作产品 SLA 结果单独展示。至少 k=3 独立重复，正式对比建议 k≥5 并报告置信区间。

## 4. 公平性与失败归因

- 所有对比方案：同一任务集/数据快照、同一 verifier、同一模型（`modelhub/deepseek-flash`、effort=max）、同一天/版本批次、同一 300s 安全超时、同一全局 cap、同一 4 worker/臂和 7 臂并行（28 并发）；同一重试与提示策略，不得单独放宽或修改测试。
- 每臂独立 HOME/工作区/凭证注入一致；verifier 独立于实现者；题面与断言不得为某方案定制；API/网络/runner 基础设施异常需标记并重跑，不算 harness 慢或错。
- **SLA 辅助**：`R3(120s)`、`R3(300s)` = 三次重复全部在对应 deadline 内通过 Q5 的题目比例；报告超时率、失败分类（可见/隐藏测试、完整性/路径、超时、runner/verify/基础设施）及扩展期限恢复率，不把“慢”等同“不会做”，也不把“错”归因于超时。

## 5. 历史证据与复现

- 历史 120s 七臂 k=3 结果保留为 `30m-120s` 证据，不再用于新协议排名；新公平协议需复制共享数据到可写目录，固定 `--episode-timeout 300 --workers-per-arm 4 --repeats 1`、七臂并行、k=3 三次独立 run。

```bash
W=$HOME/aihub-fair300; mkdir -p "$W"
cp -a /hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/{manifest.json,tasks} "$W"/
chmod -R u+w "$W/tasks" "$W/manifest.json"
for r in 1 2 3; do
  python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir "$W" --tier 30m \
    --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker \
    --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 \
    --run-id fair300-30m-r$r
done
# 10m：--tier 10m --max-wall-seconds 600
```

代码在 GitLab `mch/ai_hub/ops/aihub-benchmark/`；完整证据与结果在 3FS 共享目录和 GitLab 仓库；运行环境与依赖见 `ops/aihub-benchmark/README.md`。
