---
title: AIHub 详细：竞品分析 · 四个控制面产品
lead: 四个控制面产品深拆、机制差异、许可、关系与差异化定位（7.2–7.7）。
description: 四个控制面产品深拆、机制差异、许可、关系与差异化定位。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [竞品分析](../index.html)

[返回竞品分析](index.html)

### 7.2 四个控制面产品深拆

以下四个小节只摘录对 AIHub 有设计价值的机制与边界；标注 B 的行为来自官方文档或厂商自述，未由 AIHub 复现；标注 A 的内容可回到公开源码、固定提交、LICENSE、release 或 npm 元数据复核。所有产品均未在本文中安装实测，涉及运行时行为、性能与安全的结论保持 B/N。

**产品术语。** worktree 是同一仓库的独立 Git 工作树（可并行，但不是安全沙箱）；daemon 是本机常驻进程（继承运行账号权限）；provenance 是来源链（谁以什么身份从哪里发起）；provider 指产品接入的模型或编码智能体实现；CAS 是比较并交换；quarantine 是隔离区（输出先隔离、人工提升）；outbox 与投影见第 4.1 节，DPoP 见第 4.3 节。

## 四产品深拆与子页

- [Orca](./orca/index.html)：本地优先开发环境与远端/移动控制面。
- [T3 Code](./t3code/index.html)：事件溯源式编码智能体控制面。
- [Multica](./multica/index.html)：issue/run 协作工作区。
- [Paperclip](./paperclip/index.html)：公司级 agent 组织与治理控制面。

## 机制、许可与定位

- [机制差异（7.3）](./mechanisms/index.html)：状态与事件真源、身份权限、上下文、协议与人类治理的横向对比。
- [能力矩阵（表 16）](./matrix-1/index.html) — 10 个维度分两页：1–5 维、6–10 维。
- [许可、价格与成熟度（7.4 + 表 17）](./license/index.html)：许可原文、公开价格与版本线索。
- [与 AIHub 的关系（7.5）](./integration/index.html)：集成、采纳与不复制。
- [差异化定位（7.6）](./positioning/index.html)：八个差异化支点。
- [护城河、证据与竞争边界（7.7）](./moat/index.html)。

**口径提示：** 7.2 的四产品均未在 AIHub 安装实测；表 16/17 的证据等级与来源链接随表保留；本页为导读，详细论证按上列子页展开。
