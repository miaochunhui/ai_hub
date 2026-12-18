---
title: AIHub 详细：开源、合规与附录 · 表 21：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）（续）
lead: 表 21：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）（续）
description: 表 21：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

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
