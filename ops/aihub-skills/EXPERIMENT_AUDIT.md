# Skill 注入 10m A/B 实验独立审计（2026-12-23）

## 结论摘要

- **总评：通过（PASS，有非阻塞文档/脚本改进项）。** 未发现阻塞性实验设计缺陷、答案泄漏、模型/harness/题库/cap 不一致、或伪造/补造样本。
- **baseline 与 skill 两个条件的实际运行差异确实只有 skill 注入**：命令行、模型、harness、bank、任务集、cap、planned repeats、home 配置均一致；prompt 只差 38 行通用 skill 前缀，且运行目录只多出 `SKILL.md`。
- **实际样本量**：A 每组 k=5；B 每组仅 k=1（r2 只有部分目录、无 `result.json`，已排除）。共 12 个有效 `result.json`，全部 24/24 通过、`completeness=1.0`、`quality_mean=5.0`。
- **均值差计算正确**：独立复算与 `comparison-10m.json`、`RESULTS_10M.md` 一致（A：-9.39s / -3.8%；B：-111.417s / -18.6%，但 B 是 n=1 且 baseline 在 cap 处超时右删失）。
- **未过度声明**：`RESULTS_10M.md` 已明确样本量、B 仅 k=1、B_base 删失、A in-sample、10m 诊断档、质量饱和、无可确认统计收益；未宣称显著性或稳定加速。
- **发现问题**：均为低/中风险文档或脚本健壮性问题（详见「问题清单」）：`README.md` 仍有旧口径/失效文件名/过时 openworker 根因；`comparison-10m.json` 未结构化记录 `timed_out`/删失标记；`compare_skills.py` 对缺失 repeat 的配对和 10m/30m 混目录不够防御；B 为同任务 ID 的内容变体而非未见任务家族，且仅 1 次重复。

---

## 审计范围与证据

- 数据目录：`/hf3fs-jd/data/tmp/aihub-skills-10m-20261223`
- 完成标记：`/tmp/skills_10m_done`，内容：`skills 10m pilot done; A k=5; B k=1 (stopped after r1 due time); generated 2026-12-23 21:08 +08:00`
- 四个实际启动命令（来自运行中进程命令行，均 `--tier 10m --arms pi --repeats 5`）：
  - `A_base`：`--data-dir .../aihub-30m-banks-20261222/bank-A --out-root .../A_base --tier 10m --arms pi --repeats 5`
  - `A_skill`：同上，`--out-root .../A_skill`，额外 `--skill-file /home/mch/ai_hub/ops/aihub-skills/skills/pack.md`
  - `B_base`：`--data-dir .../bank-B --out-root .../B_base --tier 10m --arms pi --repeats 5`
  - `B_skill`：同上，`--out-root .../B_skill`，额外同一 `--skill-file`
- 审计对象：四条件 `result.json` / `summary.json` / `prompt.txt` / `SKILL.md` / `stdout.log` / `stderr.log`、`run_project.py`、`run_sixarm.py`、`compare_skills.py`、`analyze_logs.py`、`README.md`、`RESULTS_10M.md`、`comparison-10m.json`、`SKILL_AUDIT.md`、`skills/`。
- 本审计只读；未读取、未引用 hidden 测试内容；未修改 `skills/` 或其他 worker/root 文件。本文件为唯一写入产物。

---

## 逐项核查

### 1. baseline 与 skill 是否只差 skill 注入 —— 通过

