# Skill 注入 10m A/B 实验结果（pi / deepseek-flash）

数据目录：`/hf3fs-jd/data/tmp/aihub-skills-10m-20261223`  
对比脚本：`python3 ops/aihub-skills/compare_skills.py --dir /hf3fs-jd/data/tmp/aihub-skills-10m-20261223 --out ops/aihub-skills/comparison-10m.json`  
结构化结果：`ops/aihub-skills/comparison-10m.json`  
完成标记：`/tmp/skills_10m_done`（2026-12-23 21:08 +08:00；内容注明 A k=5、B k=1，B 因时间只跑 r1）

## 实验设置与口径

- 固定模型：`ModelHub deepseek-flash`；固定 harness：`pi`。
- 任务：每个 bank 24 题 = 单个项目一次整体交付；10m 诊断档，全局 cap 600s；无单题超时，超时后由独立 verifier 对工作区做逐题验证。
- 条件：
  - `bank-A`（同源题库，skill 提炼自 30m bank-A 日志，存在 in-sample 风险）：`A_base`（无 skill）vs `A_skill`（注入 `ops/aihub-skills/skills/pack.md`）。
  - `bank-B`（held-out 任务内容）：`B_base` vs `B_skill`。
- 指标：
  - `wall_s`：整体交付耗时。超时运行被 cap 右删失（实际耗时为未观测值，`wall_s` 仅记录到超时时刻）。
  - `complete`：runner 严格完成标志 = `tasks_passed == tasks_planned and not timed_out and run_error is None and returncode == 0`。
  - `completeness`：通过题数 / 计划题数；`tasks_passed/tasks_planned`、`quality_mean` 来自逐题 verifier。
  - 百分比差：`(skill 均值 / base 均值 - 1) * 100%`，与 `compare_skills.py` 输出一致。

## 实际样本完整度（重要）

- **bank-A**：`A_base` n=5（r1–r5），`A_skill` n=5（r1–r5），与计划 k=5 一致。
- **bank-B**：`B_base` n=1（仅 r1），`B_skill` n=1（仅 r1）；计划 k=5，但 B 在 r1 后因时间停止。两个条件均存在 r2 部分目录（`prompt.txt` 等），但没有 `result.json`，因此**未纳入**统计，也不补造结果。
- 全部 12 个已完成的 `result.json` 均包含 24 条逐题验证记录；所有运行 `tasks_passed=24/24`、`completeness=1.0`、`quality_mean=5.0`，无逐题失败记录。

## bank-A（同源任务）

### 汇总

| 条件 | n | complete (严格) | 均值 wall_s | 中位数 wall_s | completeness 均值 | tasks_passed/planned |
|---|---:|---:|---:|---:|---:|---:|
| A_base | 5 | 5/5 | 246.302 | 245.047 | 1.0000 | 24/24（全部 5 次） |
| A_skill | 5 | 5/5 | 236.912 | 242.169 | 1.0000 | 24/24（全部 5 次） |

- 均值差（skill - base）：**-9.39s**；百分比差：**-3.8%**。
- 中位数差：-2.878s（约 -1.2%）。
- 每 repeat 配对差（skill - base，配对仅按 repeat 编号，非严格随机配对）：`[-30.847, +55.999, -44.477, -18.713, -8.909]` s；5 次中 4 次 skill 更快、1 次更慢。
- 离散度：base 样本标准差约 36.48s（范围 195.585–286.646s）；skill 约 22.97s（范围 198.318–256.353s）。

### 明细

| 条件 | repeat | wall_s | complete | completeness | tasks_passed/planned | quality_mean | timed_out | returncode | run_error |
|---|---:|---:|---|---:|---:|---:|---|---:|---|
| A_base | r1 | 229.165 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_base | r2 | 195.585 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_base | r3 | 286.646 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_base | r4 | 275.066 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_base | r5 | 245.047 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_skill | r1 | 198.318 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_skill | r2 | 251.584 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_skill | r3 | 242.169 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_skill | r4 | 256.353 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |
| A_skill | r5 | 236.138 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |

## bank-B（held-out 任务）

### 汇总

