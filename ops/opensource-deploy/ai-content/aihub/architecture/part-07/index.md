---
title: AIHub 详细：参考架构与产品 · 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；A
lead: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
description: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 5（续）**

| 组件或产品 | 决策 | 采用或借鉴（证据） | 不照抄与反向设计 | 验证重点与退出控制 |
| --- | --- | --- | --- | --- |
| 资源禀赋调度策略 | 自建策略层（AIHub 设计 N，未实现），运行在既有持久执行引擎之上，不新增调度器产品 | 能力护照与探测统计给出时延、成功率、成本、上下文与工具画像；参考关键路径优先、硬约束过滤、预算/lease、审批 gate、在线重规划与评测校准 | 不把厂商速度自述当基线；不按单一星数、价格或模型名分配；不做不可回滚的抢占；不把计划当已实现性能 | 对照单一 harness、轮询、最快优先、能力匹配贪心、关键路径 HEFT 类基线与小图 oracle/下界；验证 makespan、质量非劣、单位成功成本、重试、人工等待与重复副作用；先离线回放再小流量 |
| 上下文与证据 | 自建契约与评测，集成现有存储 | ContextPack 以 URI、sha256、range 与媒体类型锚定真源；摘要只作派生视图（N，设计）；事件视图分离参考固定提交的 T3 架构（[架构](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/01_architecture.md)） | 不采用无来源黑盒摘要；不把 T3 的 handoff 预算等产品数字硬编码为协议字段 | 引用可打开、kept/dropped 保留率、rehydrate、截断三态、预算、缓存失效、注入红队；阈值先建基线（B/N） |
| Skill artifact 与 loader | 采用 Agent Skills 格式，自建 registry artifact 与 validator；loader 放 V1 | SKILL.md 目录、六字段 frontmatter、渐进披露与 scripts 执行约定（规范当前无版本号且 main 未 tag；[规范](https://agentskills.io/specification)） | 不把 allowed-tools 当 grant；不自动执行动态命令；项目/仓库来源按不可信处理；不把 MCP Skill 扩展字段当本地权限 | 发布严格校验、消费宽松兼容、固定 validator 与规范快照、签名 digest 与供应链扫描、路径/符号链接、脚本沙箱与超时输出上限、触发 precision/recall；复用代码与规范按 Apache-2.0（保留许可标识），文档（不含规范）按 CC-BY-4.0 署名，AGENTS.md 仓库内容按 MIT 核对（[治理](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/GOVERNANCE.md)、[LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/LICENSE)、[docs LICENSE](https://github.com/agentskills/agentskills/blob/83021e2be457a9b6679148719c1f6074f0ad975e/docs/LICENSE)） |
| 沙箱 runtime 与托管合作 | 采用多 runtime 加自建安全控制面；托管沙箱只合作 | agent-sandbox 提供 Sandbox、Template、Claim、WarmPool 抽象（B；[文档](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/)）；OpenSandbox 提供 egress 与 credential vault 设计（B；[文档](https://open-sandbox.ai/guides/credential-vault)）；Firecracker 提供 microVM 隔离（B；[仓库](https://github.com/firecracker-microvm/firecracker)）；E2B 提供 BYOC 与按秒计费（B；[价格](https://e2b.dev/pricing)） | 不重资产自建云；不以容器或裸 Wasm 作为不可信多租户边界 | 逃逸、默认出网、密钥进入快照、资源耗尽负测；合同要求数据可导出、运行时源码可用、补丁 SLA 与退出迁移 |
