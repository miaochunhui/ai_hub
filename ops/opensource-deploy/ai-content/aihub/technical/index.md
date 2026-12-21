---
title: AIHub 详细：技术方案
lead: harness-of-harnesses 设计方案：主调度 LLM 拆分任务、LLM 监督下级 harness、独立 verifier 验收；附 MVP（含 LLM 拆解器/监督器）实测与差距。
description: AIHub 技术方案：harness-of-harnesses 架构、adapter 契约、LLM 拆解器与监督器、独立验收、预算与 MVP 结果。
asof: 2026-12-21
---

**所属总览。** [返回 AIHub 总览](../index.html) · [测评标准](../standards/index.html) · [发展规划](../roadmap/index.html)

## 1. 目标与问题

单个 harness session 由 master 直接指挥的 subagent 通常不超过 8 个；任务越多，master 自身成为调度、上下文和验证的串行瓶颈。技术方案把 AIHub 做成 **harness of harnesses**：主调度 harness 用 **LLM 任务拆解器** 拆分工作包、用 **LLM 监督器** 审查每个下级 harness 的结果并决定接受/重试/拒绝；下级 harness 独立执行，主控只负责拆分、调度、监督、验收、汇总、集成与交付。

**核心边界：** 主控不写业务代码；下级 harness 不直接对最终交付负责；独立 verifier 不属于实现者。收益只来自**独立工作包并行**，对强耦合、依赖链长或共享写入的任务不保证加速。

## 2. 两层架构

- **L0 主控 harness（orchestrator）：** 接收目标与验收标准 → **LLM 拆解器**生成工作包 DAG → 隔离工作区 → 按能力/配额/负载分派 → 心跳/超时/重试/取消 → 收集提交与证据 → 独立验证 → **LLM 监督器**审查 → 集成/解决冲突 → 汇总交付。
- **L1 下级 harness（child harness）：** DSH、OpenWorker、Claude Code、Codex CLI、OpenCode、OpenHands、Antigravity 等，通过统一 adapter 接入；每个是独立 session/进程，拥有独立 HOME、上下文、模型配额与内部 subagent 池。
- **L2 内部 subagent：** 由下级 harness 自行管理，主控不直接指挥；建议最大外部 harness 深度为 2 层，避免调度开销和上下文爆炸。

数据流：`L0 LLM 拆解工作包 → 独立 worktree/分支 → L1 child harness + L2 内部 subagent → commit/补丁/测试/证据 → 独立 verifier → L0 LLM 监督器/重试 → 集成与交付`。

## 3. 关键机制

- **任务契约：** 每个工作包包含目标、输入、接口/文件边界、允许/禁止路径、验收测试、预算、超时与重试上限；输出统一为 commit/分支、测试日志、产物清单与摘要，不依赖长对话回传上下文。
- **隔离：** 每个工作包独立 git worktree/分支/目录；写入范围显式声明并在冲突时串行化；保护测试与基线，禁止越界修改；子 harness 使用独立 HOME/凭证隔离。
- **LLM 拆解器：** 读取工作区任务清单与 TASK.md，生成工作包 JSON（id、task_dirs、自包含 prompt、depends_on、priority、acceptance），主控校验覆盖性/唯一性/依赖环/并行度；MVP 已在 3m 8 题上实际调用（1 次生成 8 个工作包，9.479s，5449 tokens）。
- **LLM 监督器：** 每个 child 执行后，把任务契约、child 退出码/超时/墙钟、独立 verifier evidence（verdict/quality/reasons）、日志尾部交给 LLM 监督器，输出 `accept|retry|reject` 与 `prompt_adjustment`；主控执行最多 max_attempts 次。MVP 中监督器对 8 个包逐一审查，并对 `gradebook` 首次 120s 超时决定 retry，第二次成功。
- **调度与独立验收：** DAG 依赖、并行度准入、模型/API 配额、超时、取消、有限重试、deadline；verifier 在实现者之外运行可见/隐藏测试、完整性/路径检查；质量门（全部 planned episodes 通过）优先于速度；主控不信任 child 自报成功。
- **证据与指标：** 每个工作包记录 setup/plan/dispatch/verify 时间、child wall、supervisor 决策/耗时、超时/重试、token/成本、冲突/返工、通过率、quality；支持复盘与失败重放。

