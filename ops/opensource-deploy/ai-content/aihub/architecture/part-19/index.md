---
title: AIHub 详细：参考架构与产品 · 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一词汇表；标准对齐列
lead: 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一
description: 表 7：核心数据契约 v1（口径：AIHub 设计稿（N，未实现）；2026-12-05；Passport 与 Manifest 合并，身份资源、事件、上下文与 Skill 在同一
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 7（续）**

| 对象或契约 | 最小字段或语义 | 声明、观测与证据 | 约束、刷新与失败处理 | 标准或来源（证据） |
| --- | --- | --- | --- | --- |
| ContextPack | pack_id、task、source_refs（URI、sha256、range、媒体类型、trust）、kept、dropped 及原因、summary 与 status、claims 与 source spans、rehydrate、token 预算与 headroom、truncated 三态、producer 模型与 prompt 版本 | 源引用固定 digest 与长度；摘要记录生成模型、prompt 版本与预算；截断使用 complete、truncated、unknown 三态并带继续句柄 | 摘要永不作唯一事实源；引用不可打开或 digest 不符判失败；权限或脱敏先于摘要；四类压缩分开标记；缓存失效按第 4.6 节统一矩阵（含 effort、schema hash、清单版本、图片与升级）；阈值先建基线 | AIHub 设计（N）；Agent Skills 渐进披露（A，表 6）；不硬编码厂商 token 数字 |
| 压缩类别 | 传输截断、视图压缩、LLM 摘要、长期记忆提取四类分别标记，不互相冒充 | 事件视图压缩保留原事件；LLM 摘要记录 kept、dropped、来源与 lossy；长期记忆有 TTL、权限、删除与来源 | 事件流压缩不等于摘要；checkpoint 不是摘要器；摘要输入需脱敏与注入测试；跨 harness 不迁移状态 | AIHub 设计（N）；ACP compaction 可选摘要（A/B，表 6） |
