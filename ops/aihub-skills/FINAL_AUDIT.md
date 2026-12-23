# FINAL_AUDIT — OpenWorker 30m 重跑与 Soft Skills 10m A/B 独立终审

审计时间（快照）：2026-12-23 21:38–21:40 +08:00（并发 worker 审计期间仍在更新部分页面/README；以下为快照时点状态）。  
审计范围：等待 `/tmp/openworker_30m_done`、`/tmp/skills_10m_done`、`/tmp/shared_updated` 齐全后，只读复核：

- `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/`
- `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/{A_base,A_skill,B_base,B_skill}/10m/r*/pi/`
- `/hf3fs-jd/shared/aihub/aihub-openworker-30m-20261223/`、`/hf3fs-jd/shared/aihub/aihub-skills-20261223/` 及共享根 `README.md`/`MANIFEST.json`/`manifests/SHA256SUMS`
- 仓库 `ops/aihub-openworker-30m/`、`ops/aihub-skills/`、`ops/aihub-orthogonal/report.md`、`ops/opensource-deploy/ai-content/` 页面草稿与 `aihub-page-changelog.json`

写入范围：仅本文件 `ops/aihub-skills/FINAL_AUDIT.md`；未修改其他文件，未 git commit/push，未读取或打印密钥/凭证，未读取或引用 hidden 测试内容。

## 0. 结论摘要

| 审计项 | 结果 | 说明 |
|---|---|---|
| OpenWorker 30m 新结果数据重算 | **通过** | 5/5 result/summary 齐全且逐项一致；均值 415.162s、完整 2/5、completeness 0.97502、312/320、0 超时、5/5 rc=0、stderr 全空 |
| Skills 10m A/B 数据重算 | **通过（小样本诊断）** | A 各 n=5、B 各 n=1；A 均值 246.302→236.912s（-9.39s/-3.8%，CI 含 0）；B_base 600.079s* cap 右删失、B_skill 488.662s；12 个有效 result 全 24/24、Q5 |
| Skill 无反死记硬背/泄漏 | **通过** | 6 个文件 61 行/8253 bytes，hash 全匹配；0 任务 ID 命中、0 反引号/两位数字/task-like 片段；仅防御性 hidden/fixtures 词 |
| 共享证据打包（文件/校验/权限） | **通过** | 新目录 27+12=39 文件；SHA256SUMS 833/833 OK；权限/属主符合说明；无 home/workspace/key 文件名；共享与来源关键文件逐字节一致 |
| report/共享/pages 草稿一致性 | **不通过（仍有阻塞性矛盾/缺口）** | 旧 openworker “基础设施/proxy/model_not_found” 口径仍残留在共享旧目录说明、共享根 README/MANIFEST、benchmark/data-sharing 页面及 `ops/aihub-orthogonal/report.md` 正文；共享 skills README 为旧版；生成 HTML 仍 STALE=8 |
| 是否可发布 | **数据与原始证据包：可发布（仅诊断口径，带限制）；当前页面/共享说明草稿：不可直接全量发布** | 需先修复下列 blockers 并重新生成页面/同步共享校验后再发布 |

## 1. 数据重算

### 1.1 OpenWorker 30m 修复后重跑

完成标记：`/tmp/openworker_30m_done` = `openworker 30m k=5 done`。  
原始结果：`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/result.json` 与同级 `summary.json`。

配置核对：5/5 均 `tier=30m`、`repeat=1..5`、`arm=openworker`、`tasks_planned=64`、`global_cap_s=1800.0`；`prompt.txt` 均 80,805 bytes（sha256 `79ed9c305e4d156a...`，与旧 30m openworker prompt 相同）；`workspace/PROJECT_TASKS.md` 均 80,805 bytes 且与 `prompt.txt` 逐字节相同；`home` trace 中 request 均 297 bytes、model=`modelhub/deepseek-flash`、status=`completed`；首个工具调用均为 `read_file PROJECT_TASKS.md`。

