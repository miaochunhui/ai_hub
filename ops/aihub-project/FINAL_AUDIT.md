# AIHub 项目级整档交付最终独立审计（FINAL_AUDIT）

审计时间：2026-12-23 11:45–11:52 +0800（10m r5 `summary.json` 于 11:23:32 出现后，在 10m 5/5 summary、results/benchmark/standards/data-sharing 页面与 `ops/aihub-project/report.md` 全部就绪后执行）
审计方式：只读数据、页面、报告与代码；本文件 `ops/aihub-project/FINAL_AUDIT.md` 为唯一写入。未修改 runner/页面/报告/数据集，未启动其他 agent，未读取密钥或宿主 auth 配置。
数据根：`/hf3fs-jd/data/tmp/aihub-project-20261223/`（共享副本 `/hf3fs-jd/shared/aihub/aihub-project-20261223/`）
被审计产物：
- 数据：`{3m,10m}/r{1..5}/summary.json`（10 个）与 `r*/<arm>/result.json`（70 个，1,120 个 task_results / verifier 目录）
- 报告/复核：`ops/aihub-project/report.md`、`RUNNER_REVIEW.md`、`EVIDENCE_VERIFY.md`、`analyze_project.py`、`comparison.json`
- 页面：`results`、`architecture/benchmark`、`standards`、`data-sharing`（Markdown 源与 `docs/opensource/` 生成 HTML）
- 生成器/共享数据：`ops/opensource-deploy/gen_ai_pages.py`、`/hf3fs-jd/shared/aihub/`（README/MANIFEST/SHA256SUMS、共享数据目录）

---

## 0. 总体结论

1. **3m/10m 数值正确且与报告/页面一致**：独立从 70 个 `result.json` 重算，`report.md` 全部数字逐项吻合；`results`、`benchmark` 页表格在所述舍入精度内全部吻合；共享 `comparison.json` 聚合值与原始数据 0 差异。
2. **未把旧逐题结果当作新正式结论**：`results`、`benchmark` 的 3m/10m 正式表全部来自项目级 2026-12-23 数据；旧 30m 五题库逐题结果只在明确标注“历史/旧协议/待项目级重跑”的段落出现；`standards` 已切到项目级口径并把旧逐题协议列为历史。未发现旧逐题数字混入新正式表或新结论。
3. **项目级核心口径基本成立**：每（档位×repeat×arm）一个项目工作区/HOME/进程组、一次交付进程、无逐题沙箱/cgroup/逐题交付 timeout；仅档位级 cap（3m 180s、10m 600s）；超时杀进程组（rc=-9）；交付后独立 verifier 对快照副本逐题校验；严格 complete 才进入 makespan，cap 截断时刻未混入严格 makespan。
4. **检查命令最终通过**：`gen_ai_pages.py --selftest` PASS（15 checks）；`--check` PASS（pages=134 stale=0）；A4 打印检查 132 个 AIHub 页面全部 ≤2 A4（41 页 1 页、91 页 2 页、0 超标）。
5. **仍存在必须记录的问题/矛盾**（详见 §6）：
   - **P0/P1：`10m/r2/antigravity` 以 `returncode=-7`（SIGBUS）退出却被计为 `complete=true`/5/5**，与标准页“complete 要求无基础设施异常、OOM/基础设施异常按失败/异常重跑”冲突；`results` 页完全未披露，`benchmark`/`report` 披露但仍计入 complete。
   - **P1：`ops/aihub-project/comparison.json` 是 10:46 的滞后快照**（10m 仅 r1、`in_progress/preliminary=true`），与完整 5-repeat 数据、报告和页面不一致；共享目录另有一份 schema 不同的 `comparison.json`（数值正确但不等于 `analyze_project.py` 输出）。
   - **P1：页面/标准对隔离与配额存在实现层过度声明**（同镜像、同资源配额/CPU/内存/磁盘/网络策略、不同 harness/repeat 不共享状态），但 runner 实际只有工作区/HOME/进程组，同 uid、无容器/cgroup/网络隔离；隐藏测试仍在同机可读数据根。
   - **P1：3m `log-summary` 两次失败源于 hidden 断言未文档化**（要求 message rstrip 尾部空白、保留内部空格），直接影响 pi r1 与 antigravity r4 的 completeness=0.875；报告/页面只写“hidden tests failed”，未披露规范歧义（仅 `RUNNER_REVIEW.md`/`EVIDENCE_VERIFY.md` 记录）。
   - **P2：`results` 页证据路径写成 `/tmp/analyze_project.py`（应为 `ops/aihub-project/analyze_project.py`）**；标准页 30m 行仍标“正式多题库项目档”，与结果/benchmark 页“30m 项目级重跑待做”不一致；另有若干次要措辞/披露缺口。

