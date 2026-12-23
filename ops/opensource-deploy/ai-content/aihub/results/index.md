---
title: AIHub 详细：测评结果
lead: 正交 model×harness：正式主档 30m（bank-A 64 题=单项目、k=5、cap 1800s、整体交付耗时+完整性）。Harness 轴固定 deepseek-flash（已完成）；Model 轴固定 dsh 待统一重跑；3m/10m 与旧逐题/v035/v006 仅历史。
description: 30m Harness 轴七臂整体交付耗时均值(s)+范围、完整/5、completeness、超时；openworker 长 prompt 拒绝已修复重跑；3m/10m 与旧 v035/v006 仅历史。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html) · [Harness 轴](../evaluation/harness/index.html) · [Model 轴](../evaluation/model-compare/index.html) · [Soft Skills 实验](../evaluation/soft-skills/index.html)

## 1. 正交 model×harness 矩阵与轴说明

| 轴 | 固定 | 变化 | 统一 30m 协议 | 状态 |
| --- | --- | --- | --- | --- |
| **Harness 轴** | 模型 ModelHub `deepseek-flash` (max) | 7 臂 harness | 64 题 = 单项目、k=5、cap 1800s | **已完成 5 次重复**（§2） |
| **Model 轴** | harness `dsh` 0.3.0-rc.4 | 模型 | 同上（同一题库/标准） | **统一 30m 待重跑**，暂无正式结论 |

- **主指标（并列）**：**整体交付耗时** = 每次项目交付 wall-clock（k=5 全纳入；超时按 cap 右删失标 `*`）；**完整性** = `完整/5`（全通过+完整性通过+`rc=0`+无超时/错误）与 `completeness=通过/计划`（独立 verifier 交付后校验）。不按单题拆沙箱/逐题 timeout，仅档位级 cap。仅完成统一 30m 协议的组合进入矩阵，其余仅历史参考、不混算不排名。

## 2. Harness 轴 30m 项目级结果（固定 deepseek-flash，64 题×k=5，cap 1800s）

| Harness | 整体交付耗时均值(s) | 5 次范围(s) | 完整/5 | completeness 均值 | 超时 | 失败/备注 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| openworker | **415.16** | 385.6–438.6 | 2/5 | 0.975 | 0 | 修复后重跑（§3）；r2 5 题、r3 1 题、r5 2 题失败 |
| opencode | 518.02 | 425.3–688.8 | 3/5 | 0.991 | 0 | r4 `cli-tool-08`+`log-summary`；r5 `feature-04` |
| pi | 850.58 | 634.0–1293.9 | 4/5 | 0.997 | 0 | r4 `log-summary` |
| antigravity | 916.43 | 727.1–1118.8 | 4/5 | 0.997 | 0 | r2 `bugfix-03` |
| claude-code | 940.63 | 649.0–1368.4 | 4/5 | 0.997 | 0 | r3 `log-summary` |
| codex | 1021.65 | 638.8–1330.3 | 4/5 | 0.997 | 0 | r4 `log-summary` |
| dsh | 1446.75* | 1073.4–1800.1* | 3/5（全内容 4/5） | 0.997 | 1 | r4 cap*（completeness=1.0）；r2 `log-summary` |

- `*` dsh r4 以 1800.081s 触顶 cap 右删失（completeness=1.0，不计 strict complete）；均值含 cap，非实际完成耗时。antigravity r4/r5 首次因 antigravity CLI `--print-timeout 880s` 被截断，已整次重跑替换为 1106.8/1118.8s（r1–r3 未重跑；原结果覆盖，敏感度见 report）；5 次明细见 report/证据。
- **结论（表按整体交付耗时均值升序）**：`openworker` 均值最低（415.16s）但仅 2/5 完整；`opencode` 518.02s/3/5；4/5 完整臂中 `pi` 850.58s 最低；`antigravity` 916.43s、`claude-code` 940.63s、`codex` 1021.65s；`dsh` 3/5 且 1 次 cap。**不宣称不完整/超时 run 更快**，均值不掩盖完整/5 与 completeness。

## 3. openworker 修复后重跑（原为长 prompt 被拒绝，非 ModelHub API 故障）

- **根因/修复**：ModelHub API 可用（3m 短 prompt 正常）；30m 80KB prompt 被 OpenWorker harness 拒绝（rc=1, 6–7s）。shim 将 >40000B 规格写入 `PROJECT_TASKS.md` + 短指针，任务/模型/标准不变。
- **修复后 k=5**：均值 **415.16s**，complete **2/5**，completeness **0.975**，0 超时；失败见上表；证据 `ops/aihub-openworker-30m/REPORT.md`、共享 `aihub-openworker-30m-20261223/`；旧 5/5 rc=1 保留历史。

## 4. 历史诊断：3m/10m 项目级（小档）

3m/10m 项目级 k=5 结果（整体交付耗时均值/完整/5）见 `ops/aihub-project/report.md`；不混算。原始数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/<arm>/result.json`。

## 5. 历史参考（不混算、不排名）

- 旧 30m 五题库逐题（A–E×64、11,200 episodes、逐题 300s、4 worker/臂）与旧 30m 逐题质量门基线（120s/题、k=1）仅历史/domain 诊断，见 [30 分钟快速基准](../architecture/benchmark-30min/index.html)。
- `harness.html` v035（六臂、24 题 Terminal-Bench 类、k=3、effort=high）→ [Harness 轴测评](../evaluation/harness/index.html)；`model-compare` v006（固定 dsh、24 题×k=1、90 模型面）→ [Model 轴测评](../evaluation/model-compare/index.html)。
- 100m（6000s）为已接受超长例外；full=full-tests Top 30（101,318）外部协议分桶、未全量跑分（[全量测试](../standards/full-tests/index.html)）。

## 6. 证据与复现

- 原始结果：`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/result.json`（原 6 臂）与 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/result.json`（修复后补跑）；日志同名 `_full.log`。
- 运行/汇总：`ops/aihub-benchmark/run_project.py`；`ops/aihub-project/analyze_project.py --root <data> --tiers 30m --out /tmp/30m_analysis.json`（`status=complete`，5/5 repeats）。复现 `run_project.py --data-dir <bank-A> --out-root <dir> --tier 30m --repeats 5`。
- Soft Skills 10m pi A/B：A k=5 均值 -3.8%（噪声同量级）；B held-out 内容变体 k=1（base 600s 右删失）；30m skill 尚无结果，见 [Soft Skills 实验](../evaluation/soft-skills/index.html)。
- 限制：同机独立工作区/HOME/进程组（非容器/cgroup、无硬配额），隐藏测试同机可读，依赖独立 verifier+事后扫描，详见 [测评标准](../standards/index.html)。