| repeat | wall_s | complete | completeness | tasks_passed/64 | quality_mean | timed_out | rc | stderr bytes | 失败任务 ID |
|---:|---:|---|---:|---:|---:|---|---:|---:|---|
| r1 | 421.028 | true | 1.0000 | 64 | 5.0 | false | 0 | 0 | 无 |
| r2 | 385.586 | false | 0.9219 | 59 | 4.6861 | false | 0 | 0 | `data-structures-04`, `cli-tool-06`, `cli-tool-07`, `cli-tool-08`, `log-summary` |
| r3 | 400.206 | false | 0.9844 | 63 | 4.9895 | false | 0 | 0 | `data-processing-03` |
| r4 | 438.596 | true | 1.0000 | 64 | 5.0 | false | 0 | 0 | 无 |
| r5 | 430.392 | false | 0.9688 | 62 | 4.9805 | false | 0 | 0 | `json-to-env`, `data-structures-04` |

独立复算汇总：

- wall_s 明细 `[421.028, 385.586, 400.206, 438.596, 430.392]`，总和 2075.808s，均值 **415.1616（报告写 415.162）**，中位数 **421.028**，范围 **385.586–438.596**，样本标准差 21.874s。
- complete **2/5**（r1、r4）；completeness 均值 **0.97502（写 0.975）**；累计 **312/320**；mean quality **4.93122**。
- 失败实例 8 个 / 7 个唯一任务 ID（`data-structures-04` 在 r2、r5 重复失败）；均为任务验证失败类别，不是超时/harness/API 失败。
- `timed_out` 0/5；`returncode` 全 0；`run_error` 全 null；`stderr.log` 5/5 为 0 bytes；stdout/stderr 中 `proxy`、`model_not_found`、`Harness rejected` 命中数均为 0；未发现 proxy 404 错误。
- `result.json` 与 `summary.json` 的 wall/complete/completeness/tasks/quality/rc/run_error 逐项一致；`ops/aihub-openworker-30m/comparison.json`、`REPORT.md` 的逐次与汇总数字经独立复算全部一致。
- 旧结果（`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/openworker/`）保留且未被覆盖：rc=1 5/5，wall 6.197–7.347s，stderr 均 101 bytes，内容为 `owteams-cli failed: Harness rejected the request...`。
- **旧故障证据边界**：旧目录/日志中只保留了上述 harness rejection stderr；未在旧 openworker 产物中检出 `model_not_found` 或 `proxy` 字样。将旧故障归因为“80KB 长 prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）”与 `owteams_shim.py` 修复后 5/5 rc=0 的行为一致，但旧 stderr 本身没有直接记录 prompt-size 限制；“proxy 报 model_not_found”属于旧报告的无证据扩写，应删除或明确更正。

### 1.2 Soft Skills 10m A/B

完成标记：`/tmp/skills_10m_done` = `skills 10m pilot done; A k=5; B k=1 (stopped after r1 due time); generated 2026-12-23 21:08 +08:00`。  
原始结果：`/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/{A_base,A_skill,B_base,B_skill}/10m/r*/pi/result.json`。

配置/样本核对：

