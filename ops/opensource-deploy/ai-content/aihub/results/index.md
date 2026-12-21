---
title: AIHub 详细：测评结果
lead: 当前实测结果与分析，按《单 Agent》与《Agent Teams》两部分组织；单 Agent 明确以 pi 为速度主 SOTA 基线、claude-code 为质量门 SOTA 基线（10m/30m × k=3），3m 仅冒烟不展示排名。
description: 测评结果：单 Agent（明确 SOTA 基线 pi / 质量门基线 claude-code、10m/30m k=3、排名稳定性、显著性）与 Agent Teams。
asof: 2026-12-21
---

**所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html)

**口径。** 模型统一为 `modelhub/deepseek-flash`、`reasoning_effort=max`；OpenWorker 经本机 loopback 代理注入 max（`owteams-cli 0.1.0-beta.10`）。OpenWorker 是一个 harness，与 pi/opencode/claude-code/dsh/codex/antigravity 同等对比。以下为 2026-12-19 当天的 k=3 独立重复、同协议结果（同一 verifier、120s 超时、同日版本）。

## 1. 单 Agent

**SOTA 基线定义。** 仅取本页七臂同协议 10m/30m×k=3、按 3 次重复总时间名次均值排名（30m 排名优先）并保留质量门约束的结果：**速度主基线 `pi`**（10m 57.1s、30m 157.4s，均第 1；10m 3/3 24/24 Q5；30m 64/63/64，Q5，3/3 质量门未过）；**质量门基线 `claude-code`**（30m 唯一 3/3 64/64 Q5，均 181.5s；10m 3/3 24/24 Q5，均 70.1s）。速度以 pi 为主基线、质量/可靠性看 claude-code；两层架构同协议复测 pi 10m 55.32s、30m 165.76s；其余臂为参照，不单独称 SOTA；3m 仅冒烟。

**SOTA 对照表（10m/30m×k=3，七臂并行，每臂 4 worker、28 并发）。** 3m 仅冒烟；总时间为该臂 makespan，3 次重复列示/均值；p50/p95 为 3 次中位数；排名按均值；总墙钟 10m 195.2–303.9s、30m 653.6–833.4s。

| Harness | 10m 总时间 3 次（均/名） | 10m p50/p95 | 30m 总时间 3 次（均/名） | 30m p50/p95 | 30m 通过 3 次 | 3/3 质量门 |
| --- | --- | --- | --- | --- | --- | --- |
| pi | 54.4/51.7/65.1（57.1，1.33） | 6.0/11.4 | 141.5/148.0/182.5（157.4，1.00） | 6.5/14.0 | 64,63,64 | 否 |
| antigravity | 70.0/65.7/65.4（67.1，3.33） | 8.7/13.2 | 186.1/174.2/190.8（183.7，2.67） | 8.7/15.7 | 64,63,64 | 否 |
| claude-code | 68.4/64.8/77.0（70.1，3.00） | 8.2/17.9 | 167.2/178.3/199.1（181.5，3.00） | 8.2/14.3 | 64,64,64 | 是 |
| opencode | 65.9/66.5/61.1（64.5，2.33） | 8.4/12.9 | 184.1/175.8/202.7（187.5，3.33） | 8.8/12.9 | 63,64,64 | 否 |
| **OpenWorker** | 93.3/96.5/98.0（95.9，5.00） | 12.6/18.0 | 245.4/360.1/317.7（307.7，5.00） | 12.5/22.4 | 64,62,61 | 否 |
| dsh | 142.1/235.7/165.4（181.1，6.00） | 17.4/57.4 | 381.9/519.0/424.6（441.9，6.00） | 17.0/91.2 | 64,60,63 | 否 |
| codex | 301.2/271.3/193.6（255.4，7.00） | 31.2/81.3 | 713.8/652.1/832.0（732.6，7.00） | 36.9/69.9 | 64,64,61 | 否 |

**复现方法。** 代码 `mch/ai_hub/ops/aihub-benchmark/`；共享数据 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/` 只读，先复制 `manifest.json`、`tasks/` 到可写 `$W` 并 `chmod -R u+w`；设 `MODELHUB_API_KEY`（或 `~/.config/modelhub.env`）。每臂 4 worker、七臂并行、120s/题、k=3：`for r in 1 2 3; do python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir $W --tier 30m --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker --workers-per-arm 4 --repeats 1 --run-id fair-30m-r$r; done`（10m 换 `--tier 10m`；只复现 pi 用 `--arms pi`）。结果看 `$W/runs/<id>/summary.json`、`results.jsonl`；质量门=每重复全题 pass/Q5 且无超时/异常；完整环境/OpenWorker/BIN 说明见 [Benchmark 入口](../architecture/benchmark/index.html)。

**两层架构（LLM mesh）标准 10m/30m 同协议 k=3。** task prompt 原样保留、4 worker、120s/题：10m（24 题，DSH child）SOTA pi 55.32s vs mesh 175.19s，均 72/72 Q5；30m（64 题，pi child）SOTA pi 165.76s vs mesh 293.25s，pi 192/192 Q5、mesh 190/192 Q4.9965（log-summary 隐藏测试重试未修复）。详见 [10m](../technical/mesh-10m/index.html)、[30m](../technical/mesh-30m/index.html)。

**排名稳定性。** 10m/30m 重复间总时间 Spearman 0.89/0.93/0.75 与 0.86/0.89/0.96；OpenWorker/dsh/codex 在 10m/30m 三次均第 5/6/7，30m pi 三次第 1；但精确名次与质量门不稳：30m 仅 claude-code 3/3 64/64 Q5；10m 除 codex 两次 `algorithm-04` 超时（23/24）外均 24/24 Q5。

## 2. Agent Teams


**OpenWorker 原生 Agent Teams（3m 档 4 题子集）。** 原生 Lead + implementer/verifier 流程，集成分支由 shim 合并回工作区后交给独立 verifier。

| 任务 | 结果 | 耗时 |
| --- | --- | ---: |
| task1-bugfix-intervals | 通过，Q5.0 | 154.643s |
| task2-feature-csvstats | 通过，Q5.0 | 168.044s |
| json-to-env | 通过，Q5.0 | 182.299s |
| log-summary | 通过，Q5.0 | 121.105s |
| **合计/均值** | **4/4（100%），Q5.0** | **626.091s / 156.523s** |

同一 4 题公平单 Agent 30m：DSH 4/4 合计 62.48s、OpenWorker A 4/4 47.88s；B 全过但慢约 10–13×；B 用 600s/题且移除“Do not use subagents or workflows”，不可与单 Agent 直接比较。

**外部参考：harness.html v032（Collab16，24 题×k=2，1800s 惩罚）。** task-mean reward：pi 0.875、opencode 0.625、claude-code 0.8125、dsh 0.875、codex 0.8958、antigravity 1.0；任务集/协议不同，不能与自建题混算。

**结论。** 单 Agent 10m/30m 粗分组稳定但精确名次与 30m 质量门不稳；OpenWorker 快于 DSH 但质量持平，非全面最优；Agent Teams B 全过但显著更慢；需统一协议、完整档位与 k≥5。