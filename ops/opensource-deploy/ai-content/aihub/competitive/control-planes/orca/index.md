---
title: AIHub 详细：竞品分析 · Orca：本地优先开发环境与远端/移动控制面
lead: Orca：本地优先开发环境与远端/移动控制面（7.2）。
description: Orca：本地优先开发环境与远端/移动控制面（7.2）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

## 7.2 Orca：本地优先开发环境与远端/移动控制面

- **定位与形态。** Orca 官方称其为 agent development environment：桌面端 macOS、Windows、Linux，加 iOS/Android companion；projects/worktrees 是核心工作单位，agent session 在 worktree 与 terminal 中运行；`orca serve` 或 Remote Orca Server 持有运行时，桌面、浏览器与手机作为客户端；SSH target 与 Cloud VM 是用户控制的执行目标，Orca 不售卖 VPS（B，[docs](https://orca.dev/docs)、[ways to run](https://orca.dev/docs/ways-to-run)、[remote servers](https://orca.dev/docs/remote-servers)）。许可文件为 MIT，版权行注明 Lovecast Inc.；站点品牌为 Stably AI，Terms 页面列出的主体、品牌关系及适用版本以原文与合同为准（A/B，[LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE)、[terms](https://orca.dev/terms)）。
- **任务与协作机制。** 官方 orchestration 文档定义 Run、Task、Dispatch、Message 与 Decision gate；Dispatch 是生命周期权威，worker_done 消息应同时带 taskId 与 dispatchId；除 @worktree 固定组外，消息组只解析发送者自身 Run 的 live Dispatches，无 Run 拒绝，worker_done 不用组地址；该编排仍是实验特性（B，[orchestration](https://orca.dev/docs/cli/orchestration)）。独立产品级公告/广播原语在本轮公开资料中未发现（N，不等于不存在）。
- **身份与权限边界。** managed agent session 有独立工具与身份 token；bots 可由 Slack、Linear、GitHub、邮件、日程与 chat 触发，并通过 proven identity 共享能力（B/PR 自述层，代码 diff 未核验）。但 bot 默认在 owner 的 agent 登录或账号下运行，Google 在线服务也以 owner 身份操作；Who can ask 主要约束聊天入口，event automation 与 webhook 是另外的触发路径；draft-only、merge-only-when-asked 等是提示规则而不是运行时强制（B，[bot security](https://orca.dev/docs/bots/security)、[connectors](https://orca.dev/docs/bots/connectors)）。权限模式含 Manual、Auto、Yolo，官方文档与支持资源显示默认 Full access，并会预填跳过审批/沙箱的参数；worktree 是并行与误伤边界，不是 OS 或容器沙箱（B，[agents supported](https://orca.dev/docs/agents/supported)、[agents sessions](https://orca.dev/docs/model/agents-sessions)）。
- **工具、插件与密钥风险。** 插件 manifest 把执行分为 data、declarative、sandboxed-ui、trusted-worker 等级并要求 capability consent，validator 与 kill list 存在，但社区审核不是安全认证；command MCP 的设置与环境变量在缺少系统 keychain 时可明文落盘，web MCP 加密（B，[plugin manifest](https://github.com/stablyai/orca/blob/v1.4.290/docs/reference/plugin-manifest.md)、[bot security](https://orca.dev/docs/bots/security)）。Artifacts 的公开链接可免登录查看，创建/更新/删除需登录，发布受设备级开关控制（Settings → Artifacts，仅人类可改；固定 tag v1.4.290 对新 profile 默认开启、旧 profile 保留原设置；关闭不删除既有链接）；Orca Cloud 未取走请求最多保留 1 天，webhook 调用正文等文本最多保留 7 天，不适合作为唯一消息总线或持久审计（B，[artifacts](https://orca.dev/docs/cli/reference#artifacts)、[settings](https://orca.dev/docs/settings#artifacts)、[v1.4.290 文档源](https://github.com/stablyai/orca/blob/v1.4.290/docs/site/content/docs/cli/reference.mdx#artifacts)、[retention](https://orca.dev/docs/bots/security#where-a-bot-runs-and-where-its-data-stays)）。
- **上下文与技能。** 未见自研 LLM 摘要器；/compact 按 agent 能力矩阵委托 provider（官方确认五家），context ring 只有 Claude，compactInstructions 仅见 PR 片段且本轮未核验；Rewind/Hand Off 与 hooks 是上下文与工作流辅助（B/N，[hooks and memory](https://orca.dev/docs/agents/hooks-memory)）。Skill 是薄 SKILL.md 跳板加与二进制版本匹配的 CLI 指南，share link 不可变、可撤销，但不删除已安装副本；发布需单独权限且默认关闭（B，[skills](https://orca.dev/docs/cli/skills)）。3KB hook 回灌见 PR 自述（B，未复现）；指南约 45KB 单行故障本轮未核验（N）。
- **对 AIHub 的意义。** 可借鉴 session 身份与 provenance、Run 作用域消息、Dispatch 生命周期、provider compaction/hook 能力声明、worktree/remote 资源亲和与插件信任分级；反向设计点是 per-tool/host/session scope、重放检测、worktree 与沙箱分离、凭据不进入环境或配置、chat/event/webhook 共用授权面、ACL 与撤回、Cloud 留存不充当审计。Orca 官方支持列表直接列出 DeepSeek Harness（A，文档列名；端到端 smoke 未做 N，[supported](https://orca.dev/docs/agents/supported)），适合作为 IDE/工作空间上游适配对象，不作为 AIHub 的 IDE 竞争产品。
