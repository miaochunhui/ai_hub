---
title: AIHub 详细：竞品分析 · T3 Code：事件溯源式编码智能体控制面
lead: T3 Code：事件溯源式编码智能体控制面（7.2）。
description: T3 Code：事件溯源式编码智能体控制面（7.2）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

## 7.2 T3 Code：事件溯源式编码智能体控制面

- **定位。** 官方 FAQ 明确 harness 是工具、执行循环与结果的组合，T3 Code 驱动已安装 harness，自身不是 harness；至少一个已安装且认证的 provider 才能开始 thread（B，[FAQ](https://t3.codes/docs/faq.md)）。当前官方 provider 列表包括 Claude Code、Codex、Grok Build、Google Antigravity、OpenCode、Kiro、Pi、Muse Code、fx 与任意 ACP agent；Cursor 集成已归入 Grok Build，不作为独立 provider（B，[providers ACP](https://t3.codes/docs/providers-acp.md)、[cursor](https://t3.codes/docs/cursor.md)）。
- **架构与状态真源。** server 独占 provider 进程、终端、Git、checkpoint、持久状态与项目文件；web、desktop、mobile 使用 typed RPC；Orchestrator 串行处理命令，EventSink 在同一事务提交事件、投影、命令收据与 outbox，EffectWorker 在提交后执行副作用并回灌命令；ack 表示意图提交不等于副作用完成，replay window 有界（A/B，[architecture](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/01_architecture.md)）。
- **权限与身份。** 四种权限模式为 Supervised、Auto-accept edits、Auto、Full access，默认 Full access；managed policy 只是上限，非法或未知策略键启动拒绝（B，[permission modes](https://t3.codes/docs/permission-modes.md)）。环境隔离边界是 OS 用户而不是 sandbox，full-scope session 近似 shell，filesystem:read 覆盖该 OS 用户全部可读文件（B/A，[SECURITY](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/SECURITY.md)）。身份侧使用 scoped session、DPoP 与短时 ticket、逐 RPC scope、MCP 独立 audience、guest HMAC 单 share、linkOrigin fence；scope 只能收窄，peer link 用 T3-Mode-Limit 向下交集（A/B，[environment auth](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/docs/internals/04_environment-auth.md)）。layout/setup 类命令要求精确文本审批并在执行前重读，受权限模式、policy 上限与 link fence 限制（B/A）。
- **任务、子代理与 MCP。** thread/turn 持久，settle、snooze、archive 是服务端状态，approval/question/error 可唤醒；queue 与 steer 表达排队与注入；delegate_task 支持 provider/model/worktree/linked machine，子权限不超过父，Stop 父会停子（B，[subagents](https://t3.codes/docs/subagents.md)）。MCP 是双向的：settings 注入服务端、外部 /mcp 走 OAuth，MCP events 支持 poll/stream/webhook，只读 MCP client 拒绝写工具（A/B，[tools](https://t3.codes/docs/tools.md)）。
- **上下文与 handoff。** T3 的 portable handoff 明确预算与取舍：T3CODE_CONTEXT_HANDOFF_TOKEN_CAP 默认 16000、范围 1024–64000，新 prompt 不截断，排除 reasoning、tool state 与 attachments，省略的历史由 thread-reading tool 按需读取；容量不足时自动新 provider session（B，[portable handoffs](https://t3.codes/docs/portable-handoffs.md)）。这提供了“有损但可回溯”的样本，但不是跨 harness 状态迁移标准。

- **T3 版本迁移边界。** V1→V2 迁移包含 thread 元数据、消息、时间戳与受支持附件（桌面首启另迁 stashed prompts、drafts、layout、theme）；不含 live provider session、旧 run、checkpoint/diff、工具活动、approval 与计划历史；V1 与 V2 不同步，但设置、附件与工作区文件保持共享；旧 state.sqlite 可备份后以只读方式查询（B，[thread migration](https://t3.codes/docs/thread-migration.md)）。
- **对 AIHub 的意义。** 可借鉴事件/命令/投影/outbox/收据的事务边界、provider capability 与 runtimePolicy、handoff 预算与可读原历史、逐 RPC scope/audience/link fence、snooze 与通知；不照抄默认 Full access、把 OS 用户当沙箱、设置文件明文密钥、把 Labs 当稳定能力、把调试 activity 当合规审计。AIHub 应把 T3 当作控制面 adapter 与 HITL 样本，而非重做 coding UI；ACP 可承接 agent，但具体 harness 的端到端可用性仍需 smoke（N）。
