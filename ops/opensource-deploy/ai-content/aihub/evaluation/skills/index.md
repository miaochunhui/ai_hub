---
title: AIHub 详细：Soft Skills 实验
lead: 从 agent 解题日志提炼通用工作原则（不死记硬背、不写题目/隐藏断言），作为可开关的 soft-skill 注入层；固定 pi + deepseek-flash 在 10m bank-A（k=5）与 held-out bank-B 做 A/B，结论谨慎：同源均值仅 -3.8% 且噪声大，held-out 仅 k=1 方向性参考。
description: soft skills 日志提炼、反死记硬背审计、注入方式与 10m A/B 实验结果（bank-A k=5、bank-B k=1）及限制。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [测评标准](../../standards/index.html) · [测评结果](../../results/index.html) · [Harness 轴](../harness/index.html) · [Model 轴](../model-compare/index.html)

## 1. 方法：从日志提炼共性工作原则

- 样本：30m bank-A 六个有效 harness 的解题日志（1,920 次任务评估，8 次失败：`log-summary` 5 次题面歧义、`bugfix-03`/`cli-tool-08`/`feature-04` 各 1 次）与工作流动作统计；失败与验证/回溯模式用于提炼**通用方法**，不写题目 ID、答案、hidden 测试名/断言或逐题补丁。
- skill 包：4 条通用原则（契约先行最小改动、项目时间盒与批处理、边界/异常/格式自检、收尾验证）+ 8 个 domain 通用检查清单（algorithm/data-structures/bugfix/feature/migration/config-migration/data-processing/cli-tool）；合并包 `ops/aihub-skills/skills/pack.md`（4,266 bytes）。
- 注入：`run_project.py --skill-file` 将通用指导前置到项目 prompt，写入 run 的 `SKILL.md`，result/summary 记录 `skill_file`/`skill_sha256`；任务/题库/verifier/模型/harness/cap 不变。
- 反死记硬背审计：`SKILL_AUDIT.md` 全文扫描任务 ID、hidden 断言、具体数值/答案与逐题补丁，结果 PASS（0 必须删除/改写行）；hidden 规范歧义不进入 skill，应回到题面/README 修复。

## 2. 10m A/B 结果（固定 pi + deepseek-flash，24 题=1 项目，cap 600s）

| 条件 | n | 严格完整 | 整体交付耗时均值(s) | completeness 均值 | 结论 |
| --- | ---: | ---: | ---: | ---: | --- |
| A_base（bank-A，无 skill） | 5 | 5/5 | 246.30 | 1.000 | baseline |
| A_skill（bank-A，+skill） | 5 | 5/5 | 236.91 | 1.000 | 均值 -9.39s / **-3.8%**；5 次配对 4 次快、1 次慢（+56s），噪声同量级，**无可确认收益** |
| B_base（held-out bank-B，无 skill） | 1 | 0/1（cap 超时） | 600.08* | 1.000 | 超时右删失；24/24 通过但 strict complete=false |
| B_skill（held-out bank-B，+skill） | 1 | 1/1 | 488.66 | 1.000 | 表观 -111.42s / -18.6%，仅 k=1 方向性参考 |

`*` B_base 为 600s cap 右删失；B 只完成 r1（原计划 k=5，因时间停止），未补造。A/B 均在 10m 诊断档完成；A 属同源 in-sample（skill 由 30m bank-A 日志提炼），B 才是 held-out 任务内容。

## 3. 解读、限制与下一步

- **结论：方向可行，但本轮效果小且不确定**。10m bank-A 均值 -3.8% 与单次波动同量级，不能宣称统计显著；held-out B 的 k=1 正向信号（且 base 超时）只能作为继续验证动机，不能当作稳定收益。
- **本轮未证明收益**：所有 10m 运行任务级均 24/24、quality 5.0，质量饱和；耗时差可能来自通用流程（少探索/早收尾/验证）与模型服务波动，无法分解。
- **下一步**：在正式 30m bank-A（64 题、k=5、cap 1800s）做独立对照；增加 held-out bank-B 的 k；把 skill 拆成单条做 ablation；按 domain 触发而非全量拼接，测量 token/回合开销；避免题目/隐藏断言泄漏。
- 证据：`ops/aihub-skills/README.md`、`RESULTS_10M.md`、`comparison-10m.json`、`analysis.json`、`SKILL_AUDIT.md`、`30M_EXPERIMENT.md`、`ops/aihub-openworker-30m/`；原始结果 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`。
