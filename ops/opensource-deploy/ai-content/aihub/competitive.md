---
title: AIHub 详细：竞品分析
lead: 竞品格局、四个控制面产品深拆、差异化定位与护城河，以及 OpenWorker 实测；详细内容经子页展开（第 7、18 章；表 15–17、38）。
description: 竞品格局、四个控制面产品深拆、差异化定位与护城河，以及 OpenWorker 实测。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../index.html)

## 竞品分析导读

AIHub 的竞争格局不是单一赛道，而是模型与平台巨头、观测评测、模型网关、低代码平台、沙箱/持久执行、编码 harness 与控制面/协作产品的七层相邻竞争。前六层是 AIHub 的相邻竞争者与采用组件；第七层的 Orca、T3 Code、Multica、Paperclip 是本次深拆的控制面产品：Orca 做本地优先 agent 开发环境，T3 Code 做编码智能体控制面，Multica 做 issue/run 协作工作区，Paperclip 做公司级组织、任务、预算与审批控制面。AIHub 不与它们争夺入口，而是通过 adapter 将任务、身份、审批与预算事件归一为跨模型×harness 的证据与治理执行。

OpenWorker（`andrewyng/openworker`，MIT，2026-12-18 实测）提供 Agent Teams、Harness SDK 与 Skill：native Lead + 真实 Claude Code/Codex worker 的本地流程、Harness SDK 文件整理示例与 Skill 安装器均验证通过；其审批/权限仍是应用层 scope，不是硬沙箱，也缺少跨模型×harness 的统一证据与治理交付能力。OpenWorker 可作为 Agent Teams / Harness SDK 类工具的上游对照与集成对象，而非被直接替换的同类控制面。

## 子页导航（所有页面按 ≤2 页 A4 组织，详细内容经链接展开）

- [竞品格局（7.1 + 表 15）](./landscape/index.html)：七层竞争格局与 31 行竞品明细（表 15 按类别分页）。
- [四个控制面产品深拆（7.2）](./control-planes/index.html)：Orca、T3 Code、Multica、Paperclip 的定位、机制、身份、预算、上下文与安全边界。
- [机制差异与能力矩阵（7.3 + 表 16）](./control-planes/mechanisms/index.html)：状态、权限、上下文、协议与安全边界的横向对比。
- [许可、价格与成熟度（7.4 + 表 17）](./control-planes/license/index.html)：四产品许可、官方文件、公开价格与版本线索。
- [与 AIHub 的关系（7.5）](./control-planes/integration/index.html)：集成、采纳与不复制边界。
- [差异化定位（7.6）](./control-planes/positioning/index.html)：AIHub 的八个差异化支点。
- [护城河、证据与竞争边界（7.7）](./control-planes/moat/index.html)：中立性、数据飞轮、不竞争边界与证据纪律。
- [OpenWorker 实测（第 18 章 + 表 38）](./openworker/index.html)：Agent Teams、真实 Claude Code → Codex、Harness SDK、Skill 安装器与限制。

## 口径与边界

竞品产品事实快照截至 2026-12-05（OpenWorker 实测为 2026-12-18）；A=官方规范、原始代码或固定提交、官方 API/release/LICENSE；B=官方文档、博客或厂商自述，AIHub 未独立复现；C=可靠二手；N=未核验或本轮未发现。四个控制面产品未安装实测；OpenWorker 实测为本机、本地 CLI 与 ModelHub `deepseek-flash` 代理验证（非真实 vendor 账号/模型），不是安全审计或性能 benchmark。详细证据与边界见各子页及 3FS `/hf3fs-jd/data/tmp/aihub-openworker-20261218/`。
