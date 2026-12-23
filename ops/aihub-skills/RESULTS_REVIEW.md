# 10m skill 实验结果独立复核（RESULTS_REVIEW）

复核日期：2026-12-23  
复核范围：`RESULTS_10M.md`、`EXPERIMENT_AUDIT.md`、`SKILL_AUDIT.md`、`comparison-10m.json`，并只读抽查 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223` 原始 `result.json` / `summary.json` / `prompt.txt` / `SKILL.md` / 日志及 `skills/`。  
写入范围：仅本文件；未 commit/push，未修改其他文件，未打印任何密钥。

## 一、总体结论

**结论：数据和主要结论可对外发布，但属于「小样本诊断报告」而非「skill 收益证明」。** 建议对外发布前做 2–3 处非阻塞文字精确化，并对公开渠道版本脱敏内部绝对路径；若单独发布 `comparison-10m.json`，应先补充删失/超时标记，避免脱离报告被误读。

- 12 个有效 `result.json` 的样本量、逐题记录、耗时、完整性、质量分、`complete` 标志均与 `RESULTS_10M.md` 和 `comparison-10m.json` 一致。
- 独立复算的均值差、中位数差、逐 repeat 配对差及百分比与报告一致；A 组差值很小且 95% t 置信区间跨 0，B 组仅 n=1 且 baseline 被 cap 右删失。
- `RESULTS_10M.md` 已披露样本不足、B_base 右删失、A in-sample、10m 诊断档、并发噪声、质量饱和，**未发现过度声明**。
- 未发现答案/hidden 泄漏、伪造样本或模型/harness/cap 混用。skill 注入内容、sha256 与运行记录可核对一致。
- 需修正的主要是措辞精确性、机器可读 JSON 的删失标记、比较脚本健壮性，以及 `README.md` / `EXPERIMENT_AUDIT.md` 中的少量过期表述；均不改变当前数值结论。

## 二、独立数值复核

从原始 `result.json` 逐个读取并复算：

| 条件 | 有效 n | strict complete | 均值 wall_s | 中位数 wall_s | 样本标准差 | 范围 | completeness | timed_out |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| A_base | 5 | 5/5 | 246.3018 | 245.047 | 36.478 | 195.585–286.646 | 1.0 | 0/5 |
| A_skill | 5 | 5/5 | 236.9124 | 242.169 | 22.973 | 198.318–256.353 | 1.0 | 0/5 |
| B_base | 1 | 0/1 | 600.079（cap 右删失） | 600.079 | — | — | 1.0 | 1/1 |
| B_skill | 1 | 1/1 | 488.662 | 488.662 | — | — | 1.0 | 0/1 |

- **A 组**：均值差精确值 `-9.3894s`（报告/JSON `-9.39s`，系先在 3 位小数均值上相减得到的 `-9.390s`，差异 <1ms）；百分比差精确 `-3.812%`（报告 `-3.8%`）。逐 repeat 差 `[-30.847, +55.999, -44.477, -18.713, -8.909]s` 与 `comparison-10m.json` 完全一致。配对差均值 `-9.3894s`、样本标准差 `38.905s`、`t≈-0.540`（df=4），95% t 区间约 `[-57.7, +38.9]s`，包含 0，不支持「显著收益」。
- **B 组**：均值差 `-111.417s`，百分比 `-18.567%`（报告/JSON `-18.6%`）。`B_base` `timed_out=true`、`returncode=-9`、`complete=false`，但 kill 后独立 verifier 仍判定 24/24 通过。
- **样本与逐题记录**：12 个有效 `result.json` 每个都含 24 条唯一 `task_id` 记录，`passed=true`、`quality_score=5.0`、`reasons=[]`，`tasks_passed=24/24`、`quality_mean=5.0`；全部 `run_error=null`、`stderr.log` 为 0 字节。`complete` 均符合 runner 定义 `passed == planned and not timed_out and run_error is None and returncode == 0`。
- **B 的 r2 部分目录**：`B_base/10m/r2` 与 `B_skill/10m/r2` 均无 `result.json`、无 `verify/`，未混入 12 个有效样本；与报告一致。`B_skill` r2 有 `SKILL.md`，`B_base` r2 无。
- **summary/result 一致性**：逐 run 核对，`summary.json` 的 `arms.pi` 与 `result.json` 在 wall/complete/completeness/tasks/quality/timed_out/returncode/run_error 上全部一致；`skill_file`/`skill_sha256` 记录在 `summary.json` 顶层，与 `result.json` 一致（`arms.pi` 中不含这两个字段，属于结构差异，不是不一致）。

## 三、注入与可比性复核

- `skills/pack.md` 实际 sha256 为 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`（4266 bytes），与 `RESULTS_10M.md`、`SKILL_AUDIT.md`、所有 skill run 的 `result.json`/`summary.json` 顶层记录及 `SKILL.md` 完全一致。
- 6 个 skill 文件共 61 行、8253 bytes，各文件 sha256 与 `SKILL_AUDIT.md` 一致；`pack.md` 包含所有 4 个 global 与 domain checklist 的非空行；未发现题号、hidden 文件名、具体断言/数字、代码块或答案式内容。
- `A_skill`/`B_skill` prompt 均在 base prompt 前增加 4510 bytes 通用 soft-skill 前缀（去掉前缀后与 base 逐字节一致），前缀包含完整 `pack.md`；所有 skill run 有 `SKILL.md`，所有 baseline run 无 `SKILL.md`。
- bank-A 与 bank-B 的 64 个 `task_id` 集合相同；本次各取 24 个任务，对应 24/24 prompt、fixture、hidden 目录内容均不同。因此 B 是**同任务 ID/同类别的内容变体（held-out 内容）**，不是未见任务家族。`RESULTS_10M.md` 用「held-out 任务内容」表述准确；`README.md` 的「held-out 题库」措辞偏宽。
- 并发条件：四条件约同一时刻启动，各自 repeat 串行；A 的两条件 repeat 并非严格同步配对，B r2 部分运行也与 A 后续 repeat 重叠。报告按 repeat 编号配对并披露噪声，处理得当。

