---
title: AIHub 详细：Model 轴测评
lead: 正交测评的 Model 轴：固定 harness（dsh）与统一 30m 题库，与 Harness 轴（固定 deepseek-flash）正交；历史 model-compare v006（固定 dsh 0.3.0-rc.4、24 题×k=1）作为参考归档，不混算。
description: AIHub Model 轴测评：正交模型×harness 矩阵；固定 harness dsh、统一 30m 64 题项目级待重跑；历史 v006 90 模型参考。
asof: 2026-12-23
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [测评标准](../../standards/index.html) · [测评结果](../../results/index.html) · [Harness 轴](../harness/index.html) · [历史完整页](legacy/model-compare.html) · [旧入口](https://docs.miaochunhui.cn/projects/opensource/model-compare.html)

## 1. 统一 Model 轴测评（正交矩阵）

- **正交设计**：模型轴固定 harness = `dsh`（统一版本/配置），仅改变模型；harness 轴固定模型 = `deepseek-flash`，仅改变 harness；两轴使用**同一 30m 题库/标准**（64 题完整项目、k=5、项目级 cap 1800s、整体交付耗时+完整性、独立 verifier）。
- **当前状态**：Harness 轴（固定 deepseek-flash）已完成/见 [结果页](../../results/index.html)；Model 轴（固定 dsh）的 30m 项目级统一重跑待做；历史 model-compare v006 的 24 题×k=1 结果不作为新矩阵正式结论。
- **矩阵呈现**：results 页以 model×harness 矩阵展示；只有完成统一 30m 协议的组合进入同一比较，旧协议只作历史参考。

## 2. 历史参考：ModelHub 新模型对比 v006

> 完整归档：[model-compare.html](legacy/model-compare.html) · [旧入口](https://docs.miaochunhui.cn/projects/opensource/model-compare.html)（v006 · 90 模型面 · 31 新 ID · 固定 dsh 0.3.0-rc.4 · 24 题×k=1 · effort=high · 360 job；与 AIHub 30m 项目级协议不同，**不能混算**）。

- 模型面：ModelHub `/v1/models` 返回 90 个模型 ID，近 2 个月新 ID 31 个；15 个可正式测试 + 5 冒烟超时 + 9 不可用 + 2 受限。
- 正式测试（15 个可测新模型×24 题×k=1）：点估计有效完成数较多 `V4-Flash` 24/24、timeout 0、成功任务平均耗时 548.5s；`GPT-6.3-Astra` 23/24、timeout 0、惩罚墙钟 475.7s。k=1 仅单次筛查，不能推断重复稳定性/通用排名。
- 专题复核（k=3，GPT-6.2-Sol vs Flash，144 job）：Sol 惩罚墙钟 352.9s vs Flash 570.0s（平均差 -217.1s，95% CI -339.1~-104.1，置换 p=0.00117），但 Flash 有效率 97.2% 高于 Sol 90.3%（差异不显著）。
- 历史结论：仅限该页协议（固定 dsh、24 题、k=1/k=3、effort=high）；不作为 AIHub 新统一 30m Model 轴正式结果。
