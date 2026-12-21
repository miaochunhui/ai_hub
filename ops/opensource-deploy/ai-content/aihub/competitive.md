---
title: AIHub 详细：竞品分析
lead: 两个专栏：《Harness》按知名度与效果综合排序 Top 10 竞品；《Skill》按 GitHub 热度与工程效率价值筛选 Top 10 skill 仓库；其余折叠展开。
description: 竞品分析：Harness 与 Skill 两个专栏，Top 10 排序分析与折叠明细。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../index.html)

## Harness

**口径。** 综合公开知名度与效果（优先本页实测；未测按公开能力/采用证据）的编辑判断，非统一 benchmark；产品事实截至 2026-12-05，OpenWorker 实测 2026-12-18，benchmark 为 [测评结果](../results/index.html) 10m/30m × k=3（2026-12-19）。

| # | 竞品（类别） | 知名度、效果与 AIHub 关系 |
| ---: | --- | --- |
| 1 | **Microsoft Copilot Studio + Foundry**（企业平台） | 知名度极高；分发/身份/治理强，未测；云绑定；AIHub 中立治理集成。 |
| 2 | **Google Gemini Enterprise / ADK / Antigravity**（平台+编码） | Antigravity 30m 64/63/64 Q5、183.7s；云绑定；适配/可替换评测。 |
| 3 | **Claude Code**（编码 harness） | 第一梯队；30m 唯一 3/3 次 64/64 Q5、181.5s；模型/订阅绑定；首选适配。 |
| 4 | **OpenAI Codex CLI**（编码 harness） | 30m 64/64/61 Q5、732.6s 最慢；质量高时延高；对冲对照。 |
| 5 | **GitHub Copilot**（IDE/编码） | 分发极高，未测；模型+订阅+云闭环、锁定强；生态入口/适配。 |
| 6 | **OpenHands**（开源编码平台） | 开源知名度高，未测；Teams 500 美元/月含 10 席；权限边界不一；适配/执行引擎。 |
| 7 | **OpenWorker**（Agent Teams/Harness SDK） | 30m 64/62/61 Q5、307.7s 第 5；Agent Teams 4/4 慢 10–13×；MIT；上游集成。 |
| 8 | **Dify（含 Flowise）**（低代码平台） | 社区/企业知名度高，未测；快搭、生态强；许可限制/平台锁定；集成导入导出。 |
| 9 | **LiteLLM**（开源模型网关） | 部署广，未测；缺 harness 语义与评测治理；数据面/上层治理竞争。 |
| 10 | **Orca**（本地 agent 控制面） | 控制面深拆；身份/provenance、worktree；默认 Full access、非 OS 沙箱；上游适配。 |

::: details Harness：其余竞品与详细子页（展开）
- **其余竞品：** T3 Code、Multica、Paperclip；Temporal、Argo、Kueue；E2B、OpenSandbox、Cloudflare Sandbox；OpenRouter、Portkey；Langfuse、Braintrust、Promptfoo、Arize Phoenix；OpenCode、Cline、Goose、Qwen Code；Salesforce、ServiceNow、Palantir、AWS、Glean、Writer、Sierra、LangChain、Scale AI 等（31 行见表 15）。
- **详细子页：** [竞品格局](./landscape/index.html)、[控制面深拆](./control-planes/index.html)、[机制矩阵](./control-planes/mechanisms/index.html)、[许可/价格](./control-planes/license/index.html)、[与 AIHub 关系](./control-planes/integration/index.html)、[定位](./control-planes/positioning/index.html)、[护城河](./control-planes/moat/index.html)、[OpenWorker 实测](./openworker/index.html)。
:::

## Skill

**系统化测试：** 详见 [Skills 系统化测试](./skill-tests/index.html)：静态评估 + DSH 12-run pilot（12/12 Q5，技能主要改变过程/成本）。

**口径。** GitHub 检索 `claude skills`、`agent skills`、`codex skills`、`awesome claude skills` 高星仓库，筛选直接提升编码/agent harness 效率者，按热度与覆盖编辑排序；未逐一实测。代码归档已提交 GitLab `mch/aihub-vendor:skills/`（commit `dd2c206`，18 个跟踪仓库全部镜像），清单见 `skills/skills-manifest.json`、`SKILLS.md`、`SKILLS.sha256`。