---

## 1. 独立重算结果（不依赖 comparison/report）

重算口径（与 `run_project.py` 一致）：
- `tasks_passed = sum(task_results.passed)`；`completeness = round(tasks_passed/tasks_planned, 4)`
- `complete(strict) = tasks_passed==tasks_planned AND NOT timed_out AND NOT run_error`
- 严格 makespan 仅取 `complete=true` 的 `wall_s`；`timed_out=true` 且 `completeness=1.0` 单列为“cap 超时但快照完整”，不计 complete、不进严格 makespan。

### 1.1 3m（8 题/项目，cap 180s，k=5，7 臂 = 35 run / 280 校验）

| arm | complete/5 | completeness 均值(min–max) | 严格完整 makespan min/med/max (s) | 超时（comp=1.0） | 失败任务 |
|---|---:|---|---:|---:|---|
| pi | 4/5 | 0.9750 (0.875–1.0) | 36.224 / 44.269 / 71.528 | 0 | r1 `log-summary` Q4.67 |
| opencode | 5/5 | 1.0000 (1.0–1.0) | 28.210 / 33.270 / 40.387 | 0 | 无 |
| claude-code | 5/5 | 1.0000 (1.0–1.0) | 28.212 / 40.449 / 72.644 | 0 | 无 |
| dsh | 1/5 | 1.0000 (1.0–1.0) | 140.682 / 140.682 / 140.682（仅 r4） | 4 (4) | 无 |
| codex | 3/5 | 1.0000 (1.0–1.0) | 164.061 / 175.244 / 178.298 | 2 (2) | 无 |
| antigravity | 4/5 | 0.9750 (0.875–1.0) | 82.559 / 98.521 / 103.795 | 0 | r4 `log-summary` Q4.67 |
| openworker | 5/5 | 1.0000 (1.0–1.0) | 55.662 / 65.608 / 78.346 | 0 | 无 |

- 3m 合计：**27/35 严格 complete**；6 次超时（全部 comp=1.0、complete=false）：dsh r1/r2/r3/r5（wall 180.043–180.047s，rc=-9）、codex r3/r4（180.046–180.048s，rc=-9）；2 次内容不完整（pi r1、antigravity r4）；0 `run_error`。
- 每 repeat 实际起止（7 臂并行、repeat 串行）：r1 10:18:34–10:21:35、r2 10:21:40–10:24:41、r3 10:24:46–10:27:47、r4 10:27:52–10:30:53、r5 10:30:58–10:33:59；与报告“3m 运行 10:18:34–10:33:59”一致。

### 1.2 10m（24 题/项目，cap 600s，k=5，7 臂 = 35 run / 840 校验）

| arm | complete/5 | completeness 均值(min–max) | 严格完整 makespan min/med/max (s) | 超时（comp=1.0） | 失败任务 |
|---|---:|---|---:|---:|---|
| pi | 5/5 | 1.0000 (1.0–1.0) | 141.491 / 253.741 / 282.130 | 0 | 无 |
| opencode | 5/5 | 1.0000 (1.0–1.0) | 129.372 / 157.413 / 232.898 | 0 | 无 |
| claude-code | 5/5 | 1.0000 (1.0–1.0) | 259.974 / 333.043 / 432.610 | 0 | 无 |
| dsh | 1/5 | 1.0000 (1.0–1.0) | 489.349 / 489.349 / 489.349（仅 r3） | 4 (4) | 无 |
| codex | 4/5 | 0.9917 (0.9583–1.0) | 370.293 / 396.361 / 397.455 | 0 | r2 `bugfix-03` Q4.4 |
| antigravity | 5/5* | 1.0000 (1.0–1.0) | 262.526 / 343.083 / 407.664 | 0 | 无（*r2 rc=-7，见 §6-1） |
| openworker | 5/5 | 1.0000 (1.0–1.0) | 172.136 / 322.591 / 513.437 | 0 | 无 |

