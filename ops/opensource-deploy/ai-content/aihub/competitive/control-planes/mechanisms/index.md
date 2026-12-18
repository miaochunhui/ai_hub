---
title: AIHub 详细：竞品分析 · 机制差异
lead: 四产品在状态、权限、上下文、协议与安全边界上的机制差异（7.3）。
description: 四产品机制差异（7.3）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

### 7.3 机制差异：同一层，不同答案

**共同前提：都驱动已有 harness，而不是自研模型或执行循环。** 四家把价值放在工作空间、任务状态、身份、权限、审批与人类可见性上，这也意味着它们各自沉淀了自己的状态模型与 UI，不能直接当作跨厂商事实标准（B，四家官方文档；AIHub 判断为 N）。对 AIHub 的启示是集成它们的入口与证据，而不是再做一个控制面外壳。

**状态与事件真源不同。** T3 Code 用事件溯源：命令、事件、投影、收据与 outbox 同事务提交，副作用在提交后执行，ack 不等于完成，replay window 有界（A/B，架构文档与源码）；Multica 以 issue/comment 为共享真源、run 为执行，配套 review 闸门与 workflow 陈旧写 409（B）；Paperclip 以数据库实体、issue/approval/budget 账本与 execution policy 守卫状态迁移（B/A）；Orca 以 Run/Task/Dispatch 编排，Dispatch 是生命周期权威（B）。共同点是任务/事件是共享真源、模型上下文是可重建视图；事件持久化、顺序与重放语义在本轮公开资料中未见统一协议（N，不证明不存在）。AIHub 因此需要自建 append-only 事件/outbox 与每流 seq、游标追赶、幂等键，SSE/WS 或 MCP subscriptions 只做唤醒和增量，不充当存储（设计 N）。

**身份与权限的强度不同。** 在本轮比较的四家公开资料范围内，Paperclip 的身份、租户与责任约束字段覆盖较广（N），但审批字段与日志防篡改仍有待补；T3 Code 的逐 RPC scope 粒度较细（N），但默认 Full access 且环境隔离只是 OS 用户；Multica 的 per-run 短 token 与最小角色交集实用，但 daemon 无 filesystem sandbox、默认执行权限高；Orca 有 session token 与 owner provenance，但 Who can ask 只覆盖部分聊天入口，event/webhook 另路，部分规则只是提示词（A/B/N）。比较范围有限且未实测，结论是 AIHub 判断 N。

发现或声明卡片不能当授权；权限必须由服务端 token、lease、policy 与审批共同决定，提示规则、心跳和状态变更都不能替代强制隔离或停止证明。

**上下文机制不同，跨 harness 标准在本轮资料中未发现。** T3 的 handoff 较明确地记录预算与取舍，新 prompt 不截断、排除 reasoning/tool state/attachments、历史可按需回读（B）；Orca 把压缩委托 provider 的 /compact（确认五家）并提供 context ring（仅 Claude）与 Rewind/Hand Off（B/N）；Multica 依赖 issue/comment 快照、provider session resume 与 overflow 新 session（B）；Paperclip 用 AGENT_HOME/instructions bundle 按需加载、配额与配置 revision/CAS，但文件内容无版本历史（B）。本轮公开资料未发现四家定义跨 harness 可移植的上下文契约（N，不证明不存在）；AIHub 需要把摘要当派生视图，记录来源 URI/hash/range、kept/dropped、截断三态、预算与可回源引用，并做引用可打开率、保留率与 rehydrate 评测（设计 N）。

**协议与人类治理都只覆盖局部。** T3 有 typed RPC、ACP、双向 MCP 与 MCP events；Multica 有 Web/WS/CLI/daemon API 与按 provider 的 MCP 配置；Paperclip 有 REST 与 connector 四闸；Orca 有 CLI/MCP/插件但本轮未发现公开 REST/OpenAPI（A/B/N）。这些都不是 MCP/A2A/ACP/AG-UI 的一致性证明。

治理侧，Multica 的通知 fanout/mention 去重与 Inbox、T3 的 snooze/审批唤醒、Orca 的 Needs you、Paperclip 的 approval/decision/cost 队列都可借鉴；本轮公开资料未发现一家把审批 payload hash、策略版本、到期/SLA、预算预占与 lease fencing 组合成完整闭环（N，不证明不存在）。AIHub 应将这些做成版本化契约与负例检查，不复制某一家的默认值。

**表 16 分页：** [能力矩阵 1/2（维度 1–5）](../matrix-1/index.html) · [能力矩阵 2/2（维度 6–10）](../matrix-2/index.html)。
