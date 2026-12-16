# ai_hub 集成方案（公开摘要）

用途：记录 AIHub 作为“多级 harness 控制面”的候选集成方案、可复用开源模块、许可证边界和改造顺序。这里**不包含产品实现**，AIHub 第 4.8 节调度仍为“设计 N，未实现”；本目录只做架构与选型说明。

## 1. 定位

AIHub 不自研 durable execution、agent harness、通用网关、追踪或评测底座；它们已有成熟开源实现。AIHub 的自建缺口是：`EndpointResourceProfile`、严格子任务验收契约、资源感知 DAG 调度策略（HEFT/oracle 基线）、预算 reservation/lease/fencing、审批等待、`ScheduleDecision`/`PlanEvidence` 证据链、在线重规划与交付时延基准。

## 1.1 Harness-of-harnesses 契约层

AIHub 的调度对象是**逻辑 harness**，不是某个具体 agent SDK 实例：`harness_id` 是稳定身份，`backend`/`implementation_digest` 是可由控制面替换的实现元数据；调度可见字段仅来自 `HarnessDescriptor` 与 `SubtaskContract`。每个 harness 只接收一个 `TaskEnvelope` 小任务，经 `Harness` 协议返回归一化 `RunEvent`/`HarnessResult`；DSH、OpenHands、LangGraph 等只提供 adapter，不把 SDK 类型泄漏给上层。具体契约与替换测试见 [../aihub-harness-contract/README.md](../aihub-harness-contract/README.md)。

这条边界意味着：更换 harness 实现（例如 DSH → OpenHands）只替换 registry 中的实现引用，不修改调度策略；契约兼容性由 `assert_replacement_compatible` 检查（稳定 `harness_id`、契约版本、输入输出 schema，保留旧 task kinds/capability tags）。

## 2. 候选模块与复用方式

表 1：候选模块（公开仓库/许可证按 2026-12-16 调研；实际集成前需重新核对版本与许可证）。

