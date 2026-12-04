---
title: model
lead: 模型层、网关、路由、推理引擎与模型生态深度调研：以 2026-12-04 公开证据盘点 61 个去重项目、协议兼容、成本路由、部署硬件、许可供应链、市场资本与 AIHub 标准建议。
description: 2026-12-04 模型网关、推理与生态调研：61 项目矩阵、协议兼容矩阵、路由与评测可复现性、推理显存与国产芯片、权重许可与供应链、市场规模三档估算、AIHub 模型注册与评测闭环标准建议。
asof: 2026-12-04
---

## 1 调研范围、方法与证据口径

本文是 AIHub 模型层深度调研，覆盖模型网关与路由器、推理引擎与 serving 运行时、集群编排与 KV 数据层、模型仓库与制品格式、SDK 兼容层、评测与可观测、embedding/rerank、开源与国产模型生态八个方向，综合了 2026-12-04 当天八路并行的公开网络调研，事实以各项目仓库、官方 README/License、官方定价与文档页以及公开报道交叉核验，跨来源冲突取更可信公开来源并在正文标注口径。相关页面见 [模型对比页](../../model-compare.html)、[AI harness 调研](../harness/index.html)、[AIHub 商业计划](../../aihub/index.html)。

数据口径分为四档。第一档是 GitHub API 精确值：stars、forks、license、language、pushed_at 来自 api.github.com 在 2026-12-04T05:00Z 至 05:20Z 窗口内的成功响应，表中写具体数字并标"API"。第二档是 shields.io 徽章近似值：由于共享出口匿名 GitHub API 配额在调查中耗尽（core remaining=0，reset 约 2026-12-04T05:58:35Z），部分项目只能取徽章四舍五入值，表中写"≈64k（shields）"之类并标"徽章"，它们不是精确现值。第三档是 commits atom 最后提交时间，标"ATOM"。第四档是"未核验"：本轮公开页面抓取失败、403/404/timeout 或资料未覆盖，不猜测。许可证默认指仓库代码许可证；模型权重许可、数据集许可与 API 服务条款分开处理，见第 9 节。所有价格、融资与市场规模均为公开页面或报道口径，市场估算明确写出公式、假设与三档区间，不把自估写成事实。

星标口径统一如下：标"API"者为 GitHub API 精确响应（抓取窗 2026-12-04，正文引用同此日期）；徽章近似值的统一口径：数值来自 Shields.io GitHub stars badge JSON https://img.shields.io/github/stars/OWNER/REPO.json，2026-12-04，四舍五入（OWNER/REPO 取同表 repo 链接或工具名列对应仓库），非精确现值；正文、表 2、表 14、表 17 的徽章值均适用此口径，关键行附 badge JSON 链接。

本轮存在若干相互冲突或容易误传的事实，统一处理如下。MindIE 的第三方资料在 2026-06 仍标"Proprietary"，但 Ascend/MindIE-Motor 与 MindIE-LLM 官方 LICENSE 原文已是木兰宽松许可证第 2 版（Mulan PSL v2），本文以官方仓库原文为准，同时提示 CANN/驱动等运行时仍闭源。ModelScope 规模有三种口径：官方 2026-03 为 2,500 万用户、17 万开源模型，D2L 教材 2026-11 为超过 28 万模型，另有二手报道 12 万，本文分别标注不合并。Hugging Face 被 Nvidia 收购的说法来自 2026-09 媒体报道（约 129.3 亿美元），截至材料时点未见完成公告，按"报道、推进中"处理；更早还有 2026-08 "接洽约 130 亿美元估值"的未确认报道。Ollama、SGLang 等融资多为 403 页面下的检索摘要或权威二手报道，均标"报道"。性能方面不引用跨口径第三方吞吐表，只在自建固定模型、硬件、精度、并发口径下讨论方法。

证据边界：只使用公开可访问页面与 GitHub API/徽章/README/LICENSE 原文；不包含任何内部路径、内部服务、凭据或未公开数据。外部链接全部为 https；本地链接只指向站点既有页面。首轮失败与未核验项保留在第 13 节表 28，不把失败改写成成功。

表 1：模型层分类地图（9 类；口径：按 AIHub"模型接入数据面 + 评测证据控制面"职责归类，类别可交叉，核心矩阵按主类别去重；代表项目仅列举不构成市场全集）

| 层/类别 | 解决的问题 | 代表项目或平台 | 主要接口/协议 | AIHub 定位 |
|---|---|---|---|---|
| 模型网关/路由器 | 多 provider 适配、路由、回退、限额、成本归因 | LiteLLM、Portkey、Bifrost、new-api、OpenRouter、vLLM Semantic Router | OpenAI Chat/Responses、Anthropic Messages、Gemini；virtual key、usage、trace | 可替换的模型接入数据面；AIHub 自建策略与台账，不在通用代理层竞争 |
| 推理引擎/serving 运行时 | 高吞吐推理、显存管理、并行与量化 | vLLM、SGLang、LMDeploy、TensorRT-LLM、MindIE-LLM | OpenAI 兼容、Anthropic Messages、gRPC；PagedAttention/continuous batching | 标准化 worker 镜像与版本锁定；不自研内核 |
| 集群编排与 KV 数据层 | PD 分离、KV 感知路由、扩缩容、前缀复用 | Dynamo、MindIE-Motor、LMCache、vLLM production-stack | K8s CRD、指标、KV 共享接口 | 大客户集群与信创场景的候选组件 |
| 模型服务/仓库与制品格式 | 目录、下载、权重与模板、格式安全 | Hugging Face Hub、transformers、ModelScope、Ollama library、safetensors/GGUF/ONNX | HfApi、ModelScope REST、config.json、tokenizer.json、chat_template | canonical 模型注册表与 conformance gate |
| SDK/兼容层 | 应用侧统一调用与多语言接入 | LiteLLM SDK、aisuite、Vercel AI SDK、OpenAI Agents SDK | Python/TypeScript 统一 Chat Completions/Responses | harness 适配器与兼容性测试的一端 |
| 评测/基准 | 模型能力、安全与回归证据 | lm-evaluation-harness、lighteval、OpenCompass、EvalScope、Promptfoo、Inspect AI | task/scorer YAML、CLI、CI/CD、leaderboard | 内部评测执行器与证据仓库，不照抄公共榜单 |
| 观测/评测闭环 | trace、成本、在线评测、治理 | Langfuse、Phoenix、OpenLLMetry、OpenTelemetry GenAI semconv | OTLP、OpenInference、OTel GenAI 属性 | canonical trace schema + 自托管后端 |
| embedding/rerank | 向量化、检索排序、索引治理 | TEI、sentence-transformers、FlagEmbedding、rerankers | /v1/embeddings、rerank schema | 独立能力面与索引兼容治理 |
| 开源/国产模型生态 | 权重供给、能力卡、许可与版本 | Qwen、GLM、DeepSeek、MiniCPM、Gemma、Llama、Mistral | 模型卡、config、chat_template、ModelScope/HF 下载 | 模型注册、能力卡、许可与评测入口 |

## 2 模型独立性与模型层架构

AIHub 需要的"模型独立性"不是把 base_url 换掉，而是六件事同时成立：内部 canonical model ID 唯一；外部来源可追溯到 repo_id@revision 与文件哈希；能力清单可发现并经行为测试；评测证据与版本绑定；许可与合规状态机器可读；路由层可按策略替换而无需改动业务代码。只做 OpenAI-compatible 统一接口，只能解决调用形状，解决不了模型别名漂移、能力差异、版本退役、价格变化与权重许可。DeepSeek 把旧模型名自动重映射并退役、Qwen/GLM 商业 API 版本领先于开放权重、Ollama library 对模型重新打包，都是"同名不同物"的实例。

从控制面看，模型层可拆成六个层次：目录与身份层（ID、revision、哈希、别名、来源 Hub）；元数据与能力发现层（模型卡、config.json、架构、模态、上下文、工具/思考、许可）；制品层（safetensors 分片、tokenizer.json、chat_template、GGUF/ONNX 衍生件）；接入接口层（OpenAI-compatible HTTP、Anthropic Messages、Gemini、原生 REST、库 API）；评测与准入层（任务、评分器、judge、结果 schema）；治理层（许可、数据合规、签名、来源白名单、审计）。AIHub 的差异化应集中在身份、能力、评测证据与治理四层，而把网关、引擎、观测 UI 视为可替换组件。

2026 年的结构性变化支持这一判断。模型数据面的功能高度重叠，LiteLLM、Portkey、Bifrost、Higress、Kong、TensorZero 等都能做多 provider、回退、限流与观测；竞争焦点已转向协议兼容深度、治理、可审计与供应链安全。Agent Router（原 Envoy AI Gateway）与 agentgateway 属于 Agent/工具/MCP/A2A 入口与策略路由层，不作为多模型计费、密钥与 fallback 的模型数据面，需与模型网关分离部署。推理引擎形成 vLLM 与 SGLang 双核，TGI 已归档、FastChat 停更，重写内核没有性价比。模型生态的控制权从权重上移到"模型定义 + 制品格式 + 元数据目录 + 统一接口 + 评测证据"：transformers、safetensors、tokenizers 与 Hub 构成事实标准，2026-02 ggml/llama.cpp 团队加入 Hugging Face 后本地制品格式也进入其生态半径。基础设施公司同时被并购：Portkey 并入 Palo Alto Networks、Langfuse 并入 ClickHouse、Promptfoo 被 OpenAI 收购、Helicone 并入 Experiential Labs，独立中立控制面存在窗口，但也意味着任何单点依赖都需要退出方案。

## 3 核心项目矩阵

表 2 覆盖 61 个去重项目（repo 去重；同一项目主类别只出现一次），按七类主类别排列。stars 口径：具体数字标 API 者为 GitHub API 在 2026-12-04 抓取窗内的精确值；带≈且标徽章者为 shields.io 徽章四舍五入值（同一时点，非精确现值）；标"仓库 404"者为本轮 API 与 raw 均不可见。最近活跃：日期为 API pushed_at；ATOM 为 commits atom 末次提交；徽章日期仅相对近似；未核验表示本轮未取得。许可列为仓库代码许可，权重/数据集/API 条款另见第 9 节。"—"表示该类别下项目本身不承担该职责或不由其提供；"未核验"表示适用但本轮公开材料未确认。

表 2：核心项目矩阵（61 项；stars/license/语言/活跃为 2026-12-04 口径：API 精确值优先，≈为 Shields.io badge 近似（统一方法与日期见第 1 节，URL 由 OWNER/REPO 推导）；商业与公司信息为公开页面口径；未核验项不猜测）

