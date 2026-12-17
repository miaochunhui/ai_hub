---
title: AIHub 详细：开源、合规与附录
lead: 开源战略、许可、合规、安全、供应链、数据主权、来源与术语。
description: 开源战略、许可、合规、安全、供应链、数据主权、来源与术语。
asof: 2026-12-17
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 10 开源战略、许可、治理与知识产权

### 10.1 开源边界、入站许可与模型权利

AIHub 采用“可信开源核心加独立商业模块”的结构。核心协议、能力护照 schema、适配器 SDK、评测运行器、基础网关控制、沙箱策略接口与 OTel 导出采用 Apache-2.0；已发布版本保持 Apache-2.0，不改为源码可用许可，不撤回安全补丁。企业身份、SCIM、审计长期保留、策略包、合规证据包、主权离线包、HA 集群管理与托管运维属于商业模块，采用单独商业许可；商业模块从接口规范独立实现并保留 clean-room 记录，不复制社区或第三方受限代码。文档与示例采用 CC BY 4.0，代码示例采用 Apache-2.0 [来源](https://creativecommons.org/licenses/by/4.0/)；规范文本鼓励实现与互操作，但名称与徽章不代表法定认证。

**入站许可政策。** MIT、BSD-2、BSD-3、Apache-2.0、ISC、CC0 允许进入核心；Apache-2.0 同时作为自研出站首选，包含明示专利授权且不授予商标 [来源](https://opensource.org/license/apache-2-0)。MPL-2.0 默认允许作为独立进程或动态链接使用；修改的 MPL 文件须保留并公开修改文件、履行文件级 copyleft，并由 CI 检查；静态组合、嵌入或修改后分发须法务评审。LGPL、GPL、AGPL、EPL 逐案法务审查；不得把独立进程、动态链接或网络隔离当作自动免责，GPL 衍生作品与 AGPL 网络源码义务取决于具体链接、修改与分发方式 [来源](https://opensource.org/license/agpl-v3)。LGPL 例外（含 OpenSCAP 等）必须有 owner、到期日、动态链接与可替换方案、源码与 NOTICE 义务和回滚路径。BUSL-1.1、SSPL、Elastic License 2.0、Commons Clause 与 FSL 等按源码可用处理，默认禁止进入可再分发核心 [来源](https://spdx.org/licenses/BUSL-1.1.html)[来源](https://www.mongodb.com/legal/licensing/server-side-public-license)[来源](https://www.elastic.co/licensing/elastic-license)。DCO 签署但无 CLA 意味着不能单方重新许可贡献；若未来引入 CLA，需要法务批准并取得贡献者同意，商业模块保持 clean-room 隔离。

**CI 与目录门禁。** 许可扫描按文件级 allow 与 deny 策略在 CI 阻断，SBOM 保留 SPDX 与 CycloneDX 两种格式和 NOTICE；禁止把 LiteLLM enterprise/、Langfuse ee/ 与 web/src/ee、Arize Phoenix ELv2、Dify 附加条款、n8n SUL、Flowise 企业目录、Browserless SSPL、CloudCLI AGPL、Crush FSL 等目录或无许可来源的代码打包进发行物。依赖升级扫描 LICENSE、NOTICE、依赖树、模型卡、数据集卡与容器层；例外须有 owner、理由、隔离方式、到期日与复审。许可识别不是法律结论，发布前由开源办公室与外部律师评审。

**模型与数据许可门。** 每个模型 revision 必须形成代码、权重、数据、API 服务条款与 AUP 五份证据和权利结论；默认只读链接上游元数据，不在 AIHub 存储或镜像权重，除非许可明确允许托管与再分发并记录归属、NOTICE 与用途限制。模型上架、微调、量化转换、离线包、镜像、OEM 与白标分别审批；AUP 与归属要求必须通过 API 条款、下载页与模型卡向客户传递并可执行下架。旧版 Gemma 受 Terms 与禁止用途政策约束，Gemma 4 已改为 Apache-2.0，需按 checkpoint 区分 [来源](https://gemma.ai/resources/terms.md)[来源](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)；Llama 4 为自定义社区许可并含月活阈值与归属要求 [来源](https://dev.meta.ai/llama/llama4/license)；Mistral MNPL 为非商业许可，默认阻断商业托管与再分发 [来源](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/)；MiniCPM 历史权重存在社区许可与登记要求，逐版本核验 [来源](https://openbmb.cn/docs/models/minicpm-v/)；Qwen 权重按模型卡 Apache-2.0，但仓库与模型卡字段需双源核对 [来源](https://github.com/QwenLM/Qwen3.8)；GLM 代码与权重许可分离，按模型卡处理 [来源](https://modelscope.cn/api/v1/models/ZhipuAI/GLM-5)；DeepSeek 从官方来源与模型卡核验，阻断仿冒仓库投毒 [来源](https://api-docs.deepseek.com/news/news250325/)。数据集、基准题目和镜像的许可与门控条款单独归档；ODbL、OpenRAIL、非商业研究许可等逐案评审；不得把训练数据许可当作输出或权重许可，也不得把开放权重称为 OSI 开源。

### 表 21：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）

| 领域 | 政策与承诺 | 覆盖资产 | 证据与工具 | 决策主体 |
| --- | --- | --- | --- | --- |
| 开源核心 | Apache-2.0，发布版本不撤回首度许可；安全补丁持续开放 | 协议、schema、SDK、适配器、评测运行器、基础网关与沙箱接口 | LICENSE、NOTICE、来源记录、发布签名 | 董事会与 TSC |
| 商业模块 | 独立目录与许可证，clean-room 隔离；不复制受限代码或社区贡献 | SSO、SCIM、审计保留、合规包、主权包、HA 与托管运维 | 商业许可文本、来源扫描、功能边界清单 | 产品与法务 |
| 文档与示例 | AIHub 自有文档 CC BY 4.0；第三方规范文本保留原许可与归属声明，不统一改标；代码示例 Apache-2.0 | 文档、教程、示例代码 | 许可标注、归属与 NOTICE | 开源办公室 |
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

AIHub 不把合规当营销标签，而把要求转为可执行策略与可审计证据。原则包括：按目标市场逐条判定角色与责任；多租户产品不放受控数据；认证与授权结论以主管机构、审计机构或测评机构为准；产品只提供证据自动化；出口管制、制裁、模型许可、数据保护、AI 法规与行业法规分别建模；readiness、preparation、assessment、authorization 与 certification 分开记录；例外有 owner、到期日与补偿控制；合规变更进入版本化规则库与发布门。治理角色包括 CEO 最终负责、CTO 技术与数据路径、CISO 与法务负责安全、隐私、出口与合同，设数据保护官、出口合规官、开源办公室、验证与声明审批人以及事件响应负责人；外部律师按美国、欧盟与中国法域分别出具意见。完整法域矩阵见表 35。

### 11.2 分阶段认证、评估与授权

**2027 年。** 建立合规基础：完成 SOC 2 Type I 审计与 ISO 27001 差距整改，安全政策、第三方渗透测试、漏洞披露、SBOM 与签名；完成 DPA、DPIA、子处理者清单、SCC 与 DPF 适用性和传输影响评估，指定欧盟与英国代表（如适用），医疗场景完成 BAA 与安全规则评估（如适用）。在 2027 年任何相关销售前建立出口合规计划：软件、加密与模型分类，ECCN 与公开可得例外分析，deemed export 人员矩阵，OFAC、BIS、欧盟与英国制裁及被拒方筛查，ITAR 适用性、DDTC 注册、TCP、US-person 访问与 FCL/classified 排除决定。中国区在服务上线前完成角色判定、ICP 与增值电信和 EDI 判定、生成式 AI 安全评估与算法备案路径、显式与隐式内容标识、PIPL 与数据出境路径、商用密码产品检测认证与进出口判定、等保差距与密评方案；等保与密评不替代其他义务。欧盟按服务线完成 AI Act 角色矩阵（GPAI provider 与 distributor、AI 系统 provider 与 deployer），设计 Article 50 透明度（交互告知、合成内容机器可读标识、深度伪造标识），确定版权政策与训练内容摘要的来源与分工；付费托管属于 monetisation，不依赖开源豁免 [来源](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source)。美国联邦只做 FedRAMP 20x readiness 与 OSCAL 证据原型，不宣称 readiness 等于 authorization；20x Class A 的官方估计前提是已有 SOC 2 Type II [来源](https://demo.fedramp.gov/20x/)。

**2028 年。** 取得 SOC 2 Type II 与 ISO/IEC 27001，启动 ISO/IEC 42001 管理体系 [来源](https://www.iso.org/standard/42001)，完成年度第三方渗透测试。中国区若适用，完成安全评估、算法备案、内容标识上线与接口标识，完成 PIPL 保护影响评估与数据出境安全评估、标准合同或认证路径，完成商用密码产品检测认证与进出口许可，完成等保三级测评与密评运行前评估；不能以通过测评替代上述义务。美国联邦在 SOC 2 Type II 后按服务边界选择 FedRAMP 20x Class 与评估安排，官方估计 Class B 3 至 6 个月约 10 万美元、Class C 6 至 12 个月约 20 万美元，不含工程改造与持续监控 [来源](https://demo.fedramp.gov/20x/)；Rev5 新申请已于 2027-06-11 停止 [来源](https://www.fedramp.gov/notices/0020/)，self-hosted 与 hybrid 20x 规则仍在 Phase 4 开发；CMMC Level 2 自评按合同需要准备；DoD IL 与 ATO 独立推进。Article 50 自 2026-08-02 已适用；若在生效后向 EU 投放相关 AI 系统或服务，须在投放前符合并持续留证，已在适用范围的服务立即符合；高风险 Annex III 时间点为 2027-12-02、Annex I 为 2028-08-02 [来源](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)，GPAI provider 义务、版权政策与训练内容摘要按角色准备 [来源](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)。

**2029 年。** 在适用且完成证据后取得 FedRAMP 20x 目标 Class 授权（授权书为准，不预设 Class）；CMMC Level 2 在合同中要求时完成 C3PAO 评估准备，CMMC 规则 89 FR 83092 与 DFARS 90 FR 43560 已生效并分阶段进入合同 [来源](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)[来源](https://www.govinfo.gov/content/pkg/FR-2025-09-10/html/2025-17359.htm)；DoD IL 与 ATO 按 RMF 与连接审批推进，不能用 FedRAMP 证明替代 [来源](https://dodcio.defense.gov/Portals/0/Documents/Library/CloudSecurityPlaybookVol1.pdf)。中国区完成等保与密评年度评估、涉密伙伴交付流程、信创适配年度复核；欧盟完成高风险用途适用性复核、透明度监控与数据保护审计。ISO/IEC 42001 如取得认证由认证机构出具；ISO/IEC 27701 先做可行性评估，如后续取得则纳入年度审核。

**2030 至 2031 年。** 维持认证、授权与持续监控，扩展区域认证与行业资质；FedRAMP 20x 年度规则更新、CMMC 年度 affirm、等保与密评年度评估、ISO 42001 与 ISO 27701（如取得）审核；执行出口管制与制裁年度审计、ITAR 注册与 TCP 维护（如适用）、数据保护年度审计。认证范围决定销售范围：主权离线版、托管 SaaS 与 OEM 分别建立边界与证据，不把某个版本的授权套用到另一个版本。

### 表 22：合规、认证、评估与授权分阶段路线（口径：规划目标，非现有认证；日期、费用与结果以主管机构和审计机构为准；readiness 不等于 authorization）

| 年度 | 商业与企业认证 | 美国联邦与国防 | 中国合规与信创 | 欧盟与其他 | 关键证据 | 责任角色 |
| --- | --- | --- | --- | --- | --- | --- |
| 2027 | SOC 2 Type I 审计完成并取得报告、安全政策、渗透测试、SBOM 与签名；DPA、DPIA、SCC 与 DPF、EU 与 UK 代表；消费者条款 | FedRAMP 20x readiness 与 OSCAL 原型；出口合规计划与分类、deemed export、制裁筛查、ITAR 适用性与 FCL 决定 | 角色与 ICP、增值电信、EDI 判定；安全评估与算法备案路径；内容标识；PIPL、个人信息影响评估与数据出境；商用密码检测认证与进出口判定；等保差距与密评方案 | AI Act 角色矩阵；Article 50 适用判定（如已适用立即符合）；版权政策与训练摘要来源；DPIA | SOC 2 报告、SBOM、出口与隐私评审记录、表 35 矩阵 | CISO、法务、DPO、出口合规官 |
| 2028 | SOC 2 Type II、ISO 27001；ISO 42001 启动；年度渗透；BAA 与传输机制维护 | SOC 2 Type II 后按 FedRAMP 20x Class 准备与评估；CMMC Level 2 自评；DoD IL 与 ATO 独立；出口年度审计 | 适用时完成安全评估、算法备案、内容标识、PIPL 影响评估与数据出境路径、商用密码检测认证与进出口、等保三级测评与密评运行前评估；等保与密评不替代其他义务 | Article 50 持续符合与留证；Annex III 2027-12-02 与 Annex I 2028-08-02 就绪；GPAI 文档、版权政策与训练摘要；Digital Omnibus 时间线跟踪 | 审计报告、测评报告、备案与标识记录、GPAI 文档、出口审计 | 合规负责人与 CISO |
| 2029 | ISO 42001 认证（由认证机构）、ISO 27701 可行性、年度审计 | FedRAMP 20x 适用 Class 授权书；CMMC C3PAO 如合同要求；DoD IL 与 ATO 项目；不把 readiness 当授权 | 等保与密评年度；涉密由持证伙伴；信创适配复核；商用密码进出口审计 | 高风险系统符合性、注册与透明度监控（如适用）；数据保护审计 | 授权书、3PAO 与 C3PAO 报告、密评报告、法域矩阵 | 合规负责人与公共部门负责人 |
| 2030 | 区域与行业认证扩展、审计自动化 | FedRAMP 持续监控、CMMC 年度 affirm、IL 与 ATO 项目交付 | 等保与密评持续、信创版本年度验证 | 欧盟与海湾本地义务按项目；区域法律评估 | 持续监控报告、年度评估、区域审计 | CISO |
| 2031 | 认证与授权维护 | 目标 Class 维护、规则升级、供应链审查 | 年度评估与供应链审查 | 区域法规更新与审计 | 证据库年度审计、客户可导出报告 | CISO 与法务 |

### 11.3 数据主权与部署矩阵

数据主权不仅是存储地点，还包括密钥控制、支持访问、日志、备份、子处理者、更新来源与认证覆盖。AIHub 为不同部署形态定义一致的控制 API 与证据格式，但分别证明数据路径。客户选择共享 SaaS 时，数据按区域存储并加密，AIHub 支持访问审批与审计；选择 BYOC 时，控制面可托管而数据面在客户账户，密钥由客户 KMS 控制；选择本地或气隙时，所有更新离线签名，遥测默认关闭或仅本地。公共部门与受控环境不混合租户数据，受控数据只进入授权环境。表 23 中的等保、密评与 FedRAMP 项是测评或评估证据，不是自动认证或授权。

### 表 23：数据主权、部署形态与控制矩阵（口径：产品规划，2026-12-04 设定；区域可用性以实际数据中心、评估与授权结果为准）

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

## 16 附录：方法、来源与术语

### 16.1 调研方法与口径

本计划以 2026-12-04 的公开资料与 16 个专项主题调研为基线；第 4、7 章于 2026-12-05 按公开竞品、协议与产品核验资料集成更新，涉及四家控制面产品、Agent Skills、MCP 2026-07-28 与相邻 SOTA，所有新增事实带日期与 A/B/C/N 等级。

**方法口径。** 方法遵循四条规则：优先官方文档、公告、许可证原文与可复现论文；每个市场、融资、价格与竞品数字给出来源、日期与口径；不把厂商自述、搜索摘要或第三方报告当审计事实，无法核验项明确标注；toM 只使用公开合法商业与合规资料，不引用或推断涉密、战术或非公开采购信息。GitHub API/raw 受限时保留未核验标记，公开原文以固定提交/tag 或官方页面为证据；价格、版本、许可与 API 变化触发复核，采购前重取；估值、收入、融资来自媒体者注明二手。

**主要未核验项（一）。** 开源项目精确 GitHub 指标与部分许可字段仍为近似或未核验，需 API 配额恢复后复核；本轮部分 raw/API 请求受限，未关闭项保留在正文与表 34。Terminal-Bench 4.1 题量约 66 题仅来自第三方快照；GAIA、SWE-Lancer、MLE-bench 等数据许可与版本存在未核验项。表 2 市场报告为单一机构或销售页摘要，未经独立审计；相邻市场规模估计不当作预算或 SAM。

**主要未核验项（二）。** FedRAMP 20x 时长与费用是项目估计，DoD IL 与 ATO 无统一公开费率；CMMC 适用由合同与规则决定；认证、评估与授权状态以主管机构为准。部分厂商价格无公开统一标价或页面受限，动态价格以合同与页面当日为准；Multica 的 packages/ee、Go 运行时与 bridge 成熟度、Paperclip tag/main 差异、Orca Terms 适用性等持续按 N 记录。公司收入、ARR、估值与并购状态多来自媒体或厂商自述，未审计，交易完成以官方公告为准。

**主要未核验项（三）。** 欧盟、英国、海湾、日韩本地认证与法律、中国信创目录与测评结果需本地核验。所有财务、客户数、价格与认证/授权时间均为规划假设，不是承诺或预测；表 18 定价尚未经 WTP 验证。provider 转售、白标与统一账单授权尚未取得，欧盟与美国、中国评估尚未完成；本计划未声称已有原型、客户生产实测或第三方审计的产品性能，也未取得 provider 转售或白标授权。四家控制面产品未安装实测，第 4.8 节调度为设计 N，未实施未测量；效果与财务均为待验证假设。本计划不是法律意见，实施前须持证律师与主管机构确认。

### 表 34：主要公开来源（口径：访问或发布日期截至 2026-12-05；未另行标注的存量条目沿用 2026-12-04；公开可访问来源清单，固定提交/tag 优先）

| 主题 | 来源 | 用途 | 日期与口径 |
| --- | --- | --- | --- |
| 市场 | [MarketsandMarkets AI Agents 市场页](https://www.marketsandmarkets.com/Market-Reports/ai-agents-market-15761548.html) | AI agents 市场 2025 至 2030 年估计 | 第三方报告页，非 AIHub TAM 唯一依据 |
| 可观测市场 | [Research and Markets AI Observability](https://www.researchandmarkets.com/reports/6288408/ai-observability-market-global-forecast) | 表 2 TAM 代理锚点 | 2026 年摘要口径，单一来源 |
| 企业采用 | [IDC CIO Playbook 2025 摘要](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html) | 采用率、预算、部署偏好 | Lenovo 委托 IDC 调查 n=2,920；非独立审计 |
| AI 项目失败 | [Gartner GenAI 项目失败分析](https://www.gartner.com/en/articles/genai-project-failure) | POC 淘汰与治理缺口 | 厂商报告摘要，非独立审计 |
| 协议 | [MCP 2026-07-28 规范博客](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | MCP 无状态、授权、扩展 | 官方规范公告 |
| 协议 | [A2A v1.0 Builder Guide](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) | A2A 治理与对象 | 基金会官方博客 |
| 协议 | [Zed ACP Registry](https://zed.dev/blog/acp-registry) | ACP 分发与采用 | 官方博客 2026-01-28 |
| 协议 | [AG-UI 1.0 规范](https://docs.ag-ui.com/spec/1.0/index.md) | 前端事件流 | 官方规范 |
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
| 并购（宣布） | [Promptfoo 将被 OpenAI 收购（交割待惯常条件）](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) | 评测工具拟并购；未见交割完成公告 | 官方博客 2026-03-09，访问 2026-12-05 |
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
| 控制面竞品 | [Orca 文档](https://orca.dev/docs) · [CLI Artifacts](https://orca.dev/docs/cli/reference#artifacts) · [retention](https://orca.dev/docs/bots/security#where-a-bot-runs-and-where-its-data-stays) · [LICENSE v1.4.290](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE) | 产品机制、Artifacts/留存边界与许可原文 | 2026-12-05；官方文档/固定 tag，A/B |
| 控制面竞品 | [T3 Code 文档](https://t3.codes/docs/) · [thread migration](https://t3.codes/docs/thread-migration.md) · [Terms](https://t3.codes/terms-of-service) · [LICENSE 固定提交](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/LICENSE) | 事件溯源、权限、handoff、迁移与许可/商标文件 | 2026-12-05；官方文档/固定提交，A/B |
| 控制面竞品 | [Multica 文档](https://www.multica.ai/docs/) · [LICENSE 固定提交](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE) | issue/run、通知、运行时与许可原文 | 2026-12-05；官方文档/固定提交，A/B |
| 控制面竞品 | [Paperclip 文档](https://docs.paperclip.ing/) · [README 固定提交](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) · [Terms](https://paperclip.ing/terms/) · [LICENSE 固定提交](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE) | 组织、审批、预算、连接器、条款与许可原文 | 2026-12-05；官方文档/固定提交，A/B |
| 基准 | [编码 harness 独占成功研究](https://arxiv.org/abs/2611.38385) | 同一模型在不同 harness 下的独占成功与差异 | 2026；arXiv 论文摘要，B |
| 许可 | [Promptfoo LICENSE（0.127.0）](https://github.com/promptfoo/promptfoo/blob/0.127.0/LICENSE) | 表 15 Promptfoo MIT 许可断言 | 2026-12-05；官方固定 tag，MIT，A |
| 协议规范 | [MCP 2026-07-28 规范](https://modelcontextprotocol.io/specification/2026-07-28/) | 无状态 HTTP、发现、MRTR、缓存、Tasks 与授权 profile | 2026-07-28 正式版；官方规范 A |
| 技能规范 | [Agent Skills 规范](https://agentskills.io/specification) · [治理](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/GOVERNANCE.md) · [LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/LICENSE) · [docs LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/docs/LICENSE) | 目录、字段、渐进披露、许可与治理 | 2026-12-05；规范无版本号、main 未钉 tag，A 仅限所读快照 |
| 工具安全 | [ShieldMCP ACL 工具安全演示](https://aclanthology.org/2026.emnlp-demos.20/) | 工具元数据投毒、响应注入与运行时校验 | 2026；论文摘要/第三方，B 级仅作风险参考 |

### 16.2 法域、角色、义务与证据矩阵

### 表 35：法域×角色×义务×证据矩阵（口径：AIHub 合规工作底稿，2026-12-04；非法律意见，须持证律师确认）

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

### 表 36：基准情景季度现金与流动性（口径：百万美元；收入、直接成本、运营费用与资本开支按年内线性简化，融资按季度初到账；月度模型滚动，季度汇总；逐格四舍五入，个别季度现金与相邻项相减有 ±0.01 差异）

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

**术语表。** 模型×harness：模型与运行框架的条件交互组合，结果不能由单一模型分推断。能力护照：模型、harness、协议、环境、评测、合规与生命周期的机器可读记录。一致性测试：验证协议与行为声明的最小测试集。钉选评测：禁用回退、自动路由与共享缓存，记录实际模型与 harness 指纹的评测模式。pass^k：同一任务重复 k 次全部成功的概率，用于可靠性。组合评测矩阵：模型、harness、任务、工具、环境与预算的多维实验。路由快照：一次可回放的路由策略、模型列表、评测结果与策略包版本。数据飞轮：在授权与隐私保护下把生产 trace 转为评测集并改进路由与门禁的闭环。主权部署：数据、密钥、更新与支持访问均在客户或指定区域控制之下的部署形态。SBOM 与 ML-BOM：软件物料清单与机器学习物料清单。OSCAL：机器可读的安全控制、评估与合规数据格式。RAID：风险、假设、问题与依赖登记。 补充术语：端点指可调度的一组模型/harness/协议/区域/运行时/授权组合；HEFT 是异构最早完成时间列表调度启发式；CP-SAT（约束规划）与 MILP（混合整数线性规划）；hedging（延迟对冲：预算与幂等护栏下冗余发起并取先成功结果）；详见第 4.8 节。

**术语表（续）。** LTV 与 CAC：客户生命周期价值与获客成本，按本文公式定义。BYOK：客户自行与模型提供商签约并结算，AIHub 不转售 API。readiness 与 authorization：前者是准备状态，后者是主管机构授权，二者不互换。MCP、A2A、ACP、AG-UI 分别指工具接入、智能体间、编辑器-agent、agent-UI 四类协议；MRTR、PRM、PKCE、CIMD、DCR 见第 4.3 节。fencing token 与 outbox 见第 4.1 节。

**术语表（续）。** 端点指可调度的一组模型快照、harness、协议、区域、运行时与授权范围；makespan 指从首个子任务启动到最终集成交付的端到端时长；HEFT 是异构最早完成时间的列表调度启发式；CP-SAT / MILP 是约束规划 / 混合整数线性规划求解器；hedging 是在预算与幂等护栏下向多个端点冗余发起同一子任务并取先成功结果；worktree 是同一仓库独立 Git 工作树，不是安全沙箱。

所有前瞻性数字为规划假设，不构成投资、法律或采购建议。
