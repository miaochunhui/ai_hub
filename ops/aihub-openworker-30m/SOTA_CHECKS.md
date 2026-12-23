# SOTA 口径审计与必须更新清单（openworker 30m + skills 10m）

- 审计日期：2026-12-23（完成标记 `/tmp/openworker_30m_done`、`/tmp/skills_10m_done` 均存在后快照）
- 审计范围：AIHub 页面源文件与对应生成物、30m/10m 报告与共享证据说明；本文件为唯一写入，不修改页面、报告或数据。
- 数据核对方式：直接读取 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}` 与 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223` 的 `result.json` / `summary.json` 复算；未读取/引用任何 hidden 内容。
- 说明：审计期间其他 worker 已开始更新部分页面；本文件按“必须达成的最终状态”列出旧文本、新事实与验收，凡仍存在的旧文本/缺口均为必须完成项。

## 0. 本次新增事实（页面/报告的 SOTA 口径必须以此为准）

### 0.1 OpenWorker 30m 修复后重跑（正式主档，固定 deepseek-flash，bank-A 64 题=单项目，k=5，cap 1800s）

| repeat | wall_s | complete | completeness | passed/64 | rc | timed_out | 失败数 |
| ---: | ---: | --- | ---: | ---: | ---: | --- | ---: |
| r1 | 421.028 | true | 1.0000 | 64/64 | 0 | false | 0 |
| r2 | 385.586 | false | 0.9219 | 59/64 | 0 | false | 5 |
| r3 | 400.206 | false | 0.9844 | 63/64 | 0 | false | 1 |
| r4 | 438.596 | true | 1.0000 | 64/64 | 0 | false | 0 |
| r5 | 430.392 | false | 0.9688 | 62/64 | 0 | false | 2 |

- 均值 **415.162s（写 415.16s）**；5 次范围 385.586–438.596s（写 385.6–438.6s）；中位数 421.028s。
- 严格完整 **2/5**；completeness 均值 **0.97502（写 0.975）**；累计通过 **312/320**；0 超时；5/5 `rc=0`、`run_error=null`、`stderr.log` 均 0 字节、无 proxy 404。
- 失败 8 题次 / 7 个唯一任务（r2 5 题、r3 1 题、r5 2 题），均为任务验证失败，不是 harness/API/超时失败。
- 根因：**不是 ModelHub API 故障**；旧 30m 5/5 `rc=1`（6.2–7.3s）是约 80KB 单条项目 prompt 被 OpenWorker harness 拒绝。修复：`ops/aihub-benchmark/owteams_shim.py` 将 >40000B 的完整规格逐字节写入 `workspace/PROJECT_TASKS.md`（80,805 bytes，5/5 与 `prompt.txt` 逐字节一致），传给 OpenWorker 短指针 prompt；任务/模型/题库/verifier/cap 不变。这是 harness 兼容性 prompt 投递方式差异，须在所有比较口径中披露，不能隐去。
- 旧 pre-fix 30m 5/5 rc=1 证据保留在 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/`，新重跑在独立目录 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/`，**不得覆盖旧失败记录**。
- 30m Harness 轴当前 7 臂：openworker 415.16s/2/5/0.975（最低均值但仅 2/5 完整）；opencode 518.02s/3/5；pi 850.58s/4/5；antigravity 916.43s/4/5；claude-code 940.63s/4/5；codex 1021.65s/4/5；dsh 1446.75s*/3/5（1 次 cap 右删失）。**无任何臂可宣称 SOTA**：openworker 均值最低但完整性低；4/5 完整臂中 pi 均值最低；禁止写成“openworker SOTA/opencode 均值最低”。
- **证据/共享缺口**：`ops/aihub-openworker-30m/REPORT.md`、`comparison.json` 已存在；`/hf3fs-jd/shared/aihub/aihub-openworker-30m-20261223/` 尚未发布；旧共享目录 `aihub-harness-30m-20261223` 的 README/report 仍写 openworker 基础设施/proxy 失败。
- 模型命名：页面约定固定模型为 ModelHub `deepseek-flash`（配置/wire id 见 `ops/aihub-openworker-30m/REPORT.md` 与 `comparison.json` 的 `modelhub/deepseek-flash`）；各页面/report 必须统一说明二者关系，不得让读者误以为换了模型或模型 ID 映射故障。

