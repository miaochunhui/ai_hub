---
title: AIHub 详细：战略与市场
lead: 执行摘要、定义与边界、市场窗口、客群与竞品格局。
description: 执行摘要、定义与边界、市场窗口、客群与竞品格局。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 1 执行摘要与公司定位

AIHub 是一家独立第三方运营的公司，定位为模型供应商与 harness（智能体运行框架、编码智能体、编排框架、平台运行时）之上的中立控制面。使命是在受测组合矩阵与合同 SLA 内提供可验证的替换、导出与回滚，降低对单一模型或 harness 的依赖风险：把模型、harness、任务、工具协议、运行环境和治理策略作为可评测的条件维度，用同一套能力护照、组合评测、路由调度和治理证据，持续回答“哪个组合在什么约束下最可靠、最便宜、最合规”。AIHub 不训练基础模型，不做重资产 GPU 云，不交付 GPU 集群调度器或推理内核，不把自己绑定到单一 harness 或单一云；核心资产是受测组合的复演证据、可迁移运行契约与可审计治理控制面。闭源 API 无法提供权重哈希、固定 revision 或本地权重时，护照明确标为不适用，结论只覆盖已测矩阵并带失效期。

**商业切入点。** 企业已经同时拥有多个模型入口、多个编码智能体和多个编排框架，但采购、研发、安全、合规各自维护一套清单，模型名、harness 版本、协议能力、工具权限与数据驻留无法对齐。协议标准化提供了可插拔的技术底座：MCP 2026-07-28 规范改为无状态请求模型并强化授权与缓存语义 [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/)，A2A v1.0 于 2026-03-12 冻结并于 2026-08-17 迁入 Agentic AI Foundation（AAIF）[来源](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients)，编辑器与 harness 的 ACP Registry 于 2026-01-28 上线 [来源](https://zed.dev/blog/acp-registry)，OpenTelemetry 把 GenAI 语义约定迁入独立仓库 [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。标准越成熟，组合数量越爆炸；组合数量越爆炸，中立评测与治理越稀缺。

**核心策略。** 第一，开源核心协议与适配器，降低采用门槛并保持可迁移；第二，以“能力护照+一致性测试+组合评测”形成可验证证据，而不是做又一个通用网关或 trace 界面；第三，用企业治理、主权部署、认证与长期支持变现；第四，优先采用成熟开源组件（网关、持久执行、可观测、沙箱、推理引擎），只在模型×harness 语义层自建；第五，toG/toM/toB/toC 分层包装与销售，toM 仅做公开合法的商业与合规分析，不涉及战术、涉密或敏感采购细节。

### 表 1：AIHub 核心基线与规划目标（口径：除标注来源的市场锚点外，均为 2026-12-04 设定的自下而上规划假设，不是事实或承诺）

| 维度 | 规划基线 | 口径与说明 |
| --- | --- | --- |
| 公司形态 | 独立第三方软件与控制面公司 | 不训练基础模型，不做 GPU 重资产云，不与单一模型或 harness 厂商排他绑定 |
| 产品形态 | 开源核心、企业版、托管云、主权版、OEM | 开源核心采用宽松许可；企业治理与主权交付收费；具体边界见表 21 |
| 版本节奏 | MVP 2027-Q2，V1 2027-Q4，V2 2028-Q4 | 规划里程碑；验收口径见表 9 至表 12 |
| 基准情景付费客户 | 2027 年 10 家增至 2031 年 250 家 | 付费计费主体去重；不含免费社区用户；客户数×ARPU 得收入 |
| 基准情景收入 | 2027 年 85 万美元增至 2031 年 4,125 万美元 | 确认收入口径；2027 至 2031 年四年复合增速约 164%，属于高增长规划 |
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

**评测侧：排行榜给的是组合分，不是可迁移结论。** Terminal-Bench 4.1 排行榜按“模型+agent harness”报告解决率、token 与成本，例如 2026-12-04 抓取时 Copilot Fusion（max）搭配 GitHub Copilot 为 71.2%±2.9%、3.3B token、成本约 2,000 美元；Claude Code 搭配 Opus 5.5（max）为 65.8%±3.1%、8.0B token、成本约 4,700 美元 [来源](https://www.tbench.ai/)。这类数据说明组合差异和成本差异巨大，但不能直接外推为某个模型或某个 harness 的单独能力。SWE-bench Verified 是 500 题的人类验证子集 [来源](https://www.swebench.com/verified.html)，而 SWE-Bench Pro 试图提高真实性与抗污染 [来源](https://scale.com/blog/swe-bench-pro)。Sierra 的 tau2-bench 报告指出，智能体从独处模式转为与用户协作模式时，任务成功率最多下降 25 个点 [来源](https://sierra.ai/blog/benchmarking-agents-in-collaborative-real-world-scenarios)。RouterArena 用 8,400 条查询、42 个模型、9 个领域、44 个类别评估路由器，并同时看准确率、成本、最优性、稳健性与延迟 [来源](https://arxiv.org/html/2510.00202)。这些证据共同指向一个结论：只有把模型、harness、任务、环境与评分口径绑定，评测结果才可复现。

**采购侧：预算分散在模型、平台、安全、观测与集成。** 2026 年的定价锚点呈现明显的“按席位、按 trace、按沙箱秒、按事件量、按 token”混合计费：LangSmith Plus 为 39 美元每席位每月 [来源](https://www.langchain.com/pricing)，Langfuse 为 Core 29 美元每月、Pro 199 美元每月并按 units 超量计费 [来源](https://langfuse.com/pricing)，Helicone 为 Pro 79 美元每月、Team 799 美元每月 [来源](https://www.helicone.ai/pricing)，E2B 为 Pro 150 美元每月加按秒用量 [来源](https://e2b.dev/pricing)，Dify Cloud Professional 为 590 美元每 workspace 每年 [来源](https://dify.ai/pricing)。买方缺少一个跨供应商的统一预算、配额、审计与证据视图；采购正在从“买一个工具”转向“买可证明的治理结果”。

**合规侧：AI 治理、数据主权与出口管制同时收紧。** 欧盟 AI Act 的通用模型义务自 2025-08-02 适用，开源豁免有累积条件 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)。中国已形成生成式 AI 服务管理、内容标识、数据跨境、商用密码与两用物项出口管制的组合监管 [来源](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)。美国方面，BIS 于 2026-11-19 发布临时最终规则，撤回 AI 扩散规则并调整先进计算远程访问许可要求 [来源](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)；ITAR 对国防技术数据与云托管另有独立要求 [来源](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf)。合规不能再靠一张 Excel 清单，需要嵌入每一次模型与 harness 调用的策略与证据。

### 表 2：市场规模三档测算（口径：TAM 来自公开报告仅作上限；SAM/SOM 按目标组织数×可服务比例×付费率×ARPU 自下而上；组织数、比例、ARPU 均为规划假设）

| 项目 | 保守情景 | 基准情景 | 乐观情景 | 公式与来源口径 |
| --- | --- | --- | --- | --- |
| 2026 TAM 代理值 | 16.0 亿美元 | 17.8 亿美元 | 22.3 亿美元 | 17.8 亿美元乘调整系数 0.90、1.00、1.25；17.8 亿美元来自 Research and Markets 对 AI observability 市场 2026 年的摘要口径，覆盖 tracing、evaluation、guardrails、AI gateway、GPU telemetry 等 [来源](https://www.researchandmarkets.com/reports/6288408/ai-observability-market-global-forecast) |
| TAM 年增速 | 15.0% | 22.8% | 30.0% | 基准采用该报告 2026 至 2036 年复合增速 22.8%，保守与乐观为 AIHub 假设 |
| 2031 TAM 上限对照 | 32.2 亿美元 | 49.7 亿美元 | 82.6 亿美元 | 2026 代理值乘括号一加年增速的五次方；仅作上限 |
| 自下而上目标组织总数（假设） | 22,300 | 22,300 | 22,300 | 规划假设：toB 12,000、toG 8,000、toM 1,500、OEM 800；不是统计事实 |
| 可服务组织比例 | 20% | 30% | 40% | 规划假设，考虑监管、区域与渠道可达性 |
| 2031 可服务组织数 | 4,460 | 6,690 | 8,920 | 目标组织总数乘可服务比例 |
| 2031 付费渗透率（可服务组织内） | 2.5% | 3.7% | 4.5% | 规划假设，经漏斗与授权门槛校准 |
| 2031 混合 ARPU | 13.0 万美元 | 16.5 万美元 | 21.0 万美元 | 与表 30 情景 ARPU 一致 |
| 2031 自下而上 SAM（可服务组织×ARPU） | 5.80 亿美元 | 11.04 亿美元 | 18.73 亿美元 | 可服务组织数乘 ARPU；TAM 只作上限校验 |
| 2031 自下而上 SOM/收入目标 | 1,450 万美元 | 4,084 万美元 | 8,430 万美元 | 可服务组织数乘付费率乘 ARPU，按未舍入值计算；与表 30 收入 1,430、4,125、8,400 万美元差异约 1% 内 |
| 2031 TAM 上限校验 | 32.2 亿美元 | 49.7 亿美元 | 82.6 亿美元 | 公开报告口径的 TAM 上限，必须高于自下而上 SAM；TAM 不用于推导收入 |
| 相邻市场规模估计：政府与公共服务 AI | 不适用 | 2026 年 290.1 亿美元 | 不适用 | 第三方报告销售页口径，非政府预算、非 AIHub TAM；2025 至 2032 年复合增速 19.46%，2032 年 849.7 亿美元 [来源](https://www.giiresearch.com/report/ires2170820-ai-government-public-services-market-global.html) |
| 相邻市场规模估计：航空航天与国防 AI | 不适用 | 2026 年 296 亿美元 | 不适用 | 第三方报告销售页口径，非政府预算、非 AIHub TAM；2026 至 2033 年复合增速 9.9%，2033 年 572 亿美元，2025 年北美占 40% [来源](https://www.giiresearch.com/report/grvi2152376-ai-aerospace-defense-market-size-share-trends.html) |

**口径警告。** 表 2 的市场报告为单一研究机构或报告销售页摘要，未经独立审计，且 AI observability 的定义可能已覆盖 AI gateway，不能再把 LLM gateway 市场 2025 年 33.4 亿美元、2026 年 42.3 亿美元、年增速 26.7% 的第三方估计直接相加 [来源](https://www.researchandmarkets.com/reports/6231637/large-language-model-llm-gateway-platform)。因此 AIHub 不按 TAM 的固定比例做预算：TAM 只作公开报告上限与交叉校验；SAM/SOM 以可服务组织数乘付费率乘 ARPU 自下而上推导，组织总数、可服务比例与渗透率均为规划假设并在季度复核。所有中间量按未舍入值计算，显示值统一四舍五入；TAM 只采用 2026 至 2036 年的 22.8% 复合增速，不采用 2025 至 2026 的首年跳变，也不把相邻市场规模估计当预算或 SAM。

### 2.2 Why now 的六个触发因素

1. **协议在 2026 年完成第一轮收敛。** MCP 2026-07-28 移除会话握手、引入每请求元数据与可缓存列表，并把 Tasks、MCP Apps、Enterprise Managed Authorization 纳入扩展框架 [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/)；A2A v1.0 冻结并由 Linux Foundation 托管的 AAIF 治理 [来源](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year)；OpenTelemetry GenAI 语义约定进入独立仓库 [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。这使 AIHub 可以 adopt 标准、build 证据层，而不是自造协议。
2. **模型与 harness 的组合数量超过人工管理极限。** 模型目录、价格、版本、协议能力和许可证持续变化；harness 迭代更快。仅模型网关就有 20 个以上开源选择与多个闭源平台，功能高度重叠 [来源](https://docs.litellm.ai/docs/enterprise)。组合评测与能力注册成为瓶颈。
3. **独立中间层出现并购与绑定，买方需要第二来源。** 除 Langfuse、Promptfoo、Portkey 与 OpenRouter 等已发生或宣布的整合外，Agent 平台也出现整合：Workday 于 2025-08-14 宣布收购 Flowise [来源](https://newsroom.workday.com/2025-08-14-Workday-Acquires-Flowise,-Bringing-Powerful-AI-Agent-Builder-Capabilities-to-the-Workday-Platform)，Flowise 随后公布代码冻结、归档与 EOL 时间表 [来源](https://flowiseai.com/sunset)；IBM 宣布收购 DataStax 并继续支持 Langflow [来源](https://newsroom.ibm.com/2025-02-25-ibm-to-acquire-datastax,-deepening-watsonx-capabilities-and-addressing-generative-ai-data-needs-for-the-enterprise)。中立性本身成为采购标准。
4. **企业支出从试点转向治理与规模化。** Dify 宣称 280 家以上企业客户并公开 SOC 2、ISO 27001 与 GDPR 合规页面 [来源](https://dify.ai/blog/dify-achieves-soc-2-iso-27001-gdpr-compliance-for-the-second-year-running)，LangChain 在 2026-11-13 官方博客宣布 3 亿美元 C 轮、估值 30 亿美元，并称 LangSmith 有 7,000 家以上组织使用 [来源](https://www.langchain.com/blog/series-c)；这是厂商公告与自述口径，未经独立审计，早期报告对该估值存在分歧。资本与客户正在奖励“平台+治理”，而不是单点库。
5. **成本压力要求可审计的路由与预算。** 同一基准任务在不同模型与 harness 组合下的 token 成本相差数倍 [来源](https://www.tbench.ai/)；按秒沙箱、按 units trace、按 token 推理的混合计费让单位经济难以归因。预算、配额、缓存隔离与钉选评测成为刚需。
6. **主权与合规采购窗口打开。** FedRAMP 2026 年规则与 20x 流程正在重构评估与授权路径 [来源](https://www.fedramp.gov/2026/)，CMMC 规则进入国防工业链合同 [来源](https://www.federalregister.gov/api/v1/documents/2024-22905.json)；中国对生成式 AI 服务、内容标识与数据跨境流动分别规定了备案评估、显式与隐式标识、以及数据出境路径 [来源](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)[来源](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm)[来源](https://www.gov.cn/gongbao/2024/issue_11366/202405/content_6954192.html)。这些要求天然需要中立的模型与 harness 治理层。

## 3 AIHub 的定义、边界与条件交互模型

### 3.1 AIHub 是什么，不是什么

AIHub 是模型×harness 的条件交互控制面：模型与 harness 各自独立演进，AIHub 不把任何一方的内部实现当作自身产品；它维护二者的能力护照、组合评测、运行调度与治理证据。用形式化语言表达，一次可审计运行可写成六元组 `run = model × harness × task × protocol × environment × policy`。AIHub 为每个因子建立机器可读身份与版本，为组合建立可复现证据，为运行建立身份、预算、权限、审计与回滚。所谓“条件交互”，不是堆叠模型数量，也不假设模型与 harness 可加或独立；AIHub 不承诺消除对模型或 harness 供应商的依赖，只承诺在受测矩阵与合同 SLA 内提供可替换、可导出、可回滚的退出路径。未覆盖组合和未复跑结论只作探索；评测以配对实验、置信区间和预注册方法报告条件交互项与质量-成本前沿。

**AIHub 的四个核心功能。**

1. **能力发现。** 维护 canonical model ID 与 harness ID，记录版本、哈希、许可、协议能力、上下文、工具调用、推理模式、多模态、缓存、区域和价格；通过一致性探测验证声明，而不是相信模型卡或厂商营销。模型卡与权重许可经常不一致，必须逐制品归档 [来源](https://gemma.ai/resources/terms.md)。
2. **组合评测。** 把模型、harness、任务、工具协议和环境绑定为可复现实验；评测模式禁用自动回退、路由与共享缓存，记录实际 served model、协议版本与 harness 版本；对评分器进行校准并保留原始样本、trace 与成本。RouterArena 同时评估准确率、成本、最优性、稳健性与延迟，说明单看准确率会误导路由决策 [来源](https://arxiv.org/html/2510.00202)。
3. **路由与调度。** 按策略在质量、成本、延迟、区域、许可与安全约束下选择组合；区分“探索路由”和“钉选评测”两种模式；对长任务使用持久执行、检查点、人工审批、幂等与补偿；对不可信代码使用强隔离沙箱。路由决策必须可回放、可解释、可审计，而不是一个不可见的模型别名。
4. **治理与证据。** 统一身份、RBAC 与 ABAC、配额、密钥代理、内容与数据策略、审计日志、许可与 SBOM、模型卡与数据集卡、部署区域与认证证据；客户可以导出全部运行与评测证据，终止合同后仍可复核。

### 表 3：AIHub 定义与边界（口径：产品职责划分，2026-12-04 设定；不是对任何第三方的评价）

| 对象/层 | AIHub 负责 | AIHub 不承担 | 对外输出与证据 | 关键成功判据 |
| --- | --- | --- | --- | --- |
| 基础模型 | 模型注册、版本谱系、能力探测、许可与区域策略 | 训练基础模型、出售模型权重、承诺模型能力 | 能力护照、模型卡索引、版本退役提醒 | 在受测矩阵与合同 SLA 内替换不改受测接口；未测组合不承诺，闭源 API 哈希标 N/A |
| harness | 适配器、运行契约、权限映射、状态导出、回归测试 | 自研通用编码 IDE、通用低代码画布、替代所有 harness | 适配器一致性报告、运行 trace、状态与审批事件 | 切换至另一已验 harness 后任务成功率与成本可比较；不承诺跨 harness 状态迁移 |
| 模型网关 | 策略编排、评测钉选、成本归因、供应商治理 | 重写通用代理、价格战、基础 key 管理 | 路由决策日志、served model 证据、成本台账 | 不含 fallback 的评测模式可验证，成本可归因 |
| 沙箱 | 统一安全基线、多 runtime 调度、密钥代理、审计 | 重资产公有云沙箱算力、通用浏览器云 | 隔离级别证明、egress（出站网络） 与密钥策略、签名审计事件 | 不可信代码不触达宿主、租户与任务隔离 |
| 可观测 | 内部 canonical trace schema、证据存储、OTel 导出 | 通用 APM 或 trace UI 红海 | 跨模型跨 harness 的 trace、评测与回归报告 | trace 字段可映射 OTel，证据可签名导出 |
| 评测 | 私有任务集、评分器校准、线上到离线闭环 | 公共榜单运营、单一厂商营销排名 | 评测报告、置信区间、失败分类、复现包 | 相同输入与版本重复运行结果稳定 |
| 企业治理 | 身份、配额、策略、审计、数据驻留、许可合规 | 客户业务应用实施、行业流程外包 | 策略执行记录、合规证据包、SBOM 与许可清单 | 通过采购安全评审，权限与数据边界可证明 |
| 客户数据 | 处理与保护、导出、删除、区域驻留 | 默认用于训练、转售、跨租户共享 | 数据地图、DPA 子处理者清单、删除证明 | 默认不训练，客户可验证数据流向 |
| 应用层 | 提供 API、SDK、适配器与参考工作流 | 取代 Dify、Salesforce、ServiceNow 等业务平台 | 参考集成与验证连接器 | 不与应用平台争夺客户关系与行业流程 |
| 合规 | 证据自动化、控制映射、认证范围管理 | 替代审计机构、3PAO 或律师事务所 | OSCAL 证据、控制映射、评估包 | 认证结论由授权机构出具，AIHub 只提供证据 |

**边界原则。** AIHub 不参与模型排行榜营销，不把公共榜单分数当作 SLA；不提供规避制裁、出口管制或认证要求的方案；不在多租户产品中混放受控数据；不默认保存 prompt 与输出明文，客户可选择只存元数据、脱敏副本或加密证据。toM 相关内容仅限公开合法的商业与合规分析，聚焦软件工程效率、评测治理、供应链安全与授权环境中的合规部署，不讨论战术、武器化或敏感采购细节。

### 3.2 条件交互模型与能力护照

AIHub 把“模型可替换”和“harness 可替换”作为两个独立产品承诺。模型维度记录 provider、模型 ID、revision、权重哈希、量化、上下文、工具调用、推理开关、价格、许可证、地区可用性和数据政策；harness 维度记录名称、版本、任务循环、工具执行方式、子智能体、审批语义、checkpoint 后端、上下文压缩、沙箱依赖、权限模型与遥测字段。二者组合后再叠加任务类型、工具协议、运行环境与策略，形成条件交互实验空间。AIHub 不为每个组合保存一份人工文档，而是生成结构化能力护照并附带探测证据与时间戳。能力护照字段见表 7。

**评测方法分三层。** 第一层是硬约束一致性测试，验证协议入口、工具调用、流式输出、错误码、权限审批、取消与恢复；第二层是私有任务基准，按业务任务族评测成功率、成本、尾延迟、人工接管率与安全事件；第三层是生产影子流量与在线实验，使用历史 trace 重放或小流量对照，验证离线结论。实验设计采用分层抽样、成对比较与自适应分配，优先估计组合差异而不是追逐单一总分；每个报告包含样本量、置信区间、失败分类、模型与 harness 指纹、环境镜像 digest、随机种子与成本。LLM-as-judge 只作为可校准的信号，必须保留 judge 模型版本、提示模板、分数分布与人工抽检样本。

## 6 客户与场景：toG、toM、toB、toC

### 6.1 客群划分逻辑

AIHub 按采购主体、合规边界与部署形态划分客群，而不是按公司规模划分。toG 是政府与公共部门，核心变量是预算周期、采购载体、等级保护与认证；toM 是军方、国防机构与国防工业链，仅进行公开合法的商业与合规分析，核心变量是安全审查、出口管制、供应链与授权环境；toB 是企业与受监管行业，核心变量是 POC 到生产的转化、数据治理、单位成本与既有平台集成；toC 是开发者与个人，核心变量是开源体验、免费额度与自助转化。四类客群共享同一控制面与能力护照，但包装、合同、部署与证据包不同。

需求侧共同信号：IDC 对 2,920 名 CIO 的调查显示仅 5% 组织实现全企业 AI 采用、46% 处于早期或试点阶段、2025 年 AI 预算约为上年的 2.8 倍并接近 IT 预算的 20%，63% 偏好本地或混合部署 [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html)。Gartner 预测至少 30% 生成式 AI 项目在 2025 年底前于 POC 后被放弃，并在 2026 年文章中提到 50% 的观察口径 [来源](https://www.gartner.com/en/articles/genai-project-failure)，另预测超过 40% 的 agentic AI 项目将在 2027 年底前被取消 [来源](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)。数字来自厂商报告与二手转述，但方向一致：需求不是问题，从试点到可审计生产才是问题。

### 表 13：四类客群对比（口径：公开政策与市场事实加 AIHub 规划判断；toM 仅限公开合法商业与合规分析）

| 维度 | toG 政府与公共部门 | toM 军方与国防工业链 | toB 企业与受监管行业 | toC 开发者与个人 |
| --- | --- | --- | --- | --- |
| 买方与预算 | 信息化部门、数据局、政务云运营方、事业单位；财政与专项预算，受政府采购法约束；中国 2024 年全国政府采购规模 33,750.43 亿元 [来源](https://www.cnfin.com/hg-lb/detail/20251113/4334021_1.html) | 国防机构、军种项目办公室、国防工业主承包商与集成商；公开预算与项目化合同，例如 CDAO 与 DIU 的公开合同载体 [来源](https://www.diu.mil/latest/defense-innovation-unit-naval-surface-warfare-center-sign-memo-to-accelerate) | CIO、CTO、安全、数据与业务部门；IT、数据、AI 与安全预算；样本中 AI 预算约为上年 2.8 倍、接近 IT 预算 20% [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html) | 个人开发者、开源贡献者、初创团队；个人或团队信用卡支付，价格敏感 |
| 核心痛点 | 多供应商模型与 harness 无法统一评测；模型、数据与内容合规；采购要证明可迁移；离线与国产化运维 | 评估、认证与授权周期长；供应链与出口管制；多厂商集成；审计与数据隔离；不能锁定单一模型或 harness | 工具分散导致重复采购；POC 失败率高；成本不可归因；证据无法通过安全评审 | 工具碎片化；自建评测与沙箱成本高；需要免费、开放、可本地运行 |
| 采购与周期 | 政府采购、框架协议、集中采购、试点后立项；规划周期 9 至 15 个月 | 公开合同载体、原型合同、OTA 与项目办公室；规划 12 至 24 个月；通过伙伴进入 | 自助或销售驱动；团队版 1 至 2 个月，企业版 4 至 7 个月；安全评审更久 | 自助注册与开源下载，分钟级至数周 |
| 部署形态 | 政务云、私有云、本地、信创环境、气隙；等保与密评证据 | 授权云、政府云、客户本地或隔离环境；由持证伙伴交付并完成人员与出口审查 | SaaS、VPC、BYOC、本地；样本 63% 偏好本地或混合 [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html) | 本地 CLI、单机容器、免费云工作区 |
| 合规重点 | FedRAMP 20x 与 DoD IL/ATO、CMMC、SOC 2、ISO、等保、密评；生成式 AI 安全评估、算法备案、内容标识、PIPL 与数据出境、ICP 与增值电信、商用密码检测认证、涉密资质 | 上述适用项加 EAR、ITAR、OFAC 与 BIS 制裁筛查、最终用途、CMMC、FCL 与 classified 环境（无授权则排除）；评估与授权以主管机构为准 | SOC 2、ISO 27001、ISO 42001、GDPR 与 UK GDPR、DPA、SCC 或 DPF、HIPAA BAA（仅医疗）、DMCA 与 DSA 投诉、PIPL | 隐私政策、消费者条款、开源许可、社区行为准则；不承诺企业合规 |
| 渠道 | SI、政府采购目录、云市场、咨询与测评机构；美国可用 MAS、SEWP 等合同载体 [来源](https://sewp.nasa.gov/sewpv/) | 主承包商、国防 SI、评估与法律顾问、本地伙伴；欧盟可参与 EDF 与 EDIP 联合体 [来源](https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en) | 直销、云市场、SI、托管服务商、模型与平台联合方案 | 开源社区、文档、技术内容与开发者关系 |
| 典型用例 | 政务知识助手、跨部门文档处理、软件工程生产力、模型与 harness 统一评测、审计与合规证据 | 受控环境中的软件工程与测试、模型与工具评测、供应链安全、运维知识治理；不涉及战术或武器化分析 | 客服、研发、法务、金融合规、IT 运维、数据分析；跨模型路由、评测门禁、沙箱执行、审计 | 本地模型试验、编码助手对比、个人评测、学习与原型 |
| 产品包装 | Sovereign 加 Govern 加合规证据包，绑定本地部署与长期支持 | Sovereign 受控版，叠加出口与供应链证据；由伙伴集成，不直接承接涉密总包 | Team、Enterprise、Cloud；席位加用量加治理模块 | Core 免费开源；个人 Pro；团队版单独升级 |
| 价格锚与合同 | 平台许可加实施加年度支持；规划年合同 25 万至 75 万美元起 | 与 toG 类似但合规成本更高；规划年合同 30 万至 100 万美元起 | 团队版规划 2.16 万美元每年起；企业版 12 万美元每年起，典型 15 万至 25 万美元 | 免费；个人 Pro 规划 20 美元每月或 204 美元每年 |
| 成功指标 | 通过安全测评与采购评审；上线场景数；可迁移验证；审计通过率 | 授权环境验收；供应链与出口证据完整；伙伴交付验收；安全事件为零 | 生产场景转化率；每成功任务成本；部署周期；续约与净留存 | 激活率、周活、适配器贡献、社区问题解决时间 |
| 主要风险 | 评估与授权延迟、预算周期、区域保护、开源许可误用 | 出口管制、评估与授权延迟、地缘政治、伙伴依赖、敏感范围外溢 | 平台厂商内置治理、价格战、POC 失败、数据泄露 | 免费用户不转化、社区维护成本、滥用 |

### 6.2 toG：政府与公共部门

toG 的销售不是卖工具，而是卖“可被审计的生产能力”。美国联邦市场的路径在 2026 年进入 FedRAMP 20x 与 2026 规则体系：官方规则库由结构化数据生成，具体版本以页面实时值为准 [来源](https://www.fedramp.gov/2026/sources/rules/)；20x 使用 Class A 至 D，Class A 官方估计少于 2 个月且低于 1 万美元（前提是已有 SOC 2 Type II），Class B 为 3 至 6 个月约 10 万美元，Class C 为 6 至 12 个月约 20 万美元，Class D 尚未开放并计划 2027-08 前可用 [来源](https://demo.fedramp.gov/20x/)；20x Class 与 Low、Moderate、High 的对齐需按官方页面另行判断 [来源](https://www.fedramp.gov/2026/providers/start/class/)；Rev5 新申请在 2027-06-11 停止 [来源](https://www.fedramp.gov/notices/0020/)，self-hosted 与 hybrid 的 20x 规则仍在 Phase 4 开发，不能暗示已有授权路径。上述均为项目估计，readiness 不等于 authorization，且不含工程改造与持续监控成本。国防采购不能直接套用 FedRAMP：DoD IL 与 ATO 按 RMF 与连接审批流程，公开资料没有统一固定时长与费率 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf)；CMMC 2.0 规则 89 FR 83092 于 2024-12-16 生效 [来源](https://www.federalregister.gov/api/v1/documents/2024-22905.json)，DFARS 条款 90 FR 43560 于 2025-11-10 生效 [来源](https://www.federalregister.gov/api/v1/documents/2025-17359.json)。

中国 toG 的门槛是组合式的。政府采购规模大但竞争充分，2024 年全国政府采购 33,750.43 亿元 [来源](https://www.cnfin.com/hg-lb/detail/20251113/4334021_1.html)；政务 AI 项目通常由本地集成商或研究机构中标，平台商以产品供货或分包参与。网络安全等级保护基本要求为国家标准 GB/T 22239-2019，测评对象是网络与信息系统，不是可售软件的“等保三级版本” [来源](https://std.samr.gov.cn/gb/search/gbDetailedCNF?id=88F4E6DA63434198E05397BE0A0ADE2D)；商用密码应用安全性评估要求方案阶段、运行前评估与投运后每年至少一次，报告 30 日内备案 [来源](https://www.gov.cn/zhengce/202501/content_6997433.htm)；涉密信息系统集成资质分甲级与乙级，并对境内成立年限、人员国籍与外资比例提出限制 [来源](https://www.gov.cn/gongbao/content/2021/content_5595928.htm)；数据跨境按阈值选择安全评估、标准合同或认证 [来源](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm)。

**中国上市前置合规门（先于任何面向公众的服务上线）。** 判定 AIHub 是服务提供者、分发平台还是纯软件供应商，并在合同中分配运营者义务；判定 ICP、增值电信与 EDI 等许可或备案要求；若面向公众提供生成式 AI 服务，按要求完成安全评估与算法备案（具舆论属性或社会动员能力时尤需）[来源](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)；实现显式与隐式内容标识、API 元数据标识及分发核验 [来源](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm)；按 PIPL 完成个人信息保护影响评估、合法性基础、境内存储与数据出境路径；按商用密码管理条例完成产品检测认证、销售与进出口许可判定，密评只针对商用密码应用，不等同于产品认证 [来源](https://www.gov.cn/zhengce/content/202305/content_6875927.htm)；等保与密评不能替代安全评估、算法备案、内容标识、数据出境与电信许可。若仅交付私有化软件，合同必须将公众服务运营者义务、内容审核、投诉与事件报告明确传递给客户或持证伙伴，并保留境内实体或代表与数据本地化安排。

AIHub 的 toG 包装以“主权版加证据包”为核心：支持客户云、本地与气隙，提供 OSCAL 控制映射、SBOM、模型卡、评测报告与审计导出，配合 SI 完成等保测评、密评、信创适配与安全可靠测评；不与 SI 争总包，不承诺未取得的认证或授权；以 FedRAMP 20x readiness 与持续监控证据切入联邦民用客户，在取得适用 Class 授权后才销售对应服务；通过 CMMC 证据与 SBOM 管理切入国防供应链，通过持证伙伴进入涉密领域。

### 6.3 toM：军方与国防工业链

toM 的商业分析严格限定在公开合法范围：只讨论公开预算、合规采购、认证、供应链安全、软件工程与评测治理等通用能力，不提供战术、武器化、目标选择、涉密系统或非公开采购细节。该客群的价值在于“受控环境中的模型×harness 治理”：多供应商模型与 harness 统一评测、离线沙箱、供应链与许可证据、审计、环境隔离与可迁移性。买方通常不是单一部门，而是项目办公室、国防工业主承包商、系统集成商与合规顾问的组合；AIHub 通过伙伴进入，不直接承接需要资质的总包。

**出口、制裁与 ITAR 前置（2027 年前完成，早于任何相关销售或远程支持）。** 建立书面出口合规计划：对软件、加密功能、模型与云服务做 EAR 管辖与 ECCN 分类、公开可得例外分析；对员工、承包商与客户访问做 deemed export 人员国籍与权限矩阵；对客户、最终用户、目的地与用途执行 OFAC SDN、BIS Consolidated Screening List、欧盟与英国制裁及被拒方筛查；对远程访问、区域账户、支持人员与支付渠道实施技术控制与合同条款；关注 BIS 2026-11-19 规则对先进计算远程访问的要求 [来源](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)。ITAR 只有在完成 DDTC 注册适用性判断、技术控制计划、US-person 访问控制与客户授权环境后才可处理相关技术数据；未取得设施与人员许可（FCL）前明确排除 classified 工作；普通多租户环境不处理国防技术数据 [来源](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf)。同时核查欧盟两用物项规则、中国两用物项出口管制条例与商用密码进出口要求；对国产加速卡与信创供应链同美国联邦/国防订单建立实体、构建链、数据与人员隔离，涉及受制裁主体或实体清单时单独法律意见，禁止混合部署。

美国市场需要区分联邦民用评估与国防影响级别：FedRAMP、DoD IL 与 ATO 并行而非互替，DoD IL 无统一公开费率 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf)；CMMC 2.0 将 Level 1 自评、Level 2 自评与 C3PAO 评估、Level 3 DIBCAC 分级，DoD 估计 8,350 家中大型实体需要 Level 2 C3PAO 评估 [来源](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)。欧盟 AI Act 对专用于军事、国防或国家安全的系统不适用，但民用政府与高风险用途仍受约束 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)；欧盟防务资金包括 EDF 2021 至 2027 年近 73 亿欧元与 EDIP 2025 至 2027 年 15 亿欧元 grants [来源](https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en)。亚太与海湾的公开预算增长与本地化率目标提供背景，但不构成对具体采购的预测：韩国 2026 国防预算 65.9 万亿韩元、约 448 亿美元、同比 7.5% [来源](https://m-en.yna.co.kr/view/AEN20251203005000315)；沙特军事支出本地化率目标 2030 年超过 50% [来源](https://www.spa.gov.sa/N2710019)。

商业上，toM 采用“合规先行、伙伴优先、主权交付”的路线：不与主承包商争客户关系；提供可嵌入的治理与评测模块；支持气隙、离线升级、供应链证据与多级隔离；合同包含出口分类、最终用途限制、人员访问与数据删除条款；销售周期按 12 至 24 个月规划，现金流不依赖单一政府大单。

### 6.4 toB：企业与受监管行业

toB 客户已经购买或试用多个模型与平台，但缺少统一的组合评测、成本归因与治理证据。企业失败率高并非模型不可用，而是价值不清、集成复杂、权限与数据风险、成本失控。IDC 样本中仅 5% 全企业采用 AI，46% 仍处试点 [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html)；Gartner 多项预测指向 POC 淘汰率高企 [来源](https://www.gartner.com/en/articles/genai-project-failure)。同时，大厂平台把 identity、gateway、observability 内建为闭环：Microsoft Copilot Studio 采用 credits [来源](https://learn.microsoft.com/zh-cn/microsoft-copilot-studio/billing-licensing)，AWS AgentCore 按资源与调用计费 [来源](https://aws.amazon.com/cn/bedrock/agentcore/pricing/)，Salesforce Agentforce 使用 Flex Credits [来源](https://www.salesforce.com/agentforce/pricing/)，OpenAI 与 Anthropic 采用席位加用量。企业客户并不缺工具，缺的是跨工具的独立证据与可迁移性。

AIHub 的 toB 进入策略是“先解决一个可量化痛点，再扩展到治理平台”：从模型×harness 评测与成本归因切入，连接现有网关、观测与 CI/CD，不要求客户替换平台；用钉选评测模式给出可复现报告；用私有任务集证明业务收益；再销售 SSO、RBAC、审计、沙箱、数据驻留与策略路由。销售前必须完成 controller 与 processor 角色、DPA、子处理者、SCC 或 DPF 传输机制、DPIA 与客户所在州或国家隐私法核对；医疗 PHI 只有签署 BAA 并满足安全规则控制后才处理；模型与 API 默认 BYOK 直签，不把 provider 转售与白标当作默认能力。优先行业为软件与互联网、金融、专业服务、制造与医疗等已有 AI 治理预算的领域；强监管行业先做 VPC 或 BYOC，不承诺未满足的认证。

### 6.5 toC：开发者与个人

toC 是开源采用与人才生态，不承担基准收入目标。个人开发者需要免费、可本地运行、透明的评测与沙箱工具；他们贡献适配器、任务集与缺陷修复，形成网络效应。AIHub Core 采用 Apache-2.0，本地单机可运行，个人 Pro 提供有限云端额度；团队版用于多人协作。价格参考：Ollama Pro 20 美元每月 [来源](https://ollama.com/pricing)，OpenHands Teams 500 美元每月含 10 个用户、额外每席位 50 美元每月 [来源](https://www.openhands.dev/pricing)，LangSmith Plus 39 美元每席位每月 [来源](https://www.langchain.com/pricing)。toC 条款包含接受使用政策、自动续费、退款与撤回权、投诉与内容举报渠道、隐私与数据删除说明，遵守适用消费者法；关键指标是激活、留存、适配器贡献和从个人到团队的转化。

### 表 14：客群产品包装、合同与试点设计（口径：AIHub 规划假设，价格与周期为内部建模输入，非公开报价）

| 客群 | 主推版本 | 合同结构 | 价格组成 | 试点设计与退出标准 | 数据与 SLA | 渠道 |
| --- | --- | --- | --- | --- | --- | --- |
| toG 中央政府 | Sovereign 加 Govern | 年度许可加实施加支持；联邦、国防与中国政务分合同模板与 flow-down 矩阵 | 平台许可、环境数、节点或用量、合规证据包、实施 | 90 天评测与合规试点；以安全测评、审计证据与两个上线场景为退出标准 | 本地数据、客户密钥、区域驻留、专属支持 | SI、咨询、测评机构、政府采购目录 |
| toG 地方政府 | Team 或 Sovereign 精简版 | 年度订阅加实施 | 部门席位数、场景数、部署环境 | 30 天快速评测；以上线时间与成本下降为退出标准 | 区域云或本地，标准 SLA | 云市场、区域 SI |
| toM 国防工业链 | Sovereign 受控版 | 多年合同或项目分包，含出口、用途、人员与数据条款 | 环境许可、离线支持、供应链证据、合规协作 | 授权环境验收；以安全审查、离线安装与审计为退出标准 | 气隙、离线更新、人员访问控制 | 主承包商、国防 SI、合规与法律顾问 |
| toB 大型企业 | Enterprise 加 Cloud | 年度订阅加用量，按年续约；DPA 与传输机制附件 | 平台费、席位数、用量、支持；实施服务独立 | 60 天双周迭代试点；以质量提升、成本下降、合规评审通过为退出标准 | VPC 或 BYOC，DPA，99.9% 目标 SLA | 直销、SI、云市场、模型厂商联合 |
| toB 中型企业 | Team 或 Enterprise 入门 | 月度或年度自助加销售协助 | 席位加用量；模型 API 默认 BYOK 直签 | 14 天自助试用；以首次评测报告与生产接入为退出标准 | 多租户 SaaS，标准 DPA | 产品自助、内容营销、伙伴 |
| toC 开发者 | Core 免费版与个人 Pro | 开源许可或消费者账户条款 | 免费；Pro 20 美元每月或 204 美元每年 | 自助激活；以完成首次评测为退出标准 | 社区支持，无企业 SLA | 开源社区、文档、开发者活动 |

**客群进入顺序。** 2027 年以 toB 设计与付费试点验证产品市场匹配，同时用开源社区建立 harness 适配器；2028 年以企业治理版和主权版进入 toG 与国防工业链伙伴项目；2029 至 2031 年按区域与行业复制，toC 始终作为采用漏斗与人才池。该顺序与财务模型的收入结构一致：toB 先贡献收入，toG 与 toM 在合规与授权完成后提升客单价，toC 不承担收入目标。

## 7 竞品格局、差异化定位与护城河

**本章结论。** AIHub 不替换 Orca、T3 Code、Multica、Paperclip 等控制面产品，而把它们作为工作区、任务、审批与运行入口的上游，用 adapter 将任务、身份、审批与预算事件归一为跨模型×harness 的能力证据与治理执行；产品侧 IDE、issue 看板与公司管理 UI 只做集成或伙伴连接（设计 N）。AIHub 的机会不是做更大的 agent 外壳，而是跨层的中立评测、强制执行、身份资源账本、上下文/技能契约与可导出证据。

**证据与引用口径。** 产品快照截至 2026-12-05（Asia/Shanghai）；表 15 存量价格锚沿用 2026-12-04 公开页面抓取，四控制面产品采用 2026-12-05 资料。A=官方规范、原始代码或固定提交、官方 API/release/LICENSE 原文等可直接复核；B=官方文档、博客或厂商自述，AIHub 未独立复现；C=可靠二手；N=未核验、推断或“本轮公开资料未发现”。四产品均未安装实测，无独立 benchmark；“未发现”只表示证据缺席，不等于能力不存在；无公开价格数字时不推断价格。部分 GitHub API/raw 请求遇到速率限制或超时，精确 star/发布时间、Multica 运行时与 packages/ee 边界、Paperclip tag 与 main 差异继续标 N。许可与商标摘要不是法律意见，具体以官方原文和专业意见为准；本页仅摘要与评论公开 https 资料，引用不代表背书、认证或合作，第三方名称、商标、文档、代码、权重、数据集与条款归各自权利人，不含第三方源码/权重/数据集或客户数据，链接为访问日快照。

### 7.1 竞争分层

AIHub 的竞争不是单一赛道，而是七个相邻层的组合：模型与平台巨头把 agent 运行与治理内建到云和套件；观测评测厂商向运行时延伸；模型网关把路由、预算与密钥商品化；低代码平台占据业务用户入口；沙箱与持久执行厂商提供底层能力；编码 harness 厂商直接掌握开发者工作流；控制面与协作产品把工作空间、任务、身份、审批和预算做成独立产品。前六层是 AIHub 现有的相邻竞争者与采用组件；第七层是本次补充深拆的 Orca、T3 Code、Multica、Paperclip。AIHub 的机会不在任何单层内部正面替换，而在跨层的中立控制面：把模型、harness、工具、沙箱、预算与证据统一起来，并允许每一层被替换。

第七层内部也不是同一类产品：Orca 是本地优先的 agent 开发环境与远程/移动控制面；T3 Code 是编码智能体的控制面而不是 harness；Multica 是人和 agent 共用的 issue/run 协作工作区；Paperclip 是公司级的组织、任务、预算与审批控制面（B，官方文档；A/B，许可证与源码元数据）。四家共同驱动 Claude Code、Codex、OpenCode、ACP agent 等已有执行供给，自身主要解决工作空间、状态、身份、协作、权限与人类可见性（B，官方文档；A/B，公开源码片段）。因此 AIHub 不做一个更大的 agent 外壳：产品侧 IDE、issue 看板与公司管理 UI 只做集成或伙伴连接，AIHub 专注跨模型×harness 的中立证据与治理控制面。

### 表 15：竞品格局（口径：存量平台价格为 2026-12-04 公开资料抓取，四控制面产品补充为 2026-12-05；产品机制/边界来自官方文档或固定源码（B/A），未发现项为 N；类型、关系与优劣为 AIHub 分析判断 N；同一行内断言分别标等级；无公开数字不推断，价格以合同为准）

| 类型 | 代表 | 能力定位 | 公开价格锚 | 优势 | 劣势或结构风险 | AIHub 关系 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 直接 | Microsoft Copilot Studio 与 Foundry | 企业 agent 构建、运行时、身份与治理，绑定 Azure 与 Microsoft 生态 | Copilot Studio 约 0.01 美元每 credit 的官方培训口径，预付包与折扣未统一核验 | 分发、身份、合规与企业采购强 | 云与套件绑定，跨模型跨 harness 证据有限，价格结构复杂 | 集成其模型与 agent，做中立治理层；不作为主替换目标 | [来源](https://learn.microsoft.com/en-us/training/modules/understand-economics-usage-based-ai/3-copilot-credits) |
| 直接 | Google Gemini Enterprise 与 ADK | 企业 agent 平台、模型、云与 Agent Runtime；GDC 气隙环境处于 IL6 临时授权范围，需逐产品核验（文档 Last reviewed 2026-04-20） | 版本与席位加用量，公开细节需按产品页核算 [来源](https://docs.cloud.google.cn/gemini/enterprise/docs/editions?hl=en) | 模型、云、数据与政府环境完整 | Google Cloud 绑定，跨供应商治理弱 | 多云客户中的可替换组件 | [来源](https://docs.cloud.google.cn/docs/security/compliance/il6-gdc-compliance-scope?hl=zh-cn) |
| 直接 | AWS Bedrock AgentCore | Agent Runtime、Gateway、Browser、Code Interpreter、Identity、Memory、Observability | V1 Runtime 每 vCPU 小时 0.0895 美元加内存每 GB 小时 0.00945 美元；V2 新 runtime 每 vCPU 小时 0.1276 美元、内存每 GB 小时 0.0169 美元（consumption），承诺基线 0.0997 与 0.0132 美元；Gateway 每千次调用 0.005 美元；us-east-1，2026-12-04，页面并列代际，以区域页为准 [来源](https://aws.amazon.com/cn/bedrock/agentcore/pricing/) | 云规模、合规范围与开发者熟悉度 | AWS 绑定，治理以自身服务为中心 | 作为运行后端与云渠道，治理层互补 | [来源](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/compliance-validation.html) |
| 直接 | Salesforce Agentforce 360 | CRM 数据、agent、工作流与结果计费，Trust Layer 做数据治理 | Flex Credits 500 美元每 10 万 credits，即 0.005 美元每 credit；Editions 按用户月费 [来源](https://www.salesforce.com/agentforce/pricing/) | 客户数据与业务流程深，渠道强 | 绑定 Salesforce 数据模型，跨 harness 与模型治理弱 | 在客户数据域合作，在独立治理域竞争 | [来源](https://www.salesforce.com/agentforce/pricing/) |
| 直接 | ServiceNow Now Assist 与 AI Control Tower | ITSM 工作流、agent、治理与主权云交付 | 未公开统一标价，按合同计量 | 企业流程与既有合同强；主权云区域布局 | 平台封闭，评测与模型中立性弱 | 连接器与治理集成，而非替换 ITSM | [来源](https://newsroom.servicenow.com/press-releases/details/2026/ServiceNow-Reports-Third-Quarter-2026-Financial-Results/default.aspx) |
| 直接 | Palantir AIP、Foundry 与 Apollo | 政府与国防数据平台、AI 应用、气隙与边缘部署 | 未公开统一标价，按年合同与 compute 计量；第三方单用例报价不采用 | 政府与国防集成、认证与交付深 | 封闭生态、价格与采购依赖强 | 在受监管环境学习其证据与交付，作为伙伴而非正面替代 | [来源](https://www.palantir.com/q3-2026-letter/en/) |
| 直接 | Glean | 企业搜索、连接器、权限感知知识与 agents，客户云单租户托管 | seat 加 Model Hub 用量；无公开 seat 价格 [来源](https://docs.glean.com/glean-core-suite-pricing) | 连接器与企业上下文强 | 不是跨 harness 控制面；截至 2026-12-04 本轮未检索到 FedRAMP 公开证据 | 知识连接器可集成，治理层竞争 | [来源](https://docs.glean.com/get-started/prepare/about-deployment.md) |
| 直接 | Writer | 企业模型与 agent 平台，私有网络、BYOK、合规 | Palmyra X6 为每百万 token 输入 2 美元、输出 8 美元 [来源](https://dev.writer.com/home/pricing.md) | 模型加平台打包，企业部署选项 | 模型绑定，跨 harness 评测有限 | 模型供应商兼平台，可作为模型与合规伙伴 | [来源](https://dev.writer.com/home/private-endpoints.md) |
| 直接 | Sierra | 客服与销售结果型 agent，按约定 outcome 收费 | 无公开单价，只对约定结果收费 [来源](https://sierra.ai/blog/outcome-based-pricing-for-ai-agents) | 结果计费与客服场景验证 | 场景聚焦，平台闭环 | 结果计量与评测方法参考；在企业代理场景合作或竞争 | [来源](https://sierra.ai/blog/series-f-30b) |
| 直接 | LangChain、LangGraph 与 LangSmith | 框架、状态图运行时、观测与部署控制面 | LangSmith Plus 39 美元每席位每月起，Enterprise 询价 [来源](https://www.langchain.com/pricing) | 开发者生态与框架采用强 | 以 LangChain 生态为中心，自托管治理与企业中立性弱 | 适配 LangGraph，治理与跨框架评测竞争 | [来源](https://www.langchain.com/blog/series-c) |
| 直接 | Scale AI 与 SWE-bench Pro | 评测、数据、模型与政府项目；公开与私有软件工程基准 | 无公开评测标价，企业与政府合同 | 评测品牌、数据与政府关系 | 评测与方法中立性受商业模式影响 | 私有评测与企业评测预算竞争，可采购任务或联合研究 | [来源](https://scale.com/blog/swe-bench-pro) |
| 间接 | LiteLLM | 开源模型网关、SDK、预算、密钥、路由与日志 | 社区版免费，企业版询价 [来源](https://docs.litellm.ai/docs/enterprise) | 100 家以上 provider、自托管与生态大 | 通用网关，缺 harness 语义与评测治理；供应链事件需加固 | 作为数据面采用，上层治理竞争 | [来源](https://www.litellm.ai/security) |
| 间接 | Portkey 与 Palo Alto Prisma AIRS | AI Gateway、路由、缓存、预算、guardrails 与安全平台 | 开源网关免费，商业与收购后价格未统一公开 | 安全厂商渠道与企业治理 | 被收购后的中立性与路线不确定 | 可选网关组件与企业安全合作 | [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 间接 | OpenRouter | 多模型聚合、统一计费、provider 路由与 Auto Router | 推理按供应商标价，Standard 平台费 5.5%，Business 8% [来源](https://openrouter.ai/pricing) | 模型覆盖与支付便利 | 闭源 SaaS，数据与供应商锁定，评测不可控 | 长尾模型与托管计费合作（其费率来自自身协议，不是 AIHub 收费依据），核心评测不依赖 | [来源](https://openrouter.ai/docs/guides/routing/routers/overview.md) |
| 间接 | Dify 与 Flowise | 低代码 AI 应用、工作流与知识平台 | Dify Cloud Professional 590 美元每 workspace 每年、Team 1,590 美元，页面提示 2026-12-14 可能调整 [来源](https://dify.ai/pricing)；Flowise 已宣布日落 [来源](https://flowiseai.com/sunset) | 快速搭建与社区规模 | 自定义许可限制多租户，平台锁定，缺跨 harness 评测 | 集成导入导出与企业治理，不重画布 | [来源](https://github.com/langgenius/dify/blob/552817f54cfae1fff62b582b6605ae96f0a465dc/LICENSE) |
| 间接 | Langfuse 与 ClickHouse | 开源 trace、评测、提示管理与网关，OTel 原生 | Hobby 免费；Core 29 美元每月；Pro 199 美元每月；超出 8 美元每 10 万 units [来源](https://langfuse.com/pricing) | OTel 生态、可自托管、社区强 | trace 为主，缺运行时强制执行与 harness 语义 | 作为可插拔观测后端，证据层自建 | [来源](https://langfuse.com/security) |
| 间接 | Braintrust | 评测、观测与实验平台，闭源 SaaS 加企业治理 | Starter 免费：1 GB 处理后数据，超出 4 美元每 GB；10k scores 超出 2.50 美元每千；14 天保留。Pro 249 美元每月：5 GB，超出 3 美元每 GB；50k scores 超出 1.50 美元每千；30 天保留加 0.50 美元每 GB 每月 [来源](https://www.braintrust.dev/pricing) | 评测体验与企业功能 | 闭源绑定，跨模型治理与私有部署有限 | 企业评测项目竞争，可作为结果后端合作 | [来源](https://www.braintrust.dev/pricing) |
| 间接 | Promptfoo | 开源评测、CI 回归、红队与安全测试 | Community 免费，含每月 10k red-team probes（评测功能不限）；Enterprise 询价 [来源](https://www.promptfoo.dev/pricing) | MIT、CI 友好、多模型 | 宣布将被 OpenAI 收购（交割待惯常条件）后的中立性需观察；非运行时治理 | 采用为评测执行器，与其潜在收购方保持距离 | [来源](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) [LICENSE](https://github.com/promptfoo/promptfoo/blob/0.127.0/LICENSE) |
| 间接 | Arize Phoenix 与 Arize AX | OTel 观测、评测、数据集与商业平台 | AX Pro 50 美元每月；Phoenix 开源但为 ELv2 [来源](https://arize.com/docs/ax/security-and-settings/pricing-and-usage.md) | 评测与 OTel 语义强 | ELv2 限制托管服务，商业闭源边界 | 仅在后端可替换与许可允许的范围采用 | [来源](https://github.com/Arize-ai/phoenix/blob/0e951c6c247209a3880b6a48408b3ec086a92c06/LICENSE) |
| 间接 | E2B、OpenSandbox 与 Cloudflare Sandbox | Agent 沙箱运行时与控制面，microVM、隔离、BYOC 或边缘 | E2B Pro 150 美元每月加按秒用量 [来源](https://e2b.dev/pricing)；Cloudflare Workers Paid 5 美元每月加容器用量 [来源](https://developers.cloudflare.com/containers/platform/pricing/index.md)；OpenSandbox 开源免费 [来源](https://www.linuxfoundation.org/press/agentic-ai-foundation-announces-four-new-projects-agent-skills-open-responses-openenv-and-opensandbox) | 隔离与容量能力成熟 | 缺评测路由与多租户治理；平台或锁定风险 | 作为运行后端与标准，安全控制面自建 | [来源](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/) |
| 间接 | Temporal、Argo 与 Kueue | Temporal 持久执行；Argo 与 Kueue 仅作 K8s 外部可选集成 | Temporal Cloud 每百万 actions 50 美元起 [来源](https://temporal.io/pricing) | 可靠性语义成熟 | Argo 与 Kueue 不是 AIHub 交付项；仅参考集成 | 仅采用 Temporal 作为可选内核；其他不交付 | [来源](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai) |
| 间接 | OpenHands、OpenCode、Cline、Goose、Qwen Code | 开源编码与通用 harness，含权限、MCP、子代理与部分沙箱 | OpenHands Teams 500 美元每月含 10 席，额外 50 美元每席 [来源](https://www.openhands.dev/pricing)；OpenCode Go 10 美元、Go Plus 40 美元每月 [来源](https://opencode.ai/console/go.md)；ClinePass 9.99 美元每月 [来源](https://docs.cline.bot/getting-started/clinepass.md) | 开源、迭代快、开发者体验强 | 薄 harness 商业难，安全边界不一致，能力碎片化 | 作为适配对象与执行引擎，治理层统一 | [来源](https://docs.openhands.dev/sdk/guides/security.md) |
| 间接 | Claude Code、Codex CLI、Gemini CLI 与 GitHub Copilot | 模型厂商垂直整合的编码 agent，模型加订阅加云闭环 | Claude 订阅与 API 按官网；Codex 包含在 ChatGPT 付费计划与 API 中 [来源](https://claude.com/pricing) | 模型、harness、分发一体化，体验强 | 模型锁定，权限与沙箱边界不一，企业跨供应商治理弱 | 作为首选 harness 适配对象，同时保持替代与审计 | [来源](https://code.claude.com/docs/en/sandboxing.md) |
| 潜在 | Hugging Face 与 ModelScope | 模型与数据集目录、模型定义、推理与托管入口 | Hugging Face Pro 9 美元每月，Team 20 美元每用户每月，Enterprise 50 美元每用户每月（官方页索引口径）[来源](https://huggingface.co/pricing) | 模型分发与元数据生态 | 目录不是治理层；被收购或平台整合风险 | 双源目录合作与兼容，不依赖单一 Hub | [来源](https://github.com/huggingface/transformers) |
| 潜在 | 云厂商、系统集成商与安全厂商 | 把身份、网关、观测、沙箱与合规打包进云或安全平台 | 各自合同与用量计价，未统一 | 渠道、认证与客户关系 | 中立性弱、跨云差、创新受产品线约束 | 渠道合作与互补，保持可迁移 | [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 潜在 | 中国企业模型与云平台 | 模型、云、私有化与办公生态入口，部分提供模型评测或网关 | 多为定制报价或按云资源计费 | 本地渠道、私有化与价格 | 跨模型中立治理与国际互操作弱，合规义务需本地核验 | 中国区可作为渠道与后端，治理证据层竞争 | [来源](https://github.com/QwenLM/Qwen3.8) |
| 间接 | 企业自建与开源拼装 | 用开源评估、观测、网关与沙箱自行拼装控制面 | 主要是人力与云成本 | 可完全自控、可定制 | 维护成本高、证据不统一、难通过独立审计 | AIHub 提供预集成治理与证据，而非要求替换现有组件 | [来源](https://docs.litellm.ai/docs/enterprise) |
| 相邻控制面 | Orca | 本地优先 agent 开发环境、worktree/session 工作空间与远程/移动控制面；驱动已有 CLI agent | 无公开数字；访问日 pricing 页面没有公开价格内容，Enterprise 联系销售（B/N） | 会话身份与 provenance、Run 作用域消息、Dispatch 生命周期权威、插件信任分级（B） | 默认 Full access；worktree 不是 OS 沙箱；部分规则是提示规则；bot 请求以 owner 账号权限执行（B/N） | 作为 agent IDE/工作空间上游接入与适配对象；注入统一身份、预算与证据；不复制 IDE | [docs](https://orca.dev/docs) [LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE) |
| 相邻控制面 | T3 Code | 编码智能体的控制面，不是 harness；通过 provider adapter 驱动已安装 agent | 未见公开订阅价格数字；provider 与云费用另计（B/N） | 事件溯源与 outbox、逐 RPC scope、DPoP/audience、handoff 预算、link fence（A/B） | 默认 Full access；环境隔离是 OS 用户不是沙箱；0.x 与 nightly、Labs 快速演进（A/B） | 作为会话/控制面 adapter 与 HITL 样本；采用事件与权限契约，不复制产品 schema 与 UI | [FAQ](https://t3.codes/docs/faq.md) [LICENSE](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/LICENSE) |
| 相邻控制面 | Multica | 人和 agent 共用的 issue/run 协作工作区，本机 daemon 或自托管/cloud | 无公开数字；pricing 页面无可读价格内容（soft-404），托管/嵌入与商业许可另议（B/N） | Issue/Run 分离、review 闸门、per-run 短 token、最小角色、通知去重与熔断（B/A） | daemon 继承用户权限、无 filesystem sandbox；默认 bypass/danger-full-access；不复制未明确授权代码/UI/EE（B/A） | 作为任务/通知/runtime adapter 集成；许可与 EE 原文见表 17，不复制看板与 UI | [docs](https://www.multica.ai/docs/how-multica-works) [LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE) |
| 相邻控制面 | Paperclip | 公司级组织、任务、预算、审批与连接器治理控制面 | 自托管且无需账号（[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述，B）；Cloud waitlist；无公开价格数字（B/N） | company 硬租户、responsible user、Ed25519 身份、execution policy、approval 状态机、三 scope 预算、connector 四闸、low-trust（A/B） | 预算按 recorded spend 判定、in-flight 可短暂超支；审批不见 payload hash/到期字段；企业 SSO/MFA/SCIM 当前文档未见；日志无防篡改证明（B/N） | 通过 REST/适配器集成任务、审批与预算证据；采用治理模式，不复制公司 OS；补预占/lease/fencing 与审批绑定 | [docs](https://docs.paperclip.ing/) [README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) [Terms](https://paperclip.ing/terms/) [LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE) |

**表 15 价格口径。** 存量行价格为 2026-12-04 公开页面或官方索引的标价；Orca、T3 Code、Multica、Paperclip 四个控制面产品为 2026-12-05 公开页面快照且无公开价格数字；均未含税，成交价以合同为准；AWS 按 us-east-1 区域和代际区分，Dify 页面提示 2026-12-14 调整，OpenRouter 费率来自其自身与 provider 的协议，不构成 AIHub 直接收费或转售的依据。

**相邻竞品说明。** TensorZero、NadirClaw、vLLM Semantic Router 等细分路由或评测项目归入模型路由或观测相邻层，不与本表模型数据面混同；能力与许可详见模型页引用来源。

### 7.2 四个控制面产品深拆

以下四个小节只摘录对 AIHub 有设计价值的机制与边界；标注 B 的行为来自官方文档或厂商自述，未由 AIHub 复现；标注 A 的内容可回到公开源码、固定提交、LICENSE、release 或 npm 元数据复核。所有产品均未在本文中安装实测，涉及运行时行为、性能与安全的结论保持 B/N。

**产品术语。** worktree 是同一仓库的独立 Git 工作树（可并行，但不是安全沙箱）；daemon 是本机常驻进程（继承运行账号权限）；provenance 是来源链（谁以什么身份从哪里发起）；provider 指产品接入的模型或编码智能体实现；CAS 是比较并交换；quarantine 是隔离区（输出先隔离、人工提升）；outbox 与投影见第 4.1 节，DPoP 见第 4.3 节。

**Orca：本地优先开发环境与远端/移动控制面**

- **定位与形态。** Orca 官方称其为 agent development environment：桌面端 macOS、Windows、Linux，加 iOS/Android companion；projects/worktrees 是核心工作单位，agent session 在 worktree 与 terminal 中运行；`orca serve` 或 Remote Orca Server 持有运行时，桌面、浏览器与手机作为客户端；SSH target 与 Cloud VM 是用户控制的执行目标，Orca 不售卖 VPS（B，[docs](https://orca.dev/docs)、[ways to run](https://orca.dev/docs/ways-to-run)、[remote servers](https://orca.dev/docs/remote-servers)）。许可文件为 MIT，版权行注明 Lovecast Inc.；站点品牌为 Stably AI，Terms 页面列出的主体、品牌关系及适用版本以原文与合同为准（A/B，[LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE)、[terms](https://orca.dev/terms)）。
- **任务与协作机制。** 官方 orchestration 文档定义 Run、Task、Dispatch、Message 与 Decision gate；Dispatch 是生命周期权威，worker_done 消息应同时带 taskId 与 dispatchId；除 @worktree 固定组外，消息组只解析发送者自身 Run 的 live Dispatches，无 Run 拒绝，worker_done 不用组地址；该编排仍是实验特性（B，[orchestration](https://orca.dev/docs/cli/orchestration)）。独立产品级公告/广播原语在本轮公开资料中未发现（N，不等于不存在）。
- **身份与权限边界。** managed agent session 有独立工具与身份 token；bots 可由 Slack、Linear、GitHub、邮件、日程与 chat 触发，并通过 proven identity 共享能力（B/PR 自述层，代码 diff 未核验）。但 bot 默认在 owner 的 agent 登录或账号下运行，Google 在线服务也以 owner 身份操作；Who can ask 主要约束聊天入口，event automation 与 webhook 是另外的触发路径；draft-only、merge-only-when-asked 等是提示规则而不是运行时强制（B，[bot security](https://orca.dev/docs/bots/security)、[connectors](https://orca.dev/docs/bots/connectors)）。权限模式含 Manual、Auto、Yolo，官方文档与支持资源显示默认 Full access，并会预填跳过审批/沙箱的参数；worktree 是并行与误伤边界，不是 OS 或容器沙箱（B，[agents supported](https://orca.dev/docs/agents/supported)、[agents sessions](https://orca.dev/docs/model/agents-sessions)）。
- **工具、插件与密钥风险。** 插件 manifest 把执行分为 data、declarative、sandboxed-ui、trusted-worker 等级并要求 capability consent，validator 与 kill list 存在，但社区审核不是安全认证；command MCP 的设置与环境变量在缺少系统 keychain 时可明文落盘，web MCP 加密（B，[plugin manifest](https://github.com/stablyai/orca/blob/v1.4.290/docs/reference/plugin-manifest.md)、[bot security](https://orca.dev/docs/bots/security)）。Artifacts 的公开链接可免登录查看，创建/更新/删除需登录，发布受设备级开关控制（Settings → Artifacts，仅人类可改；固定 tag v1.4.290 对新 profile 默认开启、旧 profile 保留原设置；关闭不删除既有链接）；Orca Cloud 未取走请求最多保留 1 天，webhook 调用正文等文本最多保留 7 天，不适合作为唯一消息总线或持久审计（B，[artifacts](https://orca.dev/docs/cli/reference#artifacts)、[settings](https://orca.dev/docs/settings#artifacts)、[v1.4.290 文档源](https://github.com/stablyai/orca/blob/v1.4.290/docs/site/content/docs/cli/reference.mdx#artifacts)、[retention](https://orca.dev/docs/bots/security#where-a-bot-runs-and-where-its-data-stays)）。
- **上下文与技能。** 未见自研 LLM 摘要器；/compact 按 agent 能力矩阵委托 provider（官方确认五家），context ring 只有 Claude，compactInstructions 仅见 PR 片段且本轮未核验；Rewind/Hand Off 与 hooks 是上下文与工作流辅助（B/N，[hooks and memory](https://orca.dev/docs/agents/hooks-memory)）。Skill 是薄 SKILL.md 跳板加与二进制版本匹配的 CLI 指南，share link 不可变、可撤销，但不删除已安装副本；发布需单独权限且默认关闭（B，[skills](https://orca.dev/docs/cli/skills)）。3KB hook 回灌见 PR 自述（B，未复现）；指南约 45KB 单行故障本轮未核验（N）。
- **对 AIHub 的意义。** 可借鉴 session 身份与 provenance、Run 作用域消息、Dispatch 生命周期、provider compaction/hook 能力声明、worktree/remote 资源亲和与插件信任分级；反向设计点是 per-tool/host/session scope、重放检测、worktree 与沙箱分离、凭据不进入环境或配置、chat/event/webhook 共用授权面、ACL 与撤回、Cloud 留存不充当审计。Orca 官方支持列表直接列出 DeepSeek Harness（A，文档列名；端到端 smoke 未做 N，[supported](https://orca.dev/docs/agents/supported)），适合作为 IDE/工作空间上游适配对象，不作为 AIHub 的 IDE 竞争产品。

**T3 Code：事件溯源式编码智能体控制面**

- **定位。** 官方 FAQ 明确 harness 是工具、执行循环与结果的组合，T3 Code 驱动已安装 harness，自身不是 harness；至少一个已安装且认证的 provider 才能开始 thread（B，[FAQ](https://t3.codes/docs/faq.md)）。当前官方 provider 列表包括 Claude Code、Codex、Grok Build、Google Antigravity、OpenCode、Kiro、Pi、Muse Code、fx 与任意 ACP agent；Cursor 集成已归入 Grok Build，不作为独立 provider（B，[providers ACP](https://t3.codes/docs/providers-acp.md)、[cursor](https://t3.codes/docs/cursor.md)）。
- **架构与状态真源。** server 独占 provider 进程、终端、Git、checkpoint、持久状态与项目文件；web、desktop、mobile 使用 typed RPC；Orchestrator 串行处理命令，EventSink 在同一事务提交事件、投影、命令收据与 outbox，EffectWorker 在提交后执行副作用并回灌命令；ack 表示意图提交不等于副作用完成，replay window 有界（A/B，[architecture](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/01_architecture.md)）。
- **权限与身份。** 四种权限模式为 Supervised、Auto-accept edits、Auto、Full access，默认 Full access；managed policy 只是上限，非法或未知策略键启动拒绝（B，[permission modes](https://t3.codes/docs/permission-modes.md)）。环境隔离边界是 OS 用户而不是 sandbox，full-scope session 近似 shell，filesystem:read 覆盖该 OS 用户全部可读文件（B/A，[SECURITY](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/SECURITY.md)）。身份侧使用 scoped session、DPoP 与短时 ticket、逐 RPC scope、MCP 独立 audience、guest HMAC 单 share、linkOrigin fence；scope 只能收窄，peer link 用 T3-Mode-Limit 向下交集（A/B，[environment auth](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/04_environment-auth.md)）。layout/setup 类命令要求精确文本审批并在执行前重读，受权限模式、policy 上限与 link fence 限制（B/A）。
- **任务、子代理与 MCP。** thread/turn 持久，settle、snooze、archive 是服务端状态，approval/question/error 可唤醒；queue 与 steer 表达排队与注入；delegate_task 支持 provider/model/worktree/linked machine，子权限不超过父，Stop 父会停子（B，[subagents](https://t3.codes/docs/subagents.md)）。MCP 是双向的：settings 注入服务端、外部 /mcp 走 OAuth，MCP events 支持 poll/stream/webhook，只读 MCP client 拒绝写工具（A/B，[tools](https://t3.codes/docs/tools.md)）。
- **上下文与 handoff。** T3 的 portable handoff 明确预算与取舍：T3CODE_CONTEXT_HANDOFF_TOKEN_CAP 默认 16000、范围 1024–64000，新 prompt 不截断，排除 reasoning、tool state 与 attachments，省略的历史由 thread-reading tool 按需读取；容量不足时自动新 provider session（B，[portable handoffs](https://t3.codes/docs/portable-handoffs.md)）。这提供了“有损但可回溯”的样本，但不是跨 harness 状态迁移标准。

- **T3 版本迁移边界。** V1→V2 迁移包含 thread 元数据、消息、时间戳与受支持附件（桌面首启另迁 stashed prompts、drafts、layout、theme）；不含 live provider session、旧 run、checkpoint/diff、工具活动、approval 与计划历史；V1 与 V2 不同步，但设置、附件与工作区文件保持共享；旧 state.sqlite 可备份后以只读方式查询（B，[thread migration](https://t3.codes/docs/thread-migration.md)）。
- **对 AIHub 的意义。** 可借鉴事件/命令/投影/outbox/收据的事务边界、provider capability 与 runtimePolicy、handoff 预算与可读原历史、逐 RPC scope/audience/link fence、snooze 与通知；不照抄默认 Full access、把 OS 用户当沙箱、设置文件明文密钥、把 Labs 当稳定能力、把调试 activity 当合规审计。AIHub 应把 T3 当作控制面 adapter 与 HITL 样本，而非重做 coding UI；ACP 可承接 agent，但具体 harness 的端到端可用性仍需 smoke（N）。

**Multica：issue/run 协作工作区**

- **模型与工作流。** Workspace→Project→Issue→Run：issue 是持久共享真源，run 是执行；run completed 不等于 done，默认进入 in_review 由人或集成收口；workflow step 绑定与陈旧写 409 等机制把状态机约束服务端化（B，[how it works](https://www.multica.ai/docs/how-multica-works)、[issues](https://www.multica.ai/docs/issues)）。
- **执行与隔离边界。** agent 运行在团队连接电脑的 daemon 上，继承 daemon 用户权限且没有 filesystem sandbox；也可经第三方 bridge，官方建议用专用用户、容器或 VM 兜底；standalone bridge 仍 PoC/单实例非 HA，另有 managed connection 模式（数据库锁 supervisor、journal 加密），二者成熟度分别标注；默认 Claude bypassPermissions、Codex danger-full-access，不能当作安全执行环境（B，[security model](https://www.multica.ai/docs/security-model)、[daemon runtimes](https://www.multica.ai/docs/daemon-runtimes)）。
- **身份与权限。** 角色为 owner、admin、member、guest；Access 分 Only me、workspace、specific，runtime 默认 private，private project 要求触发者与 agent owner 都在成员列表；每 run token 有效期不超过 24 小时，权限取 runtime owner、agent owner、触发者与 accountable member 的最低角色，敏感操作拒绝机器凭据（B，[agents](https://www.multica.ai/docs/agents)、[auth tokens](https://www.multica.ai/docs/auth-tokens)、[members roles](https://www.multica.ai/docs/members-roles)）。成员移除会级联停 runtime、归档 agent、取消未完成 run、暂停 autopilot 并清理授权（B）。
- **协作与通知。** 它不是通用消息总线：issue/comment mention 驱动 wakeup，@all 不含 agent，支持 /note、精确 mention UUID、squad leader、自触发防护与 handoff 限额；服务端 notification listener 有 subscriber/tier、actor 排除、issue/parent/project 去重、mention 单通知与系统事件抑制；人类有 Inbox，agent 无 inbox（B，源码可证部分 A，[mentioning agents](https://www.multica.ai/docs/mentioning-agents)、[squads](https://www.multica.ai/docs/squads)、[inbox](https://www.multica.ai/docs/inbox)）。
- **上下文、技能与工具。** 未见内置 LLM 摘要器（N，检索范围）；依赖 issue/comment 快照、provider session resume、context_overflow 新 session 与 CLI 的 --roots-only/--summary/--compact/--fields；skill/MCP 有优先级、per-run 配置与 receipt（B，[skills](https://www.multica.ai/docs/skills)）。官方 provider 列表含 31 个工具并列出 DeepSeek Harness，但需 dsh --profile multica --probe 与未上公共 npm 的 runtime bundle，接入前做供应链与端到端 smoke 评估（A/B/N，[providers](https://www.multica.ai/docs/providers)）。
- **对 AIHub 的意义。** 可借鉴 Issue/Run 分离、review 闸门、workflow 陈旧写冲突、per-run 最小角色 token、owner/Access/runtime/project 多交集、通知去重与循环熔断、skill receipt；反向设计其 daemon 权限继承、无沙箱、bypass/danger 默认与“云 bridge 即 HA”的误解。许可文件名为 Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；server/ee/LICENSE 为占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；许可名称、原文链接与权利边界以官方文件及法务确认，AIHub 不复制未明确授权代码/UI/EE（A，[LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE)、[licensing](https://multica.ai/licensing)）。

**Paperclip：公司级 agent 组织与治理控制面**

- **组织、任务与审批。** Company 是硬租户：agent、project、issue、approval、cost 与 asset 恰属一个 company，agent token 绑定 company；agent 有 org 树与四级 goals，org 只定义汇报与委派、不是授权系统；人类与 agent 共用角色/权限引擎，responsible user 约束每次 agent 写操作（B，[key concepts](https://docs.paperclip.ing/guides/welcome/key-concepts/)、[roles](https://docs.paperclip.ing/administration/roles-and-permissions/)）。Issue 走 backlog→todo→in_progress→in_review→done 及 blocked/cancelled，checkout 独占并对冲突返回 409；execution policy 在运行时阻止 executor 自行收口，审批类型与状态以 API 为准（pending、revision_requested、approved、rejected、cancelled；resubmitted 是动作而非状态），changes requested 只计 agent 轮次（默认 3，范围 1-50），到上限转 responsibleUserId（缺失时 createdBy）并粘滞；两者都缺失则不升级、继续由 executor 处理（B/A，[issues](https://docs.paperclip.ing/guides/day-to-day/issues/)、[execution policy](https://docs.paperclip.ing/guides/power/execution-policy/)、[approvals](https://docs.paperclip.ing/guides/day-to-day/approvals/)）。
- **身份。** 每个 agent 有持久 Ed25519 密钥对并可叠加 bearer API key/JWT；公钥 API 暴露 keyId 与 SPKI；私钥只在受支持的 managed runtime 下发并以 master key 加密；身份跨改名与模型变更保持不变，复制或导入产生新身份；旋转、撤销、导入导出与 KMS 生命周期仍需补齐（B/A，源码可复核，[agent identity](https://docs.paperclip.ing/guides/org/agent-identity/)）。认证有 local_trusted 与 authenticated 两种模式，前者依赖本机进程归因，平台无法归因时存在失败开放边界（B，[deployment modes](https://docs.paperclip.ing/reference/deploy/deployment-modes/)）。
- **预算与成本。** company 月、agent 月、project lifetime 三个 scope；80% 提示、100% 硬停；成本记录带 pricingProvenance、per-run reservation、未完成与未定价成本、结算超时事件、UTC 归零，预算调整仅 board 可做；硬停会暂停命中 scope 并阻断新工作、停止在途工作，但判定基于 recorded spend，且成本上报延迟/到 run 结束才上报会造成短暂超支，reservation 默认 0，因此不是原子的费用上限（B/A，[costs](https://docs.paperclip.ing/guides/day-to-day/costs/)）。
- **连接器与低信任。** Connector 有 connection、grant、agent access、action 四道闸；动作状态 Allowed、Ask first、Off，风险 read/write/destructive，destructiveHint 强制 destructive；Ask first 生成 action request，可 Allowed once 或生成可撤销的 trust rule；Gmail 只有 reviewed 操作且当前无 send，独立每 agent 收件箱由 AgentMail 形状提供，shell/CLI egress 需另行纳管（B，[access model](https://docs.paperclip.ing/connectors/access-model/)、[action permissions](https://docs.paperclip.ing/connectors/action-permissions/)）。low-trust preset 合并多来源策略取最窄，要求隔离 workspace 与 sandbox driver，输出标 quarantined 并由人工 promote；prompt injection 检测覆盖工具结果但存在盲区，官方自述 containment 不是完整隐私系统（B，[trust](https://docs.paperclip.ing/administration/trust-and-low-trust-review/)、[injection](https://docs.paperclip.ing/connectors/prompt-injection-prevention/)）。
- **上下文与技能。** company skill library 加 agent 开关；配置 revision 支持 CAS、回滚与 contentHash；AGENT_HOME 与 instructions bundle 的 entry 文件每 run 注入，其他按需加载，有文件/体积配额；文件内容没有可恢复的版本历史，sessionParams 只恢复适配器 session，不承诺跨 harness 迁移（B，[agents](https://docs.paperclip.ing/guides/org/agents/)、[API agents](https://docs.paperclip.ing/reference/api/agents/)）。
- **对 AIHub 的意义。** 可借鉴 company 硬租户、board/agent 双主体、responsible user、execution policy 与 typed approval、三 scope 预算与成本来源、connector 四闸、low-trust/quarantine、Ed25519 与 skill CAS；反向设计点是把 recorded spend 当唯一硬停、审批未绑定 payload hash、无策略版本与到期字段（payload 存在且可能脱敏）、grant 只增不减、永久日志无防篡改证明、local_trusted 进程归因失败开放、org chart 当授权；不继承新建连接 action 默认 Allowed，destructiveHint 强制 destructive，AIHub 以最小权限与可撤 trust rule 为默认。集成方式是通过公开 REST/适配器交换任务、审批与预算证据，而不是复制公司 OS UI。

### 7.3 机制差异：同一层，不同答案

**共同前提：都驱动已有 harness，而不是自研模型或执行循环。** 四家把价值放在工作空间、任务状态、身份、权限、审批与人类可见性上，这也意味着它们各自沉淀了自己的状态模型与 UI，不能直接当作跨厂商事实标准（B，四家官方文档；AIHub 判断为 N）。对 AIHub 的启示是集成它们的入口与证据，而不是再做一个控制面外壳。

**状态与事件真源不同。** T3 Code 用事件溯源：命令、事件、投影、收据与 outbox 同事务提交，副作用在提交后执行，ack 不等于完成，replay window 有界（A/B，架构文档与源码）；Multica 以 issue/comment 为共享真源、run 为执行，配套 review 闸门与 workflow 陈旧写 409（B）；Paperclip 以数据库实体、issue/approval/budget 账本与 execution policy 守卫状态迁移（B/A）；Orca 以 Run/Task/Dispatch 编排，Dispatch 是生命周期权威（B）。共同点是任务/事件是共享真源、模型上下文是可重建视图；事件持久化、顺序与重放语义在本轮公开资料中未见统一协议（N，不证明不存在）。AIHub 因此需要自建 append-only 事件/outbox 与每流 seq、游标追赶、幂等键，SSE/WS 或 MCP subscriptions 只做唤醒和增量，不充当存储（设计 N）。

**身份与权限的强度不同。** 在本轮比较的四家公开资料范围内，Paperclip 的身份、租户与责任约束字段覆盖较广（N），但审批字段与日志防篡改仍有待补；T3 Code 的逐 RPC scope 粒度较细（N），但默认 Full access 且环境隔离只是 OS 用户；Multica 的 per-run 短 token 与最小角色交集实用，但 daemon 无 filesystem sandbox、默认执行权限高；Orca 有 session token 与 owner provenance，但 Who can ask 只覆盖部分聊天入口，event/webhook 另路，部分规则只是提示词（A/B/N）。比较范围有限且未实测，结论是 AIHub 判断 N。

发现或声明卡片不能当授权；权限必须由服务端 token、lease、policy 与审批共同决定，提示规则、心跳和状态变更都不能替代强制隔离或停止证明。

**上下文机制不同，跨 harness 标准在本轮资料中未发现。** T3 的 handoff 较明确地记录预算与取舍，新 prompt 不截断、排除 reasoning/tool state/attachments、历史可按需回读（B）；Orca 把压缩委托 provider 的 /compact（确认五家）并提供 context ring（仅 Claude）与 Rewind/Hand Off（B/N）；Multica 依赖 issue/comment 快照、provider session resume 与 overflow 新 session（B）；Paperclip 用 AGENT_HOME/instructions bundle 按需加载、配额与配置 revision/CAS，但文件内容无版本历史（B）。本轮公开资料未发现四家定义跨 harness 可移植的上下文契约（N，不证明不存在）；AIHub 需要把摘要当派生视图，记录来源 URI/hash/range、kept/dropped、截断三态、预算与可回源引用，并做引用可打开率、保留率与 rehydrate 评测（设计 N）。

**协议与人类治理都只覆盖局部。** T3 有 typed RPC、ACP、双向 MCP 与 MCP events；Multica 有 Web/WS/CLI/daemon API 与按 provider 的 MCP 配置；Paperclip 有 REST 与 connector 四闸；Orca 有 CLI/MCP/插件但本轮未发现公开 REST/OpenAPI（A/B/N）。这些都不是 MCP/A2A/ACP/AG-UI 的一致性证明。

治理侧，Multica 的通知 fanout/mention 去重与 Inbox、T3 的 snooze/审批唤醒、Orca 的 Needs you、Paperclip 的 approval/decision/cost 队列都可借鉴；本轮公开资料未发现一家把审批 payload hash、策略版本、到期/SLA、预算预占与 lease fencing 组合成完整闭环（N，不证明不存在）。AIHub 应将这些做成版本化契约与负例检查，不复制某一家的默认值。

### 表 16：四产品能力矩阵（口径：官方文档与公开源码 as-of 2026-12-05；证据等级逐断言就近标注，B/A 或 B/N 表示同格内断言分别取等级（A/B 同义）；“未发现”只指本轮公开资料检索范围，不代表不存在；产品行为未由 AIHub 安装实测；来源见 7.2）

| 能力维度 | [Orca](https://orca.dev/docs) | [T3 Code](https://t3.codes/docs/) | [Multica](https://www.multica.ai/docs/) | [Paperclip](https://docs.paperclip.ing/) |
| --- | --- | --- | --- | --- |
| 产品层次与边界 | 本地优先 agent 开发环境、worktree/session 工作空间与远程/移动控制面；不是模型或 VPS（B） | 编码智能体控制面，不是 harness；没有已认证 provider 不能开始 thread（B） | 人和 agent 共用的 issue/run 协作工作区；本机 daemon、self-host 或 cloud（B/A） | 公司级组织、任务、预算与审批控制面；REST API 加 adapter heartbeat（B/A） |
| 状态真源与机制 | Run/Task/Dispatch/Message/Decision gate；Dispatch 是生命周期权威；除 @worktree 固定组外消息组限发送者 Run 且无 Run 拒绝（B） | 事件溯源：事件、投影、命令收据、outbox 同事务；副作用提交后执行；ack 不等于完成（A/B） | issue/comment 持久真源加 run 状态；workflow 陈旧写 409；completed 不等于 done（B） | 数据库实体、issue/approval/budget 账本；execution policy 守卫状态迁移（B/A） |
| 执行与工作区 | 配对主机/会话范围内的 worktree 与 terminal 资源调度；Remote Server/SSH/Cloud VM 是用户控制的执行目标（B） | server 独占 provider 进程、终端、Git、checkpoint 与持久状态；thread/worktree、多仓（A/B） | daemon runtime 继承 OS 用户权限；Cloud 与 self-host 边界相同；standalone bridge 非 HA，managed connection 另有成熟度（B/N） | project workspace 与 adapter heartbeat；Node/React 加 PostgreSQL/Drizzle（B/A） |
| 身份与权限 | session token、bots proven identity 与 owner provenance；Who can ask 只覆盖聊天入口，webhook/event 另路（B） | scoped session、逐 RPC scope、DPoP/短时 ticket、MCP 独立 audience、guest HMAC、linkOrigin fence；scope 只能收窄（A/B） | owner/admin/member/guest；Access 三档、runtime 默认 private；per-run token 不超过 24h，取最低角色；敏感操作拒机器凭据（B） | Ed25519 agent 身份加 bearer/JWT；company 硬租户、responsible user、board/agent 共用权限引擎（A/B） |
| 预算与资源 | usage 估算与 80% 提示、本地价格表；本轮公开文档未发现硬预算暂停（N） | usage/quota 展示与保留期设置；本轮公开文档未发现自身硬预算（N） | seat 与云订阅存在但价格/配额未公开；资源边界主要交给 runtime 与 OS（N） | company 月/agent 月/project lifetime 预算；80% 提示、100% 硬停；pricingProvenance、reservation、未完成成本；按 recorded spend 判定，in-flight 可短暂超支（B/A） |
| 资源禀赋与整体时延 | 配对主机/会话内的 session、worktree 与资源配额安排；跨厂商模型×harness 资源画像与 makespan 优化本轮未发现（N）；orchestration 为实验性且 Run 不承担调度 | 线程/工作流调度自身 provider 执行；跨 harness 统一资源画像与交付时延优化本轮未发现（N） | issue 队列、通知调度自身任务；跨厂商模型/harness 统一画像与 makespan 优化本轮未发现（N） | org heartbeat/adapter 调度自身任务；预算治理有公开文档，跨 harness 统一资源画像与时延优化本轮未发现（N） |
| 上下文与技能 | 委托 provider 的 /compact（确认五家）；context ring 仅 Claude；薄 SKILL.md 加 CLI 指南；未见自研 LLM 摘要器（B/N） | handoff 预算默认 16000 tokens、范围 1024-64000；新 prompt 不截断，排除 reasoning/tool state/attachments；历史由工具读取（B，[portable handoffs](https://t3.codes/docs/portable-handoffs.md)） | issue/comment 快照加 provider session resume，overflow 新 session；分层 brief、skill/MCP 优先级与 receipt；未见内置 LLM 摘要器（B/N） | AGENT_HOME/instructions bundle 入口常驻、其余按需、带配额；配置 revision/CAS/rollback；文件内容无版本历史；sessionParams 仅恢复适配器 session（B/A） |
| 协议、工具与扩展 | MCP servers、CLI、插件 manifest 分级；公开 REST/OpenAPI 本轮未发现（N）；command MCP 环境变量可能明文（B） | typed RPC、ACP provider、双向 MCP（注入服务端加外部 /mcp OAuth）、MCP events；只读 MCP client 拒绝写工具（A/B） | Web/WS/CLI/daemon API；MCP 配置按 workspace/agent/runtime、per-run 合并与 receipt；官方列表含 DeepSeek Harness，需 profile 与供应链评估（B/A/N） | REST API、adapter heartbeat、connector 四闸；Ask-first 动作审批；prompt injection 检测覆盖已知工具结果但有盲区（B） |
| 安全隔离与默认值 | worktree 不是 OS 沙箱；默认 Full access；插件有信任分级，社区审核不是安全认证；Artifacts 公开链接可免登录查看（B，[artifacts](https://orca.dev/docs/cli/reference#artifacts)） | 环境隔离边界是 OS 用户不是沙箱；默认 Full access；filesystem:read 覆盖该 OS 用户可读范围；managed policy 只是上限（A/B） | daemon 继承 OS 用户权限、无 filesystem sandbox；默认 bypass/danger-full-access；建议专用用户/容器/VM（B） | low-trust preset 要求隔离 workspace 与 sandbox driver；输出 quarantine 加人工 promote；官方称 containment 不是完整隐私系统（B） |
| 人工监督与注意力 | Needs you 等人工节点；审批与 bot 入口；Who can ask 只约束部分入口（B） | approval/question 唤醒；snooze/settle/archive；push 需 opt-in 并可能带 project/thread/model/status（B） | issue review 闸门；Inbox 与通知去重/聚合；mention 驱动 wakeup；agent 无 inbox（B/A） | board 审批、ranked decisions、approval 队列与 cost 视图；审批当前不见 payload hash/到期字段（B/N） |

### 7.4 许可、价格与成熟度

**许可名称与官方文件（事实摘要，不是法律意见）。** 官方 LICENSE 显示：Orca 为 MIT（版权行 Lovecast Inc.）；T3 Code 为 MIT 源码，另有独立 TRADEMARK.md；Multica 为 Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；Paperclip 为 MIT，LICENSE 版权行为 2025 Paperclip AI，与 README/Terms 使用的 Paperclip Labs, Inc. 名称不同。server/ee/LICENSE 是占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；权利、商标、托管、嵌入与再分发条件以官方原文、合同及法务意见为准，公开可访问不等于授权，本页不复制未明确授权代码、UI 或 EE。

**官方文件入口。** [T3 Terms](https://t3.codes/terms-of-service)、[Orca Terms](https://orca.dev/terms)、[Paperclip Terms](https://paperclip.ing/terms/)、[Orca LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE)、[T3 LICENSE](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/LICENSE)、[T3 TRADEMARK](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/TRADEMARK.md)、[Multica LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE)、[Multica server/ee 占位](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/server/ee/LICENSE)、[Paperclip README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md)、[Paperclip LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE)。

**四家没有公开价格数字（访问日观察，N）。** Orca 的 pricing 页面访问日没有公开价格内容，Enterprise 联系销售；T3 Code 的服务条款未见公开订阅价格数字，provider 与云费用另计；Multica 的 pricing 页面是无价格内容的 soft-404，商业许可另行沟通；Paperclip 官方 [README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述自托管且无需账号，Cloud 为 waitlist，访问日没有公开定价。表 15 与表 17 只用“无公开数字”和来源性质，不把 Contact、waitlist 或商业许可报价当订阅价，也不拿第三方宣传反推价格。

**成熟度只描述可复核线索，不排质量名次。** Orca tag v1.4.290（Remote beta、Cloud VM experimental，SOC 2 Readiness 自述不是认证）；T3 npm stable 0.1.13、nightly 0.1.14 系列，Labs、[迁移](https://t3.codes/docs/thread-migration.md)与预览能力并存，用户数自述不作为证据；Multica v0.14.1，root package.json 0.2.0 与发布 tag 口径不同，standalone bridge 为 PoC/单实例非 HA、managed connection 为独立模式，官方 provider 列表含 DeepSeek Harness 但需 profile 与未上公共 npm 的 runtime bundle（供应链待评估）；Paperclip stable v2026.1202.0，canary/nightly 快速推进，企业 SSO/MFA/SCIM 在当前文档中未见（A/B/N）。四仓库精确 star/发布时间、运行时性能与安全测试本轮未复核，没有独立 benchmark，不据此排序。

### 表 17：四产品许可、公开价格、版本成熟度与 AIHub 关系（口径：公开 LICENSE、Terms、pricing 页面与 npm/release 元数据 as-of 2026-12-05；价格无公开数字不推断；成熟度为公开版本线索与 AIHub 判断（N），不是性能或质量实测；许可证摘要不是法律意见）

| 产品 | 许可（证据） | 公开价格（证据） | 版本与成熟度线索（证据） | AIHub 关系与边界（AIHub 判断，N） |
| --- | --- | --- | --- | --- |
| Orca | MIT，版权行 Lovecast Inc.（A/B）；Terms 页面列出更新与生效日期，适用版本以原文与合同为准 | 无公开数字；访问日 pricing 页面没有公开价格内容，Enterprise 联系销售（B/N） | tag v1.4.290；Remote beta、Cloud VM experimental；SOC 2 Readiness 自述非认证；发布时间等元数据未复核（A/B/N） | Integrate：作为 IDE/工作空间上游，映射 session/worktree、Run 消息与审批，补跨 harness 身份、预算与证据；不复制 IDE/插件市场（N） |
| T3 Code | MIT 源码，版权行 Copyright (c) 2026 T3 Tools Inc.（按官方 LICENSE）；TRADEMARK.md 另列名称与标识使用要求，具体以原文和法务意见为准（A/B） | 未见公开订阅价格数字；provider 与云费用另计（B/N） | npm stable 0.1.13，nightly 0.1.14 系列；Labs、[迁移](https://t3.codes/docs/thread-migration.md)与预览能力并存；用户数自述不用作证据（A/B/N） | Integrate：会话/控制面 adapter 与 HITL 样本；采用事件/outbox 思想、handoff 预算与 per-RPC scope，不复制产品 schema/UI，不承诺跨 harness 状态迁移（N） |
| Multica | Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；运营主体文案见 [Privacy](https://multica.ai/privacy) 页面，待核对；server/ee/LICENSE 为占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；权利与义务以原文和法务意见为准（A/B/N） | 无公开数字；pricing 页面无可读价格内容（soft-404）；商业许可另议（B/N） | tag/release v0.14.1；package.json 0.2.0 与 tag 口径不同；Cloud/self-host 与 bridge 成熟度不同；内置压缩本轮未发现（A/B/N） | Integrate：issue/run 任务模型、通知策略与 runtime adapter；先过许可与 EE 商务确认，不复制看板/UI 与未明确授权代码，不把 daemon 当安全沙箱（N） |
| Paperclip | MIT；[LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE) 版权行为 2025 Paperclip AI，[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md)/[Terms](https://paperclip.ing/terms/) 使用 Paperclip Labs, Inc.，名称/年份差异保留待核（A/B/N） | 自托管、无需 Paperclip 账号（[README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述，B）；Cloud waitlist；无公开价格数字（B/N） | stable v2026.1202.0；canary/nightly 快速推进；Node/React 加 PostgreSQL；企业 SSO/MFA/SCIM 当前文档未见（A/B/N） | Integrate/Partner：通过 REST/适配器交换任务、审批、预算与证据；采用治理模式，不复制公司 OS；AIHub 侧补审批 payload hash/版本/到期、预占/lease/fencing 与防篡改审计（N） |

### 7.5 与 AIHub 的关系：集成、采纳与不复制

**层级关系先于产品竞争。** AIHub 是模型×harness 的中立评测与治理控制面，四产品是工作空间、任务或公司治理的上游控制面；前者回答“哪个组合在什么约束下可靠、便宜、合规并可替换”，后者回答“人和 agent 在哪里一起工作”。两者可以在同一客户共存：AIHub 不取代 IDE、看板或公司 OS，而是把这些产品的任务、会话、审批与预算事件归一为可验证证据（设计判断 N）。

1. **Adopt：采用协议与外部标准，不重造轮子。** MCP 2026-07-28、A2A、ACP、AG-UI、Agent Skills、OIDC/OAuth 等作为 adapter 与一致性测试输入（[MCP 规范](https://modelcontextprotocol.io/specification/2026-07-28)、[Agent Skills](https://agentskills.io/specification)、[ACP 仓库](https://github.com/zed-industries/agent-client-protocol)）。产品文档是声明，版本化规范与固定夹具才是 conformance 依据。
2. **Integrate：把四产品当上游控制面，不当执行内核。** Orca 提供 IDE/工作空间入口；T3 Code 提供事件状态与 HITL 样本；Multica 提供 issue/run 任务与通知模型；Paperclip 提供组织、审批、预算与连接器治理模式。集成通过公开 API/adapter 与事件映射实现；某产品没有公开 REST/OpenAPI（如 Orca 本轮未发现，N）时不假设可远程编排，先按公开能力做适配评估。许可、商标与第三方声明以第 7.4 节原文链接和法务确认为准，不复制未明确授权代码、UI 或 EE。
3. **Build：只建中立缺失层。** 在既有控制面/数据面模块内补版本化契约：agent 身份卡与 capability grant、lease/fencing、预算 reservation/ledger、approval event（绑定 payload hash、policy version、到期与理由）、context pack（来源、kept/dropped、truncated、可回源）、统一 run/evidence 信封、并发与重放负测、MCP/ACP 一致性套件。它们不是第三套平台，也不是新 harness（设计 N）。
4. **Reject：不复制产品表面，也不重复建设。** 不做通用 IDE、issue 看板、公司管理 UI、通用 MCP 代理、独立调度器产品或模型网关的同类替代；不把某家的 Full access、owner 全权 bot、无沙箱 daemon、recorded-spend 后置硬停等默认值搬进 AIHub；不把调试日志当合规审计，不把提示词规则当 enforced policy。
5. **兼容性口径。** Orca 官方支持列表与 Multica provider 列表声明列出 DeepSeek Harness（声明层 A/B，端到端 smoke 未做 N；Multica 还需 profile 与供应链评估）。T3 Code 仅声明支持任意 ACP agent，官方列表没有列出 DeepSeek Harness；DeepSeek Harness 是否实现 ACP、能否经 ACP 接入及端到端 smoke 均未核验（N）。Paperclip 的适配器路径也需按官方文档确认（A/B/N）；兼容性声明不等于 AIHub 已验证，进入矩阵前必须跑一致性 smoke（[Orca supported](https://orca.dev/docs/agents/supported)、[Multica providers](https://www.multica.ai/docs/providers)、[T3 ACP](https://t3.codes/docs/providers-acp.md)、[Paperclip adapters](https://docs.paperclip.ing/reference/adapters/overview/)）。

### 7.6 差异化定位

**第一，中立证据与治理，而不是更大的 agent 外壳。** 四产品说明工作空间、任务与组织入口各有强手；AIHub 不复制它们，也不把任何单一模型或 harness 内建为默认。它把模型、harness、任务、协议、环境与策略视为可评测条件，输出可复演的护照、组合证据与治理执行，这是跨产品、跨供应商的层，而不是另一个 IDE 或公司 OS。

**第二，模型×harness 的双向证据。** ShellBench 在 100 个日常任务、19 个模型、5 个 harness、3 个推理强度、84,600 次尝试中发现：在同时覆盖五个 harness 的 18 个模型上，跨模型通过率中位数差 47.9 个百分点、跨 harness 中位数差 8.3 个百分点；五个最高分模型的两个差异分别为 7.9 与 9.6 个百分点 [来源](https://arxiv.org/abs/2611.32946)。编码 harness 研究在 411 个可联合评估 issue 上显示同一模型在不同 harness 下存在大量独占成功 [来源](https://arxiv.org/abs/2611.38385)；HAL 用模型、scaffold、基准三维评估并公开 21,730 次 rollout 与 2.5B token 日志 [来源](https://arxiv.org/abs/2510.11977)。只报模型分数会误导采购，只绑一个 harness 会损失可用能力；AIHub 的核心是双向矩阵、交互项与统计置信。

**第三，评测不是一次性报告。** AIHub 把评测结果转成路由快照、预算与门禁，再把生产失败样本在客户授权与脱敏前提下回流为新评测集；每次路由决策绑定模型快照、harness digest、策略包与评测版本，可回放、可审计、可回滚。评测方法公开、任务隔离，不按付费改变结果；第三方执行器与观测后端保持可替换，避免把中立承诺建立在单一被并购产品上。

**第四，运行时强制执行而不是提示规则。** AIHub 不把模型判断当安全边界：权限、命令、网络、文件、子代理继承、工具调用与密钥由独立策略代理与沙箱执行。Codex 的 sandbox_mode 与 approval_policy 组合、Claude Code 的 deny/ask/allow 规则、OpenHands 的 confirmation/analyzer 只作交互层风险提示，其 custom policy 是指令文本且 execute_tool 可绕过，不作为确定性边界；四产品中默认 Full access、无沙箱 daemon、owner 权限 bot、told 规则等边界进一步说明必须把策略放在运行时而不是提示词里。MCP 工具投毒与提示注入是跨协议风险，必须通过签名、允许列表、结果隔离与红队评测控制 [来源](https://aclanthology.org/2026.emnlp-demos.20/)。

**第五，人类责任、预算与审批是一等状态机。** Paperclip 的 company 租户、responsible user、execution policy、typed approval 与三 scope 预算是可借鉴样本，但其审批缺 payload hash/到期、预算按 recorded spend 判定会延迟，说明不能只抄表面功能。AIHub 把审批绑定动作 payload 与策略版本、设置到期/SLA/升级与幂等，预算采用服务端 reservation/ledger/lease/fencing 与对账，审计采用 append-only 与可验证链，调试日志与合规证据分层。

**第六，上下文保真与可回源。** 压缩不是越短越好：摘要只是派生视图，必须记录模型与 prompt 版本、预算、kept/dropped、截断标记与可重读引用；工具/网页/技能输出都是不可信输入。T3 的 handoff 预算与可读历史是边界清晰的好样本，但不能把任何厂商的数字阈值硬编码成 AIHub 协议字段；AIHub 用任务族保留率、引用可打开率、回源成功率与注入负测来评价上下文质量（设计 N）。

**第七，可迁移、可导出与主权交付。** 规划开源核心 SDK、schema 与适配器（以第 10 章许可决策、归属与声明为前提）；模型网关、观测后端、沙箱 runtime、任务引擎均可替换；客户数据、trace 与评测结果可导出为标准格式；合同承诺退出迁移支持。对四家控制面，AIHub 以 adapter 和证据交换保持多来源，不因采用某家 UI 或数据模型形成新的锁定；开源许可、商标与 EE 边界按原文和合同处理，商业许可是接入前置而不是事后补救。云平台与套件相比，这是结构性差异，而不是价格差异。

**第八，资源禀赋感知的完整子任务编排与整体时延优化。** 四产品把任务与 agent 管在自己的工作区内；本轮公开资料未发现按模型×harness 资源画像做跨厂商完整子任务编排与端到端时延优化的统一接口（N，不证明不存在）。设计上由同一控制面承载能力护照与探测统计、资源账本、DAG 子任务契约、关键路径调度、在线重规划、ContextPack 交接与审批等待，在质量、预算和权限约束下选择端点并独立验证每个完整子任务；复杂度、求解与评测基线在第 4.8 节，尚未实现或实测，不能据此宣称缩短时间。只有通过表 10 至表 12 的调度专项门并在客户任务族重复测得改善，才可形成有限范围的公开结论（设计 N）。

### 7.7 护城河、证据与竞争边界

**中立不是护城河。** 独立性只是采购准入与治理条件，不能抵消云平台内建治理、协议由 AAIF 等基金会托管、工具被并购与客户自建能力。AIHub 的可持续差异来自受监管私有化场景的“可复演证据、合规交付与迁移和回滚 SLA”，而不是自称为唯一中立者或宣称数据网络效应。云厂商是渠道与集成对象，工具并购要求可导出与后端可替换；验证与评测不接受付费改结果，赞助与利益冲突公开披露，规范与验证方法在 V1 前进入中立治理评审并承诺 TSC 多数独立、双执行器与可 fork。

**数据与飞轮边界。** 客户数据默认不用于训练、不跨租户共享；客户选择以可撤回的 opt-in 方式参与聚合的基准数据交换或行业任务包，需单独 DPA 与用途限制，不参与不影响服务功能。飞轮是客户自身授权数据在单租户内的评测-路由-回归闭环，加上公开方法、开源适配器与社区任务集形成的生态，而不是占有跨客户私有数据。证据带版本与失效期，价格或模型版本变化触发复测；无法复测的结论不作为销售承诺。

**护城河按时间。** 短期（2027 至 2028）是可证伪的产品与证据：预注册评测、统一治理门、可导出与回滚 SLA、首批受监管私有化案例；中期（2028 至 2030）是合规交付资产与任务库、伙伴网络、评估与验证记录；长期（2030 以后）是标准参与与证据连续性带来的信任，而不是数据锁定。客户可带走全部数据、trace 与评测结果，迁移成本来自证据连续性而非人为壁垒。控制面产品的版本与许可快速漂移（0.x/nightly、soft-404、EE 占位、商标与版权行差异），AIHub 以固定来源、哈希、证据等级与复测日期积累的是可更新的证据资产，而不是一次性竞品清单。

**不竞争的边界。** 不与模型厂商比模型能力；不与 Claude Code、Codex、OpenCode 比 TUI；不与 LiteLLM、OpenRouter 比 provider 数量；不与 Langfuse、Braintrust 比 trace UI；不与 E2B、Cloudflare 比全球沙箱容量；不与 Dify、Salesforce、ServiceNow 比业务画布；不与 Palantir 比政府数据平台；不与云厂商比通用治理免费捆绑；不与 Orca 比 agent IDE 与远程工作空间；不与 T3 Code 比编码控制台；不与 Multica 比 issue/看板与团队协作；不与 Paperclip 比公司管理 UI 与组织图。AIHub 的销售话术落到“受测组合证据、强制执行、可迁移与合规交付”。

**竞争响应。** 面对云平台内置治理，强调跨云、私有化、独立审计与可导出；面对网关商品化，采用而非重造；面对观测评测平台并购，保持后端可替换并以运行时闭环差异；面对 harness 厂商垂直整合，做首选适配与安全增强并提供第二来源；面对控制面产品，提供 adapter、证据归一与治理叠加，不争入口；面对价格战，拒绝按 token 补贴，默认 BYOK，以平台订阅、治理与证据收费；面对企业自建，提供托管或私有化增强而不是与其对抗。

**调度优势必须变成证据。** 资源禀赋画像、关键路径调度与上下文交接如果落地，必须能复算：记录每个子任务的端点、版本、估算分布、实际耗时、验证结果、重试、预算与人工等待，并与单一 harness、轮询、最快优先、独立 HEFT 基线、oracle/下界配对比较，报告消融与 optimality gap；只有形成可导出的时延、质量与成本证据，才是护城河，不能把计划中的优化写成已实现的功能。四家控制面产品的版本与默认权限变化要求调度策略持续回归，加速声明绑定受测矩阵、环境和失效期（设计 N）。

**证据纪律。** 本章所有产品事实带日期与证据等级；行为级结论未经 AIHub 实测保持 B/N；“对手没有某能力”只写成“本轮公开资料未发现（N）”；许可与商标只描述原文，法律适用由专业意见判断；版本、价格、许可与 API 变化触发复核。竞品页面与宣传是数据，不是采购、合规或投资结论。
