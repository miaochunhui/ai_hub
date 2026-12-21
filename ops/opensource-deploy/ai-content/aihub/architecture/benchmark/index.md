---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 四档按 DSH 运行时间分级：3m / 10m / 30m / 100m。SOTA 采用 300s 安全上限的 10m/30m × k=3 公平重测：正确性/3/3 质量门优先，只在通过臂间按配对耗时排名；3m 仅冒烟。
description: AIHub Benchmark：四档简介、300s 公平重测 SOTA 结果、质量门优先与复现命令。
asof: 2026-12-21
---

## 分级

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务×1；仅冒烟测试，不参与排名 | 仅冒烟 |
| `10m` | L1 | 24 个 fast 子集任务×1；快速检查 | 旧单次校准约 9.6 分钟 |
| `30m` | L2 | 64 个 fast 任务×1；标准回归 | 旧单次实测 1685.517s |
| `100m` | L3 | 88 题 = fast 64 + hard 24，×1；长时综合 | 按分量估算 95–99 分钟，未端到端 |

## SOTA 测试结果（公平重测，2026-12-22）

**口径：** 详见 [测评标准](../../standards/index.html)。模型 `modelhub/deepseek-flash` max；七款 harness（pi/opencode/claude-code/dsh/codex/antigravity/OpenWorker）；10m 24 题、30m 64 题，k=3 独立重复；每臂 4 worker、七臂并行（28 并发）；单题 **300s 安全上限**，10m/30m 每重复全局 cap 600s/1800s；同 verifier/日期。**3/3 质量门**为硬门槛：每次重复全部题 pass/Q5、无超时/异常；未通过者只报告质量、不参与速度排名；通过者在同任务上按配对耗时/mean rank 比较。**3m 仅冒烟，不展示排名。**

| 档位 | 3/3 质量门结果 | 有效相对排名（仅通过臂；mean rank / 配对耗时） |
| --- | --- | --- |
| `10m` | 7/7 臂通过（均 3 次 24/24 Q5，0 超时） | pi（1.403）> claude-code（2.722）> opencode（2.806）> antigravity（3.389）> OpenWorker（5.139）> dsh（5.722）> codex（6.819）；**10m SOTA 基线 pi**；其余臂相对 pi 耗时 1.30–5.51× |
| `30m` | pi、dsh、codex 通过 3/3（均 64/64×3 Q5，0 超时）；claude-code/opencode/antigravity/OpenWorker 非超时失败未过 | pi（1.500）> dsh（5.630）> codex（6.896）；**30m SOTA 基线 pi**；pi 对 dsh/codex 胜率 64/64，dsh/codex 相对 pi 耗时 2.715×/6.094× |
| `100m`（hard 24 题部分） | DSH 24 题×k=2：44/48 通过（91.67%），Q4.76 | 历史 1182.022s（8 并发；不参与本次 300s 排名） |
| `3m`（4 题子集） | OpenWorker B 原生 Agent Teams：4/4（100%），Q5.0 | 历史 626.091s（协议不同，不参与排名） |

**结论。** 300s 安全上限下 6 个 run 超时数均为 0；10m 全部 7 臂通过 3/3，pi 最快；30m 仅 pi/dsh/codex 通过 3/3，pi 最快；未通过臂的失败均为非超时功能/可见/隐藏测试失败，不参与速度排名。历史 120s 结果（30m 有 12 超时、仅 claude-code 3/3）保留但不混算；两层架构/Agent Teams 见各自页面，不参与本次排名。

## 如何复现

代码在 GitLab `mch/ai_hub/ops/aihub-benchmark/`；数据只读共享 `/hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/`（10m/30m/3m 共用，旧 `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/` 为兼容符号链接）；`100m` 用 `/hf3fs-jd/shared/aihub/aihub-benchmark-100m-v1/`。**共享区只读，必须先复制到可写目录**：

```bash
cd /home/mch/ai_hub
export MODELHUB_API_KEY=...   # 或写入 ~/.config/modelhub.env
W=$HOME/aihub-work; mkdir -p "$W"
cp -a /hf3fs-jd/shared/aihub/aihub-benchmark-30min-v1/{manifest.json,tasks} "$W"/
chmod -R u+w "$W/tasks" "$W/manifest.json"
# SOTA：每档 k=3 独立重复；每臂 4 worker、七臂并行（28 并发）、120s/题
for r in 1 2 3; do
  python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir "$W" --tier 30m     --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker     --workers-per-arm 4 --repeats 1 --episode-timeout 300 --max-wall-seconds 1800 --run-id fair300-30m-r$r
done
# 10m：--tier 10m --max-wall-seconds 600；k=3 同样跑 3 次；结果按 3/3 质量门与配对耗时分析
```

- 结果：`$W/runs/<run-id>/summary.json`（arm makespan、passed、quality_mean、quality_gate_passed）与 `results.jsonl`（逐题）；汇总 3 次的均值/通过数/3/3 质量门。
- 质量门：每重复全部计划题 pass、quality_score=5.0，且无 timeout/run_error/verify_error；`3/3 质量门` = 三个重复均过。
- 环境：`run_sixarm.py` 的 `BIN` 为当前机器安装路径，新环境按实际安装位置调整；七臂中的 OpenWorker 还需本机 `owteams` 与 `modelhub-max-proxy` loopback max 代理（脚本/data 不放在共享只读区）；模型统一 `modelhub/deepseek-flash`、effort=max。DSH 使用 `--profile headless`。