| # | Skill 仓库（规模） | 简要分析 / 对 harness 效率的价值 |
| ---: | --- | --- |
| 1 | **mattpocock/skills**（39 skills） | 工程评审、调试、领域建模、交接（ask-matt/code-review/handoff）；直接用于编码 agent 日常流程。 |
| 2 | **obra/superpowers**（15 skills） | 方法论框架：计划、TDD、系统调试、子代理/并行、worktree、评审；与 harness-of-harnesses 高度相关。 |
| 3 | **multica-ai/andrej-karpathy-skills**（1 skill） | 单文件 `karpathy-guidelines` 行为约束；轻量改善规划、验证与沟通习惯。 |
| 4 | **anthropics/skills**（20 skills） | 官方 Agent Skills 格式与示例：docx/pdf、mcp-builder、frontend-design、claude-api；规范与文档/MCP。 |
| 5 | **addyosmani/agent-skills**（26 skills） | 生产工程规范：上下文工程、代码评审、测试、调试、文档/ADRs、CI/CD。 |
| 6 | **ComposioHQ/awesome-claude-skills**（864 条目） | 大型聚合/应用自动化（CRM、SaaS 等）；适合发现与批量导入，需按质量/权限筛选。 |
| 7 | **wshobson/agents**（186 skills） | 全栈工程 plugins/agents/skills/commands：架构、API、安全、迁移、测试、文档。 |
| 8 | **hesreallyhim/awesome-claude-code**（资源索引） | 高星 awesome 目录：命令、工作流、skills、工具链接；适合发现入口。 |
| 9 | **VoltAgent/claude-code-skills**（1000+ 索引） | 大型 skills 导航集合（索引/链接为主，需上游二次获取）；适合选型。 |
| 10 | **travisvn/awesome-claude-skills**（资源索引） | 精选 awesome 列表；覆盖 skills/resources/工具，适合快速浏览生态。 |

::: details Skill：镜像路径、其余 skills 与未镜像项（展开）
- **已镜像（GitLab `skills/`）：** 18 个跟踪仓库均已镜像（原 11 个 + 补齐 7 个：`affaan-m/ECC`、`Graphify-Labs/graphify`、`sickn33/agentic-awesome-skills`、`Nutlope/hallmark`、`K-Dense-AI/scientific-agent-skills`、`tt-a1i/archify`、`coreyhaines31/marketingskills`），合计 **14,805 个 SKILL.md**；各仓库 commit/大小/许可/归档见 `skills/skills-manifest.json`。
- **未镜像/其余：** AIHub 跟踪范围内无未镜像；GitHub 长尾 skill 仓库（未列入本页候选清单）未收集。
- **分类：** 方法/流程（superpowers、mattpocock、addyosmani）、官方格式与文档/MCP（anthropics）、工程技能库（wshobson）、行为约束（karpathy）、目录聚合（Composio、hesreallyhim、VoltAgent、travisvn、BehiSecc）、上下文/知识图谱（Graphify、ECC 已补齐）。
:::

- **GitHub 源码归档（2026-12-21）：** 78 个 scoped harness/agent 框架源码快照（在既有 59 个基础上补入 19 个高星框架：pi、Aider、Roo Code、Continue、Hermes Agent、AutoGPT、Langflow、Browser Use、Semantic Kernel、smolagents、PydanticAI、Agno、Open Interpreter、MetaGPT、LlamaIndex、Haystack、Camel、learn-claude-code、claw-code）；清单见 GitLab `mch/aihub-vendor:sources/` 与 `SOURCES.md`（commit `a897d5a`）；闭源/商业产品无公开源码不归档。

**边界。** 产品事实快照截至 2026-12-20（竞品 2026-12-05）；四个控制面未安装实测；OpenWorker 为 CLI/ModelHub 验证，非安全审计/benchmark；Skill Top 10 为热度与相关性编辑判断，未逐一实测；跟踪范围 18 个仓库已全部镜像，长尾未收录。
