---
title: AIHub 详细：参考架构与产品
lead: 参考技术架构、§4.8 资源禀赋感知子任务调度设计、产品矩阵、版本与质量门。
description: 参考技术架构、§4.8 资源禀赋感知子任务调度设计、产品矩阵、版本与质量门。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 4 参考技术架构

**口径与证据等级。** 本章把公开事实与 AIHub 设计分开写：A 表示官方规范、固定提交源码或官方原文；B 表示官方文档或产品自述（未独立实测）；C 表示可靠二手或明确转述；N 表示本轮未发现公开证据、未核验或 AIHub 设计推断。资料检索与核验截至 2026-12-05；产品版本、价格和页面会漂移，复用前应按官方 tag、commit 与日期重取。四家控制面产品尚未做端到端安装、独立性能或安全测试；没有一手测量的性能、失败率和用户数不作结论。“未发现公开证据”只表示本轮未检索到，不等于能力不存在。工具描述、网页、Skill、摘要与模型输出一律按不可信输入处理。

### 4.1 控制面与数据面

AIHub 采用“控制面集中决策、数据面就近执行”的两层架构，不新增第三平面。控制面负责身份与租户、能力护照与清单、任务图与事件、策略与审批、评测、预算账本、计费与证据；数据面负责模型请求转发、协议翻译、harness 进程、沙箱执行、工具调用、上下文装配、trace 采集与制品分发。控制面故障不能阻断已授权的短任务，数据面故障不能绕过策略；两者通过签名策略包与短期凭证通信，避免长期密钥扩散。参考部署仍支持 SaaS 多租户、客户 VPC 内的 BYOC（客户云账户数据面）、本地数据中心、气隙主权环境与 OEM 嵌入，所有形态共享同一控制 API 与证据格式。

**术语约定。** 能力护照（Passport）是模型、harness、协议、环境、评测、许可与生命周期的机器可读记录，Manifest 是与之合并的清单描述；CapabilityGrant / ResourceLease / BudgetLedger / ApprovalEvent 分别是能力授权、带期限与代际令牌的资源租约、预算预占账本和审批事件；fencing token 是租约代际编号，用于拒绝过期持有者继续写入；outbox 是与状态同事务提交、提交后再投递的事件表；投影是由事件日志重建的可查询视图；BYOC 指数据面部署在客户云账户内，BYOK 指客户自持密钥并与 provider 直签；TTL 指有效期；DAG 指有向无环依赖图；EE 指企业版目录；SPI 指服务提供接口；HITL 指人工介入与审批。

**术语约定二（运维与产品对象）。** worktree 是同一仓库的独立 Git 工作树（可并行但不等于安全沙箱）；provenance 是来源链；daemon 是本机常驻进程；quarantine 是隔离区；CAS 是比较并交换；handoff 是带上下文与验收边界的交接；egress 是出站网络；Dispatch 是 Orca 的生命周期派发对象；companion 是配套移动或第二客户端；checkout 是任务签出；provider 是产品接入的模型或编码智能体实现。

**术语约定三（协议与调度）。** MCP 是模型连接工具与数据的协议；A2A 是智能体间发现与委派协议；ACP 是编辑器与编码智能体交互协议；AG-UI 是智能体到前端的事件流协议；MRTR 是多轮请求/输入重试模型；PRM 是受保护资源元数据；PKCE 是授权码换取令牌的防拦截校验；CIMD 与 DCR 分别是客户端 ID 元数据文档与动态客户端注册；DPoP 是把令牌绑定到客户端密钥的发送方约束令牌；makespan 是从首个可执行子任务启动到集成验收完成的端到端时长；HEFT 是异构最早完成时间的列表调度启发式。

**增量原则。** 竞品机制不重排模块、不新增第三平面或公司 OS，而是作为既有模块的版本化契约与垂直切片：Passport/Manifest v1 落在 Registry 与 Conformance；Grant、Lease、BudgetLedger、ApprovalEvent 落在 Router 与 Govern；RunEvent、Message、HandoffEnvelope 落在 Orchestrate 与证据层；ContextPack、Skill artifact 落在上下文证据层、Registry 与 Conformance；MCP、A2A、ACP、AG-UI 适配落在 harness adapter 与 Conformance。

采用标准（MCP、A2A、ACP、AG-UI、Agent Skills、OAuth/OIDC、OTel、OPA 等），集成产品（Orca、T3 Code、Multica、Paperclip 作为工作区、任务、审批与治理上游），自建中立缺失层（身份资源账本、上下文与证据契约、一致性测试、策略与审计），拒绝重复建设（harness、IDE、画布、独立调度器产品、通用 MCP 代理、公司管理 UI）；任务图调度只作为既有 Orchestrate/Govern 的版本化策略层。静态声明与动态授权严格分离：Passport 与 Agent Card 只说明“是什么、能做什么”，Grant、Lease 与 Ledger 决定“此刻被允许做什么、消耗什么”；写操作、资金、权限与发布默认失败关闭；跨租户硬隔离；真实密钥只以引用或短期代理方式出现，不进入 prompt、环境变量、命令行或日志。MVP 仍按第 5 章范围收敛，身份服务、审批、SSO 与持久上下文按 V1 交付，公告、技能市场、联邦等只在有设计伙伴需求时后置。

**端到端运行链。** 第一阶段注册：接入模型、harness、工具、Skill 与数据源，生成 Passport/Manifest v1 初稿；身份、版本、digest、许可、来源和声明能力写入 declared 层，闭源 API 无法提供的权重哈希标为不适用；未签名或来源不明制品进入隔离目录，不进入运行候选。第二阶段探测：在隔离沙箱执行协议、工具、权限、模板、错误语义与行为测试，把结果写入 observed 与 probe 层；MCP 走 modern、legacy 与 dual-era 夹具，版本固定，失败只记未核验，不用厂商声明补全。第三阶段组合评测：在私有任务集上运行模型与 harness 组合，绑定 served model、协议版本、harness digest、环境 digest、策略快照与随机种子；保存 trace、成本、失败分类和上下文保真指标；评测模式禁用自动回退、探索路由与共享缓存。

第四阶段发布策略：把评测结论转为路由、配额、审批、数据驻留与工具允许列表策略，按版本签名发布；Grant 由策略派生且只能收窄，人工复核绑定 payload 哈希、策略版本与到期时间。第五阶段运行：任务图与调度策略按策略选择组合；网关在客户 BYOK 授权与 provider 条款约束下签发短期模型凭证；沙箱通过密钥代理访问外部系统；工具调用经既有 MCP 网关；每步写入事件日志、outbox、上下文包与审批记录，预算按预占与账本准入；审计事件不采样。第六阶段数据飞轮：在客户授权、脱敏和 opt-in 前提下，把生产失败样本转为新评测集，重新校准路由与阈值；每次更新保留版本、来源、签名与失效期，形成可回滚闭环。

### 表 4：参考技术架构分层（口径：目标架构，2026-12-04 设计基线，2026-12-05 补充契约落点；产品能力按表 8 版本交付；新增契约为设计稿（N），协议细节见表 6）

| 分层 | 控制面职责与新增契约 | 数据面组件 | 关键接口与标准 | 故障隔离与降级 | 采用、自建与边界 |
| --- | --- | --- | --- | --- | --- |
| 注册与护照（Registry） | 统一 Passport/Manifest v1；身份、版本、digest、协议 profile、能力、环境、许可、证据与生命周期；declared、observed、probe 分层；合并既有护照字段，禁止第四套词汇 | 注册表、目录连接器、制品与证据存储 | Passport schema（N）、Agent Skills、SPDX/CycloneDX、Sigstore | 未签名或未观测字段标 N 并隔离；目录不可用只影响发现 | 自建单一 schema 与 validator；采用现有目录与签名工具；不做公司 OS |
| 入口与体验 | 租户、项目、权限、审计；可选的控制面产品 adapter | Web 控制台、CLI、REST、SDK、MCP 服务端 | OpenAPI、OIDC、SCIM、MCP 2026-07-28 | 控制台不可用不影响已签发任务 | 自建前端与 SDK，采用 OIDC；不替换 IDE、工作板或协作 UI |
| 身份与策略 | RBAC/ABAC、策略版本、审批；AgentIdentityCard、CapabilityGrant、ResourceLease、BudgetLedger、ApprovalEvent、委托链与 responsible owner | 策略代理、令牌代理、预算账本、审计总线 | OAuth 2.1、OIDC、RFC 8693、RFC 8707、RFC 9728、MCP 授权 profile、OPA、OSCAL | 策略或身份失败默认拒绝；令牌过期或撤销立即失效；密钥只经代理 | 采用标准与 OPA、OIDC，自建账本与策略绑定；V1 补 SSO、SCIM 与多租户；不复制 owner 全权凭据 |
| 模型接入 | 模型注册、能力护照、价格与许可；served model 与条款快照 | 模型网关、协议适配器、密钥保管、缓存 | OpenAI Chat/Responses、Anthropic Messages、Gemini、OpenAI-compatible | 网关故障切换只允许生产模式，评测模式禁用回退 | 采用 LiteLLM 等为数据面，自建策略与证据；默认 BYOK 与客户直签，统一账单、转售与白标须 provider 书面授权；LGPL 组件按义务处理 |
| harness 适配 | harness 注册、版本与权限映射；HarnessAdapter SPI 含 capabilities、runtimePolicy、start、event、export、restore，恢复为有损时显式标记 | 适配器进程、ACP 与 MCP 桥、状态导出器 | ACP v1 与 v2 Preview、MCP、AG-UI、A2A | 适配器崩溃隔离在任务沙箱；恢复失败标 stale，不承诺跨 harness 无缝迁移 | 采用开源 harness，自建统一适配契约；Orca、T3 Code、Multica、Paperclip 只经 adapter 接入，不替换 |
| 任务图、事件与调度 | 任务模板、DAG、配额、优先级、审批；RunEvent、Message、HandoffEnvelope、outbox；事件日志与投影分离 | 持久执行引擎、worker、队列、检查点、事件日志 | 每流单调 seq、snapshot、replay 游标、幂等键、fencing token、OTel trace context | worker 被驱逐后可恢复；重复投递需幂等；在线流只做唤醒，断线按游标追赶 | 采用 Temporal 语义与 DBOS 或 Hatchet 备选，自建薄契约；不新增调度器、图 UI 或协调面 |
| 批与 GPU 调度（外部端点边界） | 只登记客户已有 GPU 集群的端点、配额标签与兼容性，不交付调度器 | 不内置 Kueue 或 Ray 产品；只提供参考集成与端点探测 | 外部端点 API、模型服务协议 | 端点不可用只影响该端点；AIHub 任务图仍可回放 | 不作为交付项；可选伙伴集成 |
| 沙箱执行 | 隔离级别、镜像、网络、密钥与配额；默认拒绝出网；worktree 不被当作安全边界 | microVM、gVisor/Kata、容器、Wasm、浏览器沙箱 | agent-sandbox API、OpenSandbox API、OCI | 沙箱逃逸隔离宿主；凭据不进入 guest 与快照 | 采用 Firecracker、gVisor、Kata 与 agent-sandbox，自建安全控制面；容器不作为不可信多租户边界 |
| 工具与连接器 | 工具目录、权限、签名与版本；MCP profile；工具注解和描述按不可信处理；输出隔离与连接器动作风险 | MCP 网关、连接器、出站代理 | MCP 2026-07-28、OpenAPI、OAuth、CIMD | 工具失败可重试或降级，凭据不进入 guest；越权、注入与 SSRF 负测阻断 | 采用 MCP 生态与既有入口网关，自建允许列表、签名、结果隔离与一致性测试；不造第二代理 |
| 上下文与 Skill（既有模块内的横向契约） | ContextPack schema、Skill artifact v1、validator 与信任门；压缩声明 kept 与 dropped；检索结果显式截断 | 工件存储、上下文装配器、Skill loader（V1） | Agent Skills 格式、URI 与 sha256 引用、provider token 预算 | 摘要丢失标 lossy；引用不可打开判评测失败；截断必须带标志与继续句柄 | 自建契约与评测，采用格式与对象存储；不硬编码厂商阈值，不把黑盒摘要作为唯一事实源 |
| 观测与评测 | Run/Evidence 信封、指标、评测集、门禁、证据签名；上下文保真与缓存失效测试 | OTel Collector、trace 存储、eval runner | OTel GenAI、OpenInference、内部 canonical schema | 遥测缓冲与采样，审计事件不采样；后端故障不丢证据 | 采用 OTel 与 Langfuse、Promptfoo 等，自建证据层；trace UI 不是唯一数据源 |
| 数据飞轮 | 数据集版本、脱敏、授权与回放 | 数据湖、特征与样本库、标注队列 | 数据集卡、内容哈希、签名 | 客户数据默认不训练，跨租户不共享 | 自建数据契约与隔离 |
| 治理与合规 | 许可、SBOM、模型卡、区域策略；第三方许可分类与例外 | 扫描器、制品仓库、签名服务 | SPDX、CycloneDX、SLSA、Sigstore、OSCAL | 未签名或未授权制品不得进入运行；例外有 owner、范围与到期 | 采用扫描与签名工具，自建策略与证据包；不替代外部审计 |
| 基础设施 | 租户隔离、备份、灾备、密钥管理 | Kubernetes、Postgres、对象存储、KMS/HSM | OIDC、KMS、SIEM、不可篡改存储 | 单区域故障可切换到备用区域 | 采用云基础设施，控制数据可迁移 |

### 4.2 组件选型与产品映射

