---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析，按《单 Agent》与《Agent Teams》两部分组织；单 Agent 采用质量门优先口径：仅 3/3 质量门通过臂才比较耗时；10m SOTA 基线 pi，30m SOTA 基线 claude-code，3m 仅冒烟。
description: 测评结果：单 Agent（3/3 质量门优先，10m SOTA 基线 pi、30m SOTA 基线 claude-code）与 Agent Teams。
asof: 2026-12-21
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。OpenWorker 是一个 harness，与 pi/opencode/claude-code/dsh/codex/antigravity 同等对比。以下为 2026-12-19 当天的 k=3 独立重复、同协议结果（同一 verifier、120s 超时、同日版本）。

## 1. 单 Agent

**SOTA 基线定义（质量门优先，必须遵守）。** 只有同一档位 3 次重复全部通过质量门（3/3：每重复全部计划题 `pass`、`quality_score=5.0`、无超时/运行/验证异常）的臂，才可比较耗时/排名；未通过者只报告通过/质量，不参与耗时对比，也不得称 SOTA。

- **10m SOTA 基线 = `pi`。** 3/3 质量门通过臂：pi、opencode、antigravity、claude-code、OpenWorker、dsh（均 3 次 24/24 Q5）；其中 pi 均时 **57.1s** 最快。codex 未通过（2 次 23/24，`algorithm-04` 超时），不参与。
- **30m SOTA 基线 = `claude-code`。** 唯一 3/3 质量门通过臂（3 次 64/64 Q5），均时 **181.5s**；其余 6 臂至少一次失败，30m **不做跨臂耗时排名/比较**（pi 均时 157.4s 因质量门 2/3 不构成 30m SOTA）。

**有效耗时对比（仅 3/3 质量门通过臂；10m/30m×k=3，每臂 4 worker、28 并发）。** 3m 仅冒烟；总时间为该臂 makespan 的 3 次均值。

| 档位 | 有效可比臂与耗时（按耗时升序） | 3/3 质量门 |
| --- | --- | --- |
| 10m | pi **57.1s**、opencode 64.5s、antigravity 67.1s、claude-code 70.1s、OpenWorker 95.9s、dsh 181.1s | 6 臂均 3/3 24/24 Q5；codex 未通过（不参与） |
| 30m | 仅 claude-code **181.5s**（唯一通过；不做跨臂排名） | claude-code 3/3 64/64 Q5；其余 6 臂未通过 |

**30m 未通过 3/3 质量门（仅报告质量结果，不参与耗时对比）：** pi 64/63/64、opencode 63/64/64、antigravity 64/63/64、OpenWorker 64/62/61、dsh 64/60/63、codex 64/64/61；失败主要为 `log-summary` 隐藏测试与 120s 超时。



**复现方法。** 代码 `mch/ai_hub/ops/aihub-benchmark/`；数据 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/` 只读，复制 `manifest.json`、`tasks/` 到可写 `$W` 并 `chmod -R u+w`；设 `MODELHUB_API_KEY`（或 `~/.config/modelhub.env`）。每臂 4 worker、七臂并行、120s/题、k=3：`for r in 1 2 3; do python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir $W --tier 30m --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker --workers-per-arm 4 --repeats 1 --run-id fair-30m-r$r; done`（10m 换 `--tier 10m`；只复现 10m 基线 pi 用 `--arms pi`；30m 基线 claude-code 用 `--arms claude-code`）。结果看 `$W/runs/<id>/summary.json`、`results.jsonl`；质量门=每重复全题 pass/Q5 且无超时/异常；完整环境见 [Benchmark 入口](../architecture/benchmark/index.html)。

**两层架构（LLM mesh）标准 10m/30m k=3（质量门优先）。** 10m（DSH child）双方均 3/3 质量门（72/72 Q5）：SOTA pi 55.32s vs mesh 175.19s，mesh 更慢 3.17×，可比较；30m（pi child）mesh 190/192 Q4.9965（r1/r3 63/64，未过 3/3），而 30m SOTA 基线是唯一 3/3 的 claude-code（3/3 64/64 Q5）；**双方未同时通过 3/3 质量门，30m 耗时对比无效，撤回此前 mesh 1.77× 对比**（pi 独立复测 192/192 Q5 仅作记录；详见 [10m](../technical/mesh-10m/index.html)、[30m](../technical/mesh-30m/index.html)）。

**质量门与稳定性。** 10m 6/7 臂 3/3 质量门通过（codex 2 次 `algorithm-04` 超时）；30m 仅 1/7（claude-code）3/3 通过，其余臂至少一次失败（`log-summary` 隐藏测试/超时）。重复间总时间 Spearman 0.75–0.96；质量门未通过臂的耗时不能用于排名或 SOTA 结论。

## 2. Agent Teams


**OpenWorker 原生 Agent Teams（3m 档 4 题子集）。** 4 题全过 Q5.0，626.091s（均值 156.523s）；原生 Lead+implementer/verifier，shim 合并后交独立 verifier。

**外部参考：harness.html v032（Collab16，24 题×k=2）。** task-mean reward：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0；任务集/协议不同，不能混算。

**结论。** 质量门优先：10m SOTA 基线 pi（6 臂有效）；30m 仅 claude-code 通过 3/3 质量门并可作唯一 30m 基线，其余 6 臂耗时不可比较、30m 无跨臂排名；Agent Teams B 全过但显著更慢；需统一协议、完整档位与 k≥5。