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
| ResourceLease | holder、resource、mode、quota、fencing_token、TTL、是否可抢占 | 服务端准入、续租与撤销；心跳不是锁；副作用提交前校验 fencing token | 崩溃或超时回收；过期持有者不得写；跨租户资源硬隔离；抢占要可证明停止 | AIHub 设计（N） |
| BudgetLedger | scope（company、agent、project、run）、币种或 token 与时间、cap、committed、reserved、usage_event、pricing provenance | 单事务准入 `available = cap - committed - reserved`；reservation 按最大可能成本封顶；usage 至少一次去重并与 provider 账单对账 | 超时、崩溃与取消回收 reservation；未定价策略显式白名单加人工审批；硬停阻止新增并请求停止在途，不宣称字面原子 cap；故障失败关闭 | AIHub 设计（N）；Paperclip 预算文档自述（B，[成本](https://docs.paperclip.ing/guides/day-to-day/costs/)） |
| EndpointResourceProfile | endpoint_id、model/served_model、harness_id 与 digest、provider/region、版本/digest、能力/协议 profile、任务族条件化成功率与验证通过率、时延分布（p50/p95 或样本+CI）、单次 token/tool/sandbox 成本、排队/冷启动、可用并发/配额/限流、沙箱/本地资源与工作区/GPU/网络亲和、数据分类/驻留/许可/审批范围、declared/observed/probe、证据引用、样本量/置信度、TTL/失效、ACL/可见性、脱敏标记 | 来自护照、探测与本租户授权 trace；记录样本数、窗口、删失、propensity 与更新来源；跨租户聚合需 opt-in | 模型/工具/策略/许可/价格/版本变化触发刷新；过期或置信不足 fail-closed 回退基线并标 stale；无权限字段不可见；读取与变更写审计 | AIHub 设计（N）；端点定义见第 4.8 节，协议见表 6 |
