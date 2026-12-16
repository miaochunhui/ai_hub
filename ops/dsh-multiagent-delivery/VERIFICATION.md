# DSH/AIHub 候选模块验证摘要

验证日期：2026-12-16。范围：AIHub 集成候选的安装、构建、最小功能、持久化/重试、人工审批、策略、观测和评测路径。**未接真实模型/凭据；未做生产部署；未做多级 AIHub 端到端交付时延 benchmark。**

本文件是公开可读的结果摘要；原始测试脚本/venv/日志/镜像不进入本仓。测试环境统一使用 Python 3.12（多数现代 agent 框架要求 ≥3.11；系统 Python 3.10 不满足），Node 24、Docker、Go 1.26 用于对应模块。

## 1. 执行/持久引擎

表 1：执行引擎验证结果（口径：本地 dev/隔离 Docker；未做生产 HA/性能）。

| 模块 | 版本 | 判定 | 已验证 | 限制/注意 |
|---|---|---|---|---|
| Temporal | temporalio 1.38.0；Server 1.32.3 | **PASS** | dev server + workflow/activity 完成；重启 server 后仍可查 | 本地 dev 规模；未验证 HA/吞吐 |
| Hatchet | CLI 0.123.4；hatchet-sdk 2.1.1 | **PASS** | 本地 Docker/Postgres；echo、flaky retry、durable sleep；worker SIGKILL 后恢复（invocation_count=2、memo 复用）；重启持久化 | CLI `server start` 使用自定义端口时自检仍请求 localhost:8888（rc=1）；用 SDK 显式 endpoint/TLS none 后通过 |
| Conductor | conductor-python 2.1.0；镜像 3.34.12 | **PASS**（重启未测） | 本地 Docker；echo + flaky retry workflow 完成 | Java/镜像较重；重启持久化未测 |

## 2. Agent/图框架

表 2：agent 框架深度验证（口径：Python 3.12，本地 fake/stub 模型；无真实 LLM）。

| 模块 | 版本 | 判定 | 已验证 | 限制 |
|---|---|---|---|---|
| LangGraph | 1.3.3；checkpoint-sqlite 3.2.0 | **PASS** | SQLite checkpoint 跨 3 进程恢复；interrupt 批准/拒绝；时间旅行 | 未验证 Postgres/强杀崩溃一致性 |
| Microsoft Agent Framework | 1.28.0 | **PASS** | 跨进程 FileCheckpoint；fan-out/fan-in、条件边、request_info 人工恢复 | 新仓库成熟度需观察；外部存储未测 |
| Google ADK | 2.16.1 | **PASS** | 嵌套 SequentialAgent（fake BaseLlm）；SQLite session 跨进程续聊 | SequentialAgent 有弃用提示；fake usage 告警 |
| CrewAI | 1.15.52 | **PASS** | FakeLLM 触发工具调用返回 42；双 agent/双 task context 传递 | 未测 delegation/真实模型 |
| OpenAI Agents SDK | 0.27.0 | **PASS** | 本地 Chat Completions stub；handoff 与 handoff items；input guardrail 拦截/放行 | 未测 Responses API、真实 provider、trace 导出 |

## 3. Harness / Meta-harness

表 3：harness 候选验证（口径：安装/构建/CLI/最小运行；无真实模型/凭据）。