- 12 个有效 `result.json`：`A_base` 5、`A_skill` 5、`B_base` 1、`B_skill` 1；每个均含 24 个唯一 `task_id`、全部 passed、`tasks_passed=24/24`、`completeness=1.0`、`quality_mean=5.0`、`run_error=null`、stderr 0 bytes。
- `B_base/10m/r2`、`B_skill/10m/r2` 仅有部分目录（无 `result.json`、无 `verify/`），未纳入统计，未补造；审计时无残留实验进程。
- 四条件均 `tier=10m`、`cap_s/global_cap_s=600.0`、`tasks_planned=24`、arm=`pi`；`result.json` 与 `summary.json` 的 wall/complete/completeness/tasks/quality/timed_out/rc/run_error 逐项一致。
- `baseline` 无 `SKILL.md`、prompt 无 skill 前缀、`skill_file/skill_sha256=null`；skill 条件有 `SKILL.md`、prompt 有通用 soft-skill 前缀，去前缀后 prompt body 与对应 baseline 逐字节一致（A core sha 前缀 `ef7015a578e7`，B core sha 前缀 `ee96a326e545`）。
- `pack.md` 实际 sha256 = `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`（4266 bytes），与 `A_skill`/`B_skill` 的 `result.json`、`summary.json`、`SKILL.md` 及日志 `SKILL_LOADED` 完全一致。`A` 与 `B` 的 24 个 task_id 集合相同但任务内容不同（held-out 内容变体，不是未见任务家族）。

| 条件 | n | 严格 complete | wall_s 明细 | 均值 | 中位数 | 样本 SD | completeness | timed_out / rc |
|---|---:|---:|---|---:|---:|---:|---:|---|
| A_base | 5 | 5/5 | 229.165, 195.585, 286.646, 275.066, 245.047 | 246.3018 | 245.047 | 36.478 | 1.0 | 0 / 全 0 |
| A_skill | 5 | 5/5 | 198.318, 251.584, 242.169, 256.353, 236.138 | 236.9124 | 242.169 | 22.973 | 1.0 | 0 / 全 0 |
| B_base | 1 | 0/1 | 600.079（cap 右删失） | 600.079 | 600.079 | — | 1.0（24/24） | 1（rc=-9） |
| B_skill | 1 | 1/1 | 488.662 | 488.662 | 488.662 | — | 1.0（24/24） | 0（rc=0） |

独立复算差异：

- A：均值差（skill − base）= **−9.3894s（报告 −9.39s）**，百分比 **−3.812%（写 −3.8%）**；逐 repeat 配对差 `[-30.847, +55.999, -44.477, -18.713, -8.909]`s（4 次 skill 更快、1 次更慢，方向按 skill − base）；配对差均值 −9.3894s、SD 38.905s、t≈−0.540（df=4），95% t 区间约 **[−57.7, +38.9]s**，跨 0，**无可确认统计收益**。
- B：表观差 **−111.417s / −18.567%（写 −18.6%）**，仅 n=1；`B_base` 为 cap 右删失进程墙钟（≥600.079s，`timed_out=true`、`rc=-9`、strict complete=false，kill 后 verifier 仍 24/24 通过）；只能作方向性参考，不能当精确效应量，也不能把 complete 0/1 vs 1/1 解释为任务通过率差异。
- `compare_skills.py` 重新运行输出的 JSON 与 `ops/aihub-skills/comparison-10m.json` 完全一致；但该 JSON 未包含 `timed_out`/`censored`/`returncode` 字段，脱离报告单独引用有误读风险。

反死记硬背独立扫描（仅打印计数，不输出 hidden 内容）：

- `skills/` 6 文件合计 **61 行 / 8253 bytes**，各文件 sha256 与 `SKILL_AUDIT.md` 一致，`pack.md` 含全部原子文件非空行。
- 对两 bank 全部 task_id 扫描 0 命中；无两位以上数字、无代码块/反引号、无 URL、无 task-like 片段（`log-summary`/`bugfix-` 等）；`hidden`/`fixture` 仅出现在禁止猜测/禁止修改的防御性语句中。结论：无反背题/答案泄漏，与 `SKILL_AUDIT.md` PASS 一致。

### 1.3 共享证据与校验