- 10m 合计：**30/35 记为 complete**（其中 1 个为 SIGBUS 异常：antigravity r2 rc=-7；按 rc=0 干净口径为 29/35）；4 次超时（全部 comp=1.0、complete=false）：dsh r1/r2/r4/r5（wall 600.076–600.080s，rc=-9）；1 次内容不完整（codex r2）；0 `run_error`。
- 每 repeat 实际起止：r1 10:34:07–10:44:08、r2 10:44:23–10:54:24、r3 10:54:39–11:02:49、r4 11:03:04–11:13:05、r5 11:13:20–11:23:21；与报告“10m 运行 10:34:07–11:23:21”一致。
- 10m r2 `codex` 失败为 `bugfix-03`：hidden `test_invalid_from_roman` 中 `from_roman("M D")` 触发 `KeyError: ' '`；prompt/README 明确要求 unknown characters 抛 `ValueError`，属真实实现缺陷，不是规范歧义。

### 1.3 与报告/页面/聚合文件的逐项对照

| 对象 | 对照结果 |
|---|---|
| `ops/aihub-project/report.md`（11:24） | 3m/10m 两表、失败明细、超时墙钟范围、时间窗口、0 verify 异常/0 run_error **全部与独立重算一致**（codex 10m completeness 均值报告用 4 位 0.9917，与原始值 0.99166… 一致） |
| `results` 页（md 11:34 / HTML 11:45） | 两表数字在所述舍入（makespan 1 位小数、completeness 3 位）内**全部一致**；27+6+2=35、30+4+1=35 计数正确；30m/100m/full 历史定位正确 |
| `architecture/benchmark` 页（md 11:35 / HTML 11:45） | 3m/10m 表格精确到 3 位小数**全部一致**；超时/失败/边界（含 antigravity r2 rc=-7）披露与数据一致；30m 明标“历史/旧协议，待项目级重跑”；100m/full 分桶口径正确 |
| `standards` 页（md 10:46 / HTML 11:45） | 项目级定义、cap 180/600、不拆逐题沙箱/cgroup/逐题 timeout、独立 verifier、只对完整交付比速度、旧逐题历史定位均写入；但存在 §6-2/§6-6 的过度声明与 30m 状态不一致 |
| `data-sharing` 页（md 11:43 / HTML 11:45） | 已列出共享 `aihub-project-20261223/`；旧 multibank/fair300 已标“旧逐题/逐题历史证据”；共享目录实际存在且 89 条 SHA256SUMS 校验全部 OK |
| 共享 `comparison.json`（11:27） | 与独立重算 **0 差异**（complete_count、completeness_mean、wall_complete 中位/min/max、timeouts、tasks_passed_total、ranking、task_failures 全部核对） |
| 本地 `ops/aihub-project/comparison.json`（10:46） | **滞后**：10m 仅 r1，`status=in_progress`、`preliminary=true`、pending=[2,3,4,5]，与完整数据/报告/页面矛盾（见 §6-3） |

---

## 2. 原始数据一致性与完整性检查