### 0.2 Skills 10m A/B（诊断档；固定 pi + deepseek-flash，24 题=1 项目，cap 600s，非 30m 主档）

| 条件 | n | 严格完整 | 均值 wall_s | 中位数 | completeness | 备注 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A_base（bank-A 无 skill） | 5 | 5/5 | 246.302 | 245.047 | 1.000 | range 195.585–286.646 |
| A_skill（bank-A +skill） | 5 | 5/5 | 236.912 | 242.169 | 1.000 | range 198.318–256.353 |
| B_base（held-out bank-B 无 skill） | 1 | 0/1 | 600.079* | 600.079 | 1.000 | cap 右删失，`timed_out=true`、`rc=-9`、24/24 通过 |
| B_skill（held-out bank-B +skill） | 1 | 1/1 | 488.662 | 488.662 | 1.000 | 仅 r1 |

- bank-A：均值差 **-9.39s / -3.8%**（skill−base）；5 次配对 4 次 skill 更快、1 次更慢（+55.999s）；95% t 区间约 [-57.7, +38.9]s（含 0），**无可确认统计收益**。
- bank-B：仅 **k=1**（原计划 k=5，r2 仅部分目录无 `result.json`，已排除、不补造）；表观 **-111.417s / -18.6%**，但 B_base 为 600s cap 右删失观测，仅方向性参考。
- 12 个有效 run 全部 24/24 通过、completeness 1.0、quality 5.0，质量饱和；A 为同源 in-sample；10m 仅是诊断档，**不能外推为正式 30m 主档结论或 SOTA 收益**。
- skill 包：`ops/aihub-skills/skills/pack.md` 4,266 bytes，sha256 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`，所有 skill run 的 `result.json`/`summary.json`/`SKILL.md` 一致；baseline 均 `null`。反死记硬背审计 PASS（0 必须删除/改写行，无题号/答案/hidden 内容）；**不得在页面或 skills 中写入具体题号/答案/hidden 断言**。
- 30m skill 实验（`ops/aihub-skills/30M_EXPERIMENT.md`）仅有冻结协议，**尚无结果，不得写结论**。

## 1. 必须更新的页面/文件清单

### 1.1 `results`：`ops/opensource-deploy/ai-content/aihub/results/index.md` → `docs/opensource/aihub/results/index.html`

- **旧文本（必须消除/改写）**：
  - 旧 openworker 行：`openworker | —（失败退出 6.2–7.3s，不计） ... 5/5 rc=1 基础设施/proxy 失败（§3），不排名`
  - 旧 §3 标题/正文：`openworker：基础设施/proxy 失败（不计 harness 能力）`、`proxy 报 model_not_found`、`单列 0/5、completeness 0.000`
  - 旧结论：`opencode 均值最低（518.02s）... openworker 基础设施/proxy 失败不排名`
  - §6 证据仅列旧根 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/...`，且未记录 skills 10m A/B。
- **新事实**：0.1、0.2 全部；说明旧 5/5 rc=1 为长 prompt 被 harness 拒绝的历史记录（非 ModelHub API 故障），保留历史但不得作为当前结论；修复后 415.16s/2/5/0.975；旧/新数据根分别列明；补充 skills 10m A/B 诊断（A -3.8% 噪声内、B k=1 且 base 截尾，不构成 SOTA/显著收益）；共享证据链接必须可解析（见 §1.5/§1.7）。
- **当前状态**：核心 openworker 表/§3 已由其他 worker 更新；仍缺 §6 新数据根与 skills 记录、共享路径未发布、changelog/生成物待补。
- **验收**：
  1. 表内 openworker 行 = 415.16s / 385.6–438.6 / 2/5 / 0.975 / 0 超时 / r2 5 题、r3 1 题、r5 2 题失败；7 臂数字与原始 `result.json` 复算一致。
  2. 结论同时给出均值与完整/5/completeness，不宣称 openworker 或任何单臂 SOTA；不写“opencode 均值最低”。
  3. §3/根因写明 80KB prompt 被 OpenWorker harness 拒绝、非 ModelHub API 故障、`PROJECT_TASKS.md` + 短指针修复、旧 5/5 rc=1 保留历史、模型/标准不变；不得再出现“proxy 基础设施失败”作为当前结论。
  4. §6 补 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/` 与 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`（或改为共享路径），并补 skills 10m 诊断及 `evaluation/skills` 链接。
  5. `gen_ai_pages.py --write` 后 `--check` PASS，A4 ≤2 页，`aihub-page-changelog.json` 有对应新版本条目。

