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
| SubtaskContract 与 TaskGraph | task_id/run_id/parent、目标与验收语句、validator_id/version/digest 与测试 artifact、输入 artifact（URI/sha256/range/媒体类型）、输出 schema、依赖与 transfer、可并行边界、风险/审批类型、允许端点集合、token/成本/时长/重试上限、ContextPack 策略、失败/取消/完成定义 | 契约与图由 planner 生成并签名版本；缺任一验收字段拒绝入 DAG；集成任务显式节点 | 版本化编辑与图 hash；validator 变更触发复验；不允许模型自评通过；重试/超时不改变契约语义 | AIHub 设计（N）；工具与权限语义见表 6、7 |
| ScheduleDecision 与 PlanEvidence | plan_id/graph_hash、policy/estimator 版本、输入画像 hash、候选硬过滤结果、估计分布/置信区间、x(i,e) 与计划时间/关键路径、lease/fencing/budget reservation/approval_refs、实际端点/模型/harness/协议版本、分段实际耗时（排队/冷启动/交接/执行/验证/审批/集成）、重试与部分结果、验证结果、makespan、对照基线与成本、签名与不可变证据引用 | 决策键可与 RunEvent 与证据链 join；重调度写新版本不覆写旧计划 | 预算按 reservation 上限；旧 lease token 必败；审计不采样；证据字段缺失阻止发布 | AIHub 设计（N）；见第 4.8 节与表 10 至表 12 |
