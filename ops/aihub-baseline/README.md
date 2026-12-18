# AIHub DSH 评测基线（首版）

本目录只放首版 DSH 基线的代码（runner/验收/汇总）与说明；任务模板、prompt、隐藏测试、原始结果与运行产物在 3FS 数据目录 `/hf3fs-jd/data/tmp/aihub-dsh-baseline-20261218/`（默认 `AIHUB_BASELINE_DATA`）。本基线是 AIHub 的 **评测基线（evaluation baseline / reference arm）**：冻结单一 `model × harness × protocol × environment × constraints` 配置，在固定任务集上测量墙钟时间与独立验收质量。它是后续模型、harness 与调度方案对照的参考臂，不是“更快/更好”的结论；成本与合规不作为门控，token/费用只作非门控观测。

## 2026-12-18 首版结果

- DSH：`@deepseek-ai/dsh` **0.3.0-rc.2**，profile `headless`，Node v24.23.0；provider `modelhub`，model `deepseek-flash`，API `openai-responses`，`reasoningEffort=max`。
- 3 个小型 Python 编码任务（bug fix、feature、INI→TOML migration）均退出 0；仓库测试与独立隐藏测试全部通过；质量均为 5/5；总墙钟 **38.672s**（均值 12.891s，中位数 15.137s）。
- 详见 3FS 数据目录中的 `dsh-baseline-report.md`（完整报告与 NDJSON/diff/验收证据）和 `results/dsh-baseline-2026-12-18.json`（摘要）。
- 公开页面：[aihub/architecture/baseline/index.html](../../docs/opensource/aihub/architecture/baseline/index.html)。

## 任务与验收

- `task1-bugfix-intervals`：修复 `merge_intervals`；9 个仓库测试 + 13 个隐藏测试；只允许修改 `intervals.py`。
- `task2-feature-csvstats`：实现 CSV 数值列汇总；4 个仓库测试 + 8 个隐藏测试；保护 `tests/` 与 `data/`。
- `task3-migration-config`：INI→TOML 迁移并更新配置读取与文档；6 个仓库测试 + 5 个隐藏测试。
- 验收脚本同时检查 protected 文件 SHA256 与修改路径；质量分 0–5。

## 复现

需要已安装并可用的 DSH CLI（本机 `/usr/local/bin/dsh`，默认读取 `~/.config/modelhub.env` 的凭据，凭据值不会写入运行证据）与 `git`、`python3`。

```bash
# 输出到临时目录，避免污染仓库（默认会写到本目录 run/）
AIHUB_BASELINE_OUT_ROOT=/tmp/aihub-dsh-baseline-replay bash ops/aihub-baseline/run_all.sh

# 单个任务
AIHUB_BASELINE_OUT_ROOT=/tmp/aihub-dsh-baseline-replay bash ops/aihub-baseline/run_task.sh task1-bugfix-intervals
```

`run_task.sh` 会从数据目录 `tasks/<task>/` 复制全新工作区、git commit 后执行 `dsh --profile headless --json - < prompts/<task>.txt`，再运行 `acceptance.py` 并保存 `run-meta.json`、事件、git diff 与验收结果。默认超时 600s；数据目录默认 `/hf3fs-jd/data/tmp/aihub-dsh-baseline-20261218/`，可用 `AIHUB_BASELINE_DATA` 覆盖。

## 限制

n=3 小型合成任务；单一模型/配置；DSH 包没有嵌入源码 commit；headless 继承宿主机 `danger-full-access` preset；可见测试对 agent 可见，隐藏测试与 protected 校验降低篡改风险；墙钟不含事后验收；未测 GUI、多轮交互、真实 AIHub 控制面集成与成本/合规维度。完整限制见报告 §5。