| 核查项 | 结果 | 证据 |
|---|---|---|
| 命令行一致性 | 通过 | 四条件仅 `--out-root`、`--data-dir`（A/B 之分）与 skill 条件的 `--skill-file` 不同；`run_project.py` 中 `SKILL_TEXT` 只影响 prompt 前缀与写出 `SKILL.md`，不改变任务/verifier/模型/cap。 |
| prompt 差异 | 通过 | A：`diff` 只有 `0a1,38`（新增 skill 前缀），core sha 全为 `ef7015a578e7`；B：`diff` 只有 `0a1,38`，core sha 全为 `ee96a326e545`。A 的 5 个 repeat 之间、B 的 r1/r2 prompt core 分别完全一致；同 repeat 的 base core 与 skill 去前缀后逐字节相同。 |
| prompt 注入内容 | 通过 | `A_skill`/`B_skill` prompt 均包含完整 `pack.md` 正文，且以「## Soft-skill guidance…」前缀开始；`A_base`/`B_base` 无此前缀。A 长度 29928 → 34438 bytes，B 41976 → 46486 bytes。 |
| `SKILL.md` | 通过 | 所有 skill run 目录（含 B r2 部分目录）存在 `SKILL.md`，sha256 均为 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`（4266 bytes），与实际 `pack.md` 一致；所有 baseline run 均无 `SKILL.md`。 |
| 运行环境配置文件 | 通过 | 各 run 的 `home/.pi/agent/models.json` 去掉 `apiKey` 后归一化内容哈希全部为 `cb9f5afc7342`（同 baseUrl、同模型、同配置，且均含 key 字段）；未打印任何密钥。 |
| harness 版本 | 通过 | 全部完成的 run 的 `stdout.log` 首个 `session` 事件均 `version=3`；`run_sixarm.py` 固定 `pi` 二进制路径，runner 代码同一份。 |
| `stderr.log` | 通过 | 12 个有效运行及 B 的两个部分 r2 目录 `stderr.log` 均为 0 bytes。 |

### 2. 模型 / harness / bank / cap / k 是否一致 —— 通过（B 实际 k=1，已披露）

- **模型**：`run_sixarm.py` 固定 `MODEL = 'deepseek-flash'`、`provider=modelhub`、`BASE_URL=https://llm.modelhub.online/v1`；`pi` 命令均为 `--mode json --no-session --thinking max --model deepseek-flash -p <prompt>`。
- **harness**：四条件均为 `pi`，同一 runner（`run_project.py`）与同一 `arm_command('pi', ...)`。
- **bank**：A 两条件均使用 `bank-A`；B 两条件均使用 `bank-B`；未混用。每个 bank 过滤后的 10m 任务均为同一 24 个 task_id，A/B 内部任务顺序各自一致。两 bank 的 24 个对应任务 prompt、fixture、hidden 测试目录内容均不同（独立哈希比较：24/24 prompt 不同、24/24 fixture 不同、24/24 hidden 目录不同），但 **task_id 集合相同**（见「问题清单」held-out 口径说明）。
- **cap**：四条件 `global_cap_s=600.0`，即 10m 档 600s；`summary.json` `cap_s=600.0` 一致。
- **k / repeats**：四个 runner 均以 `--repeats 5` 启动；实际 `result.json`：`A_base` 5、`A_skill` 5、`B_base` 1、`B_skill` 1。B 两条件均只完成 r1，且均存在 r2 部分目录（仅 `prompt.txt`/`baseline.json`/`stdout.log`/`stderr.log` 等，无 `result.json`、无 `verify/`），已确认未被纳入统计。baseline 与 skill 的实际样本数在各自 bank 内一致。
- **启动与并发**：四条件均在 20:45:36–20:45:39 左右同时启动；每个条件内部 repeat 串行推进，因此 A 两条件的 r1–r5 不是严格同步配对（例如 r2 A_base 20:49:41、A_skill 20:49:09），仅按 repeat 编号配对。B 的 r2 部分运行持续到 21:08 被停止，期间与 A 的 r3–r5 并发，可能带来共享负载，但两 A 条件处于同一外部负载环境。

### 3. skill_sha256 是否记录 —— 通过

- 实际 `pack.md` sha256：`c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`，4266 bytes。
- `A_skill` r1–r5 与 `B_skill` r1 的 `result.json`、`summary.json` 均记录：
  - `skill_file=/home/mch/ai_hub/ops/aihub-skills/skills/pack.md`
  - `skill_sha256=c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`
