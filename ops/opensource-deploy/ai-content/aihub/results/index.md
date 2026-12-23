---
title: AIHub 详细：测评结果
lead: 正式项目级整档交付：每个（harness×档位/题库×repeat）一个独立交付环境，不按单题拆容器/沙箱/cgroup/逐题 timeout；完整性优先，只有完整交付才比 makespan。3m（8 题/项目，cap 180s）与 10m（24 题/项目，cap 600s）各 7 臂×k=5，独立 verifier 交付后校验；30m 旧逐题结果仅历史，100m 6000s 为超长例外，full Top30 为外部协议。
description: 测评结果：3m/10m 项目级整档交付（完整交付次数/5、completeness、完整交付 makespan、超时与失败任务）；30m 旧逐题协议仅历史；100m 例外与 full Top30。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html)

**项目级口径（正式）。** 3m/10m 以整个项目（8/24 题）一次交付：每个（harness×档位×repeat）一个独立工作区/HOME/进程组（同机进程级隔离，非容器/cgroup 硬配额；7 臂同机同 uid 并发），同项目包/工具链/模型 `modelhub/deepseek-flash` max/日期/版本/cap；**不按单题拆容器/沙箱/cgroup 或逐题 timeout**。独立 verifier（`ops/aihub-benchmark/verify.py`）交付后校验可见/隐藏测试、完整性与允许路径。`completeness`=通过/计划题数，`complete`=全部通过且完整性通过、无超时/错误，`makespan`=项目整体 wall-clock；**仅完整交付比速度，不完整/超时不以部分时间比较，cap 超时不作完成时间**。k=5、7 臂全纳入；3m 与 10m 共享 `lru-cache`、`task3-migration-config`（10m 独立题 22/24），是预先存在的题集重叠。

## 1. 3m 项目级结果（8 题 = 1 项目，cap 180s，k=5）

| Harness | 完整/5 | completeness 均值(min–max) | 完整 makespan 中位(min–max,s) | 超时 | 失败任务 |
| --- | ---: | --- | --- | ---: | --- |
| **opencode** | 5/5 | 1.000 (1.000–1.000) | **33.3 (28.2–40.4)** | 0 | 0 |
| **claude-code** | 5/5 | 1.000 (1.000–1.000) | 40.4 (28.2–72.6) | 0 | 0 |
| **openworker** | 5/5 | 1.000 (1.000–1.000) | 65.6 (55.7–78.3) | 0 | 0 |
| pi | 4/5 | 0.975 (0.875–1.000) | 44.3 (36.2–71.5) | 0 | log-summary r1 |
| antigravity | 4/5 | 0.975 (0.875–1.000) | 98.5 (82.6–103.8) | 0 | log-summary r4 |
| codex | 3/5 | 1.000 (1.000–1.000) | 175.2 (164.1–178.3) | 2 (r3,4) | 0 |
| dsh | 1/5 | 1.000 (1.000–1.000) | 140.7 (140.7–140.7) | 4 (r1,2,3,5) | 0 |

- 35 次交付：27 完整、6 超时（dsh 4、codex 2）、2 失败（均 `log-summary`），0 `run_error`。超时 run 截止时 8/8 但记不完整，wall≈180s 不进入 makespan；pi/antigravity 因 1 题失败为 4/5，完整性优先不因 pi 中位 44.27s 快而前移。

## 2. 10m 项目级结果（24 题 = 1 项目，cap 600s，k=5）

| Harness | 完整/5 | completeness 均值(min–max) | 完整 makespan 中位(min–max,s) | 超时 | 失败任务 |
| --- | ---: | --- | --- | ---: | --- |
| **opencode** | 5/5 | 1.000 (1.000–1.000) | **157.4 (129.4–232.9)** | 0 | 0 |
| pi | 5/5 | 1.000 (1.000–1.000) | 253.7 (141.5–282.1) | 0 | 0 |
| openworker | 5/5 | 1.000 (1.000–1.000) | 322.6 (172.1–513.4) | 0 | 0 |
| claude-code | 5/5 | 1.000 (1.000–1.000) | 333.0 (260.0–432.6) | 0 | 0 |
| antigravity | 5/5 | 1.000 (1.000–1.000) | 343.1 (213.4–407.7) | 0 | 0 |
| codex | 4/5 | 0.992 (0.958–1.000) | 396.4 (370.3–397.5) | 0 | bugfix-03 r2 |
| dsh | 1/5 | 1.000 (1.000–1.000) | 489.3 (489.3–489.3) | 4 (r1,2,4,5) | 0 |

- 35 次交付：30 完整、4 超时（dsh，wall≈600s）、1 失败（codex r2 `bugfix-03`，23/24），0 `run_error`；dsh 超时记不完整，codex 4/5（中位 396.36s）慢于全部 5/5 臂（排名低于）。

## 3. 结论、档位边界与历史说明

- **结论（完整性优先）。** 两档均 5/5 的是 opencode、claude-code、openworker，其中 **opencode 完整交付 makespan 中位最低**（3m 33.27s、10m 157.41s）。10m 五臂 5/5、3m 仅三臂；pi 3m 4/5、10m 5/5（253.74s）；dsh 两档均 1/5（各 4 超时），**不完整/超时不与完整比时间、不产生部分时间排名**。仅两档项目级数据，不扩展为跨档/全题库 SOTA。
- **30m（仅历史/旧协议）。** 旧 30m 五题库逐题结果（A–E×64 题、11,200 episodes、逐题 300s、4 worker/臂、28 并发）仅历史/诊断，不作项目级结论；30m 项目级（每 bank 一项目、cap 1800s×k=5）尚待重跑。
- **100m/full。** 100m 6000s 为已接受超长例外（未端到端，旧 hard24 仅历史）；full=Top30 101,318 题/任务/实例，外部协议分桶、未全量跑分，不与自建混算（[全量测试](../standards/full-tests/index.html)）。

## 4. 证据与复现

- 原始结果：`/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/{arm}/result.json`；汇总 `ops/aihub-project/comparison.json`（`analyze_project.py`）。
- 运行器 `ops/aihub-benchmark/run_project.py`（verifier `verify.py`）；复现 `run_project.py --data-dir <data> --tier 3m|10m --repeats 5`；口径见 [测评标准](../standards/index.html)。

- 重跑/限制：antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0, 213.433s）；同机独立工作区/HOME/进程组（非容器/cgroup 隔离、无硬配额），隐藏测试同机可读，依赖 verifier+事后扫描；3m/10m 重叠 lru-cache、task3-migration-config；3m log-summary 失败为 hidden 规范歧义（严格计入）。