## 4. MVP：LLM 拆解器 + LLM 监督器实测

主 MVP 代码：`ops/aihub-benchmark/harness_mesh_llm.py`（LLM planner + LLM supervisor + DSH child sessions + 独立 verifier）；`harness_mesh_mvp.py` 的确定性清单版本仅作为 ablation 保留。运行数据在 3FS `runs/mesh-llm-3m-20261219/` 等。

**具体例子：** 3m 档 8 个独立任务（task1-bugfix-intervals、task2-feature-csvstats、task3-migration-config、dedupe-events、gradebook、json-to-env、lru-cache、log-summary），同一模型 `deepseek-flash` max、同一 verifier、120s child 超时、max_attempts=2、允许 subagent；单次 k=1。基线 DSH 单 session 实际调用 8 个 subagent。

| 模式 | 通过 | Quality | 总墙钟 | planner | dispatch | supervisor 合计 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DSH 单 session 基线（1 session + 8 subagents） | 8/8 | 5.0 | 247.92s | — | 236.494s | — |
| **主控 LLM 拆解 + LLM 监督 + 8 个 DSH child** | **8/8** | **5.0** | **186.896s** | 9.479s | 168.682s | 7.072s |
| 确定性清单 ablation（`mesh-mvp-3m`） | 8/8 | 5.0 | 88.146s | — | 76.589s | — |

**结果：** LLM 版相对 DSH 单 session 基线总墙钟缩短 **1.33×**（247.92→186.896s），dispatch 1.40×；planner 9.479s、supervisor 7.072s；均 8/8、Q5.0。`gradebook` 首次 child 120s 超时，监督器 retry 后 45.518s 成功。

**ablation 差距：** 确定性版 88.146s（2.81×），差距主要来自 `gradebook` 首次超时重试与 planner+supervisor 开销；监督发生在子任务结束后，无法提前干预超时。

**历史 120s 标准 10m/30m 实测（质量门优先；不参与 2026-12-22 300s 公平重测排名）。** 同协议 k=3、prompt 原样保留：10m（24 题，DSH child）双方均 3/3 质量门（72/72 Q5），SOTA pi 55.32s vs mesh 175.19s，可比较（mesh 更慢 3.17×）；30m（64 题，pi child）mesh 190/192 Q4.9965（r1/r3 63/64，未过 3/3），30m 已发布 SOTA 基线仅 claude-code 通过 3/3（64/64 Q5）；双方未同时通过 3/3 质量门，30m 耗时对比无效（撤回此前 1.77× 对比；pi 独立复测 192/192 Q5 仅作记录）。详见 [10m](./mesh-10m/index.html)、[30m](./mesh-30m/index.html)。

## 5. MVP 差距与下一步

- 拆解器输入仍是主控提供的任务清单与 TASK.md（无自主工具探索/会话式读文件），依赖关系仍简单（无真实 DAG/合并冲突）。
- 监督器是**完成后审查**；无实时心跳/进行中审查/提前取消/动态缩小子任务。
- 10m/30m、24/64 工作包与 k=3 已验证；10m 用 DSH child、30m 用 pi child；10m 双方均过 3/3 质量门可比；30m mesh 未过 3/3 质量门，未与唯一 30m 基线 claude-code 对照，不能比较耗时；未测 100m、混合 harness（claude-code/OpenWorker/Codex）异构路由与质量方差。
- 固定线程池并发；无动态调度/优先级/心跳重试/预算记账/token 成本/配额准入/证据重放；无生产安全隔离。
- 下一步（详见 [发展规划](../roadmap/index.html)）：实时监督器与超时预算、30m/100m k≥3、多 child harness adapter、真实依赖 DAG 与冲突集成、预算/重试/成本与证据重放。