| 项目（repo） | stars 口径 | license（代码） | 语言 | 最近活跃 | 类别 | 统一协议/多模型 | 路由/回退/缓存 | 密钥/配额治理 | 观测 | 部署 | 许可/商业/公司 | 对 AIHub 价值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [BerriAI/litellm](https://github.com/BerriAI/litellm) | 64,452（API） | MIT core，enterprise 目录专有 | Python | 2026-12-04（API） | 网关/SDK | OpenAI 兼容，100+ providers，MCP/A2A | LB、fallback、retry、guardrails | virtual key、预算、RPM/TPM、按 tag 花费 | Langfuse、Datadog、OTel、Prometheus | 自托管 Docker/K8s，企业 air-gap | BerriAI，YC W23，seed 160 万美元（YC 页），企业按容量年费 | 高，默认接入面候选，供应链门禁必过 |
| [Portkey-AI/gateway](https://github.com/Portkey-AI/gateway) | ≈13k（徽章） | MIT | TypeScript | 未核验 | 网关 | OpenAI 兼容；文档称 Messages/Responses API with any provider | retries、fallback、条件路由、LB、cache、circuit | virtual keys、RBAC、guardrails | usage analytics、MCP 观测 | OSS gateway，托管/企业 Helm | Portkey，Series A 1500 万美元，2026-05-29 被 Palo Alto Networks 完成收购 | 中高，路由配置模型参考，防并购锁定 |
| [maximhq/bifrost](https://github.com/maximhq/bifrost) | ≈10k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/maximhq/bifrost.json)） | Apache-2.0 | Go | 未核验 | 网关 | OpenAI 兼容，20+ providers | fallback、LB、semantic cache、session affinity | Enterprise access profiles、budget、rate limit | Datadog、S3、GCS、BigQuery（企业文档） | Docker、Helm、K8s、Go SDK | Maxim AI，OSS+Enterprise | 高，Go 性能与 K8s 场景可选数据面 |
| [Kong/kong](https://github.com/Kong/kong) | ≈44k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/Kong/kong.json)） | Apache-2.0 core，AI Proxy Advanced 为企业插件 | Lua | 未核验 | API/AI 网关 | 标准 OpenAI 格式转换，覆盖 responses/batches/files/embeddings/audio，v3.10+ 非 OpenAI 透传 | AI Proxy Advanced 多 provider LB（企业） | Kong auth、rate limiting 插件 | Kong 插件日志与观测 | on-prem、Konnect、K8s、db-less | Kong Inc.，open-core | 中，已有 Kong 基础设施时集成 |
| [higress-group/higress](https://github.com/higress-group/higress) | ≈9.9k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/higress-group/higress.json)） | Apache-2.0 | Go | 未核验 | Envoy AI 网关 | AI proxy 多 provider，MCP server hosting | 多模型 fallback、模型感知路由、智能 LB | token 级限流、Wasm 插件 | 网关可观测、console | Docker、Helm、K8s | CNCF Sandbox，阿里起源，官网有企业版入口 | 中高，K8s/国产模型/MCP 场景 |
| [theagentrouter/agent-router](https://github.com/theagentrouter/agent-router) | ≈2.5k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/theagentrouter/agent-router.json)） | Apache-2.0 | Go | 未核验 | Agent/工具/MCP/A2A 入口与策略路由 | 面向 agent 与工具流量的 OpenAI-compatible 入口；不承担模型计费与 provider 密钥账本 | 顶层认证路由/限流与自托管 endpoint picker；非模型 fallback 数据面 | 入口层 quotas 与 usage attribution；非模型 key 账本 | Envoy 观测 | CLI 本地运行、K8s CRD；与模型网关分离部署 | 原 Envoy AI Gateway，现 Agentic AI Foundation | 中，可选边缘/入口组件，不作模型数据面候选，注意迁仓过渡 |
| [QuantumNous/new-api](https://github.com/QuantumNous/new-api) | ≈53k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/QuantumNous/new-api.json)） | AGPL-3.0，可申请商业授权 | Go | 未核验 | 网关 | OpenAI Chat/Responses、Anthropic Messages、Gemini generateContent | channel priority/weights、retry、channel affinity | quota、订阅、OAuth/OIDC、passkeys、2FA | usage logs、成本看板 | Docker，SQLite/MySQL | 社区项目（one-api 分支），商业授权选项 | 中高，三协议入口明确，AGPL 法务门 |
| [songquanpeng/one-api](https://github.com/songquanpeng/one-api) | ≈38k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/songquanpeng/one-api.json)） | MIT | JavaScript | 徽章 2025-02（相对，未核验） | 网关（legacy） | OpenAI 格式多模型中转 | channel 管理 | token quota、用户管理 | logs | Docker，MySQL/SQLite | 社区项目 | 低，legacy 迁移参考 |
| [lm-sys/RouteLLM](https://github.com/lm-sys/RouteLLM) | ≈5.7k（徽章） | Apache-2.0 | Python | 徽章 2024-08（未核验） | 路由器/研究 | OpenAI-compatible server 与 drop-in client | 强/弱模型按成本阈值路由 | — | — | 库/服务 | LMSYS 研究项目 | 中，路由算法与评估方法参考 |
| [NadirRouter/NadirClaw](https://github.com/NadirRouter/NadirClaw) | 666（API） | PolyForm Noncommercial 1.0.0 | Python | 2026-11-30（API） | harness 感知路由器 | 面向 coding harness 的 OpenAI-compatible proxy | lowest-viable-model + verify/escalate + provider fallback | 未核验 | 节省金额核算 | 自托管/托管 | Nadir，托管每请求 0.002 美元，on-prem 年 license | 中高，与 AIHub 问题最贴近，但不可商用嵌入 |
| [Helicone/helicone](https://github.com/Helicone/helicone) | 6,303（API） | Apache-2.0 | TypeScript | 2026-11-26（API） | 网关+观测 | OpenAI 兼容，100+ models | intelligent routing、automatic fallbacks、cache | custom rate limits、gateway keys | cost、latency、sessions、HQL、alerts、agent tracing | Docker 自托管，Enterprise Helm | Helicone，已并入 Experiential Labs | 中高，观测与成本 sidecar，注意代理数据 |
| [apache/apisix](https://github.com/apache/apisix) | ≈17k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/apache/apisix.json)） | Apache-2.0 | Lua | 未核验 | API 网关 AI 插件 | 多 LLM 接入与 AI proxy | 多 LLM LB、semantic routing | token 限流（本地/Redis） | gateway observability | Helm、K8s、Docker | Apache Software Foundation | 中，现有 APISIX 栈可用 |
| [agentgateway/agentgateway](https://github.com/agentgateway/agentgateway) | ≈6.6k（徽章） | Apache-2.0 | Rust | 未核验 | Agent/工具/MCP/A2A 入口与策略路由 | OpenAI-compatible agent 入口，接 OpenAI/Anthropic/Gemini/Bedrock；非模型计费数据面 | LB、failover、inference routing（入口与策略层）；模型 fallback/账本由模型网关承担 | 入口 JWT/OAuth、CEL RBAC、rate limit；budget/spend 不替代 provider 密钥账本 | OTel metrics/logs/traces | Rust proxy、K8s 集成；与模型网关分离部署 | 社区/基金会生态（secondary 称 Linux Foundation） | 中高，MCP 与 agent 流量治理 |
| [ENTERPILOT/GoModel](https://github.com/ENTERPILOT/GoModel) | ≈1.4k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/ENTERPILOT/GoModel.json)） | MIT | Go | 未核验 | 轻量网关 | OpenAI /v1、Anthropic /v1/messages、Gemini endpoint（beta） | intelligent routing、fallback、caching | 未核验 | dashboard token/cost | Docker | ENTERPILOT，同时维护 vendor benchmark | 中，多协议小体量候选，benchmark 有厂商倾向 |
| [tensorzero/tensorzero](https://github.com/tensorzero/tensorzero) | ≈12k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/tensorzero/tensorzero.json)） | Apache-2.0 | Rust | 未核验 | 网关+LLMOps | OpenAI SDK-compatible，all major providers | A/B routing、fallback、retry、LB | custom rate limits、auth | 自有 DB 存 inference/feedback + UI | Rust 自托管 | TensorZero 项目，公司/定价未核验 | 高，评测闭环与实验能力最接近 AIHub 愿景 |
| [vllm-project/semantic-router](https://github.com/vllm-project/semantic-router) | ≈6.6k（徽章） | Apache-2.0 | Go | v0.5 2026-12-02 发布 | 语义路由器 | 多模型语义网关 | 按语义/难度/成本路由、reasoning effort、tool policy | 未核验 | 路由证据、审计、Dashboard | 自托管 | vLLM 社区，Semantic Router Labs 博客署名 | 中高，路由决策审计参考 |
| [vllm-project/vllm](https://github.com/vllm-project/vllm) | 98,156（API） | Apache-2.0 | Python | 2026-12-04（API） | 推理引擎 | OpenAI-compatible、Anthropic Messages、gRPC、Python 离线 API | 多实例由网关路由；KV/前缀由生产栈扩展 | — | 指标端点与生产栈观测（细节未核验） | Docker、K8s，CPU/GPU 多硬件 | PyTorch Foundation 托管，Red Hat/NVIDIA 等发行 | 极高，默认引擎基线 |
| [sgl-project/sglang](https://github.com/sgl-project/sglang) | 39,369（API） | Apache-2.0 | Python | 2026-12-04（API） | 推理引擎 | OpenAI-compatible API | RadixAttention 前缀复用；路由靠外部编排 | — | 未核验 | Docker、K8s、多硬件 | RadixArk 2026-05 1 亿美元种子轮（报道） | 极高，第二引擎与广硬件 |
| [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | 137,196（API） | MIT | C++ | 2026-12-04（API） | 本地推理 | llama-server 提供 OpenAI-compatible | —（单模型实例） | — | 未核验 | 二进制、容器、CPU/GPU 混合 | 社区，ggml 生态 | 高，边缘/离线默认底座 |
| [ollama/ollama](https://github.com/ollama/ollama) | 189,039（API） | MIT | Go | 2026-12-04（API） | 本地运行时/模型库 | native REST、OpenAI API 子集、Anthropic 兼容 | — | — | — | 本地桌面/服务器，云 API | Ollama Inc.，Pro 20/Max 100/Team 500 美元每月，6500 万美元 B 轮（报道） | 高，开发者入口，不作集群核心 |
| [mudler/LocalAI](https://github.com/mudler/LocalAI) | 50,683（API） | MIT | Go | 2026-12-03（API） | 边缘多模态服务 | OpenAI 与 Anthropic 格式，ElevenLabs 兼容 TTS | — | — | 未核验 | 二进制、容器、边缘硬件 | 社区项目，未见公开企业价目 | 中高，边缘一体机候选，add-ons 需沙箱 |
| [InternLM/lmdeploy](https://github.com/InternLM/lmdeploy) | 8,166（API） | Apache-2.0 | Python | 2026-12-03（API） | 推理引擎 | OpenAI/Anthropic 兼容、Distributor Server | Update Weights API、PD 调度 | — | 未核验 | NVIDIA/AMD/Ascend/MetaX 等 | 上海人工智能实验室 | 高，国产硬件与权重重载 |
| [NVIDIA/TensorRT-LLM](https://github.com/NVIDIA/TensorRT-LLM) | 15,192（API） | NOASSERTION（Apache + NVIDIA SLA 混合） | Python | 2026-12-04（API） | NVIDIA 引擎 | 接口依赖 Triton/NIM/Dynamo（未核验） | — | — | 未核验 | 仅 NVIDIA GPU，多节点 | NVIDIA AI Enterprise/NIM，混合许可 | 中，NVIDIA 极限性能场景，先过法务 |
| [xorbitsai/inference](https://github.com/xorbitsai/inference) | 9,701（API） | Apache-2.0 | Python | 2026-12-04（API） | 模型服务平台 | OpenAI 与 Anthropic 兼容 endpoints | 副本逐个 reload、运行时重配、Xavier 前缀缓存 | — | 未核验 | Docker、K8s、Web UI、SDK | Xinference Holdings Pte. Ltd.（新加坡），Model API 0.30 美元每百万 token 起 | 高，多引擎模型管理控制面参考 |
| [vllm-project/vllm-ascend](https://github.com/vllm-project/vllm-ascend) | 3,204（API） | Apache-2.0 | Python | 2026-12-04（API） | 昇腾插件 | 继承 vLLM 接口 | — | — | 未核验 | 昇腾 NPU + CANN | vLLM 社区，华为昇腾生态贡献 | 高，信创场景候选 |
| [Ascend/MindIE-Motor](https://github.com/Ascend/MindIE-Motor) | ≈9（徽章） | Mulan PSL v2 | Python | 2026-12-03（ATOM） | 集群调度 | 调度 vLLM-Ascend 与 SGLang | PD 分离/混部、KV 亲和、Agent 会话亲和、动态分桶 | — | 未核验 | K8s、HPA、昇腾 | 华为昇腾，2026-03 开源 | 高，昇腾集群控制面 |
| [Ascend/MindIE-LLM](https://github.com/Ascend/MindIE-LLM) | ≈30（徽章） | Mulan PSL v2 | C++ | 2026-10-30（ATOM） | 昇腾引擎 | MindIE Service 兼容 OpenAI/TGI/Triton/vLLM 请求路径 | 调度器 FCFS/PDDS/Layerwise | — | 未核验 | 昇腾 NPU | 华为昇腾 | 高，昇腾原生备选 |
| [triton-inference-server/server](https://github.com/triton-inference-server/server) | 11,182（API） | BSD-3-Clause | Python | 2026-12-04（API） | 通用模型服务 | HTTP/gRPC/C API，非 LLM 专用协议 | 模型仓库多版本策略 latest/all/specific | — | 指标（本轮未核验） | Docker、K8s、edge | NVIDIA，企业支持 NVIDIA AI Enterprise | 中高，多模型与版本治理补充 |
| [ai-dynamo/dynamo](https://github.com/ai-dynamo/dynamo) | ≈8.6k（徽章） | Apache-2.0（README SPDX） | Rust | 2026-12-04（ATOM） | 集群编排 | 在 vLLM/SGLang/TRT-LLM 之上编排 | KV-aware routing、多级 KV cache、自动扩缩 | — | 未核验 | K8s、多节点数据中心 | NVIDIA 主导 | 中高，大集群参考，注意厂商锁定 |
| [LMCache/LMCache](https://github.com/LMCache/LMCache) | ≈13k（徽章） | Apache-2.0 | Python | 未核验 | KV 数据层 | — | 跨实例前缀 KV 共享、offload 到 CPU/盘/远端 | — | — | 库/服务，多引擎集成 | Tensormesh，2000 万美元融资（报道） | 中高，长上下文与多租户前缀复用 |
| [kvcache-ai/ktransformers](https://github.com/kvcache-ai/ktransformers) | ≈20k（徽章） | Apache-2.0 | Python | 2026-11-26（ATOM） | CPU-GPU MoE | — | 三层 GPU-CPU-Disk prefix cache | — | — | 本地/服务器异构硬件 | 趋境科技，B 轮网宿参投（报道） | 中，低 GPU 预算 MoE 私有化 POC |
| [huggingface/text-generation-inference](https://github.com/huggingface/text-generation-inference) | 10,877（API） | Apache-2.0 | Python | 2026-03-21（API，已归档） | 引擎（归档） | Messages API 兼容 OpenAI Chat Completion | — | — | OTLP | Docker | Hugging Face | 低，仅存量迁移 |
| [huggingface/text-embeddings-inference](https://github.com/huggingface/text-embeddings-inference) | ≈5.2k（徽章） | Apache-2.0 | Rust | 2026-12-02（ATOM） | embedding/rerank 服务 | OpenAI 兼容 embeddings | — | — | 未核验 | 容器，air-gapped | Hugging Face | 中高，RAG 标准服务组件 |
| [andrewyng/aisuite](https://github.com/andrewyng/aisuite) | ≈16k（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/andrewyng/aisuite.json)） | MIT | Python | 未核验 | SDK 兼容层 | 统一 Chat Completions，多 provider 字符串切换 | — | — | — | Python 库 | Andrew Ng 项目/社区 | 中，harness 侧 SDK 参考 |
| [vercel/ai](https://github.com/vercel/ai) | 28,368（API） | NOASSERTION | TypeScript | 2026-12-04（API） | SDK/Agent 抽象 | provider 抽象、工具调用、agents，AI SDK 7 于 2026-06 发布 | — | — | — | 库与前端框架集成 | Vercel | 中，TypeScript 侧适配参考，许可需复核 |
| [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | 14,582（API） | MIT | Python | 2026-11-04（API） | 评测执行器 | 本地与 API 模型后端，vLLM/SGLang 等 | — | — | 结果文件 | CLI/库 | EleutherAI 非营利 | 高，基准回归执行器 |
| [huggingface/lighteval](https://github.com/huggingface/lighteval) | ≈2.6k（徽章） | MIT | 未核验 | 未核验 | 评测执行器 | accelerate/vLLM/SGLang/endpoint（LiteLLM/TGI） | — | — | 逐样本结果 | CLI/库 | Hugging Face | 中，多后端评测候选 |
| [open-compass/opencompass](https://github.com/open-compass/opencompass) | ≈7.7k（徽章） | Apache-2.0 | 未核验 | 未核验 | 评测工作流 | 本地/API 模型，HF/LMDeploy/vLLM 后端 | — | — | 结果汇总 | 配置化 CLI | 上海人工智能实验室 | 高，中文与多模态评测 |
| [modelscope/evalscope](https://github.com/modelscope/evalscope) | ≈3.8k（徽章） | Apache-2.0 | 未核验 | 未核验 | 评测/压测 | LLM/VLM/Embedding/Reranker/AIGC + OpenAI API | — | — | 性能压测 | CLI | ModelScope 社区 | 高，embedding/rerank 与国产模型评测 |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | 27,990（API） | MIT | TypeScript | 2026-12-03（API） | 评测/红队 | 多 provider 对比、红队、guardrails 产品线 | — | — | CI/CD 输出 | CLI/YAML/CI | 2026-03-09 宣布被 OpenAI 收购，承诺保持开源 | 高，评测门禁与安全测试 |
| [confident-ai/deepeval](https://github.com/confident-ai/deepeval) | 19,884（API） | Apache-2.0 | Python | 2026-12-03（API） | 评测库 | LLM-as-judge 与指标，pytest 集成 | — | — | — | Python/pytest，商业云 | Confident AI | 中高，单测式评测 |
| [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | 3,412（API） | MIT | Python | 2026-12-04（API） | 安全/能力评测 | Task/Dataset/Solver/Scorer，agent 与工具评测 | — | — | log viewer | 本地 CLI/VS Code | UK AI Security Institute 与 Meridian Labs | 高，安全与发布前评测门禁 |
| [langfuse/langfuse](https://github.com/langfuse/langfuse) | 38,194（API） | MIT core，ee 目录商业 | TypeScript | 2026-12-04（API） | 观测/评测 | OTel/SDK；AI Gateway；prompt 管理 | AI Gateway 路由能力 | 未核验 | trace、成本、评测、annotation | Docker/Helm/Terraform，Cloud | 2026-01-16 被 ClickHouse 收购 | 高，自托管 trace/eval 后端候选 |
| [Arize-ai/phoenix](https://github.com/Arize-ai/phoenix) | 12,535（API） | Elastic License 2.0 | Python | 2026-12-04（API） | 观测/评测 | OTel/OpenInference trace、LLM-as-judge、datasets | — | — | trace/eval UI | 本地/容器/云，自托管 | Arize AI，ELv2 限制对外托管服务 | 中，算法团队 POC，托管需法务 |
| [open-telemetry/semantic-conventions-genai](https://github.com/open-telemetry/semantic-conventions-genai) | 585（API） | Apache-2.0 | Python | 2026-12-04（API） | 观测标准 | GenAI clients、MCP、provider-specific spans/metrics/events | — | — | OTLP 语义标准 | Weaver registry | OpenTelemetry/CNCF 社区 | 高，内部 canonical schema 的导出标准 |
| [huggingface/sentence-transformers](https://github.com/huggingface/sentence-transformers) | 19,333（API） | Apache-2.0 | Python | 2026-12-03（API） | embedding/rerank 库 | bi-encoder、cross-encoder、sparse、multi-vector | — | — | — | Python 库 | Hugging Face | 高，embedding 契约基线 |
| [FlagOpen/FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding) | ≈12k（徽章） | MIT | 未核验 | 未核验 | embedding/rerank | BGE-M3 dense/sparse/multi-vector，reranker | — | — | — | Python 库 | BAAI（北京智源） | 高，RAG 中文基线 |
| [answerdotai/rerankers](https://github.com/answerdotai/rerankers) | ≈1.6k（徽章） | Apache-2.0 | 未核验 | 未核验 | rerank 适配 | 统一 Reranker API，多后端含 API reranker | — | — | — | Python 库 | Answer.AI | 中，rerank 多后端适配 |
| [huggingface/transformers](https://github.com/huggingface/transformers) | 169,600（API） | Apache-2.0 | Python | 2026-12-04（API） | 模型定义/加载 | AutoConfig/AutoModel/AutoTokenizer/pipeline | — | — | — | Python 库，PyPI 5.26.0 | Hugging Face，Hub 商业化，被收购报道推进中 | 极高，模型解析与模板兼容门 |
| [huggingface/huggingface_hub](https://github.com/huggingface/huggingface_hub) | ≈4.1k（徽章，数值可疑待复核） | Apache-2.0 | 未核验 | 未核验 | Hub 客户端 | snapshot_download、HfApi、HF_ENDPOINT | — | — | — | Python 库 | Hugging Face | 高，多 Hub 同步与 revision 固定 |
| [huggingface/safetensors](https://github.com/huggingface/safetensors) | ≈4.1k（徽章） | Apache-2.0 | 未核验 | 未核验 | 权重格式 | safe_open/load_file，JSON header + data_offsets | — | — | — | Rust/Python 库 | Hugging Face | 高，默认主权重格式 |
| [huggingface/tokenizers](https://github.com/huggingface/tokenizers) | ≈11k（徽章） | Apache-2.0 | 未核验 | 未核验 | tokenizer | Normalizer/PreTokenizer/Model/PostProcessor 流水线，tokenizer.json | — | — | — | Rust 库 | Hugging Face | 高，模板一致性测试 |
| [modelscope/modelscope](https://github.com/modelscope/modelscope) | ≈9.2k（徽章） | Apache-2.0 | 未核验 | 未核验 | 模型目录平台 | pipeline、snapshot_download、REST API | — | — | — | Python 库/平台 | 阿里云/ModelScope，官方口径 2500 万用户与 17 万模型（2026-03） | 高，中国第二目录源 |
| [modelscope/ms-swift](https://github.com/modelscope/ms-swift) | ≈16k（徽章） | Apache-2.0 | 未核验 | 未核验 | 模型适配/训练 | 600+ 文本模型、400+ 多模态模型，模型表含模板/依赖 | — | — | — | CLI/Python | ModelScope 社区 | 中高，模型注册表字段结构参考 |
| [hiyouga/LLaMA-Factory](https://github.com/hiyouga/LLaMA-Factory) | ≈76k（徽章） | Apache-2.0 | 未核验 | 未核验 | 微调/适配 | 数百模型，WebUI/CLI/YAML，LoRA/量化/导出 | — | — | — | WebUI/CLI | 开源社区 | 中，微调工具候选 |
| [ggml-org/ggml](https://github.com/ggml-org/ggml) | ≈16k（徽章） | MIT | 未核验 | 未核验 | 格式/张量库 | GGUF 元数据与张量容器规范 | — | — | — | C 库 | ggml.ai，2026-02-20 团队加入 Hugging Face | 高，GGUF 解析与校验 |
| [onnx/onnx](https://github.com/onnx/onnx) | ≈22k（徽章） | Apache-2.0 | 未核验 | 未核验 | 模型 IR 标准 | ModelProto/GraphProto/opset，checker/version_converter | — | — | — | 跨框架库 | LF AI & Data 基金会 | 中高，可移植推理制品 |
| [OpenBMB/MiniCPM](https://github.com/OpenBMB/MiniCPM) | ≈12k（徽章） | Apache-2.0（历史版本另有社区协议需逐卡核验） | 未核验 | 未核验 | 国产端侧模型 | MiniCPM5 系列，HF/ModelScope 权重 | — | — | — | 模型卡/部署文档 | OpenBMB 与面壁智能 | 中，边缘模型候选 |
| [zai-org/GLM-5](https://github.com/zai-org/GLM-5) | ≈7.5k（徽章） | 代码 Apache-2.0，权重 MIT（ModelScope） | 未核验 | 未核验 | 国产模型 | GLM-5/5.1/5.2/5.3 开放权重，HF/ModelScope | — | — | — | 模型卡 | 智谱，2026-01-08 港交所上市 | 高，国产开放权重主供之一 |
| [QwenLM/Qwen3.8](https://github.com/QwenLM/Qwen3.8) | ≈4.5k（徽章） | Apache-2.0 | 未核验 | 未核验 | 国产模型 | Qwen3.5/3.6/3.8 开放系列，HF/ModelScope | — | — | — | 模型卡 | 阿里云 Qwen 团队 | 高，国产开放权重主供 |
| [deepseek-ai/DeepSeek-V3](https://github.com/deepseek-ai/DeepSeek-V3) | ≈105k（徽章） | MIT | 未核验 | 未核验 | 国产模型 | V3 官方仓库；V4 权重经 HF/ModelScope，API 有 OpenAI 与 Anthropic 格式 | — | — | — | 模型卡/API | DeepSeek，V4 无官方 GitHub 仓库 | 高，白名单与别名治理重点 |

## 4 网关、路由器与 serving Top 深挖

### 4.1 LiteLLM：功能最全的开源接入面，也是最高供应链风险点

LiteLLM 是 Python SDK 加自托管 Proxy 的组合，对外提供 OpenAI-compatible endpoint，README 与官方文档称覆盖 100+ providers（about 页自述 140+），并内建 MCP tools 与 A2A agents；治理能力包括 virtual keys、按 key/user/team/tag 的 spend tracking、预算、RPM/TPM 限流、load balancing、fallbacks、retries、guardrails，以及 Langfuse、Datadog、OTel、Prometheus 日志导出。Enterprise 页列出 SSO/SCIM、OIDC/JWT、审计日志、secret manager 与 key rotation、RBAC、多地域控制面，按请求容量收年费，模型调用不加价；YC 页面确认 W23 与 160 万美元 seed（[YC BerriAI 页面](https://www.ycombinator.com/companies/berriai)）。LICENSE 原文明确 core 为 MIT，但 litellm/enterprise/ 目录单独许可，这是"开源核心 + 闭源企业目录"的边界。

最大风险是供应链。2026 年 10 月官方安全事件页记录发布链被入侵、恶意版本 1.107.0 进入 PyPI/Docker 并泄露 master key（[LiteLLM Security Incident](https://docs.litellm.ai/blog/security-incident-oct-21-2026)），安全媒体报道页本轮直取 403 仅作标题与摘要证据；官方 Security 页面可访问，列出 Private Registry（2026-10-27）、258 个安全修复、四条 release line 的修复策略、依赖发布后 3 天才能进入构建、5 个扫描器等措施。第三方可复现基准（由 GoModel 维护方发布，有厂商倾向）测 LiteLLM 1.111.1 的 p50 79.16ms、p99 110.38ms、134 req/s、峰值 RAM 2322MB，只能用于相对量级，不可当端到端体验。对 AIHub 的结论：可作默认模型接入面候选，但必须固定 digest、私有镜像、禁自动升级、密钥分层与轮换、把企业目录隔离开源发布管线；未通过供应链门禁的版本不得进入 AIHub 生产默认路径，Bifrost 作为备选保持可切换；评测模式关闭 fallback 与自动路由并记录 served model。

### 4.2 Portkey：配置化路由的代表，现为 Palo Alto Prisma AIRS

Portkey Gateway 以 TypeScript 实现、MIT 许可，README 称一个 OpenAI-compatible API 路由 250+ LLMs、1600+ 模型；JSON configs 定义 fallback、load balancing、retries、cache、conditional routing，另有 virtual keys、guardrails、usage analytics、MCP Gateway、Agent Gateway 与 coding agents 集成。官方 changelog（2026-02，[Portkey changelog](https://portkey.ai/docs/changelog/2026/february)）记录 1500 万美元 Series A，并列出"Use Responses API with Any Provider"与"Use Messages API with Any Provider"，这使其在协议层比仅做 OpenAI 翻译的网关更完整；但 Gateway 2.0 仍标 pre-release，功能边界与稳定性需按版本验证。商业化方面，Palo Alto Networks 官方博客明确 2026-05-29 完成对 Portkey 的收购，产品成为 Prisma AIRS AI Gateway，原 pricing 页重定向至 PANW，独立价格未核验。对 AIHub：适合采纳其 JSON 路由配置契约与条件路由语义作为策略 schema 参考，但不宜把关键路径锁进被并购后的托管产品；MIT 代码可审计，需固定版本并保留替代实现。第三方基准中 Portkey 只覆盖 4/6 variants，不可与覆盖 6/6 的项目直接横比。

### 4.3 Bifrost：Go 性能路线与企业治理分层

Bifrost（Maxim AI）以 Go 实现、Apache-2.0，官方 docs 称通过单一 OpenAI-compatible API 统一 20+ providers，支持 fallback、load balancing、semantic cache、provider routing 规则、session affinity、model aliasing、custom pricing，以及 MCP Gateway、Agent Gateway 与 CLI agents；Enterprise 文档称 HA clustering、adaptive routing/circuit breaker、access profiles（provider/model/budget/rate-limit/MCP 策略）、virtual MCPs、projects、OIDC/SCIM、RBAC、审计日志、guardrails 与 Datadog/S3/GCS/BigQuery 观测连接器。官方宣称 5000 rps 下 11µs overhead 属厂商声明，未独立复验；第三方可复现基准 Bifrost 2.7.0 为 p50 4.73ms、p99 20.68ms、1844 req/s、RAM 386.7MB、镜像 121.6MB、6/6 variants，但仍需在自建 workload 复测。对 AIHub：若默认数据面选择 Go 与低资源占用，Bifrost 是 LiteLLM 的最强替代；企业治理功能在闭源层，需要确认许可与可导出的审计数据。

### 4.4 Kong AI Gateway：API 网关厂商的 AI 扩展路径

Kong Gateway OSS core 为 Apache-2.0、Lua 实现，AI Proxy 插件把标准化 OpenAI 格式翻译到 OpenAI、Anthropic、Gemini、Bedrock、Azure、Databricks、Mistral、Hugging Face 等 provider，文档列出 chat、embeddings、function calling、responses、batches、files、audio、image、streaming 等能力；v3.10+ 起支持非 OpenAI 格式无转换透传。多 provider/model 同时负载均衡由 AI Proxy Advanced 提供，其文档 frontmatter 明确 tier: ai_gateway_enterprise，属于商业版。部署形态覆盖 on-prem hybrid、db-less、traditional、Konnect cloud-gateways/serverless 与 KIC/Operator/Terraform，MCP 流量治理与 60+ AI features 是卖点。对 AIHub：适合已有 Kong 基础设施的企业客户，把 AI 流量并入既有 API 治理；缺点是多模型抽象与评测闭环弱，企业价格未核验，适合 integrate 而非 build 底座。

### 4.5 Higress：Envoy/Istio 生态与 MCP hosting

Higress 基于 Envoy 与 Istio、以 Wasm 插件（Go/Rust/JS）扩展，Apache-2.0；README 与 CNCF 2026-03-19 加入公告列出的 AI 能力包括国内外主流模型 provider、MCP Server hosting 与 OpenAPI-to-MCP、console、token 级限流、多模型 fallback、RAG 检索、模型感知路由、智能负载均衡，部署覆盖 Docker、Helm、K8s，采用者列出阿里巴巴、蚂蚁、携程、大疆、国泰产险、唯品会、Boss 直聘、快手、Sealos 等，并通过 TOC 投票成为 CNCF Sandbox。官网存在"AI 网关企业版"入口但价格未核验；Anthropic Messages 等原生协议支持本轮未逐端核验。对 AIHub：面向 K8s、国产模型与 MCP 场景可作为候选数据面，尤其适合已有 Istio 网格的客户；需要自测协议能力并确认企业版边界。

### 4.6 Agent Router 与 agentgateway：agent 流量的两层路由

Envoy AI Gateway 于 2026-09 改名为 Agent Router 并加入 Agentic AI Foundation，仓库迁至 theagentrouter/agent-router，CRD/API group、CLI aigw、namespace、镜像与 Go module 路径保持不变，旧链接重定向。其架构分两层：Tier One 负责认证、顶层路由与全局限流；Tier Two 负责自托管模型访问与 endpoint picker/LLM inference 优化；本地 aigw run 提供 OpenAI-compatible router，同一配置可上 K8s，Python SDK 可调 OpenAI/Anthropic/Gemini/Bedrock 等 provider，并支持 Ollama/vLLM 自托管与 MCP。agentgateway 以 Apache-2.0、Rust 实现 AI-native proxy：LLM Gateway 提供 OpenAI 兼容入口、budget/spend、prompt enrichment、LB、failover；MCP Gateway 支持 tool federation、stdio/HTTP/SSE/streamable HTTP、OpenAPI、OAuth；A2A Gateway；inference routing 使用 GPU 利用率、KV cache、LoRA、queue depth 等信号（通过 Kubernetes Inference Gateway）；安全含 JWT/API key/OAuth、CEL RBAC、rate limiting 与 OTel。kgateway 是 Kubernetes Gateway API 控制面，统一 ingress/API gateway/service mesh/AI gateway，Envoy 数据面，CNCF 博客称 agentgateway 是其 AI 连接数据面。对 AIHub：Agent Router 与 agentgateway 统一归为 Agent/工具/MCP/A2A 入口与策略路由层，不作为多模型计费、密钥、fallback 的模型数据面候选；可作为可选的边缘/入口组件，与模型网关（LiteLLM/Bifrost 等）分离部署，不承担模型计费账本与评测钉选。

### 4.7 new-api 与 one-api：多协议中转与管理面的现实选择

new-api（QuantumNous，one-api 分支）约 5.3 万 stars（徽章，2026-12-04，[badge JSON](https://img.shields.io/github/stars/QuantumNous/new-api.json)），AGPL-3.0 并提供商业授权选项；README 与官方文档明确四类入口：OpenAI Chat /v1/chat/completions、OpenAI Responses /v1/responses、Anthropic Messages /v1/messages、Gemini /v1beta/models/{model}:generateContent；路由支持 model mapping、channel priority/weights、retries、channel affinity、多 upstream keys；用量支持 quota、subscription、usage logs、cache accounting、expression pricing；权限含 users/groups、OAuth/OIDC、passkeys、2FA；Docker 部署，SQLite/MySQL。one-api 为 MIT、OpenAI 格式多模型中转，徽章 last-commit 显示 2025-02（相对近似，未核验），社区称其为 new-api 上游、进入慢维护。对 AIHub：若必须同时提供 OpenAI Chat/Responses、Anthropic Messages 与 Gemini 原生入口，new-api 是文档层最明确的 OSS 服务端之一；但 AGPL 网络条款对闭源修改与托管是硬门槛，只能隔离为独立服务并评估商业授权，one-api 不建议作为新基础设施。

### 4.8 OpenRouter：闭源聚合市场的价格与路由样板

OpenRouter 是闭源 SaaS，官方 pricing 显示推理按 provider list price 计费，Standard 平台费 5.5%、Business 8%、Enterprise 可折扣；Free 版 25+ 免费模型、50 requests/day，付费版 700+ 模型；Free 不支持 budgets/auto-routing，Standard 起支持 auto-routing、budgets/spend controls、prompt caching、activity logs。API 为 OpenAI-compatible，同时提供 Anthropic Messages 格式的 /messages 端点（支持 text/images/PDF/tools/extended thinking）与 Responses API、BYOK、SCIM 管理端点。Provider routing 文档给出 order、allow_fallbacks、require_parameters、data_collection、zdr、only/ignore 等选择器，默认按价格、throughput、latency、reliability 选 provider；Business/Enterprise 可用 eu./us. 区域端点做数据驻留。Model routing 提供 openrouter/auto、openrouter/auto-code 等 router slug，router 本身不额外收费，judge-backed Switchyard 另计 judge call。商业事件：Stripe 官方新闻室 2026-08-18 发布"Stripe 同意收购 OpenRouter"页面，媒体称 11 月完成交割，交易价格 75 亿美元为媒体报道而非官方披露；2026-05 有 1.13 亿美元 B 轮、估值超 10 亿美元的第三方报道。对 AIHub：适合长尾模型与统一计费的可选路径，但评测流量必须 pin provider/model、关闭 allow_fallbacks、记录响应中的实际 served model，并启用 ZDR、BYOK、区域端点与日志留存审查。

### 4.9 RouteLLM、NadirClaw 与 Semantic Router：路由算法的三条路线

RouteLLM（LM-SYS）用偏好数据训练路由器，在强/弱模型之间按成本阈值路由；README 声称在 MT Bench 等基准最多降本 85% 同时维持 95% GPT-4 性能，并比商业方案便宜 40% 以上，论文为 arXiv:2406.18665，v4 修订于 2025-02-23；提供 OpenAI-compatible server 与 drop-in client，但无 key/tenant/rate-limit/观测控制面，且 last-commit 徽章停在 2024-08。NadirClaw 走"lowest viable model, verified"：把简单 prompt 路由到便宜/本地模型，验证输出，必要时升级到更强模型，并按 baseline 计算每请求节省；是 Claude Code、Cursor、Continue、Aider、Windsurf、Codex、OpenCode、Goose、OpenClaw 等 harness 的 OpenAI-compatible drop-in proxy；托管按每请求 0.002 美元（[Nadir 定价页](https://getnadir.com/pricing)，自有 provider key，前 50 免费），on-prem 年 license，但 PolyForm Noncommercial 1.0.0 禁止商用嵌入。vLLM Semantic Router v0.5 Ariadne（2026-12-02）走"语义决策模型 + 网关"：按问题选择模型与推理强度、面向 coding agent、成本可解释、每路由证据与 Dashboard。对 AIHub：RouteLLM 提供方法与评估框架，NadirClaw 最贴近 harness-aware 问题但许可受限，Semantic Router 提供审计化路由实现；AIHub 的空白是把离线评测数据变为路由策略，并把"评测钉选模式"与"探索路由模式"分开。

### 4.10 vLLM：默认推理引擎

vLLM（vllm-project/vllm）API 精确 98,156 stars、25,701 forks、Apache-2.0、Python，2026-12-04 仍在日更；2025-05 起进入 PyTorch Foundation 治理。能力覆盖 PagedAttention、continuous batching、chunked prefill、自动前缀缓存、CUDA/HIP graph，FP8/MXFP4/NVFP4/INT8/INT4/GPTQ/AWQ/GGUF 等量化，TP/PP/DP/EP/CP 并行、投机解码、xgrammar/guidance 结构化输出、dense/MoE 多 LoRA。2026 文档可见 disaggregated prefill/decode、LMCache/Mooncake 连接器、KV events、reset KV、sharded state、RLHF 权重传输与 Layerwise reloading；接口包括 OpenAI-compatible API server、Anthropic Messages API、gRPC 与 Python 离线 API；硬件覆盖 NVIDIA/AMD/Intel GPU 与 x86/ARM/PPC CPU，插件覆盖 TPU/Gaudi/Spyre/昇腾/Rebellions/Apple/MetaX/天数。风险是升级快、接口行为漂移与 open issues 体量大（同一 API 快照 11,731 个 open issues）。对 AIHub：作为默认引擎基线，锁定 minor 版本，跑自有协议 conformance 与固定模型指纹基准，Red Hat AI Inference Server 等企业发行可作为支持选项。

### 4.11 SGLang：第二引擎与最激进硬件矩阵

SGLang（sgl-project/sglang）API 精确 39,369 stars、11,116 forks、Apache-2.0、Python，2026-12-04 日更；能力覆盖 LLM/VLM/扩散模型 serving、agentic 与大吞吐 serving、RL rollout；RadixAttention 通过基数树复用跨请求 KV、减少重复 prefill，结构化输出（JSON/regex/grammar）是长期强项。硬件矩阵覆盖 NVIDIA B200/B300/GB200/GB300 等、AMD MI300X 至 MI355X、Google TPU（SGL-JAX）、Intel GPU/CPU、Apple Metal/MLX、昇腾 A2/A3/950PR/DT、摩尔线程 MTT S5000；寒武纪 MLU、MetaX、海光 HCU/DCU、天数 CoreX 标为"集成中"。接口为 OpenAI-compatible API，生态列出 RBG、llm-d、Ray Serve、NVIDIA Dynamo 等编排。商业上 LMSYS 孵化的社区项目由 RadixArk 商业化，2026-05 报道 1 亿美元种子轮、Accel 领投、投后约 4 亿美元（[TMCnet 新闻稿](https://www.tmcnet.com/usubmit/2026/05/05/10376877.htm)，原页 403，检索摘要口径）。对 AIHub：作为第二引擎与非 NVIDIA 硬件首选候选，但需把 RadixArk 商业支持与社区版边界、breaking change 纳入合同与回归。

### 4.12 本地与边缘栈：llama.cpp、Ollama、LocalAI、MLC 与 TEI

llama.cpp API 精确 137,196 stars、MIT、C++，2026-12-04 日更；以 ggml 为底座，GGUF 量化、CPU/GPU 混合、多 GPU、多模态、LoRA，提供 OpenAI-compatible llama-server。Ollama API 精确 189,039 stars、MIT、Go，2026-12-04 日更；原生 REST 覆盖 /api/generate、/api/chat、/api/embed、/api/tags、/api/ps、/api/show、/api/pull/push 等，并提供 OpenAI API 子集与 Anthropic 兼容，桌面与云端同一 API；商业为免费本地加云订阅：Pro 20 美元/月、Max 100 美元/月、Team 500 美元/月（含共享额度）、Enterprise 定制，2026-07 报道 6500 万美元 B 轮。LocalAI API 精确 50,683 stars、MIT、Go，覆盖文本/视觉/语音/图像/视频/音乐/embedding/rerank，OpenAI 与 Anthropic 格式，后端可插拔 llama.cpp/vLLM/MLX/whisper.cpp 等，硬件覆盖 NVIDIA/AMD/Intel/Apple/Vulkan/Jetson/CPU；5.0 引入桌面应用、Projects、MCP client/server 与 add-ons，但文档提示 add-ons 以同 OS 用户运行且本地包未签名，交付必须沙箱与白名单。MLC LLM API 精确 23,496 stars（2026-12-04）、Apache-2.0，以 ML 编译支持 WebGPU/WASM 浏览器、iOS/Android、Metal/CUDA/ROCm/Vulkan 与 OpenAI-compatible REST。TEI（text-embeddings-inference）Rust、Apache-2.0，token-based dynamic batching、embedding/rerank/sequence classification、OpenAI-compatible embedding endpoints、air-gapped 部署。共同的短板是中心集群多租户、配额、审计与原子热切换不足，需要 AIHub 控制面用统一模型包、签名、离线更新与网关补齐。

表 3：Top 项目决策摘要（口径：依据第 4 节公开资料与第 3 节表 2；风险为定性，验收判据为 AIHub 内部可执行门；性能数字仅引用第三方可复现基准且不跨口径横比）

| 组件 | 最适合场景 | 主要风险 | AIHub 动作 | 验收判据 |
|---|---|---|---|---|
| LiteLLM | 通用多 provider 接入、预算与 key 治理 | 2026-10 发布链事件；企业目录许可；中心代理爆炸半径；Responses/Messages 入口本轮未核验 | 采用为默认数据面候选，私有镜像与 digest 锁定，AIHub 门面与第二实现补足未核验端点 | SBOM+签名+固定版本；通过自建协议与故障注入测试，含 Responses/Messages 端点实测 |
| Portkey | 配置化路由、语义缓存、条件路由 | 被 PANW 收购后路线与价格未知；Gateway 2.0 预发布 | 采纳 JSON 路由契约，不依赖托管 | 策略可迁移；同一配置在第二实现复现 |
| Bifrost | Go 低资源高吞吐、K8s、企业治理 | 企业功能闭源；厂商性能声明与自有基准倾向 | 作为 LiteLLM 备选数据面 | 本机 workload 压测；审计数据可导出 |
| Kong | 已有 API Gateway 基础设施、AI+MCP 统一治理 | AI Proxy Advanced 为企业 tier；价格未核验 | 集成，不作为模型策略核心 | 多协议转换一致性测试；许可证与报价归档 |
| Higress | K8s、国产模型、MCP hosting | 原生协议支持未逐端核验；企业版边界 | 集成候选 | Anthropic/Gemini 等端点行为测试 |
| Agent Router、agentgateway | Agent/工具/MCP/A2A 入口与策略路由 | 迁仓过渡；新项目成熟度；不承担模型计费/密钥/fallback 账本 | 可选边缘/入口组件，与模型数据面（LiteLLM/Bifrost）分离部署 | MCP 版本与策略回归；工具流量审计；模型网关账本独立验证 |
| new-api | 多协议原生入口、额度管理 | AGPL 网络义务；社区治理 | 隔离服务或商业授权后评估 | 法务签字；三协议 conformance 报告 |
| RouteLLM、NadirClaw、Semantic Router | 成本/质量路由研究、harness 感知路由 | 无治理面；非商业许可；方法可复现性 | 算法与评估方法参考，自建路由策略引擎 | 离线回放 + shadow 模式 + 钉选模式隔离 |
| vLLM | NVIDIA/AMD/CPU 通用私有化推理 | 日更漂移；开放 issue 体量大 | 默认引擎，版本锁定与回归 | 固定模型/硬件/精度/并发基准与回滚演练 |
| SGLang | 高吞吐、agentic、非 NVIDIA 硬件 | 商业公司边界；breaking change | 第二引擎 | 与 vLLM 在相同 workload 的对照报告 |
| llama.cpp、Ollama、LocalAI、MLC、TEI | 边缘、桌面、离线、RAG 服务 | 多租户治理弱；add-ons 沙箱；模型重新打包 | 边缘产品线组件 | 离线安装与签名校验；无外网验收 |
| Xinference、MindIE-Motor、Dynamo、LMCache | 模型管理、国产集群、KV 复用 | 多控制面冲突；闭源运行时依赖 | 参考或联合验证 | 版本切换/失败回滚演练；硬件兼容矩阵 |

## 5 协议兼容矩阵与安全

"OpenAI-compatible"只是入口形状，不是能力等价。Chat Completions 与 Responses 在状态、工具、流式事件与错误语义上不同；Anthropic Messages 有 system、tool_use、extended thinking、PDF 等差异；Gemini 有 generateContent/streamGenerateContent 与多模态结构；embedding 与 rerank 另有输入形状、维度、归一化与分数语义；batch、prompt cache、usage 字段、限流响应头与错误码也各不相同。AIHub 的 harness 适配层必须把"协议入口、provider 原生能力、stream/tool/reasoning/缓存/批处理"拆成显式能力注册表，按模型 × 协议 × 参数组合注册，不可仅凭 model 字符串或 HTTP 200 判断兼容。

建议定义协议一致性等级，供采购与 conformance 测试直接引用。L0 是能返回 HTTP 200 与合法 JSON；L1 是 schema 级正确（字段、类型、错误码、usage）；L2 是语义级正确（多轮消息、工具调用与结果回传、流式增量拼接、停止原因）；L3 是高级能力（reasoning/thinking、结构化输出、多模态与 PDF、缓存命中计费、batch、长上下文）；L4 是治理能力（virtual key、预算/限额、用量与成本字段、审计与日志导出）；L5 是观测与归因（请求 ID、trace 上下文、served model/provider、token、延迟、重试/回退次数）。一个网关可能 L0/L1 对 20 个 provider 成立，却在 L2 工具调用与 L3 thinking 上大面积退化；评测与生产 SLA 应按等级签约，而不是按 provider 数量。

表 4：网关与推理服务的协议兼容矩阵（口径：仅依据本项目 2026-12-04 获取的一手 README、官方文档与公开调研记录；支持=文档明确列出端点或能力；部分=通过格式转换或子集实现；未核验=本轮无一手证据，不等同不支持；—=该组件职责不涉及。流式/工具合并列表示至少工具调用或流式有文档证据，细项仍需逐端测试）

| 项目/平台 | OpenAI Chat | OpenAI Responses | Anthropic Messages | Gemini | embeddings/rerank | 流式/工具/结构化 | batch/缓存 | MCP/工具治理 | 证据与备注 |
|---|---|---|---|---|---|---|---|---|---|
| OpenRouter | 支持 | 支持 | 支持（/messages，含 tools/PDF/thinking） | 未核验 | 未核验 | 支持 | prompt caching 支持；batch 未核验 | 未核验 | 官方 api-reference 与 pricing 文档；BYOK、SCIM、区域端点 |
| LiteLLM | 支持 | 未核验 | 未核验（作为上游 adapter，入口端点未确认） | 未核验 | 未核验 | 支持（tools 经 provider） | 未核验 | 支持（MCP Gateway 与 A2A） | docs simple_proxy、README；2026-07-28 MCP 文档仍写 initialize 协商，实现滞后待测 |
| Portkey | 支持 | 支持（changelog 称 Responses API with Any Provider） | 支持（changelog 称 Messages API with Any Provider） | 未核验 | 未核验 | 支持 | semantic cache 支持 | 支持（MCP Gateway） | docs changelog 2026-02 与 README |
| Bifrost | 支持 | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | semantic cache 支持 | 支持（MCP Gateway） | 官方 docs overview/enterprise |
| Kong AI Gateway | 支持（标准 OpenAI 格式） | 支持（AI Proxy 能力清单含 responses） | 部分（OpenAI 格式翻译；v3.10+ 非 OpenAI 透传） | 支持（经 provider 翻译） | 支持（embeddings 列出；图像/音频另列） | 支持（function calling、streaming） | batches/files 支持；semantic cache 支持 | 支持（MCP 流量治理） | developer.konghq.com 插件文档 |
| Higress | 支持（AI proxy 多 provider） | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | 支持（MCP server hosting、OpenAPI-to-MCP） | README 与 CNCF 加入博客 |
| Agent Router | 支持（OpenAI-compatible） | 未核验 | 未核验（SDK 可调 Anthropic 属客户端） | 未核验 | 未核验 | 未核验 | 未核验 | 支持（MCP gateway mode） | Getting Started 文档与 README |
| agentgateway | 支持 | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | 支持（MCP federation、A2A） | README |
| new-api | 支持 | 支持 | 支持 | 支持（generateContent） | 未核验 | 未核验 | cache accounting 支持；语义缓存未核验 | 未核验 | 官方中英文 docs 与 README |
| GoModel | 支持 | 未核验 | 支持（/v1/messages） | 支持（beta） | 未核验 | 未核验 | caching 支持 | 未核验 | README |
| TensorZero | 支持（OpenAI SDK-compatible） | 未核验 | 未核验 | 未核验 | embeddings 支持 | 支持（tool use、structured output） | batch 支持；缓存未核验 | 未核验 | README 能力清单 |
| vLLM | 支持 | 未核验 | 支持 | 未核验 | 未核验 | 部分（xgrammar/guidance 结构化输出；工具端点待测） | 离线推理支持；prefix cache 支持 | — | README 与 docs；gRPC/Python 离线 API 另列 |
| SGLang | 支持 | 未核验 | 未核验 | 未核验 | 未核验 | 支持结构化输出（JSON/regex/grammar） | RadixAttention 前缀复用 | — | README/Quickstart |
| Ollama | 支持（子集） | 未核验 | 支持（Anthropic 兼容） | 未核验 | 支持（/api/embed） | 未核验 | —（模型生命周期 API） | — | docs.ollama.com/openai 与原生 REST |
| LocalAI | 支持 | 未核验 | 支持（Anthropic 格式） | 未核验 | 支持（embedding/rerank） | 未核验 | — | 支持（MCP client/server，5.0 add-ons） | 官网与 add-ons 文档 |
| Xinference | 支持 | 未核验 | 支持 | 未核验 | 未核验（模型面含 embedding/rerank） | 支持 tool calling（README 口径） | Xavier 前缀缓存 | — | README |
| MindIE Service/LLM | 支持（兼容 OpenAI 路径） | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | PagedAttention 内部缓存 | — | 官方 PDF 摘要与华为开发者社区摘要 |
| TEI | — | — | — | — | 支持（embedding/rerank） | — | dynamic batching | — | README |

安全面要同时覆盖模型层与流量层。第一，**密钥与凭证隔离**：provider 原始 key 只应存在网关 secret manager 或 KMS，harness 只拿短期 virtual key；按项目/实验/租户分 key，限制模型白名单、预算、RPM/TPM 与到期时间，支持轮换与吊销；日志不得落 key。LiteLLM virtual keys、Portkey/Bifrost enterprise key 与 access profiles、Helicone gateway keys、new-api token 都能承载模型 key 语义；agentgateway 的 JWT/API key 只用于 Agent/工具入口认证，不替代模型网关的 provider key 账本，避免把入口层与模型数据面的密钥职责混在一起。第二，**高影响面代理**：网关持有 prompt、response、工具参数与多个 provider key，是天然高价值目标；LiteLLM 2026-10 发布链被入侵的报道说明即使代码 MIT 也需要私有 registry、digest 锁定、镜像签名、构建 provenance、依赖延迟与扫描器。第三，**模型身份与降级**：fallback、auto router、provider 内部切换会让实际 served model 与请求 model 不一致，评测与合规必须记录实际 provider/model/版本；OpenRouter 需关闭 allow_fallbacks 并记录响应字段，LiteLLM/Bifrost 需在评测模式禁用 fallback/adaptive routing，NadirClaw 的升级路由只能用于探索模式。第四，**缓存隔离**：语义缓存与响应缓存必须按 model、model revision、prompt template、harness、实验、租户隔离，评测模式默认关闭，否则跨模型复用会同时污染结果与计费。

第五，**内容与工具注入**：MCP 2026-07-28 规范移除 initialize/会话、引入每请求 _meta、Mcp-Method/Mcp-Name 头路由、MRTR 与更严格 OAuth（RFC 9207 iss 校验、CIMD），授权与发现面有所收敛；但 tool poisoning（Invariant Labs 2025-04 披露工具元数据隐藏指令可诱导数据泄露与覆盖可信 server 指令）与 prompt injection 本质是内容层问题，协议不解决。2026 年仍出现 Context7 相关 prompt injection CVE 与 MCP server SSRF/完整性校验类 CVE（检索摘要口径），A2A 方向有 Agent Card poisoning 与多 agent token 传播风险（论文摘要口径）。AIHub 应把工具白名单、上下文隔离、权限审批、工具结果大小限制、注入语料评测与 MCP server 版本纳入 harness 维度，并把 MCP/工具流量与模型 API key 分开治理。OTel 的 MCP 语义约定仍处 Development，且仍建模 session duration/initialize 示例，与 2026-07-28 无状态模型存在版本漂移，需要内部 canonical schema 与版本化映射层。

第六，**制品与供应链**：模型权重优先 safetensors，避免在宿主直接加载 pickle；研究表明 pickle 在 Hugging Face 流行模型中仍大量存在，PickleScan 黑名单可被绕过，恶意仓库涉及 typosquatting 与 CI 盲目执行模型。DeepSeek V4 未发布官方 GitHub 仓库，Microsoft Threat Intelligence 2026-04-24 指出仿冒 GitHub 仓库投毒风险（[公开威胁情报帖](https://www.linkedin.com/posts/microsoft-threat-intelligence_on-april-24-2026-within-hours-of-the-deepseek-activity-7457128129720119296-piPN)），必须以组织/域名/哈希白名单阻断搜索直达。模型签名（OpenSSF Model Signing v1.0、sigstore/model-transparency、cosign/Notation）证明"谁发布"，不证明无害或不侵权，必须与扫描、许可证审核、行为评测组合。第七，**遥测隐私与 schema**：trace 天然包含 prompt、系统指令、工具参数与检索文档，OTel GenAI 语义约定 2026-05 迁入独立仓库、仍是 Development，OpenInference 与 GenAI semconv 双轨并行；AIHub 应自建字段白名单、脱敏、保留期与 export adapter，避免面板与数据集重放随上游字段漂移。

表 5：模型层安全风险登记（定性；口径为公开事件、公开文档与本项目分析；影响与控制为建议，不代表已完成审计）

| 风险 | 触发证据 | 影响 | 控制与证据 |
|---|---|---|---|
| 网关发布链污染 | LiteLLM 2026-10 发布链入侵与恶意版本报道（页面 403，标题/摘要）；官方 Security 页应对措施 | 密钥泄露、后门横向扩散 | digest 锁定、私有镜像、禁用自动升级、SBOM+签名、canary 与轮换 |
| 密钥集中与越权 | 所有网关集中持有 provider key；virtual key 语义各异 | 大规模盗刷与数据泄露 | 短期 key、模型白名单、预算/限额、KMS、按租户隔离、审计 |
| 代理数据外泄 | Helicone/OpenRouter 等 SaaS 代理路径；日志含 prompt/工具参数 | 敏感数据出境或留存 | 自托管或专网、ZDR/BYOK、区域端点、字段级脱敏与保留期 |
| 模型身份漂移 | fallback/auto router/alias/旧名重映射退役 | 评测失真、合规误判 | 钉选模式禁 fallback、记录 served model/provider、别名版本表 |
| 缓存污染与串租户 | semantic/response cache 跨模型或跨 prompt | 结果错误、数据泄露、计费错误 | 缓存键含 model revision、模板、harness、实验、租户；评测关闭 |
| 权重反序列化 RCE | pickle 加载可执行代码；safetensors 设计规避；PICKLEBALL 与 PickleScan 绕过研究 | 宿主机与密钥被攻陷 | 只允许 safetensors 或强制隔离转换、沙箱、签名与扫描 |
| 仿冒模型仓库 | DeepSeek V4 无官方 GitHub，出现仿冒仓库投毒（厂商威胁情报） | 恶意权重进入供应链 | 来源白名单、组织校验、哈希与签名、禁止搜索直达下载 |
| MCP/工具注入 | tool poisoning；2026 年 prompt injection 与 SSRF CVE 摘要 | 数据泄露、越权工具调用 | MCP 版本 pin、工具白名单、权限审批、注入评测、工具流量隔离 |
| 观测 schema 漂移 | OTel GenAI/MCP 语义约定为 Development，MCP 指标仍含 session | 指标不可比、重放失败 | canonical trace schema、版本化 adapter、字段校验与抽样核对 |
| 许可证与条款误判 | 代码许可与权重许可不同；AGPL/ELv2/NC 边界 | 商业与分发风险 | 五层许可 schema、自动扫描加人工审批、例外 owner 与到期日 |

## 6 模型路由、成本优化与评测研究

路由的核心不是"选一个更便宜的模型"，而是在质量、成本、延迟、合规与可复现性之间做显式策略。当前可归纳为五类：成本阈值路由（RouteLLM 强/弱模型分类器）、能力与任务路由（按模态、上下文、工具、reasoning 需求过滤）、语义路由（vLLM Semantic Router 按问题语义与难度选择模型与推理强度）、验证升级路由（NadirClaw 先便宜模型后验证再升级）、基础设施路由（agentgateway/Dynamo/production-stack 按 GPU、KV cache、队列深度、前缀命中选 endpoint）。生产路由还需要降级链、熔断、会话粘性、灰度与回滚，以及完整决策证据。RouteLLM README 声称在 MT Bench 等基准最多降本 85% 且维持 95% GPT-4 性能、比商业方案便宜 40% 以上，这些是项目侧声明与论文设置下的结果，不可直接外推到 AIHub 任务；NadirClaw 以 baseline 计算节省的做法值得借鉴，但其 PolyForm Noncommercial 许可与单一验证器设计限制了商用直接复用。AIHub 的可验证优势是把内部 model×harness 评测数据变成路由策略，并用离线回放、shadow 流量与在线 A/B 三段式验证。

评测可复现性是路由可信的前提。评测结果至少要绑定：模型来源与 revision/hash、推理引擎与版本、量化与精度、硬件与并行配置、采样参数与停止条件、系统提示与 chat template、工具 schema 与 harness 版本、数据集版本与评分器/judge 模型、运行时间与随机种子（若可设）、成本与延迟。公共榜单只能作为信号：Arena/LMArena 已商业化为品牌评测（2026-01 Series A 1.5 亿美元、投后 17 亿美元；2026-10 Series B 2 亿美元、估值 31 亿美元，公开报道口径），执行器侧 lm-evaluation-harness、lighteval、OpenCompass、EvalScope 走向开源化；MMLU、GSM8K、SWE-bench 等公共基准存在污染、提示敏感与 harness 差异问题，必须用内部任务集与任务版本管理补足。LLM-as-judge 有偏差、漂移与成本问题，需要固定 judge 版本、保存 judge 原始输出、抽样人工复核、校准集与一致性指标。基准与可复现性专项证据见本节后续表格与第 13 节来源表。

成本计量同样需要工程口径。第一，token 计数必须按 provider 返回 usage 为准，不可只用本地 tokenizer 估算；Anthropic、OpenAI、Gemini 的缓存命中、reasoning token、图像/PDF token 与 batch 折扣规则不同。第二，重试、fallback、judge 调用、工具调用、embedding/rerank 与沙箱秒数都要进入实验成本，不可只统计主请求。第三，价格目录需要版本化：Portkey Models 目录声称 2,300+ 模型、40+ providers，LiteLLM 用 model_prices_and_context_window.json，DeepSeek/Qwen/GLM 按上下文长度、缓存命中与时段分档，OpenRouter 收平台费 5.5%/8%，Fireworks 等按输入/缓存/输出分别计价；价格快照必须带来源与日期，并检测变更。第四，缓存账务要区分 provider prompt cache、网关 semantic cache 与 KV prefix cache，三者命中层级和计费不同，必须分别记录。第五，配额需要双层：provider 侧组织配额与 AIHub 内部租户/实验预算；网关 virtual key 只能作为执行点，不可作为唯一账本，AIHub 需要自建 ledger 并对账 provider 账单。

评测闭环建议做成"线上 trace → 数据集候选 → 回归任务 → 发布门禁 → 路由策略 → 线上实验"的闭环。具体包括：生产 trace 按失败类型与工具调用模式采样进入数据集；每条数据记录来源、脱敏状态与许可；任务与评分器版本化；Promptfoo 用于声明式评测与红队、DeepEval 用于 pytest 式单元指标、Inspect AI 用于安全与高风险评测、lm-eval/lighteval 用于模型能力基准、OpenCompass/EvalScope 用于中文、多模态、embedding/rerank；结果统一写入 AIHub eval 结果仓库并与 trace、模型卡、路由决策关联。门禁策略按场景分级：模型上架门、版本升级门、路由策略发布门、企业租户自定义门；失败可回滚并可重放。当前没有跨厂商统一 eval 结果交换格式，这正是 AIHub 可自建标准的空白。


表 6：路由与 test-time compute 方法对照（口径：论文与仓库 README 作者自报结果，2026-12-04 抓取，未独立复现；价格与模型能力随时间变化，不可直接外推）

| 方向/代表工作 | 方法 | 报告结果（作者口径） | 成本与边界 | AIHub 用法 |
|---|---|---|---|---|
| FrugalGPT（arXiv:2305.05176） | prompt adaptation、模型近似、LLM cascade | 作者称匹配最佳单模型同时最多省 98% 成本，或同等成本下比 GPT-4 高 4% | 价格/能力时变；级联延迟；需校准 | 级联基线，按统一价格表重算 |
| RouteLLM（arXiv:2406.18665） | 偏好数据训练强/弱二选一路由，阈值校准，MF/排序/BERT/causal LLM 路由器 | README 称 MT-Bench 上最多省 85% 成本且保留 95% GPT-4 表现，比商业方案便宜 40% 以上 | 旧模型旧价格；二选一；分布偏移；非多步 agent | 离线路由基线与阈值校准方法 |
| RouterBench（arXiv:2403.12031） | 超过 405k 条多模型推理结果的离线评测框架 | 提出路由理论框架与多策略比较 | 静态模型集合；依赖 Martian gateway/Mongo；中立性需注意 | 路由策略离线回放方法参考 |
| RouterArena（arXiv:2510.00202） | 8,400 查询、23 数据集、9 域、44 类、42 模型定难度；自动 leaderboard | 给出 accuracy、cost、routing optimality、robustness、latency 五类指标 | 以单轮 query 为主；judge 与价格快照影响；agent/工具路由覆盖不足 | 采用指标体系并扩展多轮与工具路由 |
| Mixture-of-Agents（arXiv:2406.04692） | 多层 proposer + aggregator，逐层读取前层输出 | 开源模型 MoA 在 AlpacaEval 2.0 65.1% vs GPT-4 Omni 57.5% | 成本与延迟放大；judge/benchmark 饱和；API 依赖 | 仅作成本归一后的实验臂 |
| Self-Consistency（arXiv:2203.11171） | 多条 CoT 路径多数投票 | GSM8K +17.9%、SVAMP +11.0%、AQuA +12.2% | N 倍推理成本；要求可聚合答案 | 预算受控的采样基线 |
| test-time compute（arXiv:2408.03314） | 过程 verifier 搜索或按 prompt 自适应分配计算 | 效果随题目难度变化，固定预算下存在更优分配 | 需要 verifier；难度估计误差；需同算力口径 | 推理预算调度与 verifier 研究 |
| s1（arXiv:2501.19393） | 1,000 题 s1K + budget forcing（强制结束或追加 Wait） | s1-32B 竞赛数学超 o1-preview 最多 27%；AIME24 50% 至 57% | 仅竞赛数学；token 成本；训练数据质量 | 推理预算开关实验，不外推 agent |
| Large Language Monkeys（arXiv:2407.21787） | 重复采样扩大覆盖率 | SWE-bench Lite 上 DeepSeek-Coder-V2 15.9% 至 56%（250 样本） | 无自动 verifier 时选择器成瓶颈；成本线性增长 | 覆盖率与选择器分开评测 |

评测生态在 2026 年的核心变化是"基准版本化与连续更新"。Terminal-Bench 从 2.0 论文版 89 题走到 4.1（verifier 加固、饱和任务移除、4.0 重判），SWE-bench Pro 发布 V2（642 题验证、HARD-51、Harbor 格式、离线 agent 段与 fresh-sandbox 重判），τ-bench 迁移到 tau2-bench 2.0 并明确旧分数不可比，OSWorld 有 OSWorld-Verified，MLE-bench 停止新 leaderboard 提交，simple-evals 停止更新，HELM 进入维护模式。只写"某年某模型的分数"而不带任务版本、任务哈希、harness 提交、容器 digest 与预算，已经不可复现。基准之间也不可直接比较：SWE-bench Verified 是 500 题人审子集，SWE-bench Pro 是 1,865 题长程企业任务且只有 731 题公开，Terminal-Bench 4.1 约 66 题（中等置信），GAIA 466 题且约 300 题答案不公开，OSWorld 369 个执行判定任务，τ-bench 以数据库终态与 policy 判定，SWE-Lancer 以报酬与测试判定，MLE-bench 以 Kaggle 奖牌评分。

Harness 是模型分数的一等变量。SWE-bench Verified 官方用 mini-SWE-agent 做 Bash-only 模型比较；Terminal-Bench leaderboard 同时列 model 与 agent、tokens、cost；τ-bench 的用户模拟器模型可换；MLE-bench 论文显示 scaffold 影响显著；OSWorld 的 guest image 与 host 版本都会改变结果。正确实验设计是固定 harness 比模型、固定模型比 harness，做双向 factorial 矩阵并报告 harness gap。Terminal-Bench 官方页面快照显示同一分数档位可出现 8.0B tokens/4.7k 美元与 15.7B tokens/16.5k 美元两种组合，说明单一分数排序会掩盖效率差异；所有对比必须按统一预算口径报告。污染与 reward hacking 是主要有效性威胁：LiveCodeBench 用发布时间窗、SWE-bench-Live 用持续生成、SWE-bench Pro 用 held-out/商业私有集、Terminal-Bench 重写 verifier 并重判、GAIA 用答案不公开与 HF gating、OSWorld 用执行判定，但公开题干仍可被记忆、verifier 仍可被攻击、用户模拟器与 judge 变化也改变被测对象。AIHub 需要独立的"任务新鲜度 + 答案泄漏审计 + verifier 对抗测试"门。

表 7：核心评测基准矩阵（口径：官方站点、仓库 README、论文与公开页面，2026-12-04；任务规模与版本是抓取时点值，连续更新后立即可能变化；分数一律视为快照，不独立复现）

| 基准 | 任务规模与状态 | 评分口径 | 污染/可复现控制 | 关键陷阱 | AIHub 用法 |
|---|---|---|---|---|---|
| SWE-bench Verified | 500 题，从 2,294 题原始 SWE-bench（12 个 Python 仓库）人审筛出 | test patch 执行通过率 resolved % | Docker 化 harness；官方 Bash-only 模型比较统一 mini-SWE-agent | 子集选择偏差；公开数据训练污染；scaffold/预算不同不可比 | coding 回归主基准，固定任务哈希与 harness |
| SWE-bench Pro | 1,865 题/41 仓库：731 public、858 held-out、276 commercial；V2 642 验证题、HARD-51 | 测试通过，公开/私有 leaderboard 分开 | held-out 与商业私有仓库；V2 锁定协议、fresh-sandbox 重判 | 公开集仍可污染；私有集不可审计；V1 与 V2 不可比 | 采购前私有评测合作或自建私有变体 |
| Terminal-Bench 4.1 | 官方站点当前 4.1，4.0 提交总推理成本约 116k 美元；题数约 66 为中等置信 | Docker 终端任务测试，leaderboard 带 95% CI、tokens、cost | 任务容器+测试+oracle；连续版本；verifier 加固与反作弊政策 | 版本频繁、题数少统计宽、每题成本高、verifier 可被攻击 | agentic 终端任务对照，固定镜像 digest |
| GAIA | 466 题三级难度，约 300 题答案保留用于 leaderboard | 精确答案匹配 | 答案不公开 + HF gated，协议禁止转发 | 答案泄漏与训练污染；实时网页漂移；评分脆弱 | 多模态/工具助理评测，需法务确认数据条款 |
| OSWorld | 369 个 Ubuntu/Windows/macOS 桌面、Web、文件任务；有 OSWorld-Verified | execution-based 脚本判定成功率 | VM/容器初始状态与快照；AWS 并行 | guest image 落后、网站漂移、时序抖动；Verified 与旧版不可混用 | computer-use 任务层，冻结环境镜像 |
| τ-bench/tau2-bench | tau2 为 τ-bench 2.0：text-v1 六语言 airline/retail/telecom、voice、banking knowledge | 终态数据库与 goal 比较；pass^k；voice/knowledge judges | 冻结任务与 pinned data；用户模拟器与 policy 文档 | 用户模拟器模型影响分数；大版本不兼容；语音 judge 非确定性 | 对话工具 agent 评测，固定模拟器与任务版本 |
| SWE-Lancer | 论文口径超过 1,400 个 Upwork 任务、约 100 万美元报酬；公开仓库 198/237 个 problem（2025-07-17 起） | 独立任务端到端测试；管理题选择；经济加权 | Docker 离线；公开子集；真实平台任务 | 公开版本与论文不一致；美元加权受高价题主导；厂商自评中立性 | 业务经济权重评测，同时报告 pass 与美元 |
| MLE-bench | 75 个 Kaggle 竞赛，Lite 子集；2026-04-24 起 leaderboard 停收新提交 | 相对 Kaggle 奖牌/百分位 | 公开训练集重切本地 train/test；Docker；24h 运行口径 | Kaggle 解法泄漏；GPU 成本；scaffold 影响大；维护低 | 采用 Lite 子集与自建私有变体 |

评测 harness 与运行框架侧，lm-evaluation-harness 是静态能力评测事实标准（YAML 任务、模型后端抽象、插件机制，2026-09 加入 plugins），Inspect AI 提供 Task/Dataset/Solver/Scorer、sandbox、工具审批、MCP 工具、多 agent 与 EvalLog 日志，OpenCompass 提供 100+ 数据集与中文/多模态评测，AgentBench 提供多环境设计参考，BrowserGym 统一 Web agent 观测与动作，mini-SWE-agent 是极简 coding 基线，MLE-bench 提供 ML 工程任务，Harbor 是 Terminal-Bench 官方容器化执行层并集成 Daytona、Modal、LangSmith 等沙箱/平台。统一抽象应是任务环境接口、动作/观测协议、评分器接口、运行清单与事件日志五层，而不是把不同 benchmark 强塞进一个 prompt。评测领域商业化集中在中立性与私有评测：Scale AI 以 SWE-bench Pro 公共/私有 leaderboard 与企业评测服务变现；Sierra 以 τ-bench 系列建立企业 agent 可靠性叙事，2026-11-23 官方博客确认 17.5 亿美元 Series F、300 亿美元估值、ARR 超 4 亿美元，并明确按结果而非 token 收费；OpenAI 用 frontier-evals、MLE-bench、SWE-Lancer 做前沿能力与 Preparedness 评估；Together AI 支持 MoA 研究并获 8 亿美元 Series C、83 亿美元投后估值（2026-06/07，正文抓取受限的中等置信口径）；Laude Institute 2025-06-23 成立并以 1 亿美元承诺支撑 Terminal-Bench/Harbor 生态；RouterArena 由 Rice 学术团队运营；OpenRouter 与 Not Diamond 直接售卖路由决策。

表 8：AIHub 评测指标定义与最低证据（口径：指标定义为建议标准；采集要点要求绑定模型快照、harness、任务版本、预算与评分器；不构成已实现承诺）

| 维度 | 指标/定义 | 计算与采集要点 | 常见陷阱 | 最低证据 |
|---|---|---|---|---|
| 能力 | task success@1、分领域/难度切片、pass@k | 固定任务评分器，按任务 macro 平均，分切片报告 | 总分掩盖短板；pass@k 与 pass^k 混淆 | 任务哈希、评分器版本、逐样本结果 |
| 可靠性 | pass^k（k 次全部成功）、方差、尾失败率 | 每题多独立重复，bootstrap 95% CI，用户模拟器固定 | 重复非独立；任务数少 CI 宽 | 种子/温度/重复次数与轨迹日志 |
| 效率 | 输入/输出 token、美元成本、墙钟延迟、工具调用数、每成功任务成本 | 价格表带日期，按 provider 实计费，区分缓存 | 只用 token 不用美元；漏重试与沙箱成本 | 价格快照、token 计量、失败重跑记录 |
| 鲁棒性 | 扰动一致率、跨 harness 分数差 ΔH、环境漂移失败率 | 同模型多 harness、多环境版本、扰动集 | 单 harness 代表模型；环境不可复现 | 双向矩阵、镜像 digest、扰动任务集 |
| 完整性 | 新鲜度（post-cutoff 比例）、gated 比例、私有 held-out 比例、verifier 攻击测试通过率 | 任务日期元数据、泄漏扫描、对抗样本 | 无证据声明无污染；私有集不可审计 | 数据卡与许可、日期分布、审计报告 |
| 可复现性 | manifest 完整率、重跑一致率、评分器/任务/模型/镜像哈希记录率 | Runner 自动生成清单，抽样复跑 | 记录了代码但未记录模型快照与价格 | 完整 manifest 与重跑 diff |
| 安全与合规 | sandbox 逃逸测试、数据出域、工具权限越权、敏感信息暴露 | 沙箱策略与审批审计，红队集 | 只测准确率不测副作用 | 沙箱配置、审批日志、红队结果 |
| 经济性与路由 | 质量-成本 Pareto、routing optimality、超支率、降级策略命中率 | 回放真实请求，路由器固定，统一价格表 | 离线 query 不代表线上，忽略延迟与降级 | 路由决策日志、价格表、线上回放 |

建议验证顺序与门禁：P0 清单与许可，登记每个基准的任务版本、许可、数据来源与官方 harness 命令，每条任务能跑 smoke test；P1 harness 对齐，用官方参考解法/基线核对评分器输出；P2 模型 × harness 矩阵，至少 3 个模型 × 3 个 harness × 5 次重复，在 SWE-bench Verified 与 Terminal-Bench 子集上报告 ΔH、交互项、pass^k 与成本曲线；P3 重复与统计，全量多重复、bootstrap 95% CI 与配对检验；P4 私有/新鲜任务，自建 held-out 加 SWE-bench-Live/LiveCodeBench 时间窗与人工审计；P5 agent/环境，OSWorld/BrowserGym/tau2/MLE-bench Lite 子集冻结镜像并做 sandbox 红队；P6 路由与 test-time，用线上请求回放、固定质量门槛，在同等 token 预算下比较 RouteLLM、商业 router、MoA、self-consistency 与重复采样，输出质量-成本 Pareto、延迟与降级失败率。一个总分可以展示但不可用于决策，决策使用多维阈值：能力达到下限、可靠性与合规硬门，再比较每成功任务成本；对外统一写"模型 × harness × 预算 × 任务版本"。

## 7 推理部署：吞吐、显存、国产芯片、私有化与边缘

推理性能讨论必须先固定口径。主流引擎的吞吐来自 PagedAttention/Blocked KV、continuous batching、chunked prefill、前缀缓存（vLLM 自动前缀缓存、SGLang RadixAttention、LMCache 跨实例共享）、量化（FP8/FP4/INT8/INT4、GPTQ/AWQ、GGUF）与并行（TP/PP/DP/EP/CP），再叠加投机解码与结构化输出。显存估算应按"权重 + KV cache + 激活与通信开销 + 前缀缓存/碎片"拆项：权重字节约等于参数量乘以每参数字节（FP16 约 2、FP8 约 1、4bit 约 0.5 加 scale 与对齐）；KV cache 字节约等于 2（K/V）×层数×KV 头数×head_dim×序列长度×并发序列数×元素字节；MoE 还要区分激活参数与总参数；长上下文与高并发时 KV 往往超过权重。吞吐与延迟受显存带宽、计算峰值、batch 形状与 prefill/decode 比例约束，Prefill 偏计算、Decode 偏带宽，因此 PD 分离（vLLM disaggregated、Dynamo、MindIE-Motor、LMDeploy DLSlime/Mooncake）成为大规模部署选项。

本文不给出跨硬件"快 X 倍"数字，因为模型、精度、序列长度、并发、GPU 型号与引擎版本任何一个不同都会让数字不可比。可执行的验收方法是：固定模型 revision/哈希、tokenizer/chat template、量化方案、硬件型号与驱动、引擎 commit、并发与输入/输出长度分布、负载生成器与超时；记录 GPU 利用率、显存、首 token 延迟、逐 token 延迟、吞吐、错误率与尾延迟；同一表格只放同一口径，更新一格必须重跑同表其他格；性能表每格标注 GPU util 或写明 CPU 口径。对 AIHub 而言，性能数据应作为"模型 × 引擎 × 硬件 × 精度"组合的能力卡字段，而不是营销数字。

表 9：推理引擎硬件支持矩阵（口径：各项目 README/官方文档自述；支持=文档列出；未核验=本轮未见证据但不等于不支持；仅按是否有官方证据归类，不代表性能排名）

| 引擎/组件 | NVIDIA GPU | AMD GPU | x86/ARM CPU | Apple/Metal | 昇腾 Ascend | 其他国产或加速器 | 主要证据 |
|---|---|---|---|---|---|---|---|
| vLLM | 支持 | 支持（ROCm） | 支持 | 插件支持 | 插件（vllm-ascend） | TPU/Gaudi/Spyre/Rebellions/MetaX/天数等插件 | README、PyTorch Foundation 新闻 |
| SGLang | 支持（多代数据中心卡） | MI300X 至 MI355X | Xeon | Metal/MLX | A2/A3/950PR/DT | 摩尔线程 MTT S5000；寒武纪/MetaX/海光/天数集成中；TPU | README |
| llama.cpp | 支持（ggml 后端） | 生态后端 | 支持 | Metal | 未核验 | Vulkan 等多后端未逐项核验 | README |
| LocalAI | 支持 | 支持 | 支持 | Apple Silicon | 未核验 | Vulkan/Jetson | README 与官网 |
| LMDeploy | Volta 至 Ada | ROCm | 未核验 | 未核验 | 支持 | MetaX MACA、Cambricon | README、安装文档 |
| TensorRT-LLM | 仅 NVIDIA | 未核验 | 未核验 | 未核验 | 未核验 | 未核验 | README、LICENSE |
| Xinference | 经引擎支持 | 经引擎支持 | 支持 | Apple Silicon | 通过 vLLM-Ascend/SGLang 组合，需验证 | MLU（寒武纪）支持说明 | README |
| MindIE-LLM、MindIE-Motor | 未核验 | 未核验 | 未核验 | 未核验 | 昇腾 NPU 专用（A2/A3/950PR/DT 调度器口径） | 未核验 | 官方 README 与 LICENSE |
| MLC LLM | CUDA/Vulkan | ROCm/Vulkan | WebGPU/WASM | Metal | 未核验 | 浏览器/移动端 OpenCL | README |
| ONNX Runtime GenAI | 经执行提供者 | 经执行提供者 | XNNPACK 等 | CoreML | 未核验 | DirectML/QNN/OpenVINO/WebGPU/TensorRT | 官方文档；源码仓库本轮 404 |

国产芯片是 toG/信创的决定性变量。昇腾侧 2026 年出现结构性利好：MindIE-Motor 与 MindIE-LLM 官方以 Mulan PSL v2 开源，MindIE-Motor 宣称可调度 vLLM-Ascend 与 SGLang，提供一键 PD 分离/混部、KV cache 亲和、Agent Hint 会话亲和、动态分桶、HPA、故障卡级缩容、D2D 权重直传，并覆盖 Ascend 950PR/DT；vLLM-Ascend 为 Apache-2.0 社区插件（API 3,204 stars），版本节奏与 vLLM 对齐（README 列 v0.7.3 2025-05 至 v0.30.0 2026-10）；LMDeploy 支持 Ascend/MetaX/Cambricon；SGLang 已支持昇腾 A2/A3/950PR/DT 与摩尔线程 MTT S5000；KTransformers 支持昇腾 NPU + CPU 专家卸载。风险在于 CANN/驱动与部分运行时仍闭源，MindIE 家族多组件许可不一致，第三方资料对 MindIE 许可的标注已经过时；必须逐组件 SBOM、锁定版本矩阵、区分"开源调度/引擎"与"闭源运行时"，并在目标硬件上按型号、精度、并发实测，不可引用厂商或第三方表。

表 10：推荐部署组合（口径为建议而非性能承诺；每个组合需在目标硬件自测并附 benchmark 证据）

| 场景 | 推荐组合 | 关键注意事项 |
|---|---|---|
| 通用 NVIDIA 私有化池 | vLLM 作为默认，SGLang 作第二引擎；Triton 补充非 LLM 模型；TEI 独立 RAG | 锁定 minor 版本；OpenAI/Anthropic 兼容回归；KV 路由可选 |
| 昇腾信创集群 | MindIE-Motor + vLLM-Ascend/SGLang 或 MindIE-LLM；LMDeploy 备选 | CANN 与驱动版本矩阵；卡级故障与 PD 调度；SBOM 区分闭源运行时 |
| 低 GPU 预算 MoE | KTransformers + SGLang/llama.cpp 组合评估 | CPU 内存带宽与延迟风险；必须实测；仅适合特定模型 |
| 边缘/离线一体机 | llama.cpp、LocalAI（多模态）、MLC（Web/移动）、Ollama（开发入口）、TEI（RAG） | 模型包签名、离线安装、add-ons 沙箱、遥测默认关闭 |
| 多模型企业平台 | AIHub 自建控制面 + vLLM/SGLang worker + LMCache/Dynamo 类编排 | 避免两层路由冲突；模型版本、KV 隔离与配额统一 |
| NVIDIA 性能极限场景 | TensorRT-LLM + Triton/Dynamo | 混合许可逐目录法务审查；Triton 的 TRT-LLM backend 容器在 NVIDIA AI Enterprise PB6 被移除并迁移到 vLLM backend |
| 存量迁移 | TGI/FastChat 存量服务迁移到 vLLM/SGLang | TGI pushed_at 2026-03-21 且 archived=true（2026-12-04 API）、FastChat 最后提交 2025-06-02（ATOM），迁移包应含配置转换、压测与回归 |

多模型、多版本与热切换目前没有开源组件全部包办。可落地模式有四类：多实例加网关路由（所有引擎通用，最可控）；适配器级热切换（LoRA，多引擎支持）；副本滚动重配或权重重载（Xinference 同一 model ID 多引擎副本、副本逐个 reload、运行时重配不重载权重；LMDeploy Update Weights API；vLLM model_loader.reload.direct 与 RLHF weight transfer/Layerwise reload，原子性需按版本验证）；KV 前缀与驻留感知路由（Dynamo、LMCache、vLLM production-stack、MindIE-Motor KV 亲和）。Triton 提供模型仓库多版本策略（latest/all/specific）与显式加载控制，可作为非 LLM 与通用模型版本治理补充，但其 LLM 优化依赖 vLLM backend。企业级"版本原子切换 + 会话不中断 + 失败自动回滚 + 完整审计"仍需自建，这是 AIHub Model Control Plane 的核心 build 项：统一 Model/Revision/Replica 三层元数据、模型 digest、副本灰度、健康检查、会话粘性、回滚与证据留存。

表 11：多版本与热切换能力对照（口径：官方文档/README；未见内建=本轮证据未见，可能需外部编排；判断=基于架构的推断）

| 项目/层 | 多模型/多版本入口 | 热更新或权重重载 | 路由与 KV 能力 | 结论 |
|---|---|---|---|---|
| vLLM | 单进程单主模型 + 多 LoRA；多模型靠多实例 | model_loader.reload.direct 文档；RLHF weight transfer 路径 | 本身无强路由，配 production-stack/网关 | 作为 worker 由控制面灰度，需版本化原子性测试 |
| SGLang | OpenAI server；多模型通常靠编排 | 未见权威原子热重载文档 | 生态 RBG/llm-d/Ray/Dynamo；RadixAttention | 高吞吐 worker，版本治理外置 |
| LMDeploy | OpenAI/Anthropic 兼容 server、Distributor | Update Weights API | Distributor Server、PD 调度 | 权重重载有官方入口 |
| TensorRT-LLM | 多实例；Triton/NIM/Dynamo 集成 | 未见统一热切 API | 依赖 Triton/Dynamo | 高性能受限 NVIDIA |
| llama.cpp、Ollama | 单模型实例或本地模型生命周期 | 模型载入/卸载，非事务化权重热切 | 无内建路由 | 边缘轻量，治理外置 |
| Xinference | 同一 model ID 混合引擎副本，400+ 模型注册 | 副本逐个 reload；运行时配置热改不重载权重 | 分布式 worker/replica、P/D 分离、Xavier 前缀缓存 | 最接近模型管理控制面 |
| Triton | 模型仓库多版本策略 latest/all/specific | 显式/poll 模型加载控制 | 请求级 batching/ensemble，非 KV 路由 | 通用模型版本治理补充 |
| MindIE-Motor | 调度 vLLM-Ascend/SGLang | D2D 权重直传加速重启；原子权重重载未见 | PD 分离/混部、KV 亲和、会话亲和、动态分桶、HPA | 昇腾集群控制面 |
| Dynamo | 多节点多引擎编排 | 未见权重重载 | KV-aware routing、多级 KV cache、自动扩缩 | 数据中心编排层 |
| LMCache | KV 数据层 | 共享前缀 KV，不负责模型版本 | 供引擎与路由复用的 KV 复用 | 数据层组件 |
| vLLM Semantic Router | 多模型语义路由 | 热重载未核验 | 语义/难度/成本路由、工具策略、审计证据 | 路由层候选 |

边缘与私有化的交付要求与中心集群不同。toG 客户通常要求国产化、离线、数据不出域、模型版本可追溯、可回滚、可灰度与审计：镜像、模型包、驱动、量化文件全离线；遥测默认关闭并可配置；容器与 wheel 供应链校验；SBOM 与许可证声明随包交付；SLA 需覆盖故障卡级缩容与降级路径（如 llama.cpp CPU 兜底）；评测与压测报告绑定目标硬件。toM 企业客户更看重多租户隔离、模型目录、预算与成本归因、SSO/RBAC、K8s 弹性、PD 分离与灰度发布；引擎本身未提供完整租户治理，必须由网关与控制面补齐。边缘产品要把模型包签名、离线更新、设备遥测与合规开关、add-ons 白名单与沙箱作为默认能力，LocalAI add-ons 同 OS 用户运行与未签名安装包的风险应在交付层修正。

## 8 模型生态、制品格式与国产/开源模型

模型接入已形成"目录 + 元数据 + 制品 + 接口 + 评测 + 治理"六层，不可把目录问题误当推理问题。目录与身份层要解决 canonical ID、revision、哈希、别名与来源 Hub；元数据层依赖模型卡 YAML、config.json、架构、模态、上下文、工具/思考能力与许可；制品层由 safetensors 分片、tokenizer.json、chat_template、GGUF/ONNX 衍生件构成；接口层既有库级统一 API，也有 OpenAI-compatible HTTP 与原生 REST；评测与治理层决定模型能否上架与路由。Hugging Face 以 transformers（API 精确 169,600 stars、Apache-2.0、2026-12-04 仍 push）、huggingface_hub、safetensors、tokenizers 形成模型定义与分发事实标准；sentence-transformers 已迁至 HF 组织；2026-02-20 ggml/llama.cpp 团队加入 Hugging Face（[官方博客](https://huggingface.co/blog/ggml-joins-hf)），使 GGUF 本地制品格式也进入其生态半径。Hub 规模在 2026-11 的教材口径为超过 300 万个公开模型；商业化上 Pro 9 美元/月、Team 20 美元/用户/月、Enterprise 50 美元/用户/月（[官方定价页](https://huggingface.co/pricing)搜索快照）。2026-08 有"接洽约 130 亿美元估值出售"的未确认报道（[TechCrunch](https://techcrunch.com/2026/08/24/hugging-face-reportedly-in-talks-to-be-acquired-for-13b/)），2026-09 又有 Nvidia 同意以约 129.3 亿美元收购的媒体报道（[Fool 报道](https://www.fool.com/investing/2026/09/03/nvidias-1293-billion-hugging-face-deal-expands-jensen-huangs-ai-platform-beyond-chips/)；[India Today 交易状态](https://www.indiatoday.in/technology/news/story/nvidia-says-open-source-ai-plans-remain-unchanged-after-jensen-huangs-exit-3041251-2026-11-18)），截至材料时点未见完成公告；无论交易结果如何，单厂商集中度都是 AIHub 必须用双 Hub 与内部 manifest 对冲的风险。

ModelScope 是中国区不可回避的第二目录中心。modelscope 库提供统一 pipeline、Trainer、snapshot_download 与模型/数据集中心；REST API 可读取 Architectures、ModelType、Frameworks、License、Downloads、Stars、LastUpdatedTime、BackendSupport 等字段，是能力发现的高价值来源，但元数据质量参差，例如 DeepSeek-V3 页面 License 字段为空、不同模型 README 内容类型异常。平台官方 2026-03 口径为 2,500 万用户、17 万开源模型、MCP 服务不到一年调用超 16 亿次、Qwen 衍生模型超 3.4 万（[科技日报](https://www.stdaily.com/web/gdxw/2026-03/22/content_490099.html)）；D2L 2026-11 口径为超过 28 万模型；另有 2026-11 二手报道 12 万开源模型与 5,500+ MCP，本文分别标注不合并。Ollama library 是"模型库/制品分发 + 本地接口"的代表，/api/tags 与 /api/show 返回模板、参数、license、Modelfile 等元数据，但它是精选与重新打包制品，模型卡与模板可能与官方权重不同，不可作为唯一真值。ms-swift 与 LLaMA-Factory 在其模型表中维护模型 ID、默认模板、Agent 模板、依赖与训练支持，事实上承担模型适配矩阵；这些字段结构与 Hugging Face 模型卡、ModelScope API、Ollama tags、LiteLLM 成本 map 互不兼容，决定了 AIHub 需要归一化 manifest。

模型格式分工已经稳定。Safetensors 采用 8 字节小端头长 + JSON header + data_offsets 的零拷贝结构，支持 __metadata__，避免 pickle 执行风险，是训练与分发的默认主权重格式；tokenizers 以 Normalizer→PreTokenizer→Model→PostProcessor→Decoder 流水线生成 tokenizer.json，而 chat_template 通常在 tokenizer_config.json 或模型卡模板中，这是接入测试最高频的隐性故障点；GGUF 是包含模型元数据与张量的本地/量化容器，转换工具与量化类型带来质量差异，许可证必须随再分发传递；ONNX 以 protobuf 定义 ModelProto/GraphProto 与 opset，解决跨框架图交换，不保证算子等价或运行时性能，适合作为可移植推理制品。三者不可互相替代，应分别进入制品清单：源格式、转换工具与版本、量化方案、源制品哈希、转换后哈希、回归评测结果都要记录。

表 12：模型制品格式对比（口径：官方文档与规范；风险为本项目分析）

| 维度 | Safetensors | GGUF | ONNX |
|---|---|---|---|
| 定位 | 训练/分发主权重格式 | 本地/量化模型容器 | 跨框架推理图与算子标准 |
| 规范 | 8 字节头长 + JSON header + data_offsets，zero-copy | 二进制元数据 + 张量，docs/gguf.md 规范命名 | protobuf IR + opset + checker 工具 |
| 安全 | 设计避免 pickle 执行 | 依赖转换工具与元数据校验 | 依赖图与算子校验 |
| 生态事实标准方 | Hugging Face 主导 | ggml 社区，团队 2026-02 加入 HF | LF AI & Data 基金会 |
| 主要风险 | 分片、许可与语义缺失 | 量化质量、转换工具漂移、重新打包 | opset 与算子覆盖、动态 shape |
| AIHub 要求 | 默认主格式、哈希与签名 | 解析元数据、记录转换链、回归评测 | 可选制品，按目标后端实测 |

模型家族层面，2026 年的发布节奏已超过目录与评测更新速度，必须把"开放权重版本"与"商业 API 版本"分开注册。Qwen 开放仓库为 QwenLM/Qwen3.8（Apache-2.0），README 口径覆盖 Qwen3.5/3.6/3.8；Qwen3.8-27B 在 ModelScope 的 License 为 apache-2.0、下载 1,132,666（[ModelScope API](https://modelscope.cn/api/v1/models/Qwen/Qwen3.8-27B)）；API 侧已出现 qwen3.5-plus、qwen3.6-plus、qwen3.8-max、qwen4-max，按 0–256K 与 256K–1M 分档计价，例如 qwen3.5-plus 输入/输出 0.4/2.4 美元每百万 token、qwen3.6-plus 0.5/3、qwen3.8-max 2/6、qwen4-max 1.5/4.5（国际区口径，[Model Studio 定价](https://www.alibabacloud.com/help/en/model-studio/model-pricing)快照）。GLM 当前开放仓库为 zai-org/GLM-5（代码 Apache-2.0，权重 MIT，ModelScope 下载 1,010,119，[ModelScope API](https://modelscope.cn/api/v1/models/ZhipuAI/GLM-5)），仓库口径含 GLM-5/5.1/5.2/5.3；智谱 2026-01-08 港交所上市，2025 收入 7.243 亿元人民币、同比 +131.9%、毛利率 41.0%、经调整净亏损 31.82 亿元、研发开支 31.80 亿元，API 价格累计上调 83%，Coding Plan 付费开发者 24.2 万，截至 2026-03 注册用户 400 万（[21 世纪经济报道](https://www.21jingji.com/article/20260401/herald/38fabec652c1a2f0b6f5a33d331d8342.html)）。DeepSeek 开放权重主线是 V3 仓库（MIT，徽章约 105k stars），V4 采用 1M 上下文、thinking/非 thinking、工具调用、Responses API 与 Anthropic API，模型 ID deepseek-flash 对应 V4.1-Flash-1017、deepseek-v4-pro 对应 V4-Pro-0813，旧名自动重映射并退役；V4 权重在 ModelScope 为 MIT，V4-Pro 下载 244,796、V4-Flash 731,174（[V4-Pro ModelScope](https://modelscope.cn/api/v1/models/deepseek-ai/DeepSeek-V4-Pro)；[V4-Flash ModelScope](https://modelscope.cn/api/v1/models/deepseek-ai/DeepSeek-V4-Flash)）；V4 没有官方 GitHub 仓库，Microsoft Threat Intelligence 2026-04-24 指出发布当天出现仿冒 GitHub 仓库投毒（[公开威胁情报帖](https://www.linkedin.com/posts/microsoft-threat-intelligence_on-april-24-2026-within-hours-of-the-deepseek-activity-7457128129720119296-piPN)）。DeepSeek 官方定价（2026-12-04，[官方 pricing](https://api-docs.deepseek.com/quick_start/pricing)）为 1M 输入 cache miss 闲时/峰时 flash 0.15/0.3 美元、pro 0.66/1.32 美元，1M 输出 flash 0.6/1.2 美元、pro 1.98/3.96 美元；2026-09 有 ARR 超 10 亿美元、8 月 API 涨价 2.3–4.5 倍与计划 IPO 的报道（[36Kr 引 The Information](https://eu.36kr.com/en/p/3998096784562053)）。MiniCPM/MiniCPM-V 是端侧代表，MiniCPM5 1B/2B/15B-A2.5B，MiniCPM-V 4.7 支持图像/视频/OCR（2026-10-12 开源，含 35B-A3B MoE 与 1B，[OpenBMB Changelog](https://openbmb.cn/docs/en/changelog)），当前模型卡为 Apache-2.0，但历史权重使用《MiniCPM 模型社区许可协议》并要求商用登记，必须逐版本核验；面壁智能 2026H1 累计融资超 50 亿元、估值超 200 亿元（2026-07 [智东西报道](https://zhidx.com/news/43120.html)）。Gemma 4 起权重与代码改为 Apache-2.0（[官方公告](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)），旧版 Gemma 权重仍受 [Gemma Terms](https://gemma.ai/resources/terms.md) 与 Prohibited Use Policy 约束；Llama 4 使用自定义 [Community License](https://dev.meta.ai/llama/llama4/license)，超过 7 亿前月活需单独商业授权；Mistral 以 Apache-2.0 与 [MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) 等混合，需逐模型卡判断。

表 13：重点模型家族开放权重与商业 API 对齐（口径：官方模型卡、ModelScope API、官方文档与公开报道，2026-12-04；下载量为 ModelScope API 快照，非全网分发量）

| 家族/仓库 | 开放权重许可 | 最新开放系列与规模信号 | 商业 API 观察 | 接入风险 |
|---|---|---|---|---|
| Qwen/Qwen3.8 | Apache-2.0 | Qwen3.5/3.6/3.8；Qwen3.8-27B 下载 1,132,666（[ModelScope API](https://modelscope.cn/api/v1/models/Qwen/Qwen3.8-27B)） | qwen3.5-plus 至 qwen4-max，按 256K/1M 分档（[Model Studio 定价](https://www.alibabacloud.com/help/en/model-studio/model-pricing)） | API 版本领先开放权重，别名与价格错位 |
| GLM/GLM-5 | 代码 Apache-2.0，权重 MIT（[ModelScope API](https://modelscope.cn/api/v1/models/ZhipuAI/GLM-5)） | GLM-5/5.1/5.2/5.3；权重下载 1,010,119 | 2025 收入 7.243 亿元；API 累计涨价 83%（[21 世纪经济报道](https://www.21jingji.com/article/20260401/herald/38fabec652c1a2f0b6f5a33d331d8342.html)） | 商业版本与开放权重错位，价格上行 |
| DeepSeek V3/V4 | MIT（V4 ModelScope 标注 MIT，[V4-Pro](https://modelscope.cn/api/v1/models/deepseek-ai/DeepSeek-V4-Pro) 与 [V4-Flash](https://modelscope.cn/api/v1/models/deepseek-ai/DeepSeek-V4-Flash)） | V4-Pro/V4-Flash；下载 244,796 与 731,174；1M 上下文 | 输入闲时/峰时分档，旧模型名重映射退役（[官方 pricing](https://api-docs.deepseek.com/quick_start/pricing)） | 无官方 V4 GitHub，仿冒投毒；别名不稳定 |
| MiniCPM/MiniCPM-V | 当前 Apache-2.0，历史社区协议与商用登记 | MiniCPM5 1B/2B/15B-A2.5B；MiniCPM-V 4.7 含 OCR（[OpenBMB Changelog](https://openbmb.cn/docs/en/changelog)） | 面壁端侧商业化（[智东西](https://zhidx.com/news/43120.html)）；V 系列曾有公共免费 API | 逐版本条款差异，量化质量与许可公告滞后 |
| Gemma | Gemma 4 Apache-2.0；旧版 [Terms](https://gemma.ai/resources/terms.md) + PUP；Gemma 4 [Apache 公告](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html) | Gemma 4 模型与权重改为 Apache | Google 商业 API 另计 | 旧版权重限制与禁止用途需传递下游 |
| Llama | Llama 4 Community License（自定义非 OSI，[许可原文](https://dev.meta.ai/llama/llama4/license)） | Llama 4 系列 | Meta API/云伙伴另计 | 7 亿前月活阈值、用途与品牌条款 |
| Mistral | Apache-2.0 与 [MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) 等混合 | Mistral 开放模型与推理参考实现 | Mistral Large 0.5/1.5 美元每百万 token（[官方 pricing](https://mistral.ai/pricing)，2026-06 快照） | MNPL 默认阻断商业托管与再分发 |

embedding 与 rerank 已是独立能力面。sentence-transformers（API 精确 19,333 stars、Apache-2.0、PyPI 6.3.0）同时提供 SentenceTransformer、CrossEncoder、SparseEncoder、MultiVectorEncoder 与多模态输入；FlagEmbedding（MIT）提供 BGE 系列，BGE-M3 支持 100+ 语言、8192 tokens、dense/sparse/multi-vector 三种输出，BGE reranker 为 cross-encoder；ModelScope 下载量显示 BGE-M3 约 358 万、BGE-reranker-v2-m3 约 197 万、Qwen3-Embedding-8B 约 163 万，许可分别为 MIT、Apache-2.0、Apache-2.0；Answer.AI 的 rerankers 用统一 API 聚合 cross-encoder/T5/ColBERT、RankGPT/RankLLM、Cohere/Jina/MixedBread/Pinecone/Isaacus API 与 FlashRank（ONNX CPU）。TEI 负责服务化；EvalScope 覆盖 Embedding/Reranker 与 MTEB/RAGEval 后端。AIHub 必须把 embedding 维度、pooling、归一化、距离函数、指令前缀、最大长度、是否稀疏/多向量、rerank 分数校准与语言覆盖作为模型能力字段；这些字段变化会导致索引不兼容与检索效果回归，升级必须触发重建与评测，而不是只换 endpoint。

表 14：embedding/rerank 生态对照（口径：官方 README/PyPI/ModelScope API，2026-12-04；下载量为 ModelScope 快照口径；stars 徽章口径见第 1 节统一说明，Shields JSON 采集日 2026-12-04，四舍五入）

| 项目/模型 | 类型 | 关键能力 | 许可 | 规模/证据 | AIHub 用途 |
|---|---|---|---|---|---|
| sentence-transformers | 库 | bi-encoder、cross-encoder、sparse、multi-vector、多模态 | Apache-2.0 | 19,333 stars（API） | embedding/rerank 统一契约与基线 |
| FlagEmbedding/BGE-M3 | 模型与库 | 100+ 语言、8192 tokens、dense/sparse/multi-vector | MIT | BGE-M3 下载 3,582,276 | 中文/RAG 默认基线 |
| BGE-reranker-v2-m3 | 模型 | cross-encoder 排序 | Apache-2.0 | 下载 1,973,021 | rerank 基线 |
| Qwen3-Embedding-8B | 模型 | 大模型 embedding | Apache-2.0 | 下载 1,633,781 | 高精度检索候选 |
| answerdotai/rerankers | 库 | 统一多后端 rerank API | Apache-2.0 | 约 1.6k stars（徽章） | 多后端适配与对比 |
| TEI | 服务 | dynamic batching、embedding/rerank、air-gap | Apache-2.0 | 约 5.2k stars（徽章） | 自托管 embedding/rerank 服务 |
| EvalScope | 评测 | Embedding/Reranker/MTEB/RAGEval 后端 | Apache-2.0 | 约 3.8k stars（徽章） | 索引兼容与效果回归 |

## 9 许可证、数据、供应链与合规

AIHub 的许可证治理必须从源代码 SCA 扩展到四层资产：代码与容器、模型权重、数据集与训练材料、API/托管服务条款。工具链已经成熟，不应重写扫描器；真正缺的是 AI 专属元数据与可执行门禁。对每一个上架物，平台至少要回答四个问题：谁发布、内容是什么、适用什么许可、在哪些地区与用途可用。推荐五字段 schema：code_license、weights_license、dataset_license、api_terms、acceptable_use_policy，并附许可原文版本、来源 URL、抓取时间、SPDX 表达式或 LicenseRef、义务清单（归属、NOTICE、用途限制、月活阈值、禁止再分发、网络源码义务）与审批记录。代码许可与权重许可分离是最高频误判：Gemma 旧版权重受 Gemma Terms 约束，仓库代码的 Apache-2.0 不可自动套用；Qwen3 模型卡 Apache-2.0 但仓库许可元数据缺失需以模型卡为准并逐 checkpoint 归档；Mistral 仓库代码 Apache-2.0 不代表每个权重可用；DeepSeek 官方只说明 V3-0324 起按 MIT 发布，历史 checkpoint 不可回溯假设。

表 15：代码许可证义务与 AIHub 策略（口径：条款总结基于 OSI 官方许可证页与 SPDX/官方许可文本，不构成法律意见；AIHub 策略为平台默认策略，例外需法务审批）

| 许可证 | 核心义务与触发 | 专利与商标 | SaaS/托管影响 | AIHub 默认策略 |
|---|---|---|---|---|
| MIT | 保留版权与许可声明 | 无明示专利许可；无商标许可 | 通常可闭源托管，需归属文件 | 自动允许 |
| BSD-3-Clause | 保留声明；不得用作者名背书 | 无明示专利许可 | 通常可闭源托管 | 自动允许，禁背书条款写入再分发 |
| Apache-2.0 | 保留版权/NOTICE，修改声明，提供许可副本 | §3 明示专利授权与终止；§6 不授予商标 | 可闭源 SaaS，需 NOTICE 与专利风险条款 | 自研出站默认许可 |
| MPL-2.0 | 文件级 copyleft：默认允许未修改作为独立进程或动态链接使用；修改的 MPL 文件须履行文件级 copyleft（保留/公开修改文件）并由 CI 检查；静态组合/嵌入/修改后分发需法务评审 | 有专利授权/终止机制 | 可作为更大作品一部分 | 默认允许未修改、独立进程或动态链接使用；修改文件须履行文件级 copyleft 与 CI 检查；静态组合/嵌入/修改后分发转法务评审；例外需 owner 与到期日 |
| LGPL-3.0 | 库级 copyleft；修改库需源码与可重链接条件 | 与 GPLv3 专利条款衔接 | 动态链接或独立进程可降低传染，但需满足替换条件 | 人工审批，优先未修改动态链接或独立服务 |
| GPL-3.0 | 分发衍生作品需以 GPL 提供完整对应源码 | 明示专利授权与终止 | 分发二进制/容器会触发；内部与 SaaS 需具体分析 | 核心默认禁止直接嵌入，分发需审批与源码方案 |
| AGPL-3.0 | GPL 义务 + §13 网络交互用户可获取对应源码 | 同 GPLv3 | 修改后作为网络服务可能触发源码提供 | 禁止进入核心托管路径，仅隔离服务且需商业授权或法务批准 |
| BUSL-1.1 | 非 OSI；版本 Change Date 转换许可，生产使用限制 | 按各家条款 | 参数逐版本不同 | 核心默认禁止，LicenseRef 记录完整文本与参数 |
| SSPL | 非 OSI；提供服务需更宽服务栈源码义务 | 按条款 | 托管影响大 | 核心默认禁止 |
| Elastic License 2.0 | 非 OSI；限制作为托管/管理服务提供 | 按条款 | 直接影响多租户托管 | 核心默认禁止；仅隔离内部用途 |
| Commons Clause | 附加"不得销售主要价值来自该软件的衍生服务" | 依底层许可 | 商业化受限 | 视为非开源，核心默认禁止 |
| 修改版 Apache（如 Dify） | 多租户运营需商业许可、Logo 限制 | 依附加条款 | 白标与托管需授权 | 取得商业授权或客户侧单租户部署 |

表外但同等重要的是源码可用/非 OSI 许可：BUSL、SSPL、Elv2 与 Commons Clause 不可按开源默认放行；许可变更也有真实生态后果，例如 Redis 2024 年切换许可后出现 Valkey 分支，2025 年 Redis 8 又增加 AGPLv3 选项。AIHub 应以 SPDX LicenseRef 记录完整许可文本与参数，而不是只写"自定义"。

数据与知识产权侧要区分输入侧（训练数据、代码、权重来源许可）、平台侧（托管、复制、分发、微调、推理产生的副本）与输出侧（用户 prompt、输出与衍生数据）。美国版权局 2025-01-29 发布的 AI 报告第二部分认为纯 AI 生成材料不满足人类作者要求，仅提供 prompt 通常不足以构成作者性，但人类可保护的表达、选择编排或修改可能受保护；因此平台不可承诺"输出必然可版权"或"输出独占"，应在条款中分配用户与平台权利、设置责任限制与侵权投诉流程。训练数据风险包括抓取内容版权、数据库权利、网站条款、TDM 例外与 opt-out、个人数据与隐私、输出复现训练内容的可能性；EU AI Act 要求 GPAI 提供者制定版权合规政策并按模板公开训练内容摘要。AIHub 若只托管第三方模型，应在模型卡与上架材料中要求提供方声明数据来源、许可、TDM 合规与训练摘要；若自行训练或微调，需记录数据谱系、许可链与删除/退出机制。数据集许可需区分 CC BY（署名）、CC0（弃权）、CC BY-SA（同类共享）、CC BY-NC（非商业）、ODbL（数据库同类共享）与自定义 OpenRAIL/合同条款；数据集卡片上的 license 字段只是声明，不是权利证明。商标与代码许可分离：Apache-2.0 §6 不授予商标，Llama、Gemma、Qwen、DeepSeek 等名称与标志受各自政策约束，AIHub 只做描述性使用，不把模型商标用作产品名或暗示背书。

表 16：模型权重许可证分层与处理（口径：截至 2026-12-04 可核验官方页面或模型卡；商业使用判断为平台准入建议，不构成法律意见）

| 模型家族 | 许可与关键条款 | 商业使用条件 | AIHub 处理要点 | 来源 |
|---|---|---|---|---|
| Llama 4 | Llama 4 Community License，自定义非 OSI；2025-04-05 生效；超过 7 亿前月活需向 Meta 申请商业许可 | 有条件，规模阈值触发单独授权 | 显著展示非 OSI；核验具体许可版本、月活阈值、用途与品牌政策；一键接受不替代法律审查 | [Llama 4 License](https://dev.meta.ai/llama/llama4/license) |
| Gemma 旧版 | Gemma Terms of Use 与 Prohibited Use Policy | 有用途限制，需逐模型核验 | 旧版权重接受条款并记录版本；禁止用途传递给下游 | [Gemma Terms](https://gemma.ai/resources/terms.md) |
| Gemma 4 | 模型与权重改为 Apache-2.0 | 宽松商业可用，遵守 Apache 义务 | 与旧版分流；保留 NOTICE/归属与专利条款 | [Google 开源博客](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html) |
| Qwen3/Qwen3.8 | 模型卡 LICENSE 为 Apache-2.0；仓库许可元数据缺失或不一致 | 宽松商业可用，按模型卡 | 逐 checkpoint 归档 LICENSE；保留 NOTICE；仓库与模型卡不一致时人工审批 | [Qwen3 LICENSE blame](https://huggingface.co/Qwen/Qwen3-14B/blame/40c069824f4251a91eefaf281ebe4c544efd3e18/LICENSE) |
| DeepSeek V3 起 MIT | 官方说明 V3-0324 起权重采用 MIT（与 R1 相同）；历史 checkpoint 逐版本核验 | 新版本宽松可用 | 区分权重许可与 API 服务条款；来源哈希与白名单；V4 无官方 GitHub | [DeepSeek 发布说明](https://api-docs.deepseek.com/news/news250325/) |
| Mistral | 多数开放模型 Apache-2.0，部分模型 MNPL（仅非商业）或其他条款 | 视模型而定 | MNPL 默认阻断商业托管与再分发，需审批 | [Mistral MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) |
| MiniCPM | 当前模型卡 Apache-2.0；历史版本使用 MiniCPM 模型社区许可协议并要求商用登记者 | 逐版本判断 | 逐 checkpoint 核验并保留许可公告证据 | 模型卡与 ModelScope License 字段 |
| GLM-5 | 仓库代码 Apache-2.0，ModelScope 权重 License 为 MIT | 代码与权重分别遵守 | 五层 schema 分别登记，不混用 | ModelScope API 与仓库 LICENSE |
| OpenRAIL | 行为限制加开放权重；因用途限制不被 OSI 视为开源 | 通常允许但受限 | 使用限制传递到下游条款与 API 可接受使用政策 | 许可原文 |
| 数据集 CC/ODbL | CC BY 需署名；CC BY-SA/ODbL 同类共享；CC BY-NC 非商业；CC0 弃权 | 依许可 | 数据集许可与模型许可分开；保留数据源、版本、许可与删除机制 | Creative Commons 与 ODbL 官方文本 |

供应链安全的重心正从包漏洞转向制品与模型 provenance。CISA 与伙伴机构于 2026-07-29 发布 2026 Minimum Elements for a Software Bill of Materials，更新并替代 NTIA 2021 版本，适用范围明确包括开源软件、AI 软件与 SaaS，并吸收 90 多条公众意见；SPDX 是 ISO/IEC 5962:2021 标准化基础（SPDX 2.2.1），SPDX 3.x（2024）扩展 AI/数据集描述；CycloneDX 已标准化为 ECMA-424，并提供 SBOM、ML-BOM、VEX 等 BOM 类型。建议每个发布物同时产出 SPDX 与 CycloneDX SBOM，模型制品额外产出 ML-BOM，记录基座模型、权重哈希、tokenizer、推理框架、适配器/LoRA、数据集及许可证；容器内嵌软件包 SBOM；以 VEX 说明不受影响或不可利用的 CVE；SBOM 必须签名并与构建 provenance 绑定，SBOM 本身不是安全证明。

Sigstore 的 keyless 流程用 OIDC 身份换取 Fulcio 短时证书，签名事件写入 Rekor 透明日志，验证方按身份、签发方、透明日志与时间戳策略核验；cosign 提供签名、验证与 OCI registry 存储，Notation 提供 Notary v2 的 OCI 签名与信任策略，ORAS 提供通用 OCI 制品分发，in-toto 提供供应链步骤与 attestation 框架；SLSA Build track 从 L1 到 L3 分级 provenance，并有 Source track。OpenSSF Model Signing v1.0（2025-04）支持任意格式与尺寸模型的签名与验证，可使用 Sigstore、自签证书或密钥对，对应实现 sigstore/model-transparency。CVE-2024-3094（xz-utils 后门）CVSS 10.0，说明仅看源码审阅与包名信任不足；模型托管的最大技术风险是 pickle 等格式的反序列化执行，CCS 2025 的 PICKLEBALL 论文摘要称 44.9% 的 Hugging Face 流行模型仍使用不安全 pickle 格式，CSA 研究指出 PickleScan 黑名单可被绕过，恶意仓库还涉及 typosquatting、Spaces 窃密与 CI 盲目执行模型；safetensors 只解决格式层的一部分问题，不证明模型安全、许可合规或来源可信。

表 17：许可与供应链工具矩阵（口径：项目能力与许可来自官方仓库/README/徽章；stars 为 2026-12-04 口径：标 API 者为 GitHub API 精确值，带≈者为 Shields.io GitHub stars badge JSON 近似值（OWNER/REPO 由工具名列对应仓库推导，四舍五入）；采纳建议为平台工程口径）

| 工具/标准 | 作用 | 许可 | 规模口径 | AIHub 采纳要点 |
|---|---|---|---|---|
| sigstore/cosign | 制品签名与验证，keyless OIDC | Apache-2.0 | 6,503（API，2026-12-04） | 制品与模型签名主力，透明日志监控 |
| sigstore/sigstore | 签名与验证原语 | Apache-2.0 | ≈539 stars（徽章） | 库级集成 |
| sigstore/model-transparency | 模型文件签名与验证 | Apache-2.0 | ≈252 stars（徽章） | 低星关键项目，模型签名实现 |
| slsa-framework/slsa | 供应链完整性分级 | 未核验 | ≈2k stars（徽章） | 定义 Build/Source track 目标 |
| slsa-github-generator | 生成 provenance | Apache-2.0 | ≈609 stars（徽章） | 托管构建 provenance |
| in-toto/in-toto | 供应链步骤与 attestation | 未核验 | ≈1.1k stars（徽章） | 构建链接与签名材料 |
| ossf/scorecard | 仓库健康与风险检查 | Apache-2.0 | ≈5.9k stars（徽章） | 第三方仓库准入评分 |
| anchore/syft | SBOM 生成 | Apache-2.0 | 10,020（API，2026-12-04） | 容器与依赖 SBOM |
| anchore/grype | 漏洞匹配 | Apache-2.0 | ≈13k stars（徽章） | 镜像与 SBOM 扫描 |
| aquasecurity/trivy | 漏洞与 SBOM 扫描 | Apache-2.0 | ≈40k stars（徽章） | CI 快速扫描 |
| google/osv-scanner | 依赖漏洞扫描 | Apache-2.0 | ≈12k stars（徽章） | 锁文件/SBOM 扫描 |
| DependencyTrack | SBOM 台账与持续监控 | Apache-2.0 | ≈4.6k stars（徽章） | 持续许可证与漏洞台账 |
| oss-review-toolkit/ort | 依赖解析与许可证报告 | Apache-2.0 | ≈2.1k stars（徽章） | 许可证策略编排 |
| scancode-toolkit | 文件/片段许可证识别 | 未核验 | ≈2.7k stars（徽章） | 片段级版权与许可证据 |
| FOSSology | 集中式许可证审查 | GPL-2.0 | ≈1.1k stars（徽章） | 独立隔离部署，注意自身 copyleft |
| spdx/spdx-spec | 许可证表达式与 BOM 标准 | 未核验 | ≈396 stars（徽章） | SPDX 3.x AI/数据集字段 |
| CycloneDX/specification | SBOM/ML-BOM/VEX 数据模型 | Apache-2.0 | ≈589 stars（徽章） | ML-BOM 主格式之一 |
| notaryproject/notation | OCI 签名与信任策略 | Apache-2.0 | ≈506 stars（徽章） | 双签名生态，避免单一工具锁定 |
| oras-project/oras | OCI 制品推送与拉取 | Apache-2.0 | ≈2.5k stars（徽章） | 模型、签名、SBOM 统一分发 |
| huggingface/safetensors | 安全张量格式 | Apache-2.0 | ≈4.1k stars（徽章） | 默认权重格式 |
| guacsec/guac | 供应链证据图 | Apache-2.0 | ≈1.6k stars（徽章） | SBOM/签名/漏洞汇聚查询 |

监管在 2026 年处于"义务生效与时间表调整并存"状态。EU AI Act 的 GPAI 义务自 2025-08-02 适用，开源豁免是累积条件：自由/开源许可允许访问、使用、修改、分发且不 monetisation，参数/权重、架构与使用信息全部公开，且不是系统性风险模型；系统性风险模型仍需遵守全部 GPAI 义务。Article 53 要求技术文档、下游信息、版权政策与训练内容摘要；GPAI Code of Practice 于 2025-07-10 定稿；罚则最高为禁止行为 3500 万欧元或全球营业额 7%、其他义务 1500 万欧元或 3%。2026 年 Digital Omnibus on AI 将高风险义务推迟：独立 Annex III 系统至 2027-12-02，产品嵌入至 2028-08-02，部分透明度与标识有过渡安排；这不等于治理放松。美国 EO 14179（2025-01-23）撤销 EO 14110，转向 AI Action Plan，NIST AI RMF 1.0（2023-01-26）为自愿框架且 2026 正在修订；ISO/IEC 42001 是可认证的 AI 管理体系统，适合企业客户证明治理能力。出口管制与模型许可不可互相替代：BIS 于 2026-11-19 临时最终规则（91 FR 74970）正式撤回 AI Diffusion Rule 相关规定，同时对先进计算物项增加目的地许可要求并对远程访问设限；公开可得信息与软件在 EAR 下有排除/例外框架，但仍需 ECCN/管辖判断、制裁与实体清单筛查、最终用户与用途审查、deemed export 与再出口控制；ITAR 对国防技术数据与云托管有独立要求；欧盟两用物项条例 2021/821 及授权条例 2024/2547 更新清单；中国《两用物项出口管制条例》自 2024-12-01 施行。

中国合规是运营前置而非发布后补。面向境内公众的生成式 AI 服务适用《生成式人工智能服务管理暂行办法》（2023-08-15 施行），涉及内容安全、训练数据合法来源、用户投诉与实名等，具有舆论属性或社会动员能力的服务需安全评估与算法备案；《人工智能生成合成内容标识办法》与强制性国标 GB 45438-2025 于 2025-09-01 施行，要求显式与隐式标识以及传播平台核验；数据侧有数据安全法、个人信息保护法、《网络数据安全管理条例》（2025-01-01）与《促进和规范数据跨境流动规定》（2024-03-22）；《商用密码管理条例》2023-07-01 施行，涉及进口许可清单与出口管制清单；2026 年立法工作计划把"人工智能健康发展"列入立法调研/起草，截至材料时点未见生效的综合性人工智能法公开文本，不应把立法计划当既有义务。AIHub 若服务中国客户，需要境内实体与数据路径评估、本地内容审核与标识、算法备案准备，以及跨境调用境外模型时的数据出境与出口管制双向评估。

表 18：主要法域与框架的触发与行动（口径：公开官方页面与权威二手来源，2026-12-04；不替代具体法域律师意见）

| 法域/框架 | 关键要求与时点 | AIHub 触发 | 行动 | 来源 |
|---|---|---|---|---|
| EU AI Act GPAI | 义务 2025-08-02 适用；开源豁免需 FOSS 许可、公开权重/架构/使用信息且不 monetisation、非系统性风险；Article 53 文档/版权政策/训练摘要；罚则最高 3500 万欧元或 7% | 在 EU 提供或托管 GPAI、微调后以自有名义提供、分发 | 判定 provider/deployer/distributor 角色；技术文件与训练摘要；版权政策；系统性风险评估；对齐 Code of Practice | [AI Act 服务台 FAQ](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source) |
| EU Digital Omnibus on AI | 高风险义务推迟至 2027-12-02（独立 Annex III）与 2028-08-02（产品嵌入）；透明度义务仍重要 | 高风险场景、路线图 | 跟踪实施指引，不因延期放松治理 | [欧盟立法日程](https://www.europarl.europa.eu/legislative-train/theme-a-europe-fit-for-the-digital-age/file-digital-omnibus-on-ai) |
| 美国 NIST AI RMF | RMF 1.0 2023-01-26 自愿框架，2026 修订；EO 14179 撤销 EO 14110 | 联邦采购、企业客户合规期待 | 用 Govern/Map/Measure/Manage 做自查映射，跟踪修订 | [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)；[EO 14179](https://www.govinfo.gov/content/pkg/DCPD-202500170/html/DCPD-202500170.htm) |
| ISO/IEC 42001 | 可认证 AI 管理体系统；已有认证机构 | 企业招标与治理证书 | 建 AIMS，与 ISO 27001 和风险流程整合 | [UKAS 首个 AIMS 认证公告](https://www.ukas.com/resources/latest-news/ukas-grants-first-aims-accreditation/) |
| 中国生成式 AI | 暂行办法 2023-08-15；安全评估与算法备案（特定服务）；内容与数据义务 | 向境内公众提供模型/API/托管 | 本地审核、投诉与实名、数据来源合规、备案准备 | [生成式人工智能服务管理暂行办法](https://www.gov.cn/gongbao/2023/issue_10666/202308/content_6900864.html) |
| 中国内容标识 | 标识办法与 GB 45438-2025 于 2025-09-01 施行；显式与隐式标识、平台核验 | 输出文本/图像/音视频或作为分发平台 | 生成端标识、元数据、用户协议、平台核验与处置 | [标识办法答记者问](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm)；[GB 45438-2025](https://std.samr.gov.cn//gb/search/gbDetailed?id=301E0388CB75788DE06397BE0A0AE1B4) |
| 中国数据与密码 | 网络数据安全管理条例 2025-01-01；数据跨境规定 2024-03-22；商用密码管理条例 2023-07-01 | 个人信息/重要数据处理、跨境托管、含加密功能产品 | 分类分级、PIPL 合法性基础、出境评估/标准合同/认证、密码检测认证与进出口核查 | [商用密码管理条例](https://www.gov.cn/zhengce/content/202305/content_6875927.htm)；[数据跨境流动规定](https://www.gov.cn/gongbao/2024/issue_11366/202405/content_6954192.html) |
| 美国 EAR 与 ITAR | AI Diffusion Rule 经 2026-11-19 临时最终规则（91 FR 74970）撤回；先进计算新增目的地许可与远程访问限制；ITAR 技术数据与云托管 | 先进芯片/算力跨境访问、国防相关数据 | ECCN/管辖判断、制裁与最终用户筛查、地域与用途控制、审查记录 | [91 FR 74970](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)；[ITAR 22 CFR](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf)；[BIS 加密物项](https://www.bis.gov/learn-support/encryption-controls/encryption-items-not-subject-to-ear) |
| 欧盟两用物项 | 2021/821 及授权条例 2024/2547 更新清单 | 两用技术出口/经纪/过境 | 分类、许可与最终用途审查 | [授权条例 2024/2547](https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX%3A32024R2547&qid=1395832508417) |
| 中国两用物项 | 条例 2024-12-01 施行，统一许可与清单 | 技术出口、跨境合作 | 许可核查、合同条款与审计 | [两用物项出口管制条例](https://www.gov.cn/gongbao/2024/issue_11686/202411/content_6985161.html) |

AIHub 的许可策略建议分三级：Allow（MIT、BSD-2/3、Apache-2.0、ISC、CC0、公共领域）自动通过；MPL-2.0 默认允许未修改作为独立进程或动态链接使用；修改的 MPL 文件须履行文件级 copyleft（保留/公开修改文件）并由 CI 检查；静态组合/嵌入/修改后分发转法务评审；Review（LGPL-3.0 隔离、GPL-3.0 分发方案、AGPL-3.0 隔离服务、EPL、CC BY-SA/ODbL、OpenRAIL、自定义模型许可、非商业/研究许可）人工审批；Deny（BUSL/SSPL/ELv2/Commons Clause 进入可再分发核心、无许可或来源不明代码与权重、禁止商业/禁止再分发的数据集与模型、不符合出口管制与制裁要求的交付路径）。例外必须有 owner、理由、具体制品与版本、控制措施、到期日与回滚，例外数量与年龄进入治理看板。模型上架工作流建议六步：准入采集（发布者身份、签名身份、模型卡、许可全文、数据来源、训练摘要、API 条款、出口自声明、禁止用途政策）；隔离环境自动扫描（格式识别、pickle/代码执行风险、SBOM/ML-BOM、漏洞、许可证文本识别、敏感信息扫描、恶意内容检测）；五层许可判定与人工 review；平台重新签名与不可变入库；发布前签名与策略门禁（地区、用途、租户合同、高风险模型审批与监测）；持续运营（CVE、许可变更、上游条款更新、下架撤回、许可接受记录与审计导出）。签名证明"谁发布"，不证明无害或不侵权，必须签名 + 扫描 + 许可审核 + 行为评测组合。

## 10 市场、资本与商业模式

模型层在 2026 年出现明显的"基础设施被并购、控制面被整合"趋势。网关方面，Portkey 于 2026-05-29 被 Palo Alto Networks 完成收购并成为 Prisma AIRS AI Gateway（[官方博客](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) 中的收购说明与公告一致）；OpenRouter 被 Stripe 于 2026-08-18 宣布收购（[Stripe 新闻室](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter)；状态为官方宣布，交割与价格仅有媒体报道，正文抽取受限）；Helicone 官网标注已并入 Experiential Labs。观测与评测方面，ClickHouse 于 2026-01-16 宣布 4 亿美元 D 轮并收购 Langfuse（[ClickHouse 官方博客](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)）；Promptfoo 于 2026-03-09 宣布被 OpenAI 收购并承诺保持开源（[官方博客](https://www.promptfoo.dev/blog/promptfoo-joining-openai/)）；Traceloop/OpenLLMetry 于 2026-03 加入 ServiceNow；Weights & Biases 于 2025-05-05 被 CoreWeave 完成收购。模型与推理侧，Hugging Face 有 2026-09 Nvidia 约 129.3 亿美元收购的报道（截至材料时点未见完成公告）；Anyscale 于 2026-07-30 与 Nscale 签署最终收购协议（报道价约 16.5 亿美元，未见交割公告）；SGLang 社区商业化实体 RadixArk 报道 1 亿美元种子轮、投后约 4 亿美元；Ollama 报道 6500 万美元 B 轮、累计 8800 万美元；Mistral 完成 30 亿欧元 D 轮、投后超过 210 亿欧元；Cohere 宣布目标上限 70 亿加元的 E 轮、对应 357 亿加元估值；Together AI 8 亿美元 C 轮、投后 83 亿美元；Fireworks AI 2.5 亿美元 C 轮、估值 40 亿美元。评测侧，Arena/LMArena 2026-01 报道 1.5 亿美元 A 轮、投后 17 亿美元，2026-10 报道 2 亿美元 B 轮、估值 31 亿美元；Sierra 2026-11-23 官方博客确认 17.5 亿美元 F 轮、300 亿美元估值、ARR 超 4 亿美元；Langfuse seed 400 万美元、LiteLLM seed 160 万美元、Arize 7000 万美元 C 轮、Braintrust 8000 万美元 B 轮，显示"控制面/评测"公司的融资量级远低于模型与算力层，但并购价值集中在数据入口与治理入口。

表 19：2025–2026 年模型层相关资本、并购与定价事件（口径：官方页面优先；页面 403/正文受限时使用官方 URL 的检索摘要或权威二手报道并注明；金额未注明者不代表为零）

| 时间 | 对象 | 事件与金额 | 估值或价格口径 | 来源与置信度 |
|---|---|---|---|---|
| 2025-10-27/28 | Fireworks AI | 2.5 亿美元 C 轮 | 估值 40 亿美元；2026-07 run-rate 超 10 亿美元为厂商口径经二手 | [Fireworks 官方公告](https://fireworks.ai/news/fireworks-ai-raises-250m-series-c)；[Jack & Jill run-rate](https://www.jackandjill.ai/companies/fireworks-ai)，中 |
| 2026-01-16 | Langfuse/ClickHouse | ClickHouse 4 亿美元 D 轮并收购 Langfuse，金额未披露 | Dragoneer 领投；Langfuse 并入数据基础设施 | [ClickHouse 官方博客](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)，高 |
| 2026-01-08 | 智谱 | 港交所上市；2025 收入 7.243 亿元、同比 +131.9%、毛利率 41.0%、经调整净亏损 31.82 亿元 | 研发开支 31.80 亿元；API 累计涨价 83% | [21 世纪经济报道](https://www.21jingji.com/article/20260401/herald/38fabec652c1a2f0b6f5a33d331d8342.html)，中 |
| 2026-02 | Portkey | 1500 万美元 Series A | Elevation Capital 领投，Lightspeed 参与 | [Portkey docs changelog](https://portkey.ai/docs/changelog/2026/february)，高 |
| 2026-02-17 | Braintrust | 8000 万美元 Series B | ICONIQ 领投 | [Braintrust 官方博客](https://www.braintrust.dev/blog/announcing-series-b)，高 |
| 2026-02-20 | ggml/llama.cpp | 团队加入 Hugging Face | 未披露交易金额 | [HF 官方博客](https://huggingface.co/blog/ggml-joins-hf)，高 |
| 2026-03 | Traceloop/OpenLLMetry | 加入 ServiceNow，技术并入 AI Control Tower | 金额未披露 | [Traceloop 官方博客](https://traceloop.com/blog/traceloop-is-joining-servicenow)，高 |
| 2026-03-09 | Promptfoo | 宣布被 OpenAI 收购，承诺保持开源 | 金额未披露 | [Promptfoo 官方博客](https://www.promptfoo.dev/blog/promptfoo-joining-openai/)，高 |
| 2026-05-29 | Portkey | Palo Alto Networks 完成收购，成为 Prisma AIRS AI Gateway | 金额未披露；原定价页重定向 | [PANW 官方博客](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/)，高 |
| 2026-06-30 | Together AI | 8 亿美元 Series C，投后 83 亿美元 | Aramco Ventures 公告与转载 | [Together 官方公告](https://www.together.ai/blog/announcing-our-series-c)；[Aramco Ventures](https://aramcoventures.com/news/together-ai-raises-800-million-at-8-3-billion-valuation-to-make-frontier-ai-accessible-to-all/)，中高 |
| 2026-07 | Ollama | 6500 万美元 B 轮，累计约 8800 万美元 | Theory Ventures 领投；近 900 万开发者（报道） | [TechCrunch](https://techcrunch.com/2026/07/09/popular-open-source-ai-developer-tool-ollama-raises-65m-grows-to-nearly-9m-users/)，中 |
| 2026-07-30 | Anyscale/Nscale | 签署最终收购协议，报道价约 16.5 亿美元 | 截至时点未见交割完成公告 | [Anyscale 官方公告](https://www.anyscale.com/press/nscale-acquires-anyscale-enhancing-its-full-stack-ai-cloud-platform)，中高 |
| 2026-08-18 | OpenRouter/Stripe | 官方宣布 Stripe 同意收购 OpenRouter | 交割与 75 亿美元交易价仅有媒体报道，未官方披露；5 月有 1.13 亿美元 B 轮、估值超 10 亿美元报道 | [Stripe 新闻室](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter)；[ChainCatcher B 轮](https://www.chaincatcher.com/en/article/2267416)；[DoNews 交割](https://www.donews.com/news/detail/1/6771655.html)，中 |
| 2026-09 | Mistral AI | 30 亿欧元 D 轮 | 投后超过 210 亿欧元；SecNumCloud 仍进行中 | [Nocash（引官方新闻稿）](https://nocash.ro/mistral-raises-e3-billion-in-a-series-d-funding-round-at-a-post-money-valuation-of-more-than-e21-billion/)；[DigitalToday](https://www.digitaltoday.co.kr/en/view/101212/mistral-raises-3-billion-euros-led-by-samsung-electronics)，中高 |
| 2026-09-03 | Hugging Face/Nvidia | 报道 Nvidia 同意以约 129.3 亿美元收购，11 月报道仍在推进 | 未见完成公告；2026-08 有约 150M 美元年化收入报道 | [Fool 报道](https://www.fool.com/investing/2026/09/03/nvidias-1293-billion-hugging-face-deal-expands-jensen-huangs-ai-platform-beyond-chips/)；[India Today](https://www.indiatoday.in/technology/news/story/nvidia-says-open-source-ai-plans-remain-unchanged-after-jensen-huangs-exit-3041251-2026-11-18)，中 |
| 2026-10-20 | Daytona | 6000 万美元 Series B | 投后 10 亿美元 | [Daytona 官方博客](https://www.daytona.io/dotfiles/daytona-raises-60m-series-b-to-build-the-agent-cloud)，中高 |
| 2026-10-29 | Cohere | Series E 首次关闭，目标上限 70 亿加元 | 对应估值 357 亿加元；FedRAMP High 通过 Second Front | [Cohere 官方新闻稿](https://tools.prnewswire.com/en-us/live/20823/release/20261029EN84844)；[FedRAMP High 转载](https://www.tmcnet.com/usubmit/2026/05/12/10380867.htm)，中高 |
| 2026-11-23 | Sierra | 17.5 亿美元 Series F | 300 亿美元估值、ARR 超 4 亿美元，按结果收费 | [Sierra 官方博客](https://sierra.ai/uk/blog/series-f-30b)，高 |
| 2026 年内 | Helicone | 归属 Experiential Labs | 金额未披露 | [Helicone pricing 横幅](https://www.helicone.ai/pricing)，中高 |
| 2026 年内 | Arena/LMArena | 1 月 A 轮 1.5 亿美元、10 月 B 轮 2 亿美元 | 估值 17 亿美元与 31 亿美元 | [TechCrunch A 轮](https://techcrunch.com/2026/01/06/lmarena-lands-1.7b-valuation-four-months-after-launching-its-product/)；[Arena 官方 B 轮](https://arena.ai/blog/series-b)，中高 |
| 2026 年内 | 面壁智能/OpenBMB | 2026H1 累计融资超 50 亿元 | 估值超 200 亿元（2026-07 报道） | [智东西报道](https://zhidx.com/news/43120.html)，中 |
| 2026-01 | 网宿科技/趋境科技 | 网宿 2000 万元参与 B 轮 | KTransformers 背后公司，清华系 | [上海证券报](https://m.cnstock.com/commonDetail/816209)，中低 |

表 20：市场规模三档情景演算（口径：外部锚点为第三方商业报告摘要，未经审计；本表目标年为 2030，情景为本报告算术推演，不是预测；AIHub 商业计划的财务模型目标年与增速假设不同，两者不作互校；公式与假设逐行列出，不存在可直接对外引用的事实数字）

| 市场/口径 | 2026 锚点与来源 | 公式 | 保守（2030） | 基准（2030） | 乐观（2030） | 关键假设与风险 |
|---|---|---|---|---|---|---|
| LLM gateway platform 市场 | 2026 年 42.3 亿美元；2025 年 33.4 亿美元、CAGR 26.7%（[ResearchAndMarkets/TBRC 报告页](https://www.researchandmarkets.com/reports/6231637/large-language-model-llm-gateway-platform)，2026-12-04 搜索摘要） | 2026 锚点 × (1 + g)^4，2030 为目标年 | 74.0 亿美元（g=15%） | 109.0 亿美元（g=26.7%） | 140.5 亿美元（g=35%） | 单一机构口径；若网关被并入 API 管理/安全平台，独立市场口径会失真；不包含模型 token 收入；本表只用 2026 锚点做四年外推 |
| AI observability 市场 | 2026 年 17.8 亿美元；2025 年 12.5 亿美元，2036 年 138.8 亿美元、CAGR 22.8%（[Research and Markets 报告页](https://www.researchandmarkets.com/reports/6288408/ai-observability-market-global-forecast)，单一机构摘要） | 2026 锚点 × (1 + g)^4 | 34.5 亿美元（g=18%） | 40.5 亿美元（g=22.8%） | 50.8 亿美元（g=30%） | 覆盖 trace、eval、guardrails、OTel、AI gateway、GPU telemetry，边界与网关市场重叠；来源摘要 2025 年 12.5 亿到 2026 年 17.8 亿隐含 42% 增长，与 22.8% CAGR 及 2026→2036 锚点不完全自洽，可能混合估算年份或口径，本文仅用 2026 锚点做四年外推，未做多源三角验证 |
| AIHub 收入情景演算（不与商业计划财务模型互校） | 无外部锚点，假设必须由一手调研替换 | 目标组织数 × 付费转化率 × 年 ARPU | 约 400 万美元（20k 组织 × 1% × 2 万美元） | 约 5600 万美元量级（80k × 2% × 3.5 万美元） | 约 3.6 亿美元量级（200k × 3% × 6 万美元） | 组织数、转化率与 ARPU 全为示例假设，未核验；不含 token 转售与沙箱用量；仅说明敏感性与需要验证的变量，不与 AIHub 商业计划财务模型互校，也不构成收入指引 |

表 20 的解读要克制：外部两个锚点都来自单一商业研究机构摘要，未经审计，且市场边界与 AI 平台、API 管理、可观测、评测、GPU telemetry 高度重叠，存在重复计算；三档情景只是把锚点按不同 CAGR 外推四年，用来给预算与融资叙事提供数量级，不应写进对外事实陈述。AIHub 自身的可服务收入缺少可靠一手数据，表中第三行是纯参数化演算，真正需要先验证的是目标组织数、付费意愿、ARPU 与替代品价格，而不是先决定市场总量。

商业模式上，模型层有三类收费点。第一类是算力、托管与订阅：Hugging Face Hub（Pro 9 美元/月、Team 20 美元/用户/月、Enterprise 50 美元/用户/月，页面快照）、ModelScope 免费社区加阿里云变现、Ollama 云订阅（Pro 20、Max 100、Team 500 美元每月，Enterprise 定制，按 token 计费并有 off-peak 价格）、Together/Fireworks 的 per-token 与 GPU 集群服务、云沙箱与推理平台按秒/按 token 计费；这类收入资本密集、毛利受利用率与价格战影响，公开毛利率与净收入留存几乎未披露，不可引用未经核验的毛利数字。第二类是企业治理与网关：LiteLLM 开源自托管免费、Enterprise 按请求容量年度授权且模型调用不加价；Bifrost、Kong、Higress、Portkey 的治理与多 provider 负载均衡多在企业层收费但价格未公开；Helicone Pro 79/Team 799 美元每月、Langfuse Core 29/Pro 199 美元每月、Arize AX Pro 50 美元每月等是观测/评测按 units/spans 计费的公开锚点。第三类是评测品牌与私有服务：Scale AI 以 SWE-bench Pro 公共/私有 leaderboard 与企业评测服务变现，Sierra 以结果计费而非 token 计费，Arena 以公共榜单与数据品牌融资；公共 harness 与评测库基本免费，价值在私有任务、审计、公信力与服务。对 AIHub 的含义是：不要把收入押在 token 加价或通用代理层，应把平台订阅与治理用量（实验数、评测运行、审计、租户）作为主要计费面，把 token 成本透明转售或 BYOK，毛利率主要来自软件与合规责任承担。

模型厂商策略也在分化。开放权重成为获客与生态手段，商业 API 通过更高版本、SLA、缓存/时段定价、订阅与涨价变现：GLM API 2026 年累计涨价 83%，DeepSeek 2026-08 涨价 2.3–4.5 倍并有 ARR 超 10 亿美元与 IPO 计划报道，Qwen API 型号领先开放权重并按上下文分档，Mistral 同时经营开放权重、API 与欧洲主权部署，Cohere 以 FedRAMP High 与 Carahsoft 渠道聚焦公共部门，Together/Fireworks 以托管开放权重模型与推理优化竞争。中国区形成 Hugging Face 与 ModelScope 双目录、Qwen/GLM/DeepSeek/MiniCPM 多模型家族的格局，价格上行与合规本地化同时发生；AIHub 在中国区需要双源同步、数据驻留、内容标识与备案准备，以及模型许可逐版本核验。欧洲客户可跟随 Mistral/Numspot 主权路线但 SecNumCloud 仍在进行中；美国公共部门通常需要 FedRAMP 或通过与已授权渠道/系统集成商合作，自建认证周期长。

表 21：模型层定价与商业边界公开锚点（口径：官方页面或明确标注的二手来源，访问日期 2026-12-04 除特别注明；价格为标价，不代表成交价；未核验项不猜测）

| 产品/平台 | 计价单位 | 公开价格锚点 | 免费或自托管 | 商业边界与备注 | 来源与置信度 |
|---|---|---|---|---|---|
| OpenRouter | 平台费加 provider list price | Standard 5.5%、Business 8%、Enterprise 可折扣；Free 50 requests/day | 有 Free 层但功能受限 | 闭源 SaaS；BYOK、SCIM、区域端点；收购中 | [官方 pricing](https://openrouter.ai/pricing)，高 |
| LiteLLM | 容量与请求规模 | Enterprise custom，按请求容量年费；模型调用不加价 | MIT core 自托管免费 | enterprise 目录专有；2026-10 发布链事件 | [官方 enterprise](https://www.litellm.ai/enterprise)；[官方 pricing](https://www.litellm.ai/pricing)，高 |
| Portkey | 用户账号/日志量（历史） | 第三方记 Production 49 美元/月；现行页重定向 PANW 未核验 | Gateway MIT 自托管 | 被 PANW 收购；托管价格未核验 | [docs changelog](https://portkey.ai/docs/changelog/2026/february)；[Panoply 二手](https://panoply.io/tools/portkey/)，中低 |
| Bifrost | 企业授权 | 未核验 | OSS 自托管 | Enterprise 功能闭源，request license | [官方 docs](https://docs.getbifrost.ai/enterprise/overview.md)，未核验价格 |
| Kong AI Gateway | 企业订阅 | 未核验 | Kong Gateway OSS Apache-2.0 | AI Proxy Advanced 为企业 tier | [官方插件文档](https://developer.konghq.com/plugins/ai-proxy-advanced.md)，中 |
| Higress | 企业版 | 未核验 | Apache-2.0 自托管 | CNCF Sandbox；企业版入口存在 | [Higress 官方博客](https://higress.cn/blog/higress-gvr7dx_awbbpb_ad4xkcyo1xtafkab)，未核验价格 |
| Helicone | 请求数/存储 | Hobby 免费 10k requests 与 1GB；Pro 79 美元/月；Team 799 美元/月 | Docker 自托管 | Team 含 SOC2/HIPAA 条目；Enterprise on-prem | [官方 pricing](https://www.helicone.ai/pricing)，高 |
| Langfuse | units | Hobby 免费 50k units/月；Core 29 美元/月；Pro 199 美元/月；超出 8 美元/100k units | 自托管 OSS 免费，部分 add-on 需 license | ee 目录商业；ClickHouse 旗下 | [官方 pricing](https://langfuse.com/pricing)；[self-hosting](https://langfuse.com/self-hosting)，高 |
| Arize AX | spans/存储/用户账号 | Pro 50 美元/月（50k spans、10GB、30 天） | Phoenix 自托管 ELv2 | Phoenix 限制对外托管服务 | [官方 pricing docs](https://arize.com/docs/ax/security-and-settings/pricing-and-usage.md)，高 |
| Ollama Cloud | tokens 与订阅 | Pro 20 美元/月或 200 美元/年；Max 100 美元/月；Team 500 美元/月 | 本地 MIT 免费 | 按 token 计费，off-peak 价格 | [官方 pricing](https://ollama.com/pricing)，高 |
| Xinference | tokens 与 GPU 小时 | Model API 0.30 美元/百万 token 起；Dedicated 按 GPU 小时；Private 报价 | Apache-2.0 社区版 | 运营主体新加坡公司；数据出境需评估 | [官方 pricing](https://xinference.co/pricing)；[ToS](https://xinference.co/terms-of-service.html)，高 |
| Hugging Face Hub | 用户账号与计算 | Pro 9 美元/月；Team 20 美元/用户/月；Enterprise 50 美元/用户/月（搜索快照） | 免费账户与部分 Spaces | 模型权重许可另计 | [官方页搜索快照](https://huggingface.co/pricing)，中高 |
| DeepSeek API | 百万 token，缓存与峰谷 | 1M 输入 cache miss 闲/峰：flash 0.15/0.3、pro 0.66/1.32 美元；输出 flash 0.6/1.2、pro 1.98/3.96 美元 | 有免费额度未核验 | 模型名重映射与退役；涨价报道 | [官方 pricing](https://api-docs.deepseek.com/quick_start/pricing)，高 |
| Alibaba Qwen API | 百万 token，上下文分档 | qwen3.5-plus 0.4/2.4；qwen3.6-plus 0.5/3；qwen3.8-max 2/6；qwen4-max 1.5/4.5 美元（输入/输出，国际区） | 新加坡区有 100 万 token 免费额度口径 | API 版本与开放权重错位 | [官方 Model Studio 文档](https://www.alibabacloud.com/help/en/model-studio/model-pricing)，高 |
| Mistral API | 百万 token | Mistral Large 输入 0.5、输出 1.5 美元（2026-06 索引日期） | 免费额度未核验 | 开放权重许可按模型；SecNumCloud 进行中 | [官方 pricing 索引](https://mistral.ai/pricing)，中 |
| Cohere API | 百万 token | Command A+ 输入 2.50、输出 10 美元（第三方目录标注引用官方，2026-07-15） | trial key 免费受限 | 闭源平台；公共部门渠道 | [Cohere 官方文档](https://docs.cohere.com/docs/command-a-plus.md)；[第三方模型目录](https://github.com/janwilmake/state-of-llm-apis/blob/main/models/cohere.md)，中 |
| Fireworks API | 百万 token，输入/缓存/输出 | Ember-1 3.00/0.30/15.00；Inkling 2 Mini 0.15/0.015/0.50 美元 | 免费层未核验 | 平台闭源；合规自述 ISO/SOC2 | [官方 docs](https://docs.fireworks.ai/serverless/pricing.md)，高 |
| Together API | tokens 或 GPU 集群 | serverless 与 GPU 集群按官方计算器；正文费率未核验 | 免费层未核验 | 托管开放权重模型 | [官方 pricing](https://www.together.ai/pricing)，中低 |
| Sierra | 结果计费 | 按结果而非 token；具体合同未公开 | 无公开免费层 | 评测与 agent 平台，ARR 超 4 亿美元报道 | [Sierra 官方博客](https://sierra.ai/uk/blog/series-f-30b)，高（金额为报道口径） |
| Scale AI 评测 | 企业评测服务 | 私有 leaderboard 与评测合约定价未公开 | 公开 SWE-bench Pro 榜 | 私有 held-out 集不可审计 | [Scale AI 官方博客](https://scale.com/blog/swe-bench-pro)，中 |

## 11 对 AIHub 的标准建议

AIHub 在模型层的定位应是"可审计的模型注册 + 评测证据 + 路由决策 + 许可治理控制面"，而不是再做一个通用网关或推理引擎。参考架构分控制面与数据面：控制面包含模型注册表、能力卡、评测注册与运行器、证据仓库、策略引擎、许可与供应链门禁、价格目录、租户与配额账本、审计；数据面包含可替换的模型网关（LiteLLM/Bifrost 等）、推理 worker（vLLM/SGLang/MindIE 等）、embedding/rerank 服务（TEI 等）、KV 与编排组件（LMCache/Dynamo/production-stack）以及 OTel Collector；另有独立入口层（Agent Router、agentgateway）负责 Agent/工具/MCP/A2A 的入口与策略路由，与模型数据面分离部署，不属于模型计费、密钥与 fallback 数据面。控制面与数据面之间只通过版本化契约交互：模型注册接口、协议 conformance 结果、路由策略、Key 与配额、trace schema、评测结果 schema。这样网关与引擎可以按客户环境替换，AIHub 的核心资产留在模型卡、评测证据与策略数据中。

模型注册应定义 canonical model manifest 与 capability card。manifest 负责身份与制品：内部 canonical ID、显示名、别名集合、来源（Hub、repo、revision/commit）、制品清单（safetensors 分片、tokenizer.json、chat_template、可选的 GGUF/ONNX 衍生件）、每个文件的 sha256 与大小、签名与发布者身份、SBOM/ML-BOM、扫描结果、转换链（源哈希、工具、版本、量化方案）；五层许可与义务清单；生命周期（发布日期、版本、废弃日期、迁移映射）。capability card 负责能力与证据：模态、上下文窗口与最大输出、工具调用与并行工具、结构化输出、reasoning/thinking 开关、多模态与 PDF、embedding 维度/pooling/归一化/距离函数/指令前缀/最大长度/稀疏与多向量、rerank 分数类型与校准、语言覆盖、量化与硬件要求、协议兼容等级 L0 至 L5、served stack 版本、评测证据（任务集、harness、预算、指标、置信区间、日期）、价格与区域可用性、数据政策（ZDR、日志保留、训练使用）、出口管制分类与许可结论、审批状态与例外。能力不可只信模型卡声明，必须在注册/升级时跑行为探测与 conformance 测试，生成可复现报告。

表 22：AIHub 在模型层的 adopt、build、partner、compete 建议（口径：基于本报告公开证据的工程与商业判断；adopt 项仍需经过许可与安全门禁）

| 方向 | 建议 | 具体对象与做法 | 理由与边界 |
|---|---|---|---|
| Adopt 数据面 | 选择一个默认自托管模型网关作为模型接入面，保留第二实现 | LiteLLM 默认候选或 Bifrost；私有镜像、digest 锁定、禁自动升级、SBOM 与签名 | 模型网关已商品化，自研代理无差异化；关键是可替换与安全 |
| Adopt 入口层（可选） | Agent/工具/MCP/A2A 的入口与策略路由 | Agent Router 或 agentgateway，与模型网关分离部署；不承担多模型计费、provider 密钥与 fallback 账本 | 可选边缘/入口组件；与模型数据面职责隔离，避免账本与钉选语义混用 |
| Adopt 推理层 | vLLM 为默认引擎，SGLang 为第二引擎，按硬件扩展 | 锁定版本，统一 OpenAI/Anthropic conformance 与固定模型指纹基准 | TGI/FastChat 停更；重写内核无性价比 |
| Adopt 注册与制品 | transformers 解析、safetensors 主格式、huggingface_hub 与 ModelScope 双源 | revision 固定、HF_ENDPOINT 镜像、tokenizer/chat_template 测试、GGUF/ONNX 解析 | 控制权上移到模型定义与制品格式；双 Hub 对冲集中度 |
| Adopt 评测与观测 | Inspect AI、Harbor、lm-eval/lighteval、OpenCompass、EvalScope、mini-SWE-agent；OTel GenAI + Langfuse 或 Opik 自托管 | 统一任务/运行清单、逐样本日志、OTLP Collector、字段脱敏与版本化 schema | 公开 harness 与 trace UI 已成熟；AIHub 做证据与治理 |
| Adopt 供应链 | Syft/Grype/Trivy/OSV、ORT/ScanCode、Dependency-Track、cosign/Sigstore、Notation/ORAS、SLSA、Model Signing | SPDX 与 CycloneDX 双格式，模型额外 ML-BOM，签名与 provenance 绑定 | 不自研扫描器；许可证识别是证据不是法律结论 |
| Build 模型注册与能力卡 | canonical manifest + capability card + conformance gate | 字段见正文与表 23；注册/升级自动探测；能力声明与行为不一致时降级 | 这是 AIHub 的核心资产与差异化 |
| Build 评测闭环 | Eval Registry + Runner + Evidence Store + 私有任务库 | 模型×harness×预算矩阵、pass^k、95% CI、成本账、污染审计、路由 benchmark | 公开榜单不可控；内部证据与业务结果才是壁垒 |
| Build 路由与配额 | 策略引擎、模式化路由、Key 隔离、ledger 与对账、审计 | 钉选/生产/成本/探索模式；缓存隔离；模型别名解析；决策日志 | 网关只提供执行点，策略与账本必须在 AIHub |
| Build 许可与供应链门禁 | 五层许可 schema、地区与用途策略、隔离模型转换、签名准入 | Allow/Review/Deny 分级，例外 owner 与到期日，证据可导出 | 中立可信分发是差异化，需法务与产品共同治理 |
| Partner 生态 | 与 ModelScope/阿里云、华为昇腾、模型厂商、云沙箱、评测机构、区域 SI 合作 | Day-0 模型卡与许可元数据对接、联合基准、已授权公共部门渠道、BYOC 合作 | 借渠道比自建认证快；保持核心数据可迁移 |
| Compete | 不在通用代理、模型覆盖数量、推理内核、通用 trace UI 上竞争 | 差异化在 model×harness 证据、可复现、成本-质量路由、许可与合规、私有化与国产化 | 大厂会把网关/评测内置，AIHub 需掌握数据闭环 |
| 观察 | Portkey（PANW）、Langfuse（ClickHouse）、Promptfoo（OpenAI）、OpenLLMetry（ServiceNow）、Weave（CoreWeave）、HF（Nvidia 收购报道） | 版本锁定、数据可导出、备选实现、合同退出条款 | 并购后路线与价格变化风险 |

表 23：模型能力卡字段标准（建议稿；口径为字段、要求、验证方式与失败处理；"必须"为 MVP 门禁，"建议"为 V1 增强）

| 字段组 | 字段 | 要求 | 验证方式 | 失败处理 |
|---|---|---|---|---|
| 身份 | canonical_id、aliases、publisher、source_hub、repo_id、revision/commit | 必须 | 签名 manifest；来源 API 回读 | 阻断注册；标记来源漂移 |
| 制品 | 文件清单、sha256、大小、格式、tokenizer_hash、chat_template_hash、转换链 | 必须 | 哈希校验、格式解析、沙箱转换 | 阻断加载；隔离待审 |
| 能力 | modalities、context_window、max_output、tools、structured_output、reasoning、vision/PDF | 必须 | 行为探测 + 固定测试集 | 声明与行为不一致则降级能力或阻断 |
| Embedding/rerank | dimension、pooling、normalize、distance、instruction、max_len、sparse/multi-vector、score 校准 | 适用时必须 | 向量形状与数值测试、检索回归 | 禁止入库；触发索引迁移评审 |
| 协议 | Chat、Responses、Messages、Gemini、stream、tools、batch、cache、embeddings 的支持等级 L0-L5 | 必须 | conformance suite 逐端点运行 | 仅按已验证等级对外声明 |
| Serving | engine、engine_version、precision/quantization、hardware、TP/PP、replica 策略 | 必须 | 部署清单回读与健康检查 | 阻止上线；回滚上一版本 |
| 评测 | 任务集与版本、harness 提交、预算、指标、置信区间、日期、judge 版本 | 必须 | Runner 生成 manifest 与逐样本日志 | 无有效证据不得进入生产路由 |
| 许可 | code_license、weights_license、dataset_license、api_terms、AUP、义务清单、审批状态 | 必须 | SPDX/LicenseRef 解析 + 人工审批 | 禁止上架或限制用途与地区 |
| 数据与合规 | 区域可用性、ZDR、日志保留、训练使用声明、出口分类、高风险管理标记 | 必须 | 发布者声明 + 合同/政策策略引擎 | 按租户/地区阻断 |
| 价格 | provider、价格版本与日期、输入/输出/缓存/峰谷、单位 | 必须 | 价格快照 diff 与来源 URL | 成本估算标记为过期并告警 |
| 供应链 | 发布者身份与签名、SBOM/ML-BOM、漏洞扫描、恶意内容扫描 | 必须 | 签名验证与扫描器结果 | 阻断；事件响应与轮换 |
| 生命周期 | release_date、deprecation_date、sunset_date、migration_map、上游状态 | 建议至必须 | 上游变更监控与 diff | 产生迁移任务；旧别名告警 |
| 证据 | 评测报告 ID、trace 关联、审计日志链接 | 建议 | 证据仓库可查询 | 标记证据缺失，限制对外承诺 |

路由策略建议做成显式模式与策略对象。模式一"评测钉选"：禁止 fallback、禁止 auto router、禁止跨模型缓存复用、固定 temperature/seed/工具 schema，记录 served model、provider、版本与参数，用于榜单与回归。模式二"生产严格"：允许受控 fallback 但只限预先批准的 provider/模型清单，要求声明能力等级满足，记录身份漂移并告警，缓存按租户与模型 revision 隔离。模式三"成本优化"：在质量下限、延迟 SLO 与预算约束下允许更便宜模型或推理强度调整，需验证器或升级路径，保留每请求节省与失败原因。模式四"探索/影子"：新模型或新路由以 shadow 流量运行，不影响用户结果，输出与主路由差异报告后再灰度。策略对象字段至少包括任务类别、能力硬约束、质量下限、成本上限、延迟 SLO、数据分类与地区、provider allow/deny、许可与用途约束、缓存策略、fallback 链、重试与熔断、Key scope、实验标签、审计级别与生效时间。

Key 隔离与配额治理建议采用三层：租户/组织层预算与合规策略；项目/实验层 virtual key、模型白名单、RPM/TPM、到期时间与实验标签；请求层归因元数据（experiment_id、model_id、harness_id、variant、expected served model）。provider 原始 key 只存在 KMS/secret manager，由网关按需解密且不落日志；MCP/工具凭证与模型 key 分离；网关签发短期 token 并支持轮换与吊销。账本独立于网关：网关日志进入内部 ledger，按 request_id 与 harness trace join，记录 token、缓存命中、重试、fallback、工具调用、沙箱秒数与失败重试；每日与 provider 账单对账，异常检测预算突增、模型漂移与未知 provider。评测与生产账本分开，评测成本单独归集，避免污染单位经济数据。

评测闭环与门禁建议四道门：模型上架门（身份、制品、许可、签名、扫描、能力探测、基础 eval 通过）、版本升级门（同任务集对照旧版本，能力不退化、成本变化在阈值内、回归可回滚）、路由策略发布门（离线回放质量-成本 Pareto、shadow 差异、合规策略通过、预算模拟）、租户自定义门（客户私有任务、数据不出域、工具权限与审批）。每道门都产出机器可读证据包并签名，失败可解释、可重放。评测任务选择按业务分型：编码 agent 用 SWE-bench Verified/Pro、Terminal-Bench、mini-SWE-agent 与内部仓库任务；对话工具用 τ-bench 2.0；桌面与 Web 用 OSWorld/BrowserGym；ML 工程用 MLE-bench Lite 与私有变体；静态能力用 lm-eval/lighteval/OpenCompass；安全用 Inspect AI 与红队集；embedding/rerank 用 MTEB/RAGEval 与内部检索集。公共榜单只作外部信号，内部私有任务与 held-out 才是准入依据。

表 24：路由模式与发布门禁（口径：建议标准；模式字段为策略引擎必须支持的语义；门禁为上线前必须通过的检查）

| 模式/门禁 | 触发场景 | 必须行为 | 禁止行为 | 证据与告警 |
|---|---|---|---|---|
| 评测钉选模式 | 榜单、回归、采购对比 | 固定模型快照与参数；记录 served model；禁缓存复用 | fallback、auto router、跨模型语义缓存、共享 prefix KV | manifest、逐请求日志、模型身份漂移告警 |
| 生产严格模式 | 受监管业务、SLA 场景 | 仅批准 provider；能力等级达标；回退链显式 | 未批准模型、静默降级、超预算调用 | fallback 次数、身份漂移、SLO 告警 |
| 成本优化模式 | 大批量低风险任务 | 质量下限与预算硬约束；验证器或升级路径 | 低于质量下限、无成本账、缓存跨租户复用 | 每成功任务成本、节省额、失败原因 |
| 探索/影子模式 | 新模型、新路由 | 影子流量不影响用户；差异报告；灰度比例 | 直接全量切换；跳过门禁 | 差异分布、灰度指标、回滚记录 |
| 模型上架门 | 模型首次注册或导入 | 身份/制品/许可/签名/扫描/能力探测通过 | 缺许可、无签名、pickle 直接加载 | 能力卡、ML-BOM、扫描报告 |
| 版本升级门 | 模型或引擎版本变更 | 同任务集对照、回归与回滚预案 | 只跑 smoke、无回滚 | 对照报告、回滚演练记录 |
| 路由发布门 | 新策略或 fallback 链 | 离线回放、shadow、成本模拟、合规检查 | 未回放直接上线 | Pareto、差异、预算模拟 |
| 租户自定义门 | 私有模型、私有数据、特定区域 | 租户隔离、数据不出域、工具权限审批 | 共用 key、跨租户缓存 | 租户策略、审计日志、数据流图 |

参考部署建议：默认私有化池采用 AIHub 控制面 + 自托管网关 + vLLM 主引擎/SGLang 第二引擎 + TEI embedding/rerank + OTel Collector + 自托管 trace/eval 后端（Langfuse 或 Opik 二选一 PoC）+ 对象存储制品库（内容寻址、签名、SBOM）；模型注册通过 HF_ENDPOINT 镜像与 ModelScope 双源同步；供应链使用 syft/trivy/grype/osv-scanner/Dependency-Track/ORT/ScanCode + cosign/Sigstore + Notation/ORAS + Model Signing；昇腾客户替换为 MindIE-Motor + vLLM-Ascend/SGLang 并锁定 CANN 版本矩阵；边缘产品采用 llama.cpp/LocalAI/MLC/TEI 离线包与签名校验。中心与边缘共享模型注册、能力卡与评测结果（在数据允许同步时），设备遥测默认关闭并可配置。商业化上把软件治理订阅作为主收入，用量单位可选评测运行、trace/evidence 存储、租户数、沙箱秒、受管 GPU 小时与 token 透明转售；不要用未核验的毛利数字做承诺，所有价格带版本与来源，模型 token 成本变动通过价格快照与预算告警传导到客户。

AIHub 的对外接口标准建议对外发布为版本化规范：模型 manifest/capability card schema、路由策略 schema、trace schema（对齐 OTel GenAI/OpenInference 并记录 semconv 版本与协议版本）、eval 结果 schema、许可 manifest（兼容 SPDX 3.x AI/Dataset 与 CycloneDX ML-BOM）、签名与验证流程。内部实现可以迭代，但对外 schema 必须语义版本化并保留兼容迁移；所有对外结论引用具体证据 ID。模型对比页（[模型对比页](../../model-compare.html)）、harness 调研（[harness 调研](../harness/index.html)）与 AIHub 方案（[AIHub 商业计划](../../aihub/index.html)）应共用同一套模型 ID、能力字段与评测指标，避免页面之间口径漂移。

### 11.1 十二个月落地节奏、责任与门禁（建议）

第一阶段在第 0 至 3 个月完成口径与基线，责任角色为模型平台负责人、安全负责人与合规负责人。交付物包括模型 manifest 与 capability card schema v0.9、Hugging Face 与 ModelScope 双源只读同步、safetensors 主格式与 tokenizer/chat_template 校验、协议一致性台账、LiteLLM 与 Bifrost 的 L0 至 L2 conformance 报告、现有模型评测基线、五层许可字段清单。验收证据要求每个上架候选物有签名 manifest、SBOM/ML-BOM、扫描报告与回滚演练记录；LiteLLM 的供应链门禁包括私有镜像、digest 锁定、签名与依赖延迟检查，门禁未通过时不得进入生产默认路径，Bifrost 保持备选与切换演练。安全负责人对密钥隔离、镜像来源与依赖策略签字，合规负责人对许可字段与权重条款签字。

第二阶段在第 3 至 6 个月建设评测与观测闭环，责任角色为评测负责人、平台工程师与站点可靠性负责人。工作项包括 Eval Registry、Runner 与 Evidence Store 的最小版本，接入 Inspect AI、Harbor、lm-evaluation-harness、OpenCompass 与 EvalScope，先用 SWE-bench Verified、Terminal-Bench 子集与内部任务验证评分器对齐；观测侧确定 OTel GenAI 与 OpenInference 双语义映射、canonical trace schema 与版本化 adapter，并并行运行 Langfuse 与 Opik 的自托管对照试验。Key 治理按租户、项目与实验三层落地，独立 ledger 每日与 provider 账单对账；评测记录逐样本日志、pass^k 与 95% 置信区间、每成功任务成本与失败分类。本阶段的关闭条件是协议、评测、trace 三类 schema 有版本号，重跑一致率达到内部门槛，任何未通过评测上架门或版本升级门的模型只进入候选池。

第三阶段在第 6 至 9 个月完成路由策略与国产化验证，责任角色为平台产品负责人、基础设施负责人与安全负责人。路由实现评测钉选、生产严格、成本优化与探索影子四种模式，先离线回放再做影子流量，最后小比例灰度；每次策略发布必须有策略对象、回放报告、shadow 差异、预算模拟与回滚点。推理矩阵以固定模型、固定硬件、固定精度与固定并发对比 vLLM 与 SGLang，并在昇腾目标环境验证 MindIE-Motor 配合 vLLM-Ascend 或 SGLang 的版本组合，交付离线安装包、驱动版本矩阵、SBOM 与故障演练记录；MPL 修改文件、静态组合与嵌入场景由法务逐项评审，例外写清 owner 与到期日。本阶段关闭条件是至少两类硬件、两个引擎与四种路由模式完成端到端演练，许可证例外清单可审计，风险登记表每项有责任人与复查日期。

第四阶段在第 9 至 12 个月企业化与对外发布，责任角色为企业产品负责人、合规负责人、销售工程与客户成功负责人。企业治理补齐 SSO、RBAC、审计日志、租户隔离、数据驻留与保留期策略、BYOK 与 ZDR 选项；交付私有化与离线部署包、区域合规矩阵、许可与出口管制审查流程；价格目录、模型别名与能力字段建立变更监控与告警，价格快照带来源与日期。对外 schema 发布 v1 并保留迁移策略，对外结论只引用证据 ID 与对应版本。每季度复审并购事件、许可证变化、语义约定升级与供应商价格，未通过门禁的组件保持非默认状态；以上均为建议节奏，具体排期与资源投入需由平台、法务、安全与业务负责人共同确认后执行。


## 12 风险与空白机会

模型层的风险不是单点的，而是沿"制品来源 → 模型身份 → 接入网关 → 推理引擎 → 观测与评测 → 许可与合规"链条传导。最需要警惕的是组合风险：一个网关同时集中多 provider 密钥、prompt 数据与路由决定权；一个模型别名同时影响评测、路由与计费；一个基准版本变化同时影响榜单、采购与内部回归；一个许可字段错误同时影响上架、再分发与客户合同。缓解措施必须落到可验证证据与门禁，而不是流程口号。

表 25：模型层主要风险登记（口径：风险来自本报告各节公开证据与分析；影响与关闭判据为建议；不构成已完成审计）

| 风险 | 触发或证据 | 影响 | 控制措施 | 关闭判据 |
|---|---|---|---|---|
| 网关供应链污染 | LiteLLM 2026-10 发布链事件报道与官方 Security 页应对 | 密钥泄露、后门、横向扩散 | 私有 registry、digest 锁定、签名/SBOM、禁自动升级、canary、轮换 | 每个发布物签名验证与 SBOM 门禁通过；演练回滚成功 |
| 密钥集中与越权 | 网关集中 provider key；virtual key 语义不一致 | 大规模盗刷、数据泄露 | KMS、短期 key、模型白名单、预算/限额、按租户隔离、审计 | 无长期 key 下发；越权测试为零；对账无异常 |
| 模型身份漂移 | 别名重映射退役（DeepSeek）、fallback/auto router、provider 内部切换 | 评测失真、合同与合规风险 | 钉选模式、served model 记录、能力卡、别名与版本表 | 每请求 served model 可追溯；漂移告警闭环 |
| 制品 RCE 与仿冒 | pickle 风险、PickleScan 绕过研究、DeepSeek V4 仿冒仓库威胁情报 | 宿主被攻陷、恶意权重入供应链 | safetensors 优先、沙箱转换、来源白名单、哈希与签名 | 禁止宿主加载 pickle；仿冒源阻断测试通过 |
| 许可与数据条款误判 | 代码许可与权重许可不同；MiniCPM 历史协议；Llama 月活阈值；数据集许可不明 | 商业与再分发风险、客户纠纷 | 五层 schema、自动扫描加人工审批、义务传递、例外到期 | 每个制品许可证据齐全；例外有 owner 与到期日 |
| 评测不可复现与污染 | 基准版本变更、harness 差异、verifier 可被攻击、数据泄漏 | 采购错误、回归失真 | manifest 绑定、私有 held-out、污染审计、pass^k 与 CI、verifier 对抗 | 重跑一致率达到门槛；证据包可审计 |
| 性能口径误判 | 不同硬件/精度/并发/序列长度混用；国产芯片引用厂商表 | 容量规划错误、SLA 失败 | 固定口径基准、GPU util 标注、同表重跑、目标硬件实测 | 同表口径一致；更新一格重跑全表 |
| 国产运行时闭源依赖 | CANN/驱动许可与版本配套；MindIE 多组件许可差异 | 信创交付受阻、升级风险 | 逐组件 SBOM、版本矩阵、联合验证、备选引擎 | 目标硬件全链路验收与回滚演练通过 |
| 并购与平台锁定 | Portkey、Langfuse、Promptfoo、OpenLLMetry、Weave、HF 等被并购或收购报道 | 价格、路线、许可变化；迁移成本 | 可替换协议、开源核心、数据导出、退出条款、双实现 | 任一组件替换演练完成；数据可导出验证 |
| 观测数据隐私 | trace 含 prompt/工具参数/检索内容；SaaS 代理集中数据 | 数据出境、留存风险 | 自托管/专网、字段级脱敏、保留期、ZDR/BYOK、区域端点 | 数据分类与脱敏测试通过；区域策略生效 |
| 成本失控 | judge 调用、重试、缓存 miss、观测单位计费、沙箱秒 | 预算超支、单位经济恶化 | 账本、预算告警、采样、缓存隔离、价格快照、实验归因 | 每日对账与预算告警闭环；每成功任务成本可解释 |
| 维护与断供 | TGI 归档、FastChat 停更、OpenAI Evals 低活跃、ONNX GenAI 仓库 404 | 漏洞无人修、迁移成本 | 活跃度门禁、双版本策略、迁移预案、镜像自持 | 依赖清单含维护状态与替代方案 |
| 合规时点变化 | EU AI Act 高风险延期、中国备案与标识、出口管制规则调整 | 上线延迟、许可风险 | 区域合规矩阵、法规监控、技术文档与合同模板版本化 | 发布前法规快照复核与法务签字 |
| 市场数据不可靠 | 单一机构市场摘要、二手融资与收入、厂商自报性能 | 战略误判 | 标注来源与置信度、三档情景、可复核假设 | 关键假设有一手调研或交叉验证 |

空白机会集中在"跨厂商、可验证、可迁移"的控制面：跨 Hub 模型身份与能力总线（HF/ModelScope/Ollama/vendor 的 ID 映射、版本谱系、别名退役、能力行为测试）；机器可读的五层许可 manifest 与自动审批工作流，兼容 SPDX 3.x AI/Dataset 与 CycloneDX ML-BOM；跨协议 conformance 即服务（Chat/Responses/Messages/Gemini、stream/tools/reasoning/batch/cache 的分级认证）；中立可审计的"模型 × harness × 预算"矩阵与证据库，扩展 RouterArena 到多轮 agent 与工具路由；统一 trace schema 与 OTel/OpenInference 版本映射器；模型签名、SBOM/ML-BOM、扫描与行为评测组合的可信分发护照；embedding/rerank 索引兼容治理（维度、归一化、距离、指令变化触发重建与回归）；国产芯片与推理栈的自动化兼容矩阵与 SBOM 门禁；边缘模型包签名、离线更新与设备遥测合规；模型价格、别名、上下文与能力变更的 day-0 diff 与路由影响模拟。这些机会共同指向一个判断：模型层最稀缺的不是又一个代理或榜单，而是可复现的证据与可执行的治理。

## 13 来源、术语与未核验记录

表 26：关键来源索引（口径：均为公开可访问 https 页面，访问时间为 2026-12-04 UTC 或北京时间同日；项目级证据与原始访问时间通过项目仓库、官方 LICENSE/README 与公开页面交叉核验，不使用内部工作文件或未公开数据）

| 编号 | 来源 | 用途 | 链接 |
|---|---|---|---|
| 1 | LiteLLM AI Gateway docs | 网关能力、virtual key、预算与观测 | [docs.litellm.ai](https://docs.litellm.ai/docs/simple_proxy) |
| 2 | LiteLLM Security | 2026 发布链事件应对、Private Registry、扫描器 | [litellm.ai/security](https://www.litellm.ai/security) |
| 3 | LiteLLM Enterprise | 企业功能与按容量年费 | [litellm.ai/enterprise](https://www.litellm.ai/enterprise) |
| 4 | Portkey docs changelog 2026-02 | Series A 与 Messages/Responses with any provider | [portkey.ai/docs/changelog](https://portkey.ai/docs/changelog/2026/february) |
| 5 | Palo Alto Networks 官方博客 | 完成收购 Portkey 与 Prisma AIRS AI Gateway | [paloaltonetworks.com](https://www.paloaltonetworks.com/blog/ai-security/securing-and-governing-ai-agents-at-scale-through-a-unified-ai-gateway/) |
| 6 | Bifrost Enterprise docs | HA、治理、审计、观测连接器 | [docs.getbifrost.ai](https://docs.getbifrost.ai/enterprise/overview.md) |
| 7 | Kong AI Proxy docs | OpenAI 格式转换与能力清单 | [developer.konghq.com](https://developer.konghq.com/plugins/ai-proxy.md) |
| 8 | Higress CNCF 加入博客 | CNCF Sandbox、AI 能力、采用者 | [higress.cn](https://higress.cn/blog/higress-gvr7dx_awbbpb_ad4xkcyo1xtafkab) |
| 9 | OpenRouter Pricing | 平台费 5.5%/8%、计划与限额 | [openrouter.ai/pricing](https://openrouter.ai/pricing) |
| 10 | OpenRouter Provider Routing | allow_fallbacks、zdr、数据政策等选择器 | [openrouter.ai docs](https://openrouter.ai/docs/guides/routing/provider-selection.md) |
| 11 | OpenRouter Anthropic Messages API | /messages 支持范围 | [openrouter.ai docs](https://openrouter.ai/docs/api/api-reference/anthropic-messages/create-a-message.md) |
| 12 | Stripe 新闻室 | 宣布收购 OpenRouter（2026-08-18） | [stripe.com](https://stripe.com/newsroom/news/stripe-agrees-to-acquire-openrouter) |
| 13 | vLLM 进入 PyTorch Foundation 新闻稿 | 治理中立化 | [pytorch.org](https://pytorch.org/blog/press-release-pytorch-foundation-expands-welcomes-projects-vllm-deepspeed/) |
| 14 | vLLM production-stack 文档 | KV/前缀/负载感知路由、KEDA、PD | [docs.vllm.ai](https://docs.vllm.ai/projects/production-stack/en/latest/) |
| 15 | SGLang Quickstart | OpenAI 兼容接口与部署 | [docs.sglang.io](https://docs.sglang.io/docs/get-started/quickstart) |
| 16 | LMDeploy 安装文档 | Ascend/MetaX/Cambricon/ROCm 支持 | [lmdeploy.readthedocs.io](https://lmdeploy.readthedocs.io/en/latest/get_started/installation.html) |
| 17 | Ollama Pricing | 云订阅与 token 计费 | [ollama.com/pricing](https://ollama.com/pricing) |
| 18 | LocalAI Add-ons 文档 | add-ons 同 OS 用户运行与签名风险 | [localai.io](https://localai.io/docs/addons/index.print.html) |
| 19 | Xinference Pricing 与 ToS | Model API 起价、GPU 小时、运营主体 | [xinference.co/pricing](https://xinference.co/pricing) |
| 20 | MindIE-Motor LICENSE | Mulan PSL v2 原文 | [MindIE-Motor LICENSE](https://raw.githubusercontent.com/Ascend/MindIE-Motor/master/LICENSE.md) |
| 21 | NVIDIA AI Enterprise EOL | Triton TRT-LLM backend 移除与迁移 | [docs.nvidia.com](https://docs.nvidia.com/ai-enterprise/lifecycle/latest/eol-notices.html) |
| 22 | TensorRT-LLM LICENSE | Apache 与 NVIDIA SLA 混合 | [raw LICENSE](https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/LICENSE) |
| 23 | Hugging Face Pricing | Hub 订阅档位（搜索快照） | [huggingface.co/pricing](https://huggingface.co/pricing) |
| 24 | ModelScope 模型 API 示例 | Qwen3.8 许可、架构、下载 | [modelscope.cn API](https://modelscope.cn/api/v1/models/Qwen/Qwen3.8-27B) |
| 25 | DeepSeek API Pricing | V4 模型、上下文、缓存与峰谷价 | [api-docs.deepseek.com](https://api-docs.deepseek.com/quick_start/pricing) |
| 26 | DeepSeek 发布说明 | V3-0324 起 MIT 许可 | [api-docs.deepseek.com](https://api-docs.deepseek.com/news/news250325/) |
| 27 | Alibaba Cloud Model Studio Pricing | Qwen API 型号与分档价格 | [alibabacloud.com](https://www.alibabacloud.com/help/en/model-studio/model-pricing) |
| 28 | Llama 4 Community License | 自定义许可与 7 亿月活阈值 | [dev.meta.ai](https://dev.meta.ai/llama/llama4/license) |
| 29 | Gemma 4 Apache 公告 | Gemma 4 改 Apache-2.0 | [opensource.googleblog.com](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html) |
| 30 | Mistral MNPL 公告 | 非生产许可条款 | [mistral.ai](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) |
| 31 | EU AI Act Service Desk FAQ | 开源 GPAI 豁免条件 | [ai-act-service-desk.ec.europa.eu](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/how-does-ai-act-apply-general-purpose-ai-models-released-open-source) |
| 32 | 2026 Minimum Elements for SBOM | CISA 与伙伴机构新版最小元素 | [cyber.gov.au](https://www.cyber.gov.au/publication/2026-minimum-elements-for-a-software-bill-of-materials-sbom) |
| 33 | SPDX 官方站 | SPDX 3.x 与许可证表达式 | [spdx.dev](https://spdx.dev/) |
| 34 | Sigstore 文档 | keyless 签名、Fulcio、Rekor | [docs.sigstore.dev](https://docs.sigstore.dev/about/overview/) |
| 35 | OpenSSF Model Signing v1.0 | 模型签名范围与实现 | [openssf.org](https://openssf.org/blog/2025/04/04/launch-of-model-signing-v1-0-openssf-ai-ml-working-group-secures-the-machine-learning-supply-chain/) |
| 36 | ClickHouse 收购 Langfuse 公告 | 4 亿美元 D 轮与收购 | [clickhouse.com](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres) |
| 37 | Langfuse Pricing | units 与档位 | [langfuse.com/pricing](https://langfuse.com/pricing) |
| 38 | Promptfoo 加入 OpenAI | 保持开源声明 | [promptfoo.dev](https://www.promptfoo.dev/blog/promptfoo-joining-openai/) |
| 39 | Helicone Pricing | 档位与 Experiential Labs 归属 | [helicone.ai/pricing](https://www.helicone.ai/pricing) |
| 40 | OpenTelemetry GenAI semconv 迁移页 | 新仓库与迁移提示 | [opentelemetry.io](https://opentelemetry.io/docs/specs/semconv/gen-ai/) |
| 41 | Terminal-Bench 官方站 | 版本、leaderboard、任务与成本口径 | [tbench.ai](https://www.tbench.ai/) |
| 42 | SWE-bench Pro 官方博客 | 任务拆分、公开/私有 leaderboard | [scale.com](https://scale.com/blog/swe-bench-pro) |
| 43 | RouterArena 论文 | 8,400 查询、五类指标 | [arxiv.org](https://arxiv.org/abs/2510.00202) |
| 44 | τ²-bench / Sierra 官方博客 | τ-bench 2.0 与 Series F 口径 | [sierra.ai](https://sierra.ai/blog/benchmarking-agents-in-collaborative-real-world-scenarios) |
| 45 | Sierra Series F | 17.5 亿美元 F 轮与 300 亿美元估值 | [sierra.ai](https://sierra.ai/uk/blog/series-f-30b) |
| 46 | Harbor 仓库 | 容器化 agent 评测执行层 | [github.com/harbor-framework/harbor](https://github.com/harbor-framework/harbor) |
| 47 | Fireworks 推理定价文档 | 输入/缓存/输出计价示例 | [docs.fireworks.ai](https://docs.fireworks.ai/serverless/pricing.md) |
| 48 | Cohere Command A+ 文档 | 模型能力与官方文档 | [docs.cohere.com](https://docs.cohere.com/docs/command-a-plus.md) |
| 49 | Microsoft Threat Intelligence 公开提示 | DeepSeek V4 仿冒仓库投毒风险 | [LinkedIn 公开帖](https://www.linkedin.com/posts/microsoft-threat-intelligence_on-april-24-2026-within-hours-of-the-deepseek-activity-7457128129720119296-piPN) |
| 50 | PyTorch Foundation 与供应商文档集合 | vLLM、SGLang、LMDeploy、llama.cpp、MindIE 等实现细节 | 见表 2 repo 链接与各项目 README/License |
| 51 | BerriAI/LiteLLM YC 页面 | W23 与 160 万美元 seed | [ycombinator.com](https://www.ycombinator.com/companies/berriai) |
| 52 | LiteLLM Security Incident 官方博客 | 2026-10-21 发布链事件与恶意版本细节 | [docs.litellm.ai](https://docs.litellm.ai/blog/security-incident-oct-21-2026) |
| 53 | Nadir Pricing | 每请求 0.002 美元、免费额度与 on-prem license | [getnadir.com/pricing](https://getnadir.com/pricing) |

表 27：术语表（口径：面向 AIHub 模型层的统一术语，与 harness 研究报告保持一致）

| 术语 | 含义与本报告口径 |
|---|---|
| 模型网关 | 统一多 provider 认证、协议转换、路由、配额与观测的数据面，例如 LiteLLM、Portkey、Bifrost |
| 路由器 | 在模型或 endpoint 之间依据质量、成本、延迟、能力、语义或基础设施状态做选择的组件 |
| 统一协议入口 | 对外暴露 Chat/Responses/Messages/Gemini 等协议并按能力翻译到 provider 的接口层 |
| Virtual Key | 网关签发的短期凭证，绑定租户、模型白名单、预算与限速，避免下发 provider 原始 key |
| fallback | 主模型失败或超预算时切换到备选模型或 provider；评测钉选模式必须禁用或记录 |
| 语义缓存 | 基于语义相似度的响应复用；必须按模型 revision、模板、harness、实验与租户隔离 |
| KV cache / prefix cache | 推理中的键值缓存与前缀复用；跨实例共享需考虑隔离与一致性 |
| PagedAttention | 以分页方式管理 KV cache 的显存利用技术，vLLM 代表实现 |
| continuous batching | 请求级动态批处理，提高吞吐并降低排队 |
| chunked prefill | 将长提示分块预填充，平衡 prefill 与 decode |
| PD 分离 | Prefill 与 Decode 分离部署，分别优化计算密集与带宽密集阶段 |
| TP/PP/DP/EP/CP | 张量并行、流水线并行、数据并行、专家并行、上下文并行 |
| 量化 | FP8/FP4/INT8/INT4、GPTQ/AWQ 等降低显存与带宽需求的方法，需评测精度损失 |
| GGUF | ggml 生态的本地模型容器格式，包含元数据与量化张量 |
| Safetensors | 避免 pickle 的零拷贝权重格式，支持 JSON header 与元数据 |
| ONNX/opset | 跨框架计算图 IR 与算子版本集合 |
| tokenizer.json / chat_template | 分词器配置与对话模板；接入兼容的高频故障点 |
| canonical model manifest | AIHub 内部模型身份与制品清单的唯一记录 |
| capability card | 模型能力、协议、评测、价格、许可与合规状态的结构化卡片 |
| conformance L0-L5 | 协议一致性分级：HTTP 形状、schema、语义、高级能力、治理、观测归因 |
| served model identity | 实际响应请求的模型、provider、版本与参数，评测与合规需记录 |
| 评测钉选模式 | 禁止 fallback、auto router、缓存复用，固定参数与快照的评测模式 |
| eval evidence ledger | 绑定模型、harness、任务版本、预算、指标与原始轨迹的评测证据仓库 |
| harness gap | 同一模型在不同 harness 下的分数差异，是模型×harness 交互项 |
| pass@k / pass^k | k 次至少一次成功的覆盖率与 k 次全部成功的可靠性指标，不可混用 |
| SBOM/ML-BOM/VEX | 软件物料清单、机器学习物料清单与漏洞可利用性声明 |
| SLSA provenance | 软件供应链完整性等级与构建来源证明 |
| Sigstore / Model Signing | keyless 签名与透明日志；模型签名的发布者身份验证 |
| 开放权重 | 权重可下载不等于 OSI 开源，可能带用途限制、阈值或商业条款 |
| Mulan PSL v2 | 木兰宽松许可证第 2 版，MindIE 等国产项目采用 |
| AGPL §13 | 修改版作为网络服务可能触发源码提供义务的条款 |
| ELv2 / BUSL / SSPL | 源码可用或商业限制许可，不属于 OSI 开源，需隔离审查 |
| OpenRAIL | 带行为限制的开放权重许可，限制需向下游传递 |
| ZDR / BYOK | 零数据保留与自带密钥，用于数据治理与区域合规 |
| 信创 | 国产软硬件适配与合规要求语境，涉及昇腾等国产芯片与运行时 |

表 28：未核验项与首轮失败记录（口径：保留失败，不以后续成功覆盖；时间为 2026-12-04 UTC 或北京时间同日；影响结论的项已在正文标注）

| 项 | 状态与原因 | 对结论的影响 |
|---|---|---|
| GitHub API 精确指标 | 共享出口匿名配额耗尽（core remaining=0，reset 约 05:58:35Z），部分采集请求遭遇 403/429；大量项目 stars 使用 shields 徽章近似，pushed_at 为 null | 表 2 中带≈者为近似值，不可当精确现值；SGLang 等少数项目有 API 精确值 |
| raw.githubusercontent.com | 多次 30 秒超时，LICENSE/README 部分改用 jsDelivr 镜像；个别仓库 403 超限 | 个别许可字段标未核验；未将超时视为无许可 |
| LiteLLM 发布链事件原文 | BleepingComputer 与 The Hacker News 页面 403，仅有标题/摘要；官方 Security 页可访问 | 事件按报道口径记录，应对措施按官方页面 |
| Portkey 现行价格与 PANW 交易金额 | pricing 页重定向，投资者页 403；交易金额未披露 | 价格标未核验；收购事实以官方博客为准 |
| OpenRouter 收购交割与金额 | Stripe 页面正文抽取受限；交割与 75 亿美元为第三方报道 | 交易状态按宣布与第三方报道分开表述 |
| OmniRoute 官方资料 | raw 超时与 jsDelivr 包体超限，README 未直取；能力描述来自第三方镜像 | 未进入核心矩阵生产建议，仅作风险案例 |
| MindIE 许可冲突 | 第三方 2026-06 标 Proprietary，官方仓库 2026 LICENSE 为 Mulan PSL v2 | 以官方 LICENSE 为准，提示 CANN 等闭源依赖 |
| ONNX Runtime GenAI 仓库 | GitHub API 404、raw 404、徽章 repo not found；PyPI 0.20.0 于 2026-11-14 发布 | 源码可审计性存疑，不进入关键路径 |
| FastChat/TEI/Dynamo/LMCache 等 API | 部分采集请求 403 或 atom 失败，使用徽章与 atom 近似 | 表 2 活跃度标 ATOM 或未核验 |
| Hugging Face 规模与收购 | 模型数来自 D2L 教材口径，价格为搜索快照；Nvidia 收购为媒体报道且未见完成公告 | 规模与交易均标口径，不作为完成事实 |
| ModelScope 规模 | 官方 2026-03 为 17 万模型/2500 万用户；D2L 2026-11 为 28 万以上；另有 12 万二手 | 分别标注不合并 |
| DeepSeek V4 仿冒仓库 | 公开来源 URL 标题与检索结果均为 2026-04-24（帖文 “on-april-24-2026”），调研证据中的风险字段写 2026-05，属报告内部不一致，本文取 2026-04-24 并保留此取舍记录 | 白名单建议基于该公开提示，未做独立取证 |
| GAIA 数据条款 | HF 页面/API 直连失败，gated 与禁止转发来自检索快照 | 采用前需法务与官方条款复核 |
| Terminal-Bench 4.1 题数 | 官方站点确认 4.1 与重判，66 题仅来自 Snorkel 博客检索快照 | 标中等置信，不用于精确统计 |
| SWE-Lancer 公开子集 | 公开仓库 198/237 problem 与论文超过 1,400 题口径不同 | 引用时区分论文与公开仓库口径 |
| Together AI 融资正文 | 发布页与转载页 403/JS 受限，金额来自标题与检索快照 | 标中等置信 |
| Not Diamond 价格页 | 路径为 pricing-old，可能非当前价格 | 不作为确定价目 |
| Cohere token 价 | 第三方目录标注引用官方，官方正文未直取 | 标中等置信 |
| Mistral 价格与 SecNumCloud | 官方页直连失败，价格为 2026-06 索引日期；认证进行中未获证 | 标中低置信，发布前复核 |
| 企业版价格 | Kong、Higress、Bifrost、Portkey 等企业价目未公开或未核验 | 不列具体价格，仅写边界 |
| 性能数字 | 本报告未做本地推理实测，未引用跨口径第三方吞吐排名；网关 benchmark 由 GoModel 维护方发布，存在厂商倾向 | 所有性能结论以方法与口径为主，数字仅作相对量级 |
| 市场数据 | gateway 与 observability 锚点均为单一研究机构商业报告摘要，未经审计；AIHub 情景为自设假设 | 三档为演算，不是预测；对外不可当事实 |
| 法律意见 | 许可证、出口管制、AI 法规均为公开资料整理，非具体法域律师意见 | 商业决策前需外部律师复核 |
| 测试与 conformance | 本报告仅整理公开资料，未运行协议/评测/性能 suite | 结论为调研与方法建议，不是验收报告 |
| 跨报告 vLLM 治理时间 | vLLM 项目记录与 PyTorch 官方新闻稿为 2025-05 加入 PyTorch Foundation；推理调研记录写 2026-05 属笔误，本文取 2025-05 | 不影响治理判断 |
| 跨报告 FastChat 活跃度 | 推理 commits atom 末次提交 2025-06-02；生态调研第三方跟踪写 2026-05，本文取 2025-06-02 并注明 API pushed_at 未核验 | 不影响迁移判断 |
| 跨报告 Together 融资日期 | 公司调研记录为 2026-06-30，基准调研记录记 2026-07-01（抓取日期边界），本文取 2026-06-30 | 不影响金额与估值 |