- **规模**：70 个 `result.json` + 10 个 `summary.json`；3m 35 run / 280 task 校验，10m 35 run / 840 task 校验，合计 **1,120** task_results。
- **结构一致性 0 问题**：逐 run 校验 `tier/repeat/arm` 路径字段、`tasks_planned`（8/24）、`global_cap_s`（180/600）、task_id 集合（与 `run_project.py TIERS` 完全一致、无重复/缺失）、`tasks_passed==sum(passed)`、`completeness==round(passed/planned,4)`、`complete` 布尔重算、`quality_mean` 可复算；10 个 `summary.json` 与 70 个 `result.json` 的 9 个摘要字段逐项一致。
- **cap 与超时**：所有非超时 run 的 `wall_s <= cap`；所有超时 run `returncode=-9` 且 `wall_s = cap + 0.043–0.080s`；严格完整交付 makespan 最大值 3m=178.298s < 180s、10m=513.437s < 600s，未把 cap 时刻混入严格 makespan。
- **verifier 产物**：1,120 个 `verify/<task_id>/` 全部存在且含 `repo/`、`baseline.json`、`visible.stderr.log`、`hidden.stderr.log`；0 `verify exception`、0 `run_error`。
- **任务数据来源**：`/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/manifest.json` 与共享 `aihub-benchmark-30min-v1/manifest.json` 的 tasks 定义完全相等；`diff -rq` 两处 `tasks/` 无差异。3m/10m 任务来源一致、可复现。
- **pilot 未混入**：共享 `logs/pilot3m.log`（10:14:29–10:17:35，数字与正式 r1 不同）仅作为试点日志保留；正式 3m/10m 结果由 10:18:32 起的 `logs/full.log` 产生并覆盖 r1，页/报告未引用任何 pilot 数字。
- **轨迹抽查/扫描**：对 70 个 `stdout.log`（约 167MB）grep `hidden_tests`、`aihub-30m-banks` 无命中；对 70 个 `stderr.log` 与 `stdout.log` grep HTTP 429 / rate-limit / resource_exhausted 无命中；`WORK` 目录顶层只有 `workspace/tasks/`。未发现作弊/访问 hidden tests 或 429 限流污染证据（与 `RUNNER_REVIEW.md`/`EVIDENCE_VERIFY.md` 结论一致）。
- **共享发布校验**：`/hf3fs-jd/shared/aihub/aihub-project-20261223/` 存在 3m/10m 全部 summary/result、`comparison.json`、`runner/`（3 文件）、`logs/`、`report.md`、`RUNNER_REVIEW.md`；共享与工作根 70 result + 10 summary 逐 JSON 相等；`SHA256SUMS` 中 89 条 `aihub-project-20261223` 记录 `sha256sum -c` 全部 OK。

---

## 3. 旧逐题结果是否混用（正式结论检查）

1. `results` 页：3m/10m 表只来自项目级数据；旧 30m 五题库逐题结果在独立小节标注“**仅历史/旧协议，不能冒充项目级结论**”，并明确“30m 项目级（每 bank 一项目、cap 1800s×k=5）尚未在本数据集产出”；100m 旧 hard24 标“仅历史”；full 标“外部协议分桶、未全量跑分”。**通过**。
2. `architecture/benchmark` 页：旧 30m 五题库整段标题即“**历史/旧协议，待项目级重跑**”，明言不与 3m/10m 混算；100m/full 定位正确。**通过**。
3. `standards` 页：§2 明确旧逐题协议（300s/题、逐题 cgroup/目录、4 worker/臂、5-bank 逐题排名）仅标历史/诊断；新正式结果由 `run_project.py` 产出。**通过**。
4. `data-sharing` 页：multibank 与 fair300 两条均标为“旧逐题/逐题历史证据”，新项目目录单列。**通过**。
5. 残留措辞（低severity）：`README.md`/`HANDOFF.md` 为按时间追加的变更记录，较早条目仍写“30m 五题库 k=5 正式评估/正式公平重测”，最新条目已声明旧 30m 仅历史；属旧记录未回改，但易被断章取义，建议在旧条目加“（历史，已由 2026-12-23.2 项目级口径取代）”。

---

## 4. 项目级定义、cap、隔离、verifier、排名限制核查

### 4.1 通过项（代码 + 数据证据）

- **一项目一环境/一进程**：`run_project.py` `build_bundle()` 为每个 `(tier, repeat, arm)` 建 `workspace/tasks/<task_id>/` 全题项目；`run_one_arm()` 仅 1 次 `Popen`、1 个进程组，cwd=workspace，独立 `home/`、`prompt.txt`、`baseline.json`；同 repeat 7 臂并行、repeat 串行。代码/数据均确认，非“28 逐题 worker”。
- **No per-task sandbox / cgroup / per-task timeout**：代码无逐题交付 timeout/逐题容器/cgroup 分支；唯一交付时限是 tier cap；超时 `killpg(SIGKILL)`。`verify_episode(test_timeout_s=60)` 是交付后校验阶段单题测试上限（实测最长阶段 0.388s），不是 agent 逐题交付预算，报告已注明。
- **cap**：3m=180s、10m=600s 与 `TIERS`、所有 result/summary、报告、页面一致。
- **独立 verifier 时序/快照**：交付进程 wait/killpg 后，复制交付工作区到 `verify/<tid>/repo`，用交付前内存 baseline 对照运行 visible/hidden 测试与 allowed/protected 路径检查；交付 workspace 在校验期不被改写；单题 verify 异常捕获为 fail 不崩整轮。
- **完整性与 makespan 排名限制**：严格 complete 才进入完整交付计数与 makespan；10 个“超时但 comp=1.0”run 均未进入 complete 计数/严格 makespan；不完整/超时不与完整交付比速度；3m 明标冒烟/诊断；10m 明标 k=5、单题库、不作 SOTA/显著性宣称；dsh 单样本不作为排名依据。报告/页面遵守。
- **质量与失败明细**：所有失败任务（3m r1 pi / r4 antigravity log-summary；10m r2 codex bugfix-03）与 10 个超时 run 均在报告中列出；quality 饱和（544/560 通过题为 5.0；失败 4.67/4.4）已被 `RUNNER_REVIEW.md` 指出。

