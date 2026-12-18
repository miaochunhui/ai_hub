---
title: AIHub 详细：竞品分析 · 表 15（2/5）
lead: 直接生态与潜在平台：Glean、Writer、Sierra、LangChain/LangGraph/LangSmith、Scale AI/SWE-bench Pro；Hugging Face/ModelScope、云厂商/SI/安全厂商、中国模型与云平台。
description: 直接生态与潜在平台：Glean、Writer、Sierra、LangChain/LangGraph/LangSmith、Scale AI/SWE-bench Pro；Hugging Face/ModelScope、云厂商/SI/安全厂商、中国模型与云平台。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回竞品格局总览](../index.html) · [竞品分析](../../index.html)

### 表 15（2/5）：竞品格局

| 类型 | 代表 | 能力定位 | 公开价格锚 | 优势 | 劣势或结构风险 | AIHub 关系 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 直接 | Glean | 企业搜索、连接器、权限感知知识与 agents，客户云单租户托管 | seat 加 Model Hub 用量；无公开 seat 价格 [来源](https://docs.glean.com/glean-core-suite-pricing) | 连接器与企业上下文强 | 不是跨 harness 控制面；截至 2026-12-04 本轮未检索到 FedRAMP 公开证据 | 知识连接器可集成，治理层竞争 | [来源](https://docs.glean.com/get-started/prepare/about-deployment.md) |
| 直接 | Writer | 企业模型与 agent 平台，私有网络、BYOK、合规 | Palmyra X6 为每百万 token 输入 2 美元、输出 8 美元 [来源](https://dev.writer.com/home/pricing.md) | 模型加平台打包，企业部署选项 | 模型绑定，跨 harness 评测有限 | 模型供应商兼平台，可作为模型与合规伙伴 | [来源](https://dev.writer.com/home/private-endpoints.md) |
| 直接 | Sierra | 客服与销售结果型 agent，按约定 outcome 收费 | 无公开单价，只对约定结果收费 [来源](https://sierra.ai/blog/outcome-based-pricing-for-ai-agents) | 结果计费与客服场景验证 | 场景聚焦，平台闭环 | 结果计量与评测方法参考；在企业代理场景合作或竞争 | [来源](https://sierra.ai/blog/series-f-30b) |
| 直接 | LangChain、LangGraph 与 LangSmith | 框架、状态图运行时、观测与部署控制面 | LangSmith Plus 39 美元每席位每月起，Enterprise 询价 [来源](https://www.langchain.com/pricing) | 开发者生态与框架采用强 | 以 LangChain 生态为中心，自托管治理与企业中立性弱 | 适配 LangGraph，治理与跨框架评测竞争 | [来源](https://www.langchain.com/blog/series-c) |
| 直接 | Scale AI 与 SWE-bench Pro | 评测、数据、模型与政府项目；公开与私有软件工程基准 | 无公开评测标价，企业与政府合同 | 评测品牌、数据与政府关系 | 评测与方法中立性受商业模式影响 | 私有评测与企业评测预算竞争，可采购任务或联合研究 | [来源](https://scale.com/blog/swe-bench-pro) |
| 潜在 | Hugging Face 与 ModelScope | 模型与数据集目录、模型定义、推理与托管入口 | Hugging Face Pro 9 美元每月，Team 20 美元每用户每月，Enterprise 50 美元每用户每月（官方页索引口径）[来源](https://huggingface.co/pricing) | 模型分发与元数据生态 | 目录不是治理层；被收购或平台整合风险 | 双源目录合作与兼容，不依赖单一 Hub | [来源](https://github.com/huggingface/transformers) |
| 潜在 | 云厂商、系统集成商与安全厂商 | 把身份、网关、观测、沙箱与合规打包进云或安全平台 | 各自合同与用量计价，未统一 | 渠道、认证与客户关系 | 中立性弱、跨云差、创新受产品线约束 | 渠道合作与互补，保持可迁移 | [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 潜在 | 中国企业模型与云平台 | 模型、云、私有化与办公生态入口，部分提供模型评测或网关 | 多为定制报价或按云资源计费 | 本地渠道、私有化与价格 | 跨模型中立治理与国际互操作弱，合规义务需本地核验 | 中国区可作为渠道与后端，治理证据层竞争 | [来源](https://github.com/QwenLM/Qwen3.8) |

**表注：** 本页为表 15 分页展示；完整证据等级、价格口径与四控制面产品补充口径见[竞品格局总览](../index.html)；各单元格来源链接随行保留。
