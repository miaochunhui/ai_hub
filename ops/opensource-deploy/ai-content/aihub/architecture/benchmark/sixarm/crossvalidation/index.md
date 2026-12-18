---
title: AIHub 详细：参考架构与产品 · 六臂交叉验证（v1）
lead: 将 AIHub 六臂并行实测（sixarm-parallel-20261218）与 harness.html v032 六臂结果从原始 JSON 交叉核验：排序差异来自任务集、协议、超时/指标、版本与测量伪影，而非可直接比较的结论。
description: 六臂结果交叉验证：AIHub 64 任务单次直连 vs harness.html v032（24 Terminal-Bench 单题 ×k=2、Collab16 多 Agent 协议）的指标核验与差异原因。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../../index.html) · [参考架构与产品](../../../index.html) · [Benchmark](../../index.html) · [六臂并行测试](../index.html)

## 六臂结果交叉验证：AIHub vs harness.html v032

**核验范围。** 两侧都从原始 JSON 重新计算，不只读页面文字：

- **harness.html v032**：`sixarm-k2-stats.json`（schema `harness-sixarm-k2-stats/1`，verdict PASS）；6 臂 × 24 个 Terminal-Bench 单题 × k=2 = 288 jobs；Collab16 elastic 多 Agent 协议（lead + 4 primary workers + helpers + integrator，Harbor 容器），job wall 1800s 惩罚策略，32 并发。页面 v032 的 per-arm 数字与原始 stats 一致。
- **AIHub sixarm-parallel-20261218**：`runs/sixarm-parallel-20261218/{summary.json,results.jsonl}`；6 臂 × 64 个去重任务 × 1 = 384 episodes；每臂 4 worker（24 并发），单 episode 120s、全局 1800s；每臂是**单次 headless CLI 直连**，独立 verifier 检查可见/隐藏测试与完整性。

**原始结果对照（均经 JSON 重算）。**

| 臂 | v032 任务均值 reward（/1，24 题×k2） | v032 effective full（/48） | v032 惩罚墙钟均值 s | AIHub 通过/64 | AIHub p50 / p95 s | AIHub 臂跨度 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pi | 0.875 | 42 | 741.083 | 64/64 | 6.443 / 12.043 | 137.378 |
| opencode | 0.625 | 30 | 1155.458 | 63/64 | 8.353 / 12.271 | 164.181 |
| claude-code | 0.8125 | 39 | 869.417 | 63/64 | 7.552 / 12.371 | 156.232 |
| dsh | 0.875 | 42 | 768.208 | 63/64 | 18.042 / 45.538 | 379.429 |
| codex | 0.895833 | 43 | 839.458 | 63/64 | 37.169 / 85.162 | 731.468 |
| antigravity | 1.0 | 48 | 644.854 | 64/64 | 8.022 / 17.553 | 174.211 |

- **v032 描述性顺序**：reward 为 antigravity > codex > pi = dsh > claude-code > opencode；惩罚墙钟为 antigravity < pi < dsh < codex < claude-code < opencode。
- **AIHub 描述性顺序**：通过率为 pi = antigravity > 其余四臂（各 63/64）；p50 为 pi < claude-code < antigravity < opencode < dsh < codex。
- **v032 自身也明确声明不能据此排序/声称等价**：n=24、k=2，reward 族 Holm 后仅 2/15 对显著，CI 多数重叠；AIHub 为 n=64、k=1，无置信区间，四臂完全并列；两边都没有可用于“排序”的统计置信度。

**为什么排序看起来显著不同（主要混杂因素）。**