| 检查项 | 结果 |
|---|---|
| `/hf3fs-jd/shared/aihub/aihub-openworker-30m-20261223/` | 27 文件：5 result + 5 summary + comparison.json + report.md + 4 runner + 11 logs；与来源结果/logs 及 repo REPORT/comparison 逐字节一致 |
| `/hf3fs-jd/shared/aihub/aihub-skills-20261223/` | 12 文件：README、analysis.json、compare_skills.py、comparison-10m.json、RESULTS_10M.md、SKILL_AUDIT.md、6 个 skills 文件；关键文件与 repo 逐字节一致 |
| `manifests/SHA256SUMS` | 833 条，`sha256sum -c` **833/833 OK，0 FAILED**；包含两个新目录全部 39 文件 |
| 共享根指纹（实测） | README `39f648de…`、MANIFEST `ca2d25da…`、SHA256SUMS `d74c3f68…`，与打包记录一致 |
| 权限/属主 | 共享根 root:root 555、根文件 444；新目录 mch:mch 555、新文件 mch:mch 444；只读 |
| 敏感内容边界 | 新目录无 `home/`、`workspace/`、`*.env`、`*key*`/`*token*` 文件名；基本 key/private-key/Authorization 模式扫描 0 文件命中；未打印任何密钥 |

## 2. 矛盾 / 缺口（按严重度）

> 说明：审计期间观察到其他 worker 并发更新（`roadmap`、`results` 导航、`data-sharing` 新目录条目、repo `README.md` 等已修正）；以下为 21:38–21:40 快照仍存在的问题。修复后需重新跑链接/生成/校验清单。

### 2.1 阻塞项（发布前必须修正）

| # | 位置 | 问题 | 影响/建议 |
|---|---|---|---|
| B1 | `/hf3fs-jd/shared/aihub/README.md:36`、`MANIFEST.json` 中 `aihub-harness-30m-20261223` 的 note、共享旧目录 `aihub-harness-30m-20261223/README.md:8,21` 与 `report.md:21,35` | 仍把 openworker 5/5 rc=1 写成当前“基础设施/proxy 失败（proxy `model_not_found`、不排名）”，未标注为历史 pre-fix 记录与根因更正（长 prompt 被 harness 拒绝、非 ModelHub API 故障），且未指向修复后新目录；与同文件新增的 `aihub-openworker-30m-20261223` 条目矛盾 | 直接导致共享证据叙述自相矛盾。应保留旧失败历史但更正根因/标注 pre-fix，并指向新目录；更新 `MANIFEST.json` 与 `SHA256SUMS` 后重新校验 |
| B2 | `ops/opensource-deploy/ai-content/aihub/architecture/benchmark/index.md:4,24,37,38,60-61` | 表已加 openworker 行，但正文仍称 `opencode` 均值最低（518.02s，已被 openworker 415.16s 超过）；数据说明仍写旧根“35 次整档交付”且未区分旧根 6 臂 30 run + 旧 openworker 5 失败历史 vs 新根 openworker 5 run；失败列表未含 openworker 8 个失败题次；复现/限制未披露 prompt fallback 与单独补跑；description 未更新 | 与 results 页和原始数据直接矛盾；必须同步修正结论、数据来源、失败统计、限制与复现，生成后重跑 `--check` |
| B3 | `ops/opensource-deploy/ai-content/aihub/data-sharing/index.md:30` | 新目录已加入，但 `aihub-harness-30m-20261223/` 条目仍写 openworker 5/5 基础设施/proxy 失败（`model_not_found`，非能力失败、不排名），未标历史 pre-fix 更正；且未写新目录的样本量限制（B k=1/base 截尾、openworker 2/5 完整） | 与共享根 README/新共享目录不一致；需改为历史 pre-fix + 指向新目录，并补限制说明 |
| B4 | `ops/aihub-orthogonal/report.md:17,23,28,37` | 顶部“后续更新”摘要已给出新数字，但正文主表仍是旧 openworker 失败行（无修复后行）、§4 仍称 openworker 基础设施/proxy 失败且“proxy 报 model_not_found”、结论仍写 `opencode 518.02` 最低；未更新证据清单和数据根 | 内部报告正文与头部摘要、原始新数据直接矛盾；需补修复后 openworker 行/数据根/fallback 披露，旧失败仅作历史且根因更正 |
| B5 | `/hf3fs-jd/shared/aihub/aihub-skills-20261223/README.md` | 共享内 README 是旧版（sha `0787f7ae…`）：仍写 openworker 5/5 “proxy/基础设施失败”（line 17）、`RESULTS.md` 不存在（line 33）、指标“k=5 全部纳入”（line 32）与 B 实际 k=1 不符、`held-out 题库` 表述过宽（line 10）；repo `ops/aihub-skills/README.md` 已在 21:38 部分修正（sha `31dfb024…`），但共享副本未同步。且 repo README line 32/10 仍有“k=5 全部纳入”“held-out 题库”旧措辞 | 共享包发布内容与最新 repo 文档不一致；应同步修正后的 README（含 B k=1、A k=5、held-out 内容变体）并重算共享 `SHA256SUMS` |
| B6 | `docs/opensource/` 生成物与 `ops/opensource-deploy/aihub-page-changelog.json` | `gen_ai_pages.py --check` 快照为 `STALE pages=138 stale=8`；`docs/opensource/aihub/evaluation/skills/index.html` 尚不存在；changelog 仅新增 skills 页 v1，被改动的首页/results/benchmark/harness/standards/data-sharing/roadmap 未补本版本条目 | 页面草稿不能直接发布；需在修正后执行生成、补 changelog 条目、确认 `--check` PASS、A4 ≤2 页及链接可解析 |