- `A_skill.log`、`B_skill.log` 首行 `SKILL_LOADED` 记录同一 sha 与 bytes=4266；全部 skill run 的 `SKILL.md` sha 与之一致。
- 所有 baseline 的 `result.json` / `summary.json` 均为 `skill_file=null`、`skill_sha256=null`；`A_base.log` / `B_base.log` 无 `SKILL_LOADED` 行。
- 逐 run 的 `summary.json` 与 `result.json` 在 wall/complete/completeness/tasks/quality/returncode/run_error/skill_sha 上全部一致（脚本核对无 mismatch）。

### 4. 是否泄漏 hidden / 任务答案 —— 通过

- 对 `skills/` 全部 6 个文件（4 个 global、`domains/checklists.md`、`pack.md`）检查：
  - 不包含任何 bank-A/bank-B 的 task_id（对两 bank 全量 task_id 扫描 0 命中）；
  - 不包含任何 hidden 测试文件名（对两 bank 共 125 个 hidden 文件名扫描 0 命中）；
  - 不包含两位以上数字、代码块、具体数据值、断言、期望输出、文件答案或逐题补丁；
  - 仅有的 `hidden checks` / `fixtures` 字样出现在「禁止猜测 hidden / 禁止修改 fixtures/tests」的防护性约束中，不构成泄漏；
  - 只列通用 domain 检查维度（algorithm/data-structures/bugfix/feature/migration/config-migration/data-processing/cli-tool），属于 README 允许的通用方法，不含题名或题号。
- 独立复核 `SKILL_AUDIT.md` 的结论一致：通过、低风险、必须删除/改写行 0。
- 运行工作区检查：四个条件 r1 的 `workspace/tasks` 下 24 个任务目录中均无 `hidden` 命名路径；hidden 测试由 verifier 从独立 `data_dir` 读取，未复制进交付工作区。skill 文本本身未要求修改任务/题库/verifier/模型/cap。
- 未在 `prompt.txt` 中注入 hidden 内容；base 与 skill 的 prompt 差异仅在通用 skill 前缀。

### 5. 样本数 / 超时 / 完整性 —— 通过（B_base 超时且仅 k=1）

有效结果共 12 个，全部 `tasks_planned=24`、`tasks_passed=24`、`tasks_passed/tasks_planned=24/24`、`completeness=1.0`、`quality_mean=5.0`、每份含 24 个唯一 task_id 记录；无逐题失败记录。

| 条件 | n | complete（严格） | timed_out | returncode | wall_s 明细 | mean wall_s | median wall_s | completeness |
|---|---:|---:|---|---:|---|---:|---:|---:|
| A_base | 5 | 5/5 | 0/5 | 全 0 | 229.165, 195.585, 286.646, 275.066, 245.047 | 246.302 | 245.047 | 1.0 |
| A_skill | 5 | 5/5 | 0/5 | 全 0 | 198.318, 251.584, 242.169, 256.353, 236.138 | 236.912 | 242.169 | 1.0 |
| B_base | 1 | 0/1 | 1/1 | -9 | 600.079 | 600.079（cap 右删失） | 600.079 | 1.0 |
| B_skill | 1 | 1/1 | 0/1 | 0 | 488.662 | 488.662 | 488.662 | 1.0 |

- `complete` 严格定义来自 `run_project.py`：`tasks_passed == tasks_planned and not timed_out and run_error is None and returncode == 0`。因此 B_base 虽然 `completeness=1.0`（kill 后对工作区验证仍 24/24 通过），但 `complete=false`、`returncode=-9`、`timed_out=true`。这是两个不同指标，`RESULTS_10M.md` 已明确区分，没有把 completeness 误报成 complete。
- B 的两个 r2 部分目录没有 `result.json`，未混入 12 个有效样本；`comparison-10m.json` 与 `RESULTS_10M.md` 的 n=1 与实际文件一致。
- `run_error` 全为 `null`；`stderr.log` 全空；未发现基础设施错误混入结果。

### 6. 均值差计算是否正确 —— 通过（数字正确；脚本有轻微健壮性问题）