| 条件 | n | complete (严格) | 均值 wall_s | 中位数 wall_s | completeness 均值 | tasks_passed/planned |
|---|---:|---:|---:|---:|---:|---:|
| B_base | 1 | 0/1 | 600.079（cap 超时） | 600.079 | 1.0000 | 24/24 |
| B_skill | 1 | 1/1 | 488.662 | 488.662 | 1.0000 | 24/24 |

- 均值差（skill - base）：**-111.417s**；百分比差：**-18.6%**。仅有 1 个配对，且 base 运行在 600s 处被超时右删失（进程墙钟被 cap 右删失；任务全通过时刻未单独记录），该差值是删失观测下的表观差，不能当作精确效应量。
- 完整性差异：两者任务级 `completeness` 都是 1.0（24/24 通过），但 B_base 因触发全局 cap 被杀（`timed_out=true`、`returncode=-9`），严格 `complete` 标志为 false；B_skill 未超时、`returncode=0`，严格 `complete=true`。因此汇总表中 “complete 0/1 vs 1/1” 反映的是超时/退出状态，而不是任务通过率差异。

### 明细

| 条件 | repeat | wall_s | complete | completeness | tasks_passed/planned | quality_mean | timed_out | returncode | run_error |
|---|---:|---:|---|---:|---:|---:|---|---:|---|
| B_base | r1 | 600.079 | false | 1.0 | 24/24 | 5.0 | true | -9 | null |
| B_skill | r1 | 488.662 | true | 1.0 | 24/24 | 5.0 | false | 0 | null |

## skill_sha 记录检查

- 实际 skill 包 `ops/aihub-skills/skills/pack.md` 的 sha256（本地核对）：`c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`（4266 bytes），与各 `*_skill.log` 中 `SKILL_LOADED` 记录一致。
- `A_skill` 5 次 `result.json` 与 `summary.json` 均记录：
  - `skill_file=/home/mch/ai_hub/ops/aihub-skills/skills/pack.md`
  - `skill_sha256=c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`
- `B_skill` r1 `result.json` 与 `summary.json` 记录同一 `skill_file` / `skill_sha256`，与实际文件一致；B_skill r2 仅有部分目录（含 `SKILL.md`），无 `result.json`，已排除。
- 所有 baseline 运行（`A_base` r1–r5、`B_base` r1）的 `result.json` 与 `summary.json` 均记录 `skill_file=null`、`skill_sha256=null`。
- skill 条件 `prompt.txt` 均以通用 soft-skill 前缀开头，且运行目录存在 `SKILL.md`；baseline 条件无该前缀、无 `SKILL.md`。skill 包内容的反死记硬背审计由独立审计文件 `SKILL_AUDIT.md` 记录；本报告仅核对运行记录中的 `skill_sha` 与注入状态。

## 限制与解读（不要过度声明）

1. **样本量极小**：A 每条件仅 k=5；B 每条件仅 k=1（原计划 k=5，未跑完，数据实际如此）。没有随机化配对/置信区间/显著性检验，不能基于本实验宣称 skill 具有统计显著收益，也不能宣称在 held-out bank-B 上有稳定加速。
2. **bank-B 的 base 结果被 cap 右删失**：600.079s 是超时时刻而非完整交付耗时；虽然 verifier 仍判定 24/24 通过，但严格 `complete=false`、`returncode=-9`。因此 -18.6% 只是表观差，方向性参考为主。
3. **bank-A 属于 in-sample**：skill 由 30m bank-A 日志中的共性低效模式提炼；同源 bank-A 结果存在污染/过拟合风险，不能替代 held-out 验证。
4. **10m 为诊断档**：24 题/项目、cap 600s，与正式主档 30m bank-A（64 题、k=5、cap 1800s）口径不同，不能直接外推到正式主档结论。
5. **并发与噪声**：四个条件同时运行，共享机器/模型服务负载；A 的 5 次配对中 r2 出现 +56s 反向差异，说明单次耗时波动可能大于表观均值差。A 的 -3.8% 很小，且与噪声同量级，应视为“无可确认收益/需更多重复”。
6. **质量完全饱和**：所有运行在 10m 诊断档均为 24/24 通过且 quality_mean=5.0，本实验无法检验 skill 对通过率/质量的影响，仅能看整体交付耗时（且 B_base 超时）。