### 2.2 非阻塞但建议发布前修正

| # | 位置 | 问题 | 建议 |
|---|---|---|---|
| M1 | `ops/opensource-deploy/ai-content/aihub/results/index.md:37,41,48-53` | 表/结论数值已正确；但 §3 仅写均值/2/5/0.975，缺 5 次明细、rc=0/stderr 空/无 proxy 404 事实；§4 只链接 `ops/aihub-project/report.md`，未写 Soft Skills 10m A/B 摘要；§6 仍只列旧数据根，未列 openworker 新根与 skills 10m 数据根；限制未写单独补跑/prompt fallback | 补齐新数据根、skills 诊断摘要与链接、fallback 披露；避免读者从旧根找不到当前 openworker 数据 |
| M2 | `ops/opensource-deploy/ai-content/aihub/evaluation/harness/index.md:14,16` | 结果行已改 415.16s/2/5；但“7 臂同项目包/工具链/模型/版本/cap”未披露 openworker 修复后是单独同协议补跑（非原 7 臂同轮并发）且 prompt 投递为短指针 + `PROJECT_TASKS.md`；无修复细节/证据链接 | 补 fallback/单独补跑披露；明确不宣称 SOTA（openworker 均值最低但 2/5 完整，4/5 完整臂中 pi 最低） |
| M3 | `ops/opensource-deploy/ai-content/aihub/standards/index.md:28,30` | “当前状态”仍只列旧 harness 30m 数据根/结束条件，未列 openworker 修复后独立根与 skills 10m 数据；Soft-skill 行只写 A -3.8%，未写 B k=1 且 B_base 600s 右删失、A 同源 in-sample、10m 仅诊断 | 补两个 30m 数据根与 summary 条件；补 B 样本/删失与 10m 诊断限制 |
| M4 | `ops/aihub-skills/RESULTS_10M.md:38,16,65` | line 38 “4 次为正收益、1 次为负收益”符号方向易误读（实际 4 次 skill 更快、1 次更慢）；line 16 未写 `wall_s` 不含 kill 后 verifier 时间；line 65“真实无 cap 耗时 ≥600.079s”应更精确为进程墙钟右删失、任务全通过时刻未单独记录 | 按 `RESULTS_REVIEW.md` 修正措辞；数值无需重算 |
| M5 | `ops/aihub-skills/comparison-10m.json`、`compare_skills.py` | JSON 无 `timed_out`/`returncode`/`censored` 字段；脚本 glob 同时匹配 10m/30m，配对按索引截断且 `skill_sha` 只取首 run；单独引用 B_delta.pct=-18.6 可能忽略 n=1/删失 | 增加删失字段/校验，或强制随报告限制条款一并引用；修复脚本健壮性 |
| M6 | `ops/aihub-skills/README.md:10,32` | 仍写“held-out 题库”与“k=5 全部纳入”（B 实际 k=1）；`analysis.json`/日志结论仍是旧 30m 六臂基线（openworker 旧失败），未标注为 pre-fix 快照 | 改称“同 task_id 集合的 held-out 内容变体”，指标处注明 A k=5、B k=1；给 `analysis.json` 标明历史快照 |
| M7 | `ops/aihub-skills/EXPERIMENT_AUDIT.md`、`RESULTS_REVIEW.md` | 审计文档自身有轻微过期指认（EXPERIMENT_AUDIT 称 README 未体现 B k=1，但当时/当前 line 31 已有 k=1）；`SOTA_CHECKS.md` line 26/README 等仍写共享未发布（已发布） | 这些是工作草稿，不应作为对外发布物；发布前同步或移出公开范围 |
| M8 | `/hf3fs-jd/shared/aihub/README.md:55` | 写“原始 runs/ 与 OpenWorker 运行产物未逐一哈希”，但本次新 openworker 5 run 与新 skills 全部 39 文件已纳入 SHA256SUMS；且共享 skills README 旧版含 `RESULTS.md` 不存在引用 | 精确描述覆盖范围；共享内文档同步后再跑 833 条校验 |
| M9 | `ops/aihub-skills/30M_EXPERIMENT.md` | 30m skill 实验仍未运行（`/tmp/skills_30m_done` 与数据目录均不存在）；文件仍保持待补状态，这本身准确，但不可被页面误写成已有 30m skill 结论 | 保持“无 30m skill 结果/不得外推”的声明；若发布需确认无任何页面把 10m 结果写成 30m 主档结论 |

