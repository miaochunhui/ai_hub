---
title: AIHub 详细：测评标准
lead: 五档：3m/10m/30m/100m 自建 + full 覆盖全量测试（full-tests）Top 30 外部题库。正式口径为“整档/题库完整项目交付”：每个（harness×档位/题库×repeat）一个独立交付环境，completeness 优先、整体 makespan 次之；不按单题拆容器/沙箱/限额。
description: AIHub 测评标准：五档协议、项目级整体交付、完整性与整体耗时、独立环境与独立 verifier、超时/OOM、full 分桶与复现命令。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [全量测试](./full-tests/index.html) · [数据共享](../data-sharing/index.html)

## 五档与协议

| 档位 | 项目交付内容 | 协议与上限 | 状态 |
| --- | --- | --- | --- |
| `3m` | 8 题 = 1 个完整项目 | k=5；项目全局 cap 180s；整项目一次交付 | 正式项目档 |
| `10m` | 24 题 = 1 个完整项目 | k=5；项目全局 cap 600s；整项目一次交付 | 正式项目档 |
| `30m` | 5 个独立题库 A–E（各 64 题 = 1 个项目） | k=5；每个 bank 项目 cap 1800s；整 bank 一次交付 | 项目级重跑待做（当前仅旧逐题历史） |
| `100m` | 88 题 = 1 个完整项目 | 项目 cap 6000s；**已接受超长例外**；未端到端 | 超长参考档 |
| `full` | full-tests Top 30 外部题库（101,318 题/任务/实例） | 按 benchmark 分桶、固定官方版本/verifier；外部协议独立 | 全量外部档 |

**full 档：** Top 30 合计 101,318 = Top 10 的 29,589 + Top 11–30 的 71,729（单位含题/任务/实例，非同质样本）；按 benchmark 分桶独立运行、分开报告，不混算成单一 SOTA，也不与自建 3m–100m 混算；外部题库尚未全量跑分。

## 1. 项目级交付与评分（正式口径）

- **交付单元**：3m/10m/100m 是整个档位一个项目；30m 是每个 bank 一个项目；harness 一次获得包含全部题目的项目工作区，不再按单题拆独立目录沙箱、cgroup 或逐题 timeout。
- **执行环境与独立 verifier**：每个（harness×档位/题库×repeat）一个独立工作区/HOME/进程组（本数据为同机进程级隔离，非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发）；同一初始项目包、同一模型/版本/cap，但不共享工作区，不能宣称容器级资源隔离。隐藏测试不在 agent 工作区，但位于同机数据根（同 uid 可读），依赖事后轨迹/完整性审计；verifier 在交付结束后对产物快照独立逐题运行。
- **完整性与整体交付耗时并列为两个主指标**：独立 verifier 逐题校验可见/隐藏测试、完整性/未篡改与允许路径；`completeness = 通过题数 / 计划题数`；`complete delivery` = 全部题目 pass + 完整性通过 + 无基础设施/超时异常。必须报告每臂 k 次完整交付计数、任务级 completeness（可附 Wilson CI）、quality 与失败明细。
- **整体交付耗时（主指标）**：每个项目交付 run 从开始到进程结束的 wall-clock；k=5 **全部 run 纳入**，每臂报告 5 次均值 + 5 次明细/范围。超时/未退出 run 在全局 cap 时刻右删失并标 `*`，不得把 cap 当实际完成时间；`completeness`/完整交付次数与整体交付耗时**并列展示**，不得只报 complete-only makespan 而隐藏失败/超时 run。`time_to_complete`、`completeness@deadline`、完整交付 makespan 仅作辅助诊断；不把不完整/超时 run 说成完整交付更快。
- **总时限**：3m 180s、10m 600s、30m 每 bank 项目 1800s、100m 6000s（已接受超长例外）；full 按各 benchmark 协议。无逐题 300s/逐题 timeout；全局 cap 超时记为不完整/失败，不把 cap 当真实完成时间；OOM/基础设施异常按整次交付失败或异常处理，重跑整次交付。
- **k=5 与可靠性**：不设 3/3、5/5 全通过门；报告 5 次完整交付次数与任务级 completeness/CI。若完整交付次数少，即使单次快也不能称 SOTA。

## 2. 公平性与可复现

- 所有 harness 使用同一项目包、同一工具链、同一模型（`modelhub/deepseek-flash` max）、同日期/版本、同全局 cap、同一隐藏测试/verifier；本次实现为同机同 uid 并发，无 cgroup/CPU/内存/磁盘/网络硬配额，不宣称容器级资源隔离；同一 harness 内部是否并行自行决定；不得为某方案放宽限制。
- 3m/10m 每 repeat 7 臂并行 = 7 个独立项目交付环境（每臂一个项目），repeat 间顺序运行；不是 28 个逐题 worker，也不按题级并发（旧 4 worker/臂/逐题 episode 为历史/旧协议）。30m 每 bank 项目按同一规则；full 按 benchmark 分桶。
- 旧逐题协议（300s/题、逐题 cgroup/目录、4 worker/臂、5-bank 逐题排名）的结果仅标为历史/旧协议/诊断，不作为项目级正式结论；新正式结果由 `run_project.py --tier 3m|10m --repeats 5`（每臂一个项目工作区/HOME/进程组）产出，证据在共享目录；30m 项目级尚未产出，当前 30m 仅保留旧逐题历史。

## 3. 历史、SLA 与外部档

- SLA deadline / 逐题 p50/p95 / 逐题超时仅作诊断与历史对照，不替代项目级完整性与整体耗时主指标。
- 100m 6000s 保留已接受超长例外；full-tests Top 30 外部题库覆盖：知识/数学、编码/仓库、终端/网页/桌面、工具调用、ML、综合；Top 30 合计 101,318（Top10 29,589 + Top11–30 71,729），版本/单位口径见 [全量测试](./full-tests/index.html)。
- 复现（3m/10m）：将含 `manifest.json`/题库/隐藏测试的数据根放到可读可写位置，运行 `python3 -B ops/aihub-benchmark/run_project.py --data-dir <题库根，如 .../bank-A> --out-root <输出目录> --tier 3m|10m --repeats 5`（`--arms` 默认 7 臂：`pi,opencode,claude-code,dsh,codex,antigravity,openworker`）；按 tier 从 manifest 过滤题目，每臂一个独立项目工作区，交付后独立 verifier 校验完整性；结果写 `<out-root>/<tier>/r*/summary.json`，报告见结果页。
