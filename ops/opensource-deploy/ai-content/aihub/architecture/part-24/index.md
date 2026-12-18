---
title: AIHub 详细：参考架构与产品 · 4.8 资源禀赋感知的完整子任务编排与整体交付时延优化（续）
lead: 4.8 资源禀赋感知的完整子任务编排与整体交付时延优化（续）
description: 4.8 资源禀赋感知的完整子任务编排与整体交付时延优化（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**许可、数据与派生制品。** 许可证、provider AUP/服务条款、模型权重/API、工具、任务数据集与输出再分发权都进入硬过滤并记录快照；输入与派生 artifact/摘要继承数据分类、驻留与许可；热缓存、沙箱预取与历史 trace 不跨租户或策略边界；未定价或未授权端点不得作为 fallback，trace 用于估计需授权、脱敏与删除支持；端点能力取 Passport、Grant、Lease 与策略交集，工具注解、Agent Card、Skill allowed-tools 都不是授权。

**观测与可回放证据。** 每个调度决定写 RunEvent/Evidence：decision_id、policy/estimator 版本、候选端点与硬过滤原因、选中端点、score 输入、预算 reservation_id、lease/fencing、queue/lease/approval spans、估算与实际时延/成本、重试/抢占/hedging 分支、验证器 digest 与结果、handoff token/引用校验；OTel trace context 跨子任务与交接传播，审计不采样；估计漂移、SLO、预算与审批积压进入告警；证据可由原始事件重放。

**评测、门槛与公开承诺。** 预注册任务族、最小效用、样本量、停止规则、质量非劣边界、成本与尾延迟阈值；基线至少包括单一固定模型×harness、轮询、最快优先、能力匹配贪心与独立实现的 HEFT（异构最早完成时间列表调度启发式）基线；小 DAG 用 CP-SAT（约束规划）或 MILP（混合整数线性规划）精确解或可行下界、大 DAG 用松弛下界量化 optimality gap，比较确定性代理与在线策略同口径。分层覆盖任务族、DAG 规模、负载、冷启动与数据约束；配对样本做 power 与多重比较控制；消融去掉关键路径、交接、审批、估计器或重规划各自影响；两臂使用相同审批、缓存、并发与资源条件；输出任务族/矩阵条件 Pareto 前沿与置信区间，结果不跨任务族或版本外推。

**接受判据与承诺。** 预注册判据至少包含：质量配对 95% 置信区间下界不低于非劣界（沿用表 11 的等价口径或任务族预注册界）、时延改善的配对区间上界显示收益且单位成功成本不高于预注册界（成本下降单独按自身口径承诺）、硬约束越权为零、预算准入违规为零且 reservation 与账本一致（承认在途停止延迟会少量超支并单独计量，不宣称字面原子上限）、有副作用步骤重复提交为零、每条决策证据字段完整率 100%、固定模型/harness/协议指纹与失效期；样本不足、oracle 或下界未算、消融未做不作结论。只有调度专项门通过且客户任务族重复测得满足判据，才能对外描述“缩短交付时间”，公开承诺绑定受测矩阵与失效期。调度策略为确定性策略，在线重规划按策略版本运行，不做在线策略学习；生产调度关闭探索，研究性探索只可在独立影子环境按预注册进行且不进入本阶段产品承诺，外部市场式匹配不在本阶段。

**版本与模块映射。** 设计阶段包含 EndpointResourceProfile 字段、子任务契约、ScheduleDecision/PlanEvidence 日志与离线回放基线；资源账本、审批与 ContextPack 就绪并通过门后，V1 才启用调度策略与在线重规划，V2 再评估跨组织/联邦资源与市场式匹配（与表 8、表 9 和第 5 章一致，均为规划 N）；V2 的自适应/学习型路由只在预注册评测支持时开启，跨组织/联邦资源与市场式匹配另属条件项。调度策略是既有 Orchestrate/Govern 模块内的版本化策略层，运行在 Temporal/数据库持久执行之上，输入来自 Registry、Conformance、Router、账本与 ApprovalEvent，上下文用 ContextPack，工具用 MCP 一致性矩阵，证据进 Observe/Evaluate；不新增独立调度器产品或画布。对接产品只走有证据的 API/adapter：Orca 先按 CLI/MCP/本地插件能力评估，不假设公开 REST 或远程编排；T3、Multica、Paperclip 按各自公开 API/adapter 映射任务、审批与事件；验收挂在第 4.9 节与表 10 至表 12 的 G2/G3/G4/G5。

