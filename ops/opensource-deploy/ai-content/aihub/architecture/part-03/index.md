---
title: AIHub 详细：参考架构与产品 · 表 4：参考技术架构分层（口径：目标架构，2026-12-04 设计基线，2026-12-05 补充契约落点；产品能力按表 8 版本交付；新增契约为设计稿（N），协议细节见表 6）（续）
lead: 表 4：参考技术架构分层（口径：目标架构，2026-12-04 设计基线，2026-12-05 补充契约落点；产品能力按表 8 版本交付；新增契约为设计稿（N），协议细节见表 6）
description: 表 4：参考技术架构分层（口径：目标架构，2026-12-04 设计基线，2026-12-05 补充契约落点；产品能力按表 8 版本交付；新增契约为设计稿（N），协议细节见表 6）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 4（续）**

| 分层 | 控制面职责与新增契约 | 数据面组件 | 关键接口与标准 | 故障隔离与降级 | 采用、自建与边界 |
| --- | --- | --- | --- | --- | --- |
| 身份与策略 | RBAC/ABAC、策略版本、审批；AgentIdentityCard、CapabilityGrant、ResourceLease、BudgetLedger、ApprovalEvent、委托链与 responsible owner | 策略代理、令牌代理、预算账本、审计总线 | OAuth 2.1、OIDC、RFC 8693、RFC 8707、RFC 9728、MCP 授权 profile、OPA、OSCAL | 策略或身份失败默认拒绝；令牌过期或撤销立即失效；密钥只经代理 | 采用标准与 OPA、OIDC，自建账本与策略绑定；V1 补 SSO、SCIM 与多租户；不复制 owner 全权凭据 |
| 模型接入 | 模型注册、能力护照、价格与许可；served model 与条款快照 | 模型网关、协议适配器、密钥保管、缓存 | OpenAI Chat/Responses、Anthropic Messages、Gemini、OpenAI-compatible | 网关故障切换只允许生产模式，评测模式禁用回退 | 采用 LiteLLM 等为数据面，自建策略与证据；默认 BYOK 与客户直签，统一账单、转售与白标须 provider 书面授权；LGPL 组件按义务处理 |
| harness 适配 | harness 注册、版本与权限映射；HarnessAdapter SPI 含 capabilities、runtimePolicy、start、event、export、restore，恢复为有损时显式标记 | 适配器进程、ACP 与 MCP 桥、状态导出器 | ACP v1 与 v2 Preview、MCP、AG-UI、A2A | 适配器崩溃隔离在任务沙箱；恢复失败标 stale，不承诺跨 harness 无缝迁移 | 采用开源 harness，自建统一适配契约；Orca、T3 Code、Multica、Paperclip 只经 adapter 接入，不替换 |
| 任务图、事件与调度 | 任务模板、DAG、配额、优先级、审批；RunEvent、Message、HandoffEnvelope、outbox；事件日志与投影分离 | 持久执行引擎、worker、队列、检查点、事件日志 | 每流单调 seq、snapshot、replay 游标、幂等键、fencing token、OTel trace context | worker 被驱逐后可恢复；重复投递需幂等；在线流只做唤醒，断线按游标追赶 | 采用 Temporal 语义与 DBOS 或 Hatchet 备选，自建薄契约；不新增调度器、图 UI 或协调面 |