## 3. 限制（发布时必须同时携带）

### OpenWorker 30m
1. **非同一轮 7 臂并发**：修复后 openworker 为单独单臂顺序补跑（5 次，2026-12-23 20:53–21:31 +08:00），原 6 臂在 13:16–15:20 运行；存在时间漂移/机器与 API 负载差异，不是原 7 臂同轮公平并发。
2. **Prompt 投递方式差异**：因长 prompt 被 harness 拒绝，openworker 实际收到 297 bytes 短指针 + workspace `PROJECT_TASKS.md`（80,805 bytes 与原 prompt 逐字节一致）；其余 6 臂直接接收完整 prompt。任务/模型/题库/verifier/cap 未变，但这是 prompt 投递兼容处理，比较时必须披露。
3. **不能宣称 SOTA**：openworker 均值最低（415.16s）但完整仅 2/5；4/5 完整臂中 pi 850.58s 最低；dsh 1 次超时右删失；k=5、单 bank-A、64 题嵌套在单项目交付内，不是 64 个独立耗时样本，不能做显著性/跨题库结论。
4. **失败性质**：r2/r3/r5 共 8 题次任务验证失败，不是基础设施/超时失败；但测试质量/全内容通过率低于 pi 等 4/5 完整臂。
5. **旧故障证据限制**：旧失败只保留 harness rejection stderr（101 bytes），未见 proxy/model_not_found 记录；“80KB prompt 被拒绝”由修复结果与 trace 一致性支持，但旧日志没有直接记录该限制；旧报告中的 `model_not_found` 说法不应继续引用。
6. 共享快照按设计不含 `home/`、`workspace/`、`prompt.txt` 与 verifier 快照，无法从共享单独复现 prompt 落盘；需回来源数据目录。

