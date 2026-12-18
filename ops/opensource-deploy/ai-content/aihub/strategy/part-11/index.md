---
title: AIHub 详细：战略与市场 · 6.3 toM：军方与国防工业链（续）
lead: 6.3 toM：军方与国防工业链（续）
description: 6.3 toM：军方与国防工业链（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

美国市场需要区分联邦民用评估与国防影响级别：FedRAMP、DoD IL 与 ATO 并行而非互替，DoD IL 无统一公开费率 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf)；CMMC 2.0 将 Level 1 自评、Level 2 自评与 C3PAO 评估、Level 3 DIBCAC 分级，DoD 估计 8,350 家中大型实体需要 Level 2 C3PAO 评估 [来源](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)。欧盟 AI Act 对专用于军事、国防或国家安全的系统不适用，但民用政府与高风险用途仍受约束 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)；欧盟防务资金包括 EDF 2021 至 2027 年近 73 亿欧元与 EDIP 2025 至 2027 年 15 亿欧元 grants [来源](https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en)。亚太与海湾的公开预算增长与本地化率目标提供背景，但不构成对具体采购的预测：韩国 2026 国防预算 65.9 万亿韩元、约 448 亿美元、同比 7.5% [来源](https://m-en.yna.co.kr/view/AEN20251203005000315)；沙特军事支出本地化率目标 2030 年超过 50% [来源](https://www.spa.gov.sa/N2710019)。

商业上，toM 采用“合规先行、伙伴优先、主权交付”的路线：不与主承包商争客户关系；提供可嵌入的治理与评测模块；支持气隙、离线升级、供应链证据与多级隔离；合同包含出口分类、最终用途限制、人员访问与数据删除条款；销售周期按 12 至 24 个月规划，现金流不依赖单一政府大单。

### 6.4 toB：企业与受监管行业

toB 客户已经购买或试用多个模型与平台，但缺少统一的组合评测、成本归因与治理证据。企业失败率高并非模型不可用，而是价值不清、集成复杂、权限与数据风险、成本失控。IDC 样本中仅 5% 全企业采用 AI，46% 仍处试点 [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html)；Gartner 多项预测指向 POC 淘汰率高企 [来源](https://www.gartner.com/en/articles/genai-project-failure)。同时，大厂平台把 identity、gateway、observability 内建为闭环：Microsoft Copilot Studio 采用 credits [来源](https://learn.microsoft.com/zh-cn/microsoft-copilot-studio/billing-licensing)，AWS AgentCore 按资源与调用计费 [来源](https://aws.amazon.com/cn/bedrock/agentcore/pricing/)，Salesforce Agentforce 使用 Flex Credits [来源](https://www.salesforce.com/agentforce/pricing/)，OpenAI 与 Anthropic 采用席位加用量。企业客户并不缺工具，缺的是跨工具的独立证据与可迁移性。

AIHub 的 toB 进入策略是“先解决一个可量化痛点，再扩展到治理平台”：从模型×harness 评测与成本归因切入，连接现有网关、观测与 CI/CD，不要求客户替换平台；用钉选评测模式给出可复现报告；用私有任务集证明业务收益；再销售 SSO、RBAC、审计、沙箱、数据驻留与策略路由。销售前必须完成 controller 与 processor 角色、DPA、子处理者、SCC 或 DPF 传输机制、DPIA 与客户所在州或国家隐私法核对；医疗 PHI 只有签署 BAA 并满足安全规则控制后才处理；模型与 API 默认 BYOK 直签，不把 provider 转售与白标当作默认能力。优先行业为软件与互联网、金融、专业服务、制造与医疗等已有 AI 治理预算的领域；强监管行业先做 VPC 或 BYOC，不承诺未满足的认证。
