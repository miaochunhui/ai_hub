---
title: AIHub 详细：测评标准
lead: 五档：3m/10m/30m/100m 自建 + full 外部。正式主档为 30m（银行 A 64 题 = 单项目，约 30 分钟题量）：固定模型 deepseek-flash 测评 harness，固定 harness dsh 测评模型，构成正交 model×harness 矩阵；项目级整体交付耗时+完整性，k=5，cap 1800s。
description: AIHub 测评标准：五档、30m 正交 model×harness、统一题库与标准、项目级整体交付耗时+完整性、独立 verifier、隔离限制与复现。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html) · [Harness 轴](../results/index.html) · [Model 轴](../results/index.html) · [Soft Skills 实验](../results/index.html)

## 五档与协议

| 档位 | 项目交付内容 | 协议与上限 | 状态 |
| --- | --- | --- | --- |
| `3m` | 8 题 = 1 项目 | k=5；cap 180s；整项目一次交付 | 小档诊断 |
| `10m` | 24 题 = 1 项目 | k=5；cap 600s；整项目一次交付 | 小档诊断 |
| `30m` | **64 题（bank-A）= 1 个项目** | k=5；cap **1800s**；整项目一次交付；单项目约 30 分钟题量 | **正交主档** |
| `100m` | 88 题（fast 64 + hard 24）= 1 项目 | cap 6000s；已接受超长例外；未端到端 | 参考档 |
| `full` | full-tests Top 30 外部题库（101,318 题/任务/实例） | 按 benchmark 分桶、固定官方版本/verifier；外部协议独立 | 全量外部档 |

**统一题库：** 30m 主档使用 bank-A 64 题（8 categories ×8，validator 64/64）；旧 5-bank A–E（各 64 题）逐题/domain 研究、旧 30m 逐题质量门（120s/题、k=1）仅历史/诊断，不混入当前 30m 正交主档；3m/10m 为同源子集的小档诊断；100m 6000s 例外保留；full 外部 Top 30 尚未全量跑分。

## 1. 正交 model×harness 测评

