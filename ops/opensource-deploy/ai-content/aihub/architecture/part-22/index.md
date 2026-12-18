---
title: AIHub 详细：参考架构与产品 · 4.6 事件、上下文与 Skill（续）
lead: 4.6 事件、上下文与 Skill（续）
description: 4.6 事件、上下文与 Skill（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**Skill 契约与消费。** 下面是 AIHub 的发布严格档（不等于规范或参考 validator 的逐项行为，规范允许 metadata 扩展、参考实现字符集与目录匹配存在差异，必须固定 validator）；发布端严格校验：目录含大小写精确的 SKILL.md；frontmatter 六字段中 name 与 description 必填，name 1-64 且与目录名一致，按小写 ASCII 字母数字与连字符规则（首尾与连续连字符禁止），description 1-1024，compatibility 1-500，metadata 为 string→string，allowed-tools 标 Experimental，厂商扩展放 metadata 或命名空间；未知字段发布拒绝，记录规范快照与 validator commit；消费端对旧包宽松，name 不匹配或超长仅告警、缺 description 或 YAML 不可解析才跳过，并留诊断。Discovery 仅注入 name、description 与 location，Activation 注入正文，资源相对 Skill 根按需读取且建议一层深；脚本只经 broker 执行，非交互、超时、输出上限、默认无网无凭据、依赖固定；动态命令默认关闭或仅限可信本地来源。

**Skill 的 MCP 与评测边界。** allowed-tools 与 Grant 及 managed policy 取交集；MCP 提供的 Skill 忽略扩展字段与动态命令/附件/变量展开，没有 Grant，权限取 server 与 Grant 交集并审计；来源优先级矩阵覆盖 enterprise、user、project、nested、added-dir、plugin namespace 与跨客户端约定，UI 展示来源与 hash，解析算法按客户端声明或探测而不是宣称统一。评测用 with/without Skill 或前一版本基线、fresh context、引用与 token 计时、should-trigger 与 should-not-trigger 的 train/validation 切分，红队覆盖恶意 instructions、allowed-tools 自授权、路径穿越、脚本投毒、MCP 与外部内容注入；阈值随任务族校准。registry artifact 与 validator 属 MVP，loader 与仓库 UI 放 V1，技能市场与联邦目录属 V2 条件项（Agent Skills 规范 A，仅所读快照无版本号；AIHub 设计 N）。

### 4.7 人机管理、公告与注意力

