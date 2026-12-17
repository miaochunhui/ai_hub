---
title: AIHub
lead: 独立第三方的 model×harness 评测与治理控制面：以能力护照、组合评测、审计证据与主权部署，在受测矩阵和合同 SLA 内提供可验证的替换、导出与回滚。本页是 2 页 A4 总览；详细论证、数据和交接内容见子页。
description: AIHub 商业计划 2 页 A4 总览：定位、架构、客户、竞品、商业模式、路线图、合规与当前进展；详细内容见子页。
asof: 2026-12-17
---

**定位。** AIHub 在模型供应商与 harness 之上提供独立、可迁移、可审计的控制面；不训练基础模型，不做重资产 GPU 云，不绑定单一模型或 harness。

**问题与切入点。** 同名模型可能对应不同版本、协议、许可、区域和价格；不同 harness 的子智能体、权限、审批、checkpoint、沙箱和遥测语义不一致；排行榜给的是“模型+harness”组合分。AIHub 把一次可审计运行写成 `model × harness × task × protocol × environment × policy`，用能力护照、组合评测、路由调度和治理证据回答“哪个组合在什么约束下最可靠、最便宜、最合规”。

**产品与架构。** 四个核心功能：能力发现、组合评测、路由与调度、治理与证据；参考架构由 Registry、Conformance、Router、Orchestrate、Observe、Govern 与 Sandbox 组成。调度逻辑 harness（稳定 `harness_id` 与契约），叶级 harness 仅实现 `Harness` 协议，DSH、OpenHands 等实现通过 adapter 替换，provider SDK 不进入调度层。第 4.8 节的资源禀赋感知子任务调度、HEFT/CP-SAT 基线、预算/lease/审批和在线重规划仍是**设计 N（未实现、未测量）**；仓库目前落地的是契约层和单级 DSH 策略闸门，不是多级 AIHub 实现或交付时延证据。

**客户与商业。** 客群按 toG、toM、toB、toC 分层，优先受监管私有化、政企、研发平台与生态合作；toC 以开源和开发者漏斗为主。产品形态包括开源核心、企业治理版、托管云、主权版与 OEM；开源核心保持可迁移，企业治理、主权交付、认证和长期支持收费。规划节奏为 MVP 2027-Q2、V1 2027-Q4、V2 2028-Q4；收入、客户数、财务、融资与里程碑数字均为规划假设，不是合同、收入指引或投资建议。

**竞品与护城河。** AIHub 不是通用网关、trace 界面、低代码画布或单一模型榜单；差异化在跨组合的可复现实证、跨 harness 的运行契约、企业治理与主权部署，以及可导出的证据资产。通用代理和单点工具会继续商品化，绑定模型、harness、任务与合规约束的评测及退出路径更难替代；结论只覆盖受测矩阵并带失效期。

**当前进展。** 仓库已包含 `ops/aihub-harness-contract/`（9 个契约/替换测试）、`ops/dsh-multiagent-delivery/`（48 项单级硬性验收检查）、模块验证摘要和集成方案。2026-12-16 的公开模块验证覆盖 Temporal、Hatchet、Conductor、LangGraph、Microsoft Agent Framework、Google ADK、CrewAI、OpenAI Agents SDK、DSH、OpenHands SDK、SWE-agent、Hive、Omnigent、AGT、OTel、Langfuse SDK、Inspect AI、SWE-bench 等；详细结论、阻塞与下一步见子页。

**详细子页（从这里展开）。**

- [战略与市场](./strategy/index.html)：执行摘要、定义与边界、市场窗口、客群（toG/toM/toB/toC）、竞品与护城河（第 1–3、6–7 章；表 1–3、13–17）。
- [参考架构与产品](./architecture/index.html)：技术架构、§4.8 资源禀赋感知调度、产品矩阵、版本路线与质量门（第 4–5 章；表 4–12）。
- [商业、运营与财务](./business/index.html)：商业模式、定价与单位经济、GTM、运营、团队、五年三情景财务与风险退出（第 8–9、12–15 章；表 18–20、24–33）。
- [开源、合规与附录](./governance/index.html)：开源与许可、合规/安全/供应链/数据主权、调研方法、来源与术语（第 10–11、16 章；表 21–23、34–36 与术语表）。
- [交接与继续开发（新机器）](./handoff/index.html)：GitLab 代码入口、3FS 数据位置、已完成工作、已知阻塞与下一步（第 17 章；表 37）。

**口径与边界。** 本页及子页的市场、客户、价格、财务、融资与里程碑数字均为规划假设或情景推演；许可证、合规、出口与主权结论为研究性整理，不构成法律意见。除已标注的模块级验证外，AIHub 产品、多级调度器、预算/lease/审批、真实模型端到端和交付时延 benchmark 尚未实现或未验证。