| 模块 | 版本/commit | 判定 | 已验证 | 限制 |
|---|---|---|---|---|
| DSH | 0.3.0-rc.2；GitHub HEAD 5cbf6b8d614020bb10f4c1343b0f26c61a40767f | **PASS**（安装/CLI） | 版本一致；389 个 @deepseek-ai 包；subagent/workflow/approval/goal/schedule/agent-team/compaction/plan-mode 存在 | developer preview；未接真实模型做端到端；需固定 digest |
| OpenHands Software Agent SDK | 1.71.1；commit 9df2299e7174e7cd527bfb5e42c96ee18d3a0584 | **PASS** | uv sync 199 依赖；TestLLM/local stub 驱动 Conversation/terminal；Agent Server health/OpenAPI 200 | 3 个测试错误源于环境已有 `/tmp/hello.py` 权限冲突；离线需 LITELLM_LOCAL_MODEL_COST_MAP=True |
| SWE-agent | 1.1.0；tag commit 0f3acafacabc0def8cc76b4e48acb4b6cf302cb9 | **PASS** | editable 安装 119 包；import/CLI；25 tests passed、2 xfailed | Docker/slow/真实模型未跑；swe-rex 版本高于推荐值 |
| Hive | commit c2b074727bdee6899c8697157dd4341b527202f1 | **PASS**（构建+治理测试） | Go 构建；budget/approval 9 tests；scheduler/tracker；toolapprove/hooks | 完整服务需 GitHub/repo/agent/model 配置，未启动端到端 |
| LoopForge | commit d648d89a97225a319d6bc458a2bf252781ef7201 | **PARTIAL** | 前端 685 tests PASS；Go 构建；MySQL+API 健康检查/109 表 | Go 单测 18 失败（Chromium/lease/SOP/本地化/browser stream）；Docker Compose 因 registry 网络阻塞 |
| Omnigent | 0.27.0.dev0；commit e7c44e7c1ca56f0c75e6848561f59ea56e0ee6bb | **PASS**（配置/服务层） | uv/pnpm 构建；CLI/import；28 harness id；5 YAML + 原生 spec 解析；policy/budget；server `/health` | 未跑完整 agent turn/各 harness 后端 |
| Paperclip / Multica | 静态（MIT/带附加条件 Apache） | **PARTIAL** | 依赖/清单/源码检查 | 未安装/启动服务；不作为核心默认依赖 |

## 4. 治理/观测/评测

表 4：治理/观测/评测验证结果。

| 模块 | 版本 | 判定 | 已验证 | 限制/注意 |
|---|---|---|---|---|
| Microsoft Agent Governance Toolkit | 4.1.0 | **PASS**（25/25） | 可信 IntentManager 审批/拒绝/过期/跨 agent/伪造参数/TrustRoot/RBAC/审计/脱敏/escalation | **未知策略名对非全局审批动作可能 fail-open**；采用前必须修补/包装 |
| OpenTelemetry | 1.46.1 | **PASS**（19/19） | 本地 OTLP/HTTP protobuf 接收；父子 span/属性/事件/状态；console exporter | 未测外网 collector/gRPC |
| Langfuse SDK | 5.3.0 | **PASS**（43/43） | 本地兼容 stub 收到 OTLP gzip 4 spans；认证/脱敏/usage/cost/scores；禁用 tracing 零请求 | 未部署服务/真实认证 |
| Inspect AI | 0.3.297 | **PASS**（21/21） | 3 个本地任务；选择器/limit/epochs/日志读取；mockllm | 仅 mockllm；无内置任务（轮子不含） |
| SWE-bench | 5.0.2 | **PASS**（最小本地 12/12；真实镜像 BLOCKED） | Verified 500 行数据解析；合成 testbed 上 gold=1/wrong=0 | 真实仓库镜像因 Docker daemon 无代理拉取超时；完整评估需预加载镜像 |
| Arize Phoenix | 23.0.0 | **SKIP** | 仅元数据（ELv2、85 依赖） | 不进入核心默认依赖 |

## 5. 关键缺口/结论

- **已验证可用**：Temporal、Hatchet、Conductor（本地）、LangGraph、MSAF、ADK、CrewAI、OpenAI Agents、DSH（CLI）、OpenHands SDK、SWE-agent、Hive（构建/治理测试）、Omnigent（配置/服务）、AGT（需修 fail-open）、OTel、Langfuse SDK、Inspect、SWE-bench（最小本地）。
- **不能宣称可用**：LoopForge（Go 测试/Docker 未全绿）、Paperclip/Multica（未构建启动）、Phoenix（许可/未测）；DSH/OpenHands/SWE-agent/Omnigent 未做真实模型端到端。
- **集成必修**：AGT 未知策略 fail-open；Hatchet CLI 自定义端口缺陷；LoopForge Go 测试/registry；SWE-bench Docker 镜像缓存/代理；Python 3.12 环境；OpenHands 离线 cost map 环境变量。
- **仍未验证**：多级 AIHub 控制面串联、真实模型端到端、HEFT/oracle 交付时延 A/B、预算/lease/fencing/审批故障注入、生产运维/吞吐。
- 结论：模块层已有足够证据做下一步集成选型；不要把本摘要当作多级 AIHub 已实现或已缩短交付时间的证据。
