---
title: AIHub 详细：战略与市场 · 3.2 条件交互模型与能力护照（续）
lead: 3.2 条件交互模型与能力护照（续）
description: 3.2 条件交互模型与能力护照（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**评测方法分三层。** 第一层是硬约束一致性测试，验证协议入口、工具调用、流式输出、错误码、权限审批、取消与恢复；第二层是私有任务基准，按业务任务族评测成功率、成本、尾延迟、人工接管率与安全事件；第三层是生产影子流量与在线实验，使用历史 trace 重放或小流量对照，验证离线结论。实验设计采用分层抽样、成对比较与自适应分配，优先估计组合差异而不是追逐单一总分；每个报告包含样本量、置信区间、失败分类、模型与 harness 指纹、环境镜像 digest、随机种子与成本。LLM-as-judge 只作为可校准的信号，必须保留 judge 模型版本、提示模板、分数分布与人工抽检样本。

## 6 客户与场景：toG、toM、toB、toC

### 6.1 客群划分逻辑

AIHub 按采购主体、合规边界与部署形态划分客群，而不是按公司规模划分。toG 是政府与公共部门，核心变量是预算周期、采购载体、等级保护与认证；toM 是军方、国防机构与国防工业链，仅进行公开合法的商业与合规分析，核心变量是安全审查、出口管制、供应链与授权环境；toB 是企业与受监管行业，核心变量是 POC 到生产的转化、数据治理、单位成本与既有平台集成；toC 是开发者与个人，核心变量是开源体验、免费额度与自助转化。四类客群共享同一控制面与能力护照，但包装、合同、部署与证据包不同。

需求侧共同信号：IDC 对 2,920 名 CIO 的调查显示仅 5% 组织实现全企业 AI 采用、46% 处于早期或试点阶段、2025 年 AI 预算约为上年的 2.8 倍并接近 IT 预算的 20%，63% 偏好本地或混合部署 [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html)。Gartner 预测至少 30% 生成式 AI 项目在 2025 年底前于 POC 后被放弃，并在 2026 年文章中提到 50% 的观察口径 [来源](https://www.gartner.com/en/articles/genai-project-failure)，另预测超过 40% 的 agentic AI 项目将在 2027 年底前被取消 [来源](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)。数字来自厂商报告与二手转述，但方向一致：需求不是问题，从试点到可审计生产才是问题。

### 表 13：四类客群对比（口径：公开政策与市场事实加 AIHub 规划判断；toM 仅限公开合法商业与合规分析）

| 维度 | toG 政府与公共部门 | toM 军方与国防工业链 | toB 企业与受监管行业 | toC 开发者与个人 |
| --- | --- | --- | --- | --- |
| 买方与预算 | 信息化部门、数据局、政务云运营方、事业单位；财政与专项预算，受政府采购法约束；中国 2024 年全国政府采购规模 33,750.43 亿元 [来源](https://www.cnfin.com/hg-lb/detail/20251113/4334021_1.html) | 国防机构、军种项目办公室、国防工业主承包商与集成商；公开预算与项目化合同，例如 CDAO 与 DIU 的公开合同载体 [来源](https://www.diu.mil/latest/defense-innovation-unit-naval-surface-warfare-center-sign-memo-to-accelerate) | CIO、CTO、安全、数据与业务部门；IT、数据、AI 与安全预算；样本中 AI 预算约为上年 2.8 倍、接近 IT 预算 20% [来源](https://www.insight.com/en_US/content-and-resources/brands/lenovo/idc-cio-playbook-2025-its-time-for-ai-nomics.html) | 个人开发者、开源贡献者、初创团队；个人或团队信用卡支付，价格敏感 |
