---
title: AIHub 详细：测评标准
lead: 正式 SOTA 采用 k=5 重复、统计可靠性门槛（正确交付率 Wilson 95% CI 下界 ≥95%）、300s 安全上限，并以 challenger 与 SOTA 基线的一对一交付/耗时/显著性作为相对排名主判定；100m 作为已接受的超长测试例外。
description: AIHub 测评标准：四档定义、k=5 统计可靠性门槛（Wilson 95% CI 下界≥95%）、超时语义、一对一 SOTA 相对排名、公平性、SLA 辅助与复现。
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

## 1. 置信度与统计可靠性门槛

- 每 episode 新 fixture/git 工作区；独立 verifier 跑可见/隐藏测试与完整性/路径检查。
- 单次正确交付 = 全部测试 pass/Q5、无超时/run/verify 异常、无越界/保护路径变更；正确交付率 R=通过/计划，附 Wilson 95% CI 与失败明细。
- 正式可靠性门槛 = **Wilson 95% CI 下界 ≥95%**（k=5；k=3 仅初步）。**不用 5/5 全通过门**：它把 319/320（99.69%）与 100/320 同等判“不可靠”，单次边界错误一票否决、鲁棒性差且统计不合理；失败仍计入 R 与交付对比，但不由单次失败否定整体。
- 达到门槛才可作 SOTA 速度声明；未达者仍纳入评估并标“不可靠”；当前 10m/30m 7 臂均达到（30m 最低 Wilson 下界 96.83%）。

## 2. 超时语义与公平性

- 300s 是防卡死安全上限，不是排名主阈值；超时按失败并右删失处理，不把 300s 当真实完成时间，不因超时给最终交付 Q5；部分产物仅作 `partial_quality` 诊断。
- 真实耗时只取正确完成任务；所有对比方案统一任务/数据、verifier、模型（`modelhub/deepseek-flash` max）、日期/版本、超时、全局 cap、4 worker/臂、7 臂并行、重试与提示策略；不得单独放宽或改测试；基础设施异常标记重跑。
- 旧 120s、k=3 结果保留为历史/初步证据，不与 k=5 正式结果混算。

## 3. SOTA 相对排名：challenger 对 SOTA 一对一

- SOTA 基线：同档/协议中达到可靠性门槛且配对交付/耗时最优者。
- 对每个 challenger：**质量包容交付对比**（任务×重复：双方通过比真实耗时；仅一方通过则通过者胜；双方失败记平；失败算 SOTA 胜；报告 SOTA胜/challenger胜/平与胜率）；**正确条件耗时比** GM(challenger/SOTA) 只在双方均通过样本上计算并附 95% CI（只说明做对时快慢）；配对 sign/bootstrap 显著性。
- 仅当 **达到可靠性门槛 + 交付对比显著领先 + 条件耗时比 CI 排除 1 且方向一致**，才称 challenger 显著优于 SOTA；否则基线不变。绝对耗时/mean rank 仅辅助。

## 4. 所有方案纳入评估与评价依据

- 所有参与协议测试的框架都进入评估表；可靠性门槛不是排除条件，避免幸存者偏差。
- **评价依据**：分开报告可获得性（R+Wilson CI）、结果交付（质量包容 W/T/L，失败算 SOTA 胜，不伪造耗时、不设任意罚分）、正确时效率（条件耗时比+CI）；显著性同时覆盖交付与条件耗时；k=5 用于置信，k=3 仅初步。
- 出现“正确时更快但可靠性更低”报告 Pareto/权衡；正确时更慢且失败更多则明确劣于 SOTA。
- 当前 10m/30m 全部 7 臂均达 Wilson 下界≥95%；30m claude-code/antigravity/OpenWorker/opencode 有少量非超时失败，均保留在评估表与交付对比中。

## 5. SLA 辅助与失败归因

- `R5(120s)`、`R5(300s)` = 5 次重复全部在对应 deadline 内通过 Q5 的题目比例，仅作产品 SLA 辅助；报告超时率、失败分类（可见/隐藏测试、完整性/路径、超时、runner/verify/基础设施）和扩展期限恢复率；不把“慢”等同“不会做”，不把“错”归因于超时。

## 6. 历史证据与复现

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
