---
title: AIHub 详细：竞品分析 · Multica：issue/run 协作工作区
lead: Multica：issue/run 协作工作区（7.2）。
description: Multica：issue/run 协作工作区（7.2）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

## 7.2 Multica：issue/run 协作工作区

- **模型与工作流。** Workspace→Project→Issue→Run：issue 是持久共享真源，run 是执行；run completed 不等于 done，默认进入 in_review 由人或集成收口；workflow step 绑定与陈旧写 409 等机制把状态机约束服务端化（B，[how it works](https://www.multica.ai/docs/how-multica-works)、[issues](https://www.multica.ai/docs/issues)）。
- **执行与隔离边界。** agent 运行在团队连接电脑的 daemon 上，继承 daemon 用户权限且没有 filesystem sandbox；也可经第三方 bridge，官方建议用专用用户、容器或 VM 兜底；standalone bridge 仍 PoC/单实例非 HA，另有 managed connection 模式（数据库锁 supervisor、journal 加密），二者成熟度分别标注；默认 Claude bypassPermissions、Codex danger-full-access，不能当作安全执行环境（B，[security model](https://www.multica.ai/docs/security-model)、[daemon runtimes](https://www.multica.ai/docs/daemon-runtimes)）。
- **身份与权限。** 角色为 owner、admin、member、guest；Access 分 Only me、workspace、specific，runtime 默认 private，private project 要求触发者与 agent owner 都在成员列表；每 run token 有效期不超过 24 小时，权限取 runtime owner、agent owner、触发者与 accountable member 的最低角色，敏感操作拒绝机器凭据（B，[agents](https://www.multica.ai/docs/agents)、[auth tokens](https://www.multica.ai/docs/auth-tokens)、[members roles](https://www.multica.ai/docs/members-roles)）。成员移除会级联停 runtime、归档 agent、取消未完成 run、暂停 autopilot 并清理授权（B）。
- **协作与通知。** 它不是通用消息总线：issue/comment mention 驱动 wakeup，@all 不含 agent，支持 /note、精确 mention UUID、squad leader、自触发防护与 handoff 限额；服务端 notification listener 有 subscriber/tier、actor 排除、issue/parent/project 去重、mention 单通知与系统事件抑制；人类有 Inbox，agent 无 inbox（B，源码可证部分 A，[mentioning agents](https://www.multica.ai/docs/mentioning-agents)、[squads](https://www.multica.ai/docs/squads)、[inbox](https://www.multica.ai/docs/inbox)）。
- **上下文、技能与工具。** 未见内置 LLM 摘要器（N，检索范围）；依赖 issue/comment 快照、provider session resume、context_overflow 新 session 与 CLI 的 --roots-only/--summary/--compact/--fields；skill/MCP 有优先级、per-run 配置与 receipt（B，[skills](https://www.multica.ai/docs/skills)）。官方 provider 列表含 31 个工具并列出 DeepSeek Harness，但需 dsh --profile multica --probe 与未上公共 npm 的 runtime bundle，接入前做供应链与端到端 smoke 评估（A/B/N，[providers](https://www.multica.ai/docs/providers)）。
- **对 AIHub 的意义。** 可借鉴 Issue/Run 分离、review 闸门、workflow 陈旧写冲突、per-run 最小角色 token、owner/Access/runtime/project 多交集、通知去重与循环熔断、skill receipt；反向设计其 daemon 权限继承、无沙箱、bypass/danger 默认与“云 bridge 即 HA”的误解。许可文件名为 Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；server/ee/LICENSE 为占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；许可名称、原文链接与权利边界以官方文件及法务确认，AIHub 不复制未明确授权代码/UI/EE（A，[LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE)、[licensing](https://multica.ai/licensing)）。