1. **任务集与难度完全不同（最大因素）。** v032 是 24 个 Terminal-Bench 多步长任务（如 cobol-modernization、caffe-cifar-10、torch-pipeline-parallelism）；AIHub 是 64 个小型合成 Python 任务，容易触及天花板：AIHub 380/384 通过（98.96%）、quality 接近 5；v032 244/288 effective full（84.7%，44 个 timeout/missing）。AIHub 单任务失败会改变 1.56pp，判别度远低于 v032；不能从 64 个易题推断 24 个难题的排序。
2. **测的是不同 construct。** v032 页面标题就是“多 Agent Harness 横向评测”：每个 job 由 Collab16 多 Agent 团队（lead + 4 primary workers + 自动 helpers + integrator）经 harness 调模型；测的是团队编排/上下文/多轮调用能力。AIHub 的每个 episode 是一次性 headless CLI 单 Agent 调用；测的是单次任务完成与端到端时延。多 Agent 协调强的臂（v032 的 antigravity、codex）在单 Agent 小题上不一定占优；单 Agent 快的 pi/opencode/claude 在团队协议下排名也不同。
3. **超时、惩罚与指标口径不同。** v032 用 job wall 1800s，timeout/missing 记 reward 0 且 wall 按 1800s 惩罚，任务均值 reward 为 0/1 official verifier；AIHub 单 episode 120s，严格失败 = verifier 未通过或超时（即使测试通过也记失败），quality 为 0–5，p50/p95 是 harness 调用耗时、不含 setup/verifier。AIHub 的 `dsh algorithm-04` 在 120s 超时且在 1800s 口径下未知；`codex migration-08` 测试通过但 120s 超时按严格规则失败；两套时间/奖励不可直接相减。
4. **harness 版本与配置漂移。** 原始 v032 job 记录的版本：pi 1.6.0、opencode 2.3.2、claude-code 2.1.330、dsh 0.2.2-rc.5、codex 0.179.0、antigravity 1.6.0；AIHub 用的是 pi 1.6.0、**opencode 2.5.1**、claude-code 2.1.330、**dsh 0.3.0-rc.2**、codex 0.179.0、antigravity 1.6.0。opencode 与 dsh 版本不同，且运行配置（v032 的 Collab16 容器配置 vs AIHub 本地配置）不同，不能把差异归因于 harness 本身。
5. **AIHub 运行的测量伪影已定位。**（a）`json-to-env` 隐藏测试把 `.env` 中 `#` 注释行当作必须含 `=`，与 prompt 允许注释矛盾，导致 `claude-code` 被误判失败；已修复并重新校验 64/64，定向重跑六臂在该题全部通过（原 `opencode` 失败也未复现，说明单次运行的波动/测试缺陷会改变排名）。（b）`codex` 每 episode 使用 `/tmp` 下的临时 `CODEX_HOME`，缺少插件缓存，启动时触发对 `github.com/openai/plugins.git` 的同步（运行期间观察到 plugin-clone/`ls-remote` 进程及 stderr 警告）；这解释了 codex 在 AIHub 的 p50 37.2s、p95 85.2s 和 120s 超时的一部分，不应据此判断 codex 的任务解决能力。（c）v032 还可能受 32 并发/容器 setup/Harbor 环境与 timeouts 策略影响，与 AIHub 24 并发本地单机不同。
6. **单次运行与全并行资源竞争。** AIHub 64 任务每臂只跑 1 次、六臂同时争用同一模型网关与本地 CPU；v032 用 k=2、独立容器和 1800s 惩罚。一次失败或一次超时在 AIHub 的 64 题中就是 1.56pp；v032 的 24 题×k=2 也存在任务内 ICC 高、CI 宽的问题。

**交叉验证结论。** 两组数字不是同一基准上的矛盾结论：v032 测的是「24 个 Terminal-Bench 长任务 + Collab16 多 Agent 团队 + 1800s 惩罚」，AIHub 测的是「64 个简单合成任务 + 单次 CLI + 120s 超时」。排序差异由任务难度/天花板、协议、超时/指标、opencode/dsh 版本漂移，以及 AIHub 的 json-to-env 隐藏测试缺陷与 codex 插件同步伪影共同造成；不能据此声称任何一臂更好，也不能把 AIHub 结果当作 v032 的复现或反证。要做可比较排序，需统一任务集、协议（单 Agent 或多 Agent）、超时/惩罚、harness 版本、并发与重复次数，并报告统计不确定性。

**证据。** v032 原始 stats：`/hf3fs-jd/data/tmp/harness-sixarm-k3-20261218/analysis/out/sixarm-k2-stats.json`（页面 v032）；AIHub 原始结果：`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/runs/sixarm-parallel-20261218/`；修复后定向重跑：`runs/sixarm-json-to-env-fix2-20261218/`；校验报告见 3FS `crossvalidation-report.json/.md` 与 `ops/aihub-benchmark/CROSS_VALIDATION.md`。
