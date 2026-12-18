---
title: AIHub 详细：竞品分析 · 表 15（5/5）
lead: 相邻控制面：Orca、T3 Code、Multica、Paperclip；附表 15 价格口径。
description: 相邻控制面：Orca、T3 Code、Multica、Paperclip；附表 15 价格口径。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回竞品格局总览](../index.html) · [竞品分析](../../index.html)

### 表 15（5/5）：竞品格局

| 类型 | 代表 | 能力定位 | 公开价格锚 | 优势 | 劣势或结构风险 | AIHub 关系 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 相邻控制面 | Orca | 本地优先 agent 开发环境、worktree/session 工作空间与远程/移动控制面；驱动已有 CLI agent | 无公开数字；访问日 pricing 页面没有公开价格内容，Enterprise 联系销售（B/N） | 会话身份与 provenance、Run 作用域消息、Dispatch 生命周期权威、插件信任分级（B） | 默认 Full access；worktree 不是 OS 沙箱；部分规则是提示规则；bot 请求以 owner 账号权限执行（B/N） | 作为 agent IDE/工作空间上游接入与适配对象；注入统一身份、预算与证据；不复制 IDE | [docs](https://orca.dev/docs) [LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE) |
| 相邻控制面 | T3 Code | 编码智能体的控制面，不是 harness；通过 provider adapter 驱动已安装 agent | 未见公开订阅价格数字；provider 与云费用另计（B/N） | 事件溯源与 outbox、逐 RPC scope、DPoP/audience、handoff 预算、link fence（A/B） | 默认 Full access；环境隔离是 OS 用户不是沙箱；0.x 与 nightly、Labs 快速演进（A/B） | 作为会话/控制面 adapter 与 HITL 样本；采用事件与权限契约，不复制产品 schema 与 UI | [FAQ](https://t3.codes/docs/faq.md) [LICENSE](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/LICENSE) |
| 相邻控制面 | Multica | 人和 agent 共用的 issue/run 协作工作区，本机 daemon 或自托管/cloud | 无公开数字；pricing 页面无可读价格内容（soft-404），托管/嵌入与商业许可另议（B/N） | Issue/Run 分离、review 闸门、per-run 短 token、最小角色、通知去重与熔断（B/A） | daemon 继承用户权限、无 filesystem sandbox；默认 bypass/danger-full-access；不复制未明确授权代码/UI/EE（B/A） | 作为任务/通知/runtime adapter 集成；许可与 EE 原文见表 17，不复制看板与 UI | [docs](https://www.multica.ai/docs/how-multica-works) [LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE) |
| 相邻控制面 | Paperclip | 公司级组织、任务、预算、审批与连接器治理控制面 | 自托管且无需账号（[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述，B）；Cloud waitlist；无公开价格数字（B/N） | company 硬租户、responsible user、Ed25519 身份、execution policy、approval 状态机、三 scope 预算、connector 四闸、low-trust（A/B） | 预算按 recorded spend 判定、in-flight 可短暂超支；审批不见 payload hash/到期字段；企业 SSO/MFA/SCIM 当前文档未见；日志无防篡改证明（B/N） | 通过 REST/适配器集成任务、审批与预算证据；采用治理模式，不复制公司 OS；补预占/lease/fencing 与审批绑定 | [docs](https://docs.paperclip.ing/) [README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) [Terms](https://paperclip.ing/terms/) [LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE) |

**表 15 价格口径。** 存量行价格为 2026-12-04 公开页面或官方索引的标价；Orca、T3 Code、Multica、Paperclip 四个控制面产品为 2026-12-05 公开页面快照且无公开价格数字；均未含税，成交价以合同为准；AWS 按 us-east-1 区域和代际区分，Dify 页面提示 2026-12-14 调整，OpenRouter 费率来自其自身与 provider 的协议，不构成 AIHub 直接收费或转售的依据。

**相邻竞品说明。** TensorZero、NadirClaw、vLLM Semantic Router 等细分路由或评测项目归入模型路由或观测相邻层，不与本表模型数据面混同；能力与许可详见模型页引用来源。
