---
title: AIHub 详细：竞品分析 · 表 16（2/2）
lead: 四产品能力矩阵（表 16，分页）。
description: 四产品能力矩阵。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回机制差异](../mechanisms/index.html) · [四产品总览](../index.html)

### 表 16（2/2）：四产品能力矩阵

| 能力维度 | [Orca](https://orca.dev/docs) | [T3 Code](https://t3.codes/docs/) | [Multica](https://www.multica.ai/docs/) | [Paperclip](https://docs.paperclip.ing/) |
| --- | --- | --- | --- | --- |
| 资源禀赋与整体时延 | 配对主机/会话内的 session、worktree 与资源配额安排；跨厂商模型×harness 资源画像与 makespan 优化本轮未发现（N）；orchestration 为实验性且 Run 不承担调度 | 线程/工作流调度自身 provider 执行；跨 harness 统一资源画像与交付时延优化本轮未发现（N） | issue 队列、通知调度自身任务；跨厂商模型/harness 统一画像与 makespan 优化本轮未发现（N） | org heartbeat/adapter 调度自身任务；预算治理有公开文档，跨 harness 统一资源画像与时延优化本轮未发现（N） |
| 上下文与技能 | 委托 provider 的 /compact（确认五家）；context ring 仅 Claude；薄 SKILL.md 加 CLI 指南；未见自研 LLM 摘要器（B/N） | handoff 预算默认 16000 tokens、范围 1024-64000；新 prompt 不截断，排除 reasoning/tool state/attachments；历史由工具读取（B，[portable handoffs](https://t3.codes/docs/portable-handoffs.md)） | issue/comment 快照加 provider session resume，overflow 新 session；分层 brief、skill/MCP 优先级与 receipt；未见内置 LLM 摘要器（B/N） | AGENT_HOME/instructions bundle 入口常驻、其余按需、带配额；配置 revision/CAS/rollback；文件内容无版本历史；sessionParams 仅恢复适配器 session（B/A） |
| 协议、工具与扩展 | MCP servers、CLI、插件 manifest 分级；公开 REST/OpenAPI 本轮未发现（N）；command MCP 环境变量可能明文（B） | typed RPC、ACP provider、双向 MCP（注入服务端加外部 /mcp OAuth）、MCP events；只读 MCP client 拒绝写工具（A/B） | Web/WS/CLI/daemon API；MCP 配置按 workspace/agent/runtime、per-run 合并与 receipt；官方列表含 DeepSeek Harness，需 profile 与供应链评估（B/A/N） | REST API、adapter heartbeat、connector 四闸；Ask-first 动作审批；prompt injection 检测覆盖已知工具结果但有盲区（B） |
| 安全隔离与默认值 | worktree 不是 OS 沙箱；默认 Full access；插件有信任分级，社区审核不是安全认证；Artifacts 公开链接可免登录查看（B，[artifacts](https://orca.dev/docs/cli/reference#artifacts)） | 环境隔离边界是 OS 用户不是沙箱；默认 Full access；filesystem:read 覆盖该 OS 用户可读范围；managed policy 只是上限（A/B） | daemon 继承 OS 用户权限、无 filesystem sandbox；默认 bypass/danger-full-access；建议专用用户/容器/VM（B） | low-trust preset 要求隔离 workspace 与 sandbox driver；输出 quarantine 加人工 promote；官方称 containment 不是完整隐私系统（B） |
| 人工监督与注意力 | Needs you 等人工节点；审批与 bot 入口；Who can ask 只约束部分入口（B） | approval/question 唤醒；snooze/settle/archive；push 需 opt-in 并可能带 project/thread/model/status（B） | issue review 闸门；Inbox 与通知去重/聚合；mention 驱动 wakeup；agent 无 inbox（B/A） | board 审批、ranked decisions、approval 队列与 cost 视图；审批当前不见 payload hash/到期字段（B/N） |

**表注：** 本页为表 16 分页展示；完整口径见[机制差异](../mechanisms/index.html)与表头说明；产品行为未由 AIHub 安装实测，证据等级随格标注。
