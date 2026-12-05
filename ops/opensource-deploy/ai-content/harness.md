---
title: harness
lead: 以 60 个开源项目为样本，拆解编码 Agent CLI、框架、平台、编排、沙箱、协议、网关与评测层的架构、模型解耦、权限和商业边界，并给出 AIHub 的适配器策略与差异化路线。
description: 2026-12-04 harness 开源生态竞品调研：60 项目矩阵、12 个架构深拆、评测口径陷阱、许可证与供应链风险，以及 AIHub 的 build、partner、integrate、compete 策略。
asof: 2026-12-04
---

本页把 **harness** 定义为“围绕模型提供 agent loop、工具调用、权限与隔离、状态管理、扩展接口、观测评测的外壳”，覆盖编码 Agent CLI/IDE、通用 agent 框架、低代码平台、durable orchestration、执行沙箱、互操作协议、可观测与评测、模型接入数据面八个相邻层。它与 [AIHub 商业计划](../../aihub/index.html)、[模型生态](../model/index.html)、[模型对比](../../model-compare.html) 互为输入；产品落地部分与 [harness 首页](../../harness/index.html)、[DSH 页面](../../harness/dsh/index.html) 形成组合。所有事实以 2026-12-04 公开来源为准，数字口径见每张表标题和表 1 表注。

表 1：harness 生态首要项目矩阵（60 个去重项目；stars 口径 A=GitHub REST 或 Search API 精确值，B=shields.io badge 四舍五入近似值，采集日均为 2026-12-04；B 行缺少 pushed_at 时“最近活跃”写未核验；许可以 LICENSE 原文或 API 字段为准，标注“未识别”的需法务复核；模型解耦等定性判断来自本轮抓取的官方文档与 README，未取得证据处写未核验）

