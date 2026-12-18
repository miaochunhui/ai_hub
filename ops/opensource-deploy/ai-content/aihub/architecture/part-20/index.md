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
| Skill artifact v1 | SKILL.md 目录摘要、frontmatter 六字段（name、description、license、compatibility、metadata、allowed-tools）、规范与 validator commit、签名与 digest、许可、脚本依赖 pin | 发布时严格校验并记录来源与扫描结果；消费时宽松兼容旧包并留诊断；Discovery 只注入元数据，Activation 注入正文，资源按需 | name 与目录匹配、未知字段发布拒绝、路径逃逸与符号链接拒绝；allowed-tools 与 Grant 交集；脚本非交互、超时、输出上限、默认无网无凭据；MCP Skill 降级 | Agent Skills 规范（A，仅所读 main 快照，无版本号；[规范](https://agentskills.io/specification)）；AIHub 设计（N） |
| HarnessAdapter SPI | capabilities、runtimePolicy、start、event、export、restore、session 身份映射、权限与审批映射；restore 可返回 lossy 与 stale | adapter 通过一致性测试记录能力与负例；状态导出绑定 harness digest；恢复声明不互操作部分 | 恢复失败显式标注；不承诺跨 harness 无缝状态迁移；适配器崩溃隔离；权限只可收窄；事件映射不丢字段 | AIHub 设计（N）；ACP、MCP、A2A 适配器细节见表 6 |

### 4.5 身份、资源与审批

**静态身份不等于授权。** 每个逻辑 agent 只有一个稳定标识，principal、owner、sponsor、tenant、mandate、harness 与 model 绑定、公钥、生命周期都写在身份卡里；运行实例使用短时凭证绑定同一标识，或显式声明为独立 workload 并记录 parent，避免把逻辑 agent 与实例当成两个互相含混的身份。卡片是发现与声明，签名可选；A2A Agent Card 的签名是 MAY，若签名则先做 JSON 规范化，签名只证明来源，不证明权限。不得从名称、进程存在或心跳推断权限；peer 发现采用认证目录与能力协商，能力卡更新带版本、哈希与 TTL，模型、工具或策略变化触发失效。能力与画像卡按 audience、tenant 与 role 做字段级 ACL 和最小披露，只展示可调度摘要，不暴露 secret、内部拓扑或逐租户成本/配额；跨租户发现必须经 registry allowlist 与信任根，不允许 Agent Card 自发联邦，扩展卡需认证读取，资源亲和以 Lease 绑定。

授权面拆成四个对象而不是一个布尔值：CapabilityGrant 决定主体、资源、动作、约束、策略版本、到期与审批引用；ResourceLease 决定某一时刻的资源占用、并发、fencing token 与回收；BudgetLedger 决定预算预占、消耗与对账；ApprovalEvent 决定高风险动作是否获批。拒绝优先、默认关闭、委托只收窄；委托链采用 OAuth Token Exchange 语义并校验 issuer、audience 与 resource，禁止转发他源 token。真实密钥不进入模型上下文、环境变量、命令行或快照，由密钥代理或短期凭证代替；签名由代理或证明服务完成。预算准入用 `available = cap - committed - reserved` 的单事务条件更新，reservation 按最大可能成本封顶，超时与崩溃回收，usage 去重并与账单对账；硬停表示阻止新增工作并请求停止在途，不承诺字面原子上限。responsible owner 是强制字段，离场、停用或转移要有撤销级联与零残留测试；审批必须绑定 payload 哈希、策略版本、到期与幂等键，agent 不能自批。
