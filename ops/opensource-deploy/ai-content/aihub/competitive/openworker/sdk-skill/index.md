---
title: AIHub 详细：竞品分析 · OpenWorker 实测（2/2）
lead: Harness SDK 文件整理、Skill 安装器、外部 runtime 与上游测试。
description: Harness SDK 文件整理、Skill 安装器、外部 runtime 与上游测试。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回 OpenWorker 实测](../index.html) · [竞品分析](../../index.html)

### 表 38（2/2）：OpenWorker 实测结果

| 特性 | 验证内容 | 结果 | 关键证据与边界 |
| --- | --- | --- | --- |
| Harness SDK + 文件整理示例 | `@openworkerai/harness-sdk@0.1.0-beta.9` 运行 `organizer.mjs`（仅加 1 行 `baseUrl` 指向代理）；10/10 文件归类；7 次模型调用、32 次工具回调、15 次审批；拒绝 1 次 move 后文件保持原位；41 个 scoping 用例（6 允许/35 拒绝） | **PASS** | 权限为应用层 scope（`sandbox: 'off'`），存在 lstat 与操作间 TOCTOU、硬链接未检测、64 KiB/100 项限制；审批拒绝后 `Run status` 仍为 `completed`，应用需自查结果；示例随包默认无 `baseUrl` |
| Skill 安装器 | `npx @openworkerai/openworker-harness-builder --agent claude --project .` 生成 `.claude/skills/...`（17 文件）；`--agent codex` 生成 `.agents/skills/...`（18 文件）；`--agent openworker` 生成 `.coworker/skills/...`；重装备份/交互确认/非法参数报错 | **PASS** | 未 pin 时 npm latest=`0.1.0-beta.9`（SDK pin `0.1.0-beta.6`）；`beta`=`0.1.0-beta.10`（SDK pin `0.1.0-beta.7`）；source checkout 与 published 内容/版本存在漂移；`references/installation.json` 引用缺失 |
| 外部 runtime 与上游测试 | `claude`/`codex`/`opencode`/`agy` worker runtime 与 `openworker`/`claude`/`codex` Lead runtime 源码/配置验证；Claude Code 2.1.352 与 Codex 0.179.0 本地无凭证安装；8 项 vendor fixture 离线测试 | **PASS（有限）** | 真实 Claude/Codex Lead 长会话与真实 vendor 认证未验证；Codex 需自定义 `CODEX_HOME/config.toml`（`supports_websockets=false`、`env_key=OPENAI_API_KEY`）；OW workerEnv 会过滤 `CODEX_API_KEY` 等变量，认证需父 shell 导出或 vendor config 登录；CLI integration 测试需 Rust `sdk-test-host`（本机无 cargo/rustc），浏览器预览需 Chrome（缺失） |

**表注：** 完整口径、证据路径与限制见[OpenWorker 实测](../index.html)；本页为表 38 分页展示。
