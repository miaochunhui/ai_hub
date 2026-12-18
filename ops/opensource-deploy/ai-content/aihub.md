---
title: AIHub
lead: 独立第三方 model×harness 任务完成评测与路由控制面：在给定任务与真实约束下找出最快、最好完成任务的组合，用可复现证据、路由与调度持续验证替换、导出与回滚。AI 成本相对交付成果价值可忽略，合规不是本方案的约束。
description: AIHub 商业计划总览：回答哪个 model×harness 组合在什么约束下能最快、最好地完成任务；含定位、核心方案、当前状态与子页导航。
asof: 2026-12-18
---

**定位。** AIHub 位于模型供应商与 harness 之上，提供独立、可迁移、可验证的控制面；不训练基础模型，不做重资产 GPU 云，不绑定单一模型或 harness。目标不是最便宜或最合规，而是在给定任务与真实约束下找到并持续验证最快、最好完成任务的组合。

**问题与方案。** 同名模型可能在版本、协议、工具接口、上下文与执行语义上不同，不同 harness 的子智能体、权限、审批、checkpoint 与遥测语义也不一致，同一任务在真实环境中的完成速度与结果质量差异很大。AIHub 把一次运行记录为 `model × harness × task × protocol × environment × constraints`，以能力发现、组合评测、路由与调度、证据复现四项能力，回答“在给定任务与约束下，哪个组合能最快、最好地完成任务”。AI 费用相对于交付成果的价值可忽略，成本最小化与合规不是本方案的优化目标或约束；约束指任务验收标准、时间预算、工具与环境可用性、可靠性及可复现性。

**当前状态。** 仓库已落地契约层、P0 叶级 DSH/OpenHands adapter、单级 DSH 策略闸门与 **P1 最小控制面**（七类 schema、DAG 编译与确定性基线调度、预算账本/lease fencing/审批/幂等、结构化验收、追加式证据、ExecutionEngine SPI 与单机 Temporal 适配器、submit/run 循环与 SQLite 恢复），并完成离线测试。**尚未实现/测量：** §4.8 完整生产级多级调度器、HEFT/CP-SAT/oracle 基线、在线重规划、生产 HA/多节点/TLS/认证、真实模型端到端与 P2 配对交付时延；Hatchet 因无 Docker/Postgres 阻塞，AGT 未集成。

**子页导航（每页 ≤2 页 A4，细节从这里展开）。**

- [战略与市场](./strategy/index.html)：定位、市场窗口与四类客群。
- [竞品分析](./competitive/index.html)：竞品格局、控制面产品与 OpenWorker 实测。
- [参考架构与产品](./architecture/index.html)：架构、资源调度、产品矩阵与质量门；含 [Benchmark](./architecture/benchmark/index.html) 入口。
- [商业、运营与财务](./business/index.html)：商业模式、定价、GTM、财务与风险。
- [开源、许可与背景资料](./governance/index.html)：开源许可、合规背景与来源术语。
- [交接与继续开发](./handoff/index.html)：代码入口、数据位置与下一步。

**口径与边界。** 市场、客户、价格、财务、融资与里程碑数字均为规划假设或情景推演，不是合同、收入指引或投资建议；许可、合规、认证与出口资料仅作为背景研究保留，不构成法律意见，也不作为 AIHub 的价值约束或核心卖点。除明确标注的模块级验证与 P1 最小控制面离线测试外，AIHub 产品、完整多级调度、真实模型端到端、生产 HA/多节点与交付时延基准尚未实现或未验证。OpenWorker 实测为单机、本地 CLI 与 `deepseek-flash` 模型代理的工程验证，不是安全审计、性能 benchmark 或真实 vendor 账号/模型验证。