## 四、限制与是否过度声明

`RESULTS_10M.md` 的限制披露充分，**未过度声明**：

- 明确 A 仅 k=5、B 仅 k=1，且无随机化/置信区间/显著性检验；
- 明确 B_base 600.079s 是 cap 右删失值、严格 `complete=false`，-18.6% 只是表观差；
- 明确 A 为 in-sample、10m 为诊断档不能外推 30m 主档；
- 明确并发噪声、r2 反向差 +56s、A 的 -3.8% 与噪声同量级，结论为「无可确认收益/需更多重复」；
- 明确质量完全饱和，不能检验通过率/质量影响。

数值与措辞层面没有把 B 的 n=1 写成稳定加速，也没有把 completeness=1.0 与 strict complete 混淆。

## 五、需修正 / 建议改进点

### 非阻塞、建议对外发布前修正

1. **`RESULTS_10M.md:38` 符号方向易误读**：`[-30.847, +55.999, ...]` 是 `skill - base`，其中 4 个负数代表 skill 更快、1 个正数代表 skill 更慢；原文「4 次为正收益、1 次为负收益」未定义收益方向。建议改为「5 次中 4 次 skill 更快、1 次 skill 更慢（差值按 skill - base；收益按 base - skill）」。
2. **`RESULTS_10M.md:16` 明确 `wall_s` 不含 verifier**：代码在独立验证前记录 `wall_s`，即 `wall_s` 是 agent 进程墙钟，不含 kill 后逐题 verifier 时间。建议在指标定义处补一句，避免读者理解为含验证的端到端耗时。
3. **`RESULTS_10M.md:65` B_base 删失表述再精确**：`wall_s=600.079s` 证明 agent 进程在 cap 时仍存活，故无 cap 的进程墙钟 ≥600.079s；但 24 题全部通过的实际完成时刻未记录，可能早于 600s（kill 后 verifier 仍 24/24）。建议改为「进程墙钟被 cap 右删失（≥600.079s）；任务全部通过时刻未单独记录」，并提示该差异也可能部分反映「是否及时收尾/退出」而非纯编码速度。
4. **`comparison-10m.json` 不适合脱离报告单独发布**：结构中有 `n` 和 `complete`，但没有 `timed_out`、`returncode`、`censored` 字段；只读 `B_delta.pct=-18.6` 的自动汇总可能忽略 n=1 且 baseline 删失。建议增加每条件 `timed_out_count`/`censored` 标记，或明确要求必须连同 `RESULTS_10M.md` 的限制条款一起引用。
5. **公开渠道脱敏**：`RESULTS_10M.md` 含 `/hf3fs-jd/...`、`/home/mch/...`、`/tmp/...` 等内部绝对路径。未发现任何密钥或凭据（已对四份目标文件做密钥样式扫描，0 命中），但若发布到组织外，建议改为相对路径或脱敏。

