# 30m 项目级（Harness 轴）结果独立复核（EVIDENCE_VERIFY）

复核时间：2026-12-23 15:40 +0800（r1–r5 五份 `summary.json` 于 15:35:41 齐备后开始，未在缺 summary 时出结论）
复核范围：只读 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/`（result.json / summary.json / stdout.log / stderr.log / verify）与主日志 `..._full.log`；本文件为唯一写入。
数据规模：5 repeats × 7 arms = **35 runs、2,240 条 task_results**（每 run 64 题 = bank-A 单项目）。

## 1. 独立计算方法

不依赖 `analyze_project.py` 输出与 `comparison.json`，直接读 35 个 `result.json` + 5 个 `summary.json` 重算：`completeness = tasks_passed/64`、`complete = 全题通过 且 非超时 且 rc==0`（runner 现口径）。全量交叉校验结果 **0 差异**：summary↔result 9 字段逐项一致；35×64 任务集合与 bank-A `manifest.json` 顺序完全一致（无缺/重/乱序）；2,240 个 `verify/<task>/` 均含 `repo/`+`baseline.json`；非超时 run 全部 `wall_s ≤ 1800`；`started_at/ended_at` 差值与 `wall_s` 误差 ≤1s；`run_error` 0；verify exception 0。`analyze_project.py --root <dir> --tiers 30m --no-write`（15:36 运行）与本文逐项一致（complete/completeness/均值/明细/timeout/to_full/失败明细）。

## 2. 每臂整体交付耗时与完整性（cap 1800s，k=5）

| arm | 整体耗时均值(s) | r1–r5 明细 (s) | 完整/5 | completeness 均值(min–max) | 超时 | 失败任务 |
|---|---:|---|---:|---|---:|---|
| opencode | **518.02** | 430.759 / 425.326 / 540.453 / 504.799 / 688.774 | 3/5 | 0.9906 (0.9688–1.0) | 0 | r4 cli-tool-08、log-summary；r5 feature-04 |
| pi | 850.58 | 652.710 / 879.913 / 792.431 / 633.991 / 1293.864 | 4/5 | 0.9969 (0.9844–1.0) | 0 | r4 log-summary |
| antigravity | 916.43 | 841.915 / 787.638 / 727.061 / 1106.751ᴿ / 1118.805ᴿ | 4/5 | 0.9969 (0.9844–1.0) | 0 | r2 bugfix-03 |
| claude-code | 940.63 | 648.980 / 739.440 / 908.057 / 1368.394 / 1038.277 | 4/5 | 0.9969 (0.9844–1.0) | 0 | r3 log-summary |
| codex | 1021.65 | 638.762 / 816.741 / 1191.778 / 1330.307 / 1130.661 | 4/5 | 0.9969 (0.9844–1.0) | 0 | r4 log-summary |
| dsh | 1446.75* | 1073.392 / 1262.422 / 1679.650 / 1800.081* / 1418.189 | 3/5 | 0.9969 (0.9844–1.0) | 1 | r2 log-summary |
| openworker | 6.58（**INFRA**） | 7.347 / 6.398 / 6.197 / 6.553 / 6.398 | 0/5 | 0.0000 | 0 | 5×64 全失败（基础设施/proxy，非能力） |

- `*` = cap 右删失（dsh r4：`timed_out=true`、`rc=-9`、`wall=1800.081`、`completeness=1.0`，属 deadline-full-timeout，不计 strict complete，也不得当作实际完成耗时）。
- `ᴿ` = 复核期间被重跑替换的样本（antigravity r4/r5，见 §4），非原始首轮 run。
- 合计：strict complete **22/35**；任务级通过 1,912/2,240 = 85.36%（排除 openworker 为 1,912/1,920 = 99.58%）；working 臂真实任务失败 **8 条**（6 臂 25 run）＋ openworker 320 条全失败（INFRA）。
- 失败断言明细（其余通过题 Q5.0）：`log-summary` 5 次全为 hidden `test_message_spacing_preserved`（`'disk  full  '` vs `'disk  full'`，与 3m/10m 已记题面歧义项同源）；`bugfix-03` `test_invalid_from_roman` `KeyError: ' '`（同 10m codex r2 缺陷）；`feature-04` 表格分隔线宽度（`-` vs `--`）；`cli-tool-08` `test_to_base_36_lowercase` `IndexError`。quality 均值：pi/cc/dsh/codex 4.999、antigravity 4.998、opencode 4.996、openworker 0.777（原始 fixture 基线，非能力信号）。

## 3. 429 / hidden_tests 泄漏 / 异常扫描

- **429 / rate-limit**：对 70 个日志（35 run × stdout/stderr）扫描 `429|too many requests|rate limit|resource_exhausted|overloaded|quota_exceeded` → **0 真实命中**；`429` 命中全部是 claude-code `thinking_tokens:429` 与 opencode token 计数字段。
- **hidden_tests 泄漏**：从 bank-A 64 个 hidden 测试文件提取 522 个 hidden 测试函数名，剔除可见测试同名后剩 **496 个 hidden-only 标识符**，词边界正则扫全部日志 → **0 命中**；数据根路径 `aihub-30m-banks`、`manifest.json`、`hidden_tests` 均 0 命中。`hidden` 字样仅出现在模型自述思考中（如"hidden tests may be present"），属推测非读取。
- **异常**：`run_error` 全为 null；stderr 仅 claude-code `[claude-code:unrecognized_model] deepseek-flash`（无害提示）、codex `Reading prompt from stdin...` + apply_patch 读不存在路径（模型自身错路径）、openworker 固定 101 字节 rc=1 报错；`401/403` 命中均为 token 计数/UUID 数字误匹配。结论：**无 429 限流、无 hidden 泄漏、无鉴权/服务端错误**。

## 4. openworker rc=1：原因确认与是否应重跑

- 5/5 repeats：`wall 6.197–7.347s`、`rc=1`、`tasks_passed=0/64`、stderr 一致 `owteams-cli failed: Harness rejected the request; inspect its configuration or durable session state`，未产生任何改动。
- **独立确认（15:33 只读探针，无凭证）**：本地 proxy `127.0.0.1:18199`（pid 2816194）`/v1/models` 列 83 个模型，仅含裸名 `deepseek-flash`、无 `modelhub/*`；直接 `POST /v1/responses`：`model="modelhub/deepseek-flash"` → **HTTP 404，`code=model_not_found`**（gateway: `model is not available … model_id="modelhub/deepseek-flash"`，access_group=high-flyer）；`model="deepseek-flash"` → 200。owteams shim 传入的正是 `modelhub/deepseek-flash`（config.json 与 `--model` 参数）。
- 该 `config.json` 与 3m/10m 项目级 run（openworker 5/5、66.01s/328.72s）**字节一致** → 差异来自 proxy 侧模型名可用性，属**基础设施/配置（模型 ID 映射）失败**，不是 harness 能力失败。
- **是否重跑**：当前 5 次须如实记 `INFRA / proxy model_not_found`，不得计入能力排名或写成 0/5 能力结论；**应重跑，但仅在修正模型 ID（`modelhub/deepseek-flash` → `deepseek-flash`）后整档 5 repeats 统一重跑**，保留首轮失败记录（不覆盖、不静默替换、不挑 repeat）。

## 5. 与现有 results / report / benchmark / domain 数字对比

- **results/index.md、ops/aihub-project/report.md**：都只有 3m/10m 表（report §5 明写"30m 项目级重跑待做"），**尚无 30m 行**；本文 30m 为新数据，不得与 3m/10m 混算。两处 3m/10m 数字不受本次影响。
- **模型命名口径不一致**：report.md / results 页写"模型 `modelhub/deepseek-flash`"，而 `run_sixarm.py` 实际 wire model id 为 `deepseek-flash`（opencode 另加 provider 前缀）。该不一致正是 openworker 故障根因，建议统一为"ModelHub `deepseek-flash`"。
- **comparison.json（仓库，12:15 生成）**：仅 3m/10m，**无 30m**；`analyze_project.py` 已注册 30m，需所有者重新生成（本次未写）。
- **benchmark-30min/index.md**：历史页（旧逐题 DSH 63/64、makespan 1685.517s）；新 30m 项目级 dsh（Harness 轴）3/5 complete、均值 1446.75s*（含 1 次 cap 右删失），不可与旧 1685.517s 并列比较。
- **benchmarks/index.md**：标准/SOTA 页，不含本次数据，无冲突。
- **standards/full-tests/domains**：101,318/31 条独立复算一致（7 域求和=101,318 ✓；Top5 82,875=81.80% ✓；等权 Top3 23/31=74.19% ✓）。两处舍入差异：软件工程 42,762/101,318=**42.21%**（页写 42.20%，为凑总和 100.00 的下调）；Top3 加权 93,261/101,318=**92.05%**（页写 92.04%）。不影响结论。
- **口径适用性**：results/report 的"7 臂 k=5 未排除任何臂"只适用 3m/10m；30m 现状是 openworker 5/5 INFRA 失败 + antigravity r4/r5 为重跑替换，必须显式标注。

## 6. 差异与证据完整性风险

1. **运行期间改动 runner 参数**：`ops/aihub-benchmark/run_sixarm.py`（git diff）把 antigravity `--print-timeout` 由 `880s` 改为 `1810s`。原 r4/r5 antigravity 恰以 882.871s / 882.833s 结束且 `complete=false`（刚过 880s），即被 agy 自身 print-timeout 截断；r1–r3（727–842s）低于 880s 未受影响，但 r4/r5 与 r1–r3 的 harness 参数已不一致。
2. **antigravity r4/r5 被重跑替换、原结果不可审计**：主日志 `PROJECT_ARM_DONE` 记 r4 882.871/`completeness=1.0`、r5 882.833/`0.9844`，现 `result.json` 为 1106.751 / 1118.805（均 rc=0、64/64）。r5 原 `result.json` 在 summary 生成前被重跑脚本的 `build_bundle`（rmtree）删除，故 `/tmp/r5_summary_old.json` 仅 6 臂、原 r5 的 rc/失败题不可恢复；`r5/summary.json` 于 15:35:41 由外部 gate 脚本重写（原 15:20:28 版被移走删除）。主日志与 result.json 的 **2 处不一致** 即此二例（35 行中仅此 2 行）。正式报告须写明"重跑替换、原文缺失"。
3. **dsh r4 为唯一超时且 completeness=1.0**：须按 deadline-full-timeout 单列；dsh 均值 1446.75 含 cap 右删失（标 `*`），不能解读为真实完成耗时。
4. **antigravity 混合参数**：均值/中位数混入 880s 与 1810s 两种配置；若要求同口径，建议整档（至少 antigravity 全 5 次）统一重跑。
5. **log-summary 歧义复发**：5 次失败均为同一 hidden `test_message_spacing_preserved`，与 3m/10m 已记题面歧义项同源；严格计入 completeness，勿静默改题。
6. **r4 集中异常**：r4 同时出现 pi/opencode/codex 的 log-summary 失败、opencode cli-tool-08 失败与 dsh timeout，提示 repeat 间存在环境/服务波动；但日志无 429/限流证据，未据此排除任何样本。

## 7. 一句话结论

独立复核确认：30m（5 repeats×7 臂=35 runs、2,240 次校验）strict complete 22/35，唯一超时为 dsh r4（cap 右删失、内容 1.0）；均值 opencode 518.02 / pi 850.58 / antigravity 916.43 / claude-code 940.63 / codex 1021.65 / dsh 1446.75* / openworker 6.58(INFRA) s；openworker 5 次 rc=1 已独立确认为本地 proxy 404 `model_not_found`（`modelhub/deepseek-flash`→`deepseek-flash`），属基础设施失败，当前不得计入能力排名，修复后应整档重跑并留档；日志无 429、无 hidden_tests 泄漏；与现有 results/report/benchmark/domain 的差异是 30m 尚无 30m 表与 comparison.json 条目、模型命名口径不一致，以及 antigravity r4/r5 被重跑替换且原 r5 result.json 已丢失（审计缺口）与舍入差异（42.20%→42.21%、92.04%→92.05%）。
