---
title: AIHub 详细：测评结果
lead: 三个正交部分：模型（固定 harness dsh，变模型）、Harness（固定模型 deepseek-flash，变 harness）、Skills（固定 pi+deepseek-flash 的通用软约束层）。正式主档 30m bank-A 64 题=单项目、k=5、cap 1800s；整体交付耗时与 completeness 均值并列。
description: 测评结果三正交部分：模型轴（固定 dsh、统一 30m 待重跑）、Harness 轴（7 臂 30m k=5）、Skills 轴（10m A/B 诊断）；含历史 v035/v006 参考与限制。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html) · [数据共享](../data-sharing/index.html)

## 1. 模型（固定 harness dsh，变模型）

- **统一 30m 协议**：bank-A 64 题=单项目、k=5、cap 1800s、独立 verifier；固定 `dsh 0.3.0-rc.4`，只变模型；**待统一重跑，暂无正式矩阵结论**。
- **历史参考（不混算）**：model-compare v006（固定 dsh、90 模型面/31 新 ID/15 可测、24 题×k=1）：V4-Flash 24/24、548.5s；GPT-6.3-Astra 23/24、475.7s；GPT-6.2-Sol vs Flash k=3（144 job）：Sol 352.9s/65/72 vs Flash 570.0s/70/72；旧协议仅历史（[旧完整页](https://docs.miaochunhui.cn/projects/opensource/model-compare.html)）。

## 2. Harness（固定模型 deepseek-flash，变 harness）

| Harness | 整体交付耗时均值(s) | 5 次范围(s) | completeness 均值（通过/计划） | 超时 | 失败/备注 |
| --- | ---: | ---: | ---: | ---: | --- |
| openworker | **415.16** | 385.6–438.6 | **0.9750（312/320）** | 0 | 修复后单独补跑（§2.1）；r2 5 题、r3 1 题、r5 2 题失败 |
| opencode | 518.02 | 425.3–688.8 | 0.9906（317/320） | 0 | r4 `cli-tool-08`+`log-summary`；r5 `feature-04` |
| pi | 850.58 | 634.0–1293.9 | 0.9969（319/320） | 0 | r4 `log-summary` |
| antigravity | 916.43 | 727.1–1118.8 | 0.9969（319/320） | 0 | r2 `bugfix-03`；r4/r5 已重跑替换 |
| claude-code | 940.63 | 649.0–1368.4 | 0.9969（319/320） | 0 | r3 `log-summary` |
| codex | 1021.65 | 638.8–1330.3 | 0.9969（319/320） | 0 | r4 `log-summary` |
| dsh | 1446.75* | 1073.4–1800.1* | 0.9969（319/320） | 1 | r4 cap*（快照 64/64）；r2 `log-summary` |

- **整体交付耗时** = 每次项目交付 wall-clock；5 次全部纳入，超时按 cap 右删失标 `*`，不把 cap 当实际完成时间。
- **completeness 均值（公平定义）**：`Σ_r tasks_passed_r / Σ_r tasks_planned_r`（独立 verifier 逐题二值通过、无部分分）；每臂 64×5=320 题次、同 bank-A/同 verifier/同分母；**5 次全部纳入，不按 complete/timeout 过滤、不剔除失败/超时**；每题等权（8 类×8，各 1/8），不按难度/耗时/token/quality 加权；超时 run 用 cap 快照计入且“超时”列单列；infra 单列；仅同题库/同分母/同 verifier 可比，跨 bank/档位/旧协议不可比。
- **2.1 openworker**：30m 原 5/5 rc=1 是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；`PROJECT_TASKS.md` 短指针修复后单独同协议补跑 k=5：均值 415.16s、completeness 0.9750（312/320）、0 超时；旧失败保留历史。
- **重跑/失败**：antigravity r4/r5 首次因 CLI print-timeout 880s 被截断，已整次重跑替换（1106.8/1118.8s；r1–r3 未重跑）；dsh r4 触顶 cap 但快照 64/64（deadline-full）；`log-summary` 等失败严格计入 completeness。
- **历史参考（不混算）**：harness.html v035（24 题 Terminal-Bench 类、六臂、k=3、effort=high）：pi 68/72、antigravity 67/72、codex 66/72、dsh 64/72、claude-code 63/72、opencode 46/72；旧协议仅历史（[旧完整页](https://docs.miaochunhui.cn/projects/opensource/harness.html)）。

## 3. Skills（固定 pi + deepseek-flash，通用软约束层）

- **方法**：从解题日志提炼通用工作原则/domain 通用检查清单；反死记硬背审计 PASS（无题号/答案/hidden 断言）；不改变模型/harness/任务/verifier/cap；`--skill-file` 可开关并记录 `skill_sha256`。
- **10m 诊断 A/B**（24 题=1 项目、cap 600s）：A k=5，B k=1；A_base 246.30s vs A_skill 236.91s（**-3.8%**，4 快 1 慢、噪声同量级、无可确认收益）；B_base 600.08s*（cap 右删失/超时）vs B_skill 488.66s（表观 -18.6%、仅 k=1 方向性参考）；四条件 completeness 均 1.0000（A 120/120、B 24/24）。
- **限制**：10m 仅诊断，不外推 30m；A 同源 in-sample；B k=1 且 base 右删失；质量饱和；30m skill 尚无结果；不宣称稳定收益/显著性/SOTA。

## 4. 证据与限制

- 30m 原 6 臂：`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/result.json`；openworker 补跑：`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/result.json`；日志同名 `_full.log`；`run_project.py`、`analyze_project.py`。
- Skills：`ops/aihub-skills/`（skills/、analysis.json、RESULTS_10M.md、SKILL_AUDIT.md）；原始数据 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`；共享 `aihub-openworker-30m-20261223/`、`aihub-skills-20261223/`。
- 限制：同机独立工作区/HOME/进程组（非容器/cgroup、无硬配额），隐藏测试同机可读，依赖 verifier+事后扫描；30m 仅 bank-A 64 题/k=5；Model 轴待重跑；100m 6000s 例外、full=Top30 101,318 未全量跑分（[全量测试](../standards/full-tests/index.html)）；3m/10m 小档诊断。