**2026-12-16 模块级验证（非多级调度实现）。** 为第 4.8 节集成选型，对公开候选模块做了隔离验证：Temporal、Hatchet、Conductor 的本地 workflow/重试/恢复路径；LangGraph、Microsoft Agent Framework、Google ADK、CrewAI、OpenAI Agents SDK 的 checkpoint/多 agent/审批路径；DSH、OpenHands Software Agent SDK、SWE-agent、Hive 与 Omnigent 的安装/构建/最小运行；以及 Microsoft Agent Governance Toolkit、OpenTelemetry、Langfuse SDK、Inspect AI、SWE-bench 的治理/观测/评测路径。验证的是模块级最小/深度路径：AGT 对未知策略名的部分动作存在 fail-open、Hatchet CLI 自定义端口自检异常、LoopForge 部分测试和 Docker 镜像受限、SWE-bench 真实镜像需预加载等已知问题；未接真实模型，也未完成多级 AIHub 控制面串联、配对交付时延 A/B 或预算/lease/审批故障注入。因此这些结果仅用于选型，本节仍为设计 N（未实现、未测量）；完整验证摘要与集成方案保留在 AIHub 工程仓的公开文档中。

### 4.9 风险、验证与交付边界

**必避反模式。** 把协议注解、Agent Card、Skill allowed-tools 或 told 规则当授权；把摘要当唯一真源；把 SSE、WebSocket、MCP subscriptions 或 AG-UI 当存储；把后置记录当预算硬停；把 heartbeat 或状态变更当锁与停止；把默认 Full access、local trusted、自动应答或自动提升输出当作 AIHub 默认；把 org chart 当 IAM；把调试日志当合规审计；把永久日志当有防篡改；把外部 Skill、工具结果、网页与摘要直接当指令；把许可名称、开放可访问或第三方材料状态当授权结论；把本章蓝图扩成第三平面或公司 OS。

**验证内容（按公开质量门分类，阈值先用自身任务集建基线）。**

- 发布与来源：许可元数据、schema 与版本、来源固定、公开链接、secret 扫描、制品归属声明和对外页面来源/版本元数据一致；归入 G1 与 G6。
- 协议一致性：Modern、Legacy 与 Dual-era 夹具；端点、必填头与 body 一致、Origin、错误码、discover、resultType、MRTR、Tasks、缓存隔离、订阅重同步；OAuth 资源元数据、PKCE/S256、issuer、resource、CIMD、凭据隔离与 token passthrough 零命中；归入 G3。
- 身份与资源：跨租户、scope 收窄、重放、audience、issuer、密钥不进入 prompt/env/argv/临时文件/快照、子进程与暖池继承、lease fencing、预算竞态/崩溃回收/离场零残留；资源画像字段 ACL、最小披露、跨租户信任根与越权披露负测；归入 G5 与 G4。
- 上下文与技能：引用可打开、kept/dropped 保留率、rehydrate、截断三态、预算/冲突记录、缓存失效矩阵、注入红队、工具选择 precision/recall、额外轮次与 token；Skill 字段与目录匹配、必填/限额/字符集、validator 与规范快照固定、签名与来源优先级、路径/符号链接逃逸、脚本沙箱/网络/输出、触发 precision 与 recall；机器断言与任务族统计分开，归入 G2、G1、G3 与 G5。
- 消息与治理：幂等、seq、replay、catch-up、断线重同步、背压、公告 ACL/内容隔离/去重、审批 payload/版本/到期/SLA/重放、停止可见、权限差异与到期、审计 hash chain、导出留痕与离场级联；归入 G4、G3、G5 与 G7。
- 调度专项：契约字段缺失必须拒绝调度；策略与估计器指纹可重放；估计分布校准/覆盖率与偏差、删失与漂移；相对基线（含独立 HEFT、oracle/下界）的 makespan、质量非劣、单位成功成本、关键路径/排队/冷启动/审批等待/交接 token/重试与抢占损失配对置信区间；lease/fencing、预算并发、崩溃恢复、旧 token 必败；有副作用步骤的幂等与重复提交否定测试；审批 payload/到期/重放；无探索、无自动回退；失败首轮证据保留；归入 G2、G3、G4 与 G5。
