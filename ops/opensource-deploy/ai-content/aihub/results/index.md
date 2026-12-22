---
title: AIHub 详细：测评结果
lead: 正式 30m 采用 5 个独立题库（A–E，各 64 题）× k=5、300s 安全上限、28 并发；所有 7 臂纳入，以正确交付率+Wilson CI、质量包容交付对比、条件耗时比与跨 bank/domain 排名稳定性判定；pi 为聚合交付/可靠性基线，但无跨全部 bank/domain 的稳定条件速度 SOTA。
description: 测评结果：30m 五题库 k=5（320 题、11,200 episodes）、可靠性、交付对比、条件耗时比、跨 bank/domain 排名反转与失败/限流说明。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html)

**测评口径。** 5 个独立 30m 题库 A–E（各 64 题 = 8 categories ×8；A 为既有题，B–E 为独立新题）；k=5；7 臂、每臂 4 worker、固定 **28 并发**（4 workers/arm，单 bank 顺序运行；70 并发 pilot 触发 ModelHub RPM 429 已作废）；单题 300s 安全上限、每 run 1800s 全局 cap；共 25 run、**11,200 episodes**；0 run_error、0 verify_error；267 失败、13 超时（dsh 11、codex 2）。模型 `modelhub/deepseek-flash` max；100m 6000s 为已接受超长例外；旧单题库 k=5/120s 保留历史，不混算。

**评价依据（所有 7 臂均纳入）。** 正确交付率 R=通过/计划，报告 aggregate、per-bank、per-domain 的 Wilson 95% CI；正式可靠性门槛为 **Wilson 95% CI 下界 ≥95%**（k=5，替代鲁棒性差的 5/5 全通过门）。**质量包容交付对比**按任务×重复：双方通过比真实耗时、仅一方通过则通过者胜、双方失败记平；失败直接算 SOTA 胜，不伪造耗时、不设任意罚分。**正确条件耗时比**只在双方均通过样本上计算 challenger/pi 几何平均耗时比 + 95% CI；SOTA 声明需同时满足可靠性门槛、交付对比显著领先、条件耗时比 CI 排除 1 且方向一致，并检查 **跨 bank/domain 稳定性**；出现排名翻转只能报告聚合基线或局部优势。

## 1. 30m 整体结果（按条件耗时比升序）

| Harness | 正确交付/计划 | 正确交付率（Wilson 95% CI） | 交付对比 vs pi（SOTA胜/challenger胜/平） | challenger/pi 条件耗时比（95% CI） | 超时 |
| --- | ---: | --- | --- | --- | ---: |
| **pi（聚合基线）** | 1564/1600 | 97.75% [96.90,98.37] | 基线 | 1.000× | 0 |
| opencode | 1566/1600 | 97.88% [97.05,98.48] | 966/614/20 | 1.052× [0.964,1.169] | 0 |
| claude-code | 1561/1600 | 97.56% [96.69,98.21] | 978/596/26 | 1.064× [0.984,1.164] | 0 |
| antigravity | 1562/1600 | 97.62% [96.76,98.26] | 1255/318/27 | 1.385× [1.312,1.468] | 0 |
| OpenWorker | 1557/1600 | 97.31% [96.40,98.00] | 1381/195/24 | 1.644× [1.512,1.807] | 0 |
| dsh | 1559/1600 | 97.44% [96.54,98.11] | 1554/24/22 | 3.105× [2.922,3.297] | 11 |
| codex | 1564/1600 | 97.75% [96.90,98.37] | 1563/11/26 | 6.077× [5.786,6.400] | 2 |

**整体结论。** 所有 7 臂 aggregate Wilson 下界 ≥96.4%，达到聚合可靠性门槛；pi 在质量包容交付对比中显著优于所有 challenger（挑战者胜率 0.69%–38.37%），保持 **聚合交付/可靠性基线**。条件速度上，opencode 1.052× CI [0.964,1.169]、claude-code 1.064× CI [0.984,1.164] 不能判定显著慢于 pi；没有 challenger 显著快于 pi；antigravity 及以后显著更慢。

## 2. 跨 bank / domain 稳健性（避免排名过拟合）

| Bank | 条件 mean-rank 排序（快→慢） | 正确交付/320 范围（Wilson 下界范围） |
| --- | --- | --- |
| A | pi > claude-code > opencode > antigravity > OpenWorker > dsh > codex | 317–320（97.28%–98.81%） |
| B | opencode > pi > claude-code > antigravity > OpenWorker > dsh > codex | 316–320（96.83%–98.81%） |
| C | opencode > pi > claude-code > antigravity > OpenWorker > dsh > codex | 309–312（93.95%–95.15%） |
| D | pi > opencode > claude-code > antigravity > OpenWorker > dsh > codex | 290–298（86.93%–89.81%） |
| E | pi > claude-code > opencode > antigravity > OpenWorker > dsh > codex | 318–320（97.75%–98.81%） |

- **排名翻转**：pi 条件速度第一仅在 A、D、E（3/5），opencode 在 B、C（2/5）第一；claude-code 未拿第一；bank 间 Kendall τ 0.81–1.0；leave-one-bank-out 排序均为 pi > opencode > claude-code > antigravity > OpenWorker > dsh > codex。
- **可靠性异质性**：Bank C/D 明显更难；Bank D 全部 7 臂的 per-bank Wilson 下界低于 95%，Bank C 仅 opencode 达到 95% 下界（95.15%）；aggregate 达标不能掩盖 per-bank 不可靠，因此不能宣称全 bank 95% 保证。
- **domain 反转**：claude-code / opencode 在 `cli-tool`、`config-migration`、`data-processing`、`migration` 的条件耗时低于 pi（如 claude-code config-migration 0.893×、data-processing 0.892×、migration 0.936×；opencode 0.887×/0.938×/0.898×），且在 `config-migration`、`data-processing`、`migration` 的交付胜率超过 50%（0.52–0.575）。**因此不存在跨全部 bank/domain 的稳定条件速度 SOTA**；只能称 pi 为聚合交付/可靠性基线，并明确上述局部反转。

## 3. 失败、超时与证据

- 267/11,200 失败（2.4%）；按 bank：A 6、B 9、C 70、D 177、E 5；按 category：config-migration 80、migration 49、algorithm 42、feature 42、cli-tool 24、data-structures 19、data-processing 9、bugfix 2。
- 13 超时（dsh 11、codex 2），全部按失败并右删失处理，不把 300s 当作完成时间；全部失败均计入 R 与质量包容交付对比。新题库（尤其 C/D）显著更难，说明单一题库会高估可靠性。
- 复现/证据：5 banks 题库在共享 `aihub-30m-banks-20261222.tar.gz`，结果/报告在 `/hf3fs-jd/shared/aihub/aihub-multibank-30m-20261222/` 与 `ops/aihub-multibank/`；固定 28 并发、每 bank 独立运行，命令见 [测评标准](../standards/index.html)。
- 10m 单题库 7/7 120/120（历史参考）；两层架构/Agent Teams 为独立历史实验，不参与 30m 多题库排名；旧 5/5 门已由 Wilson 可靠性门槛替代。
