---
title: AIHub 详细：测评标准
lead: 正式 SOTA 采用 k=5 重复、正确性优先（全重复通过质量门）、300s 安全上限，并以 challenger 与 SOTA 基线的一对一配对耗时/显著性作为相对排名主判定；100m 作为已接受的超长测试例外。
description: AIHub 测评标准：四档定义、k=5 置信与质量门、超时语义、一对一 SOTA 相对排名、公平性、SLA 辅助与复现。
asof: 2026-12-22
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)

## 四档与协议

| 档位 | 任务集 | 协议与上限 | 状态 |
| --- | --- | --- | --- |
| `3m` | 8 题×1 | 仅冒烟；不参与 SOTA 排名 | 历史 149.469s |
| `10m` | 24 题×k=5 | 300s/题安全超时；600s 全局 cap；4 worker/臂、7 臂并行 | 正式 SOTA 档 |
| `30m` | 64 题×k=5 | 300s/题安全超时；1800s 全局 cap；4 worker/臂、7 臂并行 | 正式 SOTA 档 |
| `100m` | 88 题×1 | 1800s/题、6000s cap；**已接受的超长测试例外**；未端到端；不参与 SOTA 排名 | 参考档位 |

档位名称沿用 DSH 单臂顺序运行时间的历史校准；**多 harness 相对排名只看 10m/30m 的统一协议**；不同任务集、harness 版本、超时或并发协议不得混算。**除 100m 已接受例外外，任何独立最小测试步骤/run 的全局 cap 不得超过 1800s（30 分钟）。**

## 1. 置信度、正确性与质量门

- 每个 episode 使用全新 fixture/git 工作区；独立 verifier 运行可见测试、隐藏测试、完整性与路径检查。
- **单次通过**：verifier 全部通过、`quality_score=5.0`、无超时、无 run/verify 异常、无越界/保护路径变更。
- **正式质量门（k/k 全通过）**：k=5 时要求 5 次独立重复全部通过（每次全部计划题满足单次通过）；任一次失败、超时或异常即不通过。k=3 只是最低筛选样本，只可标为“初步/最低样本”，不得作为正式 SOTA 结论。
- **正确性硬门槛**：未通过正式质量门者只报告通过/质量与失败原因，**不参与速度排名、不得称 SOTA 基线**。同一档位不足 2 个方案通过质量门时不做跨方案排名；唯一通过者为该档基线。
- 报告每方案每任务/整体的通过率、重复一致性与 95% CI；避免把单次随机失败当成稳定能力差异。

## 2. 超时语义（安全上限，不是主排名指标）

- 单题 **300s 是安全上限**，用于防止卡死；不是“谁更快”的主阈值；60/120/300s 的 deadline 指标只作 SLA 辅助报告。
- 超时记为**失败**并按右删失处理：不能把 300s 当作真实完成时间，也不能因超时给最终交付 Q5；部分产物另记 `partial_quality` 诊断分，不计入通过或速度排名。
- 真实耗时只取**正确完成**任务的 `harness_wall_s`；失败/超时臂的耗时不得用于与通过臂比较。
- 100m 的 6000s 为**已接受的超长测试例外**，单独标记，不与 10m/30m 排名混算；其余独立 run/重复必须 ≤1800s。
- 旧 120s（历史）与 k=3（最低样本）结果保留为历史/初步证据；正式 k=5 重测不得与其相加、替换或混排。

## 3. 相对排名：challenger vs SOTA 一对一比较

- **先选定 SOTA 基线**：同一档位/协议中通过正式质量门且配对对比最快的方案（本次公平 300s 协议下由结果数据确定）；协议和基线版本写入结果页。
- **主判定**：对每个 challenger 与 SOTA 基线，在双方都正确完成的同一任务/重复上逐项配对：
  - **W/T/L**：SOTA 更快 / tie / challenger 更快任务数
  - **几何平均耗时比** `GM(challenger_time / SOTA_time)`（或等价加速比）及任务级 bootstrap 95% CI
  - 配对符号检验或 bootstrap 显著性；只有 **3/3 或 5/5 质量门通过 + 耗时比 CI 排除 1 且方向一致**，才能说 challenger 显著优于 SOTA
- 没有 challenger 显著优于基线时，SOTA 基线保持不变；绝对耗时、p50/p90/p99、mean rank、batch makespan、goodput 仅作辅助/可复现证据，不作为排名主依据。
- k=5 为正式最小重复数；报告 CI、W/T/L 与失败归因；k=3 仅用于筛选/诊断，不用于“显著优势”结论。

## 4. 公平性、失败归因与 SLA

- 所有对比方案：同一任务集/数据快照、同一 verifier、同一模型（`modelhub/deepseek-flash`、effort=max）、同一天/版本批次、同一 300s 安全超时、同一全局 cap、同一 4 worker/臂和 7 臂并行（28 并发）；同一重试与提示策略，不得单独放宽或修改测试。
- 每臂独立 HOME/工作区/凭证注入一致；verifier 独立于实现者；题面与断言不得为某方案定制；API/网络/runner 异常标记并重跑，不算 harness 慢或错。
- **SLA 辅助**：`R5(120s)`、`R5(300s)` = 5 次重复全部在对应 deadline 内通过 Q5 的题目比例；报告超时率、失败分类（可见/隐藏测试、完整性/路径、超时、runner/verify/基础设施）及扩展期限恢复率，不把“慢”等同“不会做”，也不把“错”归因于超时。

## 5. 历史证据与复现

- 历史 120s 七臂 k=3、k=3 fair300 结果保留为历史/初步证据，不再用于正式 k=5 排名；新正式协议：复制共享数据到可写目录，固定 `--episode-timeout 300 --workers-per-arm 4 --repeats 1`、七臂并行、k=5 五次独立 run。

```bash
W=$HOME/aihub-fair300; mkdir -p "$W"
cp -a /hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/{manifest.json,tasks} "$W"/
chmod -R u+w "$W/tasks" "$W/manifest.json"
for r in 1 2 3 4 5; do
  python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir "$W" --tier 30m \
    --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker \
    --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 \
    --run-id fair300-30m-r$r
done
# 10m：--tier 10m --max-wall-seconds 600
```

代码在 GitLab `mch/ai_hub/ops/aihub-benchmark/`；证据在 3FS 共享目录与 GitLab 仓库；运行环境与依赖见 `ops/aihub-benchmark/README.md`。
