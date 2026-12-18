---
title: AIHub 详细：竞品分析 · 与 AIHub 的关系
lead: 集成、采纳与不复制（7.5）。
description: 集成、采纳与不复制（7.5）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

### 7.5 与 AIHub 的关系：集成、采纳与不复制

**层级关系先于产品竞争。** AIHub 是模型×harness 的中立评测与路由控制面，四产品是工作空间、任务或公司治理的上游控制面；前者回答“在给定任务与约束下，哪个组合能最快、最好地完成任务，并可替换、可复现”，后者回答“人和 agent 在哪里一起工作”。两者可以在同一客户共存：AIHub 不取代 IDE、看板或公司 OS，而是把这些产品的任务、会话、审批与预算事件归一为可验证证据（设计判断 N）。

1. **Adopt：采用协议与外部标准，不重造轮子。** MCP 2026-07-28、A2A、ACP、AG-UI、Agent Skills、OIDC/OAuth 等作为 adapter 与一致性测试输入（[MCP 规范](https://modelcontextprotocol.io/specification/2026-07-28)、[Agent Skills](https://agentskills.io/specification)、[ACP 仓库](https://github.com/zed-industries/agent-client-protocol)）。产品文档是声明，版本化规范与固定夹具才是 conformance 依据。
2. **Integrate：把四产品当上游控制面，不当执行内核。** Orca 提供 IDE/工作空间入口；T3 Code 提供事件状态与 HITL 样本；Multica 提供 issue/run 任务与通知模型；Paperclip 提供组织、审批、预算与连接器治理模式。集成通过公开 API/adapter 与事件映射实现；某产品没有公开 REST/OpenAPI（如 Orca 本轮未发现，N）时不假设可远程编排，先按公开能力做适配评估。许可、商标与第三方声明以第 7.4 节原文链接和法务确认为准，不复制未明确授权代码、UI 或 EE。
3. **Build：只建中立缺失层。** 在既有控制面/数据面模块内补版本化契约：agent 身份卡与 capability grant、lease/fencing、预算 reservation/ledger、approval event（绑定 payload hash、policy version、到期与理由）、context pack（来源、kept/dropped、truncated、可回源）、统一 run/evidence 信封、并发与重放负测、MCP/ACP 一致性套件。它们不是第三套平台，也不是新 harness（设计 N）。
4. **Reject：不复制产品表面，也不重复建设。** 不做通用 IDE、issue 看板、公司管理 UI、通用 MCP 代理、独立调度器产品或模型网关的同类替代；不把某家的 Full access、owner 全权 bot、无沙箱 daemon、recorded-spend 后置硬停等默认值搬进 AIHub；不把调试日志当合规审计，不把提示词规则当 enforced policy。
5. **兼容性口径。** Orca 官方支持列表与 Multica provider 列表声明列出 DeepSeek Harness（声明层 A/B，端到端 smoke 未做 N；Multica 还需 profile 与供应链评估）。T3 Code 仅声明支持任意 ACP agent，官方列表没有列出 DeepSeek Harness；DeepSeek Harness 是否实现 ACP、能否经 ACP 接入及端到端 smoke 均未核验（N）。Paperclip 的适配器路径也需按官方文档确认（A/B/N）；兼容性声明不等于 AIHub 已验证，进入矩阵前必须跑一致性 smoke（[Orca supported](https://orca.dev/docs/agents/supported)、[Multica providers](https://www.multica.ai/docs/providers)、[T3 ACP](https://t3.codes/docs/providers-acp.md)、[Paperclip adapters](https://docs.paperclip.ing/reference/adapters/overview/)）。