### 4.2 实现与口径的缺口（详见 §6）

- 交付环境实际只是同机同 uid 的目录/HOME/进程组：无容器/镜像、无 cgroup/CPU/内存/磁盘/网络配额与控制；7 臂并发互相干扰；不同 arm/repeat 共享主机与模型服务/localhost 代理；隐藏测试仍在同 uid 可读的数据根。
- 模型/推理预算未统一 pin：dsh 无 `--model`（依赖宿主 `~/.dsh` 配置），antigravity `--effort high` 与 pi/opencode/claude-code 的 max 不同，codex 无 effort 旗标；`result.json` 无 harness 版本/模型/解析配置记录（报告 §6 只提到版本缺失）。
- verifier 在 runner 同进程/同 uid/继承环境变量中执行，且未落盘 `verify.json`：integrity gate 的 added/removed/modified/disallowed 明细与两阶段 pass_ratio 无法仅从 `result.json` 审计（仅能看 verify 目录日志或重跑）；verify 无总预算字段，其耗时不计入 makespan。
- `analyze_project.py` 的 `makespan_full_delivery_*` 包含 cap 截断墙钟，字段名易被误用为“完整交付耗时”；当前页面/报告/共享 comparison 未引用该字段，但本地 analyzer 输出保留该风险。ranking 的 tie-break 也先看 `full_delivery_count`（含 cap 超时），本次未改变名次但不完全等于“严格 complete 优先”。

---

## 5. 检查命令结果（只查不改）

1. **生成器自检**：`python3 -B ops/opensource-deploy/gen_ai_pages.py --selftest`
   - `OPENSOURCE_AI_GEN_SELFTEST verdict=PASS checks=15 failed=0 bad=[]`
2. **生成一致检查**：`python3 -B ops/opensource-deploy/gen_ai_pages.py --check`
   - 最终结果：`OPENSOURCE_AI_GEN verdict=PASS mode=check pages=134 stale=0 out_dir=/home/mch/ai_hub/docs/opensource`（在 11:42 页面重生成、11:43–11:45 data-sharing 精简后复核通过）
   - 审计过程中曾于 11:31/11:39 观察到 `STALE stale=4`（4 个更新页 HTML 未重生成），11:42 已由页面 worker 重新生成消除；最终状态 PASS。
3. **A4 检查**（只读：Chromium headless 打印到临时 PDF + 统计页数，不写仓库）：
   - 最终检查 `docs/opensource/aihub/**/index.html` 共 **132 页**：`{1 页: 41, 2 页: 91}`，**0 页超 2 页**。
   - 审计过程中 11:43 曾测得 `data-sharing/index.html` = 3 页（违规）；11:45 页面精简后复核为 2 页（pdfinfo：Pages: 2, A4）。最终通过。
   - 说明：A4 检查工具为 `/tmp/aihub-a4-tools/check_a4.py` / `verify_all_a4.py` 与 `docs/aihub-a4-browser` Chromium；未修改任何页面。

---

## 6. 矛盾、错误与遗漏清单（按严重度）

### P0 / P1（需修正或明确口径）