独立用 `result.json` 复算：

- **A（k=5 vs 5）**
  - mean：base `246.3018` → `246.302`；skill `236.9124` → `236.912`；**mean diff = -9.3894s ≈ -9.39s**；pct = `-3.812%` ≈ **-3.8%**。
  - median：base `245.047`、skill `242.169`，median diff `-2.878s`。
  - 样本标准差：base `36.478s`、skill `22.973s`；逐 repeat 差（skill-base）：`[-30.847, +55.999, -44.477, -18.713, -8.909]` s，与 `comparison-10m.json` `wall_pairs` 完全一致。
  - 统计视角：配对差均值 -9.39s，SD 38.90s，t≈-0.54（df=4），均值差 95% t 区间约 `[-57.7, +38.9] s`，包含 0；**不支持“有显著收益”**。`RESULTS_10M.md` 的「无可确认收益」表述正确。
- **B（k=1 vs 1）**
  - base `600.079`（cap 600s 右删失）、skill `488.662`；**mean diff = -111.417s**；pct = `-18.567%` ≈ **-18.6%**。与 `comparison-10m.json` 一致。
  - 但 n=1、无随机化、无方差估计、base 为删失观测，不能当精确效应量；`RESULTS_10M.md` 已如此限定。
- **脚本核对**：
  - `compare_skills.py` 读取 `10m/r*/pi/result.json` 与 `30m/r*/pi/result.json`，按 `(tier, repeat)` 排序后计算均值/中位数与按索引配对差；当前 A 的 5 个 repeat 完整对齐（r1–r5），B 双方都只有 r1，因此当前输出与独立复算一致。
  - 百分比差基于 `statistics.mean` 后再 `round(...,3)` 的值计算（轻微舍入前置），对当前结论无影响。
  - 结构化 JSON 未记录 `timed_out`/删失标记，见问题清单。

### 7. 是否过度声明 —— `RESULTS_10M.md` 通过；`README.md` 有旧口径

- `RESULTS_10M.md` 正确披露：A 仅 k=5、B 仅 k=1；B_base 超时右删失；A 为 in-sample；10m 为诊断档；四条件并发噪声；A 的 -3.8% 很小且单次反向差 +56s；质量完全饱和（24/24、quality=5.0）无法检验通过率/质量收益；不宣称显著性，不宣称 held-out 稳定加速。**未发现过度声明。**
- `SKILL_AUDIT.md` 未泄漏 hidden 内容，也明确不声称实验结果。
- 但 `README.md` 仍存在与最新事实/文件不一致的旧文字，虽属文档维护问题，不应作为结果页引用：
  1. 第 33 行写 `RESULTS.md`，实际不存在；实际结果文件是 `RESULTS_10M.md`。
  2. 第 31–32 行按设计口径写「24 题…k=5」「k=5 全部纳入」，但 B 实际仅 r1（k=1）；需指向 `RESULTS_10M.md` 说明实际样本不完整。
  3. 第 17 行「openworker 的 5/5 rc=1 属 proxy/基础设施失败」与已诊断根因不一致（背景：80KB 长 prompt 被 OpenWorker harness 拒绝，非 ModelHub API 故障；短 prompt + `PROJECT_TASKS.md` 回退已修复）。此条不直接影响 skills 10m 数值，但属于同目录文档中的错误归因。
  4. 第 10 行「held-out 题库验证（bank-B）」措辞偏宽：bank-B 与 bank-A 是相同的 24 个 task_id/类别集合（prompt、fixture、hidden 内容均不同）。应表述为「同任务族/同类别的内容变体（held-out 内容）」，避免被理解为未见任务家族的泛化验证。

---

## 问题清单（按风险排序）

