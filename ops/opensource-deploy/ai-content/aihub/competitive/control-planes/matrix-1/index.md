---
title: AIHub 详细：竞品分析 · 表 16（1/2）
lead: 四产品能力矩阵（表 16，分页）。
description: 四产品能力矩阵。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回机制差异](../mechanisms/index.html) · [四产品总览](../index.html)

### 表 16（1/2）：四产品能力矩阵

| 能力维度 | [Orca](https://orca.dev/docs) | [T3 Code](https://t3.codes/docs/) | [Multica](https://www.multica.ai/docs/) | [Paperclip](https://docs.paperclip.ing/) |
| --- | --- | --- | --- | --- |
| 产品层次与边界 | 本地优先 agent 开发环境、worktree/session 工作空间与远程/移动控制面；不是模型或 VPS（B） | 编码智能体控制面，不是 harness；没有已认证 provider 不能开始 thread（B） | 人和 agent 共用的 issue/run 协作工作区；本机 daemon、self-host 或 cloud（B/A） | 公司级组织、任务、预算与审批控制面；REST API 加 adapter heartbeat（B/A） |
| 状态真源与机制 | Run/Task/Dispatch/Message/Decision gate；Dispatch 是生命周期权威；除 @worktree 固定组外消息组限发送者 Run 且无 Run 拒绝（B） | 事件溯源：事件、投影、命令收据、outbox 同事务；副作用提交后执行；ack 不等于完成（A/B） | issue/comment 持久真源加 run 状态；workflow 陈旧写 409；completed 不等于 done（B） | 数据库实体、issue/approval/budget 账本；execution policy 守卫状态迁移（B/A） |
| 执行与工作区 | 配对主机/会话范围内的 worktree 与 terminal 资源调度；Remote Server/SSH/Cloud VM 是用户控制的执行目标（B） | server 独占 provider 进程、终端、Git、checkpoint 与持久状态；thread/worktree、多仓（A/B） | daemon runtime 继承 OS 用户权限；Cloud 与 self-host 边界相同；standalone bridge 非 HA，managed connection 另有成熟度（B/N） | project workspace 与 adapter heartbeat；Node/React 加 PostgreSQL/Drizzle（B/A） |
| 身份与权限 | session token、bots proven identity 与 owner provenance；Who can ask 只覆盖聊天入口，webhook/event 另路（B） | scoped session、逐 RPC scope、DPoP/短时 ticket、MCP 独立 audience、guest HMAC、linkOrigin fence；scope 只能收窄（A/B） | owner/admin/member/guest；Access 三档、runtime 默认 private；per-run token 不超过 24h，取最低角色；敏感操作拒机器凭据（B） | Ed25519 agent 身份加 bearer/JWT；company 硬租户、responsible user、board/agent 共用权限引擎（A/B） |
| 预算与资源 | usage 估算与 80% 提示、本地价格表；本轮公开文档未发现硬预算暂停（N） | usage/quota 展示与保留期设置；本轮公开文档未发现自身硬预算（N） | seat 与云订阅存在但价格/配额未公开；资源边界主要交给 runtime 与 OS（N） | company 月/agent 月/project lifetime 预算；80% 提示、100% 硬停；pricingProvenance、reservation、未完成成本；按 recorded spend 判定，in-flight 可短暂超支（B/A） |

**表注：** 本页为表 16 分页展示；完整口径见[机制差异](../mechanisms/index.html)与表头说明；产品行为未由 AIHub 安装实测，证据等级随格标注。
