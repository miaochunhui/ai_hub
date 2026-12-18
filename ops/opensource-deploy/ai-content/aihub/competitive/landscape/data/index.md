---
title: AIHub 详细：竞品分析 · 表 15（3/5）
lead: 间接数据面与观测：LiteLLM、Portkey/Prisma AIRS、OpenRouter、Dify/Flowise、Langfuse/ClickHouse、Braintrust、Promptfoo、Arize Phoenix。
description: 间接数据面与观测：LiteLLM、Portkey/Prisma AIRS、OpenRouter、Dify/Flowise、Langfuse/ClickHouse、Braintrust、Promptfoo、Arize Phoenix。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回竞品格局总览](../index.html) · [竞品分析](../../index.html)

### 表 15（3/5）：竞品格局

| 类型 | 代表 | 能力定位 | 公开价格锚 | 优势 | 劣势或结构风险 | AIHub 关系 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 间接 | LiteLLM | 开源模型网关、SDK、预算、密钥、路由与日志 | 社区版免费，企业版询价 [来源](https://docs.litellm.ai/docs/enterprise) | 100 家以上 provider、自托管与生态大 | 通用网关，缺 harness 语义与评测治理；供应链事件需加固 | 作为数据面采用，上层治理竞争 | [来源](https://www.litellm.ai/security) |
| 间接 | Portkey 与 Palo Alto Prisma AIRS | AI Gateway、路由、缓存、预算、guardrails 与安全平台 | 开源网关免费，商业与收购后价格未统一公开 | 安全厂商渠道与企业治理 | 被收购后的中立性与路线不确定 | 可选网关组件与企业安全合作 | [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 间接 | OpenRouter | 多模型聚合、统一计费、provider 路由与 Auto Router | 推理按供应商标价，Standard 平台费 5.5%，Business 8% [来源](https://openrouter.ai/pricing) | 模型覆盖与支付便利 | 闭源 SaaS，数据与供应商锁定，评测不可控 | 长尾模型与托管计费合作（其费率来自自身协议，不是 AIHub 收费依据），核心评测不依赖 | [来源](https://openrouter.ai/docs/guides/routing/routers/overview.md) |
| 间接 | Dify 与 Flowise | 低代码 AI 应用、工作流与知识平台 | Dify Cloud Professional 590 美元每 workspace 每年、Team 1,590 美元，页面提示 2026-12-14 可能调整 [来源](https://dify.ai/pricing)；Flowise 已宣布日落 [来源](https://flowiseai.com/sunset) | 快速搭建与社区规模 | 自定义许可限制多租户，平台锁定，缺跨 harness 评测 | 集成导入导出与企业治理，不重画布 | [来源](https://github.com/langgenius/dify/blob/552817f54cfae1fff62b582b6605ae96f0a465dc/LICENSE) |
| 间接 | Langfuse 与 ClickHouse | 开源 trace、评测、提示管理与网关，OTel 原生 | Hobby 免费；Core 29 美元每月；Pro 199 美元每月；超出 8 美元每 10 万 units [来源](https://langfuse.com/pricing) | OTel 生态、可自托管、社区强 | trace 为主，缺运行时强制执行与 harness 语义 | 作为可插拔观测后端，证据层自建 | [来源](https://langfuse.com/security) |
| 间接 | Braintrust | 评测、观测与实验平台，闭源 SaaS 加企业治理 | Starter 免费：1 GB 处理后数据，超出 4 美元每 GB；10k scores 超出 2.50 美元每千；14 天保留。Pro 249 美元每月：5 GB，超出 3 美元每 GB；50k scores 超出 1.50 美元每千；30 天保留加 0.50 美元每 GB 每月 [来源](https://www.braintrust.dev/pricing) | 评测体验与企业功能 | 闭源绑定，跨模型治理与私有部署有限 | 企业评测项目竞争，可作为结果后端合作 | [来源](https://www.braintrust.dev/pricing) |
| 间接 | Promptfoo | 开源评测、CI 回归、红队与安全测试 | Community 免费，含每月 10k red-team probes（评测功能不限）；Enterprise 询价 [来源](https://www.promptfoo.dev/pricing) | MIT、CI 友好、多模型 | 宣布将被 OpenAI 收购（交割待惯常条件）后的中立性需观察；非运行时治理 | 采用为评测执行器，与其潜在收购方保持距离 | [来源](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) [LICENSE](https://github.com/promptfoo/promptfoo/blob/0.127.0/LICENSE) |
| 间接 | Arize Phoenix 与 Arize AX | OTel 观测、评测、数据集与商业平台 | AX Pro 50 美元每月；Phoenix 开源但为 ELv2 [来源](https://arize.com/docs/ax/security-and-settings/pricing-and-usage.md) | 评测与 OTel 语义强 | ELv2 限制托管服务，商业闭源边界 | 仅在后端可替换与许可允许的范围采用 | [来源](https://github.com/Arize-ai/phoenix/blob/0e951c6c247209a3880b6a48408b3ec086a92c06/LICENSE) |

**表注：** 本页为表 15 分页展示；完整证据等级、价格口径与四控制面产品补充口径见[竞品格局总览](../index.html)；各单元格来源链接随行保留。
