---
title: AIHub 详细：参考架构与产品 · 4 参考技术架构
lead: 4 参考技术架构
description: 4 参考技术架构
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

## 4 参考技术架构

**口径与证据等级。** 本章把公开事实与 AIHub 设计分开写：A 表示官方规范、固定提交源码或官方原文；B 表示官方文档或产品自述（未独立实测）；C 表示可靠二手或明确转述；N 表示本轮未发现公开证据、未核验或 AIHub 设计推断。资料检索与核验截至 2026-12-05；产品版本、价格和页面会漂移，复用前应按官方 tag、commit 与日期重取。四家控制面产品尚未做端到端安装、独立性能或安全测试；没有一手测量的性能、失败率和用户数不作结论。“未发现公开证据”只表示本轮未检索到，不等于能力不存在。工具描述、网页、Skill、摘要与模型输出一律按不可信输入处理。

### 4.1 控制面与数据面

AIHub 采用“控制面集中决策、数据面就近执行”的两层架构，不新增第三平面。控制面负责身份与租户、能力护照与清单、任务图与事件、策略与审批、评测、预算账本、计费与证据；数据面负责模型请求转发、协议翻译、harness 进程、沙箱执行、工具调用、上下文装配、trace 采集与制品分发。控制面故障不能阻断已授权的短任务，数据面故障不能绕过策略；两者通过签名策略包与短期凭证通信，避免长期密钥扩散。参考部署仍支持 SaaS 多租户、客户 VPC 内的 BYOC（客户云账户数据面）、本地数据中心、气隙主权环境与 OEM 嵌入，所有形态共享同一控制 API 与证据格式。

**术语约定。** 能力护照（Passport）是模型、harness、协议、环境、评测、许可与生命周期的机器可读记录，Manifest 是与之合并的清单描述；CapabilityGrant / ResourceLease / BudgetLedger / ApprovalEvent 分别是能力授权、带期限与代际令牌的资源租约、预算预占账本和审批事件；fencing token 是租约代际编号，用于拒绝过期持有者继续写入；outbox 是与状态同事务提交、提交后再投递的事件表；投影是由事件日志重建的可查询视图；BYOC 指数据面部署在客户云账户内，BYOK 指客户自持密钥并与 provider 直签；TTL 指有效期；DAG 指有向无环依赖图；EE 指企业版目录；SPI 指服务提供接口；HITL 指人工介入与审批。

**术语约定二（运维与产品对象）。** worktree 是同一仓库的独立 Git 工作树（可并行但不等于安全沙箱）；provenance 是来源链；daemon 是本机常驻进程；quarantine 是隔离区；CAS 是比较并交换；handoff 是带上下文与验收边界的交接；egress 是出站网络；Dispatch 是 Orca 的生命周期派发对象；companion 是配套移动或第二客户端；checkout 是任务签出；provider 是产品接入的模型或编码智能体实现。

**术语约定三（协议与调度）。** MCP 是模型连接工具与数据的协议；A2A 是智能体间发现与委派协议；ACP 是编辑器与编码智能体交互协议；AG-UI 是智能体到前端的事件流协议；MRTR 是多轮请求/输入重试模型；PRM 是受保护资源元数据；PKCE 是授权码换取令牌的防拦截校验；CIMD 与 DCR 分别是客户端 ID 元数据文档与动态客户端注册；DPoP 是把令牌绑定到客户端密钥的发送方约束令牌；makespan 是从首个可执行子任务启动到集成验收完成的端到端时长；HEFT 是异构最早完成时间的列表调度启发式。

**增量原则。** 竞品机制不重排模块、不新增第三平面或公司 OS，而是作为既有模块的版本化契约与垂直切片：Passport/Manifest v1 落在 Registry 与 Conformance；Grant、Lease、BudgetLedger、ApprovalEvent 落在 Router 与 Govern；RunEvent、Message、HandoffEnvelope 落在 Orchestrate 与证据层；ContextPack、Skill artifact 落在上下文证据层、Registry 与 Conformance；MCP、A2A、ACP、AG-UI 适配落在 harness adapter 与 Conformance。