### 1.2 `benchmark`：`ops/opensource-deploy/ai-content/aihub/architecture/benchmark/index.md` → `docs/.../architecture/benchmark/index.html`

- **旧文本（仍存在，必须改）**：
  - 数据说明：`数据 /hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}（5 份 summary 齐全，35 次整档交付，0 verify 异常/0 run_error...）` —— 该根只含旧 6 臂 30 run + 旧 openworker 5 失败 run，已不含修复后 openworker 有效结果。
  - 结论 bullet：`opencode 均值最低（518.02s）但完整 3/5...` —— 现已错误（openworker 415.16s 更低但仅 2/5 完整）。
  - 失败 bullet：`log-summary 5 臂各失败 1 次（pi r4、opencode r4、claude-code r3、codex r4、dsh r2）` —— 未含 openworker r2 同类失败及 openworker 其余 7 题次失败。
  - 表格把 `opencode` 加粗而 openworker 也加粗，易误读为 opencode 最低；`复现与限制` 仅列旧数据根/旧 35 run，未披露 openworker prompt 投递回退与 2/5 完整。
  - 旧表行：`openworker（proxy 失败，单列） | 6.58 | 0/5 | 0.000 | 0`（若仍存在须删除或明确历史）。
- **新事实**：openworker 修复后 415.16s/2/5/0.975/0 超时，均值最低但完整性最低（2/5）；4/5 完整臂中 pi 850.58s 最低；旧 openworker 5/5 rc=1 属长 prompt 被 harness 拒绝的历史，非能力失败也非 ModelHub API 故障；新数据根 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/`，旧根保留历史；总有效 30m 运行 = 6 臂×5（旧根）+ openworker×5（新根）= 35 有效 run（另有旧 openworker 5 失败历史 run）；失败统计需含 openworker（r2 5、r3 1、r5 2，总 312/320，8 失败题次）。
- **验收**：
  1. 表按均值升序并同时显示完整/5/completeness/超时；明确“openworker 均值最低但仅 2/5 完整，不构成 SOTA；4/5 完整臂中 pi 最低”。
  2. 数据来源分别写明旧根（6 臂 30 run + 旧 openworker 5 失败历史）与新根（openworker 修复后 5 run）；不得再把旧根描述为“35 次有效交付”而混入旧失败。
  3. 失败/超时统计覆盖 openworker（不隐去 8 题次失败或只报均值）；dsh r4 cap 仍如实单列。
  4. 限制/复现补充 OpenWorker prompt fallback 披露（>40KB 规格写 `PROJECT_TASKS.md`，短指针 prompt；任务/模型/标准不变；配置/空 stderr/无 proxy 404 可复核），并保留 `evaluation/skills` 链接。
  5. 生成物/A4/changelog 同步。

### 1.3 `standards`：`ops/opensource-deploy/ai-content/aihub/standards/index.md`

- **旧文本（必须消除/补齐）**：
  - 旧 `基础设施/proxy 失败` 示例中 `openworker 30m 首轮 rc=1（Harness rejected the request...，proxy 报 model_not_found）` 不得再作为当前分类示例；应改为历史已更正事实。
  - `当前状态` 仍只写旧根 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r1..r5` 与“须 5 份 summary 齐全后才汇总”，未包含修复后 openworker 独立根与 5 份 summary。
- **新事实**：原 5/5 rc=1 是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障），`PROJECT_TASKS.md`+短指针修复后 415.16s/2/5/0.975（0 超时）；旧记录保留历史；真实基础设施失败仍应如实标注/单列；新根与旧根分开；soft-skill 协议为可选层、反死记硬背审计、10m A/B A k=5 -3.8% 噪声内、B k=1 且 base cap 截尾、不得宣称显著或外推 30m；skill/模型/harness/题库/verifier/cap 不变。
- **当前状态**：openworker 修复行与 soft-skill 行已添加；仍缺“当前状态”数据根与 summary 条件更新、B k=1/截尾披露精确化。
- **验收**：
  1. 当前状态列出两个 30m 数据根（旧 Harness 轴根 + 新 openworker 根）及各自 5 份 summary 条件，指向 `results`/`evaluation/skills`。
  2. 无当前“openworker 基础设施/proxy 失败”表述；历史说明准确标明根因更正；真实基础设施失败规则保留。
  3. soft-skill 档明确：不改变任务/模型/verifier/cap、必须记录 sha256、禁止题号/答案/hidden 断言、10m 仅诊断、A -3.8% 无可确认收益、B k=1 且 base 600s 右删失、30m 实验未有结果不得写结论。
  4. 生成物/changelog 同步。