**责任、组织与授权分离。** 每个 agent/run 必须有 responsible owner 与可追溯的租户/角色/任务来源；组织图或汇报关系只决定委派与升级路径，不是权限模型，权限仍由 Grant、Lease、角色与审批求交集决定。人类董事会/管理员负责预算、雇用、终止、密钥与高风险动作；agent 可以提出目标与任务树，但不能给自己或同伴扩权。离场、停用、转移与合同终止触发 token/lease/grant 撤销级联、运行停止证明与零残留测试（B/A，[Paperclip key concepts](https://docs.paperclip.ing/guides/welcome/key-concepts/)、[roles and permissions](https://docs.paperclip.ing/administration/roles-and-permissions/)）。

**审批与执行策略。** 审批必须绑定具体动作的 payload 哈希、策略版本、发起人、批准人、到期时间与幂等键，状态至少覆盖 pending、revision_requested、approved、rejected、cancelled；agent 不能自批，过期或重放拒绝，SLA 到期升级给人类。review、merge、资金、权限变更、生产写入与供应商授权应进入不同类型的闸门；运行时的 execution policy 阻止 agent 自行把任务标成完成或绕过审批，人工 pause/terminate 必须有可见的停止证明。默认 Full access、自动应答与“提示词规则当策略”都不采用（B/N，[Paperclip execution policy](https://docs.paperclip.ing/guides/power/execution-policy/)、[T3 permission modes](https://t3.codes/docs/permission-modes.md)、[Orca bots security](https://orca.dev/docs/bots/security)）。

**预算与准入。** 预算按 company、agent、project 与 run 分层，准入采用 reservation 与 ledger 条件更新，usage 至少一次去重并与账单对账，超时/崩溃回收，未定价调用显式白名单与审批；硬停表示阻止新增并请求停止在途，不能拿事后 recorded spend 当唯一原子 cap。

**审计与证据分层。** 审计事件 append-only、带 actor、subject、run、policy version、payload hash 与前后状态，签名或 hash chain 可验证，导出行为本身留痕；调试日志、Activity 流与审计证据分层保存（B/N，[Paperclip costs](https://docs.paperclip.ing/guides/day-to-day/costs/)、[activities](https://docs.paperclip.ing/guides/day-to-day/activity-log/)）。

**企业治理附加要求。** MFA、周期性权限复核、policy diff 展示、组织树服务端拒绝环/自指/孤儿、paused 与离场状态升级路径，以及离场清点 token、grant、lease、runtime、autopilot、wakeup 与运行停止证明属于 V1 企业治理；审批 gate 可与准备和沙箱预热并行，但未批准不得提交副作用，审批队列容量与 SLA 等待进入容量模型，超时不得自动通过。账本记录 subject/actor/kid/jti/reservation_id 与 lease revocation epoch，release 仅在同一事务冲回。

**公告与通知。** 公告不能依赖在线流作真源：消息与公告写持久事件日志与 outbox、按流单调 seq、消费幂等与游标追赶，SSE、WebSocket、MCP subscriptions 与 AG-UI 只做唤醒或 UI 投影；CloudEvents 可作兼容信封但不提供重放与交付语义。通知服务端做 actor 排除、mention 与 comment 去重、父任务聚合、系统事件抑制、过期与 ACL，inbox 持久 read/dismiss；人类注意力采用 ranked queue、owner/why me 路由、SLA、snooze 与 archive，避免审批风暴。

**通知样本与边界。** Multica 的通知去重、T3 的 snooze/审批唤醒、Orca 的 Run 限域消息和 Paperclip 的 activity/审批队列是可借鉴样本，各自 schema 不能直接当跨厂商标准（B/A，[Multica inbox](https://www.multica.ai/docs/inbox)、[Paperclip approvals](https://docs.paperclip.ing/guides/day-to-day/approvals/)、[T3 thread sidebar](https://t3.codes/docs/thread-sidebar.md)）。

**公告契约与隐私。** 公告对象至少包含 id、source、type、schema_version、audience、tenant 与 run scope、priority、expiry、dedupe_key、artifact_ref、provenance 与 signature；CloudEvents 兼容时以 source 与 id 作唯一键；HTML 隔离与内容白名单、分级审批、按账号 dismissal；推送与通知 payload 最小化，project、thread、model、status 等敏感元数据不外泄，私有对象去重不得暴露存在性或标记，负例进入测试；T3 的 push 需 opt-in。

**管理指标与边界。** 评测人工接管率、审批 dwell/override、误路由、预算偏差、被丢弃任务、离场残留与运行停止证明；不以单一 star、用户数或 agent 自主率当质量；管理 UI 的公告、组织图与看板不进入 AIHub 核心 MVP，V1/V2 通过 API 与外部产品集成。NIST AI 风险管理框架与欧盟 AI 法的人类监督要求可作为治理检查表，但不是自动化合规结论（B，[NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)、[EU AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)）。

### 4.8 资源禀赋感知的完整子任务编排与整体交付时延优化

**术语与目标（设计 N，未实现）。** 端点 e 是可调度的一组 served model 快照、harness digest、协议 profile、区域、沙箱/runtime、工具集合与 Grant 范围的组合，只能来自 Registry 能力护照与 Conformance 探测，不能是自由文本或模型名。makespan 是从首个可执行子任务启动到集成验收完成的端到端时长；完整子任务是有明确输入、输出、独立验收器与失败语义的最小可交付单元。资源禀赋包括声明与观测两部分：模型能力、上下文、工具使用、harness 执行循环与技能/协议能力、成本与时延分布、成功率、并发、沙箱与本地资源、数据驻留、许可与审批范围；全部带版本、证据等级、TTL 与置信度。目标是在质量、预算、权限、合规和容量约束下降低端到端交付时间与单位成功成本，而不是把整段 prompt 交给“最强模型”；没有普适冠军，也没有未测量就宣称的加速。
