---
title: AIHub 详细：测评结果
lead: 正式项目级整档交付：每个（harness×档位×题库×repeat）一个完整项目环境，不按单题拆容器/沙箱/cgroup/逐题 timeout。以“整体交付耗时”为主指标之一（每次项目交付 wall-clock；k=5 全部 run 纳入，超时按 cap 右删失标注）与完整性并列；3m cap 180s、10m cap 600s；30m 旧逐题结果仅历史，full 为外部 Top 30。
description: 测评结果：3m/10m 项目级 k=5 七臂整体交付耗时（5次均值+明细）、完整性、超时/失败；30m 旧逐题仅历史；100m/full 说明。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html)

**项目级口径（正式）。** 3m/10m 以整个项目（8/24 题）一次交付：每个（harness×档位×repeat）一个独立工作区/HOME/进程组（同机进程级隔离，非容器/cgroup 硬配额；7 臂同机同 uid 并发），同一项目包/工具链/模型 `modelhub/deepseek-flash` max/日期/版本/cap；**不按单题拆容器/沙箱/cgroup 或逐题 timeout**。独立 verifier 在交付后校验可见/隐藏测试、完整性与允许路径。**整体交付耗时** = 每次项目交付从开始到进程结束的 wall-clock；**5 次全部纳入**，超时/未退出 run 在 cap 时刻右删失并标 `*`（cap 不是实际完成时间）。`completeness`=通过/计划题数；`完整/5`=全部通过且完整性通过、退出码 0、无超时/错误的次数，作为可靠性辅助，不替代整体交付耗时。k=5、7 臂全纳入。

## 1. 3m 整体交付耗时（8 题=1 项目，cap 180s，k=5）

| Harness | 整体交付耗时均值(s) | 完整/5 | completeness 均值 | 超时 |
| --- | ---: | ---: | ---: | ---: |
| opencode | **33.44** | 5/5 | 1.000 | 0 |
| claude-code | 46.33 | 5/5 | 1.000 | 0 |
| pi | 52.10 | 4/5 | 0.975 | 0 |
| openworker | 66.01 | 5/5 | 1.000 | 0 |
| antigravity | 88.84 | 4/5 | 0.975 | 0 |
| dsh | 172.17* | 1/5 | 1.000 | 4 |
| codex | 175.54* | 3/5 | 1.000 | 2 |

\* 超时/未退出 run 以 cap 右删失；`*` 行均值包含 cap，不能当实际完成耗时；5 次明细见报告/证据。3m：`opencode` 整体交付耗时均值最低且 5/5 完整；`claude-code`、`openworker` 也 5/5；`pi`、`antigravity` 4/5（各一次 `log-summary` hidden 规范歧义）；`dsh` 4 次超时、`codex` 2 次超时。

## 2. 10m 整体交付耗时（24 题=1 项目，cap 600s，k=5）

| Harness | 整体交付耗时均值(s) | 完整/5 | completeness 均值 | 超时 |
| --- | ---: | ---: | ---: | ---: |
| opencode | **164.98** | 5/5 | 1.000 | 0 |
| pi | 227.59 | 5/5 | 1.000 | 0 |
| openworker | 328.72 | 5/5 | 1.000 | 0 |
| antigravity | 334.24 | 5/5 | 1.000 | 0 |
| claude-code | 341.07 | 5/5 | 1.000 | 0 |
| codex | 389.38 | 4/5 | 0.992 | 0 |
| dsh | 577.93* | 1/5 | 1.000 | 4 |

\* 超时 run 以 cap 右删失；`*` 行均值含 cap，不能当实际完成耗时；5 次明细见报告/证据。10m：`opencode` 整体交付耗时均值最低且 5/5；`pi`、`openworker`、`antigravity`、`claude-code` 也 5/5；`codex` 4/5（r2 `bugfix-03` 失败）；`dsh` 4 次 600s 超时。

## 3. 结论、完整性说明与历史位置

- **整体交付耗时与完整性分开看。** 两档整体交付耗时均值最低都是 `opencode`（3m 33.44s、10m 164.98s）且两档 5/5 完整；`claude-code`、`openworker` 两档 5/5；`pi` 3m 4/5、10m 5/5；`dsh`/`codex` 3m 超时较多，`dsh` 10m 4/5 次触顶。完整/5 与 completeness 不得被整体耗时均值掩盖；超时 cap 不能冒充实际完成时间，也不宣称不完整交付比完整交付更快。
- **失败/重跑**：3m `log-summary` 2 次失败为 hidden 断言要求 message 去尾部空白/保留内部空格未在 prompt/README 文档化（pi r1、antigravity r4；严格计入 completeness，已记题面修订项）；10m `codex` r2 `bugfix-03` 23/24。`antigravity` 10m r2 首次 rc=-7（SIGBUS）已按标准整次重跑替换为 rc=0、213.433s、24/24。
- **30m（仅历史/旧协议）。** 旧 30m 五题库逐题结果（A–E×64、11,200 episodes、逐题 300s、4 worker/臂、28 并发）仅历史/诊断，不作项目级结论；30m 项目级（每 bank 一项目、cap 1800s×k=5）尚待重跑。
- **100m/full**：100m 6000s 为已接受超长例外（未端到端，旧 hard24 仅历史）；full=Top30 101,318 题/任务/实例，外部协议分桶、未全量跑分，不与自建混算（[全量测试](../standards/full-tests/index.html)）。
- **限制/重叠**：同机独立工作区/HOME/进程组（非容器/cgroup 隔离、无硬配额），隐藏测试同机可读，依赖 verifier+事后扫描；3m/10m 共享 `lru-cache`、`task3-migration-config`（10m 独立 22/24）。

## 4. 证据与复现

- 原始结果：`/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/{arm}/result.json`；汇总 `ops/aihub-project/comparison.json`（`analyze_project.py`）。
- 运行器 `ops/aihub-benchmark/run_project.py`（verifier `verify.py`）；复现 `run_project.py --data-dir <data> --tier 3m|10m --repeats 5`；口径见 [测评标准](../standards/index.html)。
