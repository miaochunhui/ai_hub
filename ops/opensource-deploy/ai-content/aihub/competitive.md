---
title: AIHub 详细：竞品分析
lead: 按知名度与效果综合排序的 Top 10 竞品，每项附简要分析与 AIHub 关系；其余竞品和详细子页折叠展示。
description: 竞品分析：Top 10 竞品排序与简要分析，其余竞品及详细子页折叠展开。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html)

**排名口径。** 综合公开知名度与效果（优先本页实测；未测按公开能力/采用证据）的编辑判断，非统一 benchmark 或付费榜单；产品事实截至 2026-12-05，OpenWorker 实测 2026-12-18，benchmark 为 [测评结果](../results/index.html) 10m/30m × k=3（2026-12-19）。

| # | 竞品（类别） | 知名度、效果与 AIHub 关系 |
| ---: | --- | --- |
| 1 | **Microsoft Copilot Studio + Foundry**（企业 agent 平台） | 知名度极高；企业分发/身份/治理强，未测；云绑定、跨 harness 证据有限；AIHub 中立治理集成。 |
| 2 | **Google Gemini Enterprise / ADK / Antigravity**（平台+编码 harness） | 知名度极高；Antigravity 30m 64/63/64 Q5、均值 183.7s；云绑定；AIHub 适配与可替换评测。 |
| 3 | **Claude Code**（编码 harness） | 编码 agent 第一梯队；30m 唯一 3/3 次 64/64 Q5、均值 181.5s；模型/订阅绑定；首选适配/审计。 |
| 4 | **OpenAI Codex CLI**（编码 harness） | 知名度高；30m 64/64/61 Q5、均值 732.6s 最慢；质量高时延高；对冲与时延对照。 |
| 5 | **GitHub Copilot**（IDE/编码 agent） | 分发极高，未测；模型+订阅+云闭环、锁定强；生态入口/适配。 |
| 6 | **OpenHands**（开源编码 agent/平台） | 开源知名度高，未测；Teams 500 美元/月含 10 席；权限边界不一；适配/执行引擎。 |
| 7 | **OpenWorker**（Andrew Ng；Agent Teams/Harness SDK） | 近期知名度高；30m 64/62/61 Q5、均值 307.7s 第 5；Agent Teams 4/4 慢 10–13×；MIT、应用层权限、缺跨 harness 证据；上游集成。 |
| 8 | **Dify（含 Flowise）**（低代码平台） | 社区/企业知名度高，未测；快搭、生态强；多租户许可限制/平台锁定；集成导入导出。 |
| 9 | **LiteLLM**（开源模型网关） | 开发者部署广，未测；缺 harness 语义与评测治理；数据面采用/上层治理竞争。 |
| 10 | **Orca**（本地 agent 开发环境/控制面） | 控制面深拆产品，未测；身份/provenance、worktree；默认 Full access、非 OS 沙箱；上游适配，不复制 IDE。 |

::: details 其余竞品与详细子页（展开继续看）
- **其余主要竞品：** T3 Code、Multica、Paperclip（控制面深拆）；Temporal、Argo、Kueue（持久执行/调度）；E2B、OpenSandbox、Cloudflare Sandbox；OpenRouter、Portkey/Palo Alto Prisma AIRS；Langfuse/ClickHouse、Braintrust、Promptfoo、Arize Phoenix；OpenCode、Cline、Goose、Qwen Code；Salesforce、ServiceNow、Palantir、AWS、Glean、Writer、Sierra、LangChain、Scale AI、Hugging Face/ModelScope 等（31 行明细见表 15 分页）。
- **竞品格局：** [竞品格局（7.1 + 表 15）](./landscape/index.html)：七层竞争格局与 31 行竞品明细。
- **控制面深拆：** [四个控制面产品深拆（7.2）](./control-planes/index.html)、[机制差异与能力矩阵（7.3 + 表 16）](./control-planes/mechanisms/index.html)、[许可、价格与成熟度（7.4 + 表 17）](./control-planes/license/index.html)、[与 AIHub 的关系（7.5）](./control-planes/integration/index.html)、[差异化定位（7.6）](./control-planes/positioning/index.html)、[护城河、证据与竞争边界（7.7）](./control-planes/moat/index.html)。
- **OpenWorker 实测：** [OpenWorker 实测（第 18 章 + 表 38）](./openworker/index.html)：Agent Teams、真实 Claude Code → Codex、Harness SDK、Skill 安装器与限制。
:::

**边界。** 产品事实快照截至 2026-12-05；A/B/C/N 证据口径与来源见各子页；四个控制面产品未安装实测；OpenWorker 为本机 CLI 与 ModelHub `deepseek-flash` 代理验证，不是安全审计或性能 benchmark。
