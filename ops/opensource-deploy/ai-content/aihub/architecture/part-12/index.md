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
| 委托令牌交换 | RFC 8693 语义（A） | 用户或服务把有限权限委托给 agent 实例 | 记录 issuer、subject、actor、scope 交集、audience、resource、expiry 与 jti；拒绝重放；每次工具或模型调用绑定策略快照；不得转发他源 token | 只做 scope 交集不够，还要资源、受众与签发者校验；不能把用户 token 直接交给 agent 长期持有 | [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.txt) |
| AP2 | v0.2，agent 支付与授权凭证（B） | 支付与商务授权场景 | 仅观察，不进入核心路径；若接入，只作为审批与支付证据的 adapter | 版本早期、治理迁移；不能替代 AIHub 审批与账本 | [项目](https://ap2-protocol.org/) |
| AGENTS.md 与 Agent Skills | AGENTS.md 为纯 Markdown，无必填 schema；Agent Skills 规范当前无版本号、main 未钉 tag（A 仅限所读快照） | 指令与可复用流程知识；都是内容数据，不是权限来源 | AGENTS.md 的 closest-wins 只作候选规则，必须按客户端声明或探测其解析并展示来源，冲突记录；Skill discovery 注入 name、description 与 location，正文激活时注入，scripts 按需执行、resources 按需读取；发布端严格校验必填字段、字符集、长度、目录名与 name，固定规范快照与 validator commit；来源优先级矩阵展示；allowed-tools 只是实验性预批准请求，与 Grant 取交集；MCP 提供的 Skill 忽略扩展字段、不展开动态命令、无 grant，权限取 server 与 Grant 交集 | 来源优先级与解析在不同客户端不一致；规范无版本号、无强签名；脚本是任意代码，插件/hooks/MCP 进程可能在沙箱外，自动更新会改变已审内容；路径与符号链接逃逸、隐藏指令、动态命令与自动授权风险 | [Agent Skills](https://agentskills.io/specification)、[AGENTS.md](https://agents.md/)、[Claude skills](https://code.claude.com/docs/en/skills) |

**MCP 2026-07-28：结构性成本、HTTP 化边界与一致性基线。**

**旧版结构性成本（推断 N，无一手故障率测量）。** 2024-11-05 初版以 initialize/initialized 握手、协议会话以及 stdio 与 HTTP+SSE 两种传输为核心，没有独立的授权页；2025-03-26 引入 OAuth 2.1 授权框架并引入 Streamable HTTP、弃用 HTTP+SSE（保留 dual-era 回退），握手与会话仍保留；2025-06 加入受保护资源元数据与 resource indicators，2025-11 加入 OIDC 与 CIMD，2026-07 才删除 initialize 与协议会话并强化 issuer 校验。

**旧版运维与交互成本（推断 N）。** 远程部署需要处理长连接、会话粘滞、代理或 CDN 缓冲、扩容与状态恢复的推断性运维成本；工具发现没有现代缓存与发现语义，客户端容易把大量工具 schema 塞进上下文；受众不清、token 转发与动态注册风险逐步修补；旧版 server 到 client 的 sampling、elicitation 与 roots 依赖连接上的 server-initiated request，2026 改走 MRTR，其中只有 elicitation 明确涉及用户 UI，Roots/Sampling/Logging 已进入弃用表。HTTP 化不消除请求级 SSE 的代理缓冲与断流问题，仍需按规范关闭缓冲、发送 keep-alive comment，断流时以新请求 id 重发（A/B/N，[2025-03-26 transport](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)、[2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)）。
