---
title: AIHub 详细：竞品分析 · 竞品格局
lead: 七层竞争格局（7.1）与表 15 竞品明细（按类别分页）。
description: 七层竞争格局与表 15 竞品明细。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [竞品分析](../index.html)

[返回竞品分析](index.html)

## 7 竞品格局、差异化定位与护城河

**本章结论。** AIHub 不替换 Orca、T3 Code、Multica、Paperclip 等控制面产品，而把它们作为工作区、任务、审批与运行入口的上游，用 adapter 将任务、身份、审批与预算事件归一为跨模型×harness 的能力证据与治理执行；产品侧 IDE、issue 看板与公司管理 UI 只做集成或伙伴连接（设计 N）。AIHub 的机会不是做更大的 agent 外壳，而是跨层的中立评测、强制执行、身份资源账本、上下文/技能契约与可导出证据。

**证据与引用口径。** 产品快照截至 2026-12-05（Asia/Shanghai）；表 15 存量价格锚沿用 2026-12-04 公开页面抓取，四控制面产品采用 2026-12-05 资料。A=官方规范、原始代码或固定提交、官方 API/release/LICENSE 原文等可直接复核；B=官方文档、博客或厂商自述，AIHub 未独立复现；C=可靠二手；N=未核验、推断或“本轮公开资料未发现”。四产品均未安装实测，无独立 benchmark；“未发现”只表示证据缺席，不等于能力不存在；无公开价格数字时不推断价格。部分 GitHub API/raw 请求遇到速率限制或超时，精确 star/发布时间、Multica 运行时与 packages/ee 边界、Paperclip tag 与 main 差异继续标 N。许可与商标摘要不是法律意见，具体以官方原文和专业意见为准；本页仅摘要与评论公开 https 资料，引用不代表背书、认证或合作，第三方名称、商标、文档、代码、权重、数据集与条款归各自权利人，不含第三方源码/权重/数据集或客户数据，链接为访问日快照。

### 7.1 竞争分层

AIHub 的竞争不是单一赛道，而是七个相邻层的组合：模型与平台巨头把 agent 运行与治理内建到云和套件；观测评测厂商向运行时延伸；模型网关把路由、预算与密钥商品化；低代码平台占据业务用户入口；沙箱与持久执行厂商提供底层能力；编码 harness 厂商直接掌握开发者工作流；控制面与协作产品把工作空间、任务、身份、审批和预算做成独立产品。前六层是 AIHub 现有的相邻竞争者与采用组件；第七层是本次补充深拆的 Orca、T3 Code、Multica、Paperclip。AIHub 的机会不在任何单层内部正面替换，而在跨层的中立控制面：把模型、harness、工具、沙箱、预算与证据统一起来，并允许每一层被替换。

第七层内部也不是同一类产品：Orca 是本地优先的 agent 开发环境与远程/移动控制面；T3 Code 是编码智能体的控制面而不是 harness；Multica 是人和 agent 共用的 issue/run 协作工作区；Paperclip 是公司级的组织、任务、预算与审批控制面（B，官方文档；A/B，许可证与源码元数据）。四家共同驱动 Claude Code、Codex、OpenCode、ACP agent 等已有执行供给，自身主要解决工作空间、状态、身份、协作、权限与人类可见性（B，官方文档；A/B，公开源码片段）。因此 AIHub 不做一个更大的 agent 外壳：产品侧 IDE、issue 看板与公司管理 UI 只做集成或伙伴连接，AIHub 专注跨模型×harness 的中立证据与治理控制面。

## 表 15 分页

表 15 共 31 行，按类别拆为 5 个≤2 页 A4 的子页；每页均保留完整表格列与来源链接，口径见本页及各页表注：

- [1/5 直接平台与企业软件](./platforms/index.html)：Microsoft、Google、AWS、Salesforce、ServiceNow、Palantir。
- [2/5 直接生态与潜在平台](./ecosystem/index.html)：Glean、Writer、Sierra、LangChain、Scale AI；Hugging Face/ModelScope、云/SI/安全厂商、中国模型与云平台。
- [3/5 间接数据面与观测](./data/index.html)：LiteLLM、Portkey/Prisma AIRS、OpenRouter、Dify/Flowise、Langfuse/ClickHouse、Braintrust、Promptfoo、Arize Phoenix。
- [4/5 间接执行与治理](./execution/index.html)：E2B/OpenSandbox/Cloudflare、Temporal/Argo/Kueue、OpenHands/OpenCode/Cline/Goose/Qwen Code、Claude Code/Codex CLI/Gemini CLI/GitHub Copilot、企业自建与开源拼装。
- [5/5 相邻控制面](./adjacent/index.html)：Orca、T3 Code、Multica、Paperclip，以及表 15 价格口径。
