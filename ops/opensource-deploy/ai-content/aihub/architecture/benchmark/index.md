---
title: AIHub 详细：参考架构与产品 · Benchmark
lead: 四档按 DSH 运行时间分级：3m / 10m / 30m / 100m。SOTA 采用 10m/30m × k=3 且先过 3/3 质量门再比耗时；3m 仅冒烟。
description: AIHub Benchmark：四档简介、10m/30m k=3 质量门优先 SOTA 结果、复现命令。
asof: 2026-12-21
---

## 分级

| 档位 | 级别 | 大致内容 | DSH 时间 |
| --- | --- | --- | --- |
| `3m` | L0 | 8 个基础任务×1；仅冒烟测试，不参与排名 | 仅冒烟 |
| `10m` | L1 | 24 个 fast 子集任务×1；快速检查 | 旧单次校准约 9.6 分钟 |
| `30m` | L2 | 64 个 fast 任务×1；标准回归 | 旧单次实测 1685.517s |
| `100m` | L3 | 88 题 = fast 64 + hard 24，×1；长时综合 | 按分量估算 95–99 分钟，未端到端 |

## SOTA 测试结果（10m / 30m × k=3，2026-12-19）

**质量门优先口径：** 只有同一档位 3 次重复全部通过质量门（3/3：每重复全部计划题 pass、quality_score=5.0、无超时/运行/验证异常）的臂，才比较耗时/排名；未通过者只报告通过/质量结果。模型 `modelhub/deepseek-flash`、effort `max`；OpenWorker 经 loopback 代理注入 max。七款 harness（pi/opencode/claude-code/dsh/codex/antigravity/OpenWorker）；每档 k=3 独立重复，每次七臂并行、每臂 4 worker（28 并发）、同 120s 超时、同 verifier/日期。**3m 仅冒烟，不展示排名。**

| 档位/范围 | 3/3 质量门结果 | 有效耗时对比（仅通过臂；3 次均时） |
| --- | --- | --- |
| `10m` | 6 臂通过：pi/opencode/antigravity/claude-code/OpenWorker/dsh（均 24/24 Q5×3）；codex 未通过（2 次 23/24，`algorithm-04` 超时） | pi **57.1s**、opencode 64.5s、antigravity 67.1s、claude-code 70.1s、OpenWorker 95.9s、dsh 181.1s；codex 不参与 |
| `30m` | 仅 claude-code 通过 3/3 64/64 Q5；其余 6 臂至少一次失败：pi 64/63/64、opencode 63/64/64、antigravity 64/63/64、OpenWorker 64/62/61、dsh 64/60/63、codex 64/64/61 | 仅 claude-code **181.5s**；30m 不做跨臂耗时排名 |
| `100m`（hard 24 题部分） | DSH 24 题×k=2：44/48 通过（91.67%），Q4.76 | 1182.022s（8 并发，历史；未按 3/3 质量门口径） |
| `3m`（4 题子集） | OpenWorker B，原生 Agent Teams：4/4（100%），Q5.0 | 合计 626.091s（历史，协议不同） |

**结论。** 质量门优先：10m SOTA 基线 pi（6 臂通过 3/3 质量门）；30m SOTA 基线 claude-code（唯一 3/3 通过，均 181.5s）；其余 30m 臂耗时不可比较、不排名；3m 仅冒烟；`10m`/`100m` 完整档未端到端。详情见 [测评结果](../../results/index.html)。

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
  python3 -B ops/aihub-benchmark/run_sixarm.py --data-dir "$W" --tier 30m     --arms pi,opencode,claude-code,dsh,codex,antigravity,openworker     --workers-per-arm 4 --repeats 1 --run-id fair-30m-r$r
done
# 10m 将 --tier 30m 改为 10m；只复现 10m 基线 pi：--arms pi；30m 基线 claude-code：--arms claude-code；k=3 同样跑 3 次
```

- 结果：`$W/runs/<run-id>/summary.json`（arm makespan、passed、quality_mean、quality_gate_passed）与 `results.jsonl`（逐题）；汇总 3 次的均值/通过数/3/3 质量门。
- 质量门：每重复全部计划题 pass、quality_score=5.0，且无 timeout/run_error/verify_error；`3/3 质量门` = 三个重复均过。
- 环境：`run_sixarm.py` 的 `BIN` 为当前机器安装路径，新环境按实际安装位置调整；七臂中的 OpenWorker 还需本机 `owteams` 与 `modelhub-max-proxy` loopback max 代理（脚本/data 不放在共享只读区）；模型统一 `modelhub/deepseek-flash`、effort=max。DSH 使用 `--profile headless`。
