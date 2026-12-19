---
title: AIHub 详细：测评结果 · 排名稳定性（3m / 10m / 30m × k=3）
lead: 按测评标准对 3m、10m、30m 三档各独立重复 3 次，七款 harness 同协议对比，检验排名是否稳定可靠。
description: 3m/10m/30m 三档 k=3 排名稳定性：总时间、通过率、质量门与重复间排名相关性。
asof: 2026-12-19
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [返回测评结果](../index.html)

**协议。** 按 [测评标准](../../standards/index.html)：七款 harness（pi / opencode / claude-code / dsh / codex / antigravity / OpenWorker），每档独立重复 k=3；每次 7 臂并行、每臂 4 worker（28 并发），同一模型 `modelhub/deepseek-flash` max、120s 超时、同一 verifier 与当天版本（pi 1.6.0、opencode 2.5.1、claude-code 2.1.330、dsh 0.3.0-rc.4、codex 0.179.0、antigravity 1.6.0、owteams-cli 0.1.0-beta.10；OpenWorker 经 loopback 代理注入 max）。3m=8 题、10m=24 题、30m=64 题；总墙钟范围：3m 83.7–119.8s、10m 195.2–303.9s、30m 653.6–833.4s。

## 总时间与通过（3 次独立重复）

| Harness | 3m 总时间 3 次 | 10m 总时间 3 次 | 30m 总时间 3 次 | 30m 通过 3 次 | 30m 3/3 质量门 |
| --- | --- | --- | --- | --- | --- |
| pi | 82.8 / 16.4 / 16.5 | 54.4 / 51.7 / 65.1 | 141.5 / 148.0 / 182.5 | 64,63,64 | 否 |
| opencode | 89.7 / 22.6 / 24.6 | 65.9 / 66.5 / 61.1 | 184.1 / 175.8 / 202.7 | 63,64,64 | 否 |
| claude-code | 86.4 / 23.5 / 24.5 | 68.4 / 64.8 / 77.0 | 167.2 / 178.3 / 199.1 | 64,64,64 | 是 |
| dsh | 83.8 / 43.7 / 39.4 | 142.1 / 235.7 / 165.4 | 381.9 / 519.0 / 424.6 | 64,60,63 | 否 |
| codex | 118.3 / 113.2 / 82.9 | 301.2 / 271.3 / 193.6 | 713.8 / 652.1 / 832.0 | 64,64,61 | 否 |
| antigravity | 62.5 / 24.0 / 28.0 | 70.0 / 65.7 / 65.4 | 186.1 / 174.2 / 190.8 | 64,63,64 | 否 |
| OpenWorker | 55.7 / 32.0 / 31.7 | 93.3 / 96.5 / 98.0 | 245.4 / 360.1 / 317.7 | 64,62,61 | 否 |

总时间单位秒，按 3 次重复顺序列出（3m/10m 通过：pi、claude-code、antigravity、OpenWorker 均三次全过；opencode 3m 仅第 3 次 7/8；dsh 均全过；codex 3m 7/8 两次、10m 23/24 两次）。

**排名与重复间 Spearman（按总时间升序）：**

- 3m：均名次 pi 1.67、antigravity 3.33、claude-code 3.33、opencode 3.67、OpenWorker 3.67、dsh 5.33、codex 7.00；重复间 Spearman 0.143 / 0.179 / 0.964。
- 10m：均名次 pi 1.33、opencode 2.33、claude-code 3.00、antigravity 3.33、OpenWorker 5.00、dsh 6.00、codex 7.00；Spearman 0.893 / 0.929 / 0.750。
- 30m：均名次 pi 1.00、antigravity 2.67、claude-code 3.00、opencode 3.33、OpenWorker 5.00、dsh 6.00、codex 7.00；Spearman 0.857 / 0.893 / 0.964。

## 判断

- **3m 不可靠**：8 题且首轮整体偏慢（总墙钟 119.754s vs 113.813s vs 83.718s，各臂 CV 14.9%–81.1%）；最好总时间从 OpenWorker 变 pi、pi；Spearman 最低 0.143，只适合冒烟。
- **10m/30m 粗分组较稳定**：三档平均总时间排名相关性 3m–10m 0.679、3m–30m 0.750、10m–30m 0.857；10m/30m 中 OpenWorker 三次均第 5、dsh 第 6、codex 第 7；30m pi 三次均第 1；pi/claude-code/opencode/antigravity 占前 4。
- **精确排名与质量门不可靠**：10m 第 2–4 名交换、最佳从 pi 变 opencode；30m 第 2–4 名交换；30m 只有 claude-code 3/3 次 64/64 Q5，其余臂至少一次失败（pi/opencode/antigravity 191/192、codex 189/192、dsh 187/192、OpenWorker 187/192）；dsh 3 次均未过质量门，OpenWorker 后两次未过。失败主要来自 `log-summary` 隐藏测试与 120s 超时；OpenWorker 超时还出现 `.openworker-coding.lock` 残留完整性失败（adapter 产物，已记录）。
- **结论**：不能根据单次 3m 或精确名次下结论；10m/30m 可作粗分组，精确排名需更多重复（建议 k≥5）、置信区间与失败/超时报告；OpenWorker 总时间稳定中游（10m/30m 第 5），30m 质量门不稳（64/62/61），不能称为可靠的最优选择。

**数据。** 运行 ID：`fair-7harness-{3m,10m,30m}*`（3FS fast root）；汇总 `stability-study-20261219.json`；同协议单次结果见 [测评结果](../index.html)。
