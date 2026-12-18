---
title: AIHub 详细：竞品分析 · OpenWorker 实测（1/2）
lead: Agent Teams 实测：真实 Claude Code → Codex、native 团队流、基础 CLI/provider。
description: Agent Teams 实测：真实 Claude Code → Codex、native 团队流、基础 CLI/provider。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回 OpenWorker 实测](../index.html) · [竞品分析](../../index.html)

### 表 38（1/2）：OpenWorker 实测结果

| 特性 | 验证内容 | 结果 | 关键证据与边界 |
| --- | --- | --- | --- |
| Agent Teams：真实 Claude Code 修 Bug → Codex 验收 | 真实 `owteams` 会话；native OpenWorker Lead（deepseek-flash）拆分工单；Claude Code 2.1.352 worker `implementer-4` 修复 `math_utils.add`、补 negative-sum unittest 与 README，提交 `c7e2925…`；Codex 0.179.0 worker `verifier-1` 在独立 worktree 复核 exact commit 并重跑 3 tests OK；Lead 集成到本地分支 `openworker/1c1928…`，未 push | **PASS**（142.1 s，exit 0） | 真实 CLI、Work board/MCP 与 Git worktree 跑通；Claude/Codex 均对 `deepseek-flash` 提示 unrecognized/fallback；无真实 vendor 账号/模型；上游 `probe-local-team.mjs` 适配副本需修正 import bug |
| Agent Teams：原生多 Agent 团队流 | native Lead + implementer/verifier 通过 Work board 分派；implementer 在独立 worktree 实现并提交（分支 `openworker/3c6ee7…`，commit `3c66e5f…`），verifier 独立验证；Lead 集成；2 tests OK；约 4m21s | **PASS** | 未自动清理 worktrees（遗留 5–6 个）；`/hf3fs-jd` symlink 路径触发 worktree 报错，需 canonical `/3fs/...`；verifier 产生 `__pycache__` 会让工作树 dirty；使用 `--approval-mode bypass-approvals` |
| Agent Teams：基础 CLI / provider | `owteams run --format json` 返回 `PONG`、读取 `hello.txt` 返回 `PINEAPPLE-42`；`owteams providers list` 显示 `modelhub ready`；模型 `modelhub/deepseek-flash` | **PASS（需安装绕过）** | 普通 `npm install @openworkerai/agent-teams-cli@beta` 在无 make/gcc 主机因 `better-sqlite3@12.11.1` 构建失败；需 `--ignore-scripts` + 官方预编译 `node-v137-linux-x64` 二进制 |

**表注：** 完整口径、证据路径与限制见[OpenWorker 实测](../index.html)；本页为表 38 分页展示。
