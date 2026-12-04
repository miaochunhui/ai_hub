---
title: AIHub
lead: 独立第三方的 model×harness 评测与治理控制面：以能力护照、条件组合评测、审计证据与主权部署，在受测矩阵与合同 SLA 内提供可验证替换、导出与回滚，服务受监管私有化场景。
description: AIHub 商业计划：受监管私有化场景的 model×harness 评测、证据与治理平台，覆盖产品边界、参考架构、客群、竞品、定价、GTM、开源合规、项目管理与五年三情景财务。
asof: 2026-12-04
---

## 1 执行摘要与公司定位

AIHub 是一家独立第三方运营的公司，定位为模型供应商与 harness（智能体运行框架、编码智能体、编排框架、平台运行时）之上的中立控制面。使命是在受测组合矩阵与合同 SLA 内提供可验证的替换、导出与回滚，降低对单一模型或 harness 的依赖风险：把模型、harness、任务、工具协议、运行环境和治理策略作为可评测的条件维度，用同一套能力护照、组合评测、路由调度和治理证据，持续回答“哪个组合在什么约束下最可靠、最便宜、最合规”。AIHub 不训练基础模型，不做重资产 GPU 云，不交付 GPU 集群调度器或推理内核，不把自己绑定到单一 harness 或单一云；核心资产是受测组合的复演证据、可迁移运行契约与可审计治理控制面。闭源 API 无法提供权重哈希、固定 revision 或本地权重时，护照明确标为不适用，结论只覆盖已测矩阵并带失效期。

