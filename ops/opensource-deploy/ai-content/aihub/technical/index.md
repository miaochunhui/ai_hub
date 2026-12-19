---
title: AIHub 详细：技术方案
lead: harness-of-harnesses 设计方案：主调度 harness 只做拆分、调度、监督、验收、汇总与交付，下级 harness 独立执行；附 MVP 实测与差距。
description: AIHub 技术方案：harness-of-harnesses 架构、adapter 契约、调度隔离、独立验收、预算与 MVP 结果。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html) · [发展规划](../roadmap/index.html)

## 1. 目标与问题

单个 harness session 由 master 直接指挥的 subagent 通常不超过 8 个；任务越多，master 自身成为调度、上下文和验证的串行瓶颈。技术方案把 AIHub 做成 **harness of harnesses**：主调度 harness 不直接做业务工作，把工作包外包给多个独立的下级 harness session，每个下级 harness 内部仍可使用自己的 subagent；主控只负责拆分、调度、监督、验收、汇总、集成与交付。

**核心边界：** 主控不写业务代码；下级 harness 不直接对最终交付负责；独立 verifier 不属于实现者。收益只来自**独立工作包并行**，对强耦合、依赖链长或共享写入的任务不会保证加速。

## 2. 两层架构

- **L0 主控 harness（orchestrator）：** 接收目标与验收标准 → 生成工作包 DAG → 创建隔离工作区 → 按能力/配额/负载分派 → 心跳/超时/重试/取消 → 收集提交与证据 → 独立验证 → 集成/解决冲突 → 汇总交付。MVP 的拆分由显式工作清单/确定规则给出；LLM 拆解器是下一阶段工作。
- **L1 下级 harness（child harness）：** DSH、OpenWorker、Claude Code、Codex CLI、OpenCode、OpenHands、Antigravity 等，通过统一 adapter 接入；每个是独立 session/进程，拥有独立 HOME、上下文、模型配额与内部 subagent 池。
- **L2 内部 subagent：** 由下级 harness 自行管理，主控不直接指挥；建议最大外部 harness 深度为 2 层，避免调度开销和上下文爆炸。

数据流：`L0 工作包契约 → 独立 worktree/分支 → L1 child harness + L2 内部 subagent → commit/补丁/测试/证据 → L0 独立 verifier → 集成与交付`。

## 3. 关键机制

- **任务契约：** 每个工作包包含目标、输入、接口/文件边界、允许/禁止路径、验收测试、预算、超时与重试上限；输出统一为 commit/分支、测试日志、产物清单与摘要，不依赖长对话回传上下文。
- **隔离：** 每个工作包独立 git worktree/分支/目录；写入范围显式声明并在冲突时串行化；保护测试与基线，禁止越界修改；子 harness 使用独立 HOME/凭证隔离。
- **调度：** DAG 依赖、并行度准入控制、模型/API 并发配额、优先级、心跳、超时、取消、有限重试、deadline；按能力/成本/历史质量路由；控制最大嵌套深度与总预算。
- **独立验收：** verifier 在实现者之外运行可见/隐藏测试、完整性/路径检查与超时判定；质量门（全部 planned episodes 通过）优先于速度；主控不信任 child 自报成功。
- **证据与指标：** 每个工作包记录 setup/dispatch/verify 时间、child wall、退出码、超时/重试、token/成本、冲突/返工、通过率、quality；支持复盘与失败重放。
- **adapter 接口（设计）：** `prepare(worktree, spec, budget)`、`run()`、`status()`、`cancel()`、`collect()`；声明 harness 版本、模型、工具、权限、最大内部并发与可用性。

## 4. MVP：最小可验证实现

代码：`ops/aihub-benchmark/harness_mesh_mvp.py`；运行数据在 3FS `runs/mesh-mvp-*-20261219/`。

- **主控：** 确定性调度器（不直接编辑 repo）；创建隔离 episode/worktree，并发分派下级 harness，调用独立 benchmark verifier 验收并汇总 `summary.json`。
- **下级 harness：** MVP 接入 DSH headless child sessions（`dsh --profile headless --json -`）；每个 child 独立 HOME、独立仓库和 120s 超时；DSH adapter 通过现有模型配置运行。
- **对照基线：** 一个 DSH session 在同一父工作区处理全部 8 个任务，prompt 明确允许最多 8 个并行 subagent；基线日志确认实际调用了 8 个 subagent。
- **具体例子：** 3m 档 8 个独立任务（task1-bugfix-intervals、task2-feature-csvstats、task3-migration-config、dedupe-events、gradebook、json-to-env、lru-cache、log-summary），同一模型 `deepseek-flash` max、同一 verifier、同一天、允许 subagent；单次 k=1。

| 模式 | 通过 | Quality | 总墙钟 | setup | dispatch | verify |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DSH 单 session 基线（1 session + 8 subagents） | 8/8 | 5.0 | 247.92s | 8.982s | 236.494s | 2.412s |
| **主控 + 8 个 DSH 子 harness** | **8/8** | **5.0** | **88.146s** | 9.142s | **76.589s** | 2.416s |

**结果：** 主控 + 8 child 相对 DSH 单 session 总墙钟缩短 **2.81×**（247.92s → 88.146s），dispatch 缩短 **3.09×**；setup+verify 额外开销仅 **+0.164s**；child wall 9.964–76.499s，0 超时；通过率和 quality 相同（8/8、Q5.0）。

## 5. MVP 差距与下一步

- 本次 8 个任务恰好等于单 session 的 8 个 subagent 上限，尚未验证 **>8 工作包**（如 16–32 个）能否继续近线性扩展；基线确实使用了 8 个 subagent，因此本次收益来自外部调度并发与避免单 session 编排开销，而不是“禁止基线用 subagent”。
- 仅 1 次运行（k=1）、仅 3m 小任务、仅 DSH 一个 child adapter；未验证混合 harness（DSH + OpenWorker + Claude Code/Codex）、异构质量与配额路由。
- 工作包由确定性工作清单给出，**尚无 LLM 拆解器**；任务彼此独立、无依赖、无共享文件冲突；真实仓库的合并冲突、接口变更、返工与上下文共享尚未覆盖。
- 仅有固定线程池并发，尚无动态调度/优先级/心跳/重试/预算记账/API 配额与 token 成本；无跨运行证据重放与生产安全隔离。
- 下一步（详见 [发展规划](../roadmap/index.html)）：k≥3、10m/30m 验证；>8 工作包；多 child harness adapter；LLM 拆解 + DAG + 预算/重试/冲突集成；独立 verifier 与质量门；逐步接入控制面 P2 交付时延与生产治理。
