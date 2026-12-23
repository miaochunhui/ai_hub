---
title: AIHub 详细：参考架构与产品 · 六臂并行测试（v1）
lead: 历史参考：六个 harness（pi、opencode、claude-code、dsh、codex、antigravity）在旧 30m 逐题协议 aihub-fast-30min-v1 的 64 个去重任务上并行实测：384 episodes 全部执行，总墙钟 733.559s（12.23 分钟）；不与当前 30m 项目级正交主档混算。
description: 历史参考六臂并行测试：旧 30m 逐题协议 pi/opencode/claude-code/dsh/codex/antigravity ×64 任务，384 episodes，总墙钟 733.559s；380/384 通过；列出失败任务与版本矩阵。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [参考架构与产品](../../index.html) · [Benchmark](../index.html)

## 六臂并行测试（aihub-fast-30min-v1）

**历史协议说明（2026-12-23 更新）。** 本页为旧六臂逐题并行协议（6 臂×64 题×1、120s/题）。当前五档 3m/10m/30m/100m/full 中，30m 为统一 64 题项目级正交主档（整体交付耗时+完整性、k=5、cap 1800s；固定 deepseek-flash 测评 harness，固定 dsh 模型轴待重跑），3m/10m 为小档诊断，100m 为 6000s 例外，full 为外部 Top30（见 [测评标准](../../../standards/index.html) 与 [测评结果](../../../results/index.html)）。本页仅历史/参考，不与当前 30m 正交结果混算。

**依据与范围。** 参考 [harness 六臂评测](https://docs.miaochunhui.cn/projects/opensource/harness.html) 的六个 harness 臂（pi、opencode、claude-code、dsh、codex、antigravity）；本页是 AIHub 的独立并行实测，不复用参考页数据，也不与其 24 道 Terminal-Bench 单题 ×k=2 协议混算或跨版本排名。

**协议。** 六臂同时启动；每臂执行同一批 **64 个去重任务**（8 类×8，与 30 分钟快速基准相同）、每任务 1 次；每臂 4 个并发 worker（最多 24 个 episode 并行）；每 episode 使用全新 git 工作区，独立 verifier 检查可见/隐藏测试、protected 路径、allowed_paths；单 episode 超时 **120s**，全局硬上限 **1800s**；模型均为 `modelhub / deepseek-flash`，五臂 `max`，antigravity 为 `high`（agy 对 deepseek-flash 拒绝 `max`）；成本/合规不设门。

**版本。** pi 1.6.0；opencode 2.5.1；claude-code 2.1.330；dsh 0.3.0-rc.2；codex 0.179.0；antigravity（agy）1.6.0。配置与凭据仅在运行期使用；GitLab 只放代码，任务与结果数据在 3FS。

**实测结果（run `sixarm-parallel-20261218`，2026-12-18）。**

| 臂 | 执行/计划 | 通过 | 通过率 | 超时 | quality 均值 | p50 | p95 | 臂跨度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pi | 64/64 | 64 | 100% | 0 | 5.0 | 6.443s | 12.043s | 137.378s |
| opencode | 64/64 | 63 | 98.44% | 0 | 4.9922 | 8.353s | 12.271s | 164.181s |
| claude-code | 64/64 | 63 | 98.44% | 0 | 4.9922 | 7.552s | 12.371s | 156.232s |
| dsh | 64/64 | 63 | 98.44% | 1 | 4.9353 | 18.042s | 45.538s | 379.429s |
| codex | 64/64 | 63 | 98.44% | 1 | 5.0 | 37.169s | 85.162s | 731.468s |
| antigravity | 64/64 | 64 | 100% | 0 | 5.0 | 8.022s | 17.553s | 174.211s |

汇总：**384/384 episodes 全部执行**；**380/384 通过（98.96%）**；0 run error / 0 verifier error；总墙钟 **733.559s（12.23 分钟）**，由最慢臂 codex 决定（臂跨度 731.468s），在 1800s 硬上限内。

**失败明细。** `opencode` 与 `claude-code` 的 `json-to-env` 隐藏测试失败（quality 4.5，可见测试通过）；`dsh` 的 `algorithm-04` 超时 120s 且可见/隐藏测试失败（quality 0.86）；`codex` 的 `migration-08` 超时 120s（verifier 通过、quality 5.0，但按严格规则超时计失败）。`pi` 与 `antigravity` 64/64 全部通过。交叉验证发现：`claude-code` 的 `json-to-env` 失败源于隐藏测试对 `#` 注释行过严（已修复并重校验 64/64，定向重跑 `sixarm-json-to-env-fix2-20261218` 六臂在该题全部通过；原始完整 run 保留）；`codex` 的慢速/超时受每 episode 临时 `CODEX_HOME` 缺少插件缓存、启动时同步 GitHub 插件影响。完整对比见 [六臂交叉验证](./crossvalidation/index.html)（含与 harness.html v032 的原始数据核验与差异原因）。

**数据与代码。** 运行产物在 3FS `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/runs/sixarm-parallel-20261218/`（`summary.json`、`results.jsonl`、逐 episode 日志与 `verify.json`）；汇总报告 `sixarm-report.json/.md`；代码在 GitLab `ops/aihub-benchmark/run_sixarm.py`（含 `run_benchmark.py`、`verify.py`、`validate_dataset.py`）。

**边界。** 单次运行、64 个小型合成任务、单一模型、特定 harness 版本/配置；每臂 4 并发且六臂并行会引入资源竞争与 API 队列差异；无统计置信区间、不是等价性/排名检验；不覆盖长时程或外部 SOTA benchmark；成本/合规不设门。结论只描述本次受测矩阵与日期，不构成跨版本或跨基准排序。