### 1.4 `evaluation/harness`：`ops/opensource-deploy/ai-content/aihub/evaluation/harness/index.md`

- **旧文本（必须消除/补齐）**：
  - 旧结果行：`openworker 5/5 rc=1 基础设施/proxy 失败、不排名`（当前版本已改为 415.16s/2/5，需保持并补齐）。
  - 缺少：openworker 2/5 完整、0 超时、prompt fallback 对公平性/投递方式的披露；未链接到修复报告或说明旧 5/5 失败历史保留。
- **新事实**：0.1；openworker 415.16s/2/5/0.975 是修复后重跑；不宣称 SOTA；固定模型 ModelHub `deepseek-flash`；旧失败记录保留历史；新增 Soft Skills 页链接（已有）。
- **验收**：
  1. 结果行包含 openworker 415.16s/2/5/0.975、0 超时，并注明修复后重跑/长 prompt 拒绝非 API 故障；不写旧 infra 当前结论。
  2. 明确 openworker 均值最低但 2/5 完整，不构成 SOTA；4/5 完整臂中 pi 最低；单题库/k=5 限制。
  3. 补 prompt fallback 披露与证据链接（`ops/aihub-openworker-30m/REPORT.md`、`aihub-openworker-30m-20261223/` 共享或数据根）；保留 skills 页链接。
  4. 生成物/A4/changelog 同步。

### 1.5 `data-sharing`：`ops/opensource-deploy/ai-content/aihub/data-sharing/index.md`

- **旧文本（必须更新）**：
  - `aihub-harness-30m-20261223/ ... openworker 5/5 为基础设施/proxy 失败（rc=1、model_not_found，非能力失败、不排名）` —— 必须改为历史 pre-fix 记录，根因是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障），并指向修复后独立证据目录。
  - 未列出新证据：`aihub-openworker-30m-20261223/`（修复后 30m k=5）与 `aihub-skills-10m-20261223/`（skills 10m A/B，A k=5、B k=1）；`manifests/` 的 MANIFEST/SHA256SUMS 也未包含它们。
- **新事实**：新根 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/`（5 summary/5 result，312/320，2/5，均值 415.16s，旧失败另存旧根）与 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`（12 有效 result：A 5+5、B 1+1；B r2 部分目录已排除；skill sha `c720e6...`；无 hidden/答案泄漏）；共享区目前两者均未发布，`aihub-harness-30m-20261223/README.md` 与 `report.md` 仍把 openworker 写成当前基础设施/proxy 失败。
- **验收**：
  1. 修改旧 `aihub-harness-30m-20261223` 条目为“历史 pre-fix 证据，保留不覆盖；根因已更正为长 prompt 被 harness 拒绝，非 ModelHub API 故障；修复后见新目录”。
  2. 仅在共享发布后列出新目录；或先发布到 `/hf3fs-jd/shared/aihub/`（root 只读发布：目录 555/文件 444/555），并同步 `README.md`、`MANIFEST.json`、`manifests/SHA256SUMS`，`sha256sum -c` 全 OK；若暂不发布，则页面不得声称已在共享区。
  3. 新目录说明包含样本量/限制（B k=1、base 截尾；skills 仅 10m 诊断；openworker 2/5 完整不宣称 SOTA；旧失败/旧共享 README/report 同步更正）。
  4. 生成物/A4/changelog 同步。

### 1.6 `index`：`ops/opensource-deploy/ai-content/aihub.md` → `docs/opensource/aihub/index.html`