| 层次 | 模块 | 复用方式 | 说明 |
|---|---|---|---|
| 持久执行 | [Temporal](https://github.com/temporalio/temporal) | 依赖/服务 | MIT；durable workflow、重试、timer/signal；本地 workflow/重启查询已验证 |
| 队列/调度 | [Hatchet](https://github.com/hatchet-dev/hatchet) | 依赖/服务 | MIT；DAG、durable task、priority、worker affinity、Postgres；本地 workflow/崩溃恢复/重启已验证；CLI 自定义端口有自检缺陷，需 SDK 配置 |
| 工作流 | [Conductor](https://github.com/conductor-oss/conductor) | 可选服务 | Apache-2.0；本地 workflow/retry 已验证；重启持久化未测 |
| 图/agent | [LangGraph](https://github.com/langchain-ai/langgraph) | Embed/适配 | MIT；state graph、checkpoint、interrupt；SQLite 跨进程恢复已验证 |
| agent 框架 | [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | 适配/后续 | MIT；AutoGen 继任者；workflow/FileCheckpoint/fan-out/HITL；新仓库成熟度待观察 |
| agent 框架 | [Google ADK](https://github.com/google/adk-python) | 适配/后续 | Apache-2.0；workflow runtime、nested workflow、SqliteSession；本地 fake LLM 已验证 |
| agent 框架 | [CrewAI](https://github.com/crewAIInc/crewAI) | 参考/可选 | MIT；Crews/Flows 与工具/context 已验证；缺资源画像调度 |
| agent 框架 | [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | 适配/可选 | MIT；handoff/guardrail/tracing；本地 stub 已验证 |
| 叶级 harness | [DSH](https://github.com/deepseek-ai/deepseek-harness) | 适配/插件 | MIT；插件化 harness；当前已安装/CLI 验证；developer preview，需固定 digest |
| 叶级 harness | [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) | 适配 | MIT；Agent Server/Conversation/工具/SDK；安装/最小运行/健康检查已验证 |
| 叶级 harness | [SWE-agent](https://github.com/SWE-agent/SWE-agent) | 评测/适配 | MIT；coding task agent；安装/CLI/25 tests 已验证；Docker/slow 测试未跑 |
| meta-harness | [Omnigent](https://github.com/omnigent-ai/omnigent) | 适配/参考 | Apache-2.0；多 harness、sub-agents、policy/budget；安装/配置/server 已验证，完整 agent turn 未测 |
| 动态 fanout | [Hive](https://github.com/aden-hive/hive) | 参考/模式 | Apache-2.0；worker budget/approval/tracker；构建/治理测试已验证；完整服务未启动 |
| 交付工作流 | [LoopForge](https://github.com/Tencent/LoopForge) | 参考（暂缓） | LICENSE 文本为 MIT（第三方除外），API 元数据 NOASSERTION；前端 685 tests、Go 构建/服务健康通过，但 Go 单测 18 失败、Docker registry 阻塞 |
| 治理 | [Microsoft Agent Governance Toolkit](https://github.com/microsoft/agent-governance-toolkit) | 适配/参考 | MIT；策略/身份/审计/沙箱；25/25 深测通过，但未知策略名对非全局审批动作存在 fail-open，使用前必须包裹/修复 |
| 观测 | OpenTelemetry；[Langfuse](https://github.com/langfuse/langfuse) | Adopt/可选 | OTel 为规范入口；Langfuse OSS 核心可作可选 UI/后端，ee/ 目录另许可；本地 OTLP/stub 已验证 |
| 评测 | [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai)、[SWE-bench](https://github.com/SWE-bench/SWE-bench) | Adopt/参考 | MIT；mock 任务/本地合成 SWE-bench 流程已验证；真实 SWE-bench 镜像需要预加载/代理 |
| 许可受限 | Restate (BSL-1.1)、Inngest (SSPL)、Arize Phoenix (ELv2)、Multica (附加条件 Apache)、Claude Code (专有) | Reference/法务审查 | 不进入核心默认依赖，除非有明确许可/法务结论 |

## 3. 集成架构

```text
AIHub Control Plane
  Registry/Passport     自定义 schema + 版本/ACL
  Planner               Task Graph Compiler -> 硬过滤 -> 关键路径/HEFT/CP-SAT(可选) -> 预算/lease 预占
  Policy/Govern         AGT 策略能力 + AIHub 自建 BudgetLedger/Lease/Approval
  Evidence/Observe      ScheduleDecision/PlanEvidence/RunEvent + OTel
  Evaluation            Inspect AI + SWE-bench/AIHub delivery-time benchmark

ExecutionEngine SPI  -> Temporal / Hatchet / Conductor 适配器
HarnessAdapter SPI   -> DSH / OpenHands SDK / 其他 harness
PolicyEngine SPI     -> AGT / OPA 类策略
EvidenceSink SPI     -> 追加式事件 + OTel trace
EvalAdapter SPI      -> Inspect / SWE-bench / 自定义质量基准
```

关键自建数据：`EndpointResourceProfile`、`SubtaskContract`、`RunEvent`、`ScheduleDecision`、`PlanEvidence`、`ResourceLease`、`BudgetLedger`、`ApprovalEvent`。核心不变量：缺验收字段不得调度；预算/租约/审批 wait 入证据；重试/重规划有上限；策略/估计器版本可重放；默认关闭探索。

## 4. 改造清单

表 2：阶段化改造清单（P0 契约/测试；P1 底座/适配；P2 调度与基准）。

| 阶段 | 改动 | 验收 |
|---|---|---|
| P0 | 明确参考实现包位置（不污染页面生成器）；更新 README/页面状态，保持“设计 N”未实现声明 | 生成器 `--selftest/--check` PASS；文档不夸大 |
| P0 | 新增 `schemas/`：EndpointResourceProfile、SubtaskContract、RunEvent、ScheduleDecision、PlanEvidence、ResourceLease、BudgetLedger、ApprovalEvent | 缺字段拒绝；schema round-trip；版本/指纹可重放 |
| P0 | 扩展 `ops/dsh-multiagent-delivery` 的 leaf gate/夹具到统一 evidence 结构；保留现有 unittest | 测试/`policy_gate --selftest` PASS |
| P0 | 许可/依赖门清单：MIT/Apache 优先；Restate/Inngest/Phoenix/Multica/Claude Code 例外需 owner/到期/回滚 | 核心依赖许可审查通过 |
| P1 | 实现 ExecutionEngine SPI；先接 Temporal 或 Hatchet（二选一）；对接前验证 priority/affinity/恢复/运维 | crash/retry/resume/timer/signal 集成测试通过 |
| P1 | 实现 HarnessAdapter SPI；先接 DSH 与 OpenHands SDK；统一事件/取消/导出/审批/模型指纹 | 两 harness 跑同一最小任务；状态迁移标有损 |
| P1 | 接 OTel；实现 BudgetLedger/Lease/Fencing/Approval 基础；策略可接 AGT（先修 fail-open） | 超预算/并发/旧 token/审批重放否定测试 |
| P2 | 实现 Task Graph Compiler + 硬过滤 + HEFT 列表调度 + 小图 oracle/lower-bound；CP-SAT 可选并标 fallback | fixed/round-robin/fastest/capability-greedy/HEFT/oracle 配对比较 |
| P2 | 从 trace/eval 校准 EndpointResourceProfile；建立固定任务族交付时延基准 | 预注册阈值/停止规则；质量非劣、成本/尾延迟、配对 CI |
| P2 | 页面/README 只写入已落地能力与证据；更新模块版本与 license/attribution | 页面生成校验 PASS；无手改 HTML |
| P3 | 在线重规划、审批等待、跨 harness 扩展（DeerFlow/ADK/MSAF/Omnigent 按需）；默认关闭探索 | 预注册 canary、预算恢复/熔断、回滚 |

## 5. 当前验证结论

详见 [ops/dsh-multiagent-delivery/VERIFICATION.md](../dsh-multiagent-delivery/VERIFICATION.md)：Temporal、Hatchet、Conductor、LangGraph、MSAF、ADK、CrewAI、OpenAI Agents、DSH、OpenHands SDK、SWE-agent、Hive、Omnigent、AGT、OTel、Langfuse SDK、Inspect、SWE-bench 的最小/深度路径已验证；LoopForge（Go 测试/Docker）及 Paperclip/Multica 仍为部分/静态；AGT fail-open、Hatchet CLI 自定义端口、SWE-bench 真实镜像代理、Python≥3.11 是集成前必须处理的事项。

**不要把上述模块验证当作 AIHub 多级调度已实现、或端到端交付时延已缩短的证据。** 下一步是选定执行底座 + 2 个 harness，建立契约与证据层，再做固定 workload 的配对 A/B。
