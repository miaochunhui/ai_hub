# OpenCode 固定 harness 模型轴重测报告（30m bank-A，k=5）

日期：2026-12-23；数据根：`/hf3fs-jd/data/tmp/aihub-model-opencode-20261223`；协议：固定 harness `opencode` v2.5.1，只有模型变化；30m bank-A 64 题=单项目，k=5，cap 1800s，无逐题 timeout，独立 verifier；主指标：整体交付耗时（5 次全部纳入、超时 cap 右删失）+ completeness 均值 `Σ tasks_passed / Σ tasks_planned`（同 Harness 定义：每臂 64×5=320 题次，5 次全纳入，不按 complete/timeout 过滤，逐题二值等权，超时快照计入并单列超时，infra 单列）。

## 模型集（4 个代表模型，非全部 15 个）

从历史 v006 可测新模型 + 当前基线选取：

| 模型 | opencode model spec | 说明 |
| --- | --- | --- |
| GPT-6.2-Sol | `modelhub-responses/gpt-6.2-sol#max` | 历史 v006 22/24 |
| deepseek-flash（Flash） | `modelhub/deepseek-flash#max` | 当前基线，历史 v006 23/24 |
| deepseek-v4-flash（V4-Flash） | `modelhub/deepseek-v4-flash#max` | 历史 v006 24/24 |
| GPT-6.3-Astra | `modelhub-responses/gpt-6.3-astra#max` | 历史 v006 23/24 |

## 结果

| 模型 | n | 整体交付耗时均值(s) | 5 次范围(s) | completeness 均值（通过/计划） | 超时 | 失败/备注 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| GPT-6.2-Sol | 5 | **329.50** | 283.3–403.9 | **1.0000（320/320）** | 0 | 无 |
| deepseek-flash（Flash） | 5 | 354.86 | 261.8–510.4 | 0.9969（319/320） | 0 | r1 log-summary |
| deepseek-v4-flash（V4-Flash） | 5 | 380.28 | 282.4–449.6 | 0.9938（318/320） | 0 | r1 cli-tool-08；r3 log-summary |
| GPT-6.3-Astra | 5 | 387.61 | 351.2–423.4 | 1.0000（320/320） | 0 | 无 |

- 5 次 wall（r1–r5）：GPT-6.2-Sol 328.7/324.8/306.8/403.9/283.3；Flash 261.8/314.8/364.9/322.3/510.4；V4-Flash 402.2/426.3/340.9/282.4/449.6；GPT-6.3-Astra 388.5/358.5/351.2/423.4/416.5。
- **重跑披露**：GPT-6.2-Sol r4 首次 4.542s 因 provider `Unknown parameter: 'options'`（400）失败；GPT-6.3-Astra r5 首次 9.552s 因 provider `Server failed to handle the request` 失败；两者整次重跑替换为 403.938s/64-64 与 416.486s/64-64；原首轮结果被覆盖；其余 repeat 未重跑。
- 结论：本 4 模型、单 bank-A、k=5 下 GPT-6.2-Sol 均值最低且 completeness 1.0；不能外推全部 15 模型或跨题库/跨 harness；无 SOTA/显著性声明。
- 原始数据、summary、日志在来源目录与共享 `aihub-model-opencode-20261223/`；运行器 `ops/aihub-benchmark/run_project.py` + `--model-spec`，分析 `ops/aihub-model-opencode/analyze_model_axis.py`。