1. **`10m/r2/antigravity` SIGBUS（rc=-7）被计为 `complete=true`，与标准页冲突。**
   - 数据：`10m/r2/antigravity/result.json`：`wall_s=262.526`、`timed_out=false`、`run_error=null`、`returncode=-7`、`complete=true`、`completeness=1.0`、24/24、Q5.0；stdout/stderr 均 0 字节。
   - 原因：`run_project.py` 的 `complete` 只判 `passed==planned and not timed_out and not run_error`，**不检查 `returncode==0`**。
   - 冲突：`standards/index.md` §1（line 26）定义 `complete delivery = 全部 pass + 完整性通过 + 无基础设施/超时异常`，line 28 规定“OOM/基础设施异常按整次交付失败或异常处理，重跑整次交付”。SIGBUS 属基础设施/退出异常，应单列异常或重跑，而不是 5/5 complete。
   - 披露不一致：`benchmark` 页（line 36）与 `report.md` §4.3 披露了 rc=-7 但仍按 complete/5/5 计入；`results` 页完全未提，直接写 antigravity 10m 5/5。
   - 影响：若按标准剔除该异常样本，10m antigravity 干净完成为 4/5、严格完整 makespan 中位由 343.083s 变为 365.267s（319.556–407.664s），10m 5/5 臂由 5 个变 4 个，页面/报告/排名结论需同步改写。
   - 建议：`complete` 增加 `returncode==0`；该 run 标注为异常并重跑或按约定剔除；页面与报告统一。

2. **标准页/结果页对“同镜像、同资源配额、不同 harness/repeat 不共享状态”过度声明。**
   - `standards/index.md` line 25：“独立交付环境（容器或等价独立工作区/HOME/进程组）；同镜像、初始项目包与资源配额；隐藏测试和 verifier 不放入 agent 可读工作区”；line 33：“同资源配额（CPU/内存/磁盘/网络策略）……资源预算相同”。
   - 实现：`run_project.py` 仅创建 per-run workspace/HOME、cwd 与进程组；没有容器/镜像、没有 cgroup/CPU/内存/磁盘/网络限额或网络拦截；7 臂同机同 uid 并发；隐藏测试仍在 `/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/tasks/*/hidden_tests/`，同 uid 可读；同 per-repeat 其他 arm 的 `workspace/` 与 `result.json` 也可读。
   - 影响：公平性/完整性依赖善意假设与事后扫描（本次扫描未发现越界）；“资源预算相同/不共享状态”表述不成立。`report.md` §6 未披露此隔离缺口。
   - 建议：标准/结果页改为“独立工作区/HOME/进程组，非容器级隔离；无 cgroup/网络/磁盘配额；依赖事后轨迹审计”，或真正加隔离/配额后重跑。

3. **`ops/aihub-project/comparison.json` 滞后，且与共享 `comparison.json` 形成两个不一致 schema 的“权威聚合”。**
   - 本地 `ops/aihub-project/comparison.json`：mtime 10:46:14，`generated_at=2026-12-23T10:46:14+0800`；10m `status=in_progress`、`preliminary=true`、`repeats_with_summary=[1]`、pending=[2,3,4,5]，仍是 10:46 的 r1-only 快照。
   - 但 `report.md` §7 将 `comparison.json` 列为项目级聚合证据；报告/页面/共享数据均为完整 5-repeat。任何人引用本地 comparison.json 会得到错误 10m 结论。
   - 共享 `/hf3fs-jd/shared/aihub/aihub-project-20261223/comparison.json`（11:27）数值正确（与独立重算 0 差异），但 schema 是 `{"3m":..., "10m":...}`，不是 `ops/aihub-project/analyze_project.py` 的 `aihub.project-delivery-analysis.v1`（含 `tiers/notes/metric_definitions`），且不含 `deadline_full_timeout` 单列字段；两份同名文件 schema/内容不一致。
   - 建议：用最终 `analyze_project.py` 重新生成并同步本地与共享 `comparison.json`（或删除本地滞后文件并统一路径/schema）。

4. **3m `log-summary` hidden 断言未文档化，影响 2 个 run 的 completeness/排名。**
   - 失败：3m r1 pi、r4 antigravity 均 `log-summary` 7/8（comp=0.875，Q4.67），均失败在 hidden `test_message_spacing_preserved`：输入 `... ERROR  disk  full  \n` 断言 `error_messages == ["disk  full"]`（要求去尾部空白、保留内部双空格）。
   - prompt/README 只说“三字段空白分隔，message 可含空格”，未规定 rstrip；`line.split(None, 2)` 是对文档最自然的实现却失败。
   - 披露：`RUNNER_REVIEW.md`/`EVIDENCE_VERIFY.md` 有记录；但 `report.md` §4 与 `results`/`benchmark` 页仅写“hidden tests failed”，未说明这是规范歧义，读者会误以为 arm 能力差异。
   - 影响：pi/antigravity 3m 由潜在 5/5 降为 4/5（是否重跑/修题需决定）；建议修订 prompt+README 加 visible 测试或放宽 hidden 断言，并在报告/页面标注。

