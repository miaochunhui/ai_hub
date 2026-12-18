---
title: AIHub 详细：战略与市场
lead: 执行摘要、定义与边界、市场窗口、客群。
description: 执行摘要、定义与边界、市场窗口、客群。
asof: 2026-12-18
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
