---
title: AIHub 详细：竞品分析 · Paperclip：公司级 agent 组织与治理控制面
lead: Paperclip：公司级 agent 组织与治理控制面（7.2）。
description: Paperclip：公司级 agent 组织与治理控制面（7.2）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

## 7.2 Paperclip：公司级 agent 组织与治理控制面

- **组织、任务与审批。** Company 是硬租户：agent、project、issue、approval、cost 与 asset 恰属一个 company，agent token 绑定 company；agent 有 org 树与四级 goals，org 只定义汇报与委派、不是授权系统；人类与 agent 共用角色/权限引擎，responsible user 约束每次 agent 写操作（B，[key concepts](https://docs.paperclip.ing/guides/welcome/key-concepts/)、[roles](https://docs.paperclip.ing/administration/roles-and-permissions/)）。Issue 走 backlog→todo→in_progress→in_review→done 及 blocked/cancelled，checkout 独占并对冲突返回 409；execution policy 在运行时阻止 executor 自行收口，审批类型与状态以 API 为准（pending、revision_requested、approved、rejected、cancelled；resubmitted 是动作而非状态），changes requested 只计 agent 轮次（默认 3，范围 1-50），到上限转 responsibleUserId（缺失时 createdBy）并粘滞；两者都缺失则不升级、继续由 executor 处理（B/A，[issues](https://docs.paperclip.ing/guides/day-to-day/issues/)、[execution policy](https://docs.paperclip.ing/guides/power/execution-policy/)、[approvals](https://docs.paperclip.ing/guides/day-to-day/approvals/)）。
- **身份。** 每个 agent 有持久 Ed25519 密钥对并可叠加 bearer API key/JWT；公钥 API 暴露 keyId 与 SPKI；私钥只在受支持的 managed runtime 下发并以 master key 加密；身份跨改名与模型变更保持不变，复制或导入产生新身份；旋转、撤销、导入导出与 KMS 生命周期仍需补齐（B/A，源码可复核，[agent identity](https://docs.paperclip.ing/guides/org/agent-identity/)）。认证有 local_trusted 与 authenticated 两种模式，前者依赖本机进程归因，平台无法归因时存在失败开放边界（B，[deployment modes](https://docs.paperclip.ing/reference/deploy/deployment-modes/)）。
- **预算与成本。** company 月、agent 月、project lifetime 三个 scope；80% 提示、100% 硬停；成本记录带 pricingProvenance、per-run reservation、未完成与未定价成本、结算超时事件、UTC 归零，预算调整仅 board 可做；硬停会暂停命中 scope 并阻断新工作、停止在途工作，但判定基于 recorded spend，且成本上报延迟/到 run 结束才上报会造成短暂超支，reservation 默认 0，因此不是原子的费用上限（B/A，[costs](https://docs.paperclip.ing/guides/day-to-day/costs/)）。
- **连接器与低信任。** Connector 有 connection、grant、agent access、action 四道闸；动作状态 Allowed、Ask first、Off，风险 read/write/destructive，destructiveHint 强制 destructive；Ask first 生成 action request，可 Allowed once 或生成可撤销的 trust rule；Gmail 只有 reviewed 操作且当前无 send，独立每 agent 收件箱由 AgentMail 形状提供，shell/CLI egress 需另行纳管（B，[access model](https://docs.paperclip.ing/connectors/access-model/)、[action permissions](https://docs.paperclip.ing/connectors/action-permissions/)）。low-trust preset 合并多来源策略取最窄，要求隔离 workspace 与 sandbox driver，输出标 quarantined 并由人工 promote；prompt injection 检测覆盖工具结果但存在盲区，官方自述 containment 不是完整隐私系统（B，[trust](https://docs.paperclip.ing/administration/trust-and-low-trust-review/)、[injection](https://docs.paperclip.ing/connectors/prompt-injection-prevention/)）。
- **上下文与技能。** company skill library 加 agent 开关；配置 revision 支持 CAS、回滚与 contentHash；AGENT_HOME 与 instructions bundle 的 entry 文件每 run 注入，其他按需加载，有文件/体积配额；文件内容没有可恢复的版本历史，sessionParams 只恢复适配器 session，不承诺跨 harness 迁移（B，[agents](https://docs.paperclip.ing/guides/org/agents/)、[API agents](https://docs.paperclip.ing/reference/api/agents/)）。
- **对 AIHub 的意义。** 可借鉴 company 硬租户、board/agent 双主体、responsible user、execution policy 与 typed approval、三 scope 预算与成本来源、connector 四闸、low-trust/quarantine、Ed25519 与 skill CAS；反向设计点是把 recorded spend 当唯一硬停、审批未绑定 payload hash、无策略版本与到期字段（payload 存在且可能脱敏）、grant 只增不减、永久日志无防篡改证明、local_trusted 进程归因失败开放、org chart 当授权；不继承新建连接 action 默认 Allowed，destructiveHint 强制 destructive，AIHub 以最小权限与可撤 trust rule 为默认。集成方式是通过公开 REST/适配器交换任务、审批与预算证据，而不是复制公司 OS UI。
