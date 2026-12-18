---
title: AIHub 详细：参考架构与产品 · 4.3 协议与工具适配（续）
lead: 4.3 协议与工具适配（续）
description: 4.3 协议与工具适配（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**缩写约定。** MCP 是模型连接工具与数据的协议（2026-07-28 版）；A2A 是智能体之间的委派与发现协议；ACP 是编辑器与编码智能体交互协议（v2 为 Preview）；AG-UI 是智能体到前端的事件流协议；MRTR 是服务端请求补充输入后可重试原请求的多轮请求模型；PRM 是受保护资源元数据；PKCE 是授权码换取令牌的防拦截校验；CIMD 与 DCR 分别是客户端 ID 元数据文档和动态客户端注册；DPoP 是把令牌绑定到客户端密钥的发送方约束令牌。

### 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分别标注等级；适配需一致性测试）

| 标准或协议 | 版本与状态（证据） | 角色与边界 | AIHub 使用方式与测试重点 | 主要风险与不能假设 | 来源 |
| --- | --- | --- | --- | --- | --- |
| MCP | 2026-07-28 正式版；stdio 与 Streamable HTTP 为现行传输；Tasks 是扩展（Beta 到 Core）；Modern 与 Legacy 两 era，Dual-era 是同时支持两 era 的实现模式（A/B） | 工具、资源与数据接入协议；定义 OAuth 2.1 授权 profile 与 resource 约束，但不执行授权决策，也不提供沙箱或持久业务状态 | 既有网关按一致性 profile 校验单端点 POST、必填镜像头、_meta、Origin 与错误码；Modern 用逐请求元数据、server/discover、MRTR、Tasks、缓存语义与 OAuth profile；Legacy 与 dual-era 走隔离适配和弃用迁移；负测缺头、头体不符、错误版本、跨上下文缓存、token 转发和跨租户 | 工具注解、描述、instructions 与结果均不可信；缓存不是访问控制或状态真源；扩展碎片、工具投毒、提示注入、代理缓冲与会话误区不会因 HTTP 化消失；业务状态仍需 handle 与外部存储 | [规范](https://modelcontextprotocol.io/specification/2026-07-28/)、[传输](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)、[缓存](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching) |
| A2A | 规范 1.0.0，发布补丁 1.0.1；协议 Major.Minor 为 1.0（A/B） | agent 与 agent 的发现、委派、任务与工件；协议本身不授予跨组织授权，身份、scope 与审计由部署平台承担 | 作为跨组织或跨 harness adapter；校验 Agent Card、Task 状态、Message 与 Artifact、扩展字段与版本；卡片签名是 MAY，签名时先规范化；AUTH_REQUIRED 只表示需要认证，不是授权；推送要认证、幂等并校验任务 ID；AIHub 自建事件日志与授权 | 规范要求事件按生成顺序交付且不得重排，但本轮未发现统一事件 seq、游标或持久 replay 保证；push 为至少一次；Card 是发现形态，不是 token 或 lease；卡片伪造、令牌传播与内容注入需负测 | [规范](https://a2a-protocol.org/v1.0.0/specification/)、[介绍](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) |
| ACP | v2 Preview，含 stable baseline 与 unstable schema；v1 并存并按连接协商（A/B） | 编辑器与编码 agent 的交互；不是跨组织通信协议 | harness 与编辑器 adapter：initialize 协商 protocolVersion、capabilities；权限请求（session/request_permission；v2 不提供 fs/terminal API）；prompt 幂等只保证插入一次；compaction 摘要可选且忠实性是 SHOULD；v2 子会话与 session_message 各自独立 ID，不合成、不转发权限；保留未知字段 | v2 仍是 Preview，不能当冻结契约；子会话是层级委托，不是跨组织对等网络；没有标准 trace 头，需要网关注入 | [迁移](https://agentclientprotocol.com/protocol/v2/migration)、[子会话](https://agentclientprotocol.com/protocol/v2/subagents.md) |