- **旧文本（必须消除）**：`openworker 5/5 repeats rc=1 为 proxy 基础设施失败，如实标注`；无 Soft Skills 记录。
- **新事实**：openworker 修复后 415.16s/2/5（长 prompt 被 harness 拒绝，非 ModelHub API 故障；`PROJECT_TASKS.md` 回退）；skills 10m A/B 诊断页存在（A k=5 -3.8% 噪声内，B k=1 截尾，不构成 SOTA/显著收益）。
- **当前状态**：openworker 结果句与 Soft Skills 链接已由其他 worker 更新；验收仍需确认无残留旧词/链接可解析。
- **验收**：
  1. 首页不再出现 openworker 5/5 rc=1 / proxy 基础设施失败作为当前结果；给出 415.16s/2/5（建议同时注明 completeness 0.975）。
  2. Soft Skills 实验链接可达，且首页措辞不暗示 skill 已证明收益/30m 结论。
  3. `description` 可补 Soft Skills 但非阻塞；生成物/changelog 同步。

### 1.7 `report`（多处报告/证据说明）

1. **`ops/aihub-orthogonal/report.md`**（30m Harness 轴报告）
   - 旧文本仍在正文：表行 `openworker | 基础设施失败（不排名） ... 5/5 rc=1（proxy model_not_found...）`、§4 `openworker = 基础设施/proxy 失败...`、正文结论 `opencode 518.02 < ...` 及“无臂在耗时与完整性同时领先”（后半仍成立但需加入 openworker 修复后数据）。
   - 顶部已加“后续更新”提示，但正文仍混用旧分类且未显示修复后结果/未更正“非 ModelHub API 故障”。
   - 验收：主表增加修复后 openworker 行（415.16s/2/5/0.975/0 超时）并注明来自独立根；旧 openworker 5/5 rc=1 仅作为历史段落保留且根因改为长 prompt 被 harness 拒绝（非 ModelHub API 故障）；结论不写 opencode 均值最低；不宣称 SOTA；补新数据根、报告链接、prompt fallback 披露与共享发布状态。
2. **`ops/aihub-openworker-30m/REPORT.md`** 与 `comparison.json`
   - 数字已独立复算一致（415.162/2/5/0.97502/312/320/8 题次/0 超时/空 stderr/无 404/80,805 bytes 逐字节一致）。
   - 验收：模型名称与全站统一说明（固定 ModelHub `deepseek-flash`；配置/wire id `modelhub/deepseek-flash`）；链接与共享路径一致（若共享未发布，页面不得指向不存在的共享目录）；报告不得含任务答案/hidden 内容；无需改数值。
3. **共享 `/hf3fs-jd/shared/aihub/aihub-harness-30m-20261223/README.md` 与 `report.md`**
   - 仍写 `openworker 为基础设施/proxy 失败`、`proxy 报 model_not_found`。
   - 验收：明确历史 pre-fix 记录与根因更正（长 prompt 被 harness 拒绝，非 ModelHub API 故障），指向修复后新共享目录；更新共享 `MANIFEST.json`/`SHA256SUMS` 并校验 OK；若共享目录只读由 root 发布，页面先按实际状态写。
4. **`ops/aihub-skills/README.md`**（skills 说明）
   - 旧文本：`openworker 的 5/5 rc=1 属 proxy/基础设施失败`；`详细结果与脚本：RESULTS.md`（不存在，实际 `RESULTS_10M.md`）；`k=5 全部纳入` 与 B 实际 k=1 不符；`held-out 题库` 表述过宽。
   - 验收：改为长 prompt 被 harness 拒绝（非 ModelHub API 故障）；引用 `RESULTS_10M.md`；明确 A k=5、B k=1（B r2 部分目录排除）；改称同 task_id 集合的 held-out 内容变体；不写具体题号/答案/hidden；不宣称显著收益。
5. **`ops/aihub-skills/RESULTS_10M.md`、`comparison-10m.json`、`RESULTS_REVIEW.md`、`EXPERIMENT_AUDIT.md`**
   - 数字与原始数据一致；验收按 `RESULTS_REVIEW.md` 修正非阻塞项：明确配对差方向（4 次 skill 更快/1 次更慢，差值 skill−base）、`wall_s` 不含 verifier、B_base 为进程墙钟右删失（≥600.079s）而非精确完成时间、`comparison-10m.json` 不宜脱离报告单独发布/建议删失字段；对外发布脱敏内部绝对路径；不得宣称统计显著、held-out 稳定加速、提升质量或外推 30m。
6. **`ops/aihub-skills/30M_EXPERIMENT.md`**
   - 仅有冻结协议；验收：明确状态为“未运行/待 root 结果”，不得预写结论；后续若运行需按同协议记录 sha256 与 k=5 summary 齐全后再汇总。

### 1.8 其他受影响页面/记录（不在上述七项但会残留旧 SOTA 口径）