**集成边界（设计 N）。** AIHub 的产品边界是中立契约、证据与治理，不把控制面产品当作待替换的对手。Orca、T3 Code、Multica、Paperclip 分别证明会话身份与 worktree 编排、事件溯源控制面、issue/run 协作、公司级责任与审批的可行模式；AIHub 通过 adapter 导入任务、审批、身份与审计事件，复用机制而不复用代码或 UI。四家产品都存在默认高权限、状态存储不能当合规审计、产品活动日志不是证据链等风险样本，不能直接照搬为 AIHub 默认值。

**第三方许可与权利。** 各项目许可名称与原文状态见表 17，官方文件入口见第 7.4 节；AIHub 不复制未明确授权代码、UI 或 EE，具体权利、商标使用与再分发条件以官方原文和法务确认，不以 GitHub 可公开访问作为授权；本页不是法律意见。

### 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；AIHub 设计项与调度方法标设计 N，未实现）

| 组件或产品 | 决策 | 采用或借鉴（证据） | 不照抄与反向设计 | 验证重点与退出控制 |
| --- | --- | --- | --- | --- |
| 模型网关数据面 | 采用，不自研通用代理 | LiteLLM 提供多 provider 统一入口、虚拟密钥、预算、限流与 OTel 日志（B；[文档](https://docs.litellm.ai/docs/enterprise)）；需要时以 Bifrost 替换（B；[文档](https://docs.getbifrost.ai/)） | 通用网关不等于 harness 语义或评测治理；不承担未经授权的模型 API 转售 | 固定 digest、私有仓库、禁止自动升级；OpenAI Responses、Anthropic Messages 与 MCP 端点做一致性测试；发布链事件后加强镜像与依赖门禁（[安全说明](https://www.litellm.ai/security)） |
| Agent、工具与 MCP 入口治理 | 可选组件，与模型网关分离部署 | Agent Router 或 agentgateway 负责 Agent、工具、MCP、A2A 的入口与策略路由，不承担计费、密钥账本或 fallback（B；[文档](https://agentgateway.dev/docs/standalone/main/)） | 不另造第二 MCP 代理；入口策略与模型数据面分别验收 | 以 MCP 一致性 profile 和固定夹具测试 discover、版本头、MRTR、Tasks、缓存与 OAuth；入口失败不能绕过拒绝策略 |
| 路由策略与评测 | 自建评测感知路由 | 参考 RouteLLM 等方法，把 harness 任务成功率与工具质量纳入决策（B；[论文](https://arxiv.org/abs/2406.18665)） | 通用网关只按价格、延迟或可靠性路由；不把模型别名当 served model | 策略版本化、可回放，默认关闭在线学习；评测模式禁用探索与回退；回滚到基线策略 |
| 身份、授权与资源账本 | 自建中立 kernel，采用标准与策略引擎 | OAuth、OIDC、RFC 8693、RFC 8707、RFC 9728、MCP 授权 profile、OPA、WIMSE 仅作方向（A/B；见表 6） | 不复制 bot 使用 owner 全权凭据；不把卡片、工具注解或 Skill allowed-tools 当授权；不把预算当报表 | 跨租户、scope 收窄、重放、audience、issuer、secret 不入 prompt、env、argv、lease fencing、预算竞态与崩溃回收负测；V1 再补 SSO、SCIM、RBAC/ABAC 完整企业治理 |
| 持久执行与事件 | 采用内核，自建任务与事件契约 | Temporal 用事件历史与确定性重放，DBOS 用 Postgres checkpoint，Hatchet 支持等待时驱逐 worker（B；[Temporal](https://docs.temporal.io/workflows)、[DBOS](https://docs.dbos.dev/architecture)、[Hatchet](https://docs.hatchet.run/v1/task-eviction)） | 不新增调度器、图 UI 或消息总线服务；事件日志与投影分离，不在在线流里存业务真源 | 幂等、至少一次投递加去重、seq 与 replay、乱序与缺口、崩溃接管、状态机与人工审批；事件与检查点可导出 |
| 资源禀赋调度策略 | 自建策略层（AIHub 设计 N，未实现），运行在既有持久执行引擎之上，不新增调度器产品 | 能力护照与探测统计给出时延、成功率、成本、上下文与工具画像；参考关键路径优先、硬约束过滤、预算/lease、审批 gate、在线重规划与评测校准 | 不把厂商速度自述当基线；不按单一星数、价格或模型名分配；不做不可回滚的抢占；不把计划当已实现性能 | 对照单一 harness、轮询、最快优先、能力匹配贪心、关键路径 HEFT 类基线与小图 oracle/下界；验证 makespan、质量非劣、单位成功成本、重试、人工等待与重复副作用；先离线回放再小流量 |
| 上下文与证据 | 自建契约与评测，集成现有存储 | ContextPack 以 URI、sha256、range 与媒体类型锚定真源；摘要只作派生视图（N，设计）；事件视图分离参考固定提交的 T3 架构（[架构](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/01_architecture.md)） | 不采用无来源黑盒摘要；不把 T3 的 handoff 预算等产品数字硬编码为协议字段 | 引用可打开、kept/dropped 保留率、rehydrate、截断三态、预算、缓存失效、注入红队；阈值先建基线（B/N） |
| Skill artifact 与 loader | 采用 Agent Skills 格式，自建 registry artifact 与 validator；loader 放 V1 | SKILL.md 目录、六字段 frontmatter、渐进披露与 scripts 执行约定（规范当前无版本号且 main 未 tag；[规范](https://agentskills.io/specification)） | 不把 allowed-tools 当 grant；不自动执行动态命令；项目/仓库来源按不可信处理；不把 MCP Skill 扩展字段当本地权限 | 发布严格校验、消费宽松兼容、固定 validator 与规范快照、签名 digest 与供应链扫描、路径/符号链接、脚本沙箱与超时输出上限、触发 precision/recall；复用代码与规范按 Apache-2.0（保留许可标识），文档（不含规范）按 CC-BY-4.0 署名，AGENTS.md 仓库内容按 MIT 核对（[治理](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/GOVERNANCE.md)、[LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/LICENSE)、[docs LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/docs/LICENSE)） |
| 沙箱 runtime 与托管合作 | 采用多 runtime 加自建安全控制面；托管沙箱只合作 | agent-sandbox 提供 Sandbox、Template、Claim、WarmPool 抽象（B；[文档](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/)）；OpenSandbox 提供 egress 与 credential vault 设计（B；[文档](https://open-sandbox.ai/guides/credential-vault)）；Firecracker 提供 microVM 隔离（B；[仓库](https://github.com/firecracker-microvm/firecracker)）；E2B 提供 BYOC 与按秒计费（B；[价格](https://e2b.dev/pricing)） | 不重资产自建云；不以容器或裸 Wasm 作为不可信多租户边界 | 逃逸、默认出网、密钥进入快照、资源耗尽负测；合同要求数据可导出、运行时源码可用、补丁 SLA 与退出迁移 |
| 可观测 | 采用加自建治理层 | OTel GenAI 与 OpenInference 双映射；Langfuse 或 Opik 可自托管（B；[Langfuse 价格](https://langfuse.com/pricing)）；OTel 语义约定覆盖 GenAI 客户端与 MCP（A/B；[规范](https://opentelemetry.io/docs/specs/semconv/gen-ai/)） | 不把 trace UI 当唯一数据源；调试日志不当合规审计；GenAI 语义约定仍为 Development | 字段版本化、可导出、可替换后端；prompt 隐私与脱敏；trace join 与签名证据回归 |
| 评测执行 | 采用组合工具 | Promptfoo、DeepEval、Inspect AI 支持声明式评测、CI、红队与 scorer（B；[Promptfoo](https://www.promptfoo.dev/)、[Inspect](https://inspect.aisi.org.uk/)） | 不让单一被并购或闭源平台决定结果；公开方法与付费结果分离 | judge 校准、数据污染、工具依赖漂移、复现包与置信区间；结果格式统一 |
| 批处理、GPU 与推理端点 | 只做外部端点兼容，不交付调度器与推理内核 | 客户已有 Kueue、Argo、Ray、vLLM、SGLang、MindIE 等作为外部端点；AIHub 只登记端点与兼容性（N，产品边界） | 不作为 AIHub 交付项，不承诺抢占、吞吐或集群升级 | 端点故障隔离与回放；不纳入 AIHub 发布范围 |
| 模型生态与注册 | 采用解析与双源，自建 canonical registry | Transformers 提供模型定义与聊天模板接口（B；[仓库](https://github.com/huggingface/transformers)）；Safetensors 避免 pickle 执行风险（B；[仓库](https://github.com/huggingface/safetensors)）；HF 与 ModelScope 双源 | 目录不是治理层；不依赖单一 Hub；被收购或平台整合风险需监控 | 来源白名单、哈希、许可双源核验、仿冒仓库阻断、闭源 API 无权重哈希标不适用 |
| 策略与合规 | 采用加自建映射 | OPA、OSCAL、compliance-trestle、Cloud Custodian、OpenSCAP（A/B；[OSCAL](https://pages.nist.gov/OSCAL/)、[OPA](https://github.com/open-policy-agent/opa)） | 不替代审计机构、3PAO 或律师事务所；策略即代码不等于合规结论 | 规则版本固定、策略测试、例外到期、控制映射与证据包；外部审计结论单独出具 |
| 供应链与许可 | 采用 | Syft、Trivy、ScanCode、cosign、SLSA、SPDX 与 CycloneDX（B；[Sigstore](https://docs.sigstore.dev/about/overview/)、[SLSA](https://slsa.dev/spec/v1.1/levels)、[CycloneDX](https://cyclonedx.org/specification/overview/)） | 签名只证明来源与完整性，不证无害或不侵权；专有目录 CI 隔离；第三方许可逐项目分类 | 五层许可元数据、来源固定与声明保留检查、漏洞 SLA、VEX 例外、人工法务确认；许可名称与原文链接见表 17，不把公开可访问当授权 |
| Orca 控制面产品 | Integrate：工作区、会话、插件上游 adapter；不替换其 UI 或 IDE | 借鉴 session 身份与 provenance、Run 限域消息、Dispatch 生命周期、provider compaction 与 hook 能力、worktree 与远端资源亲和、插件信任分级（B；机制详见第 7 章） | 不照抄 bot 使用 owner 全权、提示规则当强制策略、默认 Full access、worktree 当沙箱、明文环境凭据、Cloud 当唯一消息源 | 身份 scope、重放、webhook 与事件授权、沙箱与密钥负测；固定版本与来源；许可名称见表 17，官方文件入口见第 7.4 节，复用条件由原文与法务确认 |
| T3 Code 控制面产品 | Integrate：任务、线程、审批与运行事件 adapter；作为控制面模式参考，不替换 | 借鉴 command/event/projection/outbox/receipt、provider capability 与 runtimePolicy、handoff 预算、per-RPC scope、DPoP、audience 与 link fence（A/B，固定提交；机制详见第 7 章） | 不照抄默认 Full access、OS 用户当沙箱、settings 明文 secret、Labs 当稳定、调试 activity 当审计 | ack 不等于完成、有限 replay 窗口配快照、scope 只收窄、崩溃与重放测试；许可与 TRADEMARK 文件分列，以原文和法务确认（官方入口见第 7.4 节） |
| Multica 协作工作区 | Integrate：issue、run、review 与通知事件 adapter；不替换协作 UI 或公司 OS | 借鉴 Issue 与 Run 分离、review 闸门、陈旧写 409、per-run 短 token 与最小角色交集、通知去重、squad 与 wakeup 熔断、Skill receipt（B/A；机制详见第 7 章） | 不照抄 daemon 继承用户权限或无沙箱、bypass 与 danger 默认、cloud bridge 当 HA；不复制未明确授权代码/UI/EE | 最小权限交集、离场级联、尝试与重试分开、供应链扫描、许可元数据检查与人工确认；许可原文与 EE 占位状态见表 17 与第 7.4 节 |
| Paperclip 治理控制面 | Integrate：公司、任务、审批与成本事件 adapter；不自建公司 OS | 借鉴 company 硬租户、board 与 agent 双主体、responsible user、execution policy 与 typed approval、三 scope 预算、connector 四闸、low-trust/quarantine、Ed25519、配置 revision 与 CAS（B/A；机制详见第 7 章） | 不照抄 org chart 当 IAM、local_trusted 进程归因失败开放、审批未绑定 payload 哈希/无策略版本与到期、grant 只增不减、永久日志无防篡改；recorded spend 不能当唯一硬停 | 预算竞态、崩溃回收、审批重放、跨租户与 secret 负测；审批 payload 哈希与策略版本；许可名称与主体差异见表 17，原文链接见第 7.4 节 |

### 4.3 协议与工具适配

协议只解决互操作，不提供授权、沙箱或持久业务状态。适配层以 canonical 内部契约为主，协议字段映射到 Passport、RunEvent、ContextPack 与证据信封；不认识的字段或事件要保留到扩展区或显式告警，已知字段非法则失败，有损降级必须告警。所有外部网页、工具描述、注解、Skill 与摘要都是数据，不是指令，也不能作为权限来源；协议可以定义 OAuth 授权 profile 与资源约束，但不执行授权决策、不提供沙箱或持久业务状态。

**缩写约定。** MCP 是模型连接工具与数据的协议（2026-07-28 版）；A2A 是智能体之间的委派与发现协议；ACP 是编辑器与编码智能体交互协议（v2 为 Preview）；AG-UI 是智能体到前端的事件流协议；MRTR 是服务端请求补充输入后可重试原请求的多轮请求模型；PRM 是受保护资源元数据；PKCE 是授权码换取令牌的防拦截校验；CIMD 与 DCR 分别是客户端 ID 元数据文档和动态客户端注册；DPoP 是把令牌绑定到客户端密钥的发送方约束令牌。

### 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分别标注等级；适配需一致性测试）

| 标准或协议 | 版本与状态（证据） | 角色与边界 | AIHub 使用方式与测试重点 | 主要风险与不能假设 | 来源 |
| --- | --- | --- | --- | --- | --- |
| MCP | 2026-07-28 正式版；stdio 与 Streamable HTTP 为现行传输；Tasks 是扩展（Beta 到 Core）；Modern 与 Legacy 两 era，Dual-era 是同时支持两 era 的实现模式（A/B） | 工具、资源与数据接入协议；定义 OAuth 2.1 授权 profile 与 resource 约束，但不执行授权决策，也不提供沙箱或持久业务状态 | 既有网关按一致性 profile 校验单端点 POST、必填镜像头、_meta、Origin 与错误码；Modern 用逐请求元数据、server/discover、MRTR、Tasks、缓存语义与 OAuth profile；Legacy 与 dual-era 走隔离适配和弃用迁移；负测缺头、头体不符、错误版本、跨上下文缓存、token 转发和跨租户 | 工具注解、描述、instructions 与结果均不可信；缓存不是访问控制或状态真源；扩展碎片、工具投毒、提示注入、代理缓冲与会话误区不会因 HTTP 化消失；业务状态仍需 handle 与外部存储 | [规范](https://modelcontextprotocol.io/specification/2026-07-28/)、[传输](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)、[缓存](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching) |
| A2A | 规范 1.0.0，发布补丁 1.0.1；协议 Major.Minor 为 1.0（A/B） | agent 与 agent 的发现、委派、任务与工件；协议本身不授予跨组织授权，身份、scope 与审计由部署平台承担 | 作为跨组织或跨 harness adapter；校验 Agent Card、Task 状态、Message 与 Artifact、扩展字段与版本；卡片签名是 MAY，签名时先规范化；AUTH_REQUIRED 只表示需要认证，不是授权；推送要认证、幂等并校验任务 ID；AIHub 自建事件日志与授权 | 规范要求事件按生成顺序交付且不得重排，但本轮未发现统一事件 seq、游标或持久 replay 保证；push 为至少一次；Card 是发现形态，不是 token 或 lease；卡片伪造、令牌传播与内容注入需负测 | [规范](https://a2a-protocol.org/v1.0.0/specification/)、[介绍](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) |
| ACP | v2 Preview，含 stable baseline 与 unstable schema；v1 并存并按连接协商（A/B） | 编辑器与编码 agent 的交互；不是跨组织通信协议 | harness 与编辑器 adapter：initialize 协商 protocolVersion、capabilities；权限请求（session/request_permission；v2 不提供 fs/terminal API）；prompt 幂等只保证插入一次；compaction 摘要可选且忠实性是 SHOULD；v2 子会话与 session_message 各自独立 ID，不合成、不转发权限；保留未知字段 | v2 仍是 Preview，不能当冻结契约；子会话是层级委托，不是跨组织对等网络；没有标准 trace 头，需要网关注入 | [迁移](https://agentclientprotocol.com/protocol/v2/migration)、[子会话](https://agentclientprotocol.com/protocol/v2/subagents.md) |
| AG-UI | 1.0 稳定版；事件流与状态投影（A/B） | agent 到 UI 的事件流；不负责持久、认证或队列 | 作为运行与人工审批的 UI 投影：run、step、消息与状态事件；interrupt 关闭 run，resume 是新 run，必须覆盖全部未决 interrupt；能力声明只作界面提示；截断与降级显式告警 | 在线流不是业务真源；resume、interrupt 与历史重建由应用负责；状态事件伪造与权限面扩张需负测 | [规范](https://docs.ag-ui.com/spec/1.0/index.md) |
| OpenTelemetry GenAI | 语义约定迁入独立仓库，状态 Development；旧 `gen_ai` 键 Moved 或 Deprecated（A） | 观测词汇与 span，不是传输或调度协议 | 以内部 canonical trace schema 为主，版本化导出 OTel；在 MCP `_meta` 传递 traceparent、tracestate 与 baggage，网关统一注入；锁定新仓 commit 或 tag 并做升级回归 | 旧键不能当稳定 API；字段漂移、prompt 隐私、span 属性泄露；审计事件不能依赖采样 | [规范](https://opentelemetry.io/docs/specs/semconv/gen-ai/)、[新仓](https://github.com/open-telemetry/semantic-conventions-genai/blob/8929e888c172e245539c390a793c0e54cd1a320d/docs/gen-ai/gen-ai-agent-spans.md) |
| OpenInference | 语义与埋点规范；LLM、agent、tool、retriever span（B） | 观测语义补充，不是标准协议 | 与 OTel 并行映射，避免被单一平台 SDK 锁定；span kind、属性、评测与脱敏做字段映射测试 | 与 GenAI 约定重叠、字段不一致；不能替代内部证据 schema | [仓库](https://github.com/Arize-ai/openinference) |
| 模型供应商协议 | OpenAI Chat Completions 与 Responses、Anthropic Messages、Gemini generateContent（B） | 模型接入的公共接口与原生协议 | 最低公共接口加原生适配器；显式建模流式、工具调用、结构化输出、reasoning、PDF、系统提示、多模态、安全设置、缓存与错误码；记录 served model 与条款快照 | 兼容层会掩盖语义差异；多模态与原生能力不与 OpenAI 兼容层等价；区域与数据政策不同 | [OpenAI 文档](https://platform.openai.com/docs/overview)、[OpenAI API](https://platform.openai.com/docs/api-reference)、[Anthropic Messages](https://docs.anthropic.com/en/api/messages)、[Gemini](https://ai.google.dev/api/generate-content) |
| OAuth、OIDC、SCIM、CIMD | OAuth 2.1 仍为 IETF 草案；MCP 2026-07-28 引用 draft-13，当前同族草案已推进但不得混写（A/B）；OIDC 用于企业 SSO；SCIM 用于供应；CIMD 是 MCP 客户端身份文档 | 身份、授权与账户生命周期；令牌受众和资源分离 | 企业 SSO 与 SCIM 放 V1；令牌校验 issuer、audience、resource、expiry 与 revoke；PKCE 与 S256；委托只收窄；禁止 token passthrough；密钥放 broker；短期 token 绑定 run 与 audience；AIHub 自有 profile 固定引用草案版本 | 委托混淆、长时凭证扩散、受众不清、把登录态当授权；OAuth 2.1 不是已完成标准，WIMSE 也只作方向 | [MCP 授权](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)、[RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)、[RFC 9728](https://www.rfc-editor.org/rfc/rfc9728.html)、[OAuth 2.1 草案](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/) |
| 委托令牌交换 | RFC 8693 语义（A） | 用户或服务把有限权限委托给 agent 实例 | 记录 issuer、subject、actor、scope 交集、audience、resource、expiry 与 jti；拒绝重放；每次工具或模型调用绑定策略快照；不得转发他源 token | 只做 scope 交集不够，还要资源、受众与签发者校验；不能把用户 token 直接交给 agent 长期持有 | [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.txt) |
| AP2 | v0.2，agent 支付与授权凭证（B） | 支付与商务授权场景 | 仅观察，不进入核心路径；若接入，只作为审批与支付证据的 adapter | 版本早期、治理迁移；不能替代 AIHub 审批与账本 | [项目](https://ap2-protocol.org/) |
| AGENTS.md 与 Agent Skills | AGENTS.md 为纯 Markdown，无必填 schema；Agent Skills 规范当前无版本号、main 未钉 tag（A 仅限所读快照） | 指令与可复用流程知识；都是内容数据，不是权限来源 | AGENTS.md 的 closest-wins 只作候选规则，必须按客户端声明或探测其解析并展示来源，冲突记录；Skill discovery 注入 name、description 与 location，正文激活时注入，scripts 按需执行、resources 按需读取；发布端严格校验必填字段、字符集、长度、目录名与 name，固定规范快照与 validator commit；来源优先级矩阵展示；allowed-tools 只是实验性预批准请求，与 Grant 取交集；MCP 提供的 Skill 忽略扩展字段、不展开动态命令、无 grant，权限取 server 与 Grant 交集 | 来源优先级与解析在不同客户端不一致；规范无版本号、无强签名；脚本是任意代码，插件/hooks/MCP 进程可能在沙箱外，自动更新会改变已审内容；路径与符号链接逃逸、隐藏指令、动态命令与自动授权风险 | [Agent Skills](https://agentskills.io/specification)、[AGENTS.md](https://agents.md/)、[Claude skills](https://code.claude.com/docs/en/skills) |


**MCP 2026-07-28：结构性成本、HTTP 化边界与一致性基线。**

**旧版结构性成本（推断 N，无一手故障率测量）。** 2024-11-05 初版以 initialize/initialized 握手、协议会话以及 stdio 与 HTTP+SSE 两种传输为核心，没有独立的授权页；2025-03-26 引入 OAuth 2.1 授权框架并引入 Streamable HTTP、弃用 HTTP+SSE（保留 dual-era 回退），握手与会话仍保留；2025-06 加入受保护资源元数据与 resource indicators，2025-11 加入 OIDC 与 CIMD，2026-07 才删除 initialize 与协议会话并强化 issuer 校验。

**旧版运维与交互成本（推断 N）。** 远程部署需要处理长连接、会话粘滞、代理或 CDN 缓冲、扩容与状态恢复的推断性运维成本；工具发现没有现代缓存与发现语义，客户端容易把大量工具 schema 塞进上下文；受众不清、token 转发与动态注册风险逐步修补；旧版 server 到 client 的 sampling、elicitation 与 roots 依赖连接上的 server-initiated request，2026 改走 MRTR，其中只有 elicitation 明确涉及用户 UI，Roots/Sampling/Logging 已进入弃用表。HTTP 化不消除请求级 SSE 的代理缓冲与断流问题，仍需按规范关闭缓冲、发送 keep-alive comment，断流时以新请求 id 重发（A/B/N，[2025-03-26 transport](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)、[2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)）。

**2026-07-28 的核心转向。** 后端只提供一个 MCP endpoint，所有 JSON-RPC 请求（包括 tools/call）都是对同一 endpoint 的 POST；协议版本、客户端信息与能力在逐请求元数据中自描述。每个 POST 必须带 MCP-Protocol-Version，所有请求带 Mcp-Method，只有 tools/call、resources/read 与 prompts/get 带 Mcp-Name；header 是强制的镜像契约，body 是字段语义源真值，网关必须在路由与限流前校验缺头、非法字符、版本、头体一致以及 Origin，分别返回规范状态码与 -32020、-32022、-32601 等错误，不能把 header 当可选提示。HTTP 使用标准方法语义且没有协议会话；无会话不等于业务无状态，taskId、审批、资源与业务状态仍需外部存储与完整 handle（A，[规范](https://modelcontextprotocol.io/specification/2026-07-28/)、[Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)）。

**发现、多轮输入与结果。** server/discover 是服务器必须实现的可缓存发现入口，普通客户端调用是可选，但 dual-era 与 stdio 回退策略应先用它探测；resultType 区分 complete 与 input_required，扩展值需 capability 识别、未知值无效、旧版缺失按 complete。MRTR 只适用于 tools/call、resources/read 与 prompts/get：input_required 结果至少含 inputRequests 或 requestState，客户端重试原参数并携带 inputResponses 与原样回显的 requestState，且使用新的 JSON-RPC id；requestState 视为攻击者可控，影响授权、访问或业务逻辑时服务端必须做完整性保护并校验 principal、TTL 与请求摘要，单次消费由服务端强制；input_required 与任何带 inputResponses/requestState 的重试不得缓存（A，[MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr)、[caching](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching)）。

**缓存、任务与授权。** 六个可缓存 RPC 的 complete 结果必须带 ttlMs（不小于 0，缺失或负值按 0）与 cacheScope；public 可跨授权上下文但不得包含用户数据，private 按授权上下文分区，分页保持同一 scope，列表变化通知立即失效，MRTR 结果不缓存；MCP 缓存是协议内语义，不等于 HTTP ETag 或 CDN 对 POST 响应的缓存。Tasks 扩展必须显式声明能力，创建返回前持久化，get/update/cancel 与通知独立，终态不可回迁，TTL 到期清理可审计。授权是可选启用；启用时 AS 必须符合 OAuth 2.1，PRM 必须，resource 同时出现在授权与 token 请求，issuer 精确匹配，PKCE 必须且技术可行时 S256 必须，客户端注册顺序为预注册、CIMD、DCR，DCR 仅兼容退路；CIMD 文档必须校验 client_id、redirect 与 JSON 结构并限制抓取，DCR 必须 application_type，凭据按 issuer 隔离，禁止 token passthrough（A，[authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)、[client registration](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration)、[Tasks](https://modelcontextprotocol.io/extensions/tasks/overview)）。

**为什么像 HTTP server 但不是 REST。** 单端点 POST、普通 HTTP 状态码与头部、OAuth 资源服务器、HTTP 与负载均衡可以直接复用，使它部署得像普通 HTTP API；但它仍使用 JSON-RPC 方法信封，没有 REST 资源与 verb、ETag 或条件 GET，仍保留 server/discover、扩展协商、MCP 专属错误码与方法名语义。协议定义 OAuth profile 与 resource 边界，但不执行授权决策、不提供沙箱或持久业务状态；工具注解与描述在非信任来源必须视为不可信，工具投毒与提示注入不会因 HTTP 化消失（A/N，见表 6）。

**AIHub MCP 最低一致性面。** 在既有 Agent Router、agentgateway 与 LiteLLM 之上增加配置、校验与夹具，不另造通用代理，至少覆盖以下负例与绑定：

- 传输与头部：单端点 POST，Accept 同时支持 JSON 与请求级 SSE，JSON 与 SSE 请求通知成功用 202；GET 与 DELETE 返回 405；不接受或外发 Mcp-Session-Id、Last-Event-ID 或 GET 长流；关闭请求级 SSE 即取消；同一 endpoint 校验必填头、Origin、版本与错误码；Base64 sentinel 与 x-mcp-header 仅 integer、string、boolean，数字类型拒绝并排除工具；notification 的头部策略在规范未定义处由网关显式配置。
- 发现与多轮：server/discover 可缓存；resultType、capability 与错误码矩阵；MRTR 的 inputRequests/inputResponses/requestState、principal、TTL、新 id、重放与禁缓存；MRTR 仅限三种方法，输入请求不等于一定人工。
- 任务与缓存：Tasks 五态、get/update/cancel、durability、TTL 与通知；缓存 ttlMs 与 cacheScope、分页 scope、失效通知、private 分区与无用户数据；缓存不能替代 ACL 或状态真源。
- 授权：PRM、RFC 8707、issuer、audience、PKCE/S256、预注册优先于 CIMD 与 DCR、DCR 兼容、credentials 隔离、拒绝 token passthrough 与 cross-AS 重放。
- 订阅与兼容：subscriptions/listen 为显式 filter，首帧 ack 带 subscriptionId，不发送未订阅类型，关闭 HTTP 流即取消，stdio 重连必须重订阅并重新拉取；Modern 与 Legacy 两 era，dual-era 只是同时支持；stdio 是当前正式传输之一（newline-delimited JSON-RPC），HTTP+SSE 自 2025-03-26 弃用；Roots/Sampling/Logging/DCR 于 2026-07-28 弃用，具体移除窗口以规范为准。
- 观测与信任：traceparent、tracestate 与 baggage 在 _meta 中贯通并脱敏，审计不依赖采样；工具描述、instructions 与结果都按不可信输入扫描（A/B/N，见表 6 与第 4.9 节公开验证要求）。
### 4.4 核心数据契约

核心契约采用“声明、观测、证据”三层，不要求所有产品使用同一种 wire schema；产品通过 adapter 映射到内部对象。任何字段未知时默认拒绝或按版本隔离；canonical 序列化后签名；所有事件只追加；秘密只允许 credential handle 或短时 lease；所有模型、工具与数据访问都带策略快照。表 7 中的全部对象除标准对齐列外都是 AIHub 设计稿（N），未发布为 schema，也未实现；标准对齐列的事实才使用 A 或 B。

### 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一词汇表；标准对齐列的事实为 A/B）

| 对象或契约 | 最小字段或语义 | 声明、观测与证据 | 约束、刷新与失败处理 | 标准或来源（证据） |
| --- | --- | --- | --- | --- |
| Passport 身份与版本 | `object_type`、`canonical_id` 与别名、发布者、版本或构建、digest、来源 URL、签名、许可与通知文件、生命周期 | declared 来自发布者与目录；observed 来自制品哈希与签名；probe 来自一致性测试 | 发布时与每日校验；未签名、来源不明或 digest 不符则隔离；闭源模型无权重哈希标不适用，不伪造字段 | AIHub 设计（N）；签名与许可标准见治理行 |
| Passport 能力 | 上下文、模态、工具调用、结构化输出、reasoning、缓存；harness 的任务循环、工具权限、子智能体、审批与 checkpoint | 文档声明为 declared，行为测试为 observed 或 probe；测试样本、环境 digest 与时间戳入证据 | 版本或升级时刷新；声明与探测不一致时以探测为准并标记；未测能力不作为承诺 | AIHub 设计（N）；行为测试结果由 AIHub 生成 |
| Passport 制品与商业 | provider、模型 revision、权重哈希、格式与量化；标价、单位、缓存折扣、区域差异、更新时间；来源渠道、访问时间、HTTP 状态与正文摘要/hash、固定 ref；代码、权重、数据、API 与 AUP 许可分层 | 仓库 API、制品哈希、官方价格页、条款原文与账单回读；每次抓取记录时间、状态与正文语义 | 发布时与每周；价格每日快照；soft-404 或空壳不当来源，固定 ref 变化触发复核；闭源 API 权重字段标不适用；许可分层不得合并成布尔值 | 官方许可与价格页（B）；哈希与解析（A/B，见表 5） |
| Passport 协议、环境与安全 | 协议版本、传输、profile、扩展、认证、错误语义；镜像 digest、运行时、网络策略、资源配额；SBOM、签名、漏洞与红队结果 | 规范夹具与连接探测；沙箱编排系统；扫描器、SBOM、签名与测试记录 | 每次连接与版本变更；每次任务；持续扫描；未签名或禁止许可制品不得进入运行；例外有 owner、范围、到期与回滚点 | 公开规范（A/B，见表 6）；供应链标准（B） |
| Passport 评测、合规与成本 | 任务集版本、样本量、指标、置信区间、judge 版本；数据区域、评估范围、出口分类、保留期；token 成本、延迟分布、沙箱秒、缓存命中 | 评测运行记录、法务评估、外部审计或测评报告、区域配置、网关账本与 trace | 每次评测、变更时与季度；结论带失效期；模型或价格变化触发复测；未覆盖组合只作探索 | AIHub 设计（N）；认证结论以外部机构为准 |
| Passport 生命周期与代理扩展 | 发布、弃用、维护状态、替代建议；可选 principal、owner、sponsor、tenant、role mandate、harness 与 model 绑定、delegation parent、Skill 引用、预算 scope | 上游公告与仓库元数据；身份由 IdP 或注册表签发；签名卡可选 | 每日检查生命周期；agent 变更模型或工具时卡失效并重验；卡只作声明，不授予权限；删除或停用触发撤销级联 | AIHub 设计（N）；[WIMSE 草案列表](https://datatracker.ietf.org/wg/wimse/documents/) 仍是 IETF 草案，只作方向（A 状态） |
| AgentIdentityCard | 稳定 `agent_id`、principal 与 owner、sponsor、tenant、role 与 mandate、harness 与 model 绑定、协议端点、公钥与签名、能力声明、生命周期 | 一个逻辑 agent 一个稳定标识；实例用短时凭证绑定同一 ID，或显式声明为独立 workload 并记录 parent；卡签名可选，签则校验规范化与 JWS | 卡过期、撤销或上下文变化即失效；不得从名称、进程存在或心跳推断权限；A2A Card 不是 token 或 lease | AIHub 设计（N）；MCP 授权与 A2A 发现（A/B，见表 6） |
| CapabilityGrant | subject、resource、actions、scope、约束、policy_version、issuer、approval_ref、expires_at | 由策略与人工审批派生；记录策略版本与审批引用；每工具、模型、网络、文件与数据分别授权 | 默认拒绝、拒绝优先、到期、委托只收窄；越权或重放拒绝；主体退出时撤销全部 Grant；缺失能力只写未发现公开证据 | AIHub 设计（N）；OAuth scope 与资源语义（A，[RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)、[RFC 9728](https://www.rfc-editor.org/rfc/rfc9728.html)） |
| ResourceLease | holder、resource、mode、quota、fencing_token、TTL、是否可抢占 | 服务端准入、续租与撤销；心跳不是锁；副作用提交前校验 fencing token | 崩溃或超时回收；过期持有者不得写；跨租户资源硬隔离；抢占要可证明停止 | AIHub 设计（N） |
| BudgetLedger | scope（company、agent、project、run）、币种或 token 与时间、cap、committed、reserved、usage_event、pricing provenance | 单事务准入 `available = cap - committed - reserved`；reservation 按最大可能成本封顶；usage 至少一次去重并与 provider 账单对账 | 超时、崩溃与取消回收 reservation；未定价策略显式白名单加人工审批；硬停阻止新增并请求停止在途，不宣称字面原子 cap；故障失败关闭 | AIHub 设计（N）；Paperclip 预算文档自述（B，[成本](https://docs.paperclip.ing/guides/day-to-day/costs/)） |
| EndpointResourceProfile | endpoint_id、model/served_model、harness_id 与 digest、provider/region、版本/digest、能力/协议 profile、任务族条件化成功率与验证通过率、时延分布（p50/p95 或样本+CI）、单次 token/tool/sandbox 成本、排队/冷启动、可用并发/配额/限流、沙箱/本地资源与工作区/GPU/网络亲和、数据分类/驻留/许可/审批范围、declared/observed/probe、证据引用、样本量/置信度、TTL/失效、ACL/可见性、脱敏标记 | 来自护照、探测与本租户授权 trace；记录样本数、窗口、删失、propensity 与更新来源；跨租户聚合需 opt-in | 模型/工具/策略/许可/价格/版本变化触发刷新；过期或置信不足 fail-closed 回退基线并标 stale；无权限字段不可见；读取与变更写审计 | AIHub 设计（N）；端点定义见第 4.8 节，协议见表 6 |
| SubtaskContract 与 TaskGraph | task_id/run_id/parent、目标与验收语句、validator_id/version/digest 与测试 artifact、输入 artifact（URI/sha256/range/媒体类型）、输出 schema、依赖与 transfer、可并行边界、风险/审批类型、允许端点集合、token/成本/时长/重试上限、ContextPack 策略、失败/取消/完成定义 | 契约与图由 planner 生成并签名版本；缺任一验收字段拒绝入 DAG；集成任务显式节点 | 版本化编辑与图 hash；validator 变更触发复验；不允许模型自评通过；重试/超时不改变契约语义 | AIHub 设计（N）；工具与权限语义见表 6、7 |
| ScheduleDecision 与 PlanEvidence | plan_id/graph_hash、policy/estimator 版本、输入画像 hash、候选硬过滤结果、估计分布/置信区间、x(i,e) 与计划时间/关键路径、lease/fencing/budget reservation/approval_refs、实际端点/模型/harness/协议版本、分段实际耗时（排队/冷启动/交接/执行/验证/审批/集成）、重试与部分结果、验证结果、makespan、对照基线与成本、签名与不可变证据引用 | 决策键可与 RunEvent 与证据链 join；重调度写新版本不覆写旧计划 | 预算按 reservation 上限；旧 lease token 必败；审计不采样；证据字段缺失阻止发布 | AIHub 设计（N）；见第 4.8 节与表 10 至表 12 |
| ApprovalEvent | approval_id、run_id、target、payload_hash、policy_version、initiator、approver、outcome 或 status、reason、decision_at、expires_at、SLA、idempotency_key | 审批与具体 payload 绑定；状态含 pending、revision_requested、approved、rejected、cancelled；决策写审计 | initiator 与 approver 不同且不在同一委托链；agent 不可自批；越权、重放、过期拒绝；支持双人复核；SLA 升级不自动通过；停止与取消可验证 | AIHub 设计（N）；Paperclip 审批文档（B，[审批](https://docs.paperclip.ing/guides/day-to-day/approvals/)） |
| 委托与令牌链 | issuer、subject、actor、scope 交集、audience、resource、expiry、jti、签发方式 | 采用 Token Exchange 语义；每次调用绑定 audience 与资源；记录委托深度与 parent | 只收窄、短期、可撤销；禁止 token passthrough 与跨 issuer 复用；重放与 audience 校验失败即拒绝 | RFC 8693、RFC 8707、RFC 9728（A）；MCP 授权 profile（A） |
| RunEvent 与 outbox | event_id、tenant、run、actor、seq、type、payload_hash、policy_snapshot、timestamp、causation 与 correlation | 事件只追加；每流单调 seq；与投影、命令收据、outbox 在同一事务提交；accepted、committed、completed 分开 | 至少一次投递加消费幂等；快照与 replay 游标补齐缺口；有限窗口必须配快照；审计不采样；取消传播到后代 | AIHub 设计（N）；T3 事件溯源架构（A，固定提交，见表 5） |
| Message 与 HandoffEnvelope | message_id、run 与 task、from 与 to、kind、summary 可选、summary_status、summary_lossy、artifact_refs（URI、sha256、媒体类型、range）、context_pack_id、idempotency_key、policy_snapshot、provenance 与 trust、expires_at | 消息不承载关键结果，只引用不可变工件；摘要是派生数据；正文只放必要说明；外部内容不可信 | 幂等键与会话及参与方作用域绑定；单写者用 lease 与 fencing；摘要不能作历史真相；禁止隐藏指令；缺失引用则失败 | AIHub 设计（N）；T3 handoff 预算与可读历史（B，[文档](https://t3.codes/docs/portable-handoffs.md)） |
| ContextPack | pack_id、task、source_refs（URI、sha256、range、媒体类型、trust）、kept、dropped 及原因、summary 与 status、claims 与 source spans、rehydrate、token 预算与 headroom、truncated 三态、producer 模型与 prompt 版本 | 源引用固定 digest 与长度；摘要记录生成模型、prompt 版本与预算；截断使用 complete、truncated、unknown 三态并带继续句柄 | 摘要永不作唯一事实源；引用不可打开或 digest 不符判失败；权限或脱敏先于摘要；四类压缩分开标记；缓存失效按第 4.6 节统一矩阵（含 effort、schema hash、清单版本、图片与升级）；阈值先建基线 | AIHub 设计（N）；Agent Skills 渐进披露（A，表 6）；不硬编码厂商 token 数字 |
| 压缩类别 | 传输截断、视图压缩、LLM 摘要、长期记忆提取四类分别标记，不互相冒充 | 事件视图压缩保留原事件；LLM 摘要记录 kept、dropped、来源与 lossy；长期记忆有 TTL、权限、删除与来源 | 事件流压缩不等于摘要；checkpoint 不是摘要器；摘要输入需脱敏与注入测试；跨 harness 不迁移状态 | AIHub 设计（N）；ACP compaction 可选摘要（A/B，表 6） |
| Skill artifact v1 | SKILL.md 目录摘要、frontmatter 六字段（name、description、license、compatibility、metadata、allowed-tools）、规范与 validator commit、签名与 digest、许可、脚本依赖 pin | 发布时严格校验并记录来源与扫描结果；消费时宽松兼容旧包并留诊断；Discovery 只注入元数据，Activation 注入正文，资源按需 | name 与目录匹配、未知字段发布拒绝、路径逃逸与符号链接拒绝；allowed-tools 与 Grant 交集；脚本非交互、超时、输出上限、默认无网无凭据；MCP Skill 降级 | Agent Skills 规范（A，仅所读 main 快照，无版本号；[规范](https://agentskills.io/specification)）；AIHub 设计（N） |
| HarnessAdapter SPI | capabilities、runtimePolicy、start、event、export、restore、session 身份映射、权限与审批映射；restore 可返回 lossy 与 stale | adapter 通过一致性测试记录能力与负例；状态导出绑定 harness digest；恢复声明不互操作部分 | 恢复失败显式标注；不承诺跨 harness 无缝状态迁移；适配器崩溃隔离；权限只可收窄；事件映射不丢字段 | AIHub 设计（N）；ACP、MCP、A2A 适配器细节见表 6 |

### 4.5 身份、资源与审批

**静态身份不等于授权。** 每个逻辑 agent 只有一个稳定标识，principal、owner、sponsor、tenant、mandate、harness 与 model 绑定、公钥、生命周期都写在身份卡里；运行实例使用短时凭证绑定同一标识，或显式声明为独立 workload 并记录 parent，避免把逻辑 agent 与实例当成两个互相含混的身份。卡片是发现与声明，签名可选；A2A Agent Card 的签名是 MAY，若签名则先做 JSON 规范化，签名只证明来源，不证明权限。不得从名称、进程存在或心跳推断权限；peer 发现采用认证目录与能力协商，能力卡更新带版本、哈希与 TTL，模型、工具或策略变化触发失效。能力与画像卡按 audience、tenant 与 role 做字段级 ACL 和最小披露，只展示可调度摘要，不暴露 secret、内部拓扑或逐租户成本/配额；跨租户发现必须经 registry allowlist 与信任根，不允许 Agent Card 自发联邦，扩展卡需认证读取，资源亲和以 Lease 绑定。

授权面拆成四个对象而不是一个布尔值：CapabilityGrant 决定主体、资源、动作、约束、策略版本、到期与审批引用；ResourceLease 决定某一时刻的资源占用、并发、fencing token 与回收；BudgetLedger 决定预算预占、消耗与对账；ApprovalEvent 决定高风险动作是否获批。拒绝优先、默认关闭、委托只收窄；委托链采用 OAuth Token Exchange 语义并校验 issuer、audience 与 resource，禁止转发他源 token。真实密钥不进入模型上下文、环境变量、命令行或快照，由密钥代理或短期凭证代替；签名由代理或证明服务完成。预算准入用 `available = cap - committed - reserved` 的单事务条件更新，reservation 按最大可能成本封顶，超时与崩溃回收，usage 去重并与账单对账；硬停表示阻止新增工作并请求停止在途，不承诺字面原子上限。responsible owner 是强制字段，离场、停用或转移要有撤销级联与零残留测试；审批必须绑定 payload 哈希、策略版本、到期与幂等键，agent 不能自批。

### 4.6 事件、上下文与 Skill

**事件是共享真源，模型上下文是可重建视图。** RunEvent 只追加，每流单调 seq，配合投影、快照、replay 游标与 gaps 表示；事件、投影、命令收据与 outbox 在事务内提交，副作用在提交后执行；accepted、committed、completed 是不同状态，ack 不等于完成。消息与公告走持久事件日志，在线流只做唤醒与增量，断线按游标追赶；MCP subscriptions、AG-UI、SSE 或 WebSocket 不能当存储或审计。公告和持久 inbox 作为 V1 后条件 backlog，进入产品必须有 ACL、去重、过期、游标与内容隔离，MVP 不因此扩表。T3 的 command、event、projection、outbox 与 receipt 模式，Orca 的 Run 限域消息与 Dispatch 生命周期，Multica 的 issue 快照与通知去重，Paperclip 的任务、审批与执行锁，都支持“任务和事件是共享真源、上下文是视图”的判断（来源与等级见表 5）。

**上下文与截断。** 四类压缩分开标记：传输截断、事件视图压缩、LLM 摘要与长期记忆提取。ContextPack 用 URI、sha256、range 与媒体类型锚定不可变真源；记录 kept、dropped 及原因、摘要状态与 lossy、claims 与来源 span、rehydrate、token 预算和 headroom、生产模型与 prompt 版本。截断三态定义为：complete 完整读取且未截断；truncated 有继续句柄或源引用，必须回读才能作事实；unknown 生产者无法确认完整性，按 lossy 处理，不得作为完整事实源，需重取或失败关闭。摘要与 checkpoint 是派生视图，不能成为唯一事实源；必须先按权限脱敏再生成摘要，所有引用要能打开并校验 digest。

**上下文预算与缓存失效。** 固定与权威层优先于工作集、按需目录与归档层；固定事实溢出时转 anchors 而不是驱逐；权限、审批与安全策略由策略引擎和沙箱执行，不交给模型自判；上下文层冲突写 conflict record 或失败关闭；token 预算按 provider tokenizer 与窗口校准并为压缩请求预留 headroom。缓存失效矩阵覆盖模型与版本、effort、fast mode、工具定义集合与 schema hash、MCP 连接和清单版本、插件中的 MCP 组件、deny 与策略快照、compaction、图片与版本升级；技能/命令追加与文档编辑等不失效样例纳入测试，TTL 只表示新鲜度；工具与检索结果默认 data_only，注解不可信。


**渐进发现与惰性加载。** 上下文按权威层、工作集、按需目录与归档层分层，而不是把所有资料预装进提示。Agent Skills 规范推荐先加载 name、description 与 location 等目录元数据（约百 token 量级是建议），技能正文在激活时注入，scripts 按需执行而不把实现塞进提示，references 与 assets 在需要时读取；规范建议正文小于约五千 token 与五百行，但不是硬限制。MCP 的 tools/list 可缓存并带 TTL 与 scope，server/discover 提供版本化发现；工具 schema 可按客户端能力延迟或搜索加载，搜索结果只是候选，不是授权或事实。目录与工具清单快照带 schema hash、规范化排序与 manifest 版本，列表变化只 bump 版本并按版本替换，缓存 TTL 与版本号分开处理；失败时降级为名称列表并显式告知模型。Claude Code 的实现数字只作产品样本（B），不作为 AIHub 协议字段（A/B，[Agent Skills](https://agentskills.io/specification)、[Claude skills](https://code.claude.com/docs/en/skills)）。

**上下文评测与工程要求。** 评测同时使用 without/with 渐进披露与全量 upfront 加载的配对基线，测量引用可打开率、事实与约束保留率、工具选择 precision/recall、rehydrate、缓存失效正确性、触发 precision/recall、额外轮次、token 成本与注入红队；引用/digest/序列化/注入存在性作为机器断言，事实保留率与任务成功率作为任务族统计阈值，阈值与触发评测切分预注册。缓存失效矩阵与截断三态在评测中逐项检查；阈值先用自身任务集建基线，不采用厂商数字作为 SLA（N，设计）。

**相邻 SOTA 的共同模式。** Claude Code 的团队/子代理、技能、worktree 与压缩说明“文件化指令 + 可重建上下文 + 运行时策略 + 人工介入”可行，但 Agent Teams 默认关闭且需实验开关，worktree 只防误改不是沙箱；OpenHands 的 condenser 文档展示事件视图分离，强调原事件可审计；LangGraph 与 Microsoft Agent Framework 展示 checkpoint、interrupt、state 与 durable workflow 语义；MCP 2026 把工具入口变成逐请求无会话的 HTTP 传输，但协议仍是 JSON-RPC，业务状态与 taskId 不等于无状态。AIHub 的共同抽象是 Passport、事件日志、ContextPack、Grant 与证据，不复制产品内部 thread、prompt 或工作流文件格式；厂商阈值、表结构与默认值只作样本并标 B/N（B，[Agent Teams](https://code.claude.com/docs/en/agent-teams)、[OpenHands condenser](https://docs.openhands.dev/sdk/arch/condenser.md)、[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)、[Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)）。

**为什么分文件夹的纯文本 Skill 有效。** 目录树提供命名空间、相对路径与局部读取，便于审阅、版本化、离线复用与按路径陈列；相对常驻全 prompt 或黑盒向量检索，它可审计、可引用、可测试并可跨客户端复用。元数据先进入目录，正文与资源按需加载，脚本以稳定 CLI 契约执行而不必把全部实现塞进提示；SKILL.md、scripts、references 与 assets 可分别版本化、测试与复用。目录本身不是权限边界，来源信任、allowed-tools、授权与脚本执行仍由 trust gate、Grant、运行时策略与沙箱决定。

**Skill 的信任与来源边界。** 规范没有正式版本号、强签名、签名验证或 security 字段，脚本是任意代码，allowed-tools 只是实验性预批准请求、不是 Grant，不限制未列工具且不跨消息继承；客户端指南的 project 覆盖 user 与 Claude Code 的 enterprise/personal/project 优先级冲突，不可默认为统一算法；项目与仓库来源按不可信处理，symlink 解析后限制允许根，展示来源与 hash；插件以用户权限执行任意代码，hooks、monitors、MCP 与 LSP 进程可能在沙箱外，自动更新会改变已审内容，远端包与更新需 digest/commit/sha256 pin 或审批与回滚。发布固定 validator 与规范快照、做 schema/路径/供应链校验、签名或摘要，clients 等展示页只列产品与厂商自述，不是字段级一致性认证；运行把脚本放进沙箱并与 Grant 取交集（A/B，[Agent Skills spec](https://agentskills.io/specification)、[Agent Skills 客户端实现指南](https://agentskills.io/client-implementation/adding-skills-support.md)、[Claude plugins security](https://code.claude.com/docs/en/plugins/security)）。

**Skill 契约与消费。** 下面是 AIHub 的发布严格档（不等于规范或参考 validator 的逐项行为，规范允许 metadata 扩展、参考实现字符集与目录匹配存在差异，必须固定 validator）；发布端严格校验：目录含大小写精确的 SKILL.md；frontmatter 六字段中 name 与 description 必填，name 1-64 且与目录名一致，按小写 ASCII 字母数字与连字符规则（首尾与连续连字符禁止），description 1-1024，compatibility 1-500，metadata 为 string→string，allowed-tools 标 Experimental，厂商扩展放 metadata 或命名空间；未知字段发布拒绝，记录规范快照与 validator commit；消费端对旧包宽松，name 不匹配或超长仅告警、缺 description 或 YAML 不可解析才跳过，并留诊断。Discovery 仅注入 name、description 与 location，Activation 注入正文，资源相对 Skill 根按需读取且建议一层深；脚本只经 broker 执行，非交互、超时、输出上限、默认无网无凭据、依赖固定；动态命令默认关闭或仅限可信本地来源。

**Skill 的 MCP 与评测边界。** allowed-tools 与 Grant 及 managed policy 取交集；MCP 提供的 Skill 忽略扩展字段与动态命令/附件/变量展开，没有 Grant，权限取 server 与 Grant 交集并审计；来源优先级矩阵覆盖 enterprise、user、project、nested、added-dir、plugin namespace 与跨客户端约定，UI 展示来源与 hash，解析算法按客户端声明或探测而不是宣称统一。评测用 with/without Skill 或前一版本基线、fresh context、引用与 token 计时、should-trigger 与 should-not-trigger 的 train/validation 切分，红队覆盖恶意 instructions、allowed-tools 自授权、路径穿越、脚本投毒、MCP 与外部内容注入；阈值随任务族校准。registry artifact 与 validator 属 MVP，loader 与仓库 UI 放 V1，技能市场与联邦目录属 V2 条件项（Agent Skills 规范 A，仅所读快照无版本号；AIHub 设计 N）。


### 4.7 人机管理、公告与注意力

**责任、组织与授权分离。** 每个 agent/run 必须有 responsible owner 与可追溯的租户/角色/任务来源；组织图或汇报关系只决定委派与升级路径，不是权限模型，权限仍由 Grant、Lease、角色与审批求交集决定。人类董事会/管理员负责预算、雇用、终止、密钥与高风险动作；agent 可以提出目标与任务树，但不能给自己或同伴扩权。离场、停用、转移与合同终止触发 token/lease/grant 撤销级联、运行停止证明与零残留测试（B/A，[Paperclip key concepts](https://docs.paperclip.ing/guides/welcome/key-concepts/)、[roles and permissions](https://docs.paperclip.ing/administration/roles-and-permissions/)）。

**审批与执行策略。** 审批必须绑定具体动作的 payload 哈希、策略版本、发起人、批准人、到期时间与幂等键，状态至少覆盖 pending、revision_requested、approved、rejected、cancelled；agent 不能自批，过期或重放拒绝，SLA 到期升级给人类。review、merge、资金、权限变更、生产写入与供应商授权应进入不同类型的闸门；运行时的 execution policy 阻止 agent 自行把任务标成完成或绕过审批，人工 pause/terminate 必须有可见的停止证明。默认 Full access、自动应答与“提示词规则当策略”都不采用（B/N，[Paperclip execution policy](https://docs.paperclip.ing/guides/power/execution-policy/)、[T3 permission modes](https://t3.codes/docs/permission-modes.md)、[Orca bots security](https://orca.dev/docs/bots/security)）。

**预算与准入。** 预算按 company、agent、project 与 run 分层，准入采用 reservation 与 ledger 条件更新，usage 至少一次去重并与账单对账，超时/崩溃回收，未定价调用显式白名单与审批；硬停表示阻止新增并请求停止在途，不能拿事后 recorded spend 当唯一原子 cap。

**审计与证据分层。** 审计事件 append-only、带 actor、subject、run、policy version、payload hash 与前后状态，签名或 hash chain 可验证，导出行为本身留痕；调试日志、Activity 流与审计证据分层保存（B/N，[Paperclip costs](https://docs.paperclip.ing/guides/day-to-day/costs/)、[activities](https://docs.paperclip.ing/guides/day-to-day/activity-log/)）。

**企业治理附加要求。** MFA、周期性权限复核、policy diff 展示、组织树服务端拒绝环/自指/孤儿、paused 与离场状态升级路径，以及离场清点 token、grant、lease、runtime、autopilot、wakeup 与运行停止证明属于 V1 企业治理；审批 gate 可与准备和沙箱预热并行，但未批准不得提交副作用，审批队列容量与 SLA 等待进入容量模型，超时不得自动通过。账本记录 subject/actor/kid/jti/reservation_id 与 lease revocation epoch，release 仅在同一事务冲回。

**公告与通知。** 公告不能依赖在线流作真源：消息与公告写持久事件日志与 outbox、按流单调 seq、消费幂等与游标追赶，SSE、WebSocket、MCP subscriptions 与 AG-UI 只做唤醒或 UI 投影；CloudEvents 可作兼容信封但不提供重放与交付语义。通知服务端做 actor 排除、mention 与 comment 去重、父任务聚合、系统事件抑制、过期与 ACL，inbox 持久 read/dismiss；人类注意力采用 ranked queue、owner/why me 路由、SLA、snooze 与 archive，避免审批风暴。

**通知样本与边界。** Multica 的通知去重、T3 的 snooze/审批唤醒、Orca 的 Run 限域消息和 Paperclip 的 activity/审批队列是可借鉴样本，各自 schema 不能直接当跨厂商标准（B/A，[Multica inbox](https://www.multica.ai/docs/inbox)、[Paperclip approvals](https://docs.paperclip.ing/guides/day-to-day/approvals/)、[T3 thread sidebar](https://t3.codes/docs/thread-sidebar.md)）。

**公告契约与隐私。** 公告对象至少包含 id、source、type、schema_version、audience、tenant 与 run scope、priority、expiry、dedupe_key、artifact_ref、provenance 与 signature；CloudEvents 兼容时以 source 与 id 作唯一键；HTML 隔离与内容白名单、分级审批、按账号 dismissal；推送与通知 payload 最小化，project、thread、model、status 等敏感元数据不外泄，私有对象去重不得暴露存在性或标记，负例进入测试；T3 的 push 需 opt-in。

**管理指标与边界。** 评测人工接管率、审批 dwell/override、误路由、预算偏差、被丢弃任务、离场残留与运行停止证明；不以单一 star、用户数或 agent 自主率当质量；管理 UI 的公告、组织图与看板不进入 AIHub 核心 MVP，V1/V2 通过 API 与外部产品集成。NIST AI 风险管理框架与欧盟 AI 法的人类监督要求可作为治理检查表，但不是自动化合规结论（B，[NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)、[EU AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)）。


### 4.8 资源禀赋感知的完整子任务编排与整体交付时延优化

**术语与目标（设计 N，未实现）。** 端点 e 是可调度的一组 served model 快照、harness digest、协议 profile、区域、沙箱/runtime、工具集合与 Grant 范围的组合，只能来自 Registry 能力护照与 Conformance 探测，不能是自由文本或模型名。makespan 是从首个可执行子任务启动到集成验收完成的端到端时长；完整子任务是有明确输入、输出、独立验收器与失败语义的最小可交付单元。资源禀赋包括声明与观测两部分：模型能力、上下文、工具使用、harness 执行循环与技能/协议能力、成本与时延分布、成功率、并发、沙箱与本地资源、数据驻留、许可与审批范围；全部带版本、证据等级、TTL 与置信度。目标是在质量、预算、权限、合规和容量约束下降低端到端交付时间与单位成功成本，而不是把整段 prompt 交给“最强模型”；没有普适冠军，也没有未测量就宣称的加速。

**资源画像与发现（设计 N）。** EndpointResourceProfile 是表 7 的契约对象：端点标识与版本、任务族特征、时延与排队/冷启动分位数、成功率与样本量/置信区间、单位成功成本、并发/配额、上下文窗口与工具失败、估计源（探测/trace/先验）、窗口与删失标记、TTL、策略与估计器版本。画像按 audience、tenant 与 role 做字段级 ACL 与最小披露，只返回可调度摘要，不暴露 secret、内部拓扑或逐租户成本/配额；跨租户发现必须经 registry allowlist 与信任根，扩展卡认证读取；估计只使用本租户授权 trace，跨租户聚合需单独 opt-in、脱敏与删除追溯。

**完整子任务契约。** 每个子任务必须包含：目标与验收语句；输入 artifact 的 URI、sha256 与 range；输出 schema 与独立验证器/测试；依赖与可并行边界；风险等级与所需审批；允许的端点集合与最大 token/成本/时长；上下文策略与可回源引用；失败、重试、取消与完成定义。缺任一验收字段不得调度，不能把“模型说完成”当完成。父任务保留一个集成子任务负责合并、冲突解决与最终验收；部分结果只能作为 artifact 草稿或重试输入，不能伪装为完整交付。

**形式化模型（离线规划层）。** 以下为确定性代理或 SAA（样本均值近似）模型：场景来自固定任务族的历史或基准 trace，每个场景包含排队、冷启动、执行、验证/重试、交接、审批与集成时长。d_q 是按时延分布取的保守分位估计（下标 q 是分位水平），success_lcb 是最终经独立验证器验收成功的置信下界，transfer 依赖端点对、工件大小、取回、上下文生成与网络费用，max_cost 用于 reservation 硬上限；期望成本作为报告或预注册第二目标/Pareto，不替代硬预算。

**符号、域与求解口径。** H 是规划时域或截止上界；gate_i 的取值域为 pending、revision_requested、approved、rejected、cancelled/expired，审批等待计入该任务完成时间；q_i 是任务族预注册或合同验收的最低成功率阈值（不来自模型自评），与 d_q 的分位下标 q 不同；e_j/e_i 由相邻任务的 x 选择，端点对 transfer 用 y(j,i,e,f)=x(j,e)·x(i,f) 线性化或用大 M/场景枚举表达；D 是承诺截止期，α 是上尾风险水平，CVaR_α 是超过 VaR 的尾部平均（条件风险价值）。小图在时限与最优性 gap 内用 CP-SAT（约束规划）/MILP（混合整数线性规划）或场景枚举求可行/最优解，不称“近似精确”；大图不保证最优。静态模型只用于离线规划，在线策略按新快照重决策。

场景来自固定任务族的历史或基准 trace：每个场景包含排队、冷启动、执行、验证失败/重试、交接、审批与集成时长；approval gate 的等待计入对应任务，集成与最终验收构成 sink。CP-SAT/MILP 仅在确定性代理或有限场景 SAA 展开上求解，设 timeout 与最优性 gap；未收敛或校准不足时回退 HEFT/列表调度并标注 fallback，在线策略按新快照重决策，不把静态模型当最终执行；q_i 是任务族预注册或合同验收的成功率阈值，不能取自模型自评，gate_i 的等待计入该任务完成时间。

```text
端点 e = (served model 快照, harness digest, 协议 profile, 区域, 沙箱/runtime, 工具集合, Grant 范围)
变量: x(i,e) ∈ {0,1}; start_i, finish_i ∈ [0,H]; gate_i ∈ {pending,revision_requested,approved,rejected,cancelled,expired}
(1) Σe x(i,e)=1；x(i,e)=0 若 e 不满足能力/许可/数据/沙箱/身份硬约束
(2) finish_i ≥ start_i + Σe x(i,e)·d_q(i,e)
(3) start_i ≥ finish_j + transfer_q(j,i,x(j,·),x(i,·)) 对每条前驱边 j→i（端点对用 y 变量线性化/大 M）
(4) Σi Σe x(i,e)·max_cost(i,e) ≤ B - committed - reserved（reservation 上限口径）
(5) x(i,e)=1 ⇒ success_lcb(i,e；含重试与验证器校准假设) ≥ q_i
(6) 高风险动作只有 gate_i=approved 且 payload_hash/policy_version 匹配才可提交
(7) 时间索引容量 capacity_e(t)、lease/fencing、租户/数据/许可策略约束
(8) 若承诺截止期: Pr(finish_sink ≤ D) ≥ 1-α 或 CVaR_α(finish_sink) ≤ D
目标: minimize E[finish_sink]（期望成本作为报告/预注册第二目标的 Pareto；sink=集成与验收节点）
````

**推荐参考方案（候选策略，待验证；不宣称最佳）。** 离线与在线是两层：离线生成带估计与约束的调度计划，在线在固定已授权端点集合内按状态滚动重选。第一步 Task Graph Compiler 把目标编译为契约 DAG，拒绝无法验收的子任务；第二步用硬过滤删去不合规端点，再从能力护照、探测与历史 trace 得到带置信区间的时延、成功率与成本估计；第三步估计校准：分层/层次化处理选择偏差（记录 propensity）、超时与取消的右删失、任务难度混杂、负载/缓存/时段非平稳与同一端点限流耦合，样本不足用保守先验并标 N，保留校准集与漂移检测；第四步关键路径优先，按 score(i,e)=预计时延分位 + 交接成本 + λ·尾部风险 + μ·资源争用 选择端点（各项归一到秒，λ、μ 属策略版本配置），候选必须满足硬过滤、质量下界、预算预占与 lease 可用，平局按较小 p95 或端点 ID，记录 score 输入；校准不足时回退到 HEFT/列表基线或只给离线建议，不用未校准分数做生产硬路由；小图可选精确或有 gap 的求解，大图用关键路径列表调度（HEFT 类思想）加局部交换，不保证全局最优。

**执行、失败恢复与审批。** 每次执行前在身份/资源账本按最大可能成本预占预算，申请并发、工作区、工具 lease 并记录 fencing token 与策略快照；批准之后才提交副作用。每个 attempt 有独立幂等键与 reservation，外部写入前校验单调 fencing token；抢占只在安全点并证明旧持有者停止，模型在途计费仍入预算；checkpoint 只限已验 adapter，restore 可能 lossy/stale 时需重验证或重做。重试按限流、超时、验证失败与不可重试分类，设置退避、最大次数、整体截止与死信；非幂等写使用 outbox、补偿/saga 或单写者，hedging（延迟对冲：在预算与幂等护栏下向多个端点冗余发起同一子任务、取先成功结果）只允许在幂等步骤进行，一个赢家提交并取消失败者；审批 gate 可与准备并行但不超时自动通过，审批等待与 override 进入评测。集成失败有有界重工回路，不能把部分结果当完整交付。

**在线重规划与护栏。** worker 延迟、失败、限流、模型/协议变化、审批结果、缓存失效或关键路径变化触发局部重算；在线重规划只在固定已授权端点集合内改选，不等于策略探索；策略探索默认关闭，只在低风险、可回滚、非受控数据、无不可逆副作用的影子或小流量 canary 中进行，需探索预算、随机化、propensity 日志、kill switch 与回滚基线；高风险、审批、跨租户任务禁用探索。重算设置最小间隔、每任务次数上限、成本熔断与振荡停止条件（由策略配置，不在页面写死数字）；事件日志与 outbox 作为状态真源，公告只做调度可见性。

**许可、数据与派生制品。** 许可证、provider AUP/服务条款、模型权重/API、工具、任务数据集与输出再分发权都进入硬过滤并记录快照；输入与派生 artifact/摘要继承数据分类、驻留与许可；热缓存、沙箱预取与历史 trace 不跨租户或策略边界；未定价或未授权端点不得作为 fallback，trace 用于估计需授权、脱敏与删除支持；端点能力取 Passport、Grant、Lease 与策略交集，工具注解、Agent Card、Skill allowed-tools 都不是授权。

**观测与可回放证据。** 每个调度决定写 RunEvent/Evidence：decision_id、policy/estimator 版本、候选端点与硬过滤原因、选中端点、score 输入、预算 reservation_id、lease/fencing、queue/lease/approval spans、估算与实际时延/成本、重试/抢占/hedging 分支、验证器 digest 与结果、handoff token/引用校验；OTel trace context 跨子任务与交接传播，审计不采样；估计漂移、SLO、预算与审批积压进入告警；证据可由原始事件重放。

**评测、门槛与公开承诺。** 预注册任务族、最小效用、样本量、停止规则、质量非劣边界、成本与尾延迟阈值；基线至少包括单一固定模型×harness、轮询、最快优先、能力匹配贪心与独立实现的 HEFT（异构最早完成时间列表调度启发式）基线；小 DAG 用 CP-SAT（约束规划）或 MILP（混合整数线性规划）精确解或可行下界、大 DAG 用松弛下界量化 optimality gap，比较确定性代理与在线策略同口径。分层覆盖任务族、DAG 规模、负载、冷启动与数据约束；配对样本做 power 与多重比较控制；消融去掉关键路径、交接、审批、估计器或重规划各自影响；两臂使用相同审批、缓存、并发与资源条件；输出任务族/矩阵条件 Pareto 前沿与置信区间，结果不跨任务族或版本外推。

**接受判据与承诺。** 预注册判据至少包含：质量配对 95% 置信区间下界不低于非劣界（沿用表 11 的等价口径或任务族预注册界）、时延改善的配对区间上界显示收益且单位成功成本不高于预注册界（成本下降单独按自身口径承诺）、硬约束越权为零、预算准入违规为零且 reservation 与账本一致（承认在途停止延迟会少量超支并单独计量，不宣称字面原子上限）、有副作用步骤重复提交为零、每条决策证据字段完整率 100%、固定模型/harness/协议指纹与失效期；样本不足、oracle 或下界未算、消融未做不作结论。只有调度专项门通过且客户任务族重复测得满足判据，才能对外描述“缩短交付时间”，公开承诺绑定受测矩阵与失效期。调度策略为确定性策略，在线重规划按策略版本运行，不做在线策略学习；生产调度关闭探索，研究性探索只可在独立影子环境按预注册进行且不进入本阶段产品承诺，外部市场式匹配不在本阶段。

**版本与模块映射。** 设计阶段包含 EndpointResourceProfile 字段、子任务契约、ScheduleDecision/PlanEvidence 日志与离线回放基线；资源账本、审批与 ContextPack 就绪并通过门后，V1 才启用调度策略与在线重规划，V2 再评估跨组织/联邦资源与市场式匹配（与表 8、表 9 和第 5 章一致，均为规划 N）；V2 的自适应/学习型路由只在预注册评测支持时开启，跨组织/联邦资源与市场式匹配另属条件项。调度策略是既有 Orchestrate/Govern 模块内的版本化策略层，运行在 Temporal/数据库持久执行之上，输入来自 Registry、Conformance、Router、账本与 ApprovalEvent，上下文用 ContextPack，工具用 MCP 一致性矩阵，证据进 Observe/Evaluate；不新增独立调度器产品或画布。对接产品只走有证据的 API/adapter：Orca 先按 CLI/MCP/本地插件能力评估，不假设公开 REST 或远程编排；T3、Multica、Paperclip 按各自公开 API/adapter 映射任务、审批与事件；验收挂在第 4.9 节与表 10 至表 12 的 G2/G3/G4/G5。

**2026-12-16 模块级验证（非多级调度实现）。** 为第 4.8 节集成选型，对公开候选模块做了隔离验证：Temporal、Hatchet、Conductor 的本地 workflow/重试/恢复路径；LangGraph、Microsoft Agent Framework、Google ADK、CrewAI、OpenAI Agents SDK 的 checkpoint/多 agent/审批路径；DSH、OpenHands Software Agent SDK、SWE-agent、Hive 与 Omnigent 的安装/构建/最小运行；以及 Microsoft Agent Governance Toolkit、OpenTelemetry、Langfuse SDK、Inspect AI、SWE-bench 的治理/观测/评测路径。验证的是模块级最小/深度路径：AGT 对未知策略名的部分动作存在 fail-open、Hatchet CLI 自定义端口自检异常、LoopForge 部分测试和 Docker 镜像受限、SWE-bench 真实镜像需预加载等已知问题；未接真实模型，也未完成多级 AIHub 控制面串联、配对交付时延 A/B 或预算/lease/审批故障注入。因此这些结果仅用于选型，本节仍为设计 N（未实现、未测量）；完整验证摘要与集成方案保留在 AIHub 工程仓的公开文档中。

### 4.9 风险、验证与交付边界

**必避反模式。** 把协议注解、Agent Card、Skill allowed-tools 或 told 规则当授权；把摘要当唯一真源；把 SSE、WebSocket、MCP subscriptions 或 AG-UI 当存储；把后置记录当预算硬停；把 heartbeat 或状态变更当锁与停止；把默认 Full access、local trusted、自动应答或自动提升输出当作 AIHub 默认；把 org chart 当 IAM；把调试日志当合规审计；把永久日志当有防篡改；把外部 Skill、工具结果、网页与摘要直接当指令；把许可名称、开放可访问或第三方材料状态当授权结论；把本章蓝图扩成第三平面或公司 OS。

**验证内容（按公开质量门分类，阈值先用自身任务集建基线）。**

- 发布与来源：许可元数据、schema 与版本、来源固定、公开链接、secret 扫描、制品归属声明和对外页面来源/版本元数据一致；归入 G1 与 G6。
- 协议一致性：Modern、Legacy 与 Dual-era 夹具；端点、必填头与 body 一致、Origin、错误码、discover、resultType、MRTR、Tasks、缓存隔离、订阅重同步；OAuth 资源元数据、PKCE/S256、issuer、resource、CIMD、凭据隔离与 token passthrough 零命中；归入 G3。
- 身份与资源：跨租户、scope 收窄、重放、audience、issuer、密钥不进入 prompt/env/argv/临时文件/快照、子进程与暖池继承、lease fencing、预算竞态/崩溃回收/离场零残留；资源画像字段 ACL、最小披露、跨租户信任根与越权披露负测；归入 G5 与 G4。
- 上下文与技能：引用可打开、kept/dropped 保留率、rehydrate、截断三态、预算/冲突记录、缓存失效矩阵、注入红队、工具选择 precision/recall、额外轮次与 token；Skill 字段与目录匹配、必填/限额/字符集、validator 与规范快照固定、签名与来源优先级、路径/符号链接逃逸、脚本沙箱/网络/输出、触发 precision 与 recall；机器断言与任务族统计分开，归入 G2、G1、G3 与 G5。
- 消息与治理：幂等、seq、replay、catch-up、断线重同步、背压、公告 ACL/内容隔离/去重、审批 payload/版本/到期/SLA/重放、停止可见、权限差异与到期、审计 hash chain、导出留痕与离场级联；归入 G4、G3、G5 与 G7。
- 调度专项：契约字段缺失必须拒绝调度；策略与估计器指纹可重放；估计分布校准/覆盖率与偏差、删失与漂移；相对基线（含独立 HEFT、oracle/下界）的 makespan、质量非劣、单位成功成本、关键路径/排队/冷启动/审批等待/交接 token/重试与抢占损失配对置信区间；lease/fencing、预算并发、崩溃恢复、旧 token 必败；有副作用步骤的幂等与重复提交否定测试；审批 payload/到期/重放；无探索、无自动回退；失败首轮证据保留；归入 G2、G3、G4 与 G5。

**证据要求。** 所有门都要原始测试记录、固定环境 digest、命令与时间、阴性反证和签名；不能用返回码为零、进程存在、自报通过或调试日志代替验收；失败首轮证据保留，修正判据后复验；例外必须写 owner、范围、到期、补偿控制与回滚点。四家控制面产品没有做端到端安装、独立性能或安全实测，产品版本、价格与许可会漂移，外部网页引用前需重取；Agent Skills 无版本号且规范快照未正式 tag，ACP v2 为 Preview，OTel GenAI 为 Development，OAuth 2.1 与 WIMSE 仍是草案，这些状态应在实现与销售承诺中标为未核验或条件性。

**交付边界。** MVP 交付 Passport/Manifest schema 与 validator、基础协议一致性、单任务族私有评测、基础事件与证据导出，以及 EndpointResourceProfile 字段、子任务契约、ScheduleDecision/PlanEvidence 日志和离线回放基线；基础任务图与持久执行归 V1，身份服务、委托撤销、SSO、SCIM、RBAC/ABAC、审批、持久上下文、Skill loader 与资源账本就绪后，调度策略与在线重规划进入 V1 候选且必须先过调度专项门，V2 再评估跨组织/联邦资源、公告持久 inbox、技能市场等条件项。AIHub 不替代 IDE、工作区、协作板、公司管理 UI、调度器产品或通用 MCP 代理；只在既有 Orchestrate/Govern 内交付任务图调度策略，不交付 GPU/K8s 集群调度器。不承诺跨 harness 无缝状态迁移；可复用 schema 与代码的对外发布以各自许可原文和法务确认为准。

## 5 产品矩阵、版本路线与质量门

### 5.1 产品组合

**单楔子与可证伪目标。** MVP 只验证一个可证伪命题：在受监管企业的私有化场景中，经过能力护照与协议一致性测试的组合评测，能否比客户现有单一模型或单一 harness 基线以可接受成本提高每成功任务质量，并形成可复用证据。预注册任务族、基线、预算、样本量与停止规则；若 3 至 5 家设计伙伴中不足 2 家达到预设质量或成本阈值，回到问题定义而不扩大路线。MVP 只交付能力护照、协议一致性、单任务族私有评测与证据导出；模型网关、沙箱、观测采用 adopt 或 partner，不交付 GPU 集群调度器或推理内核；基础任务图与持久执行归 V1；资源禀赋调度在身份账本、审批与 ContextPack 就绪并通过专项门后进入 V1 候选；多 runtime、气隙、多区域、自适应路由、OEM 与基金会治理后置到 V2 或 2029，不进入 MVP 承诺；MVP 另交付资源画像字段、子任务契约、ScheduleDecision/PlanEvidence 与离线回放基线（设计 N，不含在线调度）。

AIHub 产品按“注册、验证、评测、路由、编排、执行、观测、治理、主权交付”组织，而不是按模型或 harness 组织。**AIHub Core** 采用 Apache-2.0 开源，包含统一 schema、SDK/CLI、适配器接口、基础注册表、兼容性测试、单团队部署与基础 OTel 导出；它是采用入口与社区飞轮。**Registry** 提供能力护照、模型与 harness 目录、许可与版本生命周期管理。**Conformance** 提供模型、协议、harness 与工具的一致性验证报告。**Evaluate** 提供私有评测集、评分器校准、回归门禁与统计报告。**Router** 提供多协议模型入口、预算、限流、钉选评测模式、成本归因与策略路由。**Orchestrate** 提供任务图、持久执行、人工审批与检查点；状态导出/恢复仅限已验适配器并标注不互操作部分。**Sandbox** 提供多 runtime 隔离、egress 策略、密钥代理与签名审计。**Observe** 提供 canonical trace、证据仓库、SIEM 导出与回放。**Govern** 提供 SSO、SCIM、RBAC/ABAC、策略、配额、数据驻留、许可与合规证据。**Sovereign** 提供气隙安装、离线升级、国产硬件与本地认证适配、长期支持。**Cloud** 是托管形态，**OEM** 是嵌入与白标授权。

### 表 8：产品与版本能力矩阵（口径：产品规划，2026-12-04 设定、2026-12-05 补充资源调度与策略路由行；“受限”表示需要商业版或满足条件；性能与认证目标不是承诺；设计稿项标 N）

| 能力 | Core 社区版 | Team | Enterprise | Sovereign | OEM | 首次交付 |
| --- | --- | --- | --- | --- | --- | --- |
| 能力护照 schema 与注册表 | 有，单团队本地 | 有，托管 | 有，多租户与私有化 | 有，离线目录 | 有，可嵌入 | MVP |
| 模型目录连接器 | 有，HF、ModelScope、常见 provider | 有 | 有，私有目录与审批 | 有，离线镜像 | 有 | MVP 至 V1 |
| harness 适配器 SDK | 有 | 有 | 有，版本矩阵与 LTS | 有 | 有 | MVP 至 V1 |
| 协议一致性测试 | 基础 MVP 用例 | 完整 | 完整加自定义用例 | 完整离线 | 受限 | MVP 基础，V1 完整 |
| 模型网关与预算 | 基础，BYOK | 有，团队配额 | 有，RBAC、审计、区域策略 | 有，离线网关 | 有 | MVP 至 V1 |
| 策略路由与钉选回放 | 基础钉选评测 | 有，策略版本与预算 | 有，审批、RBAC 与证据回放 | 有，离线策略包 | 按宿主适配 | V1（版本化、可回放） |
| 钉选评测模式 | 有 | 有 | 有，强制策略 | 有 | 有 | MVP |
| 私有评测集与回归 | 基础 | 有 | 有，审批与证据签名 | 有 | 受限 | MVP 至 V1 |
| 任务图与持久执行 | 单节点基础 | 有，托管 | 有，高可用与多区域 | 有，离线 | 有 | V1 |
| 资源禀赋感知调度（画像/契约/关键路径/在线重规划） | 画像字段、子任务契约、离线回放（设计 N） | 基础关键路径确定性调度（条件） | 在线重规划（确定性策略）、预算/lease 与证据导出 | 离线端点匹配 | 按宿主适配 | MVP 契约与离线回放，V1 确定调度与在线重规划（依赖身份账本、审批、ContextPack 并过专项门），V2 自适应/学习型策略只在预注册评测支持时开启，另含联邦条件项（设计 N） |
| 人工审批与 HITL | 基础 | 有 | 有，策略与双人复核 | 有 | 受限 | V1 |
| 沙箱多 runtime | 容器与 gVisor | 托管 microVM | 有，microVM、gVisor、Kata、TEE 选项 | 有，本地硬件与气隙 | 适配 | MVP 至 V2 |
| 密钥代理与配额 | 基础密钥代理与短时凭证（凭据不进入 env、argv、临时文件、快照与 guest） | 有 | 有，KMS、轮换、租户配额 | 有，国密与本地 KMS 适配 | 有 | V1 |
| 审计与不可篡改存储 | 本地日志 | 有，托管导出 | 有，WORM、SIEM、审计保留 | 有，本地存储 | 受限 | V1 |
| OTel 与证据导出 | 有 | 有 | 有，签名报告 | 有，离线导出 | 受限 | MVP |
| SSO、SCIM、RBAC、ABAC | 无 | SSO 基础 | 有 | 有 | 按宿主集成 | V1 |
| 数据驻留与多区域 | 无 | 单区域选项 | 有多区域策略 | 有，本地与主权云 | 按宿主 | V1 至 V2 |
| 许可、SBOM 与供应链门禁 | 基础扫描 | 有 | 有，策略与例外审批 | 有，离线漏洞库 | 受限 | MVP 至 V1 |
| OSCAL 与合规证据包 | 无 | 无 | 有，SOC 2 与 ISO 控制映射，非证书 | 有，FedRAMP 20x、CMMC、等保控制映射与测评证据，非授权本身 | 受限 | V2 |
| 气隙与离线升级 | 无 | 无 | 受限 | 有 | 按宿主 | V2 |
| 多租户计费与用量 | 无 | 有 | 有，合同与分摊 | 有 | 有 | V1 |
| OEM 白标与嵌入 | 无 | 无 | 受限 | 受限 | 有 | V2 |
| SLA 与长期支持 | 社区 | 标准 | 企业 SLA | 主权 SLA | 合同 | V1 起 |

### 5.2 MVP、V1、V2 路线

**MVP 目标（2027-Q1 至 2027-Q2）** 是证明“同一任务在受测模型与 harness 组合上可复现比较，并能驱动一个治理门”。范围控制在一个可审计闭环：能力护照 schema、三个模型接入族、三个 harness 适配器、九个基础组合并扩展至二十个可选组合、一个任务族私有评测集、基础 OTel trace、单租户或客户 VPC 部署、采用合作沙箱与基础审计；预注册停止规则见 5.1。

**V1 目标（2027-Q3 至 2027-Q4）** 是达到可采购的企业治理版本：多租户或私有化、SSO/SCIM、RBAC/ABAC、审计导出、密钥代理、持久任务、人工审批、策略路由（版本化钉选与回放）、至少八个经复测的 harness 适配器、采用单一合作沙箱与 SOC 2 Type I 准备（多 runtime 后置到 V2）。V1 的销售对象是受监管企业为主，2028 起在授权与伙伴前置后服务非涉密政府试点；验收包含故障注入、权限绕过测试与第三方渗透测试；气隙只做离线部署预研，不作为 V1 验收。

**V1 调度条件（规划 N）。** 资源画像、子任务契约、离线回放与证据日志先作为 MVP 设计交付；身份账本、审批与 ContextPack 通过质量门后，调度策略与在线重规划才进入 V1 候选，先在同一任务族做配对质量非劣、makespan、单位成功成本与重复副作用验证，未达标不得作为销售承诺。

**V2 目标（2028-Q1 至 2028-Q4）** 是形成授权证据回归与主权交付：V2 开发期与 V1.5 在 2028-Q1-Q2 并行，2028-Q2 为候选、Q4 GA；自适应路由只在预注册评测支持时开启，授权与脱敏数据集的回归闭环、OSCAL 证据包、FedRAMP 20x 与 CMMC 合规准备（不承诺获授权）、ISO 27001 与 ISO 42001、国产硬件与等保/密评适配、OEM 嵌入（须授权）、验证生态；不承诺跨 harness 状态迁移，状态导出与恢复只在已验适配器内提供并标注不互操作部分。

### 表 9：MVP 至 V2 里程碑与验收（口径：规划时间表，2026-12-04 设定；2026-12-05 补充调度与策略路由阶段；日期相对 2027-01 启动）

| 阶段 | 时间 | 主要交付 | 验收口径 | 商业化动作 |
| --- | --- | --- | --- | --- |
| 设计合作 | 2027-Q1 至 2027-Q2 | 3 至 5 家付费设计伙伴与 2 至 3 家探索性伙伴、威胁模型、数据分类、任务集 v0 | 2027-Q2 前 3 至 5 家付费试点 LOI，完成 DPIA、安全问卷与出口/隐私前置 | 付费或低价试点；不把探索伙伴计入基准收入 |
| MVP | 2027-01 至 2027-06 | Core 开源、Registry、Conformance 基础、Evaluate 单任务族、证据导出、资源画像字段/子任务契约/调度离线回放；网关与沙箱采用合作 | 3 模型族、3 harness、9 个基础组合扩展至 20、1 任务族、可复现报告、调度回放基线、穿透测试无严重缺陷 | 3 至 5 个付费试点、预注册停止规则 |
| V1 | 2027-07 至 2027-12 | Enterprise、持久任务、Govern 基础、审计与配额、单一合作沙箱、策略路由（版本化回放）；满足条件后的调度策略与在线重规划 | 8 个经复测 harness、SSO/RBAC、故障注入、SOC 2 Type I 审计完成并取得报告、策略路由回放、调度配对验证质量不降且无重复副作用并按表 10/11 调度专项门 | 10 家 toB 基准客户，进入采购清单 |
| V1.5 | 2028-01 至 2028-06 | 多区域、计费、证据导出、连接器市场 | 多租户隔离测试、计费对账、SLO 连续 90 天达标 | 渠道与云市场试点 |
| V2 | 2028-01 至 2028-12 | 自适应路由、数据飞轮、OSCAL、ISO、主权版、OEM；与 V1.5 在 Q1-Q2 并行，Q2 候选、Q4 GA | 回归门自动化、认证审计通过、气隙现场验收、OEM 集成测试 | 主权合同与 OEM 合同 |
| 规模化 | 2029 至 2031 | 行业任务包、国产化矩阵、FedRAMP 20x 与等保测评路径、区域交付 | 年度审计、评估与授权结果、客户续约率、单位经济达标 | 渠道规模化与区域扩张 |

### 5.3 质量门

AIHub 用三类质量门把“可发布”从主观判断变成证据：发布门控制版本是否可进入生产；评测门控制模型×harness 结论是否可信；安全与供应链门控制制品与代码是否可运行。任何门失败默认阻断，例外必须记录 owner、范围、到期日、补偿控制与回滚点；例外每周复核，到期自动失效。

### 表 10：版本发布质量门（口径：内部发布标准，2026-12-04 设定、2026-12-05 补充调度验收；阻断项不可用豁免绕过）

| 门 | 时点 | 准入条件 | 必须证据 | 阻断规则 | 责任角色 |
| --- | --- | --- | --- | --- | --- |
| G0 范围与设计 | 需求冻结前 | 问题陈述、边界、数据流、滥用场景、成功指标 | 设计评审记录、威胁模型、DPIA 初稿 | 未完成数据分类或权限模型不得开发 | 产品负责人与安全负责人 |
| G1 代码质量 | 合并前 | 单元测试、集成测试、静态分析、代码评审 | 测试报告、覆盖率趋势、SAST 结果 | 关键路径测试失败、严重静态缺陷阻断 | 工程负责人 |
| G2 评测可信 | 发布候选 | 钉选配置、固定数据、评分器版本、重复运行、调度离线回放与配对基线 | 评测报告、置信区间、失败分类、成本、调度决策日志与回放 | 评测模式出现回退、served model 不符、调度质量回退或未达预注册非劣界阻断 | 评测负责人 |
| G3 兼容性 | 发布候选 | 模型、协议、harness、工具矩阵通过 | 一致性矩阵报告、版本指纹 | 核心协议或前五 harness 回归失败阻断 | 适配器负责人 |
| G4 韧性与性能 | 发布候选 | 故障注入、恢复、限流、容量测试、调度 lease/fencing、预算并发、审批等待与有副作用步骤幂等 | 恢复时间、错误率、成本曲线、makespan/关键路径时间分解、重复副作用与审批重放负测 | 恢复失败、租户越界、预算失控、重复副作用、旧 token 写入或调度越权阻断 | SRE 负责人 |
| G5 安全与供应链 | 发布前 | 威胁测试、SBOM、签名、漏洞处置 | 渗透报告、SBOM、签名验证、漏洞清单 | 严重漏洞、未签名制品、密钥泄漏阻断 | 安全与合规负责人 |
| G6 合规与许可 | 发布前 | 模型与数据五层权利结论；provider 转售、嵌入、白标与统一账单书面授权（如适用）；开源与依赖许可清单；数据区域与 DPA、BAA；出口分类与制裁筛查；目标市场适用义务（EU 角色与 Article 50、GPAI 文档；中国安全评估、算法备案、内容标识、PIPL、数据出境、商用密码、ICP；FedRAMP、CMMC、等保状态） | 权利与授权文件、许可报告与 SBOM、DPA 与传输机制、出口与筛查记录、市场准入清单、表 35 法域矩阵 | 禁止许可、未授权转售或白标、受控数据越界、上市义务未完成、未审批例外阻断 | 法务与合规负责人 |
| G7 现场就绪 | GA 前 | 文档、升级、回滚、支持、状态页 | 安装与回滚演练、支持演练 | 无法离线安装或无法回滚阻断 | 客户成功与交付负责人 |

### 表 11：评测与可复现性质量门（口径：内部统计门槛，样本与阈值随任务族配置；数字为目标值，不是外部认证）

| 维度 | 门槛 | 测量方法 | 证据与保留 | 触发动作 |
| --- | --- | --- | --- | --- |
| 配置钉选 | served model、provider 端点与版本串、harness 指纹匹配率 100%；闭源 API 无权重哈希时以 provider 版本与条款为证据 | 关闭 fallback、自动路由与共享缓存，记录实际模型与版本 | 运行清单、网关账本、trace | 任一不匹配判失败并重跑 |
| 黄金集覆盖 | 每任务族经 power 分析，至少 200 条冻结样本；以配对置信区间判定 | 分层抽样、版本化数据、内容哈希 | 数据集卡、哈希、拆分记录、power 计算 | 覆盖不足不得发布结论 |
| 重复性 | 同配置重复运行报告方差与置信区间，满足预注册容差 | 固定种子、镜像、协议与参数重复 | 原始结果、方差与区间 | 超容差先查 harness 与环境 |
| 回归阈值 | 配对 95% 置信区间下界低于 -2 个百分点或超出预注册等价界阻断 | 相对当前生产基线、配对比较 | 置信区间与失败样本 | 阻断发布或降级为实验 |
| 成本阈值 | 单任务成本上升超过 15% 需审批 | 网关 token 账本加沙箱秒加工具费用 | 成本明细与口径 | 超过预算自动切回基线 |
| 延迟阈值 | p95 延迟上升超过 20% 阻断 | 端到端与首 token 分开统计 | 直方图与原始 trace | 调查网关或沙箱瓶颈 |
| 调度与交付时延 | 相对基线质量非劣边界、makespan、单位成功成本、单位成功任务的端到端延迟（分母为验收通过任务数）与尾部分位数预注册；调度效率与质量结论不得靠未校准点估计 | 配对回放与对照实验，报告 oracle/下界或 optimality gap、消融与置信区间；同审批/缓存/并发条件 | 决策日志、原始 trace、失败与首轮记录、策略/估计器版本 | 质量下降、重复副作用、预算越界或未达预注册界阻断并回退基线 |
| 评分器校准 | 加权 κ 达到 0.8 或采用预注册仲裁与人工复核规则 | 双盲抽检至少 10% 样本，计算加权一致性 | judge 版本、提示、抽检记录 | 不一致则校准或换评分器 |
| 安全评测 | 严重安全事件为零容忍 | 工具投毒、提示注入、越权、数据外泄用例集 | 攻击用例、trace、处置记录 | 任一严重事件阻断 |
| 可复现材料 | 复现包可在独立环境重跑 | 容器 digest、配置、数据版本与命令 | 签名复现包 | 无法复现则撤回结论 |

### 表 12：安全与供应链质量门（口径：内部发布门槛与目标，2026-12-04 设定；认证结论以外部机构为准）

| 控制域 | 最低门槛 | 验证方式 | 证据 | 例外与到期 |
| --- | --- | --- | --- | --- |
| 威胁建模 | 新架构或新数据流必须更新威胁模型 | 设计评审与滥用场景清单 | 威胁模型版本记录 | 例外不超过 30 天 |
| 代码安全 | 严重与高危静态缺陷清零；密钥扫描零命中 | SAST、SCA、secret scan | 扫描报告与修复记录 | 仅允许有补偿控制的中危例外 |
| 漏洞响应 | 已知被利用漏洞 7 天内修复，严重漏洞 30 天内，高危 90 天内 | 漏洞台账与 SLA 统计 | 漏洞与修复证据、VEX | 例外需安全负责人批准并设到期 |
| SBOM 与许可 | 每个制品提供 SPDX 与 CycloneDX；禁止许可零命中 | 生成、比对与策略评估 | SBOM、许可报告、归属文件 | 禁止许可不得例外 |
| 模型与数据权利 | 每个模型 revision 有五层权利结论；默认不镜像权重，离线与 OEM 需授权 | 许可审核、来源白名单、哈希与 ML-BOM 验证 | 许可文本、AUP、审批记录、ML-BOM | 禁止未授权镜像、再分发或商业托管；例外需法务批准 |
| 制品签名 | 镜像、模型与包使用签名，验证失败拒绝运行；签名只证明来源与完整性，不证明无害或不侵权 | Sigstore 或 Notation 验证；恶意文件与沙箱逃逸测试 | 签名与透明日志记录；扫描与红队报告 | 离线环境使用本地信任根；未签名制品不得运行 |
| 沙箱隔离 | 不可信代码默认 microVM 或 gVisor/Kata；容器不作为租户边界 | 逃逸测试、默认策略检查 | 测试报告与策略快照 | 低风险插件可使用 Wasm 隔离 |
| 密钥隔离 | 真实凭据经代理或短时凭证，不进入 guest、env、argv、临时文件、快照、日志与子进程/暖池继承；默认拒绝出网 | 密钥代理、环境/argv/临时文件/内存可见性扫描、继承与快照负测 | 事件日志、扫描结果与测试报告 | 无例外 |
| 审计完整性 | 生命周期、执行、文件、网络、密钥使用可追溯 | 事件覆盖测试、篡改检测 | 签名审计与 SIEM 记录 | 无审计不得进入生产 |
| 数据保护 | 静态与传输加密、租户隔离、删除与导出演练；DPA、SCC、DPF、BAA（如适用）按客户与法域 | 加密配置、隔离与删除测试、传输机制核对 | 密钥管理记录、DPIA、演练报告 | 区域限制例外需客户书面同意 |
| 供应链来源 | 构建达到 SLSA 目标等级并保留 provenance | 构建平台验证与抽检 | provenance 与构建日志 | V1 达到 SLSA Build 2，V2 争取 Build 3 |
| 外部验证 | 每年至少一次渗透测试，重大架构变更后加测 | 第三方测试与复测 | 报告与整改闭环 | 未关闭严重问题不得 GA |