### Soft Skills 10m
1. **10m 仅诊断档**：24 题=单项目、cap 600s，与正式主档 30m（64 题、cap 1800s）口径不同，不能外推 30m 主档结论；30m skill 实验尚未运行。
2. **样本量小**：A 每条件 k=5；B 每条件仅 k=1（计划 k=5，B 在 r1 后因时间停止；r2 部分目录无 result，排除且不补造）。无随机化、无显著性检验。
3. **A 为同源 in-sample**：skill 由 30m bank-A 日志提炼，bank-A 结果有污染/过拟合风险；B 与 A task_id 集合相同、内容不同，是 held-out 内容变体而非未见任务家族。
4. **A 结果不确定**：均值 −9.39s/−3.8%，配对 4 快 1 慢（一次 +55.999s），配对差 SD 38.9s，95% t 区间跨 0；与噪声同量级，结论只能写“无可确认收益/需更多重复”。
5. **B_base 右删失**：600.079s 是 cap 超时墙钟（`timed_out=true`、rc=-9、strict complete=false），任务全通过时刻未单独记录；kill 后 verifier 仍 24/24 通过。−111.417s/−18.6% 为删失下单次表观差，不能当精确效应量，可能混合“收尾/退出时机”差异。
6. **质量饱和**：全部 12 个有效 run 均 24/24、quality 5.0，无法检验通过率/质量影响；四条件并发共享机器/模型服务负载，A 两条件 repeat 非严格同步配对。
7. **反背题通过但非效果证明**：skill 文本无任务 ID/答案/hidden 断言，PASS 只说明未泄漏，不代表 skill 有稳定收益。

## 4. 是否可发布

- **原始数据与诊断证据（openworker 30m 新结果、skills 10m 结果及共享证据目录）**：**可发布**，作为“技术/内部诊断证据”，必须同时携带第 3 节全部限制；不得写成“openworker SOTA/全面领先”或“skill 已证明显著收益/可外推 30m”。
- **共享只读证据包本身**：**可发布**（文件数、SHA256SUMS 833/833 OK、权限、无 home/密钥均通过）；但共享内旧目录说明与 skills README 需按 B1/B5 更新并重算校验后再作为完整共享说明发布。
- **当前 report/共享/pages 草稿整体**：**不可直接全量发布**。阻塞点为 B1–B6（旧 proxy/model_not_found 口径残留于共享/MANIFEST/benchmark/data-sharing/orthogonal report；共享 skills README 旧版；页面生成物 STALE=8 且缺 skills 生成页与 changelog 更新）。完成 B1–B6 修复、同步共享校验、重新生成页面并 `gen_ai_pages.py --check` PASS 后，可转为“有条件可发布”；M1–M9 建议同批修正。

### 发布前最小验收清单

- [ ] 共享旧 `aihub-harness-30m-20261223` 的 README/report、共享根 README line 36、MANIFEST note 统一为“历史 pre-fix；根因更正为长 prompt 被 harness 拒绝，非 ModelHub API 故障；修复后见 `aihub-openworker-30m-20261223/`”；重算共享 `SHA256SUMS` 并 `sha256sum -c` 全 OK。
- [ ] 共享 `aihub-skills-20261223/README.md` 同步最新 repo README（包含 B k=1、RESULTS_10M.md 等）并重算校验。
- [ ] 修正 benchmark 页“opencode 均值最低”、数据根/失败统计/fallback 披露；修正 data-sharing 页旧 openworker 描述；修正 orthogonal report 正文；补齐 results/harness/standards 的新数据根、fallback/单独补跑披露与 skills 限制。
- [ ] 补 `aihub-page-changelog.json` 条目；`gen_ai_pages.py --write` 后 `--check` PASS；确认新 skills 页生成且链接可达。
- [ ] 对外文案统一：openworker 415.16s/2/5/0.975、旧失败仅历史且非 ModelHub API 故障；skills 仅 10m 诊断，A −3.8% 无可确认收益，B k=1 且 base cap 右删失，30m skill 尚无结果，无 SOTA/显著性/跨档外推声明。
