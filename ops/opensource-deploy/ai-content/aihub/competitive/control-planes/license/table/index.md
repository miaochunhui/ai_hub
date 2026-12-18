---
title: AIHub 详细：竞品分析 · 表 17
lead: 四产品许可、公开价格、版本成熟度与 AIHub 关系（表 17）。
description: 四产品许可、价格与成熟度表。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../../index.html) · [竞品分析](../../../index.html)

[返回许可与成熟度](../index.html) · [四产品总览](../../index.html)

### 表 17：四产品许可、公开价格、版本成熟度与 AIHub 关系（口径：公开 LICENSE、Terms、pricing 页面与 npm/release 元数据 as-of 2026-12-05；价格无公开数字不推断；成熟度为公开版本线索与 AIHub 判断（N），不是性能或质量实测；许可证摘要不是法律意见）

| 产品 | 许可（证据） | 公开价格（证据） | 版本与成熟度线索（证据） | AIHub 关系与边界（AIHub 判断，N） |
| --- | --- | --- | --- | --- |
| Orca | MIT，版权行 Lovecast Inc.（A/B）；Terms 页面列出更新与生效日期，适用版本以原文与合同为准 | 无公开数字；访问日 pricing 页面没有公开价格内容，Enterprise 联系销售（B/N） | tag v1.4.290；Remote beta、Cloud VM experimental；SOC 2 Readiness 自述非认证；发布时间等元数据未复核（A/B/N） | Integrate：作为 IDE/工作空间上游，映射 session/worktree、Run 消息与审批，补跨 harness 身份、预算与证据；不复制 IDE/插件市场（N） |
| T3 Code | MIT 源码，版权行 Copyright (c) 2026 T3 Tools Inc.（按官方 LICENSE）；TRADEMARK.md 另列名称与标识使用要求，具体以原文和法务意见为准（A/B） | 未见公开订阅价格数字；provider 与云费用另计（B/N） | npm stable 0.1.13，nightly 0.1.14 系列；Labs、[迁移](https://t3.codes/docs/thread-migration.md)与预览能力并存；用户数自述不用作证据（A/B/N） | Integrate：会话/控制面 adapter 与 HITL 样本；采用事件/outbox 思想、handoff 预算与 per-RPC scope，不复制产品 schema/UI，不承诺跨 harness 状态迁移（N） |
| Multica | Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；运营主体文案见 [Privacy](https://multica.ai/privacy) 页面，待核对；server/ee/LICENSE 为占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；权利与义务以原文和法务意见为准（A/B/N） | 无公开数字；pricing 页面无可读价格内容（soft-404）；商业许可另议（B/N） | tag/release v0.14.1；package.json 0.2.0 与 tag 口径不同；Cloud/self-host 与 bridge 成熟度不同；内置压缩本轮未发现（A/B/N） | Integrate：issue/run 任务模型、通知策略与 runtime adapter；先过许可与 EE 商务确认，不复制看板/UI 与未明确授权代码，不把 daemon 当安全沙箱（N） |
| Paperclip | MIT；[LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE) 版权行为 2025 Paperclip AI，[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md)/[Terms](https://paperclip.ing/terms/) 使用 Paperclip Labs, Inc.，名称/年份差异保留待核（A/B/N） | 自托管、无需 Paperclip 账号（[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述，B）；Cloud waitlist；无公开价格数字（B/N） | stable v2026.1202.0；canary/nightly 快速推进；Node/React 加 PostgreSQL；企业 SSO/MFA/SCIM 当前文档未见（A/B/N） | Integrate/Partner：通过 REST/适配器交换任务、审批、预算与证据；采用治理模式，不复制公司 OS；AIHub 侧补审批 payload hash/版本/到期、预占/lease/fencing 与防篡改审计（N） |

**表注：** 许可与价格仅摘要公开资料，不构成法律意见；无公开价格数字时不推断。