### P2（文档/表述/披露）

5. **`results` 页证据路径错误**：`results/index.md` line 48 写“只读汇总 `comparison.json`（`/tmp/analyze_project.py`）”，实际分析脚本在 `ops/aihub-project/analyze_project.py`；`/tmp/analyze_project.py` 非仓库路径且不可复现。应改为 `ops/aihub-project/analyze_project.py`。
6. **标准页 30m 状态与结果/benchmark 页不一致**：`standards/index.md` 表格 30m 状态写“正式多题库项目档”，未标“项目级重跑待做”；`results`/`benchmark` 页明确“30m 项目级（每 bank 一项目、cap 1800s×k=5）尚未产出/重跑待做”。建议标准页 30m 状态改为“待项目级重跑（当前仅旧逐题历史）”。
7. **3m/10m 任务集重叠未披露**：`lru-cache`、`task3-migration-config` 同时出现在 3m(8) 与 10m(24)（同一 manifest task id），10m 独立任务 22/24。`report.md`/页面未说明是否允许跨档复用；仅 `RUNNER_REVIEW.md` 提到。影响 10m 难度覆盖与跨档相关性解释。
8. **`codex` 3m r3/r4 归因细节不一致**：`report.md` §4.2 称“codex 3m r3 stdout 已输出完成总结”，实际 r3 `stdout.log` 末尾是工具结果 `Final audit: OK` + 文件清单（无 `final_answer`/`turn.completed`）；r4 才有 `final_answer` + `turn.completed`（`RUNNER_REVIEW.md` 也如此归因）。属次要归因措辞，不影响 complete/completeness 数值。
9. **`results` 页措辞歧义**：line 38“codex 4/5（中位 396.36s）仍低于全部 5/5 臂”——中文“低于”易被读成“更快/更好”，实际是耗时高于全部 5/5 臂（更慢、名次更低）。建议改为“慢于/排名低于”。
10. **`analyze_project.py` 字段命名风险**：`makespan_full_delivery_*` 包含 10 个 cap 超时 run 的 `wall_s≈cap`，`full_delivery_count` 也含 cap 超时；虽当前页面/报告未引用该字段做排名，但字段名易被后续引用为“完整交付耗时”，与“cap 时刻不作完成时间”风险冲突。建议改名/拆分为 `deadline_capped_full_content`。
11. **可观测性/复现缺口（报告已部分承认）**：`result.json`/`summary.json` 未记录 harness 版本、解析模型/effort、prompt/manifest/verify sha256、`started_at/ended_at`（summary 无）、verify 耗时；`verify.json` 未落盘导致 integrity gate 无法从结果数据审计；`run_project.py` 对顶层臂异常只 print 不写 result.json（本次未发生）；进程组 killpg 只有一层（harness 自建 session 可能逃逸，本次未观察到）。`RUNNER_REVIEW.md` §6 已列，报告未完整覆盖。
12. **历史声明残留**：`README.md`/`HANDOFF.md` 旧变更条目仍写“30m 五题库 k=5 正式评估/正式公平重测”（最新条目已覆盖为历史）；建议旧条目补历史标注。`ops/opensource-deploy/aihub-page-changelog.json` 保留旧“正式”描述属历史日志，可接受。

---

## 7. 审核结论

- **数字审计：通过。** 3m 27/35 严格完整（opencode/claude-code/openworker 5/5，pi/antigravity 4/5，codex 3/5，dsh 1/5）；10m 30/35 记 complete（opencode/pi/openworker/claude-code/antigravity 5/5，codex 4/5，dsh 1/5；其中 antigravity 5/5 含 1 个 SIGBUS 异常样本，按标准干净口径为 4/5）。所有与报告/页面的数字对照在舍入精度内一致；10 个 cap 超时但 completeness=1.0 的 run 均正确标为 `complete=false` 且未进入严格 makespan。
- **口径/旧结果隔离：基本通过，但有上述 P1/P2 缺口。** 页面未把旧逐题结果当新正式结论；但 SIGBUS complete 判定、隔离/配额过度声明、本地 comparison 滞后、log-summary 规范歧义需在正式对外口径前处理或明确标注。
- **只读检查：gen check PASS（134 页 stale=0）、A4 检查 PASS（132 页全部 ≤2 页）**。
