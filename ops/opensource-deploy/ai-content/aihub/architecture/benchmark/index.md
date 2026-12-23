---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 五档：3m/10m/30m/100m 自建 + full 外部；正式主档 30m（bank-A 64 题 = 单项目，约 30 分钟题量，k=5，cap 1800s），正交 model×harness（Harness 轴固定 deepseek-flash，Model 轴固定 dsh 待重跑）；项目级整档交付，整体交付耗时+完整性并列；3m/10m 诊断；旧协议历史；100m 例外；full 101,318 分桶。
description: 五档、30m 正交 Harness 轴结果、3m/10m 小档诊断、旧协议历史、100m 例外、full 分桶。
asof: 2026-12-23
---

**所属总览。** [返回总览](../../index.html) · [测评标准](../../standards/index.html) · [Soft Skills 实验](../../evaluation/soft-skills/index.html) · [测评结果](../../results/index.html) · [Harness 轴](../../evaluation/harness/index.html) · [Model 轴](../../evaluation/model-compare/index.html)

## 分级（含 full）

- `3m` L0：8 题 = 1 项目（冒烟）；k=5，cap 180s；小档诊断。
- `10m` L1：24 题 = 1 项目（Bank A fast 子集）；k=5，cap 600s；小档诊断。
- `30m` L2：**bank-A 64 题 = 1 个项目（约 30 分钟题量）**；k=5，cap **1800s**；**正交主档**。
- `100m` L3：88 题（fast 64 + hard 24）= 1 项目；cap 6000s，已接受超长例外，未端到端；参考档不排名。
- `full`：full-tests Top 30（101,318 题/任务/实例）；按 benchmark 分桶、固定官方版本/verifier；未全量跑分。

## 正式口径：项目级整档交付 + 正交 model×harness

交付单元是**整个档位项目**：每（harness×档位×repeat）一个完整项目环境，全题一次性交付，不拆单题容器/沙箱/逐题 timeout，仅档位级 cap（超时杀进程组），每 repeat 7 臂同机并发。`completeness=通过/计划`（独立 verifier 事后校验）；`complete`=全 pass+完整性通过+rc=0+未超时/错误。主指标：**整体交付耗时**（每 run wall-clock，k=5 全纳入，超时按 cap 右删失标 `*`）与完整性**并列**。**正交**：Harness 轴固定 ModelHub `deepseek-flash`（max）只变 harness；Model 轴固定 `dsh 0.3.0-rc.4` 只变模型、同 30m 标准**待统一重跑**；禁止混算。

## 30m 统一 bank-A 正交 Harness 轴结果（k=5×7 臂，cap 1800s）

数据：原 6 臂 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223`（30 run）；openworker 修复后单独补跑 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223`（5 run，非同一轮；`PROJECT_TASKS.md` 短指针）；整体耗时=5 次均值(s)。

| Harness | 均值(s) | 完整/5 | completeness | 超时 |
| --- | ---: | ---: | ---: | ---: |
| openworker（修复后） | **415.16** | 2/5 | 0.975 | 0 |
| opencode | **518.02** | 3/5 | 0.991 | 0 |
| pi | 850.58 | 4/5 | 0.997 | 0 |
| antigravity | 916.43 | 4/5 | 0.997 | 0 |
| claude-code | 940.63 | 4/5 | 0.997 | 0 |
| codex | 1021.65 | 4/5 | 0.997 | 0 |
| dsh | 1446.75* | 3/5 | 0.997 | 1 |

- **openworker 修复后重跑**：30m 原 5/5 rc=1 是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；shim 以 `PROJECT_TASKS.md`+短指针修复后 k=5 均值 **415.16s**、complete **2/5**、completeness **0.975**、0 超时；旧失败保留历史。
- **耗时与完整性并列**：`openworker` 均值最低（415.16s）但完整仅 2/5（0.975，8 题次失败）；4/5 完整臂中 `pi` 850.58s 最低；`opencode` 518.02s/3/5（0.991）；`antigravity` 916.43s、`claude-code` 940.63s、`codex` 1021.65s 均 4/5；`dsh` 1446.75* 3/5 含 1 次 cap 右删失。无臂在耗时与完整性同时领先，**不宣称 SOTA**。
- **失败/超时**：openworker 8 题次失败（data-structures-04×2、cli-tool-06/07/08、log-summary、data-processing-03、json-to-env）；其余 6 臂共 8 题次（log-summary×5 为 hidden 空白歧义；opencode cli-tool-08/feature-04、antigravity bugfix-03 各 1）；`dsh` r4 在 cap 被 SIGKILL 但快照 64/64（deadline-full，3/5 strict）。

## 3m / 10m 项目级小档诊断（非正式 30m 结论）

数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r1–r5`（各 35 次整档交付，0 verify 异常）；「均值(s)/完整」。

- **3m**（8 题=1 项目，cap 180s）：opencode 33.44/5/5、claude-code 46.33/5/5、pi 52.10/4/5、openworker 66.01/5/5、antigravity 88.84/4/5、dsh 172.17*/1/5、codex 175.54*/3/5。
- **10m**（24 题=1 项目，cap 600s）：opencode 164.98/5/5、pi 227.59/5/5、openworker 328.72/5/5、antigravity 334.24/5/5、claude-code 341.07/5/5、codex 389.38/4/5、dsh 577.93*/1/5。

\* cap 右删失。**超时** dsh 3m/10m 各 4、codex 3m 2；**失败** 3m `log-summary`（pi r1、antigravity r4，7/8）、10m codex r2 `bugfix-03`（23/24）；antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0、213.433s）。两档仅诊断，不替代 30m 主档。

## 历史参考（不混算）

- **旧 30m 五题库逐题协议**：A–E×64×k=5×7 臂、300s/题、4 worker/臂、28 并发（25 run、11,200 episodes、267 失败、13 超时；正确交付率 97.31%–97.88%；翻转见 `ops/aihub-multibank/`）**仅历史**，不作项目级结论。
- **旧六臂**：`harness.html` v035（24 题 Terminal-Bench 类、k=3、effort=high、32 并发）与 `model-compare.html` v006（固定 dsh、24 题×k=1、90 模型面）归档于 [Harness 轴](../../evaluation/harness/index.html)/[Model 轴](../../evaluation/model-compare/index.html)，不进入 30m 正交矩阵；旧 `benchmark-30min`/`benchmark/sixarm` 页、旧 30m 逐题质量门（120s/题）同属旧协议。

## 100m 例外与 full 分桶

**100m**：6000s **已接受超长例外**（88 题=fast 64+hard 24，未端到端；旧 hard k=2 为历史），不参与排名。**full**：Top 30 合计 **101,318** 题/任务/实例 = Top10 29,589 + Top11–30 71,729（单位非同质），按 benchmark 分桶、固定官方版本/verifier，不混算单一 SOTA，也不与自建 3m–100m 混算；未全量跑分（[全量测试](../../standards/full-tests/index.html)）。

## 复现与限制

- **复现/补跑**：openworker 为修复后单独单臂 k=5 补跑（`PROJECT_TASKS.md` 回退，非原 7 臂同轮）；其余 6 臂同轮；`run_project.py` + 独立 verifier；分析 `analyze_project.py`；口径见 [测评标准](../../standards/index.html) · [Soft Skills 实验](../../evaluation/soft-skills/index.html)。
- **限制**：k=5、单题库（bank-A），不作跨题库/domain/显著性结论；同机工作区/HOME/进程组（非容器/cgroup、无硬配额）；隐藏测试同机可读，依赖 verifier+扫描；Model 轴（固定 dsh）统一重跑待做。