| # | 严重度 | 位置 | 问题 | 影响 | 建议 |
|---|---|---|---|---|---|
| 1 | 中（文档） | `README.md:17,31-33` | README 仍写 `RESULTS.md`（不存在）、B 未体现 k=1、openworker 根因为 proxy/基础设施失败；`held-out 题库` 易被理解为未见任务族 | 若结果页/共享包直接引用 README，会造成过期或过度概括口径 | 将结果引用改为 `RESULTS_10M.md`；设计处注明 B 实际 k=1；按新诊断更正 openworker 归因；held-out 表述改为「held-out 内容变体（同 task_id 集合）」 |
| 2 | 低（脚本/产物） | `comparison-10m.json` / `compare_skills.py` | JSON 未包含 `timed_out`、`returncode`、`censored` 标记；仅看 JSON 的 `B_delta.pct=-18.6` 可能忽略 n=1 且 base 删失 | 机器读取/页面自动汇总时可能误读为等价观测 | 在 compare 脚本输出中增加 `timed_out`/`censored`/`n`/每条件超时数，或在结果页强制引用 `RESULTS_10M.md` 限制条款 |
| 3 | 低（脚本健壮性） | `compare_skills.py:8,24` | `load()` 同时 glob `10m` 与 `30m`；配对差只按排序后索引截断到 `min(len)`，若某条件缺 repeat 或混入 30m 会静默错配/混算 | 当前数据未触发（A 完整 r1–r5、B 双方仅 r1），未来复用有风险 | 明确指定 `--tier 10m` 或按 `(tier,repeat)` 建字典对齐；样本不齐时拒绝配对或显式标注 |
| 4 | 低（解释） | `RESULTS_10M.md:65` | 「真实无 cap 耗时 ≥ 600.079s」严格说只对「进程退出耗时」成立；B_base 在 600s 被 kill 后验证仍 24/24，24 题全部通过的时刻可能早于 600s，未记录 | 读者可能把右删失值当成唯一的时间下界，忽略任务完成时刻可能更早 | 改为「进程墙钟被 cap 右删失（≥600s）；任务全部通过的时刻未单独记录」 |
| 5 | 低（设计/外推） | B 组 / 全部结果 | B 每组仅 k=1 且 base 超时；B 与 A task_id 集合相同（内容变体）；A 为 in-sample；10m 质量饱和；四条件并发且 B r2 部分进程与 A r3–r5 并发 | 只能作为小样本方向性诊断，不能推断统计显著、稳定加速或跨任务族泛化；也不能直接外推 30m 主档 | 保持当前限制表述；若要宣称收益需在 bank-B 补齐 k（如至少 3–5，最好预注册）并增加独立/随机化运行；结果页只写「未见显著/需更多样本」 |
| 6 | 低（文档表述） | `RESULTS_10M.md:38` | 「5 次中 4 次为正收益、1 次为负收益」中「正收益」对应负的 skill-base 差，符号方向易误读 | 不影响计算，但可能被断章取义 | 改为「4 次 skill 更快、1 次 skill 更慢」或明确「收益 = base - skill」 |

---

## 最终结论

1. **实验执行层面可信**：baseline 与 skill 的唯一受控差异是 skill 注入；模型（deepseek-flash / ModelHub）、harness（pi）、bank（A/A、B/B）、24 题任务集、cap=600s、planned k=5 一致；`skill_sha256` 在实际文件、prompt 注入、`SKILL.md`、result/summary/log 中可核对且一致；skill 文本无 hidden/答案泄漏。
2. **数值层面正确但样本不足**：A 的 -9.39s（-3.8%）在 k=5 且波动 SD≈36–39s 下不足以确认收益；B 的 -111.417s（-18.6%）基于 n=1 且 baseline 右删失，只能作方向性观察。`RESULTS_10M.md` 的限制披露充分，没有过度声明。
3. **需要修正的是文档与脚本健壮性而非数据**：优先更新 `README.md` 的失效文件名、B 实际 k=1、openworker 根因和 held-out 措辞；其次给 `comparison-10m.json`/`compare_skills.py` 增加删失与 tier/配对防护；必要时把 `RESULTS_10M.md` 两处措辞改精确。无需重算当前数字，无需伪造/补跑 B r2 结果。
