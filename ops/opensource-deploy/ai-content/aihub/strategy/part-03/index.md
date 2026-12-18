---
title: AIHub 详细：战略与市场 · 2.1 五类结构性问题（续）
lead: 2.1 五类结构性问题（续）
description: 2.1 五类结构性问题（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**评测侧：排行榜给的是组合分，不是可迁移结论。** Terminal-Bench 4.1 排行榜按“模型+agent harness”报告解决率、token 与成本，例如 2026-12-04 抓取时 Copilot Fusion（max）搭配 GitHub Copilot 为 71.2%±2.9%、3.3B token、成本约 2,000 美元；Claude Code 搭配 Opus 5.5（max）为 65.8%±3.1%、8.0B token、成本约 4,700 美元 [来源](https://www.tbench.ai/)。这类数据说明组合差异和成本差异巨大，但不能直接外推为某个模型或某个 harness 的单独能力。SWE-bench Verified 是 500 题的人类验证子集 [来源](https://www.swebench.com/verified.html)，而 SWE-Bench Pro 试图提高真实性与抗污染 [来源](https://scale.com/blog/swe-bench-pro)。Sierra 的 tau2-bench 报告指出，智能体从独处模式转为与用户协作模式时，任务成功率最多下降 25 个点 [来源](https://sierra.ai/blog/benchmarking-agents-in-collaborative-real-world-scenarios)。RouterArena 用 8,400 条查询、42 个模型、9 个领域、44 个类别评估路由器，并同时看准确率、成本、最优性、稳健性与延迟 [来源](https://arxiv.org/html/2510.00202)。这些证据共同指向一个结论：只有把模型、harness、任务、环境与评分口径绑定，评测结果才可复现。

**采购侧：预算分散在模型、平台、安全、观测与集成。** 2026 年的定价锚点呈现明显的“按席位、按 trace、按沙箱秒、按事件量、按 token”混合计费：LangSmith Plus 为 39 美元每席位每月 [来源](https://www.langchain.com/pricing)，Langfuse 为 Core 29 美元每月、Pro 199 美元每月并按 units 超量计费 [来源](https://langfuse.com/pricing)，Helicone 为 Pro 79 美元每月、Team 799 美元每月 [来源](https://www.helicone.ai/pricing)，E2B 为 Pro 150 美元每月加按秒用量 [来源](https://e2b.dev/pricing)，Dify Cloud Professional 为 590 美元每 workspace 每年 [来源](https://dify.ai/pricing)。买方缺少一个跨供应商的统一预算、配额、审计与证据视图；采购正在从“买一个工具”转向“买可证明的治理结果”。

**合规侧：AI 治理、数据主权与出口管制同时收紧。** 欧盟 AI Act 的通用模型义务自 2025-08-02 适用，开源豁免有累积条件 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)。中国已形成生成式 AI 服务管理、内容标识、数据跨境、商用密码与两用物项出口管制的组合监管 [来源](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)。美国方面，BIS 于 2026-11-19 发布临时最终规则，撤回 AI 扩散规则并调整先进计算远程访问许可要求 [来源](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)；ITAR 对国防技术数据与云托管另有独立要求 [来源](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf)。合规不能再靠一张 Excel 清单，需要嵌入每一次模型与 harness 调用的策略与证据。

### 表 2：市场规模三档测算（口径：TAM 来自公开报告仅作上限；SAM/SOM 按目标组织数×可服务比例×付费率×ARPU 自下而上；组织数、比例、ARPU 均为规划假设）

| 项目 | 保守情景 | 基准情景 | 乐观情景 | 公式与来源口径 |
| --- | --- | --- | --- | --- |
| 2026 TAM 代理值 | 16.0 亿美元 | 17.8 亿美元 | 22.3 亿美元 | 17.8 亿美元乘调整系数 0.90、1.00、1.25；17.8 亿美元来自 Research and Markets 对 AI observability 市场 2026 年的摘要口径，覆盖 tracing、evaluation、guardrails、AI gateway、GPU telemetry 等 [来源](https://www.researchandmarkets.com/reports/6288408/ai-observability-market-global-forecast) |
| TAM 年增速 | 15.0% | 22.8% | 30.0% | 基准采用该报告 2026 至 2036 年复合增速 22.8%，保守与乐观为 AIHub 假设 |
