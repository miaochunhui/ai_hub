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
| ApprovalEvent | approval_id、run_id、target、payload_hash、policy_version、initiator、approver、outcome 或 status、reason、decision_at、expires_at、SLA、idempotency_key | 审批与具体 payload 绑定；状态含 pending、revision_requested、approved、rejected、cancelled；决策写审计 | initiator 与 approver 不同且不在同一委托链；agent 不可自批；越权、重放、过期拒绝；支持双人复核；SLA 升级不自动通过；停止与取消可验证 | AIHub 设计（N）；Paperclip 审批文档（B，[审批](https://docs.paperclip.ing/guides/day-to-day/approvals/)） |
| 委托与令牌链 | issuer、subject、actor、scope 交集、audience、resource、expiry、jti、签发方式 | 采用 Token Exchange 语义；每次调用绑定 audience 与资源；记录委托深度与 parent | 只收窄、短期、可撤销；禁止 token passthrough 与跨 issuer 复用；重放与 audience 校验失败即拒绝 | RFC 8693、RFC 8707、RFC 9728（A）；MCP 授权 profile（A） |
| RunEvent 与 outbox | event_id、tenant、run、actor、seq、type、payload_hash、policy_snapshot、timestamp、causation 与 correlation | 事件只追加；每流单调 seq；与投影、命令收据、outbox 在同一事务提交；accepted、committed、completed 分开 | 至少一次投递加消费幂等；快照与 replay 游标补齐缺口；有限窗口必须配快照；审计不采样；取消传播到后代 | AIHub 设计（N）；T3 事件溯源架构（A，固定提交，见表 5） |
| Message 与 HandoffEnvelope | message_id、run 与 task、from 与 to、kind、summary 可选、summary_status、summary_lossy、artifact_refs（URI、sha256、媒体类型、range）、context_pack_id、idempotency_key、policy_snapshot、provenance 与 trust、expires_at | 消息不承载关键结果，只引用不可变工件；摘要是派生数据；正文只放必要说明；外部内容不可信 | 幂等键与会话及参与方作用域绑定；单写者用 lease 与 fencing；摘要不能作历史真相；禁止隐藏指令；缺失引用则失败 | AIHub 设计（N）；T3 handoff 预算与可读历史（B，[文档](https://t3.codes/docs/portable-handoffs.md)） |
