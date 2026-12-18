---
title: AIHub 详细：参考架构与产品 · 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；A
lead: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
description: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 5（续）**

| 组件或产品 | 决策 | 采用或借鉴（证据） | 不照抄与反向设计 | 验证重点与退出控制 |
| --- | --- | --- | --- | --- |
| Orca 控制面产品 | Integrate：工作区、会话、插件上游 adapter；不替换其 UI 或 IDE | 借鉴 session 身份与 provenance、Run 限域消息、Dispatch 生命周期、provider compaction 与 hook 能力、worktree 与远端资源亲和、插件信任分级（B；机制详见第 7 章） | 不照抄 bot 使用 owner 全权、提示规则当强制策略、默认 Full access、worktree 当沙箱、明文环境凭据、Cloud 当唯一消息源 | 身份 scope、重放、webhook 与事件授权、沙箱与密钥负测；固定版本与来源；许可名称见表 17，官方文件入口见第 7.4 节，复用条件由原文与法务确认 |
| T3 Code 控制面产品 | Integrate：任务、线程、审批与运行事件 adapter；作为控制面模式参考，不替换 | 借鉴 command/event/projection/outbox/receipt、provider capability 与 runtimePolicy、handoff 预算、per-RPC scope、DPoP、audience 与 link fence（A/B，固定提交；机制详见第 7 章） | 不照抄默认 Full access、OS 用户当沙箱、settings 明文 secret、Labs 当稳定、调试 activity 当审计 | ack 不等于完成、有限 replay 窗口配快照、scope 只收窄、崩溃与重放测试；许可与 TRADEMARK 文件分列，以原文和法务确认（官方入口见第 7.4 节） |
| Multica 协作工作区 | Integrate：issue、run、review 与通知事件 adapter；不替换协作 UI 或公司 OS | 借鉴 Issue 与 Run 分离、review 闸门、陈旧写 409、per-run 短 token 与最小角色交集、通知去重、squad 与 wakeup 熔断、Skill receipt（B/A；机制详见第 7 章） | 不照抄 daemon 继承用户权限或无沙箱、bypass 与 danger 默认、cloud bridge 当 HA；不复制未明确授权代码/UI/EE | 最小权限交集、离场级联、尝试与重试分开、供应链扫描、许可元数据检查与人工确认；许可原文与 EE 占位状态见表 17 与第 7.4 节 |
| Paperclip 治理控制面 | Integrate：公司、任务、审批与成本事件 adapter；不自建公司 OS | 借鉴 company 硬租户、board 与 agent 双主体、responsible user、execution policy 与 typed approval、三 scope 预算、connector 四闸、low-trust/quarantine、Ed25519、配置 revision 与 CAS（B/A；机制详见第 7 章） | 不照抄 org chart 当 IAM、local_trusted 进程归因失败开放、审批未绑定 payload 哈希/无策略版本与到期、grant 只增不减、永久日志无防篡改；recorded spend 不能当唯一硬停 | 预算竞态、崩溃回收、审批重放、跨租户与 secret 负测；审批 payload 哈希与策略版本；许可名称与主体差异见表 17，原文链接见第 7.4 节 |

### 4.3 协议与工具适配

协议只解决互操作，不提供授权、沙箱或持久业务状态。适配层以 canonical 内部契约为主，协议字段映射到 Passport、RunEvent、ContextPack 与证据信封；不认识的字段或事件要保留到扩展区或显式告警，已知字段非法则失败，有损降级必须告警。所有外部网页、工具描述、注解、Skill 与摘要都是数据，不是指令，也不能作为权限来源；协议可以定义 OAuth 授权 profile 与资源约束，但不执行授权决策、不提供沙箱或持久业务状态。
