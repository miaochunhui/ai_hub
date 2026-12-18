---
title: AIHub 详细：战略与市场 · 2.2 Why now 的六个触发因素
lead: 2.2 Why now 的六个触发因素
description: 2.2 Why now 的六个触发因素
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

### 2.2 Why now 的六个触发因素

1. **协议在 2026 年完成第一轮收敛。** MCP 2026-07-28 移除会话握手、引入每请求元数据与可缓存列表，并把 Tasks、MCP Apps、Enterprise Managed Authorization 纳入扩展框架 [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/)；A2A v1.0 冻结并由 Linux Foundation 托管的 AAIF 治理 [来源](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year)；OpenTelemetry GenAI 语义约定进入独立仓库 [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。这使 AIHub 可以 adopt 标准、build 证据层，而不是自造协议。
2. **模型与 harness 的组合数量超过人工管理极限。** 模型目录、价格、版本、协议能力和许可证持续变化；harness 迭代更快。仅模型网关就有 20 个以上开源选择与多个闭源平台，功能高度重叠 [来源](https://docs.litellm.ai/docs/enterprise)。组合评测与能力注册成为瓶颈。
3. **独立中间层出现并购与绑定，买方需要第二来源。** 除 Langfuse、Promptfoo、Portkey 与 OpenRouter 等已发生或宣布的整合外，Agent 平台也出现整合：Workday 于 2025-08-14 宣布收购 Flowise [来源](https://newsroom.workday.com/2025-08-14-Workday-Acquires-Flowise,-Bringing-Powerful-AI-Agent-Builder-Capabilities-to-the-Workday-Platform)，Flowise 随后公布代码冻结、归档与 EOL 时间表 [来源](https://flowiseai.com/sunset)；IBM 宣布收购 DataStax 并继续支持 Langflow [来源](https://newsroom.ibm.com/2025-02-25-ibm-to-acquire-datastax,-deepening-watsonx-capabilities-and-addressing-generative-ai-data-needs-for-the-enterprise)。中立性本身成为采购标准。
4. **企业支出从试点转向治理与规模化。** Dify 宣称 280 家以上企业客户并公开 SOC 2、ISO 27001 与 GDPR 合规页面 [来源](https://dify.ai/blog/dify-achieves-soc-2-iso-27001-gdpr-compliance-for-the-second-year-running)，LangChain 在 2026-11-13 官方博客宣布 3 亿美元 C 轮、估值 30 亿美元，并称 LangSmith 有 7,000 家以上组织使用 [来源](https://www.langchain.com/blog/series-c)；这是厂商公告与自述口径，未经独立审计，早期报告对该估值存在分歧。资本与客户正在奖励“平台+治理”，而不是单点库。
5. **成本压力要求可审计的路由与预算。** 同一基准任务在不同模型与 harness 组合下的 token 成本相差数倍 [来源](https://www.tbench.ai/)；按秒沙箱、按 units trace、按 token 推理的混合计费让单位经济难以归因。预算、配额、缓存隔离与钉选评测成为刚需。
6. **主权与合规采购窗口打开。** FedRAMP 2026 年规则与 20x 流程正在重构评估与授权路径 [来源](https://www.fedramp.gov/2026/)，CMMC 规则进入国防工业链合同 [来源](https://www.federalregister.gov/api/v1/documents/2024-22905.json)；中国对生成式 AI 服务、内容标识与数据跨境流动分别规定了备案评估、显式与隐式标识、以及数据出境路径 [来源](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)[来源](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm)[来源](https://www.gov.cn/gongbao/2024/issue_11366/202405/content_6954192.html)。这些要求天然需要中立的模型与 harness 治理层。
