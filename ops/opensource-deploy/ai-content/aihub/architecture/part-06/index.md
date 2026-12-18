---
title: AIHub 详细：参考架构与产品 · 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；A
lead: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
description: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

### 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；AIHub 设计项与调度方法标设计 N，未实现）

| 组件或产品 | 决策 | 采用或借鉴（证据） | 不照抄与反向设计 | 验证重点与退出控制 |
| --- | --- | --- | --- | --- |
| 模型网关数据面 | 采用，不自研通用代理 | LiteLLM 提供多 provider 统一入口、虚拟密钥、预算、限流与 OTel 日志（B；[文档](https://docs.litellm.ai/docs/enterprise)）；需要时以 Bifrost 替换（B；[文档](https://docs.getbifrost.ai/)） | 通用网关不等于 harness 语义或评测治理；不承担未经授权的模型 API 转售 | 固定 digest、私有仓库、禁止自动升级；OpenAI Responses、Anthropic Messages 与 MCP 端点做一致性测试；发布链事件后加强镜像与依赖门禁（[安全说明](https://www.litellm.ai/security)） |
| Agent、工具与 MCP 入口治理 | 可选组件，与模型网关分离部署 | Agent Router 或 agentgateway 负责 Agent、工具、MCP、A2A 的入口与策略路由，不承担计费、密钥账本或 fallback（B；[文档](https://agentgateway.dev/docs/standalone/main/)） | 不另造第二 MCP 代理；入口策略与模型数据面分别验收 | 以 MCP 一致性 profile 和固定夹具测试 discover、版本头、MRTR、Tasks、缓存与 OAuth；入口失败不能绕过拒绝策略 |
| 路由策略与评测 | 自建评测感知路由 | 参考 RouteLLM 等方法，把 harness 任务成功率与工具质量纳入决策（B；[论文](https://arxiv.org/abs/2406.18665)） | 通用网关只按价格、延迟或可靠性路由；不把模型别名当 served model | 策略版本化、可回放，默认关闭在线学习；评测模式禁用探索与回退；回滚到基线策略 |
| 身份、授权与资源账本 | 自建中立 kernel，采用标准与策略引擎 | OAuth、OIDC、RFC 8693、RFC 8707、RFC 9728、MCP 授权 profile、OPA、WIMSE 仅作方向（A/B；见表 6） | 不复制 bot 使用 owner 全权凭据；不把卡片、工具注解或 Skill allowed-tools 当授权；不把预算当报表 | 跨租户、scope 收窄、重放、audience、issuer、secret 不入 prompt、env、argv、lease fencing、预算竞态与崩溃回收负测；V1 再补 SSO、SCIM、RBAC/ABAC 完整企业治理 |
| 持久执行与事件 | 采用内核，自建任务与事件契约 | Temporal 用事件历史与确定性重放，DBOS 用 Postgres checkpoint，Hatchet 支持等待时驱逐 worker（B；[Temporal](https://docs.temporal.io/workflows)、[DBOS](https://docs.dbos.dev/architecture)、[Hatchet](https://docs.hatchet.run/v1/task-eviction)） | 不新增调度器、图 UI 或消息总线服务；事件日志与投影分离，不在在线流里存业务真源 | 幂等、至少一次投递加去重、seq 与 replay、乱序与缺口、崩溃接管、状态机与人工审批；事件与检查点可导出 |
