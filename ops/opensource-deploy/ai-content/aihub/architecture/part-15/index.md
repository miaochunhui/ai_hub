---
title: AIHub 详细：参考架构与产品 · 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一词汇表；标准对齐列
lead: 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一
description: 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 7（续）**

| 对象或契约 | 最小字段或语义 | 声明、观测与证据 | 约束、刷新与失败处理 | 标准或来源（证据） |
| --- | --- | --- | --- | --- |
| Passport 制品与商业 | provider、模型 revision、权重哈希、格式与量化；标价、单位、缓存折扣、区域差异、更新时间；来源渠道、访问时间、HTTP 状态与正文摘要/hash、固定 ref；代码、权重、数据、API 与 AUP 许可分层 | 仓库 API、制品哈希、官方价格页、条款原文与账单回读；每次抓取记录时间、状态与正文语义 | 发布时与每周；价格每日快照；soft-404 或空壳不当来源，固定 ref 变化触发复核；闭源 API 权重字段标不适用；许可分层不得合并成布尔值 | 官方许可与价格页（B）；哈希与解析（A/B，见表 5） |
| Passport 协议、环境与安全 | 协议版本、传输、profile、扩展、认证、错误语义；镜像 digest、运行时、网络策略、资源配额；SBOM、签名、漏洞与红队结果 | 规范夹具与连接探测；沙箱编排系统；扫描器、SBOM、签名与测试记录 | 每次连接与版本变更；每次任务；持续扫描；未签名或禁止许可制品不得进入运行；例外有 owner、范围、到期与回滚点 | 公开规范（A/B，见表 6）；供应链标准（B） |
| Passport 评测、合规与成本 | 任务集版本、样本量、指标、置信区间、judge 版本；数据区域、评估范围、出口分类、保留期；token 成本、延迟分布、沙箱秒、缓存命中 | 评测运行记录、法务评估、外部审计或测评报告、区域配置、网关账本与 trace | 每次评测、变更时与季度；结论带失效期；模型或价格变化触发复测；未覆盖组合只作探索 | AIHub 设计（N）；认证结论以外部机构为准 |
| Passport 生命周期与代理扩展 | 发布、弃用、维护状态、替代建议；可选 principal、owner、sponsor、tenant、role mandate、harness 与 model 绑定、delegation parent、Skill 引用、预算 scope | 上游公告与仓库元数据；身份由 IdP 或注册表签发；签名卡可选 | 每日检查生命周期；agent 变更模型或工具时卡失效并重验；卡只作声明，不授予权限；删除或停用触发撤销级联 | AIHub 设计（N）；[WIMSE 草案列表](https://datatracker.ietf.org/wg/wimse/documents/) 仍是 IETF 草案，只作方向（A 状态） |
| AgentIdentityCard | 稳定 `agent_id`、principal 与 owner、sponsor、tenant、role 与 mandate、harness 与 model 绑定、协议端点、公钥与签名、能力声明、生命周期 | 一个逻辑 agent 一个稳定标识；实例用短时凭证绑定同一 ID，或显式声明为独立 workload 并记录 parent；卡签名可选，签则校验规范化与 JWS | 卡过期、撤销或上下文变化即失效；不得从名称、进程存在或心跳推断权限；A2A Card 不是 token 或 lease | AIHub 设计（N）；MCP 授权与 A2A 发现（A/B，见表 6） |
| CapabilityGrant | subject、resource、actions、scope、约束、policy_version、issuer、approval_ref、expires_at | 由策略与人工审批派生；记录策略版本与审批引用；每工具、模型、网络、文件与数据分别授权 | 默认拒绝、拒绝优先、到期、委托只收窄；越权或重放拒绝；主体退出时撤销全部 Grant；缺失能力只写未发现公开证据 | AIHub 设计（N）；OAuth scope 与资源语义（A，[RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)、[RFC 9728](https://www.rfc-editor.org/rfc/rfc9728.html)） |