- **`ops/opensource-deploy/ai-content/aihub/roadmap/index.md`**：仍写 `openworker 5/5 repeats rc=1 为 proxy 基础设施失败，如实标注`；必须改为历史/已修复与当前 415.16s/2/5 口径，确保 P0 验收“基础设施失败如实标注”不与旧事实混淆。
- **`ops/opensource-deploy/ai-content/aihub/competitive/skill-tests/index.md`**：仍为 2026-12-20 pilot（`asof: 2026-12-20`，“下一步 10m/30m k≥3”），未链接新 `evaluation/skills` 页；建议加“历史 pilot”标注、链接新 Soft Skills 实验页及 10m A/B 结论/限制，避免把旧 pilot 当成当前 skill 证据。
- **`ops/opensource-deploy/ai-content/aihub/positioning/index.md`、`technical/index.md`、`competitive.md`**：复核无当前 openworker proxy/infra 或 openworker SOTA 表述；`technical/index.md` 已写 Harness 轴 7 臂 k=5 完成/Model 轴待重跑，保持与当前结果一致。
- **发布链路**：`ops/opensource-deploy/gen_ai_pages.py --check` 当前报告 `STALE pages=138 stale=2`（新 skills 页与更新页尚未生成）；`aihub-page-changelog.json` 仅新增 skills v1，其他被更新页面需补条目；验收 `gen --write`、`gen --check` PASS、A4 全部 ≤2 页、`docs/opensource/aihub/**` 与新源一致。

## 2. 统一 SOTA 口径验收（全局）

- [ ] **OpenWorker 当前口径**：修复后 30m k=5 = 均值 415.16s、完整 2/5、completeness 0.975、0 超时、5/5 rc=0、312/320；旧 5/5 rc=1 为历史 pre-fix 且根因是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障），不得再作为当前基础设施/proxy 失败或能力失败。
- [ ] **OpenWorker 公平性披露**：>40KB 规格写 `PROJECT_TASKS.md`（80,805 bytes，逐字节一致）+ 短指针 prompt；任务/模型/题库/verifier/cap 不变；属 prompt 投递兼容处理，须在所有比较页/报告披露。
- [ ] **禁止 SOTA 误写**：openworker 均值最低但仅 2/5 完整，不得写“openworker SOTA/全面领先/更快即更好”；4/5 完整臂中 pi 最低；所有表同时给出完整/5 与 completeness；不宣称不完整/超时 run 更快。
- [ ] **Skills 口径**：仅 10m 诊断（pi + deepseek-flash，24 题/项目，cap 600s）；A k=5 均值 -3.8%（配对 4 快 1 慢，95% CI 含 0，无可确认收益）；B k=1，B_base 600s cap 右删失，-18.6% 仅表观方向性；质量 24/24 Q5 饱和；A 同源 in-sample；不得宣称统计显著/稳定加速/提升质量/外推到 30m 主档；30m skill 实验尚无结果不得写结论。
- [ ] **Skills 纯净性**：skill 包 4,266 bytes、sha256 `c720e6f1...` 记录于 result/summary/SKILL.md；反死记硬背审计 PASS；skills/页面不得出现具体题号、答案、hidden 测试名/断言或逐题补丁。
- [ ] **证据可解析**：`ops/aihub-openworker-30m/REPORT.md`、`comparison.json`、`evaluation/skills/index.md`、`ops/aihub-skills/RESULTS_10M.md`、`comparison-10m.json` 链接有效；共享目录若被页面引用必须先发布并同步 `MANIFEST.json`/`SHA256SUMS`，`sha256sum -c` 全 OK；旧失败证据不被覆盖、不混算。
- [ ] **无旧口径残留**：目标页面/report/README 中不再有“openworker 5/5 rc=1 基础设施/proxy 失败/不排名”作为当前结果；历史提及必须标注“历史 pre-fix/根因已更正为长 prompt 被 harness 拒绝（非 ModelHub API 故障）”。
- [ ] **发布链与磁盘一致**：`python3 -B ops/opensource-deploy/gen_ai_pages.py --check` PASS（无 stale/missing）；A4 全量 ≤2 页；`aihub-page-changelog.json` 为每个被改页面补条目；`docs/opensource/aihub/**` 与源文件同步；不修改/不覆盖其他 worker 文件，不 git commit/push。
