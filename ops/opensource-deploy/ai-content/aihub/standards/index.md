---
title: AIHub 详细：测评标准
lead: 五档：3m/10m/30m/100m 自建 + full 覆盖 full-tests Top 30 外部题库（101,318 题/任务/实例）。30m 正式 SOTA 用 5 个独立题库×k=5、Wilson 95% CI 下界≥95% 可靠性门槛、300s 安全上限，以质量包容交付对比+条件耗时比+跨 bank/domain 稳定性判定；100m 为已接受超长例外。
description: AIHub 测评标准：五档协议（含 full 外部全量档）、5-bank 30m 题库、k=5 统计可靠性、超时语义、一对一 SOTA、质量包容交付对比、跨 bank/domain 排名稳定性与复现。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)

## 五档与协议

| 档位 | 任务集 | 协议与上限 | 状态 |
| --- | --- | --- | --- |
| `3m` | 8 题×1 | 仅冒烟；不参与 SOTA 排名 | 历史 149.469s |
| `10m` | 24 题×k=5 | 300s/题安全超时；600s 全局 cap；4 worker/臂、7 臂并行 | 单题库参考 |
| `30m` | **5 banks × 64 题×k=5** | 300s/题安全超时；1800s 全局 cap；固定 28 并发（4 worker/臂） | 正式 SOTA 多题库档 |
| `100m` | 88 题×1 | 1800s/题、6000s cap；**已接受超长测试例外**；未端到端；不参与 SOTA | 参考档位 |
| `full` | full-tests Top 30（101,318） | 按 benchmark 分桶、固定官方版本/verifier；不套用统一 300s/1800s 自建排名 | 全量外部档 |

**full 档：** full-tests Top 30 合计 101,318（含题/任务/实例，非同质样本）；固定版本/官方 verifier，按 benchmark 分桶独立运行；不与自建 3m–100m 或单一 SOTA 排名混算；100m 6000s 例外不变；外部题库尚未全量跑分。

**多题库 30m：** A–E 五个独立 64 题题库（8 categories ×8）；Bank A 既有 64 题，B–E 为独立新题（不同 fixture/prompt/隐藏测试/参考解，非复制/参数变体）；全部预注册冻结并通过 validator 64/64。跨 bank/domain 结论只用 5 题库协议；不同协议/版本/超时/并发不混算。**除 100m 已接受例外外，任何独立最小测试步骤/run 的全局 cap ≤1800s（30 分钟）。**

## 1. 置信度与统计可靠性门槛

- 每 episode 新 fixture/git 工作区；独立 verifier 跑可见/隐藏测试与完整性/路径检查。
- 单次正确交付 = 全部测试 pass/Q5、无超时/run/verify 异常、无越界/保护路径变更；正确交付率 R=通过/计划，附 Wilson 95% CI 与失败明细。
- **正式可靠性门槛 = Wilson 95% CI 下界 ≥95%**（k=5；k=3 仅初步）；失败仍计入 R 与交付对比。**不用 5/5 全通过门**（零容错二值门把 319/320 与 100/320 同等判死，鲁棒性差、统计不合理）。
- 必须同时报告 **aggregate、per-bank、per-domain** 的正确交付率与 Wilson CI；aggregate 达标不代表每 bank/domain 达标，低于门槛必须披露。

## 2. 超时语义与公平性

- 300s 是安全上限，不是主排名阈值；超时按失败/右删失，不当完成时间，不因超时给最终 Q5；部分产物仅 `partial_quality` 诊断。
- 对比方案统一任务/verifier/模型（`modelhub/deepseek-flash` max）/日期版本/300s/1800s cap/4 worker/臂/7 臂/重试与提示；不得单独放宽；基础设施异常标记重跑。
- **并发控制**：固定 28 并发（4 workers/arm，单 bank 顺序运行）；70 并发 pilot 触发 ModelHub RPM 429，已作废不得混入；未来并行须先容量校准并保证各臂负载一致。
- 旧 120s、单题库 k=3/k=5 结果保留历史/参考，不与 5-bank 正式结果混算。

## 3. SOTA 相对排名：challenger 对 SOTA 一对一

- SOTA 基线：同档/协议中达到可靠性门槛且配对交付/耗时最优者；每档协议显式记录基线与版本。
- 对每个 challenger：**质量包容交付对比**（任务×重复：双方通过比真实耗时；仅一方通过则通过者胜；双方失败记平/双失败；失败直接算 SOTA 胜；报告 SOTA胜/challenger胜/平与胜率）；**正确条件耗时比** GM(challenger/SOTA) 只在双方均通过样本上计算并附 95% CI；配对 sign/bootstrap 显著性。
- 仅当 **达到可靠性门槛 + 交付对比显著领先 + 条件耗时比 CI 排除 1 且方向一致**，才称 challenger 显著优于 SOTA；否则基线不变。绝对耗时/mean rank 仅辅助。

## 4. 所有方案纳入评估与评价依据

- 所有框架均进入评估表；可靠性门槛不是排除条件，避免幸存者偏差。
- **评价依据**：分开报告可获得性（R+Wilson CI）、结果交付（质量包容 W/T/L，失败算 SOTA 胜，不伪造耗时/不设任意罚分）、正确时效率（条件耗时比+CI）；显著性覆盖交付与条件耗时；k=5 置信，k=3 仅初步；出现“正确时快但可靠性低”报告 Pareto/权衡。

## 5. 跨 bank / domain 泛化（避免排名过拟合）

- 5 题库不是 5 次重复；必须做跨 bank/domain 稳健性：per-bank mean-rank、Kendall/Spearman、rank range、leave-one-bank-out、per-domain 交付/条件耗时。
- **领域反转**：某 challenger 在某 bank/domain 更快或交付更优必须明确报告，不得只报聚合平均值。
- **SOTA 声明**：aggregate 可靠性 + 交付 + 条件耗时 + bank/domain 稳定性同时支持才称“跨域 SOTA”；若排名翻转或反转，只能称“聚合交付/可靠性基线”并附局部结果；无稳定赢家则明确“无跨域 SOTA”。
- 统计以 bank 为聚类（bank×task 分层 bootstrap），不把 episode 当独立样本；domain-balanced 等权报告，避免某 domain 占比主导。

## 6. SLA 辅助、历史与复现

- `R5(120s)`、`R5(300s)` 仅作 SLA 辅助；报告超时率、失败分类（可见/隐藏测试、完整性/路径、超时、runner/verify/基础设施）；不把“慢”等同“不会做”，不把“错”归因于超时。
- 历史 120s/单题库 k=3/k=5 结果保留参考；正式多题库协议：5 banks × k=5 次独立 run，固定 `--episode-timeout 300 --workers-per-arm 4 --repeats 1`，每 run 单 bank（28 并发）顺序执行。

`run_sixarm.py --data-dir <bank> --tier 30m --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 --run-id mb5-<bank>-r<rep>`（每 bank 独立；固定 28 并发）

代码：GitLab `mch/ai_hub/ops/aihub-benchmark/`、`ops/aihub-multibank/`；证据：3FS 共享目录。
