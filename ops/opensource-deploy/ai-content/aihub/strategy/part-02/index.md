---
title: AIHub 详细：战略与市场 · 表 1：AIHub 核心基线与规划目标（口径：除标注来源的市场锚点外，均为 2026-12-04 设定的自下而上规划假设，不是事实或承诺）（续）
lead: 表 1：AIHub 核心基线与规划目标（口径：除标注来源的市场锚点外，均为 2026-12-04 设定的自下而上规划假设，不是事实或承诺）（续）
description: 表 1：AIHub 核心基线与规划目标（口径：除标注来源的市场锚点外，均为 2026-12-04 设定的自下而上规划假设，不是事实或承诺）（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 1（续）**

| 维度 | 规划基线 | 口径与说明 |
| --- | --- | --- |
| 基准情景综合毛利率 | 55% 升至 71% | 客群桥 71.4%，模型采用 71.0% 留 0.4 个百分点未分配成本缓冲；直接成本含托管、沙箱与评测算力、第三方许可与交付支持 |
| 基准情景 2031 年经营利润 | EBITDA 129 万美元 | 71% 毛利率乘收入 4,125 万美元减运营费用 2,800 万美元；未计股权激励、所得税、VAT/GST 与间接税，资本开支按收入 2% 计 |
| 基准情景外部资金需求 | 4,000 万美元（最低测算 3,900 万美元加流动性缓冲） | 最大累计自由现金流缺口 3,218 万美元乘 1.2 得 3,861 万美元并向上取整；分期计划增加流动性缓冲，保证未来 12 个月净烧钱覆盖 |
| 2031 年混合 ARPU | 16.5 万美元每年 | 收入除以付费账户；toB 团队版与大型政企合同混合结果 |
| 2031 年基准收入结构 | toB 约 50%，toG 约 28%，toM 约 12%，OEM 约 10%；toC 不进入模型收入 | 规划结构假设；toC 以开源与开发者漏斗为主，不计经常性收入；不代表已签合同 |
| 期末团队规模 | 2027 年 28 人，2031 年 118 人 | 年末人数；研发、产品、评测、安全、销售、交付与职能合计 |
| 可替换承诺 | 在受测矩阵与合同 SLA 内可替换、导出与回滚；闭源 API 限制明确标注 | 不承诺消除供应商依赖；提供迁移与回滚 SLA、数据与证据导出；依赖清单与条款变更监控 |
| 2027 年目标 | V1 GA，企业治理版可售，8 个经复测 harness 适配器，SOC 2 Type I 审计完成并取得报告 | 规划目标；审计与认证结论由外部机构出具 |
| 2028 年目标 | SOC 2 Type II、ISO 27001，完成中国等保三级测评（系统测评，不是产品版本）与适用上市义务 | 审计报告、测评报告与法律意见为准 |
| 2029 至 2031 年目标 | 推进 FedRAMP 20x 目标 Class 授权（如适用）与 CMMC 评估，维持并扩展认证、评估与持续监控 | readiness 不等于 authorization；授权、证书与测评结果以主管机构为准 |

**为什么现在是窗口期。** 一方面，模型与 harness 两侧都在快速商品化：模型网关项目提供 100 个以上 provider 的统一入口 [来源](https://docs.litellm.ai/docs/enterprise)，编码智能体、编排框架与企业平台大量涌现；标准化让“可替换”第一次具备工程可行性。另一方面，独立基础设施正在被并购或绑定：ClickHouse 于 2026-01-16 宣布 4 亿美元 D 轮并收购 Langfuse [来源](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)，Promptfoo 宣布将被 OpenAI 收购（交割待惯常条件满足，未见完成公告）[来源](https://www.promptfoo.dev/blog/promptfoo-joining-openai/)，Palo Alto Networks 完成对 Portkey 的收购 [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/)，Stripe 宣布收购 OpenRouter [来源](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter)。买方正在失去中立的选型与证据层，这正是 AIHub 的位置。

**商业计划的底层判断。** 通用代理、通用 trace 视图、通用低代码画布和单一模型榜单都会继续商品化；难以商品化的是“特定模型×特定 harness×特定任务与合规约束”的可复现实证。AIHub 把预算集中在四件事：跨组合评测与证据库、harness 适配与运行契约、企业治理与主权部署、可信分发与合规。市场锚点与测算口径见表 2，财务推导见表 30 与表 31。

## 2 问题、市场窗口与 Why now

### 2.1 五类结构性问题

**模型侧：同名不同物，能力与许可不可比。** 一个模型字符串背后至少有 provider、模型版本、权重版本、上下文长度、工具调用、推理模式、量化方式、区域端点、价格与许可证八个变量。开放权重模型的代码许可与权重许可常常不同：例如 Gemma 4 已改为 Apache-2.0 [来源](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)，而旧版 Gemma 权重仍受 Gemma Terms 与禁止用途政策约束 [来源](https://gemma.ai/resources/terms.md)，Llama 4 使用自定义社区许可并设置月活阈值 [来源](https://dev.meta.ai/llama/llama4/license)。模型目录规模继续膨胀，能力发现、版本谱系与许可元数据却没有同步强类型化。

**harness 侧：权限、状态、工具与遥测语义不统一。** 编码智能体、编排框架、低代码平台与运行时对“子智能体、审批、工具权限、checkpoint、沙箱、上下文压缩”的实现各不相同。MCP 标准化了工具面，A2A 标准化了跨智能体委派，ACP 标准化了编辑器与 agent 的交互，AG-UI 标准化了前端事件流，但权限模型、审批语义、状态恢复和遥测字段仍由各 harness 自定 [来源](https://docs.ag-ui.com/spec/1.0/index.md)。因此“换一个 harness”往往意味着重写权限、审计与评测，而不是改一个配置。
