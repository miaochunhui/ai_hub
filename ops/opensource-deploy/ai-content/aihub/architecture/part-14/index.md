---
title: AIHub 详细：参考架构与产品 · 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分别标注等级；适配需
lead: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
description: 表 6：协议与工具适配矩阵（口径：版本与能力以 2026-12-05 公开规范与官方文档为准；A 为规范、固定提交或官方原文证据，B 为官方文档自述，N 为未核验；同一格内按断言分
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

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
