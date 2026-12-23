---
title: AIHub
lead: 独立第三方 model×harness 任务完成评测与路由控制面：以 harness of harnesses 封装优秀 harness，在给定任务与约束下找出最快、最好完成任务的组合，并用可复现证据持续验证。
description: AIHub 总览：产品定位、技术方案、竞品分析、测评标准（五档+30m 正交）、测评结果（model×harness 正交）、发展规划与数据共享。
asof: 2026-12-23
---

**一句话定位。** AIHub 位于模型供应商与 harness 之上，提供独立、可迁移、可验证的评测与路由控制面；不训练模型，不绑定单一模型或 harness。AI 费用相对于交付成果价值可忽略，合规不是本方案的约束；核心是给定任务与真实约束下最快、最好完成任务。

**六个部分与数据共享。**

- [产品定位](./positioning/index.html)：我们是谁、解决什么问题、不做什么、当前阶段与边界。
- [技术方案](./technical/index.html)：harness-of-harnesses 两层架构、adapter 契约、调度/隔离/独立验收、预算与 MVP 实测差距。
- [竞品分析](./competitive/index.html)：按知名度与效果排序的 Top 10 竞品与简要分析，其余竞品折叠展开。
- [测评标准](./standards/index.html)：**五档** `3m / 10m / 30m / 100m / full`；正式主档 30m（bank-A 64 题=单项目，约 30 分钟题量）按正交 model×harness 测评（固定 `deepseek-flash` 测评 harness，固定 `dsh` 测评模型）；项目级整体交付耗时+完整性、k=5、cap 1800s；历史 harness.html / model-compare.html 已整合为参考页，不混算。
- [测评结果](./results/index.html)：**model×harness 正交矩阵**；Harness 轴（固定 deepseek-flash、统一 30m 64 题项目级）7 臂整体交付耗时/完整性（openworker 长 prompt 修复后 415.16s/2/5；opencode 518.02s/3/5；pi 850.58s/4/5 等）；Model 轴（固定 dsh、统一 30m）待重跑；3m/10m 小档诊断；旧逐题 30m/5-bank 仅历史。
- [Harness 轴测评](./evaluation/harness/index.html) · [Model 轴测评](./evaluation/model-compare/index.html) · [Soft Skills 实验](./evaluation/soft-skills/index.html)：整合历史 harness.html v035 与 model-compare.html v006；与统一 30m 正式协议明确区分。
- [发展规划](./roadmap/index.html)：harness-of-harnesses 分阶段工作计划、验收标准、风险与边界。
- [数据共享](./data-sharing/index.html)：项目共享数据在 3FS `/hf3fs-jd/shared/aihub/`，所有用户可读不可写；目录、获取/校验、权限与更新流程。
