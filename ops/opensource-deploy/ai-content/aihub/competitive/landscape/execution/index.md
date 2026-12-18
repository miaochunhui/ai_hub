---
title: AIHub 详细：竞品分析 · 表 15（4/5）
lead: 间接执行与治理：E2B/OpenSandbox/Cloudflare、Temporal/Argo/Kueue、OpenHands/OpenCode/Cline/Goose/Qwen Code、Claude Code/Codex CLI/Gemini CLI/GitHub Copilot、企业自建与开源拼装。
description: 间接执行与治理：E2B/OpenSandbox/Cloudflare、Temporal/Argo/Kueue、OpenHands/OpenCode/Cline/Goose/Qwen Code、Claude Code/Codex CLI/Gemini CLI/GitHub Copilot、企业自建与开源拼装。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回竞品格局总览](../index.html) · [竞品分析](../../index.html)

### 表 15（4/5）：竞品格局

| 类型 | 代表 | 能力定位 | 公开价格锚 | 优势 | 劣势或结构风险 | AIHub 关系 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 间接 | E2B、OpenSandbox 与 Cloudflare Sandbox | Agent 沙箱运行时与控制面，microVM、隔离、BYOC 或边缘 | E2B Pro 150 美元每月加按秒用量 [来源](https://e2b.dev/pricing)；Cloudflare Workers Paid 5 美元每月加容器用量 [来源](https://developers.cloudflare.com/containers/platform/pricing/index.md)；OpenSandbox 开源免费 [来源](https://www.linuxfoundation.org/press/agentic-ai-foundation-announces-four-new-projects-agent-skills-open-responses-openenv-and-opensandbox) | 隔离与容量能力成熟 | 缺评测路由与多租户治理；平台或锁定风险 | 作为运行后端与标准，安全控制面自建 | [来源](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/quickstart/) |
| 间接 | Temporal、Argo 与 Kueue | Temporal 持久执行；Argo 与 Kueue 仅作 K8s 外部可选集成 | Temporal Cloud 每百万 actions 50 美元起 [来源](https://temporal.io/pricing) | 可靠性语义成熟 | Argo 与 Kueue 不是 AIHub 交付项；仅参考集成 | 仅采用 Temporal 作为可选内核；其他不交付 | [来源](https://temporal.io/blog/temporal-raises-usd550m-series-e-at-usd12-55b-valuation-ai) |
| 间接 | OpenHands、OpenCode、Cline、Goose、Qwen Code | 开源编码与通用 harness，含权限、MCP、子代理与部分沙箱 | OpenHands Teams 500 美元每月含 10 席，额外 50 美元每席 [来源](https://www.openhands.dev/pricing)；OpenCode Go 10 美元、Go Plus 40 美元每月 [来源](https://opencode.ai/console/go.md)；ClinePass 9.99 美元每月 [来源](https://docs.cline.bot/getting-started/clinepass.md) | 开源、迭代快、开发者体验强 | 薄 harness 商业难，安全边界不一致，能力碎片化 | 作为适配对象与执行引擎，治理层统一 | [来源](https://docs.openhands.dev/sdk/guides/security.md) |
| 间接 | Claude Code、Codex CLI、Gemini CLI 与 GitHub Copilot | 模型厂商垂直整合的编码 agent，模型加订阅加云闭环 | Claude 订阅与 API 按官网；Codex 包含在 ChatGPT 付费计划与 API 中 [来源](https://claude.com/pricing) | 模型、harness、分发一体化，体验强 | 模型锁定，权限与沙箱边界不一，企业跨供应商治理弱 | 作为首选 harness 适配对象，同时保持替代与审计 | [来源](https://code.claude.com/docs/en/sandboxing.md) |
| 间接 | 企业自建与开源拼装 | 用开源评估、观测、网关与沙箱自行拼装控制面 | 主要是人力与云成本 | 可完全自控、可定制 | 维护成本高、证据不统一、难通过独立审计 | AIHub 提供预集成治理与证据，而非要求替换现有组件 | [来源](https://docs.litellm.ai/docs/enterprise) |

**表注：** 本页为表 15 分页展示；完整证据等级、价格口径与四控制面产品补充口径见[竞品格局总览](../index.html)；各单元格来源链接随行保留。
