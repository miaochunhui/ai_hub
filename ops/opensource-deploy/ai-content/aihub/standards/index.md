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

- 每个 episode 使用全新 fixture/git 工作区；独立 verifier 运行可见/隐藏测试、完整性/路径检查。
- **单次通过**：verifier 全部通过、`quality_score=5.0`、无超时/run/verify 异常、无越界/保护路径变更。
- **正式质量门（k/k 全通过）**：k=5 要求 5 次独立重复全部通过；任一次失败、超时或异常即不通过。k=3 仅最低筛选样本，只能标为初步/历史，不得作正式 SOTA 结论。
- 统一为 **k=5、300s 单题安全上限**；10m/30m 每重复全局 cap 600s/1800s（每个独立 run ≤1800s）；100m 6000s 是**已接受超长例外**。

## 2. 超时语义与公平性

- 300s 是防卡死安全上限，不是排名主阈值；超时按失败并右删失处理，不把 300s 当真实完成时间，不因超时给最终交付 Q5；部分产物仅作 `partial_quality` 诊断。
- 真实耗时只取正确完成任务；所有对比方案统一任务/数据、verifier、模型（`modelhub/deepseek-flash` max）、日期/版本、超时、全局 cap、4 worker/臂、7 臂并行、重试与提示策略；不得单独放宽或改测试；基础设施异常标记重跑。
- 旧 120s、k=3 结果保留为历史/初步证据，不与 k=5 正式结果混算。

## 3. SOTA 相对排名：challenger 对 SOTA 一对一

- 同一档位/协议中，SOTA 基线由通过正式质量门且配对对比最快的方案确定，写入结果页。
- 对每个 challenger 与 SOTA 基线，在双方都正确完成的同一任务/重复上逐项配对：
  - **W/T/L**：SOTA 更快 / tie / challenger 更快任务数
  - **几何平均耗时比** `GM(challenger_time / SOTA_time)` + 任务级 bootstrap 95% CI
  - 配对符号检验/bootstrap 显著性；仅当 **5/5 质量门通过 + 交付对比显著领先 + 耗时比 CI 排除 1 且方向一致**，才说 challenger 显著优于 SOTA
- 绝对耗时、mean rank、makespan/goodput 仅作辅助证据；无 challenger 显著优于基线时，基线不变。

## 4. 质量门未过方案也必须纳入评估（评价依据）

- **不得因未过 5/5 质量门而排除方案**：所有参与协议测试的框架都进入评估表；5/5 是 SOTA 保证门槛，不是“是否评估”的条件，避免幸存者偏差。
- **正确交付率** = 通过 episode / 全部计划 episode，附 Wilson 95% CI；保留失败次数、任务/重复/原因。
- **质量包容交付对比**：对每个任务×重复：双方通过→比较真实耗时（快者胜）；仅一方通过→通过者胜（正确性优先）；双方失败→平/双失败。失败直接算 SOTA 胜；**不伪造失败耗时、不设任意超时罚分**（隐藏测试失败/超时/可见失败性质不同，强罚会扭曲比较）。
- **正确条件下速度**：只在双方均通过的任务×重复上计算 challenger/pi 几何平均耗时比 + 95% CI；用于识别“做对时更快但不可靠”的权衡，不能单独宣称 SOTA；挑战者要成为 SOTA 必须同时通过 5/5 且在交付对比与正确条件耗时上显著领先。
- 若出现“正确时更快但可靠性更低”，报告 Pareto/权衡，不用单一分数掩盖；若正确时更慢且失败更多，明确劣于 SOTA。
- 10m 全部 7 臂过 5/5；30m pi/dsh/codex 过 5/5，claude-code（4/5）、antigravity/OpenWorker/opencode（3/5）未过但均纳入结果页评估。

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