### 低风险、当前结果不受影响

6. **`compare_skills.py` 健壮性**：`load()` 同时 glob `10m` 与 `30m`；配对差按排序后索引截断到 `min(len)`，缺少 repeat 时会静默错配；`skill_sha` 只取 `runs[0]`，未校验各 repeat 一致；百分比基于已舍入均值计算。当前 A r1–r5 对齐、B 双方仅 r1，输出正确；未来补跑或混档复用前应增加 tier 过滤、`(tier, repeat)` 对齐/缺失即报错及 sha 一致性校验。
7. **`README.md` 过期表述**：
   - 第 33 行引用不存在的 `RESULTS.md`，应改为 `RESULTS_10M.md`；
   - 第 32 行「k=5 全部纳入」与 B 实际 k=1 不符（第 31 行已正确说明 B 仅 r1，建议统一口径）；
   - 第 17 行 openworker「proxy/基础设施失败」与 `30M_EXPERIMENT.md`、`owteams_shim.py` 注释中的「长 prompt 被 harness 拒绝、非模型 API 故障」不一致，建议更正归因（该点不涉及本次 10m 数值）；
   - 第 10 行「held-out 题库」建议改为「同 task_id 集合的 held-out 内容变体」。
8. **`EXPERIMENT_AUDIT.md` 自身小瑕疵**：问题清单称 README「B 未体现 k=1」，但当前 README 第 31 行已写 B 实际 k=1；仅第 32 行「k=5 全部纳入」及第 33 行文件名等仍过期。若对外同时发布审计，建议修正该指认，避免审计与被审文档对不上。其余审计结论（样本量、复算、泄漏检查、限制披露）本次独立复核均成立。
9. **舍入说明（可选）**：报告/JSON 的 A 差值 `-9.39s` 与直接由未舍入均值算出的 `-9.3894s` 有 0.0006s 差异，源于脚本对均值先 round 到 3 位再相减，无实质影响；如追求完全可复现，可在脚本或脚注说明舍入口径。

## 六、发布判定

- **作为内部/技术诊断报告**：**可发布**，当前数值、样本与限制披露可信，无需补造或重算数据。
- **作为对外公开报告**：**有条件可发布**。建议先完成第 1–3 条文字精确化与第 5 条路径脱敏；若同时提供 `comparison-10m.json`，先补第 4 条删失标记。
- **禁止的对外表述**：不得据此宣称「skill 有统计显著收益」「在 held-out 任务族上稳定加速」「可直接外推到 30m 主档」或「提升通过率/质量」。正确表述应为：10m 诊断档中 A 组 k=5 表观 -3.8% 但统计上不可确认；B 组仅 k=1 且 baseline 超时删失，只有方向性观察，需补齐重复样本后再评估。
