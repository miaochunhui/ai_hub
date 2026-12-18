---
title: AIHub 详细：参考架构与产品 · 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分别标注等级；适配需
lead: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
description: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 6（续）**

| 标准或协议 | 版本与状态（证据） | 角色与边界 | AIHub 使用方式与测试重点 | 主要风险与不能假设 | 来源 |
| --- | --- | --- | --- | --- | --- |
| AG-UI | 1.0 稳定版；事件流与状态投影（A/B） | agent 到 UI 的事件流；不负责持久、认证或队列 | 作为运行与人工审批的 UI 投影：run、step、消息与状态事件；interrupt 关闭 run，resume 是新 run，必须覆盖全部未决 interrupt；能力声明只作界面提示；截断与降级显式告警 | 在线流不是业务真源；resume、interrupt 与历史重建由应用负责；状态事件伪造与权限面扩张需负测 | [规范](https://docs.ag-ui.com/spec/1.0/index.md) |
| OpenTelemetry GenAI | 语义约定迁入独立仓库，状态 Development；旧 `gen_ai` 键 Moved 或 Deprecated（A） | 观测词汇与 span，不是传输或调度协议 | 以内部 canonical trace schema 为主，版本化导出 OTel；在 MCP `_meta` 传递 traceparent、tracestate 与 baggage，网关统一注入；锁定新仓 commit 或 tag 并做升级回归 | 旧键不能当稳定 API；字段漂移、prompt 隐私、span 属性泄露；审计事件不能依赖采样 | [规范](https://opentelemetry.io/docs/specs/semconv/gen-ai/)、[新仓](https://github.com/open-telemetry/semantic-conventions-genai/blob/8929e888c172e245539c390a793c0e54cd1a320d/docs/gen-ai/gen-ai-agent-spans.md) |
| OpenInference | 语义与埋点规范；LLM、agent、tool、retriever span（B） | 观测语义补充，不是标准协议 | 与 OTel 并行映射，避免被单一平台 SDK 锁定；span kind、属性、评测与脱敏做字段映射测试 | 与 GenAI 约定重叠、字段不一致；不能替代内部证据 schema | [仓库](https://github.com/Arize-ai/openinference) |
| 模型供应商协议 | OpenAI Chat Completions 与 Responses、Anthropic Messages、Gemini generateContent（B） | 模型接入的公共接口与原生协议 | 最低公共接口加原生适配器；显式建模流式、工具调用、结构化输出、reasoning、PDF、系统提示、多模态、安全设置、缓存与错误码；记录 served model 与条款快照 | 兼容层会掩盖语义差异；多模态与原生能力不与 OpenAI 兼容层等价；区域与数据政策不同 | [OpenAI 文档](https://platform.openai.com/docs/overview)、[OpenAI API](https://platform.openai.com/docs/api-reference)、[Anthropic Messages](https://docs.anthropic.com/en/api/messages)、[Gemini](https://ai.google.dev/api/generate-content) |
| OAuth、OIDC、SCIM、CIMD | OAuth 2.1 仍为 IETF 草案；MCP 2026-07-28 引用 draft-13，当前同族草案已推进但不得混写（A/B）；OIDC 用于企业 SSO；SCIM 用于供应；CIMD 是 MCP 客户端身份文档 | 身份、授权与账户生命周期；令牌受众和资源分离 | 企业 SSO 与 SCIM 放 V1；令牌校验 issuer、audience、resource、expiry 与 revoke；PKCE 与 S256；委托只收窄；禁止 token passthrough；密钥放 broker；短期 token 绑定 run 与 audience；AIHub 自有 profile 固定引用草案版本 | 委托混淆、长时凭证扩散、受众不清、把登录态当授权；OAuth 2.1 不是已完成标准，WIMSE 也只作方向 | [MCP 授权](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)、[RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)、[RFC 9728](https://www.rfc-editor.org/rfc/rfc9728.html)、[OAuth 2.1 草案](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/) |