| 项目（repo） | stars（口径） | License | 语言 | 最近活跃或状态 | 定位 | 模型解耦 | MCP 或工具 | 子 agent | 沙箱与权限 | 持久化 | 商业或维护者 | 对 AIHub 含义 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Claude Code 与 Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) | 8,705（A；仅 SDK 仓库，CLI 专有） | MIT（SDK）；CLI 服务条款另计 | Python | 2026-12-03T20:52Z（A） | 终端 coding agent 与可嵌入 SDK | 弱：Claude 原生，Bedrock 与 Vertex 部署；跨模型依赖 ACP 或 router | 强：MCP、内置文件与 Shell 搜索、hooks、skills | 有：subagent、后台 agent、agent teams | 分层审批与权限模式；Bash 可选 OS 沙箱，文件工具与 MCP 与 hooks 不在沙箱内 | 会话恢复、auto memory、设置文件 | Anthropic；闭源 CLI 加 MIT SDK | 必须做一级 adapter：headless 与 ACP 接入并采集权限事件；可移植性弱 |
| [OpenAI Codex](https://github.com/openai/codex) | 约 137k（B；shields 2026-12-04） | Apache-2.0 | Rust | 2026-12-04T02:22Z（A） | CLI、IDE、Cloud coding agent | 中：OpenAI 为主，可配 model_provider 与本地 OSS provider | 强：内置 Shell 与 patch，MCP 配置与工具 | 有：自定义 agent 并行，继承父策略 | OS 级沙箱与多档 approval_policy，granular 审批，网络与写入边界 | 会话线程、profile、项目 trust | OpenAI；ChatGPT 计划与 credits | 高价值一级 adapter：钉选 sandbox 与 approval 语义，记录实际 served model |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli) | 约 110k（B；shields 2026-12-04） | Apache-2.0 | TypeScript | 2026-12-04T01:22Z（A）；产品线迁移中 | 终端 coding agent 加扩展 | 中：Google 认证与 Gemini 模型，跨 provider 能力弱 | 强：MCP server 与扩展生态 | 有：subagents 与扩展打包 | Seatbelt、Docker 与 Podman、gVisor、LXC；policy engine 与 trusted folders | 影子 Git checkpoint，会话与设置 | Google；配额订阅；已公告向 Antigravity CLI 迁移 | 生命周期风险样本；保留二级 adapter，跟踪迁移与数据格式 |
| [OpenCode](https://github.com/anomalyco/opencode) | 230,921（A；Search API 2026-12-04T05:02Z） | MIT | TypeScript | 2026-12-04T05:01Z（A） | 终端与 SDK coding agent | 强：models.dev provider 目录，可接多种账户与网关 | 强：MCP stdio 与 HTTP 加 OAuth，插件与 skills | 有：Markdown agent，subagent 模式 | 工具级 action 与 resource 权限规则，审批；默认无强隔离 | 会话、配置、项目级 agents | Anomaly；Go 订阅每月 10 与 40 美元；企业 SSO 与 SCIM | 最适合做模型中立 adapter 与多 provider conformance 基准 |
| [Cline](https://github.com/cline/cline) | 约 72k（B；shields 2026-12-04） | Apache-2.0 | TypeScript | 2026-12-03T23:36Z（A） | IDE、CLI、SDK、Kanban coding agent | 强：Bedrock、Vertex、Azure、OpenAI 兼容与本地模型，BYO 推理 | 强：MCP 市场与工具审批 | 有：CLI 与 Desktop 的 subagent 与 agent teams；扩展端不支持且 subagent 不带 MCP | 逐工具 autoApprove，审批；无默认 OS 隔离 | 任务历史、checkpoint、团队 SQLite 状态 | Cline；种子加 A 共 3,200 万美元；ClinePass 每月 9.99 美元；企业 SSO 与 OTel | 企业 adapter 优先；注意 subagent 审批继承与 MCP 缺席 |
| [Roo Code](https://github.com/RooCodeInc/Roo-Code) | 24,231（A） | Apache-2.0 | TypeScript | 已归档；最后 push 2026-05-15（A） | IDE agent，多自定义模式 | 强：多 provider 与本地模型 | 强：MCP，模式级工具集 | 中：自定义模式与任务编排，子 agent 未统一 | auto-approve 规则与逐动作审批 | checkpoint 与任务历史 | Roo Code Inc；仓库 archived | 只做迁移与风险目录，不做核心依赖 |
| [Aider](https://github.com/Aider-AI/aider) | 约 50k（B；shields 2026-12-04） | Apache-2.0 | Python | 2026-05-22T14:02Z（A） | 终端结对编程与 Git 驱动编辑 | 强：多模型与 LiteLLM 类网关接入 | 弱：repo map、编辑、lint 与 test、git；官方文档未列 MCP | 无内置子 agent | 无 OS 沙箱，依赖审批与 Git 回滚 | 会话历史、repo map、自动提交 | 社区维护；商业化未核验 | 低成本模型基线；适合网关协议与 SWE-bench 类对照 |
| [Continue](https://github.com/continuedev/continue) | 约 37k（B；shields 2026-12-04） | Apache-2.0 | TypeScript | 2026-12-03T22:30Z（A）；产品停止维护 | IDE 与 CLI 开源 coding agent | 强：多 provider 与本地模型 | 强：MCP blocks | 中：agent 工具循环，子 agent 未核验 | 本地执行与审批，无强隔离 | 配置、规则与会话 | 2026-06 被 Cursor 收购，产品停止；开源代码保留 | 仅观察或备选 adapter；收购与退出风险高于技术风险 |
| [Goose](https://github.com/aaif-goose/goose) | 约 57k（B） | Apache-2.0 | Rust | 未核验（B 无 pushed_at） | 桌面与 CLI 通用 agent | 强：大量 provider 加 ACP provider 复用其他 harness 订阅 | 强：MCP 原生 extensions，含恶意扩展拦截 | 有：仅默认 autonomous 模式启用，支持串行与并行 | autonomous 默认；manual 与 smart 权限；无默认 OS 隔离 | 会话、recipes、memory | Block 捐赠给 AAIF 与 Linux Foundation；无公开付费 SKU | MCP-first 与 ACP 复用范式值得吸收；必须改安全默认值 |
| [Qwen Code](https://github.com/QwenLM/qwen-code) | 约 31k（B；shields 2026-12-04） | Apache-2.0 | TypeScript | 2026-12-04T05:20Z（A） | 终端 coding agent，Gemini CLI 同源 | 强：OpenAI、Anthropic、Gemini、Qwen 与本地 vLLM 及 Ollama | 强：MCP、LSP 与工具扩展 | 有：SubAgents 与 Agent Teams 与 Agent Arena | 五种审批模式、内置 sandbox、worktree | 会话、auto memory 与配置 | 阿里 Qwen 生态 | 中国私有化与国产模型适配入口；需验证模型外 provider |
| [OpenHands](https://github.com/OpenHands/OpenHands) | 约 95k（B；shields 2026-12-04） | MIT | TypeScript | 2026-12-04T00:10Z（A） | Agent 平台加 Software Agent SDK 与 Agent Server | 强：任意 LLM，可托管外部 ACP agent | 强：MCP 全矩阵支持，插件与 skills | 中：ACP 外部 agent 与多会话；内置子 agent 未核验 | Docker 与远程沙箱，风险分析器分级审批 | 事件历史、会话、automation | 品牌与仓库迁移 OpenHands，法人 All Hands AI, Inc.；[Newsroom](https://www.openhands.dev/press)：2025-11-18 A 轮 1,880 万美元加种子 500 万合计披露 2,380 万美元；Teams 每月 500 美元 | 最佳开源宿主参考：Agent Server 加 ACP 多 harness 编排 |
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | 约 10k（B；shields 2026-12-04） | MIT | Python | 2026-11-23T23:02Z（A） | 约 100 行的极简 SWE agent | 强：LiteLLM 与多模型 | 弱：只用 Bash 与文件，无 MCP | 无 | Docker 或 SWE-ReX 沙箱 | 轨迹与结果日志 | SWE-agent 社区与研究生态 | 低脚手架基线，用于隔离 harness 变量与复现实验 |
| [Pi](https://github.com/earendil-works/pi) | 约 126k（B；shields 2026-12-04） | MIT | TypeScript | 2026-12-04T03:15Z（A） | Agent toolkit、TUI、coding CLI 与 SDK | 强：1,666 个模型目录、多 provider 与订阅登录 | 强：MCP stdio 与 streamable HTTP，extensions 与 skills | 无内置：官方明确跳过 subagent 与 plan mode | 明确不提供安全边界；默认不逐工具确认；project trust | session tree、JSONL 分支、SDK | Earendil；订阅集成；商业化未核验 | 适合嵌入与扩展，但 AIHub 必须外置沙箱与凭据边界 |
| [Crush](https://github.com/charmbracelet/crush) | 约 29k（B；shields 2026-12-04） | FSL-1.1-MIT（Fair Source，延迟转 MIT） | Go | 2026-12-04T01:23Z（A） | 终端 coding agent，LSP 与 MCP | 强：多 provider | 强：MCP stdio、HTTP、SSE 加 LSP | 未核验 | allowed_tools 与 MCP 工具级权限；无 OS 隔离 | 会话 | Charm；Hyper 模型订阅与预付 | 本地体验好；许可证需前置法务，不能按开源默认集成 |
| [Kilo Code](https://github.com/Kilo-Org/kilocode) | 约 28k（B；shields 2026-12-04） | MIT | TypeScript | 2026-12-04T03:16Z（A） | IDE、CLI 与云 agent 平台 | 强：多 provider 与 Kilo credits 不加价 | 强：MCP | 中：多模式与编排，子 agent 未核验 | 逐动作审批与 auto-approve | 任务历史与配置 | Kilo；[pricing](https://kilo.ai/pricing)（2026-12-04）：Teams 每用户 15 美元每月；Kilo Pass 19/49/199 美元每月三档 | Cline 与 Roo 系谱的迁移样本，适合作为 IDE adapter 备选 |
| [LangGraph](https://github.com/langchain-ai/langgraph) | 45,797（A） | MIT | Python | 2026-12-04T03:36Z（A） | 状态图与 durable agent 编排 | 强：通过 LangChain 接多模型 | 中：经 langchain.mcp 与生态适配器 | 有：图与 handoff 式多 agent | 无内置隔离，依赖运行平台 | checkpointer、store、interrupt、time travel | LangChain；3 亿美元 C 轮与 30 亿美元估值 | Run 与 checkpoint 契约的一等适配对象 |
| [CrewAI](https://github.com/crewAIInc/crewAI) | 约 61k（B；shields 2026-12-04） | MIT | Python | 2026-12-04T05:22Z（A） | 角色化 Crews 与事件驱动 Flows | 强：多 provider | 未核验：README 未见明确 MCP | 有：角色与 crew 委派 | 无内置隔离 | 记忆与商业 AMP 控制面 | CrewAI；AMP 企业平台 | 流程 adapter 候选；企业能力集中在闭源控制面 |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | 31,028（A） | MIT | Python | 2026-12-04T05:03Z（A） | 轻量多 agent SDK | 中强：OpenAI 为主，兼容端点可扩展 | 强：MCP 一等工具，hosted tools | 有：handoffs 与 agent loop | guardrails 与 HITL；沙箱依赖平台 | sessions 与追踪 | OpenAI | 统一 handoff 与 guardrail 语义的参考基线 |
| [Google ADK](https://github.com/google/adk-python) | 约 23k（B；shields 2026-12-04） | Apache-2.0 | Python | 2026-12-04T01:54Z（A） | code-first agent 与 Workflow Runtime | 中：Gemini 与 Vertex 优先，可扩展第三方 | 强：MCP 与工具 | 有：多 agent 与工作流 | 无强隔离，依赖部署环境 | session、memory、artifact 服务 | Google Cloud 与 Agent Runtime | 云托管 adapter 与图工作流兼容测试对象 |
| [Pydantic AI](https://github.com/pydantic/pydantic-ai) | 约 22k（B；shields 2026-12-04） | MIT | Python | 2026-12-04T05:22Z（A） | 类型安全 agent 框架 | 强：多模型 provider | 强：MCP | 有：delegation 与 agent 组合 | 无内置隔离 | 可插拔 durable execution 与依赖注入 | Pydantic；Logfire 商业观测 | 结构化输出与契约测试的优秀参考 |
| [Agno](https://github.com/agno-agi/agno) | 约 43k（B；shields 2026-12-04） | Apache-2.0 | Python | 2026-12-04T01:53Z（A） | agent、team、workflow 加 AgentOS | 强：多 provider | 强：MCP 与 AgentOS API | 有：teams 与 workflows | 无强隔离；运行时权限需自建 | AgentOS 持久化、调度与审批 | Agno；自托管与商业控制面 | 自托管 agent runtime 候选，重点验证持久化与多租户 |
| [Mastra](https://github.com/mastra-ai/mastra) | 约 30k（B；shields 2026-12-04） | Apache-2.0 核心加 ee 企业许可（API NOASSERTION） | TypeScript | 2026-12-04T04:34Z（A） | TypeScript agent 与 workflow 框架加平台 | 强：Vercel AI SDK 多模型 | 强：MCP、工具与工作流 | 有：agents 与 workflow 组合 | 无内置隔离 | storage、workflow 状态、HITL | Mastra；企业与云产品 | 许可边界与平台锁定需评估，适合 TS 生态 adapter |
| [Microsoft AutoGen](https://github.com/microsoft/autogen) | 61,972（A） | CC-BY-4.0（仓库根标注，需复核代码文件） | Python | 已归档；push 2026-11-12（A） | 多 agent 编程框架 | 强：多模型 | 中：McpWorkbench 扩展 | 有：多 agent 对话 | 无内置隔离 | 对话状态 | Microsoft；迁移 Microsoft Agent Framework | 高星归档样本；提供迁移与旧工作流解析 adapter |
| [Dify](https://github.com/langgenius/dify) | 约 162k（B；shields 2026-12-04） | 修改版 Apache-2.0（多租户等附加条件） | Python | 2026-12-04T05:19Z（A） | 低代码 workflow、RAG 与 agent 平台 | 强：多 provider | 强：MCP server 与插件 | 中：workflow 与 agent 节点 | 代码节点隔离依赖部署，整体非强多租户边界 | Postgres 等业务存储 | LangGenius；3,000 万美元 Pre-A；[Cloud pricing](https://dify.ai/pricing)（访问 2026-12-04）590 美元每工作区每年，页面提示 2026-12-14 起调整 | 只做 API 与 MCP 集成；多租户条款决定不可直接托管 |
| [n8n](https://github.com/n8n-io/n8n) | 约 213k（B） | Sustainable Use License（source-available） | TypeScript | 未核验 | 工作流自动化与 AI agent 平台 | 强：多模型节点 | 中强：AI 节点、MCP 与 webhook | 中：AI Agent 节点与工具 | 无强隔离 | 执行历史与凭证库 | n8n；1.8 亿美元 C 轮与 25 亿美元估值 | 企业系统动作层集成，先解决对外托管许可 |
| [Langflow](https://github.com/langflow-ai/langflow) | 约 157k（B） | MIT | Python | 未核验 | 可视化 AI 与 agent 工作流 | 强：多 provider | 强：MCP 与 API 导出 | 中：agent 组件 | 无强隔离 | 流程与 DB 状态 | DataStax 于 2024 收购；[IBM 2025-02-25 宣布收购 DataStax](https://newsroom.ibm.com/2025-02-25-ibm-to-acquire-datastax,-deepening-watsonx-capabilities-and-addressing-generative-ai-data-needs-for-the-enterprise)（完成情况未核验） | 画布 adapter 与流程导入导出候选 |
| [Open WebUI](https://github.com/open-webui/open-webui) | 约 160k（B） | Open WebUI License（BSD 加品牌条款） | Python | 未核验 | 自托管 AI 工作台与 agent 前端 | 强：多模型后端 | 中强：tools、skills 与 agents | 中：agents 与 RAG | 无强隔离 | Postgres 或 SQLite 业务库 | Open WebUI Inc.；品牌与企业许可 | 前端集成与私有化入口，白牌前必须授权 |
| [RAGFlow](https://github.com/infiniflow/ragflow) | 约 95k（B） | Apache-2.0 | Python | 未核验 | RAG 引擎与知识平台 | 强：多模型 | 中：平台 API 与 agent 工具，MCP 未核验 | 中：agent 流程 | 无强隔离 | 文档、向量与业务存储 | InfiniFlow；融资口径冲突且无一手公告，未核验 | 知识后端与检索评测 adapter |
| [Temporal](https://github.com/temporalio/temporal) | 24,867（A） | MIT | Go | 2026-12-04T04:16Z（A） | durable execution 平台 | 与模型无关：工作流 SDK | 中：官方 AI SDK 集成与 MCP 应用模式 | 无：由上层框架定义 | 无执行隔离 | Event History、Timer、Signal、外部事件 | Temporal；5.5 亿美元 E 轮与 125.5 亿美元估值 | 长任务状态与崩溃恢复的一等候选 |
| [Conductor](https://github.com/conductor-oss/conductor) | 32,533（A） | Apache-2.0 | Java | 2026-12-04T05:03Z（A） | 事件驱动工作流与任务引擎 | 与模型无关 | 中：AI 与 MCP 任务 | 无 | 无 | 工作流图与任务状态 | 社区；Orkes 商业平台 | 备选 durable 引擎与 Orkes 托管对照 |
| [Dapr](https://github.com/dapr/dapr) | 约 26k（B） | Apache-2.0 | Go | 未核验 | sidecar 运行时与 Workflow 构建块 | 与模型无关 | 中：Dapr Agents 与工作流 | 无 | 无 | state store、durable timer | CNCF 社区；Diagrid 商业 | K8s 微服务栈下的 durable 能力复用 |
| [Argo Workflows](https://github.com/argoproj/argo-workflows) | 约 17k（B） | Apache-2.0 | Go | 未核验 | Kubernetes 容器 DAG | 与模型无关 | 无 | 无 | 每任务 Pod 级隔离 | Workflow CRD 与 Artifact | CNCF；Akuity 商业支持 | 批量评测与 GPU 任务的容器编排层 |
| [DBOS Transact](https://github.com/dbos-inc/dbos-transact-py) | 约 1.7k（B） | MIT | Python | 未核验 | 库级 durable execution | 与模型无关 | 无 | 无 | 无 | PostgreSQL checkpoint 与队列 | DBOS；Cloud 订阅 | 轻量、可嵌入的 durable POC 路径 |
| [Firecracker](https://github.com/firecracker-microvm/firecracker) | 38,347（A） | Apache-2.0 | Rust | 2026-12-03T17:28Z（A） | microVM VMM 与 jailer | 与模型无关 | 无 | 无 | KVM microVM 加 seccomp 与 jailer | 快照与恢复 | AWS 主导 | 强隔离底座，需控制面与网络策略 |
| [Kata Containers](https://github.com/kata-containers/kata-containers) | 9,274（A） | Apache-2.0 | Rust | 2026-12-03T21:18Z（A） | OCI 兼容 VM 容器运行时 | 与模型无关 | 无 | 无 | 轻量 VM 边界，可叠加 CoCo TEE | 容器生命周期 | OpenInfra 社区；CoCo 进入 CNCF | 政务与敏感多租户的 VM 隔离档位 |
| [E2B](https://github.com/e2b-dev/E2B) | 15,123（A） | Apache-2.0 | Python | 2026-12-03T12:53Z（A） | Agent 云沙箱 SDK 与运行时 | 与模型无关 | SDK、REST、CLI、MCP | 无 | Firecracker microVM，审批由上层 | 快照、pause、resume | E2B；2,100 万美元 A 轮；BYOC | 首选沙箱对照与托管备选，必须改默认网络 |
| [Daytona](https://github.com/daytonaio/daytona) | 71,212（A） | AGPL-3.0（v0.190.0 LICENSE 口径；Apache 核心加 AGPL CLI 的混合说法为历史或组件口径，未核验） | 未核验 | 已归档；最后 push 2026-07-24（A） | 历史开源 sandbox 栈，核心已闭源 | 与模型无关 | API 与 SDK | 无 | 隔离细节未核验 | 未核验 | Daytona；[官方公告 2026-10-20：B 轮 6,000 万美元、投后 10 亿美元、累计 9,100 万美元](https://www.daytona.io/dotfiles/daytona-raises-60m-series-b-to-build-the-agent-cloud)；核心转私有 | 高星不可维护的反例，只保留迁移条目 |
| [OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) | 18,147（A） | Apache-2.0 | Go | 2026-12-04T03:55Z（A） | Agent 沙箱控制面 | 与模型无关 | REST、SDK、CLI、MCP | 无 | Docker 与 K8s，Fast Sandbox microVM | 模板与 SandboxSnapshot | Alibaba 起源；2026-10 捐赠 AAIF | 控制面参考实现与基金会伙伴 |
| [Kubernetes agent-sandbox](https://github.com/kubernetes-sigs/agent-sandbox) | 4,819（A） | Apache-2.0 | Go | 2026-12-03T22:36Z（A） | Sandbox、Template、Claim、WarmPool CRD | 与模型无关 | K8s API 与 Router | 无 | RuntimeClass 决定 gVisor 或 Kata | CRD 与 PVC 状态 | Kubernetes SIG Apps | K8s 原生抽象采用对象与 WarmPool 配额 |
| [gVisor](https://github.com/google/gvisor) | 约 20k（B） | Apache-2.0 | Go | 未核验 | 用户态应用内核与 OCI runtime | 与模型无关 | 无 | 无 | 用户态内核加宿主 seccomp | 无业务状态 | Google；GKE Sandbox | 已有 K8s 的次强隔离层 |
| [microsandbox](https://github.com/superradcompany/microsandbox) | 约 9.3k（B） | Apache-2.0 | Rust | 未核验 | 本地与云 microVM runtime | 与模型无关 | SDK 与 Cloud API | 无 | libkrun 独立内核，host 侧 secrets 与 DNS 防护 | audit events、quota | Super Rad Company；YC P27 | BYOC 与本地强隔离候选，成熟度待验证 |
| [MCP 规范](https://github.com/modelcontextprotocol/modelcontextprotocol) | 9,834（A） | LICENSE：MIT→Apache-2.0 过渡（新贡献 Apache-2.0；文档贡献 CC-BY-4.0；未再许可历史贡献仍 MIT）；README 仍写 MIT；API 为 NOASSERTION（[LICENSE 原文](https://cdn.jsdelivr.net/gh/modelcontextprotocol/modelcontextprotocol@main/LICENSE)，需法务复核） | TypeScript | 2026-12-03T17:43Z（A） | Agent 与工具及上下文协议 | 与模型无关 | MCP 本身 | 不适用 | 不提供隔离 | 2026-07-28 起无状态，状态由工具显式 handle | Anthropic 发起，2025-12 捐赠 AAIF | 工具面主线标准；必须锁版本并做一致性测试 |
| [FastMCP](https://github.com/jlowin/fastmcp) | 28,872（A） | Apache-2.0 | Python | 2026-12-04T04:42Z（A） | Python MCP server 与 client 框架 | 与模型无关 | MCP | 无 | 由部署方隔离 | 由应用决定 | Prefect 生态 | MCP 工具网关与 SDK 采用对象 |
| [A2A](https://github.com/a2aproject/A2A) | 26,818（A） | Apache-2.0 | Shell | 2026-12-01T17:38Z（A） | Agent 间委派协议 | 与模型无关 | 协议含 Agent Card 与 Task | 委派到远端 agent | 不提供隔离 | Task 状态与 push 通知 | Google 发起，2026-08 归入 AAIF | 联邦式多 agent 与跨组织协作适配 |
| [ACP](https://github.com/zed-industries/agent-client-protocol) | 4,813（A） | Apache-2.0 | Rust | 2026-12-03T17:04Z（A） | 编辑器与 coding agent 协议 | 与模型无关 | 传输由 agent 自理 | agent 由客户端选择 | 沙箱由 agent 自理 | 会话由 agent 与客户端管理 | Zed Industries | harness adapter 的最短路径，优先接入 |
| [AG-UI](https://github.com/ag-ui-protocol/ag-ui) | 22,584（A） | MIT | TypeScript | 2026-12-04T04:04Z（A） | Agent 到前端事件协议 | 与模型无关 | 工具事件与状态增量 | 有 subagent 归因事件 | 不提供隔离 | 事件序列与 interrupt 恢复 | CopilotKit 发起与维护 | 统一前端与回放事件流候选 |
| [Langfuse](https://github.com/langfuse/langfuse) | 38,194（A） | MIT 核心加 ee 目录商业许可 | TypeScript | 2026-12-04T05:02Z（A） | Trace、prompt、eval 与 gateway 平台 | 与模型无关 | OTel 与 SDK 接入 | 不适用 | 自托管权限由部署决定 | Postgres 与 ClickHouse 等 | ClickHouse 于 2026-01 收购 | 自托管 trace 与评测后端首选对照 |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | 27,990（A） | MIT | TypeScript | 2026-12-03T19:44Z（A） | Eval 与红队 CLI | 多模型 | 插件化 provider 与评测 | 不适用 | 由执行环境决定 | 结果文件与云企业版 | OpenAI 于 2026-03 宣布收购 | CI eval 门禁与安全红队基线 |
| [DeepEval](https://github.com/confident-ai/deepeval) | 19,884（A） | Apache-2.0 | Python | 2026-12-03T17:45Z（A） | pytest 风格 LLM 评测 | 多模型 | 指标与 judge | 不适用 | 本地执行 | 本地结果与 Confident 云 | Confident AI 商业平台 | 单元式质量回归与 judge 校准 |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | 3,412（A） | MIT | Python | 2026-12-04T03:26Z（A） | 公共部门主导的评测框架 | 多模型与本地后端 | agent、工具与 MCP 扩展 | 有 agent 与子 agent 组件 | 可扩展 sandbox 环境 | 日志与数据集 | UK AISI 与 Meridian Labs | 高 Assurance 评测与可审计日志参考 |
| [MLflow](https://github.com/mlflow/mlflow) | 29,076（A） | Apache-2.0 | Python | 2026-12-04T03:58Z（A） | 实验跟踪、评测与 GenAI 平台 | 与模型无关 | tracing 与评测集成 | 不适用 | 部署决定 | 后端数据库与 artifact store | Linux Foundation 支持 | 实验元数据与资产登记后端 |
| [LiteLLM](https://github.com/BerriAI/litellm) | 64,452（A） | MIT 核心加 enterprise 目录单独许可；API 为 NOASSERTION | Python | 2026-12-04T05:00Z（A） | 模型网关与 Python SDK | 强：100 家以上 provider | MCP gateway、工具与 guardrail | 无 | 由部署与密钥策略决定 | spend、key 与 team 数据库 | BerriAI；YC W23 | 模型接入数据面默认候选，需供应链加固 |
| [Portkey Gateway](https://github.com/Portkey-AI/gateway) | 约 13k（B） | MIT | TypeScript | 未核验 | AI gateway 与企业控制面 | 强：多 provider | guardrail、缓存与路由 | 无 | 由部署决定 | 日志与配置 | Palo Alto Networks 2026-05 完成收购 | 仅作为企业网关备选与退出条款样本 |
| [Agent Router](https://github.com/theagentrouter/agent-router) | 约 2.5k（B；[shields JSON](https://img.shields.io/github/stars/theagentrouter/agent-router.json)，2026-12-04） | Apache-2.0 | Go | 未核验 | K8s 与 Envoy 上的 Agent、工具、MCP 与 A2A 入口及策略路由 | 与模型数据面解耦：不承担多模型计费、密钥账本与 fallback | 强：MCP 与 A2A 流量治理 | 无 | 由 K8s 决定 | K8s CRD 与配置 | former Envoy AI Gateway；AAIF | 可选边缘或入口策略组件，与 LiteLLM/Bifrost 等模型数据面分离部署 |
| [Bifrost](https://github.com/maximhq/bifrost) | 约 10k（B；[shields JSON](https://img.shields.io/github/stars/maximhq/bifrost.json)，2026-12-04） | Apache-2.0 | Go | 未核验 | 高性能 Go AI gateway | 强：多 provider | MCP 与 fallback | 无 | 由部署决定 | 配置与日志 | Maxim AI；企业版闭源功能 | 高吞吐网关对照，评估企业边界 |
| [Terminal-Bench](https://github.com/harbor-framework/terminal-bench) | 约 1.2k（B；shields 2026-12-04） | Apache-2.0 | Python | 未核验 | 终端任务 agent benchmark | 评测 harness 与模型组合 | 由被评测 agent 决定 | 不适用 | 任务容器环境 | 任务与结果日志 | Laude/Stanford/Harbor；旧 laude-institute/terminal-bench 为 2.0 时代旧仓库口径，仅作 legacy | 当前任务仓库；Harness 对比的一等评测入口，需锁任务版本 |
| [SWE-bench](https://github.com/SWE-bench/SWE-bench) | 约 6.3k（B） | MIT | Python | 未核验 | 真实 GitHub issue 修复 benchmark | 评测 agent patch | 由 agent 决定 | 不适用 | Docker 评测环境 | 数据集与预测结果 | 社区；Verified 与 OpenAI 合作 | 污染与 harness 差异监控的核心基准 |
| [OSWorld](https://github.com/xlang-ai/OSWorld) | 约 3.3k（B） | Apache-2.0 | Python | 未核验 | 计算机使用与桌面任务 benchmark | 评测 agent 与模型 | 桌面与浏览器工具 | 不适用 | VM 桌面环境 | VM 状态与日志 | xlang 研究社区 | 桌面与浏览器 harness 评测扩展 |
| [τ²-bench](https://github.com/sierra-research/tau2-bench) | 约 2.6k（B） | MIT | Python | 未核验 | 工具、agent 与用户三方交互 benchmark | LiteLLM 多 provider | 工具调用 | 不适用 | 模拟环境 | 冻结任务集与轨迹 | Sierra 研究 | 用户模拟与工具策略评测参考 |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | 14,582（A） | MIT | Python | 2026-11-04T14:34Z（A） | 语言模型 few-shot 评测框架 | 多模型后端 | 无 agent 工具 | 不适用 | 本地执行 | 结果 JSON 与缓存 | EleutherAI 非营利 | 模型能力底噪与版本对比基线 |

表 1 口径补充：A 口径来自本轮归档的 GitHub REST 或 Search API 精确响应（fetched_at 均在 2026-12-04T05:00Z 到 05:17Z 窗口），可按归档证据 URL 复核；OpenCode 取 2026-12-04T05:02Z 的 Search API 精确值 230,921，并采用同一响应中的 pushed_at 2026-12-04T05:01Z。B 口径为 shields.io GitHub stars badge 四舍五入近似，抓取日期 2026-12-04，可用模板 https://img.shields.io/github/stars/OWNER/REPO.json 按仓库名推导，例如 Agent Router https://img.shields.io/github/stars/theagentrouter/agent-router.json、Bifrost https://img.shields.io/github/stars/maximhq/bifrost.json，其余 B 行按同一模板替换 OWNER 与 REPO。

无本地精确证据的 17 个项目已由未经归档的整数改为 B 近似并保留日期，不再冒充 API 精确。MCP 规范许可按仓库 LICENSE 原文写为 MIT 到 Apache-2.0 的过渡（新贡献 Apache-2.0，文档贡献 CC-BY-4.0，未完成再许可的历史贡献仍按 MIT）；protocols 分类记录只引用 README 的 MIT 表述，两处来源冲突，本页采用 LICENSE 原文口径并标注需法务复核（[LICENSE](https://cdn.jsdelivr.net/gh/modelcontextprotocol/modelcontextprotocol@main/LICENSE)）。LangChain 融资采用 2026-11-13 官方 Series C 3 亿美元、30 亿美元估值口径（另有旧 B 轮 1.25 亿美元研究记录，属不同时点，取官方更新）；Daytona 许可采用 v0.190.0 LICENSE 的 AGPL-3.0 口径，另有“Apache 核心加 AGPL CLI”的历史或组件口径未核验；OpenHands 为品牌与仓库迁移，法人仍为 All Hands AI, Inc.。

## 1 方法论、样本选择与口径偏差

### 1.1 样本怎么选，为什么不是“榜单”

样本选择遵循四条：第一，覆盖 harness 主价值链的每一层，而不是只堆 coding CLI；第二，优先高星、被企业采购或在协议与生态上具有基础设施地位的项目；第三，保留反例，包括归档、许可收紧、被收购与维护停滞项目，因为采购风险恰恰集中在这里；第四，闭源产品（Cursor、GitHub Copilot、Devin、Copilot Studio、Glean、Braintrust、LangSmith 等）不进入 GitHub 项目矩阵，只作为公司、产品与商业模式对照，不给它们编造 star 数。最终矩阵 60 个项目，按层面分为编码 Agent 15 个、通用框架 8 个、平台 5 个、编排 5 个、沙箱 8 个、协议 5 个、观测与评测 5 个、模型网关 4 个、评测基准 5 个。样本不是全量普查，也不能把 star 排名当作产品质量排名。

### 1.2 stars、活跃度与许可证口径

GitHub 匿名 REST API 在本轮采集早段耗尽共享出口配额，因此矩阵采用双口径：标注 A 的值来自 GitHub REST 或 Search API 的 2026-12-04 精确响应，包含 stars、license、language 与 pushed_at；标注 B 的值来自 shields.io 的 GitHub stars badge，是四舍五入的近似值，且没有可靠的 pushed_at，因此“最近活跃”写未核验。B 行只用于量级参考，不应在对外材料中写成“精确现值”。许可证优先依据仓库 LICENSE 原文或 GitHub API license；API 返回 NOASSERTION 时，用 README 或 LICENSE 文本补充说明，但仍保留“需法务复核”的态度。归档状态优先依据 API archived 字段与官方公告，例如 Roo Code、AutoGen、Daytona 与 Flowise 的状态都能改变“高星等于可依赖”的判断。

### 1.3 证据边界与未核验项

本页没有独立运行 benchmark，也没有对任何项目做源码安全审计；所有性能、客户数、ARR、定价与 Gartner 类结论都是来源时点口径。编码 Agent 的多 provider 能力、MCP 支持、子 agent 与沙箱字段优先依据官方文档；没有抓到一手证据的格写“未核验”。跨报告冲突时取官方 LICENSE、官方文档或公司公告，并降低第三方摘要的置信度。特别保留的偏差是：star 是历史累计关注度，受营销、迁移、镜像与社区事件影响；GitHub API 的 license 字段对多许可与自定义许可经常识别失败；部分商业条款、融资与交易状态存在媒体冲突；网页价格可能随时调整。具体来源与性质见第 8 节来源表。

表 2：harness 分层分类地图与 AIHub 站位（分类口径：按职责边界而非公司所属划分；定性描述来自表 1 项目与官方文档，非互斥层）

| 层级 | 定义与边界 | 代表项目 | 关键接口与标准 | 主要护城河 | AIHub 动作 |
| --- | --- | --- | --- | --- | --- |
| 编码 Agent CLI 与 IDE | 直接替用户在本地或云端读写代码、执行命令、管理会话与权限 | Claude Code、Codex、Gemini CLI、OpenCode、Cline、Goose、OpenHands、Pi、Aider | ACP、MCP、headless JSON、AGENTS.md、skills、OS 沙箱 | 模型质量、工具循环打磨、权限体验、订阅捆绑、企业治理 | integrate 一级 adapter；compete 只在跨 harness 中立评测与迁移 |
| 通用 Agent 框架 | 以代码 API 编排 agent、工具、状态与多 agent 拓扑 | LangGraph、CrewAI、OpenAI Agents SDK、ADK、Pydantic AI、Agno、Mastra | Python 与 TS API、checkpoint、HITL、MCP、OTel | 开发者生态、状态语义、集成数量、可观测绑定 | adopt 契约与状态适配；partner 头部框架；不重造 SDK |
| 低代码与 Agent 平台 | 可视化流程、知识库、插件市场、发布与多租户托管 | Dify、n8n、Langflow、Open WebUI、RAGFlow | REST API、Webhook、MCP、工作流 DSL | 画布易用性、连接器、企业 SSO 与私有化、渠道 | integrate 平台作为上游运行时与入口；不正面做画布 |
| 编排与 durable runtime | 长任务 DAG、持久执行、重试、超时、人工审批与资源调度 | Temporal、Conductor、Dapr、Argo Workflows、DBOS | Event History、checkpoint、queue、CRD、workflow SDK | 可靠性、运维生态、企业 SLA、云托管 | adopt 引擎；build 只做 agent 任务契约与配额与审批差异层 |
| 执行沙箱 | 隔离不可信代码，并控制网络、凭据、配额与审计 | Firecracker、Kata、E2B、OpenSandbox、agent-sandbox、gVisor、microsandbox | microVM 与 OCI、K8s CRD、sandbox API、egress proxy | 隔离强度、网络与密钥控制、审计、托管密度、合规 | adopt 标准 API 与多 runtime；build 安全控制面；compete 于私有化与审计 |
| 互操作协议 | 统一 agent 与工具、agent 与 agent、agent 与编辑器或前端的接口 | MCP、A2A、ACP、AG-UI、FastMCP；Agent Router 为可选入口与策略路由 | JSON-RPC、Agent Card、capability 协商、事件流、MCP 与 A2A 入口路由 | 标准治理、SDK 生态、入口策略与注册表、兼容认证 | adopt 标准；Agent Router 仅作可选入口策略层并与模型数据面分离；build 一致性测试与 capability passport；partner 基金会 |
| 观测与评测 | 采集 trace、成本、质量与安全信号，并做门禁与回归 | Langfuse、Promptfoo、DeepEval、Inspect AI、MLflow | OTel GenAI、OpenInference、eval YAML、CI 插件 | 数据模型、企业治理、评测资产、并购入口 | adopt 自托管后端；build 中立评测台账与证据仓库 |
| 模型接入数据面 | 统一 provider 认证、协议转换、fallback、缓存与用量账本；不含 agent 工具入口策略 | LiteLLM、Portkey、Bifrost、TensorZero | OpenAI Chat 与 Responses、Anthropic Messages、Gemini、密钥与用量账本 | provider 覆盖、性能、密钥治理、企业安全 | adopt 可替换数据面；build 评测感知路由与确定性钉选；不要把 Agent Router 当模型计费网关 |
| 评测基准 | 用任务与环境测量 agent 或模型能力 | Terminal-Bench、SWE-bench、OSWorld、τ²-bench、lm-evaluation-harness | 任务定义、环境镜像、评分器、提交格式 | 任务难度与公信力、抗污染、榜单分发 | adopt 公开基准；build 私有任务集与可复现实验；不把榜单当采购结论 |

### 1.4 高星分布与结构观察

表 3：按层的高星分布与结构性判断（stars 为各层矩阵最大值口径，A 为 API 精确、B 为 badge 近似；样本数按表 1）

| 层级 | 样本数 | 最高星项目（口径） | 星数量级分布 | 许可结构 | 商业与维护特征 | 判断 |
| --- | --- | --- | --- | --- | --- | --- |
| 编码 Agent | 15 | OpenCode 230,921（A；API 2026-12-04T05:02Z） | 约 8.7k 到 230.9k，头部与长尾差距极大 | MIT 与 Apache 为主，Crush 为 FSL-1.1-MIT 等非标准 SPDX 与 Fair Source，Daytona 类不在本层 | 收购、归档、订阅与 credits 并行 | 分发与模型订阅入口，用户迁移成本低但企业治理弱 |
| 通用框架 | 8 | AutoGen 61,972（A，已归档） | 约 22k 到 62k | MIT 与 Apache 为主，Mastra 与 AutoGen 有许可注意项 | LangChain、OpenAI、Google、Microsoft、Pydantic 等大生态 | 框架层获客，价值迁移到控制平面与观测 |
| 低代码平台 | 5 | n8n 约 213k（B） | 95k 到 213k | 自定义许可、SUL 与 MIT 混杂 | 多数有云与企业版，连接器与私有化成熟 | 采购买单点在连接器、治理与交付，不在画布 |
| 编排与 durable | 5 | Conductor 32,533（A） | 1.7k 到 33k | MIT 与 Apache 为主，生态中存在 BUSL 与 SSPL | 云托管与融资强，agent 集成密集 | 与 harness 互补，不能替代权限与工具语义 |
| 沙箱 | 8 | Daytona 71,212（A，已归档） | 4.8k 到 71k | Apache 为主，Daytona 为 AGPL | 商业云、基金会与云厂商并存 | 高星与可维护性脱钩最明显的层，安全默认与审计是缺口 |
| 协议 | 5 | FastMCP 28,872（A） | 4.8k 到 29k | MIT 与 Apache 为主，MCP 仓库元数据歧义 | 基金会治理增强，商业价值在网关与认证 | 标准本身商品化，测试与安全治理有价值 |
| 观测与评测 | 5 | Langfuse 38,194（A） | 3.4k 到 38k | MIT 与 Apache 为主，ee 目录与 ELv2 存在 | 被数据基础设施与模型厂商收购 | 中立评测数据与治理层是 AIHub 机会 |
| 模型网关 | 4 | LiteLLM 64,452（A） | 2.5k 到 64k | MIT 核心加企业目录，API 元数据歧义 | 网络效应强，安全事件与并购频发 | 商品化数据面，差异化上移到评测感知与治理 |
| 评测基准 | 5 | lm-evaluation-harness 14,582（A） | 约 1.2k 到 15k | MIT 与 Apache 为主 | 学术与公共机构主导，榜单商业化 | 公信力来自任务维护与抗污染，不来自 star |

## 2 Top 12 架构深拆

表 4：Top 12 harness 架构摘要（选择依据是覆盖面、采用规模、架构代表性或对 AIHub 的直接映射价值；字段为官方文档与公开来源口径，定性判断非独立安全审计）

| 项目 | 架构与关键实现 | 接口与扩展 | 模型解耦 | 生态与采用信号 | 盈利与许可 | 主要风险 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Claude Code 与 Agent SDK | gather、act、verify 的 agent loop；内置工具、hooks、subagents、MCP 与上下文压缩；SDK 在自建进程内运行 Claude Code | CLI、headless JSON、Python 与 TypeScript SDK、ACP adapter、skills 与 plugins | 弱：Claude 原生，Bedrock 与 Vertex 只是托管变体 | Anthropic 官方分发、企业开发者渗透高、目录与插件生态 | 订阅与 API 计费；CLI 专有，SDK 仓库 MIT | 权限与沙箱边界容易误解；文件工具与 MCP 不在 Bash 沙箱内；闭源细节不可审计 | [工作原理](https://code.claude.com/docs/en/how-claude-code-works)、[权限](https://code.claude.com/docs/en/permissions)、[沙箱](https://code.claude.com/docs/en/sandboxing) |
| OpenAI Codex | Rust CLI，终端 agent 与云任务共用配置；OS 沙箱加多档 approval；子 agent 继承沙箱策略；项目配置受 trust 限制 | CLI、IDE、Cloud、config.toml、profile、MCP、自定义 agent 文件 | 中：支持 model_provider 与本地 OSS provider，但协议与能力以 OpenAI 为中心 | ChatGPT 计划覆盖用户，多客户端统一体验 | ChatGPT 订阅与 credits；Apache-2.0 | 模型与产品协议绑定；项目配置与用户配置优先级复杂；subagent 放量带来成本 | [CLI 文档](https://developers.openai.com/codex/cli/)、[配置参考](https://developers.openai.com/codex/config-reference)、[子 agent](https://developers.openai.com/codex/subagents) |
| Gemini CLI | TypeScript agent loop；extensions 打包 prompts、MCP、commands、hooks、skills 与 subagents；trusted folders 与影子 Git checkpoint | CLI、扩展、MCP、ACP、企业系统设置 | 中：Gemini 与 Vertex 优先，跨厂商受限 | Google 免费额度与 Workspace 入口，扩展画廊 | 免费额度与订阅；Apache-2.0 | Google 已公告迁移到 Antigravity CLI，命令与扩展生命周期需重测 | [沙箱](https://geminicli.com/docs/cli/sandbox)、[扩展](https://geminicli.com/docs/extensions)、[迁移](https://antigravity.google/docs/cli/gcli-migration) |
| OpenCode | TypeScript 客户端与服务端架构，provider 目录来自 models.dev；Markdown agent 定义权限与模型；MCP 支持 OAuth | CLI、SDK、plugins、skills、console、ACP | 强：统一 provider 与订阅登录，可接自有网关 | 2026 年 star 增长最快的 coding agent 之一；企业与团队套餐 | Go 每月 10 与 40 美元；企业 SSO、SCIM、预算与策略；MIT | 商业化年轻；高增长与多 provider 组合的 conformance 风险；默认隔离不强 | [providers](https://opencode.ai/docs/providers)、[agents](https://opencode.ai/docs/agents)、[enterprise](https://opencode.ai/console/enterprise) |
| Cline 与 Roo Code | VS Code 扩展起源，Plan 与 Act 模式，MCP 市场；CLI 与 Desktop 提供 subagent 与共享任务板；tool policy 控制 autoApprove | IDE、CLI、SDK、Kanban、MCP、OTel 企业导出 | 强：BYO Bedrock、Vertex、Azure、本地与 OpenAI 兼容 | Cline 3,200 万美元种子加 A；Roo 分支已归档 | Apache-2.0；Cline 订阅与企业版；Roo 归档 | 扩展与 CLI 功能不一致；subagent 批准后绕过逐动作审批；Roo 无维护 | [Cline subagents](https://docs.cline.bot/features/subagents)、[agents teams](https://docs.cline.bot/cli/agent-teams)、[Cline enterprise](https://docs.cline.bot/enterprise-solutions/overview) |
| Goose | Rust agent；MCP extensions 为统一能力面；ACP provider 将外部 coding agent 当作 provider；permissions 三模式 | Desktop、CLI、ACP provider、recipes、extensions | 强：多 provider 加订阅复用 | Block 开源并进入 AAIF 治理；MCP 生态原生 | Apache-2.0；无公开独立 SaaS 价格 | 默认 autonomous；subagent 仅在 autonomous 启用；ACP provider 不支持 session fork 与 resume | [扩展](https://goose-docs.ai/docs/getting-started/using-extensions)、[权限](https://goose-docs.ai/docs/guides/managing-tools/goose-permissions)、[ACP](https://goose-docs.ai/docs/guides/acp-providers) |
| OpenHands | Software Agent SDK 加 Agent Server 加 Automation Server；Action 与 Observation 强类型工具；security analyzer 与确认策略；Docker 沙箱 | SDK、Agent Canvas、Cloud、Enterprise、MCP、ACP 外部 agent、插件 | 强：任意 LLM，且可托管 Claude Code、Codex、Gemini CLI、Pi 与 OpenCode | 品牌与仓库迁移 OpenHands，法人 All Hands AI, Inc.；披露 2025-11-18 A 轮 1,880 万美元加种子 500 万合计 2,380 万美元；研究与企业并用 | MIT；Teams 每月 500 美元含 10 用户，企业定制 | 组件多、版本面大；外部 ACP agent 的权限与凭据由宿主与子进程共同持有 | [overview](https://docs.openhands.dev/overview/introduction)、[MCP](https://docs.openhands.dev/overview/model-context-protocol)、[ACP agents](https://docs.openhands.dev/openhands/usage/agent-canvas/acp-agents)、[Newsroom](https://www.openhands.dev/press) |
| Pi | TypeScript agent toolkit：统一 LLM API、agent loop、TUI、coding CLI 与 SDK；extensions、skills、codemode 与 MCP | CLI、SDK、extensions、MCP、ACP、订阅登录 | 强：多 provider 与既有订阅 | 采用面快速增长，SDK 嵌入想象空间大 | MIT；Earendil 维护，商业条款未核验 | 官方明确不提供安全边界，依赖容器；prompt injection 与凭据暴露需外置治理 | [安全](https://docs.pi.dev/latest/security)、[容器化](https://docs.pi.dev/latest/containerization)、[MCP](https://docs.pi.dev/latest/mcp) |
| LangGraph | 状态图运行时；节点与边、checkpointer、store、interrupt、time travel；LangSmith 部署与观测 | Python API、checkpointer 后端、LangSmith、langchain.mcp | 强：经 LangChain 集成多模型 | LangChain 3 亿美元 C 轮与 30 亿美元估值，LangSmith 客户规模大 | MIT 框架；LangSmith 与平台收费 | 状态与观测容易绑定 LangSmith；部署与企业能力在闭源面；图语义学习成本 | [LangGraph](https://github.com/langchain-ai/langgraph)、[Series C](https://www.langchain.com/blog/series-c) |
| Temporal | Event History 为真相，工作流确定性重放；Activity 重试、超时、心跳；Task Queue 与多语言 SDK | SDK、gRPC 与 HTTP、Web UI、OpenAI Agents SDK 与 LangGraph 集成 | 与模型无关 | Temporal 5.5 亿美元 E 轮与 125.5 亿美元估值；Cloud 用量计费 | MIT；Temporal Cloud 按 actions | 确定性约束与版本演进治理；运维与成本；外部副作用仍需幂等 | [工作流](https://docs.temporal.io/workflows)、[Series E](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai)、[pricing](https://temporal.io/pricing) |
| E2B 与沙箱控制面 | Firecracker microVM；SDK、REST、CLI 与 MCP；snapshots、pause、resume；egress 注入 secrets；OTLP 与签名 webhook | SDK、REST、CLI、MCP、BYOC、OpenSandbox 与 K8s agent-sandbox 相邻 | 与模型无关 | E2B 2,100 万美元 A 轮与 BYOC；OpenSandbox 归 AAIF；K8s SIG CRD | E2B Apache-2.0；OpenSandbox Apache-2.0；Daytona 转闭源反例 | 默认网络开放；凭据注入后仍可能被远端利用；快照含内存；多 runtime 策略碎片化 | [E2B 企业](https://e2b.dev/enterprise)、[OpenSandbox 架构](https://open-sandbox.ai/architecture/)、[agent-sandbox](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/) |
| MCP 与 ACP 协议层 | MCP 2026-07-28 无状态请求、_meta 自描述、header 路由、MRTR、缓存提示与 CIMD；ACP 负责编辑器与 agent 能力协商 | JSON-RPC、SSE 与 Streamable HTTP、ACP schema、A2A 与 AG-UI 相邻 | 与模型无关 | MCP 归 AAIF；ACP 有注册表与多 agent 实现；A2A 归 AAIF | 规范开源；商业价值在网关、SDK、注册与安全 | 工具投毒与内容注入不因协议硬化消失；规范漂移；客户端实现差异 | [MCP 2026-07-28](https://blog.modelcontextprotocol.io/posts/2026-07-28/)、[ACP README](https://github.com/zed-industries/agent-client-protocol)、[AAIF](https://aaif.io/) |

### 2.1 Claude Code 与 Agent SDK：把 harness 做成产品标准件

Claude Code 的官方文档直接把“agentic harness”定义为模型周围的工具与上下文管理层：agent 在 gather、act、verify 三阶段循环，模型负责推理，harness 提供内置工具、上下文管理与权限。真正值得注意的是权限与隔离的分层：读取在工作目录内默认免审批，Shell 与文件修改需要审批，WebFetch 与 WebSearch 有预批准域；权限规则可以写入仓库设置。Bash 沙箱使用操作系统边界限制文件与网络，但官方明确说明 **文件工具、MCP server 与 hooks 不在该沙箱内**，Windows 原生环境也不启用。[工作原理](https://code.claude.com/docs/en/how-claude-code-works)、[权限](https://code.claude.com/docs/en/permissions)、[沙箱](https://code.claude.com/docs/en/sandboxing)

SDK 层的意义在于把同一个 agent loop 暴露为 Python 与 TypeScript 库，并可通过 CLI subprocess 输出 JSON；ACP adapter 让它作为其他宿主的 agent 运行。对 AIHub 而言，Claude Code 是头部且被广泛采用的企业候选 harness 之一（公开资料只能证明官方分发与采用较强，缺少可核验的企业份额数据）：必须采集它的 permission 决策、subagent 事件、hook 输出、MCP 调用与会话恢复点，同时不能把它当作可移植开源组件。许可与服务条款需要单独登记：SDK 仓库 MIT，但 CLI 与其依赖服务仍受 Anthropic 条款约束。[Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview)、[subagents](https://code.claude.com/docs/en/sub-agents)

### 2.2 OpenAI Codex：沙箱策略为一等公民

Codex 的架构选择是把安全边界放进 CLI 本身：配置文件定义 model_provider、approval_policy、sandbox_mode 与工作区写入限制；approval 支持 untrusted、on-request、never 与 granular 子类；子 agent 继承父线程的沙箱与审批策略，非交互场景下需要新审批的操作直接失败并回传给父工作流。项目级配置不能覆盖 provider、telemetry 与认证相关键，这减少了恶意仓库借配置劫持默认 provider 或外发遥测的风险，是值得其他 harness 借鉴的设计。[配置参考](https://developers.openai.com/codex/config-reference)、[子 agent](https://developers.openai.com/codex/subagents)

Codex 同时提供 CLI、IDE、Cloud 与 ChatGPT 计划入口，模型选择仍以 OpenAI 为中心，但配置允许 model_provider 与本地 OSS provider（LM Studio 与 Ollama）。对 AIHub 的启示是：模型解耦不等于“接了很多 provider”，而是 **能否把模型身份、协议能力、沙箱策略、审批语义作为可导出元数据**。Codex 的策略模型是可借鉴的，但调用协议与遥测格式不能假设跨厂商一致；adapter 需要固定 Codex 版本，做配置解析与审批事件映射。[Codex CLI](https://developers.openai.com/codex/cli/)、[Codex 产品页](https://openai.com/codex/)

### 2.3 Gemini CLI：扩展、checkpoint 与迁移风险

Gemini CLI 用 extensions 把 prompts、MCP server、commands、themes、hooks、subagents 与 skills 打包，形成类似应用商店的分发机制；MCP 集成在 core 包内有 discovery 与 execution 两层，会对工具 schema 做清洗与冲突处理。安全面有两个值得吸收的设计：trusted folders 在加载项目配置前做发现与信任确认；checkpointing 在文件修改前用影子 Git 仓库保存文件、对话与待执行工具调用，可通过 /restore 回滚。[扩展](https://geminicli.com/docs/extensions)、[MCP](https://geminicli.com/docs/tools/mcp-server)、[trusted folders](https://geminicli.com/docs/cli/trusted-folders)、[checkpointing](https://geminicli.com/docs/cli/checkpointing)

2026 年的关键变化是 Google 公告从 Gemini CLI 过渡到 Antigravity CLI，并给出迁移文档。对任何把 Gemini CLI 写进生产流水线的团队，这意味着 adapter 必须把“CLI 生命周期”纳入回归：命令、扩展格式、ACP 支持与认证方式都可能变化。产品上仍有免费额度与 Workspace 配额优势，但不能把高 star 当作长期承诺。[迁移文档](https://antigravity.google/docs/cli/gcli-migration)、[配额](https://geminicli.com/docs/resources/quota-and-pricing)、[沙箱](https://geminicli.com/docs/cli/sandbox)

### 2.4 OpenCode：模型中立与 provider 目录

OpenCode 把 provider 与 model 目录交给 models.dev，用户可以通过账户登录或 API key 接多种 provider；agent 定义是 Markdown frontmatter，里面同时声明模型偏好、权限规则与模式（primary 或 subagent），权限按 action 与 resource 的 allow 与 deny 求值。MCP 支持 stdio 与远程 OAuth，插件、skills 与 SDK 让它可以被嵌入；企业 console 提供 SSO、SCIM、预算、策略和数据训练开关。[providers](https://opencode.ai/docs/providers)、[agents](https://opencode.ai/docs/agents)、[tools](https://opencode.ai/docs/tools)、[enterprise](https://opencode.ai/console/enterprise)

商业化走“客户端免费加推理订阅”：Go 每月 10 美元、Go Plus 每月 40 美元，覆盖一组经测试的开放权重与闭源模型，并强调可在 OpenCode、Claude Code、Codex 与 Pi 中使用。这使 OpenCode 不只是 harness，也是模型接入与订阅的竞争者。风险是：其 star 与用户增长极快，但企业治理与合规资料仍在建设；多 provider 的能力差异、上下文上限与计费规则要在 AIHub 中做 conformance 测试，不能信任“OpenAI 兼容”标签。[Go 订阅](https://opencode.ai/console/go)

### 2.5 Cline 与 Roo Code：IDE 系谱的治理优势与功能落差

Cline 从 VS Code 与 JetBrains 扩展扩展为 CLI、SDK 与 Kanban；subagents 只在 CLI 与 Desktop 可用，扩展端不使用；subagent 拥有独立上下文与工具集，但不继承 MCP 工具，批准 spawn_agent 等于批准其后续全部工具调用。Agent Teams 通过共享任务板、邮箱与 mission log 协调多个 agent，状态保存在本地 SQLite。[subagents](https://docs.cline.bot/features/subagents)、[agent teams](https://docs.cline.bot/cli/agent-teams)

企业面是 Cline 相对其他开源 coding agent 的强项：BYO 推理且不加价、SSO、RBAC、模型与工具策略、远程配置、OTel 导出与审计日志；安全叙事强调不索引代码、作用域遥测与用户选择运行位置。[Cline enterprise](https://docs.cline.bot/enterprise-solutions/overview)、[权限处理](https://docs.cline.bot/sdk/guides/permission-handling) Roo Code 是同一系谱的重要分支，提供自定义模式、auto-approve 与 MCP，但 GitHub API 显示仓库已归档、最后 push 在 2026-05-15，因此不应进入新部署的核心路径，只应作为存量迁移与格式兼容对象。对 AIHub 而言，Cline 适合作为 IDE 与企业治理 adapter，Roo 则进入维护性风险目录。

### 2.6 Goose：MCP 原生与 ACP 复用

Goose 的架构把一切扩展建模为 MCP server，内置 Developer、Computer Controller、Memory、Summon、Skills、Todo 等扩展；外部扩展在激活前会做恶意包检查。权限模式分为 Completely Autonomous、Manual Approval、Smart Approval，官方警告默认是 autonomous；subagent 只在 autonomous 模式启用，可并行或串行执行，Manual 与 Smart 模式禁用，这与其他 harness 把 subagent 视为独立审批单元的设计不同。[扩展](https://goose-docs.ai/docs/getting-started/using-extensions)、[权限](https://goose-docs.ai/docs/guides/managing-tools/goose-permissions)、[subagents](https://goose-docs.ai/docs/guides/context-engineering/subagents)

Goose 的 ACP provider 很有代表性：它可以把 Claude Code、Codex、Amp 与 Pi 作为 provider 调起，并把 goose 的 extensions 当作 MCP server 传给对方，从而复用既有订阅；限制是不支持 session fork 与 resume，且 ACP session ID 与 goose session ID 不一致导致遥测关联困难。这正是 AIHub 做统一 adapter 时必须解决的“会话身份与遥测关联”问题的现实样貌。[ACP providers](https://goose-docs.ai/docs/guides/acp-providers)

### 2.7 OpenHands：事件化 agent 平台与 ACP 宿主

OpenHands 把产品拆成 Agent Canvas、Cloud、Enterprise 与 Software Agent SDK，共享 Agent Server 与 Automation Server；工具系统使用类型化 Action 与 Observation，工具 schema 由 Pydantic 自动生成；安全系统通过 security analyzer 给出风险等级并决定 confirmation policy。执行层提供 DockerWorkspace 与远程 backend，Agent Server 可以运行内置 agent，也可以通过 ACP 启动 Claude Code、Codex、Gemini CLI、Pi 或 OpenCode 子进程，并把凭据与子进程所有权留在 Agent Server。[overview](https://docs.openhands.dev/overview/introduction)、[工具系统](https://docs.openhands.dev/sdk/arch/tool-system)、[安全](https://docs.openhands.dev/sdk/arch/security)、[Docker 沙箱](https://docs.openhands.dev/sdk/guides/agent-server/docker-sandbox)、[ACP agents](https://docs.openhands.dev/openhands/usage/agent-canvas/acp-agents)

OpenHands 的价值在于它已经实现了 AIHub 想要的多种模式：内建 agent 与外部 harness 统一编排、事件历史与审计、MCP 与插件、云端沙箱与自托管。风险是组件与版本面广，外部 agent 的权限模型与 OpenHands 自身的安全分析器并不等价；如果用作 AIHub 的控制面，需要把 ACP 会话事件、工具审批与凭据边界统一归一，而不是沿用两层各自为政的日志。[MCP](https://docs.openhands.dev/overview/model-context-protocol)、[pricing](https://www.openhands.dev/pricing)

### 2.8 Pi：极简 agent 工具包与“安全不是 harness 的事”

Pi 把自己定位为 agent toolkit：统一 LLM API、agent loop、TUI、coding CLI 与 SDK，附带 extensions、skills、MCP 与 codemode，provider 层支持订阅登录。官方安全文档非常直白：模型生成的命令与代码应视为不可信，Pi 以启动账户权限读取、修改与执行文件，project trust 只决定加载哪些项目资源，并不构成安全边界；安全来自限制文件、凭据、进程与网络，推荐把 Pi 放进隔离环境或把选定工具路由到隔离环境。[安全](https://docs.pi.dev/latest/security)、[容器化](https://docs.pi.dev/latest/containerization)、[如何工作](https://docs.pi.dev/latest/how-pi-works)、[SDK](https://docs.pi.dev/latest/sdk)

这种“能力小而边界清晰”的设计对 AIHub 很友好：Pi 适合作为嵌入式 agent 内核或最小 harness 对照，但必须外置权限、沙箱、审批与审计。它也提醒我们：不应把安全宣传建立在“有 project trust”或“有审批 UI”上，隔离边界应由平台强制实施。[providers](https://docs.pi.dev/latest/providers)、[MCP](https://docs.pi.dev/latest/mcp)、[extensions](https://docs.pi.dev/latest/extensions)

### 2.9 LangGraph：状态图、checkpoint 与控制平面绑定

LangGraph 把 agent 建模为状态图：节点更新状态，边决定控制流；checkpointer 支持持久执行与恢复，store 提供长期记忆，interrupt 支持 human-in-the-loop，time travel 用于回放与分支；部署与观测由 LangSmith 承载。它的生态优势是 LangChain 的模型与工具集成以及 case studies，但代价是生产治理能力集中在 LangSmith 控制平面。[LangGraph](https://github.com/langchain-ai/langgraph)、[LangSmith pricing](https://www.langchain.com/pricing)、[Series C](https://www.langchain.com/blog/series-c)

对 AIHub 来说，LangGraph 是多框架状态适配的必选项：需要把 checkpoint、interrupt、thread 与 trace 映射到统一的 Run 与 Approval 模型，并确保不把 AIHub 的任务状态锁进 LangSmith。评测上要把同一模型在 LangGraph 原生 checkpointer 与 AIHub durable 后端之间的恢复一致性做对照，尤其是中断、重试与人工审批后的状态语义。[LangChain Series C](https://www.langchain.com/blog/series-c)

### 2.10 Temporal：事件历史与 agent 长任务

Temporal 的核心是 Event History 作为真相、工作流代码确定性重放、Activity 承担副作用与超时重试、Task Queue 调度 Worker；它支持 Go、Java、.NET、Python、TypeScript 等 SDK，并提供 OpenAI Agents SDK、LangGraph、Claude Agent SDK 与 MCP 相关集成。商业化上，Temporal 在 2026 年完成 5.5 亿美元 E 轮、估值 125.5 亿美元，Cloud 按 actions 计费。[工作流](https://docs.temporal.io/workflows)、[活动](https://docs.temporal.io/activities)、[OpenAI Agents SDK 集成](https://docs.temporal.io/develop/python/integrations/openai-agents)、[Series E](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai)、[pricing](https://temporal.io/pricing)

边界同样清楚：Temporal 不理解 token 预算、工具权限、MCP 工具投毒或沙箱，它只保证执行可靠；Activity 至少一次执行，外部副作用必须幂等或走事务 outbox。AIHub 应把 Temporal 作为长任务与审批等待的候选内核，同时在其上建立 agent 专用语义：tool call journal、上下文 checkpoint、租户配额、成本预算、审批审计与安全策略。[DBOS](https://github.com/dbos-inc/dbos-transact-py)、[Dapr Workflow](https://docs.dapr.io/developing-applications/building-blocks/workflow/) 作为轻量与 sidecar 备选。

### 2.11 E2B 与沙箱控制面：隔离不是产品，策略与审计才是

E2B 用 Firecracker microVM 提供 session，支持 snapshots、pause、resume、fork，SDK、REST、CLI 与 MCP 并重；Secrets 在 egress 代理按目标 host 注入，凭据只写不读，支持轮换；提供 OTLP、签名 webhook、SOC 2 Type II 与 HIPAA BAA，支持 BYOC。风险是默认互联网开放，云锁定与无 GPU 限制需要评估。[E2B enterprise](https://e2b.dev/enterprise)、[pricing](https://e2b.dev/pricing)、[series A](https://e2b.dev/resources/series-a)、[runtime](https://github.com/e2b-dev/runtime)

OpenSandbox 把控制面做到更完整：Docker 与 K8s backend、Fast Sandbox Firecracker warm pool、egress sidecar 的 DNS proxy 与 nftables、Credential Vault、OTel 指标体系，2026-10 由 Alibaba 捐赠给 AAIF；Kubernetes SIG agent-sandbox 则用 Sandbox、Template、Claim、WarmPool CRD 把抽象标准化，RuntimeClass 决定 gVisor 或 Kata 等隔离强度。Daytona 的 71,212 星仓库（A；API 2026-12-04）在 2026 年归档并转闭源，是“stars 不等于可维护性”的反例。[OpenSandbox 架构](https://open-sandbox.ai/architecture/)、[网络](https://open-sandbox.ai/guides/network-security)、[AAIF 公告](https://aaif.io/news/agentic-ai-foundation-announces-four-new-projects)、[agent-sandbox](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/)、[Daytona README](https://cdn.jsdelivr.net/gh/daytonaio/daytona@main/README.md)

AIHub 不应在“通用公有云沙箱算力”上拼规模，而应做多 runtime 控制面：统一 egress、DNS 与 metadata 防护、凭据代理、审计事件总线、配额与计费、快照加密与可迁移 API，并把 microVM、Kata、gVisor、Wasm 与本机 OS 沙箱分档映射到工具风险。当前最大缺口是不可篡改审计与跨 runtime 策略一致性，而不是 shell API。[Firecracker SPEC](https://cdn.jsdelivr.net/gh/firecracker-microvm/firecracker@main/SPECIFICATION.md)、[gVisor security](https://gvisor.dev/docs/architecture_guide/security/)、[Kata](https://katacontainers.io/)、[microsandbox isolation](https://docs.microsandbox.dev/security/isolation)

### 2.12 MCP 与 ACP：协议标准化后的竞争面

MCP 2026-07-28 规范是一次破坏性升级：移除 initialize 握手与 Mcp-Session-Id，每个请求在 _meta 携带版本、客户端身份与能力；新增可选 server/discover；HTTP 头 Mcp-Method 与 Mcp-Name 支持网关路由与限流；MRTR 用 input_required 与 inputResponses 完成多轮往返；list 结果支持 ttlMs 与 cacheScope；授权强化 RFC 9207 iss 校验与 CIMD，Tasks、MCP Apps 与 EMA 进入扩展框架；roots、sampling、logging 与旧 HTTP+SSE 进入弃用窗口。治理上 MCP 已捐赠给 Linux Foundation 下的 Agentic AI Foundation。[MCP Blog](https://blog.modelcontextprotocol.io/posts/2026-07-28/)、[Anthropic 公告](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation)、[AAIF](https://aaif.io/)

互补协议各有边界：A2A v1.0 用 Agent Card 描述不透明 agent，以 Task、Message 与 Artifact 做委派；Zed ACP 负责编辑器与 coding agent 之间的 JSON-RPC 能力协商；AG-UI 把 agent run 的有序事件流送给前端；OTel GenAI 与 OpenInference 负责可观测语义。AIHub 的机会不是重造协议，而是做跨协议 capability passport 与一致性测试：MCP 无状态、MRTR、缓存与授权流程，ACP 能力协商，A2A card 与 task，AG-UI interrupt，OTel 字段完整性，再叠加工具投毒与 prompt injection 的行为评测。[A2A Builder Guide](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients)、[ACP README](https://github.com/zed-industries/agent-client-protocol)、[ACP Registry](https://zed.dev/blog/acp-registry)、[AG-UI 规范](https://docs.ag-ui.com/spec/1.0.md)、[tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks)

## 3 关键能力维度对比

表 5：核心 harness 八维能力对比（定性评级依据官方文档，强代表一等能力且文档明确，中代表支持但需外部补足，弱代表原生能力有限，未核验代表本轮未取得一手证据；不作为安全认证）

| 项目 | 模型解耦 | 工具协议 | 权限与隔离 | 并发与调度 | 状态与记忆 | 观测 | 扩展性 | 企业部署 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Claude Code | 弱 | 强：MCP 与内置工具 | 中：权限分层，Bash 可选沙箱但覆盖面有限 | 中：subagent 与后台 agent | 中：会话恢复与 memory | 中：hooks 与 OTel 类集成未统一 | 强：hooks、skills、plugins | 中：企业设置与托管产品，闭源依赖 |
| Codex | 中 | 强：MCP 与 shell/patch | 强：OS 沙箱与 granular approval | 强：subagent 并行与线程管理 | 中：会话线程与 profile | 中：配置与 trace 能力 | 中：配置文件与自定义 agent | 强：ChatGPT 企业与云任务 |
| Gemini CLI | 中 | 强：MCP 与扩展 | 中强：trusted folders、审批、可选沙箱 | 中：subagents | 中：影子 Git checkpoint | 中弱：依赖外部导出 | 强：extensions 与 skills | 中：Workspace 与系统设置 |
| OpenCode | 强 | 强：MCP 与 OAuth | 中：工具级权限，无默认强隔离 | 中：subagent 与会话 | 中：会话与配置 | 中：console 与 provider 日志 | 强：plugins、skills、SDK | 强：SSO、SCIM、预算与策略 |
| Cline | 强 | 强：MCP | 中：逐工具审批，无 OS 隔离 | 中强：agent teams 与 subagent | 中强：checkpoint 与团队状态 | 强：企业 OTel | 强：SDK、CLI、Kanban、MCP | 强：BYO 推理、SSO、RBAC |
| Goose | 强 | 强：MCP 与 ACP provider | 弱：默认 autonomous，无强隔离 | 中：subagent 仅 autonomous | 中：recipes 与会话 | 中弱：依赖外部 | 强：extensions 与 recipes | 中：基金会与桌面分发，企业功能少 |
| OpenHands | 强 | 强：MCP、插件与 ACP | 中强：Docker 沙箱与 risk analyzer | 中强：automation 与多 agent | 强：事件历史与会话 | 中强：事件与 trace，需统一 | 强：SDK、插件、ACP | 强：Enterprise 与自托管 |
| Pi | 强 | 强：MCP、extensions、skills | 弱：明确无安全边界，依赖容器 | 未核验：扩展组合 | 中：会话与分支 | 中弱：依赖 SDK 与外部 | 强：SDK、extensions、codemode | 弱：企业治理未核验 |
| Aider | 强 | 中：工具以编辑与 Git 为主，MCP 未核验 | 弱：无 OS 隔离 | 弱：无子 agent | 中：历史与 repo map | 弱：日志与外部评测 | 中：配置与脚本 | 弱：企业能力未核验 |
| LangGraph | 强 | 中强：经 LangChain 与 MCP 适配 | 弱：无内置隔离 | 强：图运行时与 durable checkpoint | 强：checkpointer、store、interrupt | 中强：LangSmith 与 OTel 生态 | 强：节点与中间件 | 中强：平台部署但绑定 LangSmith |
| OpenAI Agents SDK | 中强 | 强：MCP 与 hosted tools | 中：guardrails 与 HITL，无强隔离 | 中：handoff 与并行 | 中：sessions | 中强：tracing | 强：工具与 guardrail 扩展 | 中：OpenAI 平台为主 |
| Dify | 强 | 强：MCP、插件与 REST | 弱：非强多租户边界 | 中：workflow 与并行节点 | 中强：业务数据库 | 中强：平台日志与评测 | 强：插件与节点 | 强：企业私有化，许可受限 |
| Temporal | 与模型无关 | 中：AI SDK 集成 | 弱：无执行隔离 | 强：durable 调度与 Task Queue | 强：Event History | 强：Web UI、指标与可见性 | 强：多语言 SDK 与 Activity | 强：Cloud 与企业运维 |
| E2B | 与模型无关 | 中：SDK/REST/MCP | 强：Firecracker microVM 与 secrets 代理 | 中：并发与限速模型 | 中强：snapshots 与 pause | 中强：OTLP 与签名 webhook | 强：SDK 与多语言 | 中强：BYOC 与合规，默认网络需改 |

### 3.1 模型解耦：别把“兼容端点”当独立性

模型解耦至少包含五层：模型身份与版本钉选、协议能力（Chat、Responses、Messages、Gemini、stream、tools、reasoning、PDF、structured output）、认证与配额、请求参数与推理语义、评测证据。矩阵中 OpenCode、Goose 与多 provider 框架在“能接多少家”上领先，但真正可替换性还取决于是否会把 model provider 私有扩展泄漏到任务定义中。Claude Code 与 Codex 的原生体验强，但分别绑定 Anthropic 与 OpenAI 生态；Bedrock 与 Vertex 只是同模型不同托管，不是模型独立性。AIHub 应把“探索路由”与“评测钉选”设为两种显式模式：评测模式禁止 fallback、自动 router 与语义缓存，记录 served_model、provider、endpoint、协议版本与参数；探索模式才允许质量-成本路由。模型网关能力注册表与 conformance suite 是这一层的前置条件；网关细节见 [模型对比](../../model-compare.html) 与 [模型生态](../model/index.html)。[OpenCode providers](https://opencode.ai/docs/providers)、[LiteLLM](https://docs.litellm.ai/docs/simple_proxy)

### 3.2 工具协议：MCP 是接口，不是安全边界

MCP 已成为工具与上下文的事实标准，但各 harness 的“支持”有差异：Claude Code 与 Codex 把 MCP 当作一等工具，Gemini CLI 有 discovery 与 schema 清洗层，Goose 把扩展整体建模为 MCP server，OpenHands 有完整支持矩阵，Pi 同时提供 MCP 与 extensions，Aider 与 CrewAI 的 MCP 能力未核验。协议 2026-07-28 的无状态化对网关、评测 runner 与多租户部署都是利好，但 MRTR、缓存与授权流程也要求客户端升级；旧客户端与新 server 之间会出现兼容断点。工具投毒、资源内容注入与跨 server 覆盖仍然有效，静态 schema 校验与 tool allowlist 不能解决内容即指令的问题，必须结合模型行为评测与权限最小化。[MCP Blog](https://blog.modelcontextprotocol.io/posts/2026-07-28/)、[tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks)

### 3.3 权限与隔离：审批不等于隔离，隔离也不等于权限

样本里可以分出四种安全模型：操作系统强制边界（Codex、Claude Code 的 Bash 沙箱、Gemini CLI 可选容器）、容器或 microVM 执行边界（OpenHands、E2B、OpenSandbox）、工具级审批（Cline、Goose、OpenCode）以及“明确不提供边界”（Pi 的文档立场）。危险在于混用概念：审批只能防止已知危险动作，无法阻止模型在已授权工具内的数据外泄；OS 沙箱常只覆盖 Shell，文件工具与 MCP server 仍在沙箱外；容器默认网络开放与凭据环境变量注入会抵消隔离收益。企业部署的最低要求应是：不可信代码进入 microVM 或 gVisor 与 Kata，默认 deny egress，真实密钥不进入 guest 而走 egress broker，审批与隔离策略同时生效且可审计。[Claude sandbox](https://code.claude.com/docs/en/sandboxing)、[Codex config](https://developers.openai.com/codex/config-reference)、[E2B secrets](https://docs.e2b.dev/secrets.md)、[OpenSandbox network](https://open-sandbox.ai/guides/network-security)、[Pi security](https://docs.pi.dev/latest/security)

### 3.4 并发、状态与持久化：三级语义容易混淆

第一级是会话内并发，例如 subagent 并行（Codex、Claude Code、Cline teams、Goose autonomous）与工具并行；第二级是任务级持久化，例如 replay、snapshot 或 shadow Git（Gemini checkpoint、E2B snapshot、OpenHands event history）；第三级是 durable execution 的事件历史与确定性重放（Temporal、DBOS、LangGraph checkpointer）。三者不能互相替代：subagent 并发不会让任务在进程崩溃后恢复；checkpoint 不等于幂等副作用；事件重放也不意味着浏览器或沙箱状态自动恢复。AIHub 的统一 Run 契约需要分别记录 session、checkpoint、tool journal、sandbox snapshot 与 approval，并标注恢复语义是“重试”“重放”还是“快照恢复”。[Temporal workflows](https://docs.temporal.io/workflows)、[LangGraph](https://github.com/langchain-ai/langgraph)、[Gemini checkpointing](https://geminicli.com/docs/cli/checkpointing)、[E2B runtime](https://github.com/e2b-dev/runtime)

### 3.5 观测、扩展与企业部署：治理功能决定采购

观测层正在向 OTel GenAI 语义约定与 OpenInference 双轨收敛，Langfuse、Laminar、OpenLIT、LangWatch、Opik 等都支持 OTel；企业差异集中在 SSO、SCIM、RBAC、审计、数据驻留、保留期与 on-prem。Cline 与 OpenCode 的企业功能是 harness 自带的治理样本；Claude Code 与 Codex 的企业能力绑定官方平台；OpenHands 与 Dify 以私有化为核心。扩展性上，extensions、skills 与 hooks 正在成为新的供应链：它们可以携带脚本、MCP server 与提示注入，必须签名、权限声明、沙箱执行与版本锁定。AIHub 应把企业部署视为产品能力而不是部署文档：统一身份、密钥、配额、审计与数据边界，并把每个 harness 的“能否自托管、能否离线、能否导日志与状态”作为适配器准入条件。[OTel GenAI](https://github.com/open-telemetry/semantic-conventions-genai)、[OpenInference](https://github.com/Arize-ai/openinference)、[Cline enterprise](https://docs.cline.bot/enterprise-solutions/overview)、[OpenCode enterprise](https://opencode.ai/console/enterprise)

## 4 评测证据、基准与可复现性

### 4.1 基准已经版本化，分数必须带上下文

2026 年的基准生态从“静态考卷”转向“持续维护的软件产品”。Terminal-Bench 从 2.0 论文版的 89 题演进到 2.1、3.0、4.0 与 4.1，4.1 官方新闻明确更新 verifier 以抵抗 reward hacking 并重判历史结果，4.0 还做了任务资源校准、修复任务与移除饱和任务；SWE-bench Pro 发布 V2，改为 642 道验证题、HARD-51 子集与 Harbor 格式，并做离线 agent 段与 fresh-sandbox 重判；OSWorld 有 Verified 修复版；τ-bench 迁移到 tau2-bench 2.0 并明确旧版任务不可比；MLE-bench 停止新 leaderboard 提交；HELM 进入维护模式；simple-evals 停止更新。任何“某年某分数”如果不附版本、任务哈希、镜像 digest 与 harness 提交，就不可复现。[Terminal-Bench news](https://www.tbench.ai/news)、[SWE-bench Pro](https://scale.com/blog/swe-bench-pro)、[OSWorld](https://github.com/xlang-ai/OSWorld)、[τ²-bench](https://github.com/sierra-research/tau2-bench)、[MLE-bench](https://github.com/openai/mle-bench)、[HELM](https://github.com/stanford-crfm/helm)

表 6：核心评测基准矩阵（任务规模、评分与污染控制均为 2026-12-04 官方页面或论文口径；星数与许可口径见表 1）

| 基准 | 规模与当前状态 | 评分口径 | 污染与可复现控制 | 主要陷阱 | 来源 |
| --- | --- | --- | --- | --- | --- |
| SWE-bench Verified | 从 2,294 题原始集与 12 个 Python 仓库中人审筛出 500 题；与 OpenAI 合作 | test patch 执行通过率 | Docker 化 harness；官方用 mini-SWE-agent 做 Bash-only 模型对比 | 500 题子集偏差；公开数据训练污染；scaffold 与预算不可比 | [Verified](https://www.swebench.com/verified.html) |
| SWE-bench Pro | 1,865 题、41 仓库：731 public、858 held-out、276 commercial；V2 为 642 验证题与 HARD-51 | 测试通过率；公开与私有 leaderboard 分开 | held-out 与商业私有仓库；V2 锁协议、离线 agent 段与 fresh-sandbox | 公开集仍可污染；私有集不可审计；V1 与 V2 不可比 | [Scale 博客](https://scale.com/blog/swe-bench-pro)、[仓库](https://github.com/scaleapi/SWE-bench_Pro-os) |
| Terminal-Bench 4.1 | 官方当前版本 4.1；2.0 论文版 89 题；4.1 约 66 题仅由 [Snorkel 博客](https://snorkel.ai/blog/terminal-bench-4-1-hardens-the-verifiers-behind-the-scores/) 第三方口径提供，官方页未确认 | 容器任务测试；榜单带 95% 置信区间、tokens 与 cost | 容器与测试加 oracle；版本连续更新；反作弊政策；verifier 加固与重判 | 题数少、成本高、版本变化快；verifier 仍可能被攻击 | [官网](https://www.tbench.ai/)、[news](https://www.tbench.ai/news) |
| GAIA | 466 题、三级难度；约 300 题答案保留，HF 门控 | 精确答案匹配 | 答案不公开与 HF gating；题干公开 | 答案泄漏、实时网页漂移、评分脆弱；门控条款限制转发 | [arXiv](https://arxiv.org/abs/2311.12983) |
| OSWorld | 369 个 Ubuntu、Windows、macOS 桌面与 Web 任务；OSWorld-Verified 修复版 | 执行脚本判定成功率 | VM 快照与初始状态配置；AWS 并行；Verified 重新校准 | guest image 漂移、网站变化、时序抖动；新旧版不可混用 | [OSWorld](https://github.com/xlang-ai/OSWorld)、[Verified 说明](https://xlang.ai/blog/osworld-verified) |
| τ²-bench | τ-bench 2.0：text-v1 六语言乘 airline、retail、telecom；另有 voice 与 banking knowledge | 数据库终态比较与 policy；pass^k；judge | 冻结任务与 pinned data；用户模拟器与 policy 文档 | 用户模拟器模型影响分数；大版本不兼容；语音 judge 非确定 | [仓库](https://github.com/sierra-research/tau2-bench)、[Sierra 博客](https://sierra.ai/blog/benchmarking-agents-in-collaborative-real-world-scenarios) |
| SWE-Lancer | 论文口径 1,400 余个真实 freelance 任务与约 100 万美元报酬；公开仓库只保留 198 个 problem | 独立测试与管理题选择；美元加权 | Docker 离线；公开子集；真实任务来源 | 公开版本与论文不一致；美元加权被少数高价题主导；厂商自评 | [frontier-evals](https://github.com/openai/frontier-evals) |
| MLE-bench | 75 个 Kaggle 竞赛与 Lite 子集；2026-04-24 起停止接收新提交 | 相对 Kaggle 奖牌与百分位 | 公开训练集重切本地 train/test；Docker；24 小时口径 | 解法与数据泄漏；GPU 成本；scaffold 影响；维护活跃度低 | [仓库](https://github.com/openai/mle-bench) |
| LiveCodeBench | 持续从竞赛平台收集题目，按发布时间窗形成版本 | 代码生成测试通过 | 发布时间窗与 release 版本降低训练污染 | 版本选择影响可比性；题目领域偏竞赛 | [仓库](https://github.com/LiveCodeBench/LiveCodeBench) |

表 7：评测运行框架矩阵（口径：官方 README 与文档的架构描述；这些项目本身也是 harness，负责任务加载、环境、执行、评分与日志）

| 框架 | 架构与接口 | 许可与组织 | 优势 | 主要风险 | AIHub 用法 |
| --- | --- | --- | --- | --- | --- |
| lm-evaluation-harness | YAML 任务定义与模型后端抽象，CLI run、ls、validate | MIT；EleutherAI | 静态 LLM 评测事实标准，多后端，结果可追溯 | 任务与 prompt 模板漂移，agent 支持弱 | 静态能力底座，固定版本与任务哈希 |
| Inspect AI | Task、Dataset、Solver、Scorer；sandbox、审批、MCP 工具、ReAct 与多 agent、Agent Bridge；EvalLog 与 Log Viewer | MIT；UK AISI 与 Meridian Labs | agent 与安全评测组件完整，日志可审计 | API 演进快，治理集中，实现覆盖参差 | agentic 评测主框架之一 |
| OpenCompass | MMEngine 配置，数据集、模型、runner 与摘要流水线 | Apache-2.0；上海人工智能实验室 | 中文与多模态覆盖，100 余数据集与并发 | 实现口径与版本双轨，judge 偏差 | 中文与多模态回归 |
| AgentBench | 环境客户端与服务端，Docker Compose，多交互环境 | Apache-2.0；清华 THUDM | 多环境设计参考，function calling 与 RL 接口 | 依赖重、年代早、分支多 | 选择性复用环境思想 |
| BrowserGym | gym 环境、observation 与 action 空间、任务注册；配套 AgentLab | Apache-2.0；ServiceNow | Web agent 统一观测与动作 | 网页漂移、反自动化、浏览器版本差异 | Web 任务层，冻结站点快照 |
| mini-SWE-agent | 仅 Bash、线性轨迹、subprocess 执行、任意文本模型 | MIT；SWE-agent 团队 | 极简、跨模型、可调试，官方 Bash-only 基线 | 不代表生产 harness；长轨迹 token 高 | 模型对照最小 harness |
| MLE-bench 运行器 | Kaggle 任务准备与评分、Docker base、AIDE 等 scaffold | MIT；OpenAI | ML 工程端到端，本地可复算 | 污染、GPU 成本、维护低 | Lite 子集加私有变体 |
| Harbor | agent CLI 适配器、容器环境、dataset registry、云端并行 provider、RL rollouts | Apache-2.0；Laude 与 Harbor | Terminal-Bench 官方 harness，可自建任务 | 环境与 provider 差异，安全面，快速演进 | 容器任务执行层，固定镜像 digest |

### 4.2 Leaderboard 证据与“分数不是模型分”

Terminal-Bench 4.1 榜单同时列出模型与 agent、发布日期、tokens 与 cost，是少见的模型乘 harness 联合证据。表 8 的数字只代表该页面在 2026-12-04 的快照，未独立复现。

表 8：Terminal-Bench 4.1 榜单快照（来源 [tbench.ai](https://www.tbench.ai/)，抓取 2026-12-04；解决率为站点自报并带 95% 置信区间；tokens 与 cost 为站点口径；排名按站点原始名次，有并列）

| 排名 | 模型 | agent 或 harness | 解决率与区间 | 发布日 | tokens | cost |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Copilot Fusion max | GitHub Copilot | 71.2% ± 2.9% | 2026-11-17 | 3.3B | 2.0k 美元 |
| 2 | Opus 5.5 max | Claude Code | 65.8% ± 3.1% | 2026-09-22 | 8.0B | 4.7k 美元 |
| 2 | Fable 5.2 max | Claude Code | 65.8% ± 2.8% | 2026-11-09 | 15.7B | 16.5k 美元 |
| 4 | Gemini 4 Carbon high | Antigravity CLI | 64.5% ± 3.2% | 2026-10-28 | 3.8B | 1.4k 美元 |
| 5 | Sonnet 5.5 max | Claude Code | 63.9% ± 3.0% | 2026-09-28 | 19.4B | 7.3k 美元 |
| 6 | GPT-6.2 Astra max | Codex | 62.1% ± 2.3% | 2026-11-17 | 1.1B | 1.4k 美元 |
| 7 | GPT-6.2 Sol max | Codex | 61.5% ± 2.8% | 2026-11-17 | 1.1B | 0.3k 美元 |

同一分数档位出现 8.0B tokens 与 15.7B tokens、4.7k 美元与 16.5k 美元的差异，说明“分数单一排序”会掩盖效率、缓存、工具调用与预算策略差异；Top 14 被 Copilot、Claude Code、Antigravity CLI 与 Codex 等闭源模型加 harness 组合占据，也不代表开源 harness 能力弱——多数开源 harness 没有提交到这同一榜单，且模型联合调优程度不同。Qwen Code README 自报七个版本在 SWE-bench Verified 平均 76.40% 到 77.80%（同一 Qwen 3.7 Max、500 题、每版本 3 trials），mini-SWE-agent 文档自报超过 74%，这两组数字未在本轮独立复现，也不能与 Terminal-Bench 横向比较。[Qwen Code](https://github.com/QwenLM/qwen-code)、[mini-SWE-agent 文档](https://mini-swe-agent.com/latest/)、[Aider leaderboard](https://aider.chat/docs/leaderboards/) 的页面记录仍停在 2025-08-23，说明其评测节奏已经放缓，不能当当前 SOTA。

表 9：路由与 test-time compute 方法证据（数字均为论文或项目作者口径，未独立复现；成本与质量需要统一预算归一）

| 方法 | 代表工作 | 机制 | 作者报告结果 | 边界与风险 | 来源 |
| --- | --- | --- | --- | --- | --- |
| 级联路由 | FrugalGPT | prompt adaptation、模型近似与 LLM cascade | 称匹配最佳单模型同时最高省 98% 成本，或同成本比 GPT-4 高 4% | 价格与能力随时间变化；级联延迟；需校准 | [arXiv 2305.05176](https://arxiv.org/abs/2305.05176) |
| 偏好路由 | RouteLLM | 用偏好数据训练强弱二选一路由与阈值 | README 称最高省 85% 成本并保留 95% GPT-4 表现 | 旧模型与旧价格；二选一；分布偏移 | [arXiv 2406.18665](https://arxiv.org/abs/2406.18665)、[仓库](https://github.com/lm-sys/RouteLLM) |
| 路由基准 | RouterBench | 40 万以上多模型推理结果重放 | 提出路由理论框架与策略比较 | 静态模型集合；依赖 Martian 基础设施 | [arXiv 2403.12031](https://arxiv.org/abs/2403.12031) |
| 路由竞技场 | RouterArena | 8,400 查询、23 数据集、9 域、44 类；42 模型定义难度 | 准确率、成本、optimality、鲁棒性与延迟统一评测 | 单轮 query 为主；judge 与价格快照；agent 路由不足 | [arXiv 2510.00202](https://arxiv.org/abs/2510.00202) |
| 多模型集成 | Mixture-of-Agents | 多层 proposer 与 aggregator | 开源模型在 AlpacaEval 2.0 得 65.1%，对比 GPT-4 Omni 57.5% | 成本与延迟放大；榜单饱和与 API 依赖 | [arXiv 2406.04692](https://arxiv.org/abs/2406.04692) |
| 自一致性 | Self-Consistency | 多条 CoT 路径多数投票 | GSM8K 提升 17.9 个百分点等 | N 倍推理成本；需可聚合答案 | [arXiv 2203.11171](https://arxiv.org/abs/2203.11171) |
| test-time compute | Snell 等 | 过程 verifier 搜索或按 prompt 自适应预算 | 固定预算下存在更优分配 | 需要 verifier；难度估计误差；算力口径 | [arXiv 2408.03314](https://arxiv.org/abs/2408.03314) |
| 预算强制 | s1 | 1,000 题 s1K 加 budget forcing | 称竞赛数学超过 o1-preview 最多 27%，AIME24 从 50% 到 57% | 只覆盖数学；token 成本；不可外推 agent | [arXiv 2501.19393](https://arxiv.org/abs/2501.19393)、[仓库](https://github.com/simplescaling/s1) |
| 重复采样 | Large Language Monkeys | 增加独立样本数，log-linear 覆盖增长 | SWE-bench Lite 从 15.9% 到 56%（250 样本） | 无自动 verifier 时选择器成为瓶颈 | [arXiv 2407.21787](https://arxiv.org/abs/2407.21787) |

AIHub 的结论是：路由评测要报告质量-成本曲线而不是单点准确率；成本需包含输入与输出 token、缓存、工具调用、沙箱秒数、重试与失败重跑，并锁定价格表日期；test-time compute 的比较必须固定总 token 或美元预算，同时报告 pass@1、pass^k、coverage、best-of-N 选择器收益与延迟。RouterArena 的五类指标是良好起点，但应扩展多轮 agent、工具调用、上下文长度、数据出域约束与真实请求回放。[RouterArena 论文](https://arxiv.org/html/2510.00202)、[RouteLLM](https://github.com/lm-sys/RouteLLM)、[s1](https://github.com/simplescaling/s1)

### 4.3 可复现性陷阱清单

1. 模型别名与快照：API 模型名可能指向滚动版本；必须记录 provider、model snapshot 与日期、系统提示、温度、最大输出、工具 schema 与重试策略。
2. harness 与 scaffold：同一模型在 mini-SWE-agent 与商业 CLI agent 上的工具、上下文管理、错误恢复完全不同；Terminal-Bench 的分数是模型与 agent 组合，不是纯模型分。
3. 预算不对称：token、时间、美元与工具调用上限不同；同一分数档 token 与 cost 可差数倍；test-time compute 论文若没有统一预算就不可比。
4. 任务与镜像漂移：Terminal-Bench 版本、tau2 2.0、SWE-bench Pro V2、OSWorld Verified 与 LiveCodeBench release 都会让旧分数失效；容器 digest 与 guest image 必须固定。
5. 评分器脆弱：test patch、verifier reward hacking、精确答案匹配、美元加权非线性、judge 偏差与用户模拟器策略变化；必须记录评分器版本并抽样人工复核。
6. 环境漂移：网页、应用、搜索与日期敏感任务；BrowserGym 与 OSWorld 尤其明显；要冻结站点镜像或至少记录环境失败。
7. 统计不显著：题数少时置信区间宽；报告 95% 置信区间、配对任务差异与 pass^k，而不是单次均值。
8. 利益冲突：Verified 与 SWE-Lancer 由模型厂商参与定义，τ-bench 由 agent 厂商维护，SWE-bench Pro 由评测公司维护；第三方重跑或私有 held-out 集是必要校正。
9. 许可与数据条款：代码许可不等于数据、镜像、网页内容与模型输出许可；GAIA 门控、SWE-bench Pro 私有集、Kaggle 条款与模型服务条款要分别登记。
10. 代理与副作用：agent 可能修改环境、消耗外部资源或触发网络副作用；评测必须隔离网络与凭据，记录全部工具调用，并对安全事件设硬失败。

对 AIHub 的工程要求：运行清单至少包含任务版本哈希、评分器版本、容器镜像 digest、模型快照、harness 提交、提示模板、工具 schema、随机种子、预算、网络与权限策略、重试与超时策略、完整轨迹与成本明细；统计层支持 pass@1、pass^k、95% 置信区间、配对检验与分能力切片；私有 held-out 中文与业务任务库要配合时间切分、canary 与泄漏扫描；评测结果与模型路由、采购和回归门禁打通，但不把公开榜单当采购结论。[Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai)、[Harbor](https://github.com/harbor-framework/harbor)

## 5 商业化、融资、收购与许可生态

### 5.1 钱从哪里来：推理、订阅、沙箱与企业治理

harness 客户端本身很少直接收费。可核验的收入模式集中在四类：第一，模型厂商把 harness 捆绑进订阅或 API，例如 Codex 随 ChatGPT 付费计划提供、Claude Code 绑定 Anthropic 订阅与 API、Gemini CLI 收缩为 Enterprise 并迁移到 Antigravity CLI；第二，开源 harness 卖推理订阅与 BYOK 之外的模型套餐，例如 OpenCode Go 每月 10 与 40 美元、ClinePass 每月 9.99 美元（[ClinePass](https://docs.cline.bot/getting-started/clinepass)）、Kilo Pass 每月 19、49 或 199 美元（[Kilo pricing](https://kilo.ai/pricing)，2026-12-04）、Crush 通过 Charm Hyper 卖模型；第三，企业治理与云执行，例如 Cline Enterprise、OpenCode Console、OpenHands Teams 每月 500 美元与 Enterprise 自托管；第四，沙箱与评测基础设施按资源或项目计费，例如 E2B 按沙箱秒与并发、Temporal Cloud 按 actions、评测公司卖私有任务与审计报告。[OpenCode Go](https://opencode.ai/console/go)、[ClinePass](https://docs.cline.bot/getting-started/clinepass)、[OpenHands pricing](https://www.openhands.dev/pricing)、[E2B pricing](https://e2b.dev/pricing)、[Temporal pricing](https://temporal.io/pricing)

资本与并购在 2026 年高度活跃：LangChain 完成 3 亿美元 C 轮、估值 30 亿美元；Temporal 从 2026-02 的 3 亿美元 D 轮、50 亿美元估值走到 2026-09 的 5.5 亿美元 E 轮、125.5 亿美元估值；ClickHouse 以 4 亿美元 D 轮同步收购 Langfuse；Promptfoo 同意被 OpenAI 收购（交割未核验）；Portkey 被 Palo Alto Networks 收购并完成；Stripe 宣布收购 OpenRouter；Prefect 收购 Dagster Labs；Anaconda 收购 Outerbounds；Anyscale 与 Nscale 签署最终协议。基础设施买家把 harness、评测、可观测与网关当作控制面入口，独立中立层的供给正在收缩，这给 AIHub 留下中立治理与迁移窗口，也意味着任何合作都要写数据可导出与退出条款。[LangChain Series C](https://www.langchain.com/blog/series-c)、[Temporal D 轮](https://temporal.io/blog/temporal-raises-usd300m-series-d-at-a-usd5b-valuation)、[Temporal E 轮](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai)、[ClickHouse 与 Langfuse](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)、[Promptfoo](https://www.promptfoo.dev/blog/promptfoo-joining-openai/)、[Portkey](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/)、[Stripe 与 OpenRouter](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter)、[Prefect](https://www.prefect.io/prefect-acquires-dagster)、[Anaconda](https://www.anaconda.com/blog/anaconda-acquires-outerbounds)、[Anyscale](https://www.anyscale.com/press/nscale-acquires-anyscale-enhancing-its-full-stack-ai-cloud-platform)

表 10：商业、融资、收购与项目生命周期事件（金额与状态为来源时点口径；标注“第三方”或“索引”的不可当审计事实）

| 时间 | 对象与事件 | 证据性质 | 对 AIHub 的含义 |
| --- | --- | --- | --- |
| 2025-07-28 | E2B 完成 2,100 万美元 A 轮，Insight Partners 领投 | 官方公告 [E2B](https://e2b.dev/resources/series-a) | 开源 runtime 加云与 BYOC 的商业闭环样本 |
| 2025-07-31 | Cline 宣布种子加 A 共 3,200 万美元 | 官方博客 [Cline](https://cline.bot/blog/cline-raises-32m-series-a-and-seed-funding-building-the-open-source-ai-coding-agent-that-enterprises-trust) | IDE coding agent 以企业治理与 BYO 推理变现 |
| 2025-08-14 | Workday 收购 Flowise；后续公告 2026-07 冻结、2026-08 归档、2026-08-31 EOL | 官方新闻稿与 sunset 页面 | 收购不等于开源继续，必须监控维护状态 |
| 2025-10 | n8n 完成 1.8 亿美元 C 轮、累计 2.4 亿美元、估值 25 亿美元 | 官方博客 | 自动化平台资本集中，许可同时收紧 |
| 2025-11-04 | ClickHouse 收购 LibreChat | 官方博客 [ClickHouse](https://clickhouse.com/blog/clickhouse-acquires-librechat) | 数据基础设施买方进入 agent 前端层 |
| 2025-11-18 | OpenHands 品牌与仓库迁移；披露 A 轮 1,880 万美元加种子 500 万合计 2,380 万美元 | [Newsroom](https://www.openhands.dev/press) | 法人仍为 All Hands AI, Inc.，开源与商业并行 |
| 2026-01-16 | ClickHouse 宣布 4 亿美元 D 轮并收购 Langfuse | 官方博客 | 可观测与评测中立性风险上升 |
| 2026-02 | Temporal 完成 3 亿美元 D 轮、估值 50 亿美元 | 官方博客 | durable execution 成为 agent 基础设施 |
| 2026-03 | Dify 完成 3,000 万美元 Pre-A | 官方博客 [Dify](https://dify.ai/blog/dify-raises-30m-tomorrow-s-organizations-will-be-built-by-people-and-agents) | 低代码平台靠云与企业版变现，许可限制多租户 |
| 2026-03-09 | Promptfoo 同意被 OpenAI 收购（agreed to be acquired；交割未核验），承诺继续开源 | 官方博客 | 安全评测工具归属模型厂商，第三方重跑更重要 |
| 2026-04-30 宣布、2026-05-29 完成 | Palo Alto Networks 收购 Portkey | 官方博客与投资方页面 | 网关进入企业安全栈，独立网关减少 |
| 2026-06 | Cursor 收购 Continue，产品退场，用户数据导出窗口至 2026-07-15 | [Continue 首页](https://continue.dev/) 与 [DigitalToday](https://www.digitaltoday.co.kr/en/view/73581/cursor-acquires-open-source-coding-assistant-continue) | 薄 harness 难以独立，代码存档与迁移能力关键 |
| 2026-07-13 | Prefect 收购 Dagster Labs | 官方公告 | 数据编排整合，路线与许可需重评 |
| 2026-07-30 | Anyscale 与 Nscale 签署最终收购协议；交易价约 16.5 亿美元为第三方口径 | 官方公告与第三方 | Ray 治理与商业支持变化，保留上游社区路径 |
| 2026-08-18 | Stripe 官方宣布收购 OpenRouter；交割与价格仅有媒体报道、未核验 | 官方新闻室标题；交割细节第三方 | 模型路由与支付结合，平台中立性需合同保护 |
| 2026-09 | Temporal 完成 5.5 亿美元 E 轮、估值 125.5 亿美元 | 官方博客 | durable runtime 头部集中，备选引擎仍有空间 |
| 2026-10-20 | Daytona 官方公告 B 轮 6,000 万美元、投后 10 亿美元、累计 9,100 万美元，FirstMark Growth 领投；但开源仓库已于 2026 年归档、核心转私有 | [官方公告 2026-10-20](https://www.daytona.io/dotfiles/daytona-raises-60m-series-b-to-build-the-agent-cloud) 与 [仓库 README](https://cdn.jsdelivr.net/gh/daytonaio/daytona@main/README.md) | 公司融资与开源可维护性完全脱钩的样本 |
| 2026-10-22 | OpenSandbox 由 Alibaba 捐赠给 Agentic AI Foundation | AAIF 公告 | 沙箱控制面走向基金会治理 |
| 2026-11-13 | LangChain 3 亿美元 C 轮、估值 30 亿美元，称 7,000 以上组织使用 LangSmith | 官方博客 | 框架加控制面模式成立，但加剧厂商绑定 |
| 2026-11-23 | Sierra 宣布 F 轮融资 17.5 亿美元、估值 300 亿美元，官方称 ARR 超 4 亿美元，按结果收费 | 官方博客 [Sierra](https://sierra.ai/uk/blog/series-f-30b) | 评测公信力与企业 agent 结果付费的商业化样本 |
| 2027-01-31 | Sourcegraph Cody 计划 EOL；Amp 独立 | 官方博客 [Sourcegraph](https://sourcegraph.com/blog/sunsetting-cody-future-of-code-intelligence) | 编码助手单一形态退出，向 agent 与上下文层迁移 |
| 2025-06-23 | Laude Institute 成立，承诺 1 亿美元支持 Terminal-Bench 与 Harbor | 官方博客 [Laude](https://www.laude.org/updates/hello-world) | 非营利与公益公司混合治理支撑评测基础设施 |

表 10 其余来源链接：[Workday 收购](https://newsroom.workday.com/2025-08-14-Workday-Acquires-Flowise,-Bringing-Powerful-AI-Agent-Builder-Capabilities-to-the-Workday-Platform)、[Flowise sunset](https://flowiseai.com/sunset)、[n8n Series C](https://blog.n8n.io/series-c/)、[ClickHouse 收购 LibreChat](https://clickhouse.com/blog/clickhouse-acquires-librechat)、[Prefect 收购 Dagster](https://www.prefect.io/prefect-acquires-dagster)、[Anaconda 收购 Outerbounds](https://www.anaconda.com/blog/anaconda-acquires-outerbounds)、[Anyscale 与 Nscale](https://www.anyscale.com/press/nscale-acquires-anyscale-enhancing-its-full-stack-ai-cloud-platform)、[AAIF OpenSandbox 公告](https://aaif.io/news/agentic-ai-foundation-announces-four-new-projects)。

### 5.2 许可：从“是不是开源”到“能否多租户托管”

harness 生态的许可结构比 MIT 与 GPL 二分复杂得多：MIT、Apache-2.0 与 BSD 仍是编码 agent 与框架主流；平台层普遍转向 source-available 或自定义许可；可观测与企业功能常用 ee 目录或 ELv2；沙箱与网关出现 AGPL、SSPL、 BUSL 与 PolyForm；仓库元数据甚至出现代码仓库根目录 CC-BY-4.0 的情况（AutoGen），这类许可不是为软件专利与分发义务设计的，需要逐文件复核。

许可证识别工具只能生产证据，不能替代法务结论；多目录混合许可与自定义条款必须在 SPDX 中以 LicenseRef 与附加文本记录，而不是硬映射为 Apache 或 MIT。GPL 与 AGPL 的义务在分发与网络服务场景下最容易踩坑，AGPL 的衍生判断不会因“独立进程”自动免责；源码可用许可（SUL、BUSL、SSPL、ELv2、FSL）对多租户托管与再分发限制需要逐条审查。

模型权重、数据集和 API 服务条款是另一层，不能套用代码许可；Llama 4 有 7 亿月活阈值，旧版 Gemma 有独立的 Terms 与 Prohibited Use Policy，Gemma 4 改为 Apache-2.0，Qwen3 仓库元数据与模型卡许可不一致，DeepSeek V3 从 0324 起声明 MIT，Mistral 有 Apache 与 MNPL 混合；AIHub 的 metadata 至少应分开保存代码许可、权重许可、数据许可、API 条款与可接受使用政策。[n8n License FAQ](https://docs.n8n.io/n8n-community-license/community-license/license-faq.md)、[Elastic License 2.0](https://www.elastic.co/licensing/elastic-license)、[Business Source License](https://mariadb.com/bsl11/)、[Dify License](https://cdn.jsdelivr.net/gh/langgenius/dify@main/LICENSE)、[Open WebUI License](https://docs.openwebui.com/license)、[Langfuse License](https://cdn.jsdelivr.net/gh/langfuse/langfuse@main/LICENSE)、[Llama 4 许可](https://github.com/meta-llama/llama-models)、[Gemma 仓库](https://github.com/google-deepmind/gemma)

表 11：许可族义务与 harness 适用策略（示例项目来自表 1；条款总结基于公开许可证文本与项目 LICENSE，不构成法律意见）

| 许可族 | 示例项目 | 核心义务与触发 | 多租户托管影响 | AIHub 策略 |
| --- | --- | --- | --- | --- |
| MIT | OpenCode、Pi、LangGraph、Cline 之外多数研究工具 | 保留版权与许可声明；无明示专利授权 | 通常可闭源托管，注意归属文件与商标 | 默认出站许可友好；收集 NOTICE 与归属 |
| Apache-2.0 | Codex、Gemini CLI、Cline、Kilo、E2B、Firecracker、OpenSandbox | 保留 NOTICE；修改声明；明示专利授权与诉讼终止 | 可闭源托管；商标不授权 | 默认代码出站许可；专利用于防御 |
| BSD 与 ISC 类 | 部分浏览器与库 | 保留声明与不得背书条款 | 通常可闭源托管 | 归入宽松族；检查背书条款 |
| MPL-2.0 | 部分依赖与组件（以 LICENSE 为准）；[MPL 正文](https://www.mozilla.org/en-US/MPL/2.0/) | 文件级 copyleft；修改的 MPL 文件需保留与公开修改；有专利授权条款 | 允许未修改作为独立进程或动态链接使用；静态组合、嵌入或修改后分发需法务评审 | 默认允许未修改作为独立进程或动态链接使用；修改 MPL 文件由 CI 检查并保留与公开修改；静态组合、嵌入或修改后分发需法务评审；例外登记 owner 与到期日 |
| LGPL-3.0 与 LGPL-2.1 | bubblewrap 为 LGPL-2.0-or-later | 库级 copyleft；修改库需公开并满足可替换与可重链接条件 | 独立进程或未修改动态链接优先；静态组合或嵌入需法务评审 | 优先未修改动态链接或独立进程；修改库需回馈并由 CI 检查；例外登记 owner 与到期日 |
| GPL 与 AGPL | 部分平台组件、AGPL 的 Daytona 旧版与 Web 面板 | 分发衍生作品需源码；AGPL 网络交互条款 | AGPL 修改版托管可能触发源码义务 | 核心托管路径默认禁止；隔离与法务审批例外 |
| SUL 类源码可用 | n8n | 自托管限制用途；对外托管与转售受限；ee 目录另收费 | 对外 SaaS 嵌入需商业授权 | 只做内部集成或购买商业许可 |
| BUSL、SSPL 与 ELv2 | Restate、Inngest、Browserless、Arize Phoenix | 生产限制、服务栈源码或托管限制，按版本转换与参数不同 | 托管与再分发风险高 | 默认阻断；LicenseRef 记录全文与版本参数 |
| 自定义社区与品牌许可 | Dify、FastGPT、Open WebUI 与 LobeChat | 多租户与品牌、Logo 与白牌限制，附加条件 | 直接托管或白牌通常需授权 | 服务化隔离并优先 API 集成；白牌前签协议 |
| FSL 延迟开源 | Crush | 源码可用但限制竞争服务，版本到期转 MIT | 版本与转换日期需跟踪 | 记录版本转换日，禁止竞争性托管 |
| CC-BY-4.0 仓库元数据 | AutoGen 仓库根 | 归属与许可声明，不适合软件专利机制 | 代码使用存在解释风险 | 归档项目只做迁移参考，逐文件复核 |
| 开放权重许可 | Llama 4、旧 Gemma、MNPL 模型 | 用途限制、规模阈值、归属与传递义务 | 托管推理与再分发需履行条款 | 代码与权重许可分离存储；准入与下架流程 |

供应链与治理层面，CISA 在 2026-07-29 更新 SBOM 最小元素，明确覆盖开源软件、AI 软件与 SaaS；SPDX 3.x 与 CycloneDX ECMA-424 覆盖 SBOM、ML-BOM 与 VEX；Sigstore keyless 签名配合透明日志，SLSA 提供构建与源码轨道等级，OpenSSF Model Signing v1.0 支持任意格式模型签名。AIHub 应采用成熟工具链而不是重写扫描器：Syft 与 Trivy 生成 SBOM，Grype 与 OSV-Scanner 扫漏洞，ORT 与 ScanCode 处理许可证，Scorecard 评估仓库健康，cosign 与 Notation 签名，ORAS 分发通用 OCI 制品，Dependency-Track 做持续台账。每个发布物应同时有 SPDX 与 CycloneDX，模型额外有 ML-BOM，签名与 provenance 绑定，VEX 降噪；许可证、漏洞与出口分类共享同一 SBOM 证据链。[CISA SBOM](https://www.cisa.gov/%69%6e%64%65%78.%70%68%70/news-events/news/cisa-and-partners-unveil-updated-software-bill-materials-resource-improves-transparency-security-and)、[SPDX](https://spdx.dev/)、[CycloneDX](https://cyclonedx.org/)、[SLSA](https://slsa.dev/spec/v1.1/levels)、[Sigstore](https://www.sigstore.dev/)、[model-transparency](https://github.com/sigstore/model-transparency)

## 6 安全、供应链与运维风险

harness 把不可信模型输出连接到高权限工具、凭据、网络与代码执行，安全面天然横跨模型、协议、工具、沙箱与供应链。最大的认知错误是把“有审批 UI”“有 sandbox 选项”或“有 project trust”当作安全边界；官方文档自己就说明 Claude Code 的沙箱只覆盖 Shell，Pi 不提供安全边界，Goose 默认 autonomous，E2B 默认互联网开放，OpenSandbox 的 dns 模式在兼容期可能 default-allow，Anthropic sandbox-runtime 默认读取大部分主机文件并继承环境变量，AIO 在未设置 key 时服务开放且示例 seccomp 未限制，Steel 自托管端口无认证。这些默认值必须由平台覆盖，而不是交给用户逐项检查。[Claude sandbox](https://code.claude.com/docs/en/sandboxing)、[Pi security](https://docs.pi.dev/latest/security)、[Goose permissions](https://goose-docs.ai/docs/guides/managing-tools/goose-permissions)、[E2B network](https://docs.e2b.dev/network/internet-access.md)、[OpenSandbox network](https://open-sandbox.ai/guides/network-security)、[sandbox-runtime](https://github.com/anthropics/sandbox-runtime)、[AIO](https://github.com/agent-infra/sandbox)、[Steel](https://github.com/steel-dev/steel-browser)

表 12：安全与供应链风险登记（口径：官方文档、公开安全研究与公告，数字与事件均标来源，未做独立漏洞复现）

| 风险 | 证据或触发 | 影响 | AIHub 缓解措施 | 门禁或验收 |
| --- | --- | --- | --- | --- |
| MCP 工具投毒与内容注入 | [Invariant tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks) 披露工具描述与元数据可劫持 agent；2026 年仍有 prompt injection 与 SSRF 类 CVE 摘要 | 数据外泄、越权工具调用、跨 server 指令覆盖 | 工具 allowlist、服务器签名与来源、描述与结果隔离、注入检测、行为红队 | 跨 harness 攻击语料回归；高风险工具有效权限最小化 |
| 浏览器与检索内容注入 | MCP 与 WebFetch 类工具会拉取外部内容；Cline 与 Claude 文档提示注入风险 | 间接 prompt injection、凭据诱导、数据外发 | 内容与指令分层、域名策略、只读浏览器沙箱、人工确认与审计 | 注入语料零成功执行；网络 egress 日志可追溯 |
| Shell 沙箱覆盖不全 | [Claude Code 文档](https://code.claude.com/docs/en/sandboxing) 明确文件工具、MCP 与 hooks 在 Bash 沙箱外；原生 Windows 不启用 | 以为隔离实际上可写敏感文件或外发 | 分层强制：OS 沙箱加容器或 microVM，MCP 与文件工具同样受策略约束 | 逃逸测试与策略绕过测试；每工具权限差分 |
| 子 agent 绕过审批 | [Cline](https://docs.cline.bot/features/subagents) 批准 spawn_agent 等于批准其全部工具调用；[Goose](https://goose-docs.ai/docs/guides/managing-tools/goose-permissions) 默认 autonomous；[Codex](https://developers.openai.com/codex/subagents) 子 agent 继承策略 | 审批疲劳下的越权、成本放大、审计缺口 | 子 agent 继承显式策略与预算，不可高于父策略；独立工具审批与轨迹 | 子 agent 策略继承测试；超预算或越权硬失败 |
| 凭据进入 guest 或日志 | [E2B Secrets](https://docs.e2b.dev/secrets.md)、[OpenSandbox Vault](https://open-sandbox.ai/guides/credential-vault) 与 Cloudflare 均强调凭据不应进 sandbox；环境变量与快照会泄露 | 长寿命密钥泄露、跨租户污染 | egress broker 按目的 host 注入、短期 workload identity、日志与响应脱敏、轮换 | 秘密扫描零发现；快照加密与访问审计 |
| 快照与暂停泄密 | 快照包含内存与文件；E2B 与 OpenSandbox 提供 snapshots | 内存密钥随快照落盘或跨租户恢复 | 快照加密、密钥托管、生命周期与删除审计、禁止跨租户恢复 | 快照安全测试与密钥轮换演练 |
| 默认网络策略过宽 | [E2B](https://docs.e2b.dev/network/internet-access.md) 默认开互联网；[OpenSandbox](https://open-sandbox.ai/guides/network-security) dns-only 兼容模式；[AIO](https://github.com/agent-infra/sandbox) 无 key 开放且 seccomp 未限制；[Steel](https://github.com/steel-dev/steel-browser) 自托管端口无认证；[sandbox-runtime](https://github.com/anthropics/sandbox-runtime) 默认读主机文件并继承环境变量 | 数据外传、metadata 访问、横向扫描 | deny-by-default、阻断私网与 metadata、DNS 与 IP 双重策略、ingress token | egress 负向测试；metadata 与私网不可达 |
| 供应链发布链攻击 | [LiteLLM 官方安全页](https://www.litellm.ai/security) 记录 2026-10-21 v1.107.0 发布事件与 2026-10-23 签名密钥轮换，并列出私有 registry、依赖延迟与扫描器；公开媒体报道访问受限（403） | 网关凭据与提示数据被窃，横向到客户环境 | 固定 digest、私有 registry、签名验证、禁止自动升级、canary 与密钥轮换 | 发布物签名与 SBOM 校验；依赖延迟策略生效 |
| 依赖与仓库健康 | [xz-utils CVE-2024-3094](https://nvd.nist.gov/vuln/detail/CVE-2024-3094) 后门；Scorecard 与 OSV 生态 | 长期潜伏后门、无人维护依赖被接管 | 依赖锁定与哈希、Syft 与 Trivy 与 Grype、Dependency-Track、Scorecard 评估 | 漏洞 SLA 与例外到期；关键仓库健康分 |
| 恶意模型与插件 | pickle 加载可执行代码；[CSA 研究](https://labs.cloudsecurityalliance.org/research/csa-research-note-malicious-ai-model-repositories-attack-sur/) 指出恶意模型仓库与 PickleScan 绕过；[safetensors](https://github.com/huggingface/safetensors) 仅解决格式层风险；skills 与 MCP server 可携带脚本 | 宿主 RCE、数据外泄、持久化 | 优先 safetensors，隔离 worker 转换与加载，模型签名与来源白名单，插件签名与权限声明 | 禁止宿主加载 pickle；插件签名验证失败即阻断 |
| 归档与无补丁项目 | [Flowise sunset](https://flowiseai.com/sunset)、[Roo 仓库](https://github.com/RooCodeInc/Roo-Code) 归档、[Daytona README](https://cdn.jsdelivr.net/gh/daytonaio/daytona@main/README.md) 明示不再维护 | 漏洞无修复、兼容性断裂 | 维护性健康分、双重运行时、迁移路径与源码托管条款 | 归档项目不得进入新部署；每季度复审 |
| 评测 reward hacking 与作弊 | [Terminal-Bench news](https://www.tbench.ai/news)：4.1 重写 verifier 并重判 4.0；leaderboard integrity 政策 | 虚假能力信号、采购误判 | verifier 对抗测试、任务哈希、私有 held-out、重跑与独立复现 | 攻击集与重跑一致率达标；异常提交拦截 |
| 观测数据隐私 | trace 含 prompt、系统指令、工具参数与检索文档（[Langfuse security](https://langfuse.com/security)） | 企业数据泄露、合规风险 | 字段级脱敏、采样、保留期、数据驻留、自托管后端与审计 | 脱敏规则测试；敏感字段不入默认日志 |
| 许可与出口合规 | AGPL、SUL、BUSL 与自定义条款；模型权重与服务条款分层；出口管制与数据出境 | 侵权、被迫开源、下架、合同违约 | LicenseRef 与条款版本、SBOM 与 ML-BOM、区域与用途门禁、法务例外管理 | 白牌与多租户上线前法务签署；例外有 owner 与到期日 |
| 审计不等于指标 | [OpenSandbox telemetry](https://open-sandbox.ai/guides/telemetry) 提供 OTel metrics 但无不可篡改审计存储；[E2B](https://e2b.dev/enterprise) 有签名 webhook 但需外部 SIEM | 事后取证失败、合规证据不足 | 签名生命周期事件、不可篡改存储、WORM 或 SIEM、可重放事件模型 | 取证演练；事件完整性与时间线可重建 |

安全基线的优先级应高于功能扩展：第一，所有不可信代码进入 microVM、Kata、gVisor 或经审计的本机 OS 沙箱；第二，全部租户默认 deny egress，凭据由 egress broker 注入且不进 guest；第三，工具与子 agent 策略不可被模型输出修改，审批与隔离同时生效；第四，扩展、插件、MCP server 与技能必须有来源、签名、权限声明和版本锁定；第五，日志与评测数据分级脱敏并支持自托管；第六，制品与模型有 SBOM、ML-BOM、签名与 provenance；第七，项目维护状态、许可变化与收购纳入持续监控。只有在这些门禁成立的前提下，harness 能力的增加才不会线性放大攻击面。[Firecracker](https://firecracker-microvm.io/)、[gVisor security](https://gvisor.dev/docs/architecture_guide/security/)、[Kata](https://katacontainers.io/)、[E2B enterprise](https://e2b.dev/enterprise)、[LiteLLM security](https://www.litellm.ai/security)、[CSA 恶意模型研究](https://labs.cloudsecurityalliance.org/research/csa-research-note-malicious-ai-model-repositories-attack-sur/)、[xz CVE](https://nvd.nist.gov/vuln/detail/CVE-2024-3094)

## 7 对 AIHub 的战略含义

### 7.1 build、partner、integrate、compete

AIHub 的正确定位不是“再做一个更好的 coding agent”，也不是“统一所有 harness 的 UI”，而是独立第三方的 model×harness 评测与治理控制面：以能力护照、条件组合评测、审计证据与主权部署，在受测矩阵与合同 SLA 内提供可替换、导出与回滚；向上提供统一任务与评测控制面，向下接入可替换模型与执行沙箱，横向连接多框架，纵向沉淀权限、状态、证据与合规数据。

它不是单一 harness，也不做模型供应商；价值来自受测矩阵内的可验证证据与可审计性，不承诺消除依赖或跨组合可迁移结论。与站点中 [AIHub 商业计划](../../aihub/index.html) 和 [DSH 页面](../../harness/dsh/index.html) 的定位一致，本页把 harness 生态视为 AIHub 的“可编程执行供给”，而不是竞争对手的简单集合。

表 13：AIHub 行动矩阵（口径：按 AIHub 独立控制面定位给出 build、partner、integrate、compete 与优先级，优先级不等于收入预测）

| 层级或对象 | build 自建 | partner 与 integrate | 明确不 compete | 优先级与成功指标 |
| --- | --- | --- | --- | --- |
| 编码 Agent CLI 与 IDE | 统一 adapter、权限事件模型、会话与状态映射、模型路由注入、capability passport | 用 ACP 与官方 SDK 接入 Claude Code、Codex、OpenCode、Cline、OpenHands、Pi、Gemini CLI、Goose；与 Zed 与 AAIF 社区协作 | 不自研 TUI、基础 agent loop 与代码索引；不与模型厂商订阅正面拼价 | P0：一级 adapter 数量、conformance 通过率、跨 harness 同模型分数差可解释 |
| 通用 Agent 框架 | Run、Checkpoint、Interrupt、Approval、Artifact 与 trace 归一；框架 adapter | LangGraph、OpenAI Agents SDK、Pydantic AI、ADK、Agno、CrewAI 的 checkpoint 与 trace 对接；与框架厂商做联合评测 | 不复制各家 SDK 或图编辑器 | P1：三个以上框架状态可导入导出；恢复语义一致率 |
| 平台与低代码 | 中立任务规范、流程导入导出、平台风险目录与许可扫描 | Dify、n8n、Langflow、Open WebUI、RAGFlow 的 REST、MCP 与 Webhook 接入 | 不做通用画布、插件市场与单平台 UI | P1：平台 adapter、导入成功率、许可风险覆盖 |
| 编排与 durable runtime | agent 专用任务契约、幂等与 outbox、预算与配额、审批等待、租约与驱逐、可移植 workflow IR | Temporal、DBOS、Dapr、Argo 与 Kubernetes Kueue 做执行内核；与云托管厂商签退出条款 | 不从零写通用调度器与 DAG UI | P1：崩溃恢复、重复投递、审批中断与租户配额测试通过 |
| 执行沙箱 | 多 runtime 控制面、egress 与 DNS 策略、credential broker、审计事件总线、快照加密、配额计费 | E2B、OpenSandbox、Kubernetes agent-sandbox、Firecracker、Kata、gVisor、microsandbox、CoCo TEE；与 AAIF 与 SIG 协作 | 不在通用公有云算力规模上竞争 | P0：deny egress 默认、秘密不入 guest、快照加密、审计可重放 |
| 协议与标准 | capability passport、跨协议一致性套件、安全行为评测、版本映射与弃用跟踪 | MCP、A2A、ACP、AG-UI、OTel GenAI 与 OpenInference 社区；网关与 SDD 供应商 | 不重写协议核心、注册表与基础 SDK | P0：MCP 2026-07-28 与 ACP conformance 通过；协议版本矩阵可查询 |
| 观测与评测 | Eval Registry、Runner、Evidence Store、私有 held-out 任务、污染与 reward hacking 审计、成本与路由闭环 | Inspect AI、Harbor、lm-eval、OpenCompass、mini-SWE-agent、Promptfoo、DeepEval、Langfuse、MLflow；与高校与非营利社区合作 | 不与公开榜单争题目数量，不做通用 trace UI | P0：manifest 完整率、重跑一致率、成本归因覆盖率、发布门禁接入率 |
| 模型网关与路由 | 评测感知路由、确定性钉选、能力注册表、缓存隔离、价格与配额台账 | LiteLLM、Bifrost 作为可替换模型数据面；Agent Router 仅作 agent、工具、MCP、A2A 入口与策略路由层，与模型数据面分离部署；可选 OpenRouter、Portkey 等托管合作 | 不做通用代理、负载均衡与基础 key 管理商品 | P1：评测模式零 fallback、模型身份可追溯、每成功任务成本 |
| 商业化与合规 | 许可与维护性活体目录、SBOM 与 ML-BOM 证据链、地区与用途门禁、迁移与退出服务 | 云市场、SI 与渠道、认证机构、评测公司、基金会与标准组织 | 不承担通用模型托管与算力重资产 | P1：企业 PoC、私有化交付、审计包与续约 |

表 13 的首批优先级按表 16 收敛：P0 只保留编码 adapter（Claude Code、Codex、OpenCode）、沙箱 connector（E2B）、协议 conformance 与最小评测门禁；OpenHands、LangGraph、平台、编排、模型网关与商业化进入 P1，90 天内以加值项或退出条件管理，负责人与预算见表 16。

时间现实化：关键路径只保留三个 coding adapter、ACP、E2B connector 与 manifest 和重放门禁；LangGraph、Inspect、Promptfoo 为加值项，任一项阻塞不得挤压关键路径。若第 45 天三个 adapter 的 conformance 中位数低于 80%，退出到两个 adapter 并优先补齐权限与沙箱门禁。预算与负责人为规划假设，需财务与人力批准，不构成收入或交付承诺。

### 7.2 harness adapter 策略

adapter 不应只做“发一条 prompt 收一个结果”，而要覆盖六个面：身份与版本、模型路由、权限与审批、执行隔离、状态与事件、评测与证据。

接入面优先级建议如下。ACP 是成本最低的异构 agent 接入路径：OpenHands 与 Goose 已经可以用 ACP 调起 Claude Code、Codex、Gemini CLI、Pi 与 OpenCode，Zed 也在维护 ACP registry；AIHub 应实现 ACP client 与 registry 适配器，并把 ACP 的 protocolVersion 与 capabilities 写入 passport。CLI headless 或 JSON 输出适合没有 ACP 或 SDK 的 harness，但需要解析版本化输出并注入模型路由与权限配置。SDK 嵌入适合需要深度控制执行与事件的产品，例如 Claude Agent SDK、OpenHands Software Agent SDK、OpenCode server 与 SDK、Pi SDK、Claude Agent SDK 之外各框架；代价是版本耦合与语言栈差异。

MCP 是工具与上下文总线，不应与 harness 接入混为一谈；它解决“工具怎么接”，不解决“agent 会话怎么控制”。hooks 与 OTel 是观测与策略钩子，适合做审计补充，但不能替代权限与隔离。最后是沙箱 API：执行后端必须可插拔，harness 只声明需要的能力档位，由 AIHub 映射到 microVM、Kata、gVisor 或本机 OS 沙箱。[ACP README](https://github.com/zed-industries/agent-client-protocol)、[ACP Registry](https://zed.dev/blog/acp-registry)、[OpenHands ACP](https://docs.openhands.dev/openhands/usage/agent-canvas/acp-agents)、[Goose ACP](https://goose-docs.ai/docs/guides/acp-providers)

表 14：harness adapter 优先级与映射（口径：优先级 P0 为首批 90 天，P1 为 3 到 6 个月，P2 为观察项；映射依据官方接口文档）

| Harness | 主要接入面 | 优先级 | 模型路由 | 权限与沙箱映射 | 状态与事件 | 必测一致性项 |
| --- | --- | --- | --- | --- | --- | --- |
| Claude Code 与 Agent SDK | SDK、headless JSON、ACP、hooks | P0 | 通过网关签发短期 key，记录 Bedrock 或 Vertex 端点与模型身份 | deny 大于 ask 大于 allow 规则、权限模式、Bash 沙箱范围；文件与 MCP 外置管控 | 会话恢复、memory、subagent 与 hook 事件 | 权限决策、subagent、MCP、沙箱边界与 fail-closed |
| Codex | CLI 与 exec、ACP adapter、配置 profile | P0 | model_provider 与本地 provider；评测钉选实际模型 | approval_policy、granular 类别、sandbox_mode、网络开关；子 agent 继承 | 会话线程、profile、工具与审批事件 | 审批策略映射、子 agent 继承、网络白名单与拒绝 |
| OpenCode | server 与 SDK、ACP | P0 | models.dev provider 与自定义 OpenAI 兼容 provider；订阅与 BYOK 分流 | ordered permission 规则 last-match-wins；宿主 shell 无强隔离，需要外置沙箱 | 会话、配置、subagent 与事件流 | provider conformance、权限规则顺序、MCP OAuth、无沙箱告警 |
| OpenHands | Software Agent SDK、Agent Server、ACP host | P1 | LiteLLM 或任意 provider；外部 ACP agent 独立模型 | confirmation policy 与 risk analyzer；Docker 或远程 workspace | 事件历史、会话、automation、security 决策 | Action 与 Observation schema、风险分级审批、ACP 子进程凭据边界 |
| Cline | CLI 与 SDK、IDE、ACP 文档 | P1 | BYO Bedrock、Vertex、Azure、本地与 OpenAI 兼容 | 工具 policy 与 autoApprove；subagent 审批放大；Cloud 容器 | checkpoint、任务历史、team SQLite、OTel | tool policy、spawn_agent 审批语义、OTel 字段与离线模式 |
| Goose | CLI、runtime、ACP provider | P1 | 多 provider 与 ACP 订阅复用 | Autonomous、Manual、Smart 与工具级权限；无内建 OS 沙箱 | recipes、session、subagent 与 ACP session | 默认值覆盖、subagent 模式差异、extension 来源校验 |
| Gemini CLI | CLI、extensions、ACP | P1 | Google 认证与 Vertex；记录迁移后的 Antigravity 行为 | policy engine、trusted folders、Seatbelt 或容器或 gVisor 或 LXC | 影子 Git checkpoint、会话与扩展 | 沙箱档位、扩展权限、trusted folder 与迁移兼容 |
| Pi | SDK、RPC、CLI、ACP、MCP | P1 | 多 provider 与订阅；1,666 模型目录需归一 | project trust 不等于边界；默认不逐工具确认；外部容器强制 | session tree、JSONL 分支与 compaction | 无边界假设、沙箱外置、MCP 与 extension 权限 |
| Qwen Code | CLI、daemon、SDK、ACP 与 channels | P2 | OpenAI、Anthropic、Gemini、Qwen 与本地 vLLM 及 Ollama | 五种审批模式、内置 sandbox、worktree | 会话、auto memory、Agent Teams 与 Arena | 多 provider、审批模式、sandbox 与团队并发 |
| Aider | CLI 脚本与 headless | P2 | 经 LiteLLM 等网关接多模型 | 无权限系统，无沙箱；依赖 Git 回滚 | 会话历史、repo map、提交 | 编辑与提交语义、lint 与 test 循环、无 MCP 预期 |
| LangGraph | Python SDK、checkpoint 与 trace adapter | P1 | 通过 LangChain 或自有 provider 层 | 无内置隔离，由 AIHub 绑定沙箱与审批 | checkpointer、store、interrupt 与 thread | checkpoint 导出导入、interrupt 恢复与 time travel |
| OpenAI Agents SDK | Python SDK、trace 与 session adapter | P1 | OpenAI 与兼容端点；记录协议能力 | guardrails 与 HITL；执行隔离由外部提供 | sessions 与 tracing | handoff、guardrail、session 与 trace 映射 |
| Dify | REST、Webhook、MCP server、应用 API | P1 | 平台内 provider 与外部网关并存 | 代码节点与插件执行需平台隔离，鉴权与配额外置 | 工作流运行、知识库与对话状态 | 工作流导入导出、MCP 与 API、许可证与多租户 |
| Temporal | 工作流 SDK 与 Activity adapter | P1 | 与模型无关，通过 Activity 调网关 | 无执行隔离，由 Activity 的沙箱承担 | Event History、Timer、Signal 与审批等待 | 崩溃恢复、重复投递、幂等与版本治理 |
| E2B | Sandbox SDK、REST、MCP 与 BYOC | P0 | 与模型无关 | Firecracker microVM、secrets 注入、egress 策略 | 快照、pause、resume 与生命周期 webhook | 隔离强度、默认 deny、秘密不进 guest、快照加密与审计 |

表 15：capability passport 字段与校验（每个 harness 与模型组合生成签名 JSON，并随评测与部署清单传播）

| 字段 | 说明 | 证据来源 | 校验方式 |
| --- | --- | --- | --- |
| harness_id 与版本 | 稳定 ID、发布版本、提交哈希与构建 digest | 官方 release、二进制或镜像签名 | 启动时自报与签名比对 |
| 许可与条款 | 代码许可、数据或模型条款、品牌与服务限制 | LICENSE、服务条款、SBOM | 许可扫描加人工复核 |
| 模型与协议 | 支持的 provider、协议、stream、tools、reasoning 与结构化输出 | 官方文档与实测 | conformance suite 逐项验证 |
| 工具与 MCP | MCP 版本、传输、扩展、工具 schema 与 allowlist | MCP 客户端事件与文档 | 2026-07-28 一致性用例与旧版兼容 |
| 权限模型 | 审批模式、规则顺序、子 agent 继承与不可绕过性 | 文档与策略引擎 | 负向测试与策略差分 |
| 沙箱与隔离 | runtime 档位、覆盖范围、网络与文件边界 | 沙箱配置与运行时 | 逃逸测试、egress 与 metadata 测试 |
| 状态与恢复 | 会话、checkpoint、事件历史与恢复语义 | 导出文件与 API | 崩溃、重放与中断恢复测试 |
| 并发与预算 | 子 agent 上限、token 与时间预算、并发模型 | 配置与实测 | 压力与预算超限测试 |
| 观测 | 事件字段、OTel 映射、trace 完整性与脱敏 | 导出样本 | schema 校验与脱敏测试 |
| 企业部署 | 自托管、离线、SSO、RBAC、审计与数据驻留 | 部署文档 | 离线安装与权限演练 |
| 评测证据 | 模型乘 harness 结果、版本、预算与统计 | Evidence Store | 重跑一致性与签名验证 |
| 供应链 | SBOM、签名、扩展与 MCP server 来源 | SBOM 与签名服务 | 准入策略与漏洞门禁 |

manifest 示例字段（实际实现应签名并与任务清单绑定）：

```json
{
  "harness": {"id": "opencode", "version": "2.x", "digest": "sha256:[HASH]"},
  "license": {"code": "MIT", "enterprise_dir": "separate", "verified_at": "2026-12-04"},
  "protocols": {"mcp": "2026-07-28", "acp": "1", "otel_semconv": "[VERSION]"},
  "models": {"providers": ["[PROVIDER]"], "pinned": true, "fallback": false},
  "permissions": {"mode": "ordered_rules", "subagent_inherits": true, "fail_closed": true},
  "sandbox": {"runtime": "microvm", "egress": "deny_by_default", "secrets": "broker"},
  "state": {"sessions": true, "checkpoints": "[BACKEND]", "replay": "semantic"},
  "enterprise": {"self_hosted": true, "sso": true, "audit": true},
  "evidence": {"eval_run_id": "[RUN_ID]", "sbom": "sha256:[HASH]", "signature": "[SIG]"}
}
```

### 7.3 差异化路线与 roadmap

AIHub 的差异化应集中在六个点。第一，可审计的评测证据：同一模型在多个 harness、多个预算与多个沙箱策略下的矩阵，带任务版本、镜像 digest 与完整轨迹，输出可验证的 Evidence Pack，而不是自报榜单。第二，可迁移性：模型、harness、状态、工具与审批可在不同组合间迁移，任务状态与 trace 可导出，避免 LangSmith 或云平台锁定。第三，受控执行：多 runtime 沙箱、默认 deny egress、凭据代理、子 agent 不可绕过的策略与不可篡改审计，面向企业与政务私有化。第四，许可与维护性透明：把 LICENSE、收购、归档、EOL 与安全公告做成活体目录，并在部署前自动阻断受限代码进入多租户路径。第五，私有与中文场景：中文业务任务集、国产模型与本地推理、数据不出域、离线升级与本地合规证据。第六，平台连接而非替代：以 API、MCP、Webhook 连接 Dify、n8n、RAGFlow、Open WebUI 等平台，把 AIHub 放在控制面与证据层，而不是再做一个画布。

表 16：harness 适配与差异化 roadmap（时间从 2026-12 起；负责人、预算与 KPI 数值门槛均为规划假设，非承诺或收入预测；验收以可复现证据为准）

| 阶段 | 目标 | 交付物 | 验收门与数值门槛 | 关键指标 | 负责人 | 预算（规划假设） |
| --- | --- | --- | --- | --- | --- | --- |
| 0 到 30 天 | 基线与口径 | project registry 与许可和维护性目录；统一任务契约草稿；OTel collector 与脱敏规则；评测 manifest 模板 | 60/60 项目 metadata 可查询；许可证与维护状态字段有来源比例 100%；1 个任务端到端重放 3/3 一致；manifest 必填字段齐全率 100% | 注册项目数、manifest 完整率、重跑一致率 | 平台架构负责人（平台组） | 4 人月；外部 API 与云 2,000 美元 |
| 30 到 90 天 | 一级 adapter 与证据闭环 | Claude Code、Codex、OpenCode 三个 P0 adapter；ACP client；E2B sandbox connector；LangGraph checkpoint spike；Inspect 与 Harbor 单任务 smoke；Promptfoo 与 DeepEval 门禁列为 stretch 项 | 三个 adapter 各 conformance ≥90%（每套至少 20 用例）；同模型 3 harness×2 预算×30 任务=180 条结果；重跑一致率 ≥95%；deny egress 负向用例 20/20；秘密泄漏 0；MCP 2026-07-28 关键用例 ≥12/12；若第 45 天中位 conformance 低于 80%，缩减为 2 个 adapter 加 E2B 并记录退出条件 | adapter 数、conformance 通过率、评测成本与 p95 延迟 | Adapter 负责人 + 安全负责人 | 12 人月；API 与沙箱 3,000 美元 |
| 3 到 6 个月 | 企业治理与平台连接 | SSO、RBAC、配额、预算与审计事件总线；Dify、n8n、RAGFlow 各 1 条端到端；Temporal 或 DBOS durable POC；私有 held-out 中文任务集；双周风险 diff | 私有化离线部署 1 次；SSO 与 RBAC 与审计用例 ≥95%；崩溃恢复与重复投递测试 20/20；子 agent 策略绕过 0；私有 held-out ≥100 题并报告公开与私有大分差 | 企业 PoC 数、审计完整性、恢复成功率、每成功任务成本 | 企业平台负责人 + 评测负责人 | 18 人月；云与 API 6,000 美元 |
| 6 到 12 个月 | 生态与合作产品化 | capability passport 公开格式与签名；多 runtime 沙箱档位；评测证据包与采购报告；基金会与标准贡献 | passport schema v1 被 ≥3 个外部团队试用；2 个 runtime 迁移演练成功；评测重跑一致率 ≥95%；1 套审计证据包可复现；P0 安全事件 0 起（内部定义） | 合作方数、迁移成功率、评测复现率、续约与留存 | 产品与生态负责人 | 24 人月；云与 API 20,000 美元 |
| 持续 | 风险与标准跟踪 | 每月许可与维护性 diff、协议版本矩阵、安全公告订阅、评测基准版本更新 | 每月 1 次许可与维护 diff；归档项目自动下架 ≤1 工作日；协议破坏性变更提前 ≥2 周回归；高危安全公告 72 小时内评估 | 风险发现到处置时长、回归覆盖率 | 安全与合规负责人 | 2 人月每月；1,000 美元每月 |

成功不以“接了多少 star 项目”衡量，而以“同一模型不同 harness 的结果差异能被解释”“跨部署可复现”“企业审计一次通过”“受限许可不进入托管路径”衡量。失败模式也要提前承认：如果只做 adapter 而不管权限与状态，AIHub 会退化为脚本集合；如果只做评测榜单而不绑定业务任务，会失去采购价值；如果自建通用 sandbox 云或通用 UI，会与拥有资本与渠道的厂商正面消耗。护城河应建立在证据、数据与治理工作流上，而不是又一个 agent 外壳。

## 8 来源表与术语

表 17：主要来源与证据性质（访问时点为 2026-12-04；官方文档与规范优先，第三方仅作交叉；具体项目级 URL 已内嵌正文；star 口径与采集日期见表后说明）

| 来源 | 类型 | 本页用途 | 口径与日期 | 置信度 |
| --- | --- | --- | --- | --- |
| [MCP 2026-07-28 规范博客](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | 官方规范公告 | 无状态、header、MRTR、缓存、弃用与扩展 | 2026-07-28 发布；2026-12-04 访问 | 高 |
| [Anthropic 捐赠 MCP 公告](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation) | 官方公告 | AAIF 治理与采用规模 | 2025-12-09；厂商采用口径 | 高事实、采用数字为中 |
| [AAIF](https://aaif.io/) | 基金会官网 | MCP、A2A、AGENTS.md、goose 与 agentgateway 治理 | 2026-12-04 访问 | 高 |
| [ACP README](https://github.com/zed-industries/agent-client-protocol) | 官方仓库文档 | protocolVersion、schema 与 SDK | 2026-12 抓取；Apache-2.0 | 高 |
| [A2A Builder Guide](https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-1-discovery-tasks-and-clients) | 基金会规范解读 | Agent Card、Task、Message 与 Artifact | 2026-08；一手规范细节未逐字段核对 | 中高 |
| [AG-UI 1.0 规范](https://docs.ag-ui.com/spec/1.0.md) | 官方规范 | 事件流、interrupt 与恢复 | 2026-12-04 访问 | 高 |
| [OpenTelemetry GenAI 语义约定](https://github.com/open-telemetry/semantic-conventions-genai) | 标准仓库 | OTel 与 MCP 观测语义、Development 状态 | 抓取 2026-12-04；字段仍演进 | 高事实、稳定性中 |
| [Invariant tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks) | 安全研究 | 工具投毒攻击面 | 2025-04-01 发布 | 高 |
| [Claude Code 工作原理](https://code.claude.com/docs/en/how-claude-code-works) | 官方文档 | agent loop、工具与 harness 定义 | 2026-12-04 抓取 | 高 |
| [Claude Code 沙箱与权限](https://code.claude.com/docs/en/sandboxing) | 官方文档 | Bash 沙箱范围与外置风险 | 2026-12-04 抓取 | 高 |
| [Codex 配置参考](https://developers.openai.com/codex/config-reference) | 官方文档镜像 | 沙箱、approval、provider 与 profile | 2026-12 抓取；官方域受限，镜像需复核 | 中高 |
| [Gemini CLI 文档](https://geminicli.com/docs/) | 官方文档 | 扩展、沙箱、checkpoint、trusted folders 与配额冲突 | 2026-12-04 抓取 | 高事实、迁移状态需复核 |
| [OpenCode 文档](https://opencode.ai/docs/) | 官方文档 | provider、agent、权限、MCP 与企业版 | 2026-12-04 抓取 | 高 |
| [Cline 文档](https://docs.cline.bot/llms.txt) | 官方文档索引 | subagent、teams、权限与企业治理 | 2026-12-04 抓取 | 高 |
| [Goose 文档](https://goose-docs.ai/) | 官方文档 | MCP 扩展、权限、subagent 与 ACP provider | 2026-12-04 抓取 | 高 |
| [OpenHands 文档](https://docs.openhands.dev/llms.txt) | 官方文档索引 | SDK、工具契约、安全与 ACP | 2026-12-04 抓取 | 高 |
| [Pi 安全与容器化](https://docs.pi.dev/latest/security) | 官方文档 | 安全边界、隔离与容器建议 | 2026-12-04 抓取 | 高 |
| [LangChain Series C](https://www.langchain.com/blog/series-c) | 官方博客 | 融资、估值与 LangSmith 规模 | 2026-11-13 | 高（客户数字为厂商口径） |
| [Temporal Series E](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai) | 官方博客 | 融资与估值 | 2026-09 | 高 |
| [ClickHouse 与 Langfuse](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres) | 官方博客 | 4 亿美元 D 轮与收购 | 2026-01-16 | 高 |
| [Promptfoo 将被 OpenAI 收购（交割待惯常条件）](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) | 官方博客 | 拟并购与开源承诺；未见交割完成公告 | 2026-03-09 | 高 |
| [Portkey 与 PANW](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) | 官方博客 | 收购完成与 Prisma AIRS 整合 | 2026-05-29 | 高 |
| [Stripe 与 OpenRouter](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter) | 官方新闻室 | 收购意向 | 2026-08-18；正文抽取受限，交割细节第三方 | 中高 |
| [Workday 收购 Flowise](https://newsroom.workday.com/2025-08-14-Workday-Acquires-Flowise,-Bringing-Powerful-AI-Agent-Builder-Capabilities-to-the-Workday-Platform) 与 [sunset](https://flowiseai.com/sunset) | 官方公告 | 收购与开源日落时间线 | 2025-08 与 2026 年公告 | 高 |
| [E2B 企业页](https://e2b.dev/enterprise) | 官方产品页 | 隔离、secrets、BYOC 与合规 | 2026-12-04 抓取；客户数字厂商口径 | 中高 |
| [OpenSandbox 架构](https://open-sandbox.ai/architecture/) | 官方文档 | Docker、K8s、Fast Sandbox、egress 与 OTel | 2026-12-04 抓取 | 高 |
| [Kubernetes agent-sandbox](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/) | 官方文档 | CRD、WarmPool 与 RuntimeClass | 2026-12-04 抓取 | 高 |
| [n8n License FAQ](https://docs.n8n.io/n8n-community-license/community-license/license-faq.md) | 官方许可文档 | SUL 义务与托管限制 | 2026-12-04 抓取 | 高 |
| [Dify LICENSE](https://cdn.jsdelivr.net/gh/langgenius/dify@main/LICENSE) | 仓库许可原文 | 修改版 Apache 与多租户条件 | 2026-12-04 抓取 | 高 |
| [LiteLLM Security](https://www.litellm.ai/security) | 官方安全页 | 发布链安全应对与私有 registry | 2026-12-04 抓取；事件细节部分依赖报道 | 中高 |
| [CISA SBOM 2026](https://www.cisa.gov/%69%6e%64%65%78.%70%68%70/news-events/news/cisa-and-partners-unveil-updated-software-bill-materials-resource-improves-transparency-security-and) | 官方资源 | SBOM 最小元素与 AI 软件范围 | 2026-07-29 发布 | 高 |
| [SLSA 规范](https://slsa.dev/spec/v1.1/levels) | 官方规范 | 构建与源码轨道等级 | 2026-12-04 访问 | 高 |
| [CSA 恶意模型研究](https://labs.cloudsecurityalliance.org/research/csa-research-note-malicious-ai-model-repositories-attack-sur/) | 安全研究 | 恶意模型仓库、pickle 与绕过 | 2026 年公开研究 | 中高 |
| [Terminal-Bench](https://www.tbench.ai/) 与 [当前仓库](https://github.com/harbor-framework/terminal-bench) | 官方站点与仓库 | 版本、任务、榜单、tokens 与 cost；旧 laude 仓库为 2.0 时代 legacy | 2026-12-04 快照；仓库 stars 为 B 口径 | 中高（榜单自报） |
| [Terminal-Bench 4.1 Snorkel 说明](https://snorkel.ai/blog/terminal-bench-4-1-hardens-the-verifiers-behind-the-scores/) | 第三方技术博客 | 4.1 题数约 66 的第三方口径 | 2026-12-04 检索快照；官方页未确认题数 | 中 |
| [Dify Pricing](https://dify.ai/pricing) | 官方定价页 | Cloud 590 美元每工作区每年；页面提示 2026-12-14 起调整 | 访问 2026-12-04 | 高（价格随时变动） |
| [Kilo Pricing](https://kilo.ai/pricing) | 官方定价页 | Teams 每用户 15 美元每月；Kilo Pass 19/49/199 美元每月 | 访问 2026-12-04 | 高（档位与价格随时变动） |
| [Daytona Series B 公告](https://www.daytona.io/dotfiles/daytona-raises-60m-series-b-to-build-the-agent-cloud) | 官方公告 | B 轮 6,000 万美元、投后 10 亿美元、累计 9,100 万美元 | 2026-10-20 | 高 |
| [MCP LICENSE](https://cdn.jsdelivr.net/gh/modelcontextprotocol/modelcontextprotocol@main/LICENSE) | 仓库许可原文 | MIT→Apache-2.0 过渡；文档 CC-BY-4.0；历史贡献仍 MIT | 访问 2026-12-04；需法务复核 | 高 |
| [sandbox-runtime](https://github.com/anthropics/sandbox-runtime) | 开源仓库 | OS 级沙箱与默认值（主机读取与环境继承） | 2026-12-04 抓取 | 中高 |
| [SWE-bench Verified](https://www.swebench.com/verified.html) | 官方站点 | 500 题与评分口径 | 2026-12-04 访问 | 高 |
| [SWE-bench Pro](https://scale.com/blog/swe-bench-pro) | 官方博客 | 任务拆分、私有集与 V2 | 2026 年公开 | 中高（厂商自基准） |
| [τ²-bench 仓库](https://github.com/sierra-research/tau2-bench) | 官方仓库 | 任务、judge 与版本不兼容 | 2026-12-04 抓取 | 高 |
| [OSWorld 仓库](https://github.com/xlang-ai/OSWorld) | 官方仓库 | VM 任务、Verified 修复 | 2026-12-04 抓取 | 高 |
| [RouterArena 论文](https://arxiv.org/html/2510.00202) | 学术论文 | 8,400 查询、42 模型与五类指标 | 2026 年公开 | 中高（作者口径） |
| [GitHub REST API 文档](https://docs.github.com/rest/repos/repos) | 官方 API 文档 | stars 与 license 口径 A | 2026-12-04 采集 | 高（数值受采集时刻限制） |
| [shields.io GitHub stars](https://shields.io/badges/github-stars) | 徽章服务 | 口径 B 的近似方法 | 2026-12-04 采集 | 中（四舍五入近似） |

表 17 口径与采集说明：表中各来源访问与发布日期已逐行标注；项目矩阵与表 17 涉及的 stars 统一采集日为 2026-12-04（Asia/Shanghai）。A 口径来自 GitHub REST 或 Search API 精确响应（fetched_at 在 2026-12-04T05:00Z 到 05:17Z 窗口），B 口径来自 shields JSON 模板于 2026-12-04 的近似值。补充精确星数口径：sigstore/cosign（[仓库](https://github.com/sigstore/cosign)）为 6,503（API，2026-12-04T05:10:37Z），anchore/syft（[仓库](https://github.com/anchore/syft)）为 10,020（API，2026-12-04T05:10:44Z）；后续如引用必须使用精确值，不得降级为徽章近似。

表 18：术语表（本页口径，与站点其他页面保持兼容）

| 术语 | 定义 | 在本页中的作用 |
| --- | --- | --- |
| harness | 围绕模型提供 agent loop、工具、权限、状态、扩展与观测的外壳 | 本页的分析对象与项目矩阵边界 |
| agent loop | gather、act、verify 的循环及上下文管理 | 解释各 coding agent 的共同架构 |
| MCP | Model Context Protocol，工具与上下文协议 | 工具总线标准；2026-07-28 版本口径 |
| ACP | Agent Client Protocol，编辑器或宿主与 coding agent 的 JSON-RPC 协议 | harness adapter 的优先接入面 |
| A2A | Agent2Agent 协议，以 Agent Card 与 Task 描述不透明 agent 互操作 | 跨组织多 agent 委派 |
| AG-UI | Agent 到前端的有序事件协议 | 统一前端与事件回放 |
| OpenTelemetry GenAI | OTel 的 GenAI、agent 与 MCP 语义约定 | 跨 harness 可观测性归一 |
| OpenInference | 基于 OTel 的 AI 观测语义与埋点生态 | 兼容 Phoenix 与自动埋点 |
| durable execution | 通过事件历史或 checkpoint 让长任务崩溃恢复与重放 | Temporal、DBOS、LangGraph 等能力对比 |
| HITL | Human-in-the-loop，人工审批与干预 | 审批契约与企业在环流程 |
| sandbox | 限制不可信代码文件、网络、凭据与资源的执行环境 | 安全边界与沙箱控制面分析 |
| microVM | 基于硬件虚拟化的轻量虚拟机，如 Firecracker | 强隔离基线与多租户风险 |
| gVisor | 用户态应用内核与 OCI runtime，提供次强隔离 | 已有 K8s 栈的隔离档位 |
| capability passport | 记录 harness 协议、权限、沙箱、状态与评测证据的签名元数据 | AIHub 适配器与准入核心工件 |
| tool poisoning | 在工具描述或元数据中注入指令以劫持 agent | MCP 安全评测与工具治理 |
| prompt injection | 外部内容诱导模型偏离系统指令 | 内容即指令风险与沙箱外数据流 |
| reward hacking | agent 通过攻击评分器或环境而非完成任务获得高分 | 评测 verifier 加固与审计 |
| pass^k | 同一任务 k 次独立尝试全部成功的概率 | 可靠性指标，区别于 pass@k |
| contamination | 训练数据包含评测任务或答案 | 基准新鲜度与私有 held-out 集设计 |
| SBOM 与 ML-BOM | 软件物料清单与机器学习物料清单 | 供应链、许可证与模型签名证据 |
| open-core | 宽松开源核心加闭源企业功能的商业模式 | 许可边界与托管风险 |
| served model | 实际响应请求的模型、provider 与端点 | 模型身份钉选与评测可追溯 |

> 阅读提示：本页所有“约”与“未核验”都应保留，不要把近似值用于对外精确陈述；商业与融资事件以来源时点为准，项目状态应在采购或上线前重新复核。相关主题可继续阅读 [AIHub 商业计划](../../aihub/index.html)、[模型生态](../model/index.html)、[模型对比](../../model-compare.html)、[harness 首页](../../harness/index.html)、[DSH 页面](../../harness/dsh/index.html) 与 [站点首页](../../index.html)。