**商业切入点。** 企业已经同时拥有多个模型入口、多个编码智能体和多个编排框架，但采购、研发、安全、合规各自维护一套清单，模型名、harness 版本、协议能力、工具权限与数据驻留无法对齐。协议标准化提供了可插拔的技术底座：MCP 2026-07-28 规范改为无状态请求模型并强化授权与缓存语义 [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/)，A2A v1.0 于 2026-03-12 冻结并于 2026-08-17 迁入 Agentic AI Foundation（AAIF）[来源](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients)，编辑器与 harness 的 ACP Registry 于 2026-01-28 上线 [来源](https://zed.dev/blog/acp-registry)，OpenTelemetry 把 GenAI 语义约定迁入独立仓库 [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。标准越成熟，组合数量越爆炸；组合数量越爆炸，中立评测与治理越稀缺。

**核心策略。** 第一，开源核心协议与适配器，降低采用门槛并保持可迁移；第二，以“能力护照+一致性测试+组合评测”形成可验证证据，而不是做又一个通用网关或 trace 界面；第三，用企业治理、主权部署、认证与长期支持变现；第四，优先采用成熟开源组件（网关、持久执行、可观测、沙箱、推理引擎），只在模型×harness 语义层自建；第五，toG/toM/toB/toC 分层包装与销售，toM 仅做公开合法的商业与合规分析，不涉及战术、涉密或敏感采购细节。

### 表 1：AIHub 核心基线与规划目标（口径：除标注来源的市场锚点外，均为 2026-12-04 设定的自下而上规划假设，不是事实或承诺）

| 维度 | 规划基线 | 口径与说明 |
| --- | --- | --- |
| 公司形态 | 独立第三方软件与控制面公司 | 不训练基础模型，不做 GPU 重资产云，不与单一模型或 harness 厂商排他绑定 |
| 产品形态 | 开源核心、企业版、托管云、主权版、OEM | 开源核心采用宽松许可；企业治理与主权交付收费；具体边界见表 19 |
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

**为什么现在是窗口期。** 一方面，模型与 harness 两侧都在快速商品化：模型网关项目提供 100 个以上 provider 的统一入口 [来源](https://docs.litellm.ai/docs/enterprise)，编码智能体、编排框架与企业平台大量涌现；标准化让“可替换”第一次具备工程可行性。另一方面，独立基础设施正在被并购或绑定：ClickHouse 于 2026-01-16 宣布 4 亿美元 D 轮并收购 Langfuse [来源](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)，Promptfoo 宣布加入 OpenAI [来源](https://www.promptfoo.dev/blog/promptfoo-joining-openai/)，Palo Alto Networks 完成对 Portkey 的收购 [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/)，Stripe 宣布收购 OpenRouter [来源](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter)。买方正在失去中立的选型与证据层，这正是 AIHub 的位置。

**商业计划的底层判断。** 通用代理、通用 trace 视图、通用低代码画布和单一模型榜单都会继续商品化；难以商品化的是“特定模型×特定 harness×特定任务与合规约束”的可复现实证。AIHub 把预算集中在四件事：跨组合评测与证据库、harness 适配与运行契约、企业治理与主权部署、可信分发与合规。市场锚点与测算口径见表 2，财务推导见表 28 与表 29。

## 2 问题、市场窗口与 Why now

### 2.1 五类结构性问题

**模型侧：同名不同物，能力与许可不可比。** 一个模型字符串背后至少有 provider、模型版本、权重版本、上下文长度、工具调用、推理模式、量化方式、区域端点、价格与许可证八个变量。开放权重模型的代码许可与权重许可常常不同：例如 Gemma 4 已改为 Apache-2.0 [来源](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)，而旧版 Gemma 权重仍受 Gemma Terms 与禁止用途政策约束 [来源](https://gemma.ai/resources/terms.md)，Llama 4 使用自定义社区许可并设置月活阈值 [来源](https://dev.meta.ai/llama/llama4/license)。模型目录规模继续膨胀，能力发现、版本谱系与许可元数据却没有同步强类型化。

**harness 侧：权限、状态、工具与遥测语义不统一。** 编码智能体、编排框架、低代码平台与运行时对“子智能体、审批、工具权限、checkpoint、沙箱、上下文压缩”的实现各不相同。MCP 标准化了工具面，A2A 标准化了跨智能体委派，ACP 标准化了编辑器与 agent 的交互，AG-UI 标准化了前端事件流，但权限模型、审批语义、状态恢复和遥测字段仍由各 harness 自定 [来源](https://docs.ag-ui.com/spec/1.0.md)。因此“换一个 harness”往往意味着重写权限、审计与评测，而不是改一个配置。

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
| 2031 混合 ARPU | 13.0 万美元 | 16.5 万美元 | 21.0 万美元 | 与表 28 情景 ARPU 一致 |
| 2031 自下而上 SAM（可服务组织×ARPU） | 5.80 亿美元 | 11.04 亿美元 | 18.73 亿美元 | 可服务组织数乘 ARPU；TAM 只作上限校验 |
| 2031 自下而上 SOM/收入目标 | 1,450 万美元 | 4,084 万美元 | 8,430 万美元 | 可服务组织数乘付费率乘 ARPU，按未舍入值计算；与表 28 收入 1,430、4,125、8,400 万美元差异约 1% 内 |
| 2031 TAM 上限校验 | 32.2 亿美元 | 49.7 亿美元 | 82.6 亿美元 | 公开报告口径的 TAM 上限，必须高于自下而上 SAM；TAM 不用于推导收入 |
| 相邻市场规模估计：政府与公共服务 AI | 不适用 | 2026 年 290.1 亿美元 | 不适用 | 第三方报告销售页口径，非政府预算、非 AIHub TAM；2025 至 2032 年复合增速 19.46%，2032 年 849.7 亿美元 [来源](https://www.giiresearch.com/report/ires2170820-ai-government-public-services-market-global.html) |
| 相邻市场规模估计：航空航天与国防 AI | 不适用 | 2026 年 296 亿美元 | 不适用 | 第三方报告销售页口径，非政府预算、非 AIHub TAM；2026 至 2033 年复合增速 9.9%，2033 年 572 亿美元，2025 年北美占 40% [来源](https://www.giiresearch.com/report/grvi2152376-ai-aerospace-defense-market-size-share-trends.html) |

**口径警告。** 表 2 的市场报告为单一研究机构或报告销售页摘要，未经独立审计，且 AI observability 的定义可能已覆盖 AI gateway，不能再把 LLM gateway 市场 2025 年 33.4 亿美元、2026 年 42.3 亿美元、年增速 26.7% 的第三方估计直接相加 [来源](https://www.researchandmarkets.com/reports/6231637/large-language-model-llm-gateway-platform)。因此 AIHub 不按 TAM 的固定比例做预算：TAM 只作公开报告上限与交叉校验；SAM/SOM 以可服务组织数乘付费率乘 ARPU 自下而上推导，组织总数、可服务比例与渗透率均为规划假设并在季度复核。所有中间量按未舍入值计算，显示值统一四舍五入；TAM 只采用 2026 至 2036 年的 22.8% 复合增速，不采用 2025 至 2026 的首年跳变，也不把相邻市场规模估计当预算或 SAM。

### 2.2 Why now 的六个触发因素

1. **协议在 2026 年完成第一轮收敛。** MCP 2026-07-28 移除会话握手、引入每请求元数据与可缓存列表，并把 Tasks、MCP Apps、Enterprise Managed Authorization 纳入扩展框架 [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/)；A2A v1.0 冻结并由 Linux Foundation 托管的 AAIF 治理 [来源](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year)；OpenTelemetry GenAI 语义约定进入独立仓库 [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。这使 AIHub 可以 adopt 标准、build 证据层，而不是自造协议。
2. **模型与 harness 的组合数量超过人工管理极限。** 模型目录、价格、版本、协议能力和许可证持续变化；harness 迭代更快。仅模型网关就有 20 个以上开源选择与多个闭源平台，功能高度重叠 [来源](https://docs.litellm.ai/docs/enterprise)。组合评测与能力注册成为瓶颈。
3. **独立中间层被并购，买方需要第二来源。** 除 Langfuse、Promptfoo、Portkey 与 OpenRouter 外，Agent 平台也出现整合：Workday 于 2025-08-14 宣布收购 Flowise [来源](https://newsroom.workday.com/2025-08-14-Workday-Acquires-Flowise,-Bringing-Powerful-AI-Agent-Builder-Capabilities-to-the-Workday-Platform)，Flowise 随后公布代码冻结、归档与 EOL 时间表 [来源](https://flowiseai.com/sunset)；IBM 宣布收购 DataStax 并继续支持 Langflow [来源](https://newsroom.ibm.com/2025-02-25-ibm-to-acquire-datastax,-deepening-watsonx-capabilities-and-addressing-generative-ai-data-needs-for-the-enterprise)。中立性本身成为采购标准。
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
| 沙箱 | 统一安全基线、多 runtime 调度、密钥代理、审计 | 重资产公有云沙箱算力、通用浏览器云 | 隔离级别证明、egress 与密钥策略、签名审计事件 | 不可信代码不触达宿主、租户与任务隔离 |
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

## 4 参考技术架构

### 4.1 控制面与数据面

AIHub 采用“控制面集中决策、数据面就近执行”的架构。控制面负责身份、租户、能力护照、任务图、策略、评测、计费与证据；数据面负责模型请求转发、协议翻译、harness 进程、沙箱执行、工具调用、trace 采集与制品分发。控制面故障不能阻断已授权的短任务，数据面故障不能绕过策略；两者通过签名策略包与短期凭证通信，避免长期密钥扩散。参考部署支持 SaaS 多租户、客户 VPC 内的 BYOC、本地数据中心、气隙主权环境与 OEM 嵌入；所有部署形态使用同一控制 API 与证据格式。

**端到端运行链。** 第一阶段注册：接入模型、harness、工具与数据源，生成能力护照初稿。第二阶段探测：在隔离沙箱中执行一致性测试，验证协议、工具、权限、模板与错误语义。第三阶段组合评测：在私有任务集上运行模型×harness 组合，保存 trace 与成本证据。第四阶段发布策略：把评测结论转为路由、配额、审批和数据驻留策略，经过人工复核后签名发布。第五阶段运行：任务图调度器按策略选择组合，网关在客户 BYOK 授权与 provider 条款约束下签发短期模型凭证，原始密钥不用于账户转租或转交，沙箱通过密钥代理访问外部系统，所有事件进入审计与观测管道。第六阶段数据飞轮：在客户授权与脱敏前提下，把生产失败样本转为新评测集，重新校准路由与评测阈值，形成版本化闭环。

### 表 4：参考技术架构分层（口径：目标架构，2026-12-04 设计；产品能力按表 8 版本交付）

| 分层 | 控制面职责 | 数据面组件 | 关键接口与标准 | 故障隔离与降级 | 采用/自建策略 |
| --- | --- | --- | --- | --- | --- |
| 入口与体验 | 租户、项目、权限、审计 | Web 控制台、CLI、REST、SDK、MCP 服务端 | OpenAPI、OIDC、SCIM、MCP 2026-07-28 | 控制台不可用不影响已签发任务 | 自建前端与 SDK，采用 OIDC |
| 身份与策略 | RBAC、ABAC、策略版本、审批 | 策略代理、令牌服务、审计总线 | OAuth 2.1、OIDC、OPA 策略、OSCAL 控制映射 | 策略代理失败默认拒绝 | 采用 OPA、OSCAL，自建策略包 |
| 模型接入 | 模型注册、能力护照、价格与许可 | 模型网关、协议适配器、密钥保管、缓存 | OpenAI Chat/Responses、Anthropic Messages、Gemini、OpenAI-compatible | 网关故障切换只允许生产模式，评测模式禁用回退 | 采用 LiteLLM 等为数据面，自建策略与证据；默认 BYOK 与客户直签，统一账单、转售与白标须 provider 书面授权；OpenSCAP 等 LGPL 组件按 LGPL 义务方案处理 |
| harness 适配 | harness 注册、版本与权限映射 | 适配器进程、ACP/MCP 桥、状态导出器 | ACP protocolVersion、MCP、AG-UI、A2A | 适配器崩溃隔离在任务沙箱，不影响其他租户 | 采用开源 harness，自建统一适配契约 |
| 任务图与调度 | 任务模板、DAG、配额、优先级、审批 | 持久执行引擎、worker、队列、检查点存储 | 事件日志、幂等键、OTel trace context | worker 驱逐后可恢复；重复投递需幂等 | 采用 Temporal 语义与 DBOS/Hatchet 备选，自建薄契约 |
| 批与 GPU 调度（外部端点边界） | 只登记客户已有 GPU 集群的端点、配额标签与兼容性，不交付调度器 | 不内置 Kueue 或 Ray 产品；仅提供参考集成与端点探测 | 外部端点 API、模型服务协议 | 端点不可用只影响该端点；AIHub 任务图仍可回放 | 不作为交付项；可选伙伴集成 |
| 沙箱执行 | 隔离级别、镜像、网络、密钥、配额 | microVM、gVisor/Kata、容器、Wasm、浏览器沙箱 | agent-sandbox CRD、OpenSandbox API、OCI | 沙箱逃逸隔离宿主；默认拒绝 egress | 采用 Firecracker/gVisor/Kata 与 agent-sandbox，自建安全控制面 |
| 工具与连接器 | 工具目录、权限、签名、版本 | MCP 网关、连接器、出站代理 | MCP、OpenAPI、OAuth、CIMD | 工具失败可重试或降级，凭据不进入 guest | 采用 MCP 生态，自建允许列表、签名与结果隔离 |
| 观测与评测 | 指标、评测集、门禁、证据签名 | OTel Collector、trace 存储、eval runner | OTel GenAI、OpenInference、内部 canonical schema | 遥测缓冲与采样，审计事件不采样 | 采用 OTel 与 Langfuse/Promptfoo 等，自建证据层 |
| 数据飞轮 | 数据集版本、脱敏、授权、回放 | 数据湖、特征与样本库、标注队列 | 数据集卡、内容哈希、签名 | 客户数据默认不训练，跨租户不共享 | 自建数据契约与隔离 |
| 治理与合规 | 许可、SBOM、模型卡、区域策略 | 扫描器、制品仓库、签名服务 | SPDX、CycloneDX、SLSA、Sigstore、OSCAL | 未签名或未授权制品不得进入运行 | 采用扫描与签名工具，自建策略与证据包 |
| 基础设施 | 租户隔离、备份、DR、密钥管理 | Kubernetes、Postgres、对象存储、KMS/HSM | OIDC、KMS、SIEM、不可篡改存储 | 单区域故障可切换到备用区域 | 采用云基础设施，控制数据可迁移 |

### 表 5：关键组件选型与替代方案（口径：2026-12-04 公开资料评估；价格为公开标价，采购以合同为准）

| 组件 | 首选与备选 | 决策 | 理由与证据 | 退出与风险控制 |
| --- | --- | --- | --- | --- |
| 模型网关数据面 | LiteLLM 首选；Bifrost 备选；Agent Router 与 agentgateway 不在本层 | 采用，不自研通用代理 | LiteLLM 提供 100 个以上 provider 统一入口、虚拟密钥、预算、限流与 OTel 日志 [来源](https://docs.litellm.ai/docs/enterprise)；需要时以 Go 网关替换 [来源](https://docs.getbifrost.ai/)；OpenAI Responses、Anthropic Messages 与 MCP 端点仍须一致性测试，以第二实现或 AIHub 门面补足 | 固定 digest、私有仓库、禁止自动升级；2026 年发布链事件后加强镜像与依赖门禁 [来源](https://www.litellm.ai/security)；不承担未经授权的模型 API 转售 |
| Agent、工具与 MCP 入口治理 | Agent Router 或 agentgateway；与模型网关分离部署 | 可选组件 | Agent Router（原 Envoy AI Gateway）是 Agent、工具、MCP、A2A 的入口与策略路由层，不承担多模型计费、密钥账本或 fallback，不计入模型数据面候选 [来源](https://aaif.io/blog/agent-router-joins-aaif?hsLang=en)[来源](https://agentgateway.dev/docs/standalone/main/) | 与模型数据面分别验收；项目治理与迁移状态持续跟踪 |
| 路由策略与评测 | 自建评测感知路由；参考 RouteLLM 与 NadirClaw 方法 | 自建 | 通用网关只按价格、延迟或可靠性路由；AIHub 要把 harness 任务成功率和工具质量纳入决策 [来源](https://arxiv.org/abs/2406.18665) | 策略版本化、可回放、默认关闭在线学习；评测模式禁用探索 |
| 持久执行 | Temporal 语义对标；DBOS 或 Hatchet 做轻量 POC | 采用内核，自建任务契约 | Temporal 用事件历史与确定性重放，DBOS 用 Postgres checkpoint，Hatchet 支持等待时驱逐 worker [来源](https://docs.temporal.io/workflows)[来源](https://docs.dbos.dev/architecture)[来源](https://docs.hatchet.run/v1/task-eviction) | 避免持久化供应商锁定；事件与检查点可导出；幂等由 AIHub 强制 |
| 批量与 GPU 队列（外部可选集成） | 不采用为交付项；客户已有 Kueue、Argo、Ray 仅做外部端点与参考集成 | 不交付 GPU 调度器或队列产品 | AIHub 只登记外部任务与 GPU 端点，不承诺调度、抢占或吞吐 | 集群升级不影响 AIHub 控制面；不纳入发布范围 |
| 沙箱 | agent-sandbox API 与 OpenSandbox 参考；Firecracker、gVisor、Kata、microsandbox 多 runtime | 采用加自建安全控制面 | agent-sandbox 提供 Sandbox/Template/Claim/WarmPool 抽象 [来源](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/)；OpenSandbox 提供 egress 与 credential vault 设计 [来源](https://open-sandbox.ai/guides/credential-vault)；Firecracker 提供 microVM 隔离 [来源](https://github.com/firecracker-microvm/firecracker) | 不以容器或裸 Wasm 作为不可信多租户边界；Daytona 已归档并转闭源，排除出主路径 [来源](https://cdn.jsdelivr.net/gh/daytonaio/daytona@main/README.md) |
| 托管沙箱合作 | E2B BYOC 与按秒计费；microsandbox 早期合作 | 合作，不重资产自建云 | E2B Pro 150 美元每月加按秒用量，提供 BYOC 与 SOC 2 Type II [来源](https://e2b.dev/pricing)；microsandbox 强调 host 侧密钥与本地 microVM [来源](https://microsandbox.dev/pricing) | 合同要求数据可导出、运行时源码可用、补丁 SLA 与退出迁移 |
| 可观测 | OTel GenAI 与 OpenInference 双契约；自托管 Langfuse 或 Opik | 采用加自建治理层 | OTel 语义约定覆盖 GenAI 客户端与 MCP [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/)；Langfuse Core 29 美元、Pro 199 美元每月，MIT 核心加 ee 目录 [来源](https://langfuse.com/pricing) | 不把 trace UI 作为唯一数据源；字段版本化、可导出、可替换后端 |
| 评测执行 | Promptfoo、DeepEval、Inspect AI 组合 | 采用 | Promptfoo 支持声明式评测、CI 与红队 [来源](https://www.promptfoo.dev/)；Inspect AI 提供数据集、agent、工具与 scorer 组件 [来源](https://inspect.aisi.org.uk/) | 评测结果格式统一、judge 校准、防止数据污染与工具依赖漂移 |
| 模型推理（外部端点边界） | vLLM、SGLang、MindIE 等外部端点；不重写推理内核，不交付集群调度 | 仅外部端点兼容 | 开源推理引擎与模型服务 | 端点版本或容量问题降级；不作为核心交付项 |
| 模型生态与注册 | Transformers 解析、Safetensors 优先、HF 与 ModelScope 双源 | 采用加自建 canonical registry | Transformers 提供模型定义与聊天模板接口 [来源](https://github.com/huggingface/transformers)；Safetensors 避免 pickle 执行风险 [来源](https://github.com/huggingface/safetensors) | 来源白名单、哈希、许可双源核验；仿冒仓库阻断 |
| 策略与合规 | Open Policy Agent、OSCAL 与 compliance-trestle、Cloud Custodian、OpenSCAP | 采用加自建映射 | OSCAL 提供机器可读控制目录与评估模型 [来源](https://pages.nist.gov/OSCAL/)；OPA 提供策略即代码 [来源](https://github.com/open-policy-agent/opa) | 规则版本固定、策略测试、例外到期；不替代外部审计 |
| 供应链与许可 | Syft、Trivy、ScanCode、cosign、SLSA、SPDX 与 CycloneDX | 采用 | Sigstore 提供 keyless 签名与透明日志 [来源](https://docs.sigstore.dev/about/overview/)；SLSA 定义来源证明等级 [来源](https://slsa.dev/spec/v1.1/levels)；CycloneDX 支持 SBOM 与 ML-BOM [来源](https://cyclonedx.org/specification/overview/) | 五层许可模型；LiteLLM enterprise/、Langfuse ee/ 等专有目录 CI 隔离；签名只证来源不证无害；漏洞 SLA 与 VEX 例外 |

### 表 6：协议与标准适配矩阵（口径：版本与能力以 2026-12-04 公开规范/文档为准；适配需一致性测试）

| 标准/协议 | 版本与角色 | AIHub 采用方式 | 一致性测试重点 | 主要风险 | 来源 |
| --- | --- | --- | --- | --- | --- |
| MCP | 2026-07-28；工具与上下文接入 | 主线；网关支持 per-request _meta、header routing、MRTR、缓存提示 | 无状态请求、tools/call、MRTR 重试、缓存 ttl、授权与 CIMD | 破坏性变更、扩展碎片、工具投毒 | [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/) |
| A2A | v1.0；agent 间委派与发现 | 跨组织/跨 harness 委派适配；签名 Agent Card 校验 | Agent Card、Task 状态机、消息与工件、认证 | Card 伪造、令牌传播、任务内容注入 | [来源](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) |
| ACP | protocolVersion 1；编辑器与 agent 交互 | harness 接入与分发适配 | initialize 协商、capabilities、文件与终端权限 | 单厂商治理、schema 双版本误读 | [来源](https://zed.dev/blog/acp-registry) |
| AG-UI | 1.0；agent 与前端事件流 | 参考事件契约，用于人工审批与运行可视化 | 事件顺序、interrupt、共享状态、子智能体事件 | 事件伪造、权限面扩张 | [来源](https://docs.ag-ui.com/spec/1.0.md) |
| OpenTelemetry GenAI | Development；遥测语义约定 | 内部 canonical schema 为主，版本化导出 OTel | span 字段、token、工具、MCP 属性映射 | 字段漂移、prompt 隐私、MCP 约定滞后 | [来源](https://opentelemetry.io/docs/specs/semconv/gen-ai/) |
| OpenInference | 语义与埋点规范；LLM/agent/tool/retriever span | 与 OTel 并行映射，避免单一平台 SDK 锁定 | span kind、属性、评测与脱敏 | 与 GenAI 约定重叠、字段不一致 | [来源](https://github.com/Arize-ai/openinference) |
| OpenAI Chat Completions 与 Responses | 模型接入公共接口 | 最低公共接口；区分 Chat 与 Responses 语义 | 流式、工具、结构化输出、reasoning、错误码、缓存 | 语义差异被“兼容”掩盖 | [来源](https://openrouter.ai/docs/overview) |
| Anthropic Messages | 模型接入原生协议 | 原生端点；工具、thinking、PDF 与 system 语义显式建模 | 消息结构、工具调用、扩展思考、流式 | 兼容层丢字段、区域与数据政策差异 | [来源](https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-a-message.md) |
| Gemini 原生协议 | generateContent 与多模态 | 原生适配器；多模态与长上下文测试 | 内容结构、函数调用、流式、安全设置 | 协议能力与 OpenAI 兼容层不等价 | [来源](https://ai.google.dev/api/generate-content) |
| OAuth 2.1、OIDC、SCIM、CIMD | 身份与授权基础 | 企业 SSO、SCIM 供应、MCP 客户端身份 | 令牌受众、作用域、轮换、撤销 | 委托混淆、长时凭证扩散 | [来源](https://blog.modelcontextprotocol.io/posts/2026-07-28/) |
| AP2 | v0.2；agent 支付与授权凭证 | 观察，不在核心路径 | 与 commerce 场景集成的授权证据 | 版本早期、治理迁移 | [来源](https://ap2-protocol.org/) |
| AGENTS.md 与 Agent Skills | AAIF 生态指令与技能层 | 纳入能力护照与评测维度 | 指令遵循、技能加载、权限提示 | 技能供应链与提示注入 | [来源](https://aaif.io/) |

### 表 7：能力护照字段模型（口径：AIHub 自建 schema，2026-12-04 草案；字段为产品设计，不引用第三方评级）

| 领域 | 必填字段 | 证据来源 | 刷新策略 | 使用场景 |
| --- | --- | --- | --- | --- |
| 身份 | canonical ID、别名、发布者、签名、来源 URL | 发布者签名、目录 API | 发布时与每日校验 | 注册、路由、审计 |
| 模型制品 | provider、模型版本、revision、权重哈希、格式、量化 | 仓库 API、制品哈希、签名 | 发布时与每周 | 可复现评测、许可判定 |
| 模型能力 | 上下文、模态、工具调用、结构化输出、reasoning、缓存 | 文档声明与探测结果 | 版本变更时 | 路由与 harness 配置 |
| 模型商业 | 标价、单位、缓存折扣、区域差异、更新时间 | 官方价格页与账单回读 | 每日价格快照 | 成本预估与 FinOps |
| 模型许可 | 代码许可、权重许可、数据条款、API 条款、AUP | LICENSE 原文、模型卡、服务条款 | 发布时与条款变更监控 | 商业托管与再分发 |
| harness 身份 | 名称、版本、构建、来源、签名 | 仓库 release、镜像 digest | 发布时 | 适配器兼容与回归 |
| harness 行为 | 任务循环、工具权限、子智能体、审批、checkpoint | 文档与行为测试 | 每次升级 | 评测、治理与迁移 |
| 协议 | 协议版本、传输、扩展、认证、错误语义 | 规范与一致性测试 | 每次连接与版本变更 | 兼容性矩阵 |
| 环境 | 镜像 digest、运行时、网络策略、资源配额 | 沙箱编排系统 | 每次任务 | 复现与安全 |
| 评测 | 任务集版本、样本量、指标、置信区间、judge 版本 | 评测运行记录 | 每次评测 | 路由、采购与发布门 |
| 安全 | 隔离级别、漏洞状态、SBOM、签名、红队结果 | 扫描器、SBOM、渗透报告 | 持续 | 认证与准入 |
| 合规 | 数据区域、资质与评估范围、出口分类、保留期 | 法务评估、外部审计或测评报告、区域配置 | 变更时与季度 | 主权部署与合同 |
| 成本与性能 | token 成本、延迟分布、沙箱秒、缓存命中 | 网关账本、trace、压测 | 持续 | 单位经济与 SLO |
| 生命周期 | 发布日期、弃用、维护状态、替代建议 | 上游公告、仓库元数据 | 每日 | 版本退役与迁移 |

## 5 产品矩阵、版本路线与质量门

### 5.1 产品组合

**单楔子与可证伪目标。** MVP 只验证一个可证伪命题：在受监管企业的私有化场景中，经过能力护照与协议一致性测试的组合评测，能否比客户现有单一模型或单一 harness 基线以可接受成本提高每成功任务质量，并形成可复用证据。预注册任务族、基线、预算、样本量与停止规则；若 3 至 5 家设计伙伴中不足 2 家达到预设质量或成本阈值，回到问题定义而不扩大路线。MVP 只交付能力护照、协议一致性、单任务族私有评测与证据导出；模型网关、沙箱、观测采用 adopt 或 partner，不交付 GPU 集群调度器或推理内核；任务图、多 runtime、气隙、多区域、自适应路由、OEM 与基金会治理后置到 V2 或 2029，不进入 MVP 承诺。

AIHub 产品按“注册、验证、评测、路由、编排、执行、观测、治理、主权交付”组织，而不是按模型或 harness 组织。**AIHub Core** 采用 Apache-2.0 开源，包含统一 schema、SDK/CLI、适配器接口、基础注册表、兼容性测试、单团队部署与基础 OTel 导出；它是采用入口与社区飞轮。**Registry** 提供能力护照、模型与 harness 目录、许可与版本生命周期管理。**Conformance** 提供模型、协议、harness 与工具的一致性验证报告。**Evaluate** 提供私有评测集、评分器校准、回归门禁与统计报告。**Router** 提供多协议模型入口、预算、限流、钉选评测模式、成本归因与策略路由。**Orchestrate** 提供任务图、持久执行、人工审批与检查点；状态导出/恢复仅限已验适配器并标注不互操作部分。**Sandbox** 提供多 runtime 隔离、egress 策略、密钥代理与签名审计。**Observe** 提供 canonical trace、证据仓库、SIEM 导出与回放。**Govern** 提供 SSO、SCIM、RBAC/ABAC、策略、配额、数据驻留、许可与合规证据。**Sovereign** 提供气隙安装、离线升级、国产硬件与本地认证适配、长期支持。**Cloud** 是托管形态，**OEM** 是嵌入与白标授权。

### 表 8：产品与版本能力矩阵（口径：产品规划，2026-12-04 设定；“受限”表示需要商业版或满足条件；性能与认证目标不是承诺）

| 能力 | Core 社区版 | Team | Enterprise | Sovereign | OEM | 首次交付 |
| --- | --- | --- | --- | --- | --- | --- |
| 能力护照 schema 与注册表 | 有，单团队本地 | 有，托管 | 有，多租户与私有化 | 有，离线目录 | 有，可嵌入 | MVP |
| 模型目录连接器 | 有，HF、ModelScope、常见 provider | 有 | 有，私有目录与审批 | 有，离线镜像 | 有 | MVP 至 V1 |
| harness 适配器 SDK | 有 | 有 | 有，版本矩阵与 LTS | 有 | 有 | MVP 至 V1 |
| 协议一致性测试 | 基础 MVP 用例 | 完整 | 完整加自定义用例 | 完整离线 | 受限 | MVP 基础，V1 完整 |
| 模型网关与预算 | 基础，BYOK | 有，团队配额 | 有，RBAC、审计、区域策略 | 有，离线网关 | 有 | MVP 至 V1 |
| 钉选评测模式 | 有 | 有 | 有，强制策略 | 有 | 有 | MVP |
| 私有评测集与回归 | 基础 | 有 | 有，审批与证据签名 | 有 | 受限 | MVP 至 V1 |
| 任务图与持久执行 | 单节点基础 | 有，托管 | 有，高可用与多区域 | 有，离线 | 有 | V1 |
| 人工审批与 HITL | 基础 | 有 | 有，策略与双人复核 | 有 | 受限 | V1 |
| 沙箱多 runtime | 容器与 gVisor | 托管 microVM | 有，microVM、gVisor、Kata、TEE 选项 | 有，本地硬件与气隙 | 适配 | MVP 至 V2 |
| 密钥代理与配额 | 基础环境变量隔离 | 有 | 有，KMS、轮换、租户配额 | 有，国密与本地 KMS 适配 | 有 | V1 |
| 审计与不可篡改存储 | 本地日志 | 有，托管导出 | 有，WORM、SIEM、审计保留 | 有，本地存储 | 受限 | V1 |
| OTel 与证据导出 | 有 | 有 | 有，签名报告 | 有，离线导出 | 受限 | MVP |
| SSO、SCIM、RBAC、ABAC | 无 | SSO 基础 | 有 | 有 | 按宿主集成 | V1 |
| 数据驻留与多区域 | 无 | 单区域选项 | 有多区域策略 | 有，本地与主权云 | 按宿主 | V1 至 V2 |
| 许可、SBOM 与供应链门禁 | 基础扫描 | 有 | 有，策略与例外审批 | 有，离线漏洞库 | 受限 | MVP 至 V1 |
| OSCAL 与合规证据包 | 无 | 无 | 有，SOC 2 与 ISO 控制映射，非证书 | 有，FedRAMP 20x、CMMC、等保控制映射与测评证据，非授权本身 | 受限 | V2 |
| 气隙与离线升级 | 无 | 无 | 受限 | 有 | 按宿主 | V2 |
| 多租户计费与用量 | 无 | 有 | 有，合同与分摊 | 有 | 有 | V1 |
| OEM 白标与嵌入 | 无 | 无 | 受限 | 受限 | 有 | V2 |
| SLA 与长期支持 | 社区 | 标准 | 企业 SLA | 主权 SLA | 合同 | V1 起 |

### 5.2 MVP、V1、V2 路线

**MVP 目标（2027-Q1 至 2027-Q2）** 是证明“同一任务在受测模型与 harness 组合上可复现比较，并能驱动一个治理门”。范围控制在一个可审计闭环：能力护照 schema、三个模型接入族、三个 harness 适配器、九个基础组合并扩展至二十个可选组合、一个任务族私有评测集、基础 OTel trace、单租户或客户 VPC 部署、采用合作沙箱与基础审计；预注册停止规则见 5.1。

**V1 目标（2027-Q3 至 2027-Q4）** 是达到可采购的企业治理版本：多租户或私有化、SSO/SCIM、RBAC/ABAC、审计导出、密钥代理、持久任务、人工审批、策略路由、至少八个经复测的 harness 适配器、采用单一合作沙箱与 SOC 2 Type I 准备（多 runtime 后置到 V2）。V1 的销售对象是受监管企业为主，2028 起在授权与伙伴前置后服务非涉密政府试点；验收包含故障注入、权限绕过测试与第三方渗透测试；气隙只做离线部署预研，不作为 V1 验收。

**V2 目标（2028-Q1 至 2028-Q4）** 是形成授权证据回归与主权交付：V2 开发期与 V1.5 在 2028-Q1-Q2 并行，2028-Q2 为候选、Q4 GA；自适应路由只在预注册评测支持时开启，授权与脱敏数据集的回归闭环、OSCAL 证据包、FedRAMP 20x 与 CMMC 合规准备（不承诺获授权）、ISO 27001 与 ISO 42001、国产硬件与等保/密评适配、OEM 嵌入（须授权）、验证生态；不承诺跨 harness 状态迁移，状态导出与恢复只在已验适配器内提供并标注不互操作部分。

### 表 9：MVP 至 V2 里程碑与验收（口径：规划时间表，2026-12-04 设定；日期相对 2027-01 启动）

| 阶段 | 时间 | 主要交付 | 验收口径 | 商业化动作 |
| --- | --- | --- | --- | --- |
| 设计合作 | 2027-Q1 至 2027-Q2 | 3 至 5 家付费设计伙伴与 2 至 3 家探索性伙伴、威胁模型、数据分类、任务集 v0 | 2027-Q2 前 3 至 5 家付费试点 LOI，完成 DPIA、安全问卷与出口/隐私前置 | 付费或低价试点；不把探索伙伴计入基准收入 |
| MVP | 2027-01 至 2027-06 | Core 开源、Registry、Conformance 基础、Evaluate 单任务族、证据导出；网关与沙箱采用合作 | 3 模型族、3 harness、9 个基础组合扩展至 20、1 任务族、可复现报告、穿透测试无严重缺陷 | 3 至 5 个付费试点、预注册停止规则 |
| V1 | 2027-07 至 2027-12 | Enterprise、持久任务、Govern 基础、审计与配额、单一合作沙箱 | 8 个经复测 harness、SSO/RBAC、故障注入、SOC 2 Type I 审计完成并取得报告、离线部署预研 | 10 家 toB 基准客户，进入采购清单 |
| V1.5 | 2028-01 至 2028-06 | 多区域、计费、策略路由、证据导出、连接器市场 | 多租户隔离测试、计费对账、SLO 连续 90 天达标 | 渠道与云市场试点 |
| V2 | 2028-01 至 2028-12 | 自适应路由、数据飞轮、OSCAL、ISO、主权版、OEM；与 V1.5 在 Q1-Q2 并行，Q2 候选、Q4 GA | 回归门自动化、认证审计通过、气隙现场验收、OEM 集成测试 | 主权合同与 OEM 合同 |
| 规模化 | 2029 至 2031 | 行业任务包、国产化矩阵、FedRAMP 20x 与等保测评路径、区域交付 | 年度审计、评估与授权结果、客户续约率、单位经济达标 | 渠道规模化与区域扩张 |

### 5.3 质量门

AIHub 用三类质量门把“可发布”从主观判断变成证据：发布门控制版本是否可进入生产；评测门控制模型×harness 结论是否可信；安全与供应链门控制制品与代码是否可运行。任何门失败默认阻断，例外必须记录 owner、范围、到期日、补偿控制与回滚点；例外每周复核，到期自动失效。

### 表 10：版本发布质量门（口径：内部发布标准，2026-12-04 设定；阻断项不可用豁免绕过）

| 门 | 时点 | 准入条件 | 必须证据 | 阻断规则 | 责任角色 |
| --- | --- | --- | --- | --- | --- |
| G0 范围与设计 | 需求冻结前 | 问题陈述、边界、数据流、滥用场景、成功指标 | 设计评审记录、威胁模型、DPIA 初稿 | 未完成数据分类或权限模型不得开发 | 产品负责人与安全负责人 |
| G1 代码质量 | 合并前 | 单元测试、集成测试、静态分析、代码评审 | 测试报告、覆盖率趋势、SAST 结果 | 关键路径测试失败、严重静态缺陷阻断 | 工程负责人 |
| G2 评测可信 | 发布候选 | 钉选配置、固定数据、评分器版本、重复运行 | 评测报告、置信区间、失败分类、成本 | 评测模式出现回退或 served model 不符阻断 | 评测负责人 |
| G3 兼容性 | 发布候选 | 模型、协议、harness、工具矩阵通过 | 一致性矩阵报告、版本指纹 | 核心协议或前五 harness 回归失败阻断 | 适配器负责人 |
| G4 韧性与性能 | 发布候选 | 故障注入、恢复、限流、容量测试 | 恢复时间、错误率、成本曲线 | 恢复失败、租户越界、预算失控阻断 | SRE 负责人 |
| G5 安全与供应链 | 发布前 | 威胁测试、SBOM、签名、漏洞处置 | 渗透报告、SBOM、签名验证、漏洞清单 | 严重漏洞、未签名制品、密钥泄漏阻断 | 安全与合规负责人 |
| G6 合规与许可 | 发布前 | 模型与数据五层权利结论；provider 转售、嵌入、白标与统一账单书面授权（如适用）；开源与依赖许可清单；数据区域与 DPA、BAA；出口分类与制裁筛查；目标市场适用义务（EU 角色与 Article 50、GPAI 文档；中国安全评估、算法备案、内容标识、PIPL、数据出境、商用密码、ICP；FedRAMP、CMMC、等保状态） | 权利与授权文件、许可报告与 SBOM、DPA 与传输机制、出口与筛查记录、市场准入清单、表 33 法域矩阵 | 禁止许可、未授权转售或白标、受控数据越界、上市义务未完成、未审批例外阻断 | 法务与合规负责人 |
| G7 现场就绪 | GA 前 | 文档、升级、回滚、支持、状态页 | 安装与回滚演练、支持演练 | 无法离线安装或无法回滚阻断 | 客户成功与交付负责人 |

### 表 11：评测与可复现性质量门（口径：内部统计门槛，样本与阈值随任务族配置；数字为目标值，不是外部认证）

| 维度 | 门槛 | 测量方法 | 证据与保留 | 触发动作 |
| --- | --- | --- | --- | --- |
| 配置钉选 | served model、provider 端点与版本串、harness 指纹匹配率 100%；闭源 API 无权重哈希时以 provider 版本与条款为证据 | 关闭 fallback、自动路由与共享缓存，记录实际模型与版本 | 运行清单、网关账本、trace | 任一不匹配判失败并重跑 |
| 黄金集覆盖 | 每任务族经 power 分析，至少 200 条冻结样本；以配对置信区间判定 | 分层抽样、版本化数据、内容哈希 | 数据集卡、哈希、拆分记录、power 计算 | 覆盖不足不得发布结论 |
| 重复性 | 同配置重复运行报告方差与置信区间，满足预注册容差 | 固定种子、镜像、协议与参数重复 | 原始结果、方差与区间 | 超容差先查 harness 与环境 |
| 回归阈值 | 配对 95% 置信区间下界低于 -2 个百分点或超出预注册等价界阻断 | 相对当前生产基线、配对比较 | 置信区间与失败样本 | 阻断发布或降级为实验 |
| 成本阈值 | 单任务成本上升超过 15% 需审批 | 网关 token 账本加沙箱秒加工具费用 | 成本明细与口径 | 超过预算自动切回基线 |
| 延迟阈值 | p95 延迟上升超过 20% 阻断 | 端到端与首 token 分开统计 | 直方图与原始 trace | 调查网关或沙箱瓶颈 |
| 评分器校准 | 加权 κ 达到 0.8 或采用预注册仲裁与人工复核规则 | 双盲抽检至少 10% 样本，计算加权一致性 | judge 版本、提示、抽检记录 | 不一致则校准或换评分器 |
| 安全评测 | 严重安全事件为零容忍 | 工具投毒、提示注入、越权、数据外泄用例集 | 攻击用例、trace、处置记录 | 任一严重事件阻断 |
| 可复现材料 | 复现包可在独立环境重跑 | 容器 digest、配置、数据版本与命令 | 签名复现包 | 无法复现则撤回结论 |

### 表 12：安全与供应链质量门（口径：内部发布门槛与目标，2026-12-04 设定；认证结论以外部机构为准）

| 控制域 | 最低门槛 | 验证方式 | 证据 | 例外与到期 |
| --- | --- | --- | --- | --- |
| 威胁建模 | 新架构或新数据流必须更新威胁模型 | 设计评审与滥用场景清单 | 威胁模型版本记录 | 例外不超过 30 天 |
| 代码安全 | 严重与高危静态缺陷清零；密钥扫描零命中 | SAST、SCA、secret scan | 扫描报告与修复记录 | 仅允许有补偿控制的中危例外 |
| 漏洞响应 | 已知被利用漏洞 7 天内修复，严重漏洞 30 天内，高危 90 天内 | 漏洞台账与 SLA 统计 | 漏洞与修复证据、VEX | 例外需安全负责人批准并设到期 |
| SBOM 与许可 | 每个制品提供 SPDX 与 CycloneDX；禁止许可零命中 | 生成、比对与策略评估 | SBOM、许可报告、归属文件 | 禁止许可不得例外 |
| 模型与数据权利 | 每个模型 revision 有五层权利结论；默认不镜像权重，离线与 OEM 需授权 | 许可审核、来源白名单、哈希与 ML-BOM 验证 | 许可文本、AUP、审批记录、ML-BOM | 禁止未授权镜像、再分发或商业托管；例外需法务批准 |
| 制品签名 | 镜像、模型与包使用签名，验证失败拒绝运行；签名只证明来源与完整性，不证明无害或不侵权 | Sigstore 或 Notation 验证；恶意文件与沙箱逃逸测试 | 签名与透明日志记录；扫描与红队报告 | 离线环境使用本地信任根；未签名制品不得运行 |
| 沙箱隔离 | 不可信代码默认 microVM 或 gVisor/Kata；容器不作为租户边界 | 逃逸测试、默认策略检查 | 测试报告与策略快照 | 低风险插件可使用 Wasm 隔离 |
| 密钥隔离 | 真实凭据不进入 guest 与快照；默认拒绝出网 | 密钥代理测试、快照扫描 | 事件日志与测试结果 | 无例外 |
| 审计完整性 | 生命周期、执行、文件、网络、密钥使用可追溯 | 事件覆盖测试、篡改检测 | 签名审计与 SIEM 记录 | 无审计不得进入生产 |
| 数据保护 | 静态与传输加密、租户隔离、删除与导出演练；DPA、SCC、DPF、BAA（如适用）按客户与法域 | 加密配置、隔离与删除测试、传输机制核对 | 密钥管理记录、DPIA、演练报告 | 区域限制例外需客户书面同意 |
| 供应链来源 | 构建达到 SLSA 目标等级并保留 provenance | 构建平台验证与抽检 | provenance 与构建日志 | V1 达到 SLSA Build 2，V2 争取 Build 3 |
| 外部验证 | 每年至少一次渗透测试，重大架构变更后加测 | 第三方测试与复测 | 报告与整改闭环 | 未关闭严重问题不得 GA |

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

### 7.1 竞争分层

AIHub 的竞争不是单一赛道，而是六个相邻层的组合：模型与平台巨头把 agent 运行与治理内建到云和套件；观测评测厂商向运行时延伸；模型网关把路由、预算与密钥商品化；低代码平台占据业务用户入口；沙箱与持久执行厂商提供底层能力；编码 harness 厂商直接掌握开发者工作流。AIHub 的机会不在任何单层内部正面替换，而在跨层的中立控制面：把模型、harness、工具、沙箱、预算与证据统一起来，并允许每一层被替换。

### 表 15：竞品格局（口径：公开资料与价格抓取时点 2026-12-04；类型与优劣为 AIHub 分析判断，价格以合同为准）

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
| 间接 | Dify 与 Flowise | 低代码 AI 应用、工作流与知识平台 | Dify Cloud Professional 590 美元每 workspace 每年、Team 1,590 美元，页面提示 2026-12-14 可能调整 [来源](https://dify.ai/pricing)；Flowise 已宣布日落 [来源](https://flowiseai.com/sunset) | 快速搭建与社区规模 | 自定义许可限制多租户，平台锁定，缺跨 harness 评测 | 集成导入导出与企业治理，不重画布 | [来源](https://cdn.jsdelivr.net/gh/langgenius/dify@main/LICENSE) |
| 间接 | Langfuse 与 ClickHouse | 开源 trace、评测、提示管理与网关，OTel 原生 | Hobby 免费；Core 29 美元每月；Pro 199 美元每月；超出 8 美元每 10 万 units [来源](https://langfuse.com/pricing) | OTel 生态、可自托管、社区强 | trace 为主，缺运行时强制执行与 harness 语义 | 作为可插拔观测后端，证据层自建 | [来源](https://langfuse.com/security) |
| 间接 | Braintrust | 评测、观测与实验平台，闭源 SaaS 加企业治理 | Starter 免费：1 GB 处理后数据，超出 4 美元每 GB；10k scores 超出 2.50 美元每千；14 天保留。Pro 249 美元每月：5 GB，超出 3 美元每 GB；50k scores 超出 1.50 美元每千；30 天保留加 0.50 美元每 GB 每月 [来源](https://www.braintrust.dev/pricing) | 评测体验与企业功能 | 闭源绑定，跨模型治理与私有部署有限 | 企业评测项目竞争，可作为结果后端合作 | [来源](https://www.braintrust.dev/pricing) |
| 间接 | Promptfoo | 开源评测、CI 回归、红队与安全测试 | Community 免费，含每月 10k red-team probes（评测功能不限）；Enterprise 询价 [来源](https://www.promptfoo.dev/pricing) | MIT、CI 友好、多模型 | 被 OpenAI 收购后的中立性需观察；非运行时治理 | 采用为评测执行器，与其收购方保持距离 | [来源](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) |
| 间接 | Arize Phoenix 与 Arize AX | OTel 观测、评测、数据集与商业平台 | AX Pro 50 美元每月；Phoenix 开源但为 ELv2 [来源](https://arize.com/docs/ax/security-and-settings/pricing-and-usage.md) | 评测与 OTel 语义强 | ELv2 限制托管服务，商业闭源边界 | 仅在后端可替换与许可允许的范围采用 | [来源](https://cdn.jsdelivr.net/gh/Arize-ai/phoenix@main/LICENSE) |
| 间接 | E2B、OpenSandbox 与 Cloudflare Sandbox | Agent 沙箱运行时与控制面，microVM、隔离、BYOC 或边缘 | E2B Pro 150 美元每月加按秒用量 [来源](https://e2b.dev/pricing)；Cloudflare Workers Paid 5 美元每月加容器用量 [来源](https://developers.cloudflare.com/containers/platform/pricing/index.md)；OpenSandbox 开源免费 [来源](https://www.linuxfoundation.org/press/agentic-ai-foundation-announces-four-new-projects-agent-skills-open-responses-openenv-and-opensandbox) | 隔离与容量能力成熟 | 缺评测路由与多租户治理；平台或锁定风险 | 作为运行后端与标准，安全控制面自建 | [来源](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/) |
| 间接 | Temporal、Argo 与 Kueue | Temporal 持久执行；Argo 与 Kueue 仅作 K8s 外部可选集成 | Temporal Cloud 每百万 actions 50 美元起 [来源](https://temporal.io/pricing) | 可靠性语义成熟 | Argo 与 Kueue 不是 AIHub 交付项；仅参考集成 | 仅采用 Temporal 作为可选内核；其他不交付 | [来源](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai) |
| 间接 | OpenHands、OpenCode、Cline、Goose、Qwen Code | 开源编码与通用 harness，含权限、MCP、子代理与部分沙箱 | OpenHands Teams 500 美元每月含 10 席，额外 50 美元每席 [来源](https://www.openhands.dev/pricing)；OpenCode Go 10 美元、Go Plus 40 美元每月 [来源](https://opencode.ai/console/go.md)；ClinePass 9.99 美元每月 [来源](https://docs.cline.bot/getting-started/clinepass.md) | 开源、迭代快、开发者体验强 | 薄 harness 商业难，安全边界不一致，能力碎片化 | 作为适配对象与执行引擎，治理层统一 | [来源](https://docs.openhands.dev/sdk/guides/security.md) |
| 间接 | Claude Code、Codex CLI、Gemini CLI 与 GitHub Copilot | 模型厂商垂直整合的编码 agent，模型加订阅加云闭环 | Claude 订阅与 API 按官网；Codex 包含在 ChatGPT 付费计划与 API 中 [来源](https://claude.com/pricing) | 模型、harness、分发一体化，体验强 | 模型锁定，权限与沙箱边界不一，企业跨供应商治理弱 | 作为首选 harness 适配对象，同时保持替代与审计 | [来源](https://code.claude.com/docs/en/sandboxing.md) |
| 潜在 | Hugging Face 与 ModelScope | 模型与数据集目录、模型定义、推理与托管入口 | Hugging Face Pro 9 美元每月，Team 20 美元每用户每月，Enterprise 50 美元每用户每月（官方页索引口径）[来源](https://huggingface.co/pricing) | 模型分发与元数据生态 | 目录不是治理层；被收购或平台整合风险 | 双源目录合作与兼容，不依赖单一 Hub | [来源](https://github.com/huggingface/transformers) |
| 潜在 | 云厂商、系统集成商与安全厂商 | 把身份、网关、观测、沙箱与合规打包进云或安全平台 | 各自合同与用量计价，未统一 | 渠道、认证与客户关系 | 中立性弱、跨云差、创新受产品线约束 | 渠道合作与互补，保持可迁移 | [来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 潜在 | 中国企业模型与云平台 | 模型、云、私有化与办公生态入口，部分提供模型评测或网关 | 多为定制报价或按云资源计费 | 本地渠道、私有化与价格 | 跨模型中立治理与国际互操作弱，合规义务需本地核验 | 中国区可作为渠道与后端，治理证据层竞争 | [来源](https://github.com/QwenLM/Qwen3.8) |
| 间接 | 企业自建与开源拼装 | 用开源评估、观测、网关与沙箱自行拼装控制面 | 主要是人力与云成本 | 可完全自控、可定制 | 维护成本高、证据不统一、难通过独立审计 | AIHub 提供预集成治理与证据，而非要求替换现有组件 | [来源](https://docs.litellm.ai/docs/enterprise) |

**表 15 价格口径。** 表中价格为 2026-12-04 公开页面或官方索引的标价，未含税，成交价以合同为准；AWS 按 us-east-1 区域和代际区分，Dify 页面提示 2026-12-14 调整，OpenRouter 费率来自其自身与 provider 的协议，不构成 AIHub 直接收费或转售的依据。

**相邻竞品说明。** TensorZero、NadirClaw、vLLM Semantic Router 等细分路由或评测项目归入模型路由或观测相邻层，不与本表模型数据面混同；能力与许可详见模型页引用来源。

### 7.2 差异化定位

**第一，模型×harness 的双向证据。** ShellBench 在 100 个日常任务、19 个模型、5 个 harness、3 个推理强度、84,600 次尝试中发现：跨模型通过率中位数差 47.9 个百分点，跨 harness 中位数差 8.3 个百分点；在五个最高分模型中两个差异分别为 7.9 与 9.6 个百分点 [来源](https://arxiv.org/abs/2611.32946)。编码 harness 研究在 411 个可联合评估 issue 上显示同一模型在不同 harness 下存在大量独占成功 [来源](https://arxiv.org/abs/2611.38385)；HAL 用模型、scaffold、基准三维评估并公开 21,730 次 rollout 与 2.5B token 日志 [来源](https://arxiv.org/abs/2510.11977)。这些结果说明：只报模型分数会误导采购，只绑一个 harness 会损失可用能力。AIHub 的产品核心就是双向矩阵、交互项与统计置信。

**第二，评测不是一次性报告。** AIHub 把评测结果转成路由快照、预算与门禁，再把生产失败样本在客户授权与脱敏前提下回流为新评测集；每次路由决策绑定模型快照、harness digest、策略包与评测版本，可回放、可审计、可回滚。评测方法公开、任务隔离，不按付费改变结果；第三方执行器与观测后端保持可替换，避免把中立承诺建立在单一被并购产品上。

**第三，可迁移而不是锁定。** 核心 SDK、schema 与适配器开源；模型网关、观测后端、沙箱 runtime、任务引擎均可替换；客户数据、trace 与评测结果可导出为标准格式；合同承诺退出迁移支持。与云平台或套件相比，这是结构性差异，而不是价格差异。

**第四，运行时强制执行。** AIHub 不把模型判断当安全边界：权限、命令、网络、文件、子代理继承、工具调用与密钥由独立策略代理与沙箱执行。Codex 的 sandbox_mode 与 approval_policy 组合、Claude Code 的 deny/ask/allow 规则、OpenHands 的 confirmation policy 都是参考；AIHub 将它们提升为跨 harness 的统一策略。MCP 工具投毒与提示注入是跨协议风险，必须通过签名、允许列表、结果隔离与红队评测控制 [来源](https://aclanthology.org/2026.emnlp-demos.20/)。

**第五，主权与合规交付。** 各平台在中国等保、密评、信创、数据跨境与本地行业条款上的适配能力需逐项验证；AIHub 以 BYOC、本地、气隙、证据包与本地合规和测评伙伴形成差异。不同地区的平台在跨模型、多 harness、国际标准与全球开源生态上的开放度不一，AIHub 以中立、可验证的合规证据连接两边，不作未经证实的比较断言。

### 7.3 护城河、证据与竞争边界

**中立不是护城河。** 独立性只是采购准入与治理条件，不能抵消云平台内建治理、协议由 AAIF 等基金会托管、工具被并购与客户自建能力。AIHub 的可持续差异来自受监管私有化场景的“可复演证据、合规交付与迁移和回滚 SLA”，而不是自称为唯一中立者或宣称数据网络效应。云厂商是渠道与集成对象，工具并购要求可导出与后端可替换；验证与评测不接受付费改结果，赞助与利益冲突公开披露，规范与验证方法在 V1 前进入中立治理评审并承诺 TSC 多数独立、双执行器与可 fork。

**数据与飞轮边界。** 客户数据默认不用于训练、不跨租户共享；客户选择以可撤回的 opt-in 方式参与聚合的基准数据交换或行业任务包，需单独 DPA 与用途限制，不参与不影响服务功能。飞轮是客户自身授权数据在单租户内的评测-路由-回归闭环，加上公开方法、开源适配器与社区任务集形成的生态，而不是占有跨客户私有数据。证据带版本与失效期，价格或模型版本变化触发复测；无法复测的结论不作为销售承诺。

**护城河按时间。** 短期（2027 至 2028）是可证伪的产品与证据：预注册评测、统一治理门、可导出与回滚 SLA、首批受监管私有化案例；中期（2028 至 2030）是合规交付资产与任务库、伙伴网络、评估与验证记录；长期（2030 以后）是标准参与与证据连续性带来的信任，而不是数据锁定。客户可带走全部数据、trace 与评测结果，迁移成本来自证据连续性而非人为壁垒。

**不竞争的边界。** 不与模型厂商比模型能力；不与 Claude Code、Codex、OpenCode 比 TUI；不与 LiteLLM、OpenRouter 比 provider 数量；不与 Langfuse、Braintrust 比 trace UI；不与 E2B、Cloudflare 比全球沙箱容量；不与 Dify、Salesforce、ServiceNow 比业务画布；不与 Palantir 比政府数据平台；不与云厂商比通用治理免费捆绑。AIHub 的销售话术落到“受测组合证据、强制执行、可迁移与合规交付”。

**竞争响应。** 面对云平台内置治理，强调跨云、私有化、独立审计与可导出；面对网关商品化，采用而非重造；面对观测评测平台并购，保持后端可替换并以运行时闭环差异；面对 harness 厂商垂直整合，做首选适配与安全增强并提供第二来源；面对价格战，拒绝按 token 补贴，默认 BYOK，以平台订阅、治理与证据收费；面对企业自建，提供托管或私有化增强而不是与其对抗。
## 8 商业模式、定价假设与单位经济

### 8.1 商业模式、合同边界与 API 条款

AIHub 采用“开源核心加商业治理、订阅加用量、许可加服务、托管加私有化”的混合模式。收入来源包括：企业订阅，按组织、席位与环境收取平台费；托管平台用量，按评测运行、trace 单位、沙箱资源与控制面运维收费，但明确不含模型 API token；私有化与主权许可，含离线包、长期支持与合规证据；OEM 嵌入式许可；以及按独立合同核算的实施、迁移与培训服务。一次性专业服务与模型 token 均不进入基准经常性收入模型，避免把低毛利或第三方流水计为自身收入。模型 API 默认由客户与模型提供商直接签约（BYOK），API 密钥归客户或许可的受控密钥库，AIHub 不转交、不转租账户，也不以消费者订阅凭证作为第三方产品后端。Anthropic 商业条款限制未经明确批准的转售，OpenAI 服务协议限制账户与 API key 转售或转让 [来源](https://www.anthropic.com/legal/commercial-terms)[来源](https://openai.com/policies/services-agreement/)。

**Provider 授权门。** 统一账单、托管模型网关代收费、OEM 白标、品牌嵌入或任何以 AIHub 自身账户承接模型调用的功能，必须先取得相应提供商关于转售、嵌入、白标、品牌、区域、数据处理与结算的书面授权，并通过表 10 的 G6 门。第三方网关与 SDK 的使用也须遵守其许可证与服务条款；其他网关收取平台费的事实不构成 AIHub 的权利依据。上线前明确 AIHub 在合同中是服务商还是代理人，按 ASC 606 与 IFRS 15 判断主净额，完成税率、VAT/GST、预扣税、转让定价、退款与发票处理；未取得授权时只提供 BYOK 配置、用量可视化与治理，不代收模型费用。未经授权不得使用 Claude Code、Codex CLI 等消费者订阅凭证为第三方产品提供后端。

**收入结构假设。** 基准情景 2031 年订阅与许可约占 75%，托管平台用量约占 10%，支持与嵌入式服务约占 5%，OEM 许可约占 10%；toC 不承担经常性收入，一次性实施服务按成本加成单独核算。该结构是规划假设，不是承诺。开源社区不直接贡献收入，但贡献适配器、任务集、文档、缺陷发现与人才线索。商业版边界遵守表 19：协议、schema、适配器与核心运行时保持开源；企业身份、审计保留、合规证据、主权交付、长期支持与托管运维收费；已发布开源代码不因商业压力回撤许可。

**合同原则。** 年度预付标准折扣为 10% 至 15%，多年合同 15% 至 25%，已在表 16 标价中折算，不重复叠加，且不得低于成本底线；客户完成安全评审与 DPA 后签约。商业、联邦、国防、中国政务分别使用合同模板与 flow-down 矩阵；政府合同不能假设接受商业标准条款，FAR 与 DFARS 强制条款、数据权利、审计、价格合理性、CMMC 与 FedRAMP 条款、组织利益冲突、SAM 与 CAGE 登记及 GSA 价格披露要求按合同修改。所有合同明确上游 AUP 与 provider 条款背靠背传递、数据所有权、导出与删除、审计权、责任限制、出口与制裁、反贿赂、退款与终止、API 密钥处理与不得转售；代理与经销商须做尽调、FCPA、英国反贿赂法与中国反不正当竞争合规培训。

### 表 16：定价假设与包装（口径：AIHub 自定标价假设，2026-12-04 设定；未含税，非公开报价，成交价以合同为准；模型 API 默认 BYOK 直签，转售、白标与统一账单须 provider 书面授权）

| 版本或收入项 | 目标客群 | 计费单位 | 规划标价假设 | 包含内容 | 超量与用量规则 | 目标毛利假设 | 公开对标锚点 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Core 社区版 | 开发者、评估用户 | 开源许可 | 免费 | 核心协议、SDK、适配器、单团队本地部署、基础评测 | 无商业 SLA | 不适用 | Apache-2.0 生态；OpenHands 开源核心与付费企业版并存 [来源](https://www.openhands.dev/pricing) |
| Developer Pro | 个人开发者 | 每用户月或年 | 20 美元每月或 204 美元每年，年付约 15% 折扣 | 个人云工作区、有限评测与沙箱额度、社区支持 | 超出按量计费；不进入基准收入模型 | 80% | Ollama Pro 20 美元每月 [来源](https://ollama.com/pricing) |
| Team | 中小团队 | 每 workspace 月或年 | 2,000 美元每月；年付 21,600 美元，10% 折扣 | 10 个席位、基础治理、共享评测集、标准支持、固定额度 | 增席位 50 美元每用户每月；平台用量按成本加 20% 服务费；模型 token 不代收 | 78% | LangSmith Plus 39 美元每席位每月 [来源](https://www.langchain.com/pricing)；OpenHands Teams 500 美元每月含 10 席 [来源](https://www.openhands.dev/pricing) |
| Enterprise | 大型企业 | 每组织年加用量 | 120,000 美元每年起，典型年合同 150,000 至 250,000 美元，已含标准折扣 | 50 个基础席位、SSO、SCIM、RBAC、审计、私有化选项、企业 SLA | 增席位 40 美元每用户每月；环境费；平台用量按成本加 20%；模型 API 默认 BYOK 直签；获授权统一账单另签 order form，不按路由金额自动收费 | 75% | Braintrust Pro 249 美元每月与用量 [来源](https://www.braintrust.dev/pricing)；Langfuse Pro 199 美元每月 [来源](https://langfuse.com/pricing) |
| Sovereign 政府版 | toG 政府与公共部门 | 每环境年加服务 | 250,000 美元每年起，典型 250,000 至 750,000 美元；实施 100,000 至 300,000 美元 | 离线包、合规证据、区域驻留、长期支持、指定支持经理 | 环境、节点、评估范围与支持等级另计；实施服务单独核算 | 65% | FedRAMP 20x Class B 项目估计约 10 万美元、3 至 6 个月，Class C 约 20 万美元、6 至 12 个月，不含工程改造与持续监控 [来源](https://demo.fedramp.gov/20x/) |
| Sovereign 国防版 | toM 国防工业链 | 每环境年加服务 | 300,000 美元每年起，典型 300,000 至 1,000,000 美元 | 受控环境交付、供应链证据、离线更新、审计与合规协作 | 按环境、支持等级与伙伴交付另计；出口与许可成本计入定价 | 60% | 国防评估与授权成本高于民用；DoD IL 与 ATO 无统一公开固定费率 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf) |
| OEM | 平台与云厂商 | 年最低许可或收入分成 | 150,000 美元每年最低，或净收入分成 15% 至 25%，两者取高 | 嵌入 SDK、白标控制面、联合支持；白标仅用于 AIHub 自身软件，须先取得模型提供商转售、嵌入、品牌与数据处理授权及商标授权 | 按分发量与环境审计；不得转售模型 API、账户或密钥 | 85% | 同类嵌入与白标条款差异大，按合同核验；不采用受限制许可代码；provider 书面授权是前提 |
| 托管平台用量（不含模型 API token） | 所有付费版本 | 评测运行、trace 单位、沙箱资源、控制面运维 | 基础设施成本加 20% 平台服务费；模型 token 不经 AIHub 收费 | 计量、账单、配额、审计 | 客户可设硬上限；超额需批准；统一账单须 provider 授权并另签 | 20% 至 30% | E2B 按秒计费 [来源](https://e2b.dev/pricing)；平台费参考市场做法，但不构成 AIHub 收费权 |
| 专业服务 | 政府、大型企业与伙伴 | 人天或固定价 | 2,000 美元每人天起；实施按范围 100,000 至 300,000 美元 | 迁移、评测设计、合规与评估支持、培训 | 伙伴交付按背靠背合同；不进入基准经常性收入模型 | 25% 至 35% | 公开市场无可比统一价；按交付范围报价，假设需验证 |

### 8.2 单位经济、毛利桥与客户桥

**统一毛利口径。** 表 16 与表 17 采用同一组稳态点值：Team 78%、Enterprise 75%、toG 65%、toM 60%、OEM 85%、Developer 80%；托管平台用量 20% 至 30%、专业服务 25% 至 35% 仅用于敏感性，不与点值混用。2031 客群桥：Enterprise 102 家乘 18 万美元收入 1,836 万美元、Team 95 家乘 2.16 万美元收入 205 万美元，toB 收入 2,041 万美元；toB 毛利 1,377 加 160 等于 1,537 万美元，toB 毛利率 75.3%；toG 收入 1,160 万美元按 65% 毛利 754 万、toM 收入 520 万按 60% 毛利 312 万、OEM 收入 400 万按 85% 毛利 340 万；总收入 4,121 万美元、总毛利 2,943 万美元、加权毛利率 71.4%。表 28 采用 71.0% 作为未分配平台支持成本缓冲，差异 0.4 个百分点，EBITDA 与现金流按 71.0% 计算；不得使用旧稿中的 toB 77% 或 71.9%。三档路径分别为保守 45%、56%、61%、63%、64%，基准 55%、63%、69%、70%、71%，乐观 58%、68%、72%、74%、74%。

**直接成本构成。** 2031 基准收入 4,125 万美元、毛利率 71%、直接成本约 1,196 万美元；规划组成为云与沙箱资源约收入 10%（413 万美元）、第三方商业许可约 5%（206 万美元）、支持与交付人力约 10%（413 万美元，客户成功与交付人员直接成本按服务分配计入）、支付与其他约 4%（165 万美元）。这是规划假设，不是行业基准；交付伙伴比例提高时支持人力下降但伙伴费用进入直接成本。运营费用只包含研发、销售与市场、管理费用，不含上述交付人员成本；股权激励、所得税、VAT/GST、预提税与转让定价未计入模型。

### 表 17：单位经济模型（口径：规划假设，2026-12-04 设定；ACV 为扣除标准折扣后的年度经常性合同金额，CAC 为新付费账户的销售与市场全成本）

| 客群或产品 | 年合同价值 ACV | 毛利率 | 年度毛利 | CAC | 回本月份 | 规划寿命（保守） | LTV 与 CAC 比 | 留存假设 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Team | 21,600 美元 | 78% | 16,848 美元 | 10,000 美元 | 7.1 个月 | 3 年 | 5.1 倍 | 年度流失 10%，净留存 110% |
| Enterprise | 180,000 美元 | 75% | 135,000 美元 | 90,000 美元 | 8.0 个月 | 4 年 | 6.0 倍 | 年度流失 8%，净留存 118% |
| toG 政府 | 400,000 美元 | 65% | 260,000 美元 | 180,000 美元 | 8.3 个月 | 5 年 | 7.2 倍 | 年度流失 5%，净留存 112% |
| toM 国防工业链 | 650,000 美元 | 60% | 390,000 美元 | 300,000 美元 | 9.2 个月 | 5 年 | 6.5 倍 | 年度流失 5%，净留存 110% |
| OEM | 250,000 美元 | 85% | 212,500 美元 | 100,000 美元 | 5.6 个月 | 4 年 | 8.5 倍 | 年度流失 6%，净留存 115% |
| Developer Pro | 204 美元 | 80% | 163 美元 | 40 美元 | 2.9 个月 | 2 年 | 8.2 倍 | 年度流失 25%，不承担收入目标 |

**公式与生命周期口径。** 年合同价值为签约时年度化合同金额；毛利率等于收入减直接成本后除以收入；CAC 为获取一个新付费账户所需的销售与市场全成本，不含开源社区支出；回本月份等于 CAC 除以每月毛利；LTV 等于年度毛利乘表中规划寿命，未折现；规划寿命是保守假设，不按年度流失率倒数推算，按流失率推算的期望寿命更长；净留存等于期初收入加扩张减收缩减流失后除以期初收入。净留存的扩张通过 ARPU 增长体现，不再重复加到客户数。CAC 为稳态目标；2027 年销售与市场费用包含品牌、社区与渠道建设，首年 blended CAC 可能高于表 17，季度以 cohort 重算并触发预算调整。

**客户与 ARPU 桥。** 模型统一使用 8% 混合 logo 流失：2027 年新增 10 家至期末 10 家；2028 年流失约 0.8 家、新增约 22.8 家至 32 家；2029 年流失约 2.6 家、新增约 48.6 家至 78 家；2030 年流失约 6.2 家、新增约 78.2 家至 150 家；2031 年流失约 12 家、新增约 112 家至 250 家。2031 年账户拆分约为 Enterprise 102 家、Team 95 家、toG 29 家、toM 8 家、OEM 16 家，合计 250 家；按表 17 的 ACV 计算约 4,121 万美元收入，与 4,125 万美元模型目标的差异来自组合与舍入。ARPU 从 8.5 万美元升至 16.5 万美元，来自价格、客群组合与账户扩张，不把账户新增与 NRR 重复计算。

**敏感性与定价治理。** 毛利主要敏感项为托管与沙箱资源占比、第三方商业许可、伙伴交付比例、政府项目实施超支与客户集中度；模型敏感性和压力测试见表 29。**价格验证门。** 表 16 标价为验证上限；首年设计伙伴可提供 50% 折扣或按成果计费试点，未完成 10 至 15 家买家价格敏感度测试前不对外承诺该价格；若 WTP 低于预期，优先调整包装与交付范围。渠道与云市场折扣从净收入扣除，伙伴实施费用进入直接成本。价格表由产品、财务与法务共同维护，超过 25% 折扣需 CEO 与 CFO 批准；政府项目按全成本加合理利润并遵守合同定价规则；不以模型 token 价格作永久承诺；企业版升级以扩容与新模块为主；开源用户不因商业版边界被断供安全补丁；价格与计量代码版本化，账单可追溯至单次运行并可审计。
## 9 进入市场（GTM）策略

### 9.1 灯塔客户与进入顺序

AIHub 的 GTM 从可验证的生产场景开始。2027-Q1 至 Q2 在 toB 与非主权行业企业中选取 3 至 5 家付费设计伙伴与 2 至 3 家探索性伙伴，验证多 harness 评测、SSO、审计、数据驻留与沙箱，并产出可复现基线；政府、公共服务与国防工业链试点自 2028 年起仅在合同载体、授权评估与伙伴合规前置完成后开展，不进入 2027 基准收入。每家设计伙伴必须提供真实任务、明确基线、可量化退出标准与联合发布许可；试点可收费以验证价值。出口合规计划、数据保护附件与市场准入判定必须在相关试点开始前完成。

**试点门。** 试点按表 10 至表 12 的质量门执行，并执行统一验证协议：基线评测、模型×harness 矩阵、目标业务指标、成本与延迟、权限与安全测试、复现运行、生产上线计划。退出标准包括：至少一个任务族达到或超过基线质量；每成功任务成本可归因并下降；安全测试零严重问题；关键流程通过客户安全与合规评审；客户愿意进入付费生产合同。未达标试点转为扩展或终止，不进入收入预测。

**销售动作。** 早期采用“创始人加解决方案架构师”的直销，销售周期按表 13 假设：Team 自助 1 至 2 个月，Enterprise 4 至 7 个月，toG 9 至 15 个月，toM 12 至 24 个月。企业客户在试点前完成安全问卷、数据分类、角色与传输机制核对；试点中完成集成与基线；试点后完成合同与上线评审。销售团队不承诺未取得的认证、授权或未实现功能，不使用消费者订阅凭证作为客户后端，不把模型 API 转售或白标作为默认销售项。

### 9.2 开源社区飞轮

开源是分发与信任引擎，不是削减成本的营销。AIHub Core 采用 Apache-2.0，提供适配器 SDK、能力护照 schema、评测运行器、OTel 导出与基础沙箱策略；社区贡献通过 DCO 与代码评审，安全漏洞有披露流程，公共路线图每季度更新。社区飞轮由五步构成：发布标准 schema 与适配器模板；建立 harness、模型、工具与沙箱适配器目录；用公开任务集与复现挑战吸引评测贡献；对兼容产品出具可验证的一致性报告与验证标识；把社区需求转为商业版优先级。指标包括贡献者数、适配器数量、复现报告数、issue 首次响应时间、文档满足率与社区到付费转化率，而不是单一 GitHub star 数。

**验证与内容。** AIHub 发布公开方法论、失败案例与复现包，不发布付费名次的排行榜；一致性验证报告分为协议、模型接入、harness 适配与企业治理四个方向，带版本、有效期与测试证据；产品不使用“官方认证”作为名称或徽章，第三方审计与法定认证由具备资质的机构独立出具，AIHub 不替代认证机构，商业验证标识在法律审查与商标检索后启用。白皮书与基准报告遵循可复现标准：任务哈希、模型快照、harness 版本、预算与统计置信区间。

### 9.3 渠道、系统集成商、云市场与政府采购

**系统集成商。** SI 是 toG 与 toM 的主要通道，也是企业私有化交付的规模杠杆。AIHub 建立三级伙伴计划：注册伙伴获得开源与销售资料；授权伙伴完成技术与安全培训，可交付实施；战略伙伴共同开发行业任务包与主权方案，享受项目报备与折扣。规划到 2028 年签约 3 至 5 家授权 SI，到 2030 年达到 10 至 15 家；伙伴交付比例目标从 2028 年 20% 提升到 2031 年 40%，以控制服务毛利与扩张速度。伙伴合同必须包含客户数据保护、开源许可合规、出口管制、制裁与转包限制条款，AIHub 保留交付质量审计权；伙伴与代理须通过反贿赂、制裁与利益冲突尽调。

**云市场与云厂商。** 上架主要云市场并提供私有报价与 BYOC 模板；与云厂商的身份、策略、观测、沙箱与 GPU 服务集成；不签署排他协议。统一账单仅在客户自行与模型提供商签约，或 AIHub 已取得 provider 转售、嵌入与数据处理书面授权时提供；否则只提供 BYOK 密钥治理与用量可视化，不代收模型费用。对 AWS、Microsoft、Google 等平台，AIHub 定位为跨云治理与证据层，不替代其 agent 运行服务。

**政府采购。** 美国联邦市场通过具备合同载体的伙伴进入：合同载体包括 MAS、SEWP 等 [来源](https://sewp.nasa.gov/sewpv/)；国防创新项目可使用 DIU 的 CSO 与 OTA 机制 [来源](https://www.diu.mil/latest/defense-innovation-unit-naval-surface-warfare-center-sign-memo-to-accelerate)，或 CDAO 的 Tradewinds 市场 [来源](https://www.tradewindai.com/_files/ugd/2df116_f81d856aa04c434ba52e313d1b586699.pdf)。AIHub 以 FedRAMP 20x readiness 与 OSCAL 证据产品切入，readiness 不等于 authorization，在取得适用 Class 授权后才销售对应联邦服务；出口合规与制裁筛查为销售前置；欧盟通过本地实体与联合体参与 EDF、EDIP 项目 [来源](https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en)，并按 AI Act 角色、Article 50 透明度与 GPAI 文档义务完成准入；中国通过本地授权实体与具备等保测评、密评、涉密集成资质的伙伴交付，上线前完成安全评估、算法备案、内容标识、PIPL、数据出境、ICP 与商用密码等适用义务；涉密项目由持证伙伴承接。

**合规销售与第三方。** 建立 FCPA、英国反贿赂法与中国反不正当竞争法的合规培训、第三方代理尽调、礼品招待与政治捐赠政策；禁止利益输送与不当影响采购。比较宣传须有可证实依据、限定比较范围并尊重商标描述性使用；基准与价格引用保留日期、区域、版本与口径。客户合同列明分包商、数据删除、事件通知与审计权。

### 9.4 区域策略、生态合作与销售漏斗

**区域顺序。** 2027 年以企业试点为主；2028 起在授权评估与伙伴前置完成后开展美国与中国的非涉密政府试点，同时建立联邦评估证据；2028 至 2029 扩展欧盟主权云与合规市场；2029 至 2031 拓展海湾、日韩与东南亚伙伴交付。区域进入前完成适用性法律评估，包括当地隐私法、消费者法、数据驻留、网络安全与 AI 法规、出口与制裁；实体与数据面分离，客户数据留在所选区域；跨境支持访问需客户批准与审计；区域定价按购买力、部署成本与竞争强度本地化，不低于全球成本底线；开源文档保持中英双语。

**生态合作。** AIHub 与模型供应商合作固定模型快照、评测访问与区域政策；与 harness 厂商合作 ACP 与 MCP 适配与安全基线；与沙箱、身份、观测、持久执行与硬件厂商合作认证与验证；与 AAIF、OpenTelemetry、Linux Foundation 等社区参与标准与测试；与高校和非营利评测机构合作任务与方法；与审计、评估、法律、保险伙伴进入受监管市场。合作以接口与证据互认为核心，不以排他或数据控制为目的。

**销售漏斗假设。** 以基准情景 2027 年 10 家付费客户为例，若机会到付费试点转化 35%、付费试点到年度合同 40%，需要约 70 个机会；若市场合格线索到机会转化 20%，需要约 350 条合格线索；开源与内容渠道应贡献至少 40% 的线索。上述比例为规划假设，需在 2027 年前两季度用实际 cohort 校准。行业 POC 后放弃率约 30% 至 50%（Gartner 不同年份与口径，2026 文章另有 50% 观察口径）[来源](https://www.gartner.com/en/articles/genai-project-failure)，因此 AIHub 用付费试点与明确退出标准提高承诺质量，并不把漏斗中的试点数等同于收入。销售漏斗每周复核阶段停留时间、流失原因与销售周期，连续两个季度低于假设 30% 触发剧本调整。

### 表 18：GTM 渠道、漏斗与区域执行（口径：AIHub 规划假设；外部锚点标注来源）

| 渠道或阶段 | 目标客群 | 关键动作 | 指标与目标 | 依据与假设 | 责任角色 |
| --- | --- | --- | --- | --- | --- |
| 开源社区 | 开发者、AI 团队 | Apache-2.0 Core、适配器 SDK、文档、复现挑战 | 学习目标：季度校准首次评测激活与适配器贡献；不设未经验证的贡献者硬指标 | 开源采用需要预算与运营 | 社区负责人 |
| 内容与评测 | 技术买家、架构师 | 方法论、复现报告、失败案例、网络研讨会 | 每季度两份可复现报告；内容来源占合格线索 25% | 评测公信力是差异点；不复付费排名 | 市场负责人 |
| 设计伙伴 | 企业（不含政府与国防） | 2027-Q1-Q2 选取 3 至 5 家付费设计伙伴与 2 至 3 家探索；政府、公共服务与国防工业链试点自 2028 起经合同载体、授权评估与伙伴合规前置后开展 | 2027-Q2 前 3 至 5 家付费试点 LOI；至少 2 家达到预注册阈值 | 预注册停止规则；2027 年不把政府/国防试点列入目标 | CEO 与产品负责人 |
| 自助与产品驱动 | Team、Developer Pro | 免费试用、模板、评测报告分享、升级提示 | 试用激活率 30%；14 天转化率 5%；试用到付费周期 21 天 | 产品假设，按 cohort 校准 | 增长负责人 |
| 企业直销 | Enterprise | 账户分级、解决方案架构师、试点与安全评审 | 2027 年 10 家付费客户；2028 年 32 家；管道覆盖 3 倍 | 与表 28 基准情景一致 | 销售负责人 |
| 系统集成商 | toG、toM、大型企业 | 伙伴授权、项目报备、共同投标、交付培训 | 2028 年 3 至 5 家授权伙伴；2030 年 10 至 15 家；伙伴交付占比 40% 于 2031 | 政府与私有化交付需要本地能力 | 渠道负责人 |
| 云市场 | 企业、开发者 | 主要云市场挂牌、私有报价、BYOC 模板；统一账单须 provider 授权 | 2029 年前覆盖三家主要云市场；云来源占新客户 15% | 采购便利与云联合销售假设 | 联盟负责人 |
| 政府采购载体 | toG、toM | 伙伴合同、FedRAMP 20x readiness、OSCAL 证据、CMMC 证据、出口合规前置 | 2028 年完成 readiness 评估；按适用 Class 取得授权后再销售对应服务；toG 与 toM 合计不超过总收入 40% 且联邦直接合同来源不超过 30% | readiness 与授权区分；FedRAMP 20x 估计与 CMMC 门槛见合规章节 | 公共部门负责人 |
| 欧盟联合体 | 欧盟政府、防务工业链 | 本地实体、EDF 与 EDIP 联合体、AI Act 角色与透明度 | 2029 年前参与至少一个受资助联合体；按适用义务完成民用合规产品包 | 资金不是订单；采购仍需本地伙伴 | 欧洲负责人 |
| 中国区 | 中国企业、政务伙伴 | 本地实体、持证伙伴、信创适配、等保与密评证据、上市前置义务 | 2028 年 5 家渠道伙伴；2029 年国产化矩阵完成；上线前完成适用安全评估、备案、标识、PIPL、数据出境、ICP 与商密义务 | 涉密由持证伙伴承接；数据驻留；等保与密评不替代其他义务 | 中国区负责人 |
| 海湾与亚太 | 政府、主权客户 | 本地主承包商、云伙伴、数据驻留、进入前法律评估 | 2030 年前 2 个区域伙伴；项目制收入 | 本地化率与主权要求 | 区域负责人 |
| 客户成功与扩张 | 已付费客户 | 上线评审、季度价值回顾、扩容与续约 | 净留存 115% 以上；年度流失低于 10%；支持满意度 90 分以上 | 与表 17 假设一致；需 cohort 验证 | 客户成功负责人 |

销售与交付执行“发现、基线、试点、生产、扩张”五阶段：发现输出任务与合规清单；基线完成评测与安全问卷；试点按质量门运行；生产完成 SLA、支持与审计；扩张增加场景、harness 与用量。销售与交付共用客户证据库，避免售前承诺与交付脱节。营销优先投入可复现内容、社区与伙伴联合活动，品牌广告低于预算 10%；公共部门营销遵守采购伦理与披露要求。
## 10 开源战略、许可、治理与知识产权

### 10.1 开源边界、入站许可与模型权利

AIHub 采用“可信开源核心加独立商业模块”的结构。核心协议、能力护照 schema、适配器 SDK、评测运行器、基础网关控制、沙箱策略接口与 OTel 导出采用 Apache-2.0；已发布版本保持 Apache-2.0，不改为源码可用许可，不撤回安全补丁。企业身份、SCIM、审计长期保留、策略包、合规证据包、主权离线包、HA 集群管理与托管运维属于商业模块，采用单独商业许可；商业模块从接口规范独立实现并保留 clean-room 记录，不复制社区或第三方受限代码。文档与示例采用 CC BY 4.0，代码示例采用 Apache-2.0 [来源](https://creativecommons.org/licenses/by/4.0/)；规范文本鼓励实现与互操作，但名称与徽章不代表法定认证。

**入站许可政策。** MIT、BSD-2、BSD-3、Apache-2.0、ISC、CC0 允许进入核心；Apache-2.0 同时作为自研出站首选，包含明示专利授权且不授予商标 [来源](https://opensource.org/license/apache-2-0)。MPL-2.0 默认允许作为独立进程或动态链接使用；修改的 MPL 文件须保留并公开修改文件、履行文件级 copyleft，并由 CI 检查；静态组合、嵌入或修改后分发须法务评审。LGPL、GPL、AGPL、EPL 逐案法务审查；不得把独立进程、动态链接或网络隔离当作自动免责，GPL 衍生作品与 AGPL 网络源码义务取决于具体链接、修改与分发方式 [来源](https://opensource.org/license/agpl-v3)。LGPL 例外（含 OpenSCAP 等）必须有 owner、到期日、动态链接与可替换方案、源码与 NOTICE 义务和回滚路径。BUSL-1.1、SSPL、Elastic License 2.0、Commons Clause 与 FSL 等按源码可用处理，默认禁止进入可再分发核心 [来源](https://spdx.org/licenses/BUSL-1.1.html)[来源](https://www.mongodb.com/legal/licensing/server-side-public-license)[来源](https://www.elastic.co/licensing/elastic-license)。DCO 签署但无 CLA 意味着不能单方重新许可贡献；若未来引入 CLA，需要法务批准并取得贡献者同意，商业模块保持 clean-room 隔离。

**CI 与目录门禁。** 许可扫描按文件级 allow 与 deny 策略在 CI 阻断，SBOM 保留 SPDX 与 CycloneDX 两种格式和 NOTICE；禁止把 LiteLLM enterprise/、Langfuse ee/ 与 web/src/ee、Arize Phoenix ELv2、Dify 附加条款、n8n SUL、Flowise 企业目录、Browserless SSPL、CloudCLI AGPL、Crush FSL 等目录或无许可来源的代码打包进发行物。依赖升级扫描 LICENSE、NOTICE、依赖树、模型卡、数据集卡与容器层；例外须有 owner、理由、隔离方式、到期日与复审。许可识别不是法律结论，发布前由开源办公室与外部律师评审。

**模型与数据许可门。** 每个模型 revision 必须形成代码、权重、数据、API 服务条款与 AUP 五份证据和权利结论；默认只读链接上游元数据，不在 AIHub 存储或镜像权重，除非许可明确允许托管与再分发并记录归属、NOTICE 与用途限制。模型上架、微调、量化转换、离线包、镜像、OEM 与白标分别审批；AUP 与归属要求必须通过 API 条款、下载页与模型卡向客户传递并可执行下架。旧版 Gemma 受 Terms 与禁止用途政策约束，Gemma 4 已改为 Apache-2.0，需按 checkpoint 区分 [来源](https://gemma.ai/resources/terms.md)[来源](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)；Llama 4 为自定义社区许可并含月活阈值与归属要求 [来源](https://dev.meta.ai/llama/llama4/license)；Mistral MNPL 为非商业许可，默认阻断商业托管与再分发 [来源](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/)；MiniCPM 历史权重存在社区许可与登记要求，逐版本核验 [来源](https://openbmb.cn/docs/models/minicpm-v/)；Qwen 权重按模型卡 Apache-2.0，但仓库与模型卡字段需双源核对 [来源](https://github.com/QwenLM/Qwen3.8)；GLM 代码与权重许可分离，按模型卡处理 [来源](https://modelscope.cn/api/v1/models/ZhipuAI/GLM-5)；DeepSeek 从官方来源与模型卡核验，阻断仿冒仓库投毒 [来源](https://api-docs.deepseek.com/news/news250325/)。数据集、基准题目和镜像的许可与门控条款单独归档；ODbL、OpenRAIL、非商业研究许可等逐案评审；不得把训练数据许可当作输出或权重许可，也不得把开放权重称为 OSI 开源。

### 表 19：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）

| 领域 | 政策与承诺 | 覆盖资产 | 证据与工具 | 决策主体 |
| --- | --- | --- | --- | --- |
| 开源核心 | Apache-2.0，发布版本不撤回首度许可；安全补丁持续开放 | 协议、schema、SDK、适配器、评测运行器、基础网关与沙箱接口 | LICENSE、NOTICE、来源记录、发布签名 | 董事会与 TSC |
| 商业模块 | 独立目录与许可证，clean-room 隔离；不复制受限代码或社区贡献 | SSO、SCIM、审计保留、合规包、主权包、HA 与托管运维 | 商业许可文本、来源扫描、功能边界清单 | 产品与法务 |
| 文档与示例 | 文档与规范文本 CC BY 4.0；代码示例 Apache-2.0 | 文档、教程、示例代码 | 许可标注、归属与 NOTICE | 开源办公室 |
| 入站贡献 | DCO 签名，当前不使用 CLA；贡献者保留版权；CLA 决策书面化 | 社区代码与文档 | DCO 检查、来源追溯、贡献者同意记录 | 维护者与法务 |
| 许可白名单 | MIT、BSD、Apache、ISC、CC0、CC-BY-4.0 文档允许；MPL-2.0 未修改作为独立进程或动态链接允许，修改文件履行文件级 copyleft 并由 CI 检查；静态组合、嵌入、修改后分发、LGPL、EPL 逐案法务评审；CC-BY-SA、ODbL、OpenRAIL、非商业研究许可逐案 | 软件依赖、容器、文档 | ORT、ScanCode、Syft、Dependency-Track、CI 文件级门禁 | 开源办公室与法务 |
| 禁止清单 | BUSL、SSPL、Elv2、Commons Clause、FSL、无许可与来源不明制品禁止进入核心；专有 ee 与 enterprise 目录按目录阻断 | 依赖与制品 | 许可扫描、目录级 CI 阻断、例外登记 | 开源办公室与法务 |
| CI 与发行门禁 | 文件级 allow 与 deny、SBOM、NOTICE、源码义务、例外 owner 和到期日 | 容器、包、模型、插件 | CI 阻断、SBOM、签名、审计记录 | 开源办公室与安全负责人 |
| 模型与权重 | 五层权利结论；默认不镜像；离线、OEM、白标与再分发逐案授权；AUP 与归属传递；月活阈值与禁止用途核验 | 模型卡、权重、数据集、API 条款、AUP | 模型卡、LICENSE、哈希、审批记录、ML-BOM | 模型治理委员会与法务 |
| 数据与输出 | 在双方之间转让 AIHub 可合法持有的输入与输出权利，受第三方权利、上游条款与适用法限制；默认不训练；可验证删除与导出 | 客户数据、评测数据、输出 | DPA、数据地图、删除证明、使用日志 | 法务与数据保护官 |
| 内容与投诉 | AUP、滥用监测、知识产权与模型下架、DMCA 与 DSA 通知删除流程 | 用户内容、模型、数据集 | 投诉记录、下架日志、指定代理信息 | 法务与内容负责人 |
| 商标与声明 | 先检索与申请注册，不宣称已注册或“官方认证”；不使用第三方模型名作产品名；验证标识经法律审查 | 产品名、文档、验证标识 | 商标清单、检索报告、品牌指南 | 品牌与法务 |
| 专利与披露 | 防御性公开与必要专利申请；第三方专利风险定期扫描 | 核心算法与协议实现 | 专利台账、FTO 评估、披露记录 | 法务与 CTO |
| 社区治理 | 公开路线图、RFC、行为准则、安全披露、季度社区会议；TSC 多数独立并保证双执行器与可 fork | 社区与标准贡献 | TSC 会议记录、RFC、发布说明 | TSC 与社区负责人 |
| 中立性 | 付费不影响验证标准与评测方法；赞助与利益冲突公开披露 | 评测、验证、内容 | 方法文档、利益冲突登记、审计抽样 | 治理委员会 |
| 基金会路径 | V1 前将 schema 与验证方法提交中立基金会评审，TSC 多数独立、双执行器与可 fork；V2 前完成可能捐赠与再许可权利链审查 | 规范与 schema | 法律与治理评估、社区投票、执行器演练 | 董事会与 TSC |
| 供应链 | 制品签名、SBOM、漏洞响应、私有仓库与依赖延迟；签名不证明无害或不侵权 | 容器、包、模型、插件 | cosign、SLSA provenance、VEX、扫描报告 | 安全负责人 |

**治理结构。** 开源社区设技术指导委员会，席位按贡献与维护责任产生，企业与个人均可参与；路线图与 RFC 公开；漏洞私下披露与修复窗口；发布采用语义化版本与 LTS 分支。商业与社区路线图分开但公开差异，避免先开源后收割。公司设开源办公室、模型治理委员会、数据保护官与出口合规负责人；法务评审所有自定义模型许可、政府合同、出口与隐私条款。中立性方面，验证与评测不接受付费改结果，赞助与联合研究必须披露；客户私有评测集不用于其他客户；公开基准满足许可与隐私要求。知识产权归属在员工与承包协议中明确，第三方资产保持来源记录；不承诺输出在所有法域必然可版权，参考美国版权局关于人类作者要求的报告 [来源](https://www.copyright.gov/newsnet/2025/1060.html)。上述为风险管理政策，不构成法律意见，具体许可与合同须外部律师确认。
## 11 合规、安全、认证、供应链与数据主权

### 11.1 合规定位、角色与原则

AIHub 不把合规当营销标签，而把要求转为可执行策略与可审计证据。原则包括：按目标市场逐条判定角色与责任；多租户产品不放受控数据；认证与授权结论以主管机构、审计机构或测评机构为准；产品只提供证据自动化；出口管制、制裁、模型许可、数据保护、AI 法规与行业法规分别建模；readiness、preparation、assessment、authorization 与 certification 分开记录；例外有 owner、到期日与补偿控制；合规变更进入版本化规则库与发布门。治理角色包括 CEO 最终负责、CTO 技术与数据路径、CISO 与法务负责安全、隐私、出口与合同，设数据保护官、出口合规官、开源办公室、验证与声明审批人以及事件响应负责人；外部律师按美国、欧盟与中国法域分别出具意见。完整法域矩阵见表 33。

### 11.2 分阶段认证、评估与授权

**2027 年。** 建立合规基础：完成 SOC 2 Type I 审计与 ISO 27001 差距整改，安全政策、第三方渗透测试、漏洞披露、SBOM 与签名；完成 DPA、DPIA、子处理者清单、SCC 与 DPF 适用性和传输影响评估，指定欧盟与英国代表（如适用），医疗场景完成 BAA 与安全规则评估（如适用）。在 2027 年任何相关销售前建立出口合规计划：软件、加密与模型分类，ECCN 与公开可得例外分析，deemed export 人员矩阵，OFAC、BIS、欧盟与英国制裁及被拒方筛查，ITAR 适用性、DDTC 注册、TCP、US-person 访问与 FCL/classified 排除决定。中国区在服务上线前完成角色判定、ICP 与增值电信和 EDI 判定、生成式 AI 安全评估与算法备案路径、显式与隐式内容标识、PIPL 与数据出境路径、商用密码产品检测认证与进出口判定、等保差距与密评方案；等保与密评不替代其他义务。欧盟按服务线完成 AI Act 角色矩阵（GPAI provider 与 distributor、AI 系统 provider 与 deployer），设计 Article 50 透明度（交互告知、合成内容机器可读标识、深度伪造标识），确定版权政策与训练内容摘要的来源与分工；付费托管属于 monetisation，不依赖开源豁免 [来源](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source)。美国联邦只做 FedRAMP 20x readiness 与 OSCAL 证据原型，不宣称 readiness 等于 authorization；20x Class A 的官方估计前提是已有 SOC 2 Type II [来源](https://demo.fedramp.gov/20x/)。

**2028 年。** 取得 SOC 2 Type II 与 ISO/IEC 27001，启动 ISO/IEC 42001 管理体系 [来源](https://www.iso.org/standard/42001)，完成年度第三方渗透测试。中国区若适用，完成安全评估、算法备案、内容标识上线与接口标识，完成 PIPL 保护影响评估与数据出境安全评估、标准合同或认证路径，完成商用密码产品检测认证与进出口许可，完成等保三级测评与密评运行前评估；不能以通过测评替代上述义务。美国联邦在 SOC 2 Type II 后按服务边界选择 FedRAMP 20x Class 与评估安排，官方估计 Class B 3 至 6 个月约 10 万美元、Class C 6 至 12 个月约 20 万美元，不含工程改造与持续监控 [来源](https://demo.fedramp.gov/20x/)；Rev5 新申请已于 2027-06-11 停止 [来源](https://www.fedramp.gov/notices/0020/)，self-hosted 与 hybrid 20x 规则仍在 Phase 4 开发；CMMC Level 2 自评按合同需要准备；DoD IL 与 ATO 独立推进。Article 50 自 2026-08-02 已适用；若在生效后向 EU 投放相关 AI 系统或服务，须在投放前符合并持续留证，已在适用范围的服务立即符合；高风险 Annex III 时间点为 2027-12-02、Annex I 为 2028-08-02 [来源](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)，GPAI provider 义务、版权政策与训练内容摘要按角色准备 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)。

**2029 年。** 在适用且完成证据后取得 FedRAMP 20x 目标 Class 授权（授权书为准，不预设 Class）；CMMC Level 2 在合同中要求时完成 C3PAO 评估准备，CMMC 规则 89 FR 83092 与 DFARS 90 FR 43560 已生效并分阶段进入合同 [来源](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)[来源](https://www.govinfo.gov/content/pkg/FR-2025-09-10/html/2025-17359.htm)；DoD IL 与 ATO 按 RMF 与连接审批推进，不能用 FedRAMP 证明替代 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf)。中国区完成等保与密评年度评估、涉密伙伴交付流程、信创适配年度复核；欧盟完成高风险用途适用性复核、透明度监控与数据保护审计。ISO/IEC 42001 如取得认证由认证机构出具；ISO/IEC 27701 先做可行性评估，如后续取得则纳入年度审核。

**2030 至 2031 年。** 维持认证、授权与持续监控，扩展区域认证与行业资质；FedRAMP 20x 年度规则更新、CMMC 年度 affirm、等保与密评年度评估、ISO 42001 与 ISO 27701（如取得）审核；执行出口管制与制裁年度审计、ITAR 注册与 TCP 维护（如适用）、数据保护年度审计。认证范围决定销售范围：主权离线版、托管 SaaS 与 OEM 分别建立边界与证据，不把某个版本的授权套用到另一个版本。

### 表 20：合规、认证、评估与授权分阶段路线（口径：规划目标，非现有认证；日期、费用与结果以主管机构和审计机构为准；readiness 不等于 authorization）

| 年度 | 商业与企业认证 | 美国联邦与国防 | 中国合规与信创 | 欧盟与其他 | 关键证据 | 责任角色 |
| --- | --- | --- | --- | --- | --- | --- |
| 2027 | SOC 2 Type I 审计完成并取得报告、安全政策、渗透测试、SBOM 与签名；DPA、DPIA、SCC 与 DPF、EU 与 UK 代表；消费者条款 | FedRAMP 20x readiness 与 OSCAL 原型；出口合规计划与分类、deemed export、制裁筛查、ITAR 适用性与 FCL 决定 | 角色与 ICP、增值电信、EDI 判定；安全评估与算法备案路径；内容标识；PIPL、个人信息影响评估与数据出境；商用密码检测认证与进出口判定；等保差距与密评方案 | AI Act 角色矩阵；Article 50 适用判定（如已适用立即符合）；版权政策与训练摘要来源；DPIA | SOC 2 报告、SBOM、出口与隐私评审记录、表 33 矩阵 | CISO、法务、DPO、出口合规官 |
| 2028 | SOC 2 Type II、ISO 27001；ISO 42001 启动；年度渗透；BAA 与传输机制维护 | SOC 2 Type II 后按 FedRAMP 20x Class 准备与评估；CMMC Level 2 自评；DoD IL 与 ATO 独立；出口年度审计 | 适用时完成安全评估、算法备案、内容标识、PIPL 影响评估与数据出境路径、商用密码检测认证与进出口、等保三级测评与密评运行前评估；等保与密评不替代其他义务 | Article 50 持续符合与留证；Annex III 2027-12-02 与 Annex I 2028-08-02 就绪；GPAI 文档、版权政策与训练摘要；Digital Omnibus 时间线跟踪 | 审计报告、测评报告、备案与标识记录、GPAI 文档、出口审计 | 合规负责人与 CISO |
| 2029 | ISO 42001 认证（由认证机构）、ISO 27701 可行性、年度审计 | FedRAMP 20x 适用 Class 授权书；CMMC C3PAO 如合同要求；DoD IL 与 ATO 项目；不把 readiness 当授权 | 等保与密评年度；涉密由持证伙伴；信创适配复核；商用密码进出口审计 | 高风险系统符合性、注册与透明度监控（如适用）；数据保护审计 | 授权书、3PAO 与 C3PAO 报告、密评报告、法域矩阵 | 合规负责人与公共部门负责人 |
| 2030 | 区域与行业认证扩展、审计自动化 | FedRAMP 持续监控、CMMC 年度 affirm、IL 与 ATO 项目交付 | 等保与密评持续、信创版本年度验证 | 欧盟与海湾本地义务按项目；区域法律评估 | 持续监控报告、年度评估、区域审计 | CISO |
| 2031 | 认证与授权维护 | 目标 Class 维护、规则升级、供应链审查 | 年度评估与供应链审查 | 区域法规更新与审计 | 证据库年度审计、客户可导出报告 | CISO 与法务 |

### 11.3 数据主权与部署矩阵

数据主权不仅是存储地点，还包括密钥控制、支持访问、日志、备份、子处理者、更新来源与认证覆盖。AIHub 为不同部署形态定义一致的控制 API 与证据格式，但分别证明数据路径。客户选择共享 SaaS 时，数据按区域存储并加密，AIHub 支持访问审批与审计；选择 BYOC 时，控制面可托管而数据面在客户账户，密钥由客户 KMS 控制；选择本地或气隙时，所有更新离线签名，遥测默认关闭或仅本地。公共部门与受控环境不混合租户数据，受控数据只进入授权环境。表 21 中的等保、密评与 FedRAMP 项是测评或评估证据，不是自动认证或授权。

### 表 21：数据主权、部署形态与控制矩阵（口径：产品规划，2026-12-04 设定；区域可用性以实际数据中心、评估与授权结果为准）

| 部署形态 | 数据位置 | 密钥控制 | 日志与审计 | 更新方式 | 支持访问 | 适用客群 | 资质、评估与证据 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 共享 SaaS | 指定区域 | AIHub KMS，客户可选 CMK | 区域存储，客户导出 | 在线灰度 | 审批后受审计访问 | toB、toC、Team | SOC 2、ISO、区域 DPA；认证状态以证书为准 |
| 专用云实例 | 客户选择区域 | 客户 CMK 或 AIHub KMS 托管 | 客户专属存储 | 在线或维护窗口 | 客户批准 | 大型企业、政府非涉密 | SOC 2、ISO、行业要求；评估范围单列 |
| BYOC | 客户云账户 | 客户 KMS 与密钥 | 客户日志账户，AIHub 仅元数据 | 客户控制的镜像更新 | 最小权限临时访问 | 受监管企业、政府 | 客户审计加 AIHub 证据包；不自动继承 AIHub 认证 |
| 本地部署 | 客户数据中心 | 客户 HSM 或 KMS | 本地 SIEM | 离线包与签名更新 | 本地人员或远程审批 | 政府、关键行业、国防工业链 | 等保测评、密评、客户自身 ATO/CMMC 证据配合；不宣称 FedRAMP 适用于本地或气隙 |
| 气隙主权版 | 隔离网络 | 客户密钥，离线信任根 | 本地不可篡改存储 | 介质或离线仓库 | 无外部访问或现场支持 | 政府、国防工业链 | 离线安装验收、供应链证据、年度审计 |
| OEM 嵌入 | 宿主环境决定 | 宿主 KMS | 宿主与 AIHub 双证据 | 联合发布 | 合同约定 | 平台厂商 | 联合评估范围；须 provider 与商标授权 |

### 11.4 数据保护、内容、合同与市场准入

**隐私与数据传输。** 区分 controller 与 processor 并签署 DPA，维护子处理者清单与通知，按 GDPR Article 28 与 Chapter V 选择 SCC、充分性决定或 DPF 并做传输影响评估；设置欧盟与英国代表（如适用）、处理记录、DPIA、数据主体请求、保留与删除证明与 72 小时事件通知。PIPL 项下完成处理合法性基础、敏感个人信息单独同意、个人信息保护影响评估、境内存储与数据出境安全评估、标准合同或认证路径；HIPAA 仅在签署 BAA 且满足安全规则控制后处理 PHI；遵守适用的州隐私法如 CCPA/CPRA 以及消费者撤回、退款与自动续费规则；数据泄露按合同、法规与事件响应计划通知 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679)[来源](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm)。

**内容、知识产权与投诉。** 发布 AUP 与滥用检测、投诉和申诉流程；托管用户内容或模型时设立 DMCA 第 512 条指定代理与通知删除流程，并按欧盟 DSA 要求提供通知与行动机制 [来源](https://www.copyright.gov/dmca/)[来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065)；建立模型、数据集与输出侵权投诉和下架流程；输出权利条款采用“在双方之间转让 AIHub 可合法持有的权利”，受第三方权利、上游条款与适用法限制，不担保输出不侵权或必然可版权；客户数据默认不用于训练并可通过审计验证。

**合同、税务与商业行为。** 商业、联邦、国防、中国政务合同分别使用模板与 flow-down 矩阵；政府合同接受 FAR 与 DFARS 强制条款、数据权利、审计、价格合理性、CMMC、FedRAMP、组织利益冲突、SAM 与 CAGE 登记及 GSA 价格披露要求；明确主净额、VAT/GST、预扣税、转让定价与退款开票，收入确认按 ASC 606 与 IFRS 15 判定 principal 或 agent；若未取得 provider 转售授权则不代收模型费用。建立 FCPA、英国反贿赂法与中国反不正当竞争与刑法合规计划、第三方代理尽调、礼品招待与政治捐赠政策；比较宣传与验证标识须有可证实依据并尊重商标使用；认证、授权、评估状态只使用 planned、in preparation、assessed/readiness、authorized 或 certified 等准确状态词，由法务审批对外声明。区域扩展前（韩国、日本、沙特、阿联酋、英国等）完成 PIPA、APPI、PDPL、UK GDPR 等隐私法与欧盟 CRA、Data Act、NIS2、产品责任规则的适用性评估。

### 11.5 供应链安全

每个发布提供 SPDX 与 CycloneDX 两种 SBOM，模型提供 ML-BOM、权重哈希与模型签名；构建采用签名与来源证明，目标从 SLSA Build 2 逐步提升到 Build 3 [来源](https://slsa.dev/spec/v1.1/levels)；签名与透明日志采用 Sigstore 或 Notation，离线环境使用本地信任根 [来源](https://docs.sigstore.dev/about/overview/)；模型签名遵循 OpenSSF Model Signing 方案 [来源](https://openssf.org/blog/2025/04/04/launch-of-model-signing-v1-0-openssf-ai-ml-working-group-secures-the-machine-learning-supply-chain/)。SBOM 采用 CISA 2026 最小元素与 CycloneDX ML-BOM 扩展 [来源](https://www.cyber.gov.au/publication/2026-minimum-elements-for-a-software-bill-of-materials-sbom)，漏洞响应按表 12 的 SLA 执行。签名只证明来源与完整性，不证明模型或软件无害、不侵权或符合法规；上传、转换与扫描在隔离 worker 进行，禁止在宿主或网关加载 pickle；TEE 选项需单独威胁模型；国密适配不等于商用密码产品认证或密评通过。第三方网关、沙箱与观测组件固定 digest、私有镜像仓库、依赖延迟与自动阻断；模型来源白名单与哈希校验，防止仿冒仓库投毒；供应商与子处理者季度复核，关键供应商必须有第二来源与退出计划。
## 12 运营计划与项目管理模式

### 12.1 阶段、WBS 与里程碑

AIHub 采用阶段门治理：每个阶段有目标、工作分解、交付物、里程碑与退出条件，阶段门与表 10 至表 12 的质量门绑定。P0 与 P1 在 2027-Q1 至 Q2 有意并行：工程 MVP 与设计伙伴签约、合规前置同步推进，质量门仍分别在各自里程碑验收。项目管理采用双周迭代、季度业务回顾、月度风险评审与阶段门评审；工作项进入统一任务系统并关联 OKR、预算、风险与依赖。范围变更必须评估质量门、认证时间表、现金流与客户承诺影响，由产品委员会批准；紧急安全修复可走快速通道，事后补齐证据。

### 表 22：阶段、WBS 与里程碑（口径：规划基线，2026-12-04 设定；以 2027-01 启动为基准）

| 阶段 | 时间 | WBS 工作流与主要交付 | 里程碑 | 退出条件与质量门 |
| --- | --- | --- | --- | --- |
| P0 设计与伙伴 | 2027-01 至 2027-06 | 客户发现、能力护照 schema、威胁模型、评测方法、设计伙伴签约、合规与出口基线 | M0 方法学与 schema v0；M1 3 至 5 家设计伙伴 LOI | G0 通过；DPIA 初稿；一个任务族定义 |
| P1 MVP | 2027-01 至 2027-06 | Core 开源、Registry、Conformance 基础、Evaluate 单任务族、网关与沙箱合作、审计与 OTel | M2 MVP；M3 九个基础组合扩展至二十个 | 表 10 发布门与表 11 评测门；无严重安全缺陷 |
| P2 V1 | 2027-07 至 2027-12 | Enterprise 治理、Orchestrate、单一合作沙箱、SSO、RBAC、审计与配额、迁移工具 | M5 V1 候选；M6 V1 GA；M7 SOC 2 Type I 审计完成并取得报告 | 8 个经复测 harness；故障注入；离线部署预研；十家 toB 付费客户 |
| P3 V2 | 2028-01 至 2028-12（与 V1.5 在 Q1-Q2 并行） | 自适应路由、数据飞轮、OSCAL、ISO 与 SOC 2 Type II、主权版、OEM、多区域 | M8 V2 候选（Q2）；M9 主权验收；M10 认证审计；V2 GA（Q4） | 合规审计通过；离线与回滚演练；三十二家付费客户 |
| P4 规模化 | 2029 至 2031 | 行业任务包、FedRAMP 20x 与 CMMC 合规准备、等保与密评、伙伴网络、区域扩张、OEM | M11 目标资质或授权结果（以主管机构为准）；M12 渠道规模化 | 收入与单位经济目标；年度审计；客户留存达标 |

### 12.2 RACI

R 为负责执行，A 为最终批准，C 为事前咨询，I 为知会；同一活动必须且只需一个 A，列名只对应单一责任角色，法务与 COO 作为 C 参与。早期可由同一人兼任多个角色，但 A 不可空缺。

### 表 23：关键活动 RACI（口径：AIHub 治理设计，2026-12-04 设定）

| 活动 | CEO | CTO | CPO | 评测负责人 | CISO | 销售负责人 | 客户成功 | CFO | 董事会或 TSC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 公司战略与融资 | A | C | C | I | C | C | I | R | C |
| 产品路线与版本边界 | C | C | A | C | C | C | C | I | I |
| 技术架构与平台稳定 | I | A | C | C | C | I | I | I | I |
| 能力护照与适配器发布 | I | A | C | R | C | I | I | I | I |
| 评测方法与基准 | I | C | C | A | C | I | I | I | C |
| 安全策略与事件响应 | I | C | C | C | A | C | C | I | I |
| 合规认证与审计 | C | C | C | I | A | C | I | C | C |
| 定价与合同条款 | C | I | C | I | C | C | I | A | I |
| 政府与国防渠道 | C | I | I | I | C | A | C | C | C |
| 开源治理与社区 | C | A | C | C | C | I | I | I | R |
| 大客户交付与服务 | I | C | C | I | C | C | A | C | I |
| 预算与现金管理 | C | C | I | I | C | C | I | A | C |
| 招聘与组织 | A | C | C | C | C | C | C | C | I |
| 数据保护与隐私 | C | C | C | C | A | C | C | I | I |
| 出口、制裁与供应链合规 | I | C | I | I | A | C | C | C | C |
| 开源许可与商业边界 | C | A | C | I | C | I | I | I | C |
| 验证与对外声明 | C | C | C | C | A | C | C | C | I |

### 12.3 KPI、OKR 与季度路线

北极星指标是每成功任务成本与可归因质量；护栏包括安全事件、预算合规、可复现率、认证状态与现金流。OKR 每季度设定，最多三个目标，每个目标两到四个可量化关键结果；结果内部公开，客户数据与安全细节不公开。财务目标与表 28 基准情景一致；连续两个季度达成率低于 70% 触发战略复盘，不简单加人。

### 表 24：KPI、OKR 与季度路线（口径：规划目标，2026-12-04 设定；收入与客户数按基准情景）

| 时间 | 目标与关键结果 | 关键 KPI 目标 | 阶段门或备注 |
| --- | --- | --- | --- |
| 2027-Q1 | 能力护照 schema；3 至 5 家设计伙伴 LOI；威胁模型与 DPIA | schema 评审通过；3 至 5 家付费意向；G0 通过 | P0 进行中（G0 阶段门，非退出） |
| 2027-Q2 | MVP：三模型族、三 harness、九个基础组合扩展至二十、一个任务族 | 3 至 5 个付费试点；可复现率 100%；严重安全缺陷为零 | 表 10 与表 11 通过 |
| 2027-Q3 | V1 内测：SSO、RBAC、审计、持久任务、沙箱合作 | 8 个经复测 harness；3 家试点达到预注册阈值 | G2 至 G5 通过 |
| 2027-Q4 | V1 GA，企业治理版可售，SOC 2 Type I 审计完成并取得报告 | 10 家 toB 付费客户；收入 85 万美元为年度化简化，按上线确认可能低于计划并触发压力计划；8 个适配器 | P2 退出 |
| 2028-Q1 | 多区域与计费；ISO 27001 差距关闭 | 净留存 110%；托管用量毛利率 25% | 预算重审 |
| 2028-Q2 | V2 候选：受授权数据集回归与主权版 beta | 20 家付费客户；三个任务族；未授权 toG/toM 不计收入 | 数据使用与隐私评估 |
| 2028-Q3 | 认证审计与 FedRAMP readiness；OEM 试点 | ISO 27001 与 SOC 2 Type II 审计；3 家渠道伙伴 | 合规门 |
| 2028-Q4 | V2 GA：主权版与 OEM 可售 | 32 家客户；收入 336 万美元；毛利率 63%；适配器目标按季度校准 | P3 退出 |
| 2029 年 | 行业任务包、FedRAMP 推进、CMMC 与等保 | 78 家客户；收入 975 万美元；毛利率 69%；EBITDA 亏损控制在 977 万美元内 | 年度审计 |
| 2030 至 2031 年 | 渠道规模化、区域扩张、单位经济达标 | 2031 年 250 家客户、收入 4,125 万美元、毛利率 71%、EBITDA 129 万美元 | 年度审计与授权或评估结果 |

### 12.4 预算、依赖与质量门运行

预算采用年度规划加季度滚动预测，基准情景按表 28 与表 29 执行；部门预算与实际按项目、客户与环境核算。资本开支按收入 2% 假设；股权激励不计入现金成本但另行披露。招聘与收入、交付能力、认证计划挂钩，超编需 CEO 与 CFO 批准；现金维持至少 12 个月运营缓冲，认证支出与大客户交付启动资金单独审批。

### 表 25：年度预算与关键依赖（口径：基准情景，百万美元；与表 28 一致）

| 类别或依赖 | 2027 | 2028 | 2029 | 2030 | 2031 | 口径、依赖与责任人 |
| --- | --- | --- | --- | --- | --- | --- |
| 直接成本 COGS | 0.38 | 1.24 | 3.02 | 6.53 | 11.96 | 托管、沙箱与评测算力、第三方许可、支持交付与交付人力、伙伴交付费用；CTO 与 CFO |
| 研发费用 | 3.58 | 5.04 | 7.09 | 9.00 | 10.83 | 工程、产品、评测、安全工程与认证工程；CTO 与 CPO |
| 销售与市场 | 1.43 | 2.94 | 5.28 | 7.87 | 10.26 | 直销、伙伴、内容、活动；销售负责人 |
| 管理费用 | 1.49 | 2.52 | 4.13 | 5.63 | 6.91 | 财务、法务、合规、DPO、出口合规、人事、行政；CFO 与 CISO |
| 运营费用合计 | 6.50 | 10.50 | 16.50 | 22.50 | 28.00 | 不含直接成本；表 28 EBITDA 口径 |
| 资本开支 | 0.02 | 0.07 | 0.20 | 0.44 | 0.83 | 收入 2% 的规划假设；基础设施与工具 |
| 依赖：模型 API、版本与 provider 授权 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 快照、价格、区域、转售与嵌入授权；模型关系负责人；多供应商与 BYOK |
| 依赖：harness 上游 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | ACP/MCP 兼容与发布节奏；适配器负责人；版本锁定与 fork |
| 依赖：沙箱与运行时 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | E2B、OpenSandbox、Firecracker、gVisor 等；沙箱负责人；多 runtime 与退出 |
| 依赖：认证与测评 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 3PAO、审计与测评排期；合规负责人；提前预约与备选 |
| 依赖：云区域与硬件 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 云区域、国产硬件与驱动；基础设施负责人；多区域与替代 |
| 依赖：渠道与合同载体 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | SI、云市场、政府合同载体；渠道负责人；多伙伴并行 |
| 依赖：融资 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 种子、A、B 轮按里程碑；CEO 与 CFO；12 个月缓冲 |

**质量门运行。** 表 10 至表 12 是发布与交付的强制门，表 33 是上市法域检查。每个版本建立质量门清单，责任人签署证据；例外进入统一登记，包含原因、范围、补偿控制、到期日与回滚点，每周安全与质量例会复核。重大架构变更触发威胁模型更新、渗透测试与评测重跑；模型或 harness 升级触发受影响评测套件与路由快照回归；客户现场问题进入事后复盘，48 小时内完成初步时间线，30 天内关闭改进项。质量门失败不得通过隐藏测试或修改数据规避，失败证据保留。

### 12.5 RAID 风险登记

### 表 26：RAID 风险、假设、问题与依赖登记（口径：规划假设，2026-12-04 设定；概率与影响为主观评级，季度复核）

| 类型与编号 | 描述 | 概率 | 影响 | 触发信号 | 缓解与应对 | 负责人 |
| --- | --- | --- | --- | --- | --- | --- |
| R01 市场 | POC 到生产转化低，预算延迟 | 中 | 高 | 连续两季度试点转化低于 20% | 付费试点、退出标准、聚焦任务族、降低获客成本 | CEO 与销售 |
| R02 竞争 | 云平台或套件将治理免费内置 | 高 | 高 | 大厂发布同类跨模型治理且价格更低 | 中立、多云、私有化、证据导出、伙伴与认证 | CEO 与 CPO |
| R03 并购 | 关键开源组件被收购或改许可 | 中 | 中高 | 许可或路线公告 | 版本锁定、fork 备份、多供应商、商业授权与退出条款 | CTO 与法务 |
| R04 安全 | 沙箱逃逸、工具投毒或密钥泄漏 | 中 | 极高 | 渗透或红队严重问题、异常外联 | 强制隔离、密钥代理、默认拒绝网络、事件响应与通知 | CISO |
| R05 供应链 | 依赖、模型仓库或网关被入侵 | 中 | 高 | 签名失败、漏洞公告、异常发布 | SBOM、签名、私有仓库、依赖延迟、固定 digest、漏洞 SLA | 安全负责人 |
| R06 合规 | 认证延迟或范围变化影响销售 | 高 | 高 | 审计问题、排期延后 | 分阶段认证、伙伴载体、提前预约、证据自动化、区域替代 | 合规负责人 |
| R07 出口 | 出口管制与制裁影响交付 | 中 | 高 | 规则更新、筛查命中、主体或供应链冲突 | 出口合规计划、分类与筛查、法律意见、区域实体与本地伙伴；信创与美防供应链隔离 | 法务与出口合规官 |
| R08 技术 | 模型与 harness 版本漂移 | 高 | 中高 | API 变化、适配器失败、路由回滚 | 固定快照、兼容测试、canary、评测回归、退役策略 | CTO 与评测 |
| R09 单位经济 | 沙箱与托管用量毛利低 | 中 | 高 | 托管毛利率低于 20%、利用率不足 | 成本上限、BYOC、按量定价、容量调度、产品重构 | CFO 与 CTO |
| R10 交付 | 政府项目实施超支或验收延迟 | 中 | 高 | 超预算 15%、里程碑延期 | 范围管理、伙伴交付、固定价评审、验收条款、准备金 | 客户成功 |
| R11 数据 | 客户数据泄露或违规使用 | 低 | 极高 | 未授权访问、日志异常、越界 | 默认不训练、租户隔离、数据地图、DPA、审计、删除演练 | CISO |
| R12 评测 | 基准污染或 judge 偏差 | 中 | 高 | 公开与私有差异大、评分漂移 | 冻结任务、私有集、人工抽检、pass^k、置信区间、污染审计 | 评测负责人 |
| R13 人才 | 关键岗位招聘慢或流失 | 中 | 中高 | 空缺超过 60 天 | 期权、顾问、文档化、备份、外部伙伴 | CEO |
| R14 现金流 | 融资延迟或收入低于计划 | 中 | 高 | 现金低于未来 12 个月净烧钱覆盖 | 分阶段融资、成本弹性、13 周滚动预测、里程碑释放、备用信贷；季度按表 34 复核 | CFO |
| R15 伙伴 | SI 或云伙伴承诺不兑现 | 中 | 高 | 伙伴管道低于目标、交付差 | 多伙伴、LOI 后计入、授权与激励、客户直接关系、合同退出 | 渠道负责人 |
| A01 假设 | 企业愿意为独立治理与证据付费 | 中 | 高 | 试点付费转化低 | 付费试点与真实合同验证；调整包装与价格 | CEO |
| A02 假设 | 开源核心带来有效线索与适配器 | 中 | 中高 | 贡献与下载增长低 | 社区运营、标准参与、内容与认证；调整投入 | 社区负责人 |
| I01 问题 | 尚无完整产品，需从 MVP 交付 | 高 | 中 | 开发里程碑延期 | 范围冻结、两周迭代、质量门、伙伴补足 | CTO |
| D01 依赖 | 认证机构、云区域与伙伴排期 | 中 | 中高 | 排期推迟 | 提前锁定、备选机构与区域、合同缓冲 | 合规与运营 |
| R16 provider 条款 | API 转售、统一账单或白标未获授权 | 中 | 高 | 未授权代收或账户转租 | BYOK 直签默认，provider 书面授权门，条款监控与下架 | 法务与 CEO |
| R17 主体与制裁 | 中美供应链、实体清单或 FOCI 冲突 | 中 | 高 | 客户、主体或地点筛查命中 | 分离主体与构建链，人员与数据隔离，法律意见，拒绝冲突部署 | CISO 与法务 |
| R18 数据与内容 | 隐私、内容或 IP 投诉导致停服 | 中 | 中高 | 监管问询、投诉激增 | DPA、BAA、SCC/DPF、PIPL、DPIA、DMCA/DSA 流程、事件通知 | DPO 与法务 |
| R19 上市义务 | 中国或 EU 上市义务未完成 | 高 | 高 | 未完成评估、备案、标识或角色判断 | 表 20 与表 33 门禁；本地法律与伙伴；上线前演练 | 合规负责人 |

## 13 团队与组织

AIHub 团队以产品与工程、评测与研究、安全与合规、GTM 与交付为核心。创始团队需要四类互补能力：企业或政府软件商业化，分布式系统与安全架构，模型评测与研究方法，开源社区与生态运营。早期不设庞大管理层，一人可兼多角色，但责任明确；安全、财务与合规在 V1 前必须由专人或外部顾问承担。

**创始团队画像。** CEO 需要十年以上企业软件或公共部门交付经验，做过后发市场与大客户销售，能承担融资与合规合同；CTO 需要分布式系统、沙箱容器、可观测或 AI 基础设施经验，能亲自做架构与招聘并理解开源治理；首席科学家或评测负责人需要模型评测、统计实验与基准研究背景，能设计私有评测与校准 judge；CISO 或合规负责人需要云安全、ISO 与 SOC、政府认证或等保经验，能把控制转成工程。早期还应包括产品负责人、开源社区负责人、解决方案架构师与资深安全工程师。

### 表 27：组织、招聘与关键角色（口径：规划编制，2026-12-04 设定；人数为年末）

| 职能 | 2027 | 2028 | 2029 | 2030 | 2031 | 关键角色与外部支持 |
| --- | --- | --- | --- | --- | --- | --- |
| 工程与平台 | 12 | 20 | 28 | 36 | 44 | CTO、架构师、后端、前端、SRE、安全工程、沙箱工程 |
| 产品与设计 | 3 | 5 | 7 | 9 | 11 | CPO、产品经理、设计、技术写作 |
| 评测与研究 | 4 | 7 | 10 | 13 | 16 | 首席科学家、评测负责人、数据与统计、judge 校准 |
| 销售与市场 | 4 | 8 | 13 | 19 | 25 | 销售负责人、AE、解决方案架构师、市场、伙伴 |
| 客户成功与交付 | 3 | 5 | 8 | 12 | 16 | 交付负责人、CSM、支持、培训 |
| 财务、法务与合规 | 2 | 3 | 4 | 5 | 6 | CFO 或 COO、法务、合规、DPO、出口合规、采购、人事；CISO 与 DPO 可由顾问先兼任 |
| 年末合计 | 28 | 48 | 70 | 94 | 118 | 与表 25 费用及表 28 收入匹配 |
| 外部顾问 | 3 至 5 | 5 至 8 | 8 至 12 | 12 至 15 | 15 至 20 | 律师、评估顾问、3PAO、CMMC 顾问、DPO、出口与制裁顾问、审计 |

**组织原则。** 工程与评测不分离为互不反馈的部门：评测负责人参与产品发布与路由策略，工程保障评测运行器与证据链；安全与合规拥有发布否决权；CISO、DPO、出口合规官与开源办公室在 V1 前由专人或顾问承担；销售承诺进入交付与产品评审；客户成功拥有续约与扩张目标。外部顾问以项目制签约；董事会由两名创始人、两名投资人和一名独立董事组成，独立董事优先具有企业 IT 或公共部门合规背景；设技术与安全顾问委员会，不参与日常运营。关键岗位有备份与文档化要求，任何人离职不得带走客户数据或唯一知识。

## 14 财务模型与融资需求

### 14.1 模型假设与公式

财务模型以 2027 至 2031 五个财年、美元计价、合并口径编制，为规划假设而非事实或承诺。收入等于付费客户数乘混合 ARPU；付费客户不含免费社区用户；混合 ARPU 包含 Team、Enterprise、Sovereign 与 OEM 的年度经常性合同金额，不含模型 token 转售、一次性实施服务与代收代付。收入确认按 ASC 606 与 IFRS 15 判断 principal 或 agent，未取得 provider 转售授权时不代收模型费用；模型不含所得税、VAT/GST、预扣税、转让定价与股权激励。毛利率等于收入减直接成本；直接成本含托管、沙箱与评测算力、第三方许可、支持与交付人力、伙伴交付费用；渠道折扣与云市场费用从净收入扣除；运营费用含研发、销售与市场、管理；EBITDA 等于毛利减运营费用；自由现金流等于 EBITDA 减资本开支，资本开支按收入 2% 假设；融资需求等于最大累计自由现金流缺口乘 1.2 运营缓冲并向上取整；基准期末现金按表 30 分期到账，保守与乐观按最低融资首年全额到账仅作情景对照；跑道等于期末现金除以当年自由现金流月均消耗，正现金流年度不适用。

**毛利与成本假设。** 综合毛利率路径为保守 45%、56%、61%、63%、64%，基准 55%、63%、69%、70%、71%，乐观 58%、68%、72%、74%、74%；基准 2031 年按客群桥为 71.4%（toB 75.3%），模型采用 71.0% 留 0.4pp 未分配平台支持成本缓冲，表 1、表 25 与表 28 同一口径。直接成本构成为云与沙箱及评测算力 10%、第三方许可 5%、支持与交付人力 10%、支付与其他 4%（按收入比例）；保守情景折扣更深、服务占比更高，乐观情景 toB 与 OEM 占比更高。托管与评测算力计入直接成本；客户成功与交付人员直接成本计入直接成本，其余研发、销售、管理计入运营费用；股权激励未计入现金成本。

**客户、ARPU 与定价假设。** 客户桥按 8% 混合 logo 流失计算，2027 至 2031 年新增约 10、22.8、48.6、78.2、112 家，对应期末 10、32、78、150、250 家；2031 年拆分约 Enterprise 102、Team 95、toG 29、toM 8、OEM 16 家。若到 2029 年仍未取得适用政府或国防授权、伙伴合同，则 toG 与 toM 的 37 家账户不进入收入基准，2031 收入约减少 1,680 万美元并触发费用削减与扩展融资压力计划，不纳入三情景结果。ARPU 从 8.5 万增至 16.5 万美元，包含价格、组合与扩张，净留存扩张通过 ARPU 体现而不重复计入客户数。基准 2027 年收入主要来自 toB 付费设计伙伴；toG 与 toM 收入只有在表 20 的评估、授权或伙伴合同里程碑满足后进入基准，未取得前只作上行选择权。表 16 标价为验证上限，设计伙伴可通过首年折扣或按成果计费试点，未完成 10 至 15 家买家价格敏感度测试前不把该价格当作已验证 WTP；折扣、渠道费用和云市场费从净收入扣除。

**合规与评估成本。** 五年资金用途中安全、合规、评估与法律储备不低于 15%，包含 SOC 2、ISO、3PAO、CMMC C3PAO、等保测评、密评、渗透测试与法律意见；2027 年由 CISO、DPO 与出口合规负责人（可先由顾问兼任）承担职责，相关费用纳入管理费用与专项储备，不因收入延期削减强制安全与出口控制。

### 表 28：五年三情景财务模型（口径：规划假设，百万美元；客户为付费账户；ARPU 为千美元；EBITDA 不含股权激励、所得税、VAT/GST 与间接税；基准期末现金按表 30 分期到账，保守与乐观按最低融资首年全额到账对照）

| 情景与年度 | 付费客户 | ARPU | 收入 | 毛利率 | 毛利 | 运营费用 | EBITDA | 自由现金流 | 累计自由现金流 | 期末现金 | 跑道 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 保守 2027 | 6 | 75 | 0.45 | 45% | 0.20 | 5.00 | -4.80 | -4.81 | -4.81 | 31.19 | 77.9 个月 |
| 保守 2028 | 18 | 85 | 1.53 | 56% | 0.86 | 7.00 | -6.14 | -6.17 | -10.98 | 25.02 | 48.6 个月 |
| 保守 2029 | 40 | 100 | 4.00 | 61% | 2.44 | 9.50 | -7.06 | -7.14 | -18.12 | 17.88 | 30.0 个月 |
| 保守 2030 | 72 | 115 | 8.28 | 63% | 5.22 | 11.50 | -6.28 | -6.45 | -24.57 | 11.43 | 21.3 个月 |
| 保守 2031 | 110 | 130 | 14.30 | 64% | 9.15 | 13.50 | -4.35 | -4.63 | -29.20 | 6.80 | 17.6 个月 |
| 基准 2027 | 10 | 85 | 0.85 | 55% | 0.47 | 6.50 | -6.03 | -6.05 | -6.05 | 8.95 | 17.8 个月 |
| 基准 2028 | 32 | 105 | 3.36 | 63% | 2.12 | 10.50 | -8.38 | -8.45 | -14.50 | 10.50 | 14.9 个月 |
| 基准 2029 | 78 | 125 | 9.75 | 69% | 6.73 | 16.50 | -9.77 | -9.97 | -24.47 | 15.53 | 18.7 个月 |
| 基准 2030 | 150 | 145 | 21.75 | 70% | 15.23 | 22.50 | -7.28 | -7.71 | -32.18 | 7.82 | 12.2 个月 |
| 基准 2031 | 250 | 165 | 41.25 | 71% | 29.29 | 28.00 | 1.29 | 0.46 | -31.72 | 8.28 | 不适用，已转正 |
| 乐观 2027 | 16 | 95 | 1.52 | 58% | 0.88 | 7.50 | -6.62 | -6.65 | -6.65 | 30.35 | 54.8 个月 |
| 乐观 2028 | 55 | 120 | 6.60 | 68% | 4.49 | 13.50 | -9.01 | -9.14 | -15.79 | 21.21 | 27.8 个月 |
| 乐观 2029 | 130 | 150 | 19.50 | 72% | 14.04 | 23.00 | -8.96 | -9.35 | -25.14 | 11.86 | 15.2 个月 |
| 乐观 2030 | 240 | 180 | 43.20 | 74% | 31.97 | 36.00 | -4.03 | -4.90 | -30.04 | 6.96 | 17.1 个月 |
| 乐观 2031 | 400 | 210 | 84.00 | 74% | 62.16 | 50.00 | 12.16 | 10.48 | -19.56 | 17.44 | 不适用，已转正 |

**融资需求、分期与流动性。** 保守情景最大累计缺口 2,920 万美元乘 1.2 得 3,504 万美元并取整为 3,600 万美元，与表 28 保守期末现金一致；保守情景 2031 年 EBITDA 仍为负，3,600 万美元仅覆盖规划期现金需求，需提前追加融资或执行成本削减，不纳入基准三笔计划；基准情景最大缺口 3,218 万美元乘 1.2 得 3,861 万美元并取整为 3,900 万美元，实际计划 4,000 万美元以覆盖未来 12 个月净烧钱；乐观情景最大缺口 3,004 万美元乘 1.2 得 3,605 万美元取整为 3,700 万美元。基准分三笔：2027 年 1 月种子 1,500 万美元，2028 年 1 月 A 轮 1,000 万美元，2029 年 1 月 B 轮 1,500 万美元，合计 4,000 万美元。按表 34 季度现金流，2027 年末现金 8.95 百万美元，按下一年度净烧钱可覆盖 12.7 个月；2028 年末 10.50 百万美元覆盖 12.6 个月；2029 年末 15.53 百万美元覆盖 24.2 个月；2030 年末 7.82 百万美元覆盖 12.2 个月，2031 年现金流转正。若客户数下降 20% 或认证延迟超过两个季度，触发季度剧本：立即冻结招聘与非必要市场支出，2028 年起运营费用削减 15%，延后非核心区域与 OEM，必要时提前启动扩展融资或桥接；客户数下降 20% 且不作为时最低资金需求约 5,100 万美元，及时削减 15% 费用后模型最低资金约 3,700 万美元，4,000 万美元计划可覆盖但需在 2028-Q1 前执行并每季度验证 12 个月缓冲。月度模型按 pipeline、headcount、云账单与资本开支滚动更新，每季度以表 34 校验，不得以单点年度数字替代现金监控。

### 14.2 敏感性分析

敏感性基于基准情景，只改变一个变量，其他变量不变；自由现金流与最低融资需求按表 28 公式重算；最低融资需求基准为 3,900 万美元。结果为规划参考，不是保证。最敏感变量是客户数与运营费用，其次是 ARPU 与毛利率；管理层以客户数、运营费用与合规定价为季度控制重点。

### 表 29：基准情景敏感性（口径：单变量敏感性，2026-12-04 规划模型；金额百万美元，最低融资需求取整）

| 变动 | 2031 收入变化 | 2031 EBITDA 变化 | 最低融资需求变化 | 基准最低融资需求 3,900 万对应值 | 解读 |
| --- | --- | --- | --- | --- | --- |
| ARPU 下降 10% | -4.13 | -2.93 | +6 | 4,500 万美元 | 价格压力或折扣扩大 |
| ARPU 上升 10% | +4.13 | +2.93 | -3 | 3,600 万美元 | 高端包装或政企占比提升 |
| 客户数下降 20% | -8.25 | -5.86 | +12 | 5,100 万美元 | 获客或转化失败，影响最大 |
| 客户数上升 20% | +8.25 | +5.86 | -6 | 3,300 万美元 | 渠道或开源漏斗超预期 |
| 毛利率下降 5 个百分点 | 0 | -2.06 | +4 | 4,300 万美元 | 托管、交付或第三方成本上升 |
| 毛利率上升 5 个百分点 | 0 | +2.06 | -2 | 3,700 万美元 | 软件占比提升或交付自动化 |
| 运营费用上升 15% | 0 | -4.20 | +15 | 5,400 万美元 | 招聘、评估或市场超支 |
| 运营费用下降 15% | 0 | +4.20 | -10 | 2,900 万美元 | 成本弹性计划有效 |

**资金用途与里程碑释放。** 五年累计资金用途：研发与评测约 40%，市场与渠道约 22%，安全、合规、评估与法律约 15%，交付与客户成功约 13%，现金缓冲与营运资金约 10%。种子用于团队、MVP 单楔子、设计伙伴与出口和数据保护基线；A 轮用于企业治理、V1、SOC 2 Type II 与 ISO 27001、渠道起步；B 轮用于主权版、FedRAMP 20x 与 CMMC 准备、区域扩张与 OEM。每笔释放条件见表 30，评估与出口合规费用不因收入未达而削减。

### 表 30：融资用途、释放条件与现金检查（口径：基准情景规划，2026-12-04 设定；金额百万美元）

| 融资阶段 | 金额 | 时点 | 主要用途 | 释放条件 | 现金检查 |
| --- | --- | --- | --- | --- | --- |
| 种子或 Pre-A | 15.00 | 2027 年 1 月 | 团队、MVP 单楔子、设计伙伴、出口与数据保护基线 | 3 至 5 家设计伙伴 LOI；威胁模型与合规方案；不要求产品已完成 | 2027 年末 8.95，覆盖下一年度 burn 12.7 个月 |
| A 轮 | 10.00 | 2028 年 1 月 | 企业治理、V1、SOC 2 Type II、ISO 27001、渠道起步 | MVP 退出标准；5 个付费试点；V1 可售；8 个经复测适配器目标，按季度校准 | 2028 年末 10.50，覆盖 12.6 个月 |
| B 轮 | 15.00 | 2029 年 1 月 | 主权版、FedRAMP 20x 与 CMMC 准备、区域扩张、OEM | V2 GA；32 家付费客户；SOC 2 Type II 与 ISO 27001；离线验收；授权进展以官方为准 | 2029 年末 15.53，2030 年末 7.82，覆盖 12.2 个月 |
| 合计 | 40.00 | 2027 至 2029 | 与最低测算 3,900 万美元加流动性缓冲一致 | 每次融资以质量门、现金检查与商业里程碑为前提 | 详见附录表 34 |
## 15 风险、缓解、退出与长期战略

### 15.1 风险缓解

表 26 是执行层 RAID 台账；战略层缓解遵循七个原则。第一，需求风险通过付费试点、预注册停止标准与任务族聚焦缓解，不把 POC 数量当收入。第二，平台竞争风险通过受监管私有化、可导出与迁移 SLA 缓解，不把中立当护城河，把云厂商视为渠道与生态。第三，技术风险通过多 runtime、多网关、多观测后端与可 fork 能力缓解，关键组件必须有替代路径。第四，合规风险通过分阶段评估与授权、伙伴载体、证据自动化缓解，授权时间表变化不阻断商业市场。第五，财务风险通过三情景、4,000 万美元分期计划、12 个月现金覆盖、成本弹性与里程碑融资缓解。第六，安全风险通过强制隔离、密钥代理、供应链签名、红队与事件响应缓解，安全事件按合同与法律披露。第七，人才与组织风险通过文档化、备份与顾问网络缓解。

### 15.2 退出情景与长期战略

AIHub 的长期目标是成为独立的模型×harness 治理与证据基础设施，而不是以被收购为导向。若出现战略机会，潜在买方类型包括云与基础设施厂商、可观测与安全平台、企业软件与系统集成商、评测与数据公司；2026 年已有 ClickHouse 收购 Langfuse、Palo Alto Networks 收购 Portkey、Promptfoo 加入 OpenAI 等案例，说明战略价值存在，也说明独立中立性稀缺 [来源](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)[来源](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/)。任何并购买方必须承诺开源核心继续、客户数据可导出、价格与支持不劣化、评测方法独立、治理结构透明；否则管理层与董事会应拒绝。长期战略包括把 schema 与评测规范推进到中立基金会、建立验证生态与中立治理、扩展主权与行业任务包、保持财务独立与正现金流。退出不是财务模型假设，融资回报来自持续经营与市场份额，而不是并购溢价。

### 表 31：风险缓解与退出情景（口径：战略规划，2026-12-04 设定；概率影响见表 26）

| 风险或情景 | 缓解措施 | 触发与决策点 | 责任角色 |
| --- | --- | --- | --- |
| 市场转化慢 | 付费试点、聚焦任务族、降低 CAC、渠道合作 | 连续两季度低于计划 30% 时重定 GTM | CEO 与销售 |
| 平台内置治理 | 中立多云、私有化、证据导出、认证与伙伴 | 大厂发布同类捆绑时加速差异功能与客户沟通 | CEO 与 CPO |
| 开源组件并购或闭源 | 多供应商、版本锁定、fork 与法律退出条款 | 许可或路线变化公告 30 天内评估替代 | CTO 与法务 |
| 评估、认证或授权失败 | 分阶段评估与授权、伙伴载体、证据自动化、备选机构 | 审计问题或排期延后两个季度 | 合规负责人 |
| 现金不足 | 成本弹性、融资提前、里程碑控制、信用额度 | 现金低于 12 个月运营费用 | CFO |
| 战略收购机会 | 只接受保护开源、客户与中立性的条款 | 董事会评估战略必要性与员工客户利益 | 董事会 |
| 长期独立经营 | 正现金流、合规与渠道壁垒、标准化验证生态 | 2031 年实现正现金流与稳定增长 | CEO 与 CFO |

## 16 附录：方法、来源与术语

### 16.1 调研方法与口径

本计划基于 2026-12-04 的公开资料与 16 个专项调研席位报告综合撰写，覆盖模型网关、推理服务、模型生态、agent 框架、编码 harness、agent 平台、沙箱、协议、观测评测、许可证合规、基准研究、工作流编排、企业市场、政府国防、公司融资与 AIHub 架构。方法遵循四条规则：优先官方文档、官方公告、许可证原文与可复现论文；每个市场、融资、价格与竞品数字给出来源链接、日期与口径；不把厂商自述、搜索摘要或第三方报告当审计事实，无法核验项明确标注；toM 只使用公开合法商业与合规资料，不引用或推断涉密、战术或非公开采购信息。GitHub 指标多数因匿名 API 配额耗尽只有徽章近似值，本计划正文不依赖 star 数作市场或技术判断；估值、收入、融资来自媒体报道者均注明二手；公开价格会变化，采购前需复核。

**主要未核验项。** 一，开源项目精确 GitHub 指标与部分许可字段仍为近似或未核验，需 API 配额恢复后复核；内部证据审计曾标记证据缺口、冲突与许可 null，本版对关键结论已用更可信公开来源降级、替换或剔除，未关闭项保留在此。二，Terminal-Bench 4.1 题量约 66 题仅来自第三方快照；GAIA、SWE-Lancer、MLE-bench 等数据许可与版本存在未核验项。三，表 2 市场报告为单一机构或销售页摘要，未经独立审计；相邻市场规模估计不当作预算或 SAM。四，FedRAMP 20x 时长与费用是项目估计，DoD IL 与 ATO 无统一公开费率；CMMC 适用由合同与规则决定；认证、评估与授权状态以主管机构为准。五，部分厂商价格无公开统一标价或页面受限；动态价格以合同与页面当日为准。六，公司收入、ARR、估值与并购状态多来自媒体或厂商自述，未审计，交易完成以官方公告为准。七，欧盟、英国、海湾、日韩本地认证与法律、中国信创目录与测评结果需本地核验。八，所有财务、客户数、价格与认证或授权时间均为规划假设，不是承诺或预测；表 16 定价尚未经 WTP 验证。九，provider 转售、白标与统一账单授权尚未取得，欧盟与美国、中国评估尚未完成；本计划未声称已有原型、客户生产实测或第三方审计的产品性能，也未取得 provider 转售或白标授权；所有效果与财务均为待验证假设。本计划不是法律意见，实施前须持证律师与主管机构确认。

### 表 32：主要公开来源（口径：访问或发布日期 2026-12-04，除标注；公开可访问来源清单）

| 主题 | 来源 | 用途 | 日期与口径 |
| --- | --- | --- | --- |
| 市场 | [MarketsandMarkets AI Agents 市场页](https://www.marketsandmarkets.com/Market-Reports/ai-agents-market-15761548.html) | AI agents 市场 2025 至 2030 年估计 | 第三方报告页，非 AIHub TAM 唯一依据 |
| 可观测市场 | [Research and Markets AI Observability](https://www.researchandmarkets.com/reports/6288408/ai-observability-market-global-forecast) | 表 2 TAM 代理锚点 | 2026 年摘要口径，单一来源 |
| 企业采用 | [IDC CIO Playbook 2025 摘要](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html) | 采用率、预算、部署偏好 | Lenovo 委托 IDC 调查 n=2,920；非独立审计 |
| AI 项目失败 | [Gartner GenAI 项目失败分析](https://www.gartner.com/en/articles/genai-project-failure) | POC 淘汰与治理缺口 | 厂商报告摘要，非独立审计 |
| 协议 | [MCP 2026-07-28 规范博客](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | MCP 无状态、授权、扩展 | 官方规范公告 |
| 协议 | [A2A v1.0 Builder Guide](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) | A2A 治理与对象 | 基金会官方博客 |
| 协议 | [Zed ACP Registry](https://zed.dev/blog/acp-registry) | ACP 分发与采用 | 官方博客 2026-01-28 |
| 协议 | [AG-UI 1.0 规范](https://docs.ag-ui.com/spec/1.0.md) | 前端事件流 | 官方规范 |
| 可观测 | [OpenTelemetry GenAI 约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | 遥测映射 | 官方文档，Development 口径 |
| 基准 | [Terminal-Bench 4.1](https://www.tbench.ai/) | 模型与 harness 组合分、成本 | 抓取时点 2026-12-04，动态榜 |
| 基准 | [ShellBench 论文](https://arxiv.org/abs/2611.32946) | 模型与 harness 差异 | 2026-11 论文，作者口径 |
| 基准 | [SWE-bench Verified](https://www.swebench.com/verified.html) | 500 题人审子集 | 官方页面 2026-12-04 |
| 基准 | [RouterArena](https://arxiv.org/html/2510.00202) | 路由多维指标 | 论文口径 |
| 网关 | [LiteLLM Enterprise 文档](https://docs.litellm.ai/docs/enterprise) | 100 家以上 provider、预算与治理 | 官方文档 2026-12-04 |
| 网关 | [LiteLLM Security](https://www.litellm.ai/security) | 发布链与安全响应 | 官方安全页 |
| 融资 | [LangChain Series C](https://www.langchain.com/blog/series-c) | 3 亿美元 C 轮与 30 亿美元估值 | 官方博客 2026-11-13 |
| 融资 | [Temporal Series E](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai) | 5.5 亿美元 E 轮与 125.5 亿美元估值 | 官方博客 |
| 并购 | [ClickHouse 收购 Langfuse](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres) | 4 亿美元 D 轮与收购 | 官方博客 2026-01-16 |
| 并购 | [Promptfoo 加入 OpenAI](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) | 评测工具并购 | 官方博客 2026-03-09 |
| 价格 | [Langfuse Pricing](https://langfuse.com/pricing) | Core 29 美元、Pro 199 美元每月 | 官方页面 2026-12-04 |
| 价格 | [Braintrust Pricing](https://www.braintrust.dev/pricing) | Pro 249 美元每月与用量 | 官方页面 2026-12-04 |
| 价格 | [E2B Pricing](https://e2b.dev/pricing) | Pro 150 美元每月加按秒 | 官方页面 2026-12-04 |
| 价格 | [OpenRouter Pricing](https://openrouter.ai/pricing) | 平台费 5.5% 与 8% | 官方页面 2026-12-04 |
| 企业平台 | [Microsoft Copilot Studio 计费](https://learn.microsoft.com/zh-cn/microsoft-copilot-studio/billing-licensing) | credits 计费 | 官方文档 |
| 企业平台 | [AWS AgentCore Pricing](https://aws.amazon.com/cn/bedrock/agentcore/pricing/) | vCPU 与 Gateway 计费 | 官方页面 2026-12-04 |
| 政府合规 | [FedRAMP 20x](https://demo.fedramp.gov/20x/) | Class A/B/C 时长与费用估计 | FedRAMP 项目估计 2026-12-04 |
| 政府合规 | [FedRAMP 2026 Rules](https://www.fedramp.gov/2026/sources/rules/) | 规则入口 | 官方规则库，版本以页面实时值为准，版本号未独立复核 |
| 政府合规 | [CMMC 最终规则](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm) | Level 1/2/3 要求 | 89 FR 83092，2024-12-16 生效 |
| 出口管制 | [BIS 2026-11-19 规则](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529) | 先进计算远程访问许可 | 官方联邦公报 |
| 出口管制 | [ITAR 22 CFR Chapter I Subchapter M](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf) | 国防技术数据与云托管 | 2025 版 CFR |
| 中国合规 | [生成式人工智能服务管理暂行办法](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html) | 备案与安全评估 | 2023-08-15 施行 |
| 中国合规 | [网络安全等级保护基本要求](https://std.samr.gov.cn/gb/search/gbDetailedCNF?id=88F4E6DA63434198E05397BE0A0ADE2D) | GB/T 22239-2019 | 2019-12-01 实施 |
| 中国合规 | [商用密码应用安全性评估管理办法](https://www.gov.cn/zhengce/202501/content_6997433.htm) | 密评与备案 | 官方政策 |
| 许可 | [Apache License 2.0](https://opensource.org/license/apache-2-0) | 出站许可与专利条款 | OSI 正文 |
| 许可 | [Elastic License 2.0](https://www.elastic.co/licensing/elastic-license) | 托管服务限制 | 官方许可页 |
| 供应链 | [SLSA v1.1 Levels](https://slsa.dev/spec/v1.1/levels) | 来源证明等级 | 官方规范 |
| 供应链 | [Sigstore Overview](https://docs.sigstore.dev/about/overview/) | 签名与透明日志 | 官方文档 |
| 隐私与内容 | [PIPL 公开文本](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm) | 个人信息保护法 | 官方文本 |
| 隐私与内容 | [GDPR](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679) | 欧盟数据保护与传输 | 官方文本 |
| 隐私与内容 | [DSA](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065) | 欧盟通知与行动机制 | 官方文本 |
| 隐私与内容 | [DMCA](https://www.copyright.gov/dmca/) | 通知删除与指定代理 | 官方页面 |
| 隐私与内容 | [HIPAA](https://www.hhs.gov/hipaa/for-professionals/privacy/laws-regulations/index.html) | 医疗数据与 BAA | 官方页面 |
| 隐私与内容 | [CCPA](https://oag.ca.gov/privacy/ccpa) | California 隐私权 | 官方页面 |
| 出口与投资 | [CFIUS](https://www.cfius.gov/) | 外资审查评估 | 官方页面 |
| 出口与投资 | [EU 2021/821](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32021R0821)[EU 2024/2547](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R2547) | 欧盟两用物项 | EUR-Lex |
| 出口与投资 | [中国两用物项条例](https://www.gov.cn/gongbao/2024/issue_11686/202411/content_6985161.html) | 中国两用物项出口管制 | 国务院公报 |
| 评测方法 | [HAL 三维评测论文](https://arxiv.org/abs/2510.11977) | 模型、scaffold 与基准交互 | 论文口径，仅作方法证据 |
| 合同条款 | [Anthropic Commercial Terms](https://www.anthropic.com/legal/commercial-terms) | API 转售限制 | 官方条款 |
| 合同条款 | [OpenAI Services Agreement](https://openai.com/policies/services-agreement/) | 账户与密钥转售限制 | 官方条款 |
| 欧盟合规 | [AI Act 开源 GPAI FAQ](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source) | 开源豁免条件与版权、训练摘要 | 官方 FAQ |
| 欧盟合规 | [EC AI Act 框架与时间线](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai) | GPAI、执行、Annex 时间 | 官方页面 |
| 欧盟合规 | [AI Act 法规文本](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689) | Article 2、50、53 等 | EUR-Lex |
| 政府合规 | [FedRAMP 20x Class](https://www.fedramp.gov/2026/providers/start/class/) | Class 与影响级别对齐 | 官方页面 |
| 中国合规 | [商用密码管理条例](https://www.gov.cn/zhengce/content/202305/content_6875927.htm) | 商密检测认证与进出口 | 2023 条例 |
| 中国合规 | [数据跨境规定](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm) | 出境路径 | 官方规定 |
| 模型许可 | [Mistral MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) | 非商业限制 | 官方公告 |

### 16.2 法域、角色、义务与证据矩阵

### 表 33：法域×角色×义务×证据矩阵（口径：AIHub 合规工作底稿，2026-12-04；非法律意见，须持证律师确认）

| 法域与框架 | 角色或触发 | 核心义务 | 上市前证据与控制 | 状态与责任人 | 依据 |
| --- | --- | --- | --- | --- | --- |
| 模型 API 合同 | AIHub 代收、统一账单、白标或嵌入 | 默认 BYOK 直签；未经 provider 书面批准不得转售、转租账户或转交密钥；第三方网关遵守其条款；主净额与税 | provider 授权文件、合同与 AUP flow-down、密钥隔离审计、账单口径 | 未授权功能不上线；法务与 CEO | [Anthropic](https://www.anthropic.com/legal/commercial-terms)[OpenAI](https://openai.com/policies/services-agreement/) |
| 模型权重与数据 | AIHub 托管、镜像、离线包、OEM 或微调 | 五层权利结论；AUP 与归属传递；月活与禁止用途；不把开放权重当 OSI 开源；数据集单独许可 | 模型卡、LICENSE、哈希、审批与下架记录、ML-BOM | 默认不镜像；模型治理委员会 | [Gemma](https://gemma.ai/resources/terms.md)[MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) |
| 开源许可证 | 代码、容器、文档与依赖 | Apache 核心；MPL 文件级；GPL 与 AGPL 逐案，进程隔离不免责；LGPL 例外义务；禁止许可目录阻断 | 文件级 CI、SBOM、NOTICE、例外登记、DCO/CLA 记录 | 发布门；开源办公室与法务 | [AGPL](https://opensource.org/license/agpl-v3)[BUSL](https://spdx.org/licenses/BUSL-1.1.html) |
| 美国出口与制裁 | 软件、加密、模型、远程服务、人员与客户；外资或美国业务并购 | EAR 分类与 deemed export；ECCN 与许可；OFAC、BIS、欧盟英国制裁与被拒方；最终用途与目的地；远程访问限制；评估 CFIUS 管辖与申报 | 出口合规计划、分类记录、人员矩阵、筛查日志、合同条款、培训、CFIUS 评估 | 2027 前上线；出口合规官与法务 | [BIS 规则](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)[CFIUS](https://www.cfius.gov/) |
| 美国 ITAR 与涉密 | 国防技术数据、授权环境、FCL | DDTC 注册适用性、TCP、US-person、许可与环境要求；无 FCL 排除 classified；多租户不处理国防技术数据 | 注册与许可文件、TCP、人员审查、客户授权环境、数据流图 | 条件触发；法务与安全 | [22 CFR](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf) |
| 欧盟与中国两用物项 | 出口、再出口、软件或技术转移 | 欧盟两用物项许可与清单、中国两用物项出口许可；最终用途与最终用户审查；远程支持与视同出口控制 | 分类与许可记录、客户与用途审查、合同限制、培训 | 进入市场前；出口合规官 | [EU 2021/821](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32021R0821)[EU 2024/2547](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R2547)[中国条例](https://www.gov.cn/gongbao/2024/issue_11686/202411/content_6985161.html) |
| 美国 FedRAMP | 联邦云服务边界 | 20x Class 与影响级别对齐；SOC 2 Type II 前提；readiness 不等于 authorization；Rev5 停止新申请；self-hosted 与 hybrid 规则待发布 | 规则映射、评估证据、3PAO 安排、授权书、持续监控 | 目标 Class 以官方为准；公共部门负责人 | [20x](https://demo.fedramp.gov/20x/)[Class](https://www.fedramp.gov/2026/providers/start/class/) |
| 美国国防 | DoD IL、ATO、CMMC、FAR 与 DFARS | IL 与 ATO 独立；CMMC L1/L2/L3；合同 flow-down；数据权利与审计；FOCI 与人员隔离 | 评估证据、SPRS、C3PAO、合同条款、主体隔离 | 项目触发；公共部门与法务 | [CMMC](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)[DFARS](https://www.govinfo.gov/content/pkg/FR-2025-09-10/html/2025-17359.htm) |
| 欧盟 AI Act | GPAI provider 与 distributor；AI 系统 provider 与 deployer | 角色判定；禁止性实践；Article 50 透明度（自 2026-08-02 适用，投放前必须符合）；高风险 Annex 时间；GPAI 文档、版权政策与训练内容摘要；付费托管不能依赖开源豁免 | 角色矩阵、技术文档、透明功能测试、版权政策、DPIA、符合性记录 | 2027 判定；适用即符合并持续留证；合规负责人 | [法规](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)[FAQ](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source) |
| GDPR 与 UK GDPR | controller、processor、代表 | DPA、子处理者、SCC 或 DPF 与 TIA、DPIA、处理记录、EU 与 UK 代表、72 小时通知、数据主体权利 | 数据地图、DPA、传输评估、代表任命、删除证明、事件演练 | 2027 建立；DPO | [GDPR](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679) |
| 中国生成式 AI 与内容 | 公众服务提供者或分发平台 | 安全评估、算法备案、内容标识显式与隐式、内容治理与投诉、训练数据与未成年人保护 | 评估与备案材料、标识接口测试、内容流程、日志 | 上线前门；中国区负责人 | [办法](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html)[标识](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm) |
| 中国数据与个人信息 | PIPL 处理者、受托方、跨境 | 合法性基础、单独同意、PIPIA、境内存储、数据出境安全评估或标准合同或认证、网络数据条例 | 隐私政策、PIPIA、出境申报、数据地图、删除与审计 | 上线前与年度；DPO | [PIPL](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm)[出境规定](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm) |
| 中国网络与密码 | 网络运营者、商用密码使用与产品 | ICP 与增值电信、EDI 判定；等保测评；密评；商用密码产品检测认证与进出口；涉密资质由持证主体 | 许可或备案、测评报告、密评报告、产品认证、进出口许可、持证伙伴协议 | 立项与年检；合规负责人 | [商密条例](https://www.gov.cn/zhengce/content/202305/content_6875927.htm)[密评](https://www.gov.cn/zhengce/202501/content_6997433.htm) |
| 中国主体与涉密 | 外资、涉密与美国防业务 | 涉密集成资质限制与外资人员条件；分别设立适格主体或持证伙伴，数据、源码、人员隔离；信创适配不等同认证 | 主体结构、资质文件、隔离证明、人员审查、FOCI 评估 | 进入前；董事会与法务 | [资质办法](https://www.gov.cn/gongbao/content/2021/content_5595928.htm) |
| 美国州法与行业 | 消费者、医疗、托管内容 | CCPA/CPRA 服务商条款；HIPAA BAA；DMCA 512 指定代理；DSA 通知行动；消费者续费与退款 | DPA 与 BAA、投诉流程、指定代理、下架记录、隐私请求记录 | 按市场；DPO 与法务 | [CCPA](https://oag.ca.gov/privacy/ccpa)[HIPAA](https://www.hhs.gov/hipaa/for-professionals/privacy/laws-regulations/index.html)[DMCA](https://www.copyright.gov/dmca/)[DSA](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065) |
| 税务、财务与商业行为 | 全球销售、渠道、代理 | VAT/GST、预扣税、转让定价、ASC 606 与 IFRS 15、FCPA 与英国反贿赂法、反不正当竞争、比较宣传可证实性 | 税务意见、主净额分析、第三方尽调、培训与审批、声明审查 | 上线前；CFO 与法务 | 工作底稿，待持证税务与法律顾问确认 |
| 其他区域扩展 | 韩国、日本、沙特、阿联酋、英国等 | 当地隐私、消费者、网络安全、AI 与产品责任、数据本地化适用性评估 | 区域法律评估、DPA、代表、备案与许可清单 | 进入前；区域负责人 | 区域法律评估工作底稿，待当地律师确认 |

### 16.3 基准情景季度现金与流动性检查

### 表 34：基准情景季度现金与流动性（口径：百万美元；收入、直接成本、运营费用与资本开支按年内线性简化，融资按季度初到账；月度模型滚动，季度汇总；逐格四舍五入，个别季度现金与相邻项相减有 ±0.01 差异）

| 期间 | 期初现金 | 融资到账 | 收入 | 直接成本加运营费用加资本开支 | 期末现金 | 流动性检查 |
| --- | --- | --- | --- | --- | --- | --- |
| 2027-Q1 | 0.00 | 15.00 | 0.21 | 1.72 | 13.49 | 月度滚动 |
| 2027-Q2 | 13.49 | 0.00 | 0.21 | 1.72 | 11.98 | 月度滚动 |
| 2027-Q3 | 11.98 | 0.00 | 0.21 | 1.72 | 10.46 | 月度滚动 |
| 2027-Q4 | 10.46 | 0.00 | 0.21 | 1.72 | 8.95 | 下一年度 burn 覆盖 12.7 个月 |
| 2028-Q1 | 8.95 | 10.00 | 0.84 | 2.95 | 16.84 | 月度滚动 |
| 2028-Q2 | 16.84 | 0.00 | 0.84 | 2.95 | 14.73 | 月度滚动 |
| 2028-Q3 | 14.73 | 0.00 | 0.84 | 2.95 | 12.61 | 月度滚动 |
| 2028-Q4 | 12.61 | 0.00 | 0.84 | 2.95 | 10.50 | 下一年度 burn 覆盖 12.6 个月 |
| 2029-Q1 | 10.50 | 15.00 | 2.44 | 4.93 | 23.01 | 月度滚动 |
| 2029-Q2 | 23.01 | 0.00 | 2.44 | 4.93 | 20.52 | 月度滚动 |
| 2029-Q3 | 20.52 | 0.00 | 2.44 | 4.93 | 18.02 | 月度滚动 |
| 2029-Q4 | 18.02 | 0.00 | 2.44 | 4.93 | 15.53 | 下一年度 burn 覆盖 24.2 个月 |
| 2030 全年 | 15.53 | 0.00 | 21.75 | 29.46 | 7.82 | 覆盖 12.2 个月 |
| 2031 全年 | 7.82 | 0.00 | 41.25 | 40.79 | 8.28 | 现金流转正 |

**术语表。** 模型×harness：模型与运行框架的条件交互组合，结果不能由单一模型分推断。能力护照：模型、harness、协议、环境、评测、合规与生命周期的机器可读记录。一致性测试：验证协议与行为声明的最小测试集。钉选评测：禁用回退、自动路由与共享缓存，记录实际模型与 harness 指纹的评测模式。pass^k：同一任务重复 k 次全部成功的概率，用于可靠性。组合评测矩阵：模型、harness、任务、工具、环境与预算的多维实验。路由快照：一次可回放的路由策略、模型列表、评测结果与策略包版本。数据飞轮：在授权与隐私保护下把生产 trace 转为评测集并改进路由与门禁的闭环。主权部署：数据、密钥、更新与支持访问均在客户或指定区域控制之下的部署形态。SBOM 与 ML-BOM：软件物料清单与机器学习物料清单。OSCAL：机器可读的安全控制、评估与合规数据格式。RAID：风险、假设、问题与依赖登记。LTV 与 CAC：客户生命周期价值与获客成本，按本文公式定义。BYOK：客户自行与模型提供商签约并结算，AIHub 不转售 API。readiness 与 authorization：前者是准备状态，后者是主管机构授权，二者不互换。所有前瞻性数字为规划假设，不构成投资、法律或采购建议。