- **Harness 轴（当前）**：固定模型 ModelHub `deepseek-flash`（max），仅改变 harness；7 臂 `pi`、`opencode`、`claude-code`、`dsh`、`codex`、`antigravity`、`openworker`；统一 30m bank-A 64 题、单项目交付、k=5、cap 1800s。
- **Model 轴（固定 harness `opencode 2.5.1`）**：只改变 ModelHub 模型，同用 30m bank-A 64 题、k=5、cap 1800s、整体交付耗时 + pooled completeness；已完成 4 个代表模型（GPT-6.2-Sol 329.50s/1.0000、Flash 354.86s/0.9969、V4-Flash 380.28s/0.9938、GPT-6.3-Astra 387.61s/1.0000）；历史 v006 固定 dsh 24 题×k=1 仅参考，不混算。
- **禁止混算**：历史 `harness.html` v035（24 题 Terminal-Bench 类、六臂、k=3、effort=high、32 并发/16GB）与 `model-compare.html` v006（固定 dsh、24 题×k=1、90 模型面）已整合为 AIHub 参考页（见 [Harness 轴](../results/index.html)、[Model 轴](../results/index.html)），仅历史参考，不进入 30m 正交矩阵；不同任务集/协议/模型/harness/超时/并发不得混算。
- **openworker 30m 修复**：原 5/5 rc=1 为 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；shim 写 `PROJECT_TASKS.md` + 短指针后重跑 k=5 得 415.16s/2/5/0.975（0 超时）；真实基础设施失败仍须如实标注/单列，不能伪造。
- **当前状态**：Harness 轴 30m 项目级 k=5 数据在 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r1..r5` 产出，须 5 份 `summary.json` 齐全后才汇总为正式结论，见 [测评结果](../results/index.html)；Model 轴 30m 统一重跑待做；30m 5-bank 逐题结果仅历史/domain 诊断。

- **Soft-skill 软约束（可选层）**：可从 agent 解题日志提炼通用工作原则（禁止题目/答案/hidden 断言泄漏），经 anti-memorization 审计后作为可开关 prompt 注入；不改变模型/harness/题库/verifier；需用同协议 A/B 对照并披露样本/噪声限制（当前 10m pi 实验 -3.8% 均值、噪声同量级，尚未证明稳定收益，见 [Soft Skills 实验](../results/index.html)）。

## 2. 项目级交付与主指标

- **交付单元**：30m 是 64 题一个完整项目；3m/10m/100m 各自整档一个项目；harness 一次获得包含全部题目的项目工作区，不按单题拆容器/沙箱/cgroup 或逐题 timeout，仅档位级 cap。
- **完整性（主指标）**：`completeness_r = 独立 verifier 通过题数 / 计划题数`（逐题二值判定，无部分分）；**`completeness 均值` = 全部 k=5 次 run 的题级 pooled 通过率 `Σ tasks_passed_r / Σ tasks_planned_r`**。每臂同 bank-A 64 题×5=320 题次、同 verifier/同分母；全部 scheduled runs 纳入，**不按 complete/timeout 筛选、不剔除失败/超时 run**；每题等权（8 类×8 题=每类 1/8），不按难度/耗时/token/quality 加权；超时 run 用 cap 时刻交付快照 completeness 计入并在超时列单列（如 dsh r4 64/64，deadline-full）；基础设施失败单列、不混入能力比较。`complete`/完整/5 仅辅助诊断，不再作为结果主表列或公平性门槛。只有同题库/同题集/同分母/同 verifier 才可横向比较；跨 bank/档位/旧协议不可比。
- **整体交付耗时（主指标）**：每个项目交付 run 从开始到进程结束的 wall-clock；k=5 **全部 5 次 run 纳入**，报告 5 次均值+5 次明细/范围；超时/未退出 run 在 cap 时刻右删失并标 `*`，不得把 cap 当实际完成时间；与 `completeness 均值` **并列**报告，不得只报 complete-only makespan 而隐藏失败/超时 run；`time_to_complete`/`completeness@deadline`/complete-only makespan 仅辅助；不宣称不完整/超时 run 更快。
- **总时限**：3m 180s、10m 600s、30m/项目 1800s、100m 6000s（已接受超长例外）、full 按 benchmark 协议；无逐题 300s/逐题 timeout；全局 cap 超时记不完整/失败并右删失；OOM/基础设施异常按整次交付失败/异常记录，例外重跑也须整次交付并保留原始记录。
- **k=5**：不设 3/3、5/5 全通过门；报告 completeness 均值（pooled）、失败/超时明细；完整交付次数仅辅助，不能仅凭单次快宣称 SOTA。

## 3. 公平性、环境与复现

- 所有 harness 同项目包、同工具链、同模型/版本/日期、同全局 cap、同隐藏测试/verifier；本次实现为同机独立工作区/HOME/进程组（非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发）；隐藏测试位于同机数据根可读，依赖独立 verifier 与事后轨迹/完整性扫描；不宣称容器级隔离/资源配额。
- 每 repeat 7 臂并行 = 7 个独立项目交付环境（每臂一个项目），repeat 间顺序；不是 28 个逐题 worker；同一 harness 内部是否并行自定；不得为某方案放宽限制。
- 旧逐题协议（300s/题、逐题 cgroup/目录、4 worker/臂、5-bank 逐题排名）仅历史/诊断，不作项目级正式结论；新 30m 结果由 `ops/aihub-benchmark/run_project.py --data-dir <bank-A> --out-root <dir> --tier 30m --repeats 5` 产出（每臂一个项目工作区，交付后独立 verifier），再由 `ops/aihub-project/analyze_project.py --root <dir> --tiers 30m --out <comparison.json>` 汇总；3m/10m 复现命令同（`--tier 3m|10m`）；5 份 `summary.json` 齐全前不写正式结论。
- **full 分桶**：按 benchmark 分别报告，固定官方版本/快照/verifier、独立协议与隔离环境，先 pilot 再聚类对比；不与自建档混算单一排名。
- SLA deadline、逐题 p50/p95、逐题超时仅诊断/历史对照；100m 6000s 例外与 full 外部档按前述分桶。
