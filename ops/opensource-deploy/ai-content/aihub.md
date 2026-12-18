---
title: AIHub
lead: 独立第三方的 model×harness 评测与治理控制面：以能力护照、组合评测、审计证据与主权部署，在受测矩阵和合同 SLA 内提供可验证的替换、导出与回滚。本页是 2 页 A4 总览；详细论证、数据和交接内容见子页。
description: AIHub 商业计划 2 页 A4 总览：定位、架构、客户、竞品、商业模式、路线图、合规与当前进展，含 OpenWorker 竞品实测；详细内容见子页。
asof: 2026-12-18
---

**定位。** AIHub 在模型供应商与 harness 之上提供独立、可迁移、可审计的控制面；不训练基础模型，不做重资产 GPU 云，不绑定单一模型或 harness。

**问题与切入点。** 同名模型可能对应不同版本、协议、许可、区域和价格；不同 harness 的子智能体、权限、审批、checkpoint、沙箱和遥测语义不一致；排行榜给的是“模型+harness”组合分。AIHub 把一次可审计运行写成 `model × harness × task × protocol × environment × policy`，用能力护照、组合评测、路由调度和治理证据回答“哪个组合在什么约束下最可靠、最便宜、最合规”。

**产品与架构。** 四个核心功能：能力发现、组合评测、路由与调度、治理与证据；参考架构由 Registry、Conformance、Router、Orchestrate、Observe、Govern 与 Sandbox 组成。调度逻辑 harness（稳定 `harness_id` 与契约），叶级 harness 仅实现 `Harness` 协议，DSH、OpenHands 等实现通过 adapter 替换，provider SDK 不进入调度层。仓库已落地契约层、P0 叶级 DSH/OpenHands adapter、单级 DSH 策略闸门与 **P1 最小控制面**（七类 schema、DAG 编译/硬过滤/确定性基线调度、基础预算账本/lease fencing/审批/幂等、结构化验收、追加式证据与本地 OTel 兼容 trace 元数据、ExecutionEngine SPI + Temporal 适配器、最小 submit/run 循环与单机 SQLite 恢复层），并完成离线测试。**未实现/未测量**：第 4.8 节的完整生产级多级调度器、HEFT/CP-SAT/oracle 基线、在线重规划、将 ExecutionEngine/Temporal 接入 ControlPlane 循环、生产 HA/多节点/TLS/认证，以及 P2 配对交付时延基准；Temporal 仅单机 `start-dev` + SQLite 离线验证，Hatchet 因无 Docker/Postgres 阻塞，AGT 未集成，无真实模型凭据。P1 最小控制面不是 §4.8 完整多级实现或交付时延证据。

**客户与商业。** 客群按 toG、toM、toB、toC 分层，优先受监管私有化、政企、研发平台与生态合作；toC 以开源和开发者漏斗为主。产品形态包括开源核心、企业治理版、托管云、主权版与 OEM；开源核心保持可迁移，企业治理、主权交付、认证和长期支持收费。规划节奏为 MVP 2027-Q2、V1 2027-Q4、V2 2028-Q4；收入、客户数、财务、融资与里程碑数字均为规划假设，不是合同、收入指引或投资建议。

**竞品与护城河。** AIHub 不是通用网关、trace 界面、低代码画布或单一模型榜单；差异化在跨组合的可复现实证、跨 harness 的运行契约、企业治理与主权部署，以及可导出的证据资产。通用代理和单点工具会继续商品化，绑定模型、harness、任务与合规约束的评测及退出路径更难替代；结论只覆盖受测矩阵并带失效期。2026-12-18 新增《竞品分析》子页并完成 OpenWorker 实测（Agent Teams 多 Agent 流程、真实 Claude Code → Codex 协作、Harness SDK/文件整理示例与 Skill 安装器）；结论是核心特性真实可跑，但属于本地 CLI 与模型代理验证，不是官方 vendor 账号/模型验证，权限为应用层 scope；详见子页第 18 章与 3FS 证据。

**当前进展。** 仓库已包含 `ops/aihub-harness-contract/`（9 个契约/替换测试）、`ops/aihub-adapters/`（P0 叶级 DSH/OpenHands adapter；离线两阶段各 50 项测试）、`ops/aihub-control-plane/`（P1 最小控制面；2026-12-17 最终复核（`P1_FINAL3_EVIDENCE.md`）`Ran 333 tests in 131.285s`、333 项测试全部通过、无跳过，含本地 DSH E2E 与单机 Temporal 离线场景）、`ops/dsh-multiagent-delivery/`（48 项单级硬性验收检查）、模块验证摘要和集成方案。2026-12-16 的公开模块验证覆盖 Temporal、Hatchet、Conductor、LangGraph、Microsoft Agent Framework、Google ADK、CrewAI、OpenAI Agents SDK、DSH、OpenHands SDK、SWE-agent、Hive、Omnigent、AGT、OTel、Langfuse SDK、Inspect AI、SWE-bench 等；详细结论、阻塞与下一步见子页。

**详细子页（从这里展开）。**

- [战略与市场](./strategy/index.html)：执行摘要、定义与边界、市场窗口、客群（toG/toM/toB/toC）（第 1–3、6 章；表 1–3、13–14）。
- [竞品分析](./competitive/index.html)：竞品格局、四个控制面产品深拆、差异化定位与护城河，以及 OpenWorker 实测；1 个导读 + 22 个子页，每页 ≤2 页 A4（第 7、18 章；表 15–17、38）。
- [参考架构与产品](./architecture/index.html)：技术架构、§4.8 资源禀赋感知调度、产品矩阵、版本路线与质量门（第 4–5 章；表 4–12）。
- [商业、运营与财务](./business/index.html)：商业模式、定价与单位经济、GTM、运营、团队、五年三情景财务与风险退出（第 8–9、12–15 章；表 18–20、24–33）。
- [开源、合规与附录](./governance/index.html)：开源与许可、合规/安全/供应链/数据主权、调研方法、来源与术语（第 10–11、16 章；表 21–23、34–36 与术语表）。
- [交接与继续开发（新机器）](./handoff/index.html)：GitLab 代码入口、3FS 数据位置、已完成工作、已知阻塞与下一步（第 17 章；表 37）。

**口径与边界。** 本页及子页的市场、客户、价格、财务、融资与里程碑数字均为规划假设或情景推演；许可证、合规、出口与主权结论为研究性整理，不构成法律意见。除已标注的模块级验证与 P1 最小控制面离线测试外，AIHub 产品、§4.8 的完整生产级多级调度器、真实模型端到端、生产 HA/多节点和交付时延 benchmark 尚未实现或未验证；P1 的预算/lease/审批仅为离线最小实现，不是生产级强制或完整多级调度证据。OpenWorker 实测为单机、本地 CLI 与 `deepseek-flash` 模型代理的工程验证，不是安全审计、性能 benchmark 或真实 vendor 账号/模型验证；详见竞品分析子页。
