---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 四档按 DSH 运行时间分级：3m / 10m / 30m / 100m。正式 SOTA 采用 300s 安全上限的 10m/30m × k=5 公平重测：Wilson 95% CI 下界≥95% 可靠性门槛，所有 7 臂纳入，只做 challenger 与 SOTA 基线的一对一交付/耗时显著性比较；100m 为已接受的超长例外。
description: AIHub Benchmark：四档简介、k=5 公平重测 SOTA 结果、一对一显著性、超时与复现命令。
asof: 2026-12-21
---

## 分级

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务×1；仅冒烟测试，不参与排名 | 仅冒烟 |
| `10m` | L1 | 24 个 fast 子集任务×1；快速检查 | 旧单次校准约 9.6 分钟 |
| `30m` | L2 | 64 个 fast 任务×1；标准回归 | 旧单次实测 1685.517s |
| `100m` | L3 | 88 题 = fast 64 + hard 24，×1；长时综合 | 按分量估算 95–99 分钟，未端到端 |

## SOTA 测试结果（k=5 正式公平重测，2026-12-22）

**口径：** 详见 [测评标准](../../standards/index.html)。模型 `modelhub/deepseek-flash` max；七款 harness；10m 24 题、30m 64 题 × **k=5**；每臂 4 worker、七臂并行（28 并发）；单题 300s 安全上限；10m/30m 每重复 cap 600s/1800s；同 verifier/日期；**所有 run 超时数 = 0**。**可靠性门槛为正确交付率 Wilson 95% CI 下界≥95%（替代鲁棒性差的 5/5 全通过门）**；所有 7 臂纳入评估，报告正确交付率、质量包容交付对比（失败计 SOTA 胜）与双方通过条件耗时比及显著性。

| 档位 | 5/5 质量门结果 | SOTA 基线与一对一结论 |
| --- | --- | --- |
| `10m` | 7/7 臂可靠性达标（120/120，Wilson 下界≥96.9%） | **SOTA = pi**；对 6 个 challenger 均显著更快（challenger/pi 1.315×–5.402×，95% CI 均排除 1）；无 challenger 显著优于 pi |
| `30m` | 7/7 臂可靠性达标（320 或 316–319/320；Wilson 下界≥96.83%）；claude-code/opencode/antigravity/OpenWorker 有少量非超时失败 | **SOTA = pi**；dsh/pi 2.833× [2.624,3.072]，codex/pi 6.106× [5.809,6.403]（均 p<1e-90）；无 challenger 显著优于 pi |
| `100m`（hard 24 题部分） | DSH 24 题×k=2：44/48 通过（91.67%），Q4.76 | 历史 1182.022s；6000s cap 为已接受的超长测试例外，不参与 10m/30m 排名 |
| `3m`（4 题子集） | OpenWorker B 原生 Agent Teams：4/4（100%），Q5.0 | 历史 626.091s（协议不同，不参与排名） |

- **质量门未过方案也纳入评估**：所有 7 臂均报告正确交付率（Wilson CI）、质量包容交付对比（失败计 SOTA 胜、不伪造耗时）和双方通过条件耗时比；未过 5/5 者不作 SOTA 声明，但不排除。

**结论。** k=5 正式重测：10m/30m 全部 7 臂均达 Wilson 下界≥95% 可靠性门槛；300s 下所有超时为 0；pi 是 10m/30m SOTA 基线，未发现显著优于 pi 的 challenger；30m 少量失败均为非超时功能/可见/隐藏测试，已纳入正确交付率与质量包容交付对比，不排除。旧 5/5 全通过门已由该统计门槛替代；k=3、历史 120s 结果不混算；两层架构/Agent Teams 为独立历史实验。

## 如何复现

代码在 GitLab `mch/ai_hub/ops/aihub-benchmark/`；数据只读共享 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/`（10m/30m/3m 共用，旧 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/` 为兼容符号链接）；`100m` 用 `/hf3fs-jd/shared/aihub/aihub-benchmark-100m-v1/`。**共享区只读，必须先复制到可写目录**：

```bash
cd /home/mch/ai_hub
export MODELHUB_API_KEY=...   # 或写入 ~/.config/modelhub.env
W=$HOME/aihub-work; mkdir -p "$W"
cp -a /hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/{manifest.json,tasks} "$W"/
chmod -R u+w "$W/tasks" "$W/manifest.json"
# SOTA：每档 k=3 独立重复；每臂 4 worker、七臂并行（28 并发）、120s/题
for r in 1 2 3 4 5; do
  python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir "$W" --tier 30m     --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker     --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 --run-id fair300-30m-r$r
done
# 10m：--tier 10m --max-wall-seconds 600；k=5 同样跑 5 次；按 5/5 质量门与一对一 SOTA 配对分析
```

- 结果：`$W/runs/<run-id>/summary.json`（arm makespan、passed、quality_mean、quality_gate_passed）与 `results.jsonl`（逐题）；汇总 3 次的均值/通过数/3/3 质量门。
- 质量门：每重复全部计划题 pass、quality_score=5.0，且无 timeout/run_error/verify_error；`3/3 质量门` = 三个重复均过。
- 环境：`run_sixarm.py` 的 `BIN` 为当前机器安装路径，新环境按实际安装位置调整；七臂中的 OpenWorker 还需本机 `owteams` 与 `modelhub-max-proxy` loopback max 代理（脚本/data 不放在共享只读区）；模型统一 `modelhub/deepseek-flash`、effort=max。DSH 使用 `--profile headless`。
