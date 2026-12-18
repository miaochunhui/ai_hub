---
title: AIHub 详细：参考架构与产品 · 4.6 事件、上下文与 Skill
lead: 4.6 事件、上下文与 Skill
description: 4.6 事件、上下文与 Skill
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

### 4.6 事件、上下文与 Skill

**事件是共享真源，模型上下文是可重建视图。** RunEvent 只追加，每流单调 seq，配合投影、快照、replay 游标与 gaps 表示；事件、投影、命令收据与 outbox 在事务内提交，副作用在提交后执行；accepted、committed、completed 是不同状态，ack 不等于完成。消息与公告走持久事件日志，在线流只做唤醒与增量，断线按游标追赶；MCP subscriptions、AG-UI、SSE 或 WebSocket 不能当存储或审计。公告和持久 inbox 作为 V1 后条件 backlog，进入产品必须有 ACL、去重、过期、游标与内容隔离，MVP 不因此扩表。T3 的 command、event、projection、outbox 与 receipt 模式，Orca 的 Run 限域消息与 Dispatch 生命周期，Multica 的 issue 快照与通知去重，Paperclip 的任务、审批与执行锁，都支持“任务和事件是共享真源、上下文是视图”的判断（来源与等级见表 5）。

**上下文与截断。** 四类压缩分开标记：传输截断、事件视图压缩、LLM 摘要与长期记忆提取。ContextPack 用 URI、sha256、range 与媒体类型锚定不可变真源；记录 kept、dropped 及原因、摘要状态与 lossy、claims 与来源 span、rehydrate、token 预算和 headroom、生产模型与 prompt 版本。截断三态定义为：complete 完整读取且未截断；truncated 有继续句柄或源引用，必须回读才能作事实；unknown 生产者无法确认完整性，按 lossy 处理，不得作为完整事实源，需重取或失败关闭。摘要与 checkpoint 是派生视图，不能成为唯一事实源；必须先按权限脱敏再生成摘要，所有引用要能打开并校验 digest。

**上下文预算与缓存失效。** 固定与权威层优先于工作集、按需目录与归档层；固定事实溢出时转 anchors 而不是驱逐；权限、审批与安全策略由策略引擎和沙箱执行，不交给模型自判；上下文层冲突写 conflict record 或失败关闭；token 预算按 provider tokenizer 与窗口校准并为压缩请求预留 headroom。缓存失效矩阵覆盖模型与版本、effort、fast mode、工具定义集合与 schema hash、MCP 连接和清单版本、插件中的 MCP 组件、deny 与策略快照、compaction、图片与版本升级；技能/命令追加与文档编辑等不失效样例纳入测试，TTL 只表示新鲜度；工具与检索结果默认 data_only，注解不可信。

**渐进发现与惰性加载。** 上下文按权威层、工作集、按需目录与归档层分层，而不是把所有资料预装进提示。Agent Skills 规范推荐先加载 name、description 与 location 等目录元数据（约百 token 量级是建议），技能正文在激活时注入，scripts 按需执行而不把实现塞进提示，references 与 assets 在需要时读取；规范建议正文小于约五千 token 与五百行，但不是硬限制。MCP 的 tools/list 可缓存并带 TTL 与 scope，server/discover 提供版本化发现；工具 schema 可按客户端能力延迟或搜索加载，搜索结果只是候选，不是授权或事实。目录与工具清单快照带 schema hash、规范化排序与 manifest 版本，列表变化只 bump 版本并按版本替换，缓存 TTL 与版本号分开处理；失败时降级为名称列表并显式告知模型。Claude Code 的实现数字只作产品样本（B），不作为 AIHub 协议字段（A/B，[Agent Skills](https://agentskills.io/specification)、[Claude skills](https://code.claude.com/docs/en/skills)）。

**上下文评测与工程要求。** 评测同时使用 without/with 渐进披露与全量 upfront 加载的配对基线，测量引用可打开率、事实与约束保留率、工具选择 precision/recall、rehydrate、缓存失效正确性、触发 precision/recall、额外轮次、token 成本与注入红队；引用/digest/序列化/注入存在性作为机器断言，事实保留率与任务成功率作为任务族统计阈值，阈值与触发评测切分预注册。缓存失效矩阵与截断三态在评测中逐项检查；阈值先用自身任务集建基线，不采用厂商数字作为 SLA（N，设计）。

**相邻 SOTA 的共同模式。** Claude Code 的团队/子代理、技能、worktree 与压缩说明“文件化指令 + 可重建上下文 + 运行时策略 + 人工介入”可行，但 Agent Teams 默认关闭且需实验开关，worktree 只防误改不是沙箱；OpenHands 的 condenser 文档展示事件视图分离，强调原事件可审计；LangGraph 与 Microsoft Agent Framework 展示 checkpoint、interrupt、state 与 durable workflow 语义；MCP 2026 把工具入口变成逐请求无会话的 HTTP 传输，但协议仍是 JSON-RPC，业务状态与 taskId 不等于无状态。AIHub 的共同抽象是 Passport、事件日志、ContextPack、Grant 与证据，不复制产品内部 thread、prompt 或工作流文件格式；厂商阈值、表结构与默认值只作样本并标 B/N（B，[Agent Teams](https://code.claude.com/docs/en/agent-teams)、[OpenHands condenser](https://docs.openhands.dev/sdk/arch/condenser.md)、[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)、[Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)）。

**为什么分文件夹的纯文本 Skill 有效。** 目录树提供命名空间、相对路径与局部读取，便于审阅、版本化、离线复用与按路径陈列；相对常驻全 prompt 或黑盒向量检索，它可审计、可引用、可测试并可跨客户端复用。元数据先进入目录，正文与资源按需加载，脚本以稳定 CLI 契约执行而不必把全部实现塞进提示；SKILL.md、scripts、references 与 assets 可分别版本化、测试与复用。目录本身不是权限边界，来源信任、allowed-tools、授权与脚本执行仍由 trust gate、Grant、运行时策略与沙箱决定。

**Skill 的信任与来源边界。** 规范没有正式版本号、强签名、签名验证或 security 字段，脚本是任意代码，allowed-tools 只是实验性预批准请求、不是 Grant，不限制未列工具且不跨消息继承；客户端指南的 project 覆盖 user 与 Claude Code 的 enterprise/personal/project 优先级冲突，不可默认为统一算法；项目与仓库来源按不可信处理，symlink 解析后限制允许根，展示来源与 hash；插件以用户权限执行任意代码，hooks、monitors、MCP 与 LSP 进程可能在沙箱外，自动更新会改变已审内容，远端包与更新需 digest/commit/sha256 pin 或审批与回滚。发布固定 validator 与规范快照、做 schema/路径/供应链校验、签名或摘要，clients 等展示页只列产品与厂商自述，不是字段级一致性认证；运行把脚本放进沙箱并与 Grant 取交集（A/B，[Agent Skills spec](https://agentskills.io/specification)、[Agent Skills 客户端实现指南](https://agentskills.io/client-implementation/adding-skills-support.md)、[Claude plugins security](https://code.claude.com/docs/en/plugins/security)）。
