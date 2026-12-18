---
title: AIHub 详细：参考架构与产品 · 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分别标注等级；适配需
lead: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
description: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**2026-07-28 的核心转向。** 后端只提供一个 MCP endpoint，所有 JSON-RPC 请求（包括 tools/call）都是对同一 endpoint 的 POST；协议版本、客户端信息与能力在逐请求元数据中自描述。每个 POST 必须带 MCP-Protocol-Version，所有请求带 Mcp-Method，只有 tools/call、resources/read 与 prompts/get 带 Mcp-Name；header 是强制的镜像契约，body 是字段语义源真值，网关必须在路由与限流前校验缺头、非法字符、版本、头体一致以及 Origin，分别返回规范状态码与 -32020、-32022、-32601 等错误，不能把 header 当可选提示。HTTP 使用标准方法语义且没有协议会话；无会话不等于业务无状态，taskId、审批、资源与业务状态仍需外部存储与完整 handle（A，[规范](https://modelcontextprotocol.io/specification/2026-07-28/)、[Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)）。

**发现、多轮输入与结果。** server/discover 是服务器必须实现的可缓存发现入口，普通客户端调用是可选，但 dual-era 与 stdio 回退策略应先用它探测；resultType 区分 complete 与 input_required，扩展值需 capability 识别、未知值无效、旧版缺失按 complete。MRTR 只适用于 tools/call、resources/read 与 prompts/get：input_required 结果至少含 inputRequests 或 requestState，客户端重试原参数并携带 inputResponses 与原样回显的 requestState，且使用新的 JSON-RPC id；requestState 视为攻击者可控，影响授权、访问或业务逻辑时服务端必须做完整性保护并校验 principal、TTL 与请求摘要，单次消费由服务端强制；input_required 与任何带 inputResponses/requestState 的重试不得缓存（A，[MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr)、[caching](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching)）。

**缓存、任务与授权。** 六个可缓存 RPC 的 complete 结果必须带 ttlMs（不小于 0，缺失或负值按 0）与 cacheScope；public 可跨授权上下文但不得包含用户数据，private 按授权上下文分区，分页保持同一 scope，列表变化通知立即失效，MRTR 结果不缓存；MCP 缓存是协议内语义，不等于 HTTP ETag 或 CDN 对 POST 响应的缓存。Tasks 扩展必须显式声明能力，创建返回前持久化，get/update/cancel 与通知独立，终态不可回迁，TTL 到期清理可审计。授权是可选启用；启用时 AS 必须符合 OAuth 2.1，PRM 必须，resource 同时出现在授权与 token 请求，issuer 精确匹配，PKCE 必须且技术可行时 S256 必须，客户端注册顺序为预注册、CIMD、DCR，DCR 仅兼容退路；CIMD 文档必须校验 client_id、redirect 与 JSON 结构并限制抓取，DCR 必须 application_type，凭据按 issuer 隔离，禁止 token passthrough（A，[authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)、[client registration](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration)、[Tasks](https://modelcontextprotocol.io/extensions/tasks/overview)）。

**为什么像 HTTP server 但不是 REST。** 单端点 POST、普通 HTTP 状态码与头部、OAuth 资源服务器、HTTP 与负载均衡可以直接复用，使它部署得像普通 HTTP API；但它仍使用 JSON-RPC 方法信封，没有 REST 资源与 verb、ETag 或条件 GET，仍保留 server/discover、扩展协商、MCP 专属错误码与方法名语义。协议定义 OAuth profile 与 resource 边界，但不执行授权决策、不提供沙箱或持久业务状态；工具注解与描述在非信任来源必须视为不可信，工具投毒与提示注入不会因 HTTP 化消失（A/N，见表 6）。

**AIHub MCP 最低一致性面。** 在既有 Agent Router、agentgateway 与 LiteLLM 之上增加配置、校验与夹具，不另造通用代理，至少覆盖以下负例与绑定：
