---
title: AIHub 详细：测评结果
lead: 三个正交部分：模型（固定 harness opencode，变模型）、Harness（固定模型 deepseek-flash，变 harness）、Skills（固定 pi+deepseek-flash 的通用软约束层）。正式主档 30m bank-A 64 题=单项目、k=5、cap 1800s；整体交付耗时与 completeness 均值并列。
description: 测评结果三正交部分：模型轴（固定 opencode、4 模型 30m k=5）、Harness 轴（7 臂 30m k=5）、Skills 轴（10m A/B 诊断）；含历史 v035/v006 参考与限制。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html) · [数据共享](../data-sharing/index.html)

## 1. 模型（固定 harness opencode，变模型）

固定 `opencode v2.5.1`，只变 ModelHub 模型；30m bank-A 64 题=1 项目、k=5、cap 1800s；整体耗时/completeness 均值定义同 §2；模型 spec 见 `ops/aihub-model-opencode/report.md`。

| 模型 | 均值(s) | 5次范围(s) | completeness（通过/计划） | 超时 | 失败/备注 |
| --- | ---: | ---: | ---: | ---: | --- |
| GPT-6.2-Sol | **329.50** | 283.3–403.9 | **1.0000（320/320）** | 0 | 无 |
| Flash | 354.86 | 261.8–510.4 | 0.9969（319/320） | 0 | r1 log-summary |
| V4-Flash | 380.28 | 282.4–449.6 | 0.9938（318/320） | 0 | r1 cli-tool-08；r3 log-summary |
| GPT-6.3-Astra | 387.61 | 351.2–423.4 | 1.0000（320/320） | 0 | 无 |

- **重跑/限制**：GPT-6.2-Sol r4、GPT-6.3-Astra r5 首次 provider 错误已整次重跑替换（403.9/416.5s）；仅 4 模型/单 bank-A/k=5，不外推/不宣称 SOTA。

## 2. Harness（固定模型 deepseek-flash，变 harness）

| Harness | 均值(s) | 5次范围(s) | completeness（通过/计划） | 超时 | 失败/备注 |
| --- | ---: | ---: | ---: | ---: | --- |
| openworker | **415.16** | 385.6–438.6 | **0.9750（312/320）** | 0 | 修复后单独补跑（§2.1）；r2 5 题、r3 1 题、r5 2 题失败 |
| opencode | 518.02 | 425.3–688.8 | 0.9906（317/320） | 0 | r4 `cli-tool-08`+`log-summary`；r5 `feature-04` |
| pi | 850.58 | 634.0–1293.9 | 0.9969（319/320） | 0 | r4 `log-summary` |
| antigravity | 916.43 | 727.1–1118.8 | 0.9969（319/320） | 0 | r2 `bugfix-03`；r4/r5 已重跑替换 |
| claude-code | 940.63 | 649.0–1368.4 | 0.9969（319/320） | 0 | r3 `log-summary` |
| codex | 1021.65 | 638.8–1330.3 | 0.9969（319/320） | 0 | r4 `log-summary` |
| dsh | 1446.75* | 1073.4–1800.1* | 0.9969（319/320） | 1 | r4 cap*（快照 64/64）；r2 `log-summary` |

- **整体交付耗时** = 每次项目交付 wall-clock；5 次全部纳入，超时按 cap 右删失标 `*`，不把 cap 当实际完成时间。
- **completeness 均值**：`Σ_r tasks_passed_r / Σ_r tasks_planned_r`（逐题二值通过、无部分分）；每臂 64×5=320 题次、同 bank-A/verifier/分母；5 次全纳入、不按 complete/timeout 过滤/剔除；每题等权（8 类×8，各 1/8），不按难度/耗时/token/quality 加权；超时用 cap 快照计入且超时列单列；infra 单列；仅同题库/同分母/同 verifier 可比，跨 bank/档位/旧协议不可比。
- **2.1 openworker**：30m 原 5/5 rc=1 是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；`PROJECT_TASKS.md` 短指针修复后单独补跑 k=5：415.16s、0.9750（312/320）、0 超时；旧失败保留历史。
- **重跑/失败/历史**：antigravity r4/r5 首次 CLI print-timeout 截断已整次重跑（1106.8/1118.8s；r1–r3 未重跑）；dsh r4 触顶 cap 但快照 64/64；失败计入 completeness；harness.html v035 仅历史。

## 3. Skills（固定 pi + deepseek-flash，通用软约束层）

- 方法：日志提炼通用工作原则/domain 清单；反死记硬背审计 PASS（无题号/答案/hidden 断言）；不改模型/harness/任务/verifier/cap；`--skill-file` 可开关并记录 `skill_sha256`。
- 10m 诊断 A/B：A_base 246.30s vs A_skill 236.91s（**-3.8%**，4 快 1 慢、噪声同量级、无可确认收益）；B_base 600.08s*（cap 右删失）vs B_skill 488.66s（表观 -18.6%、仅 k=1）；completeness 均 1.0000；30m skill 尚无结果；不宣称显著收益/SOTA。
