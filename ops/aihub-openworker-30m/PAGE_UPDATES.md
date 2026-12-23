# 页面更新片段（供 root 应用；本文件仅记录建议，未直接改页面）

快照时间：2026-12-23 21:35 +08:00。以下行号对应当前快照；root 已先行应用了一部分 openworker/skills 文案（已在下文标「已应用」），**待应用项均给出唯一旧文本→新文本**，可直接按旧文本匹配替换，行号漂移不影响匹配。

## 0. 数据核验摘要（只读原始 result/summary 与 REPORT）

### openworker 30m 修复后（`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}`）

- 根因：原 5/5 `rc=1`（6–7s）是 ~80KB 单条 64 题 prompt 被 OpenWorker harness 拒绝，**不是 ModelHub API/proxy 故障**；`ops/aihub-benchmark/owteams_shim.py` 对 >40000B prompt 原样写入 `workspace/PROJECT_TASKS.md` 并发短指针。
- 修复后 k=5（单独同协议补跑，单臂顺序，非原 7 臂同轮并发），cap 1800s，全部 `rc=0`、`timed_out=false`、`run_error=null`、`stderr.log` 0 字节、无 proxy 404、`PROJECT_TASKS.md` 与 `prompt.txt` 均 80,805B 且一致：
  - r1 `421.028s`，complete=true，64/64，completeness 1.0
  - r2 `385.586s`，complete=false，59/64，completeness 0.9219（失败 `data-structures-04`、`cli-tool-06`、`cli-tool-07`、`cli-tool-08`、`log-summary`）
  - r3 `400.206s`，complete=false，63/64，completeness 0.9844（失败 `data-processing-03`）
  - r4 `438.596s`，complete=true，64/64，completeness 1.0
  - r5 `430.392s`，complete=false，62/64，completeness 0.9688（失败 `json-to-env`、`data-structures-04`）
- 汇总：整体交付耗时均值 **415.162s**（范围 385.586–438.596s）；完整 **2/5**（r1/r4）；completeness 均值 **0.975**（312/320，97.5%）；quality 均值 4.93122；失败实例 8 个/7 个任务 ID，均为任务测试失败，非 harness/模型 API 失败；0 超时。
- 证据：`ops/aihub-openworker-30m/REPORT.md`、`comparison.json`、`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223_full.log`。

### Soft Skills 10m A/B（`/hf3fs-jd/data/tmp/aihub-skills-10m-20261223`）

- 方法：固定 `pi` + ModelHub `deepseek-flash`，10m 诊断档（24 题=1 项目，cap 600s）；base vs 注入 `ops/aihub-skills/skills/pack.md`（4 条通用原则 + 8 domain 检查清单；4,266B，sha256 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`；不写题号/答案/hidden 断言）；skill 前置注入 prompt 并写 `SKILL.md`，result/summary 记录 `skill_file`/`skill_sha256`；任务/题库/verifier/模型/harness/cap 不变。
- 样本：`A_base` n=5、`A_skill` n=5；`B_base` n=1、`B_skill` n=1（计划 k=5，B 因时间停在 r1，r2 仅部分目录无 `result.json`，已排除且不补造）。共 12 个有效 `result.json`，全部 24/24 通过、`completeness=1.0`、`quality_mean=5.0`。
- bank-A（同源 in-sample）：A_base 均值 `246.302s`（中位 245.047），A_skill `236.912s`（中位 242.169）；均值差 **-9.39s / -3.8%**，5/5 严格 complete，配对差 `[-30.847, +55.999, -44.477, -18.713, -8.909]s`（4 次 skill 更快、1 次更慢），波动与差值同量级，95% t 区间跨 0，**无可确认收益**。
- bank-B（同 task_id 集合的 held-out 内容变体）：B_base `600.079s*` cap 右删失、`timed_out=true`、`returncode=-9`、strict complete=false，但 verifier 仍 24/24 通过；B_skill `488.662s`、complete=true、rc=0；表观差 **-111.417s / -18.6%**，仅 n=1 方向性参考，不能当精确效应量。
- 限制：小样本、无随机化/显著性、A 同源、B 仅 k=1 且 base 删失、四条件并发/服务波动、质量完全饱和（无法检验通过率/质量影响）、10m 诊断档不可外推 30m 主档；证据 `ops/aihub-skills/RESULTS_10M.md`、`comparison-10m.json`、`RESULTS_REVIEW.md`、`EXPERIMENT_AUDIT.md`、`SKILL_AUDIT.md`。

---

## 1. `ops/opensource-deploy/ai-content/aihub/results/index.md`

### 已应用（核验无需重复；保留即可）

- L23 openworker 行（**415.16** / 385.6–438.6 / 2/5 / 0.975 / 0 / r2 5 题、r3 1 题、r5 2 题失败）、L32 结论、L34–37 §3 openworker 根因/修复均已写入且数值正确。

### 待应用

1. **L8 导航补 Soft Skills 链接**（其余页面已有）
   - 旧文本：
     ```md
     **所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html) · [Harness 轴](../evaluation/harness/index.html) · [Model 轴](../evaluation/model-compare/index.html)
     ```
   - 新文本：
     ```md
     **所属总览。** [返回 AIHub 总览](../index.html) · [Benchmark 入口](../architecture/benchmark/index.html) · [测评标准](../standards/index.html) · [Soft Skills 实验](../evaluation/skills/index.html) · [Harness 轴](../evaluation/harness/index.html) · [Model 轴](../evaluation/model-compare/index.html)
     ```

2. **L37 §3 openworker 补 5 次明细/范围与验收事实**
   - 旧文本：
     ```md
     - **修复后 k=5**：均值 **415.16s**，complete **2/5**，completeness **0.975**，0 超时；失败见上表；证据 `ops/aihub-openworker-30m/REPORT.md`、共享 `aihub-openworker-30m-20261223/`；旧 5/5 rc=1 保留历史。
     ```
   - 新文本：
     ```md
     - **修复后 k=5**：5 次整体交付耗时 421.03 / 385.59 / 400.21 / 438.60 / 430.39s（均值 **415.16s**，范围 385.6–438.6s）；完整 **2/5**（r1、r4）；completeness **0.975**（312/320 通过）；0 超时、5/5 `rc=0`、`stderr` 全空、无 proxy 404；r2 5 题、r3 1 题、r5 2 题失败见上表，均为任务测试失败；证据 `ops/aihub-openworker-30m/REPORT.md`、`comparison.json`、共享 `aihub-openworker-30m-20261223/`；旧 5/5 rc=1 保留历史。
     ```

3. **L41 §4 末尾追加 Soft Skills 10m 诊断摘要（不入 30m 主表）**
   - 旧文本（在该行之后追加一段；旧行原样保留）：
     ```md
     3m/10m 项目级 k=5 结果（整体交付耗时均值/完整/5）见 `ops/aihub-project/report.md`；不混算。原始数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/<arm>/result.json`。
     ```
   - 新文本：
     ```md
     3m/10m 项目级 k=5 结果（整体交付耗时均值/完整/5）见 `ops/aihub-project/report.md`；不混算。原始数据 `/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/<arm>/result.json`。

     **Soft Skills 10m A/B 诊断（同诊断档，不混入 30m 主表）**：固定 `pi` + `deepseek-flash`，base vs 注入通用 `pack.md`（4,266B，sha256 `c720e6f1…`，不写题号/答案/hidden 断言）；bank-A 同源 k=5 均值 246.30→236.91s（-9.39s/-3.8%，5/5 完整，配对 4 快 1 慢，噪声同量级，**无可确认收益**）；bank-B held-out 内容变体仅 k=1（base 600.08s* cap 右删失、24/24 通过但 strict complete=false；skill 488.66s，表观 -18.6%，仅方向性参考）；质量饱和（全部 24/24、quality 5.0）；in-sample/小样本/并发噪声/诊断档限制见 [Soft Skills 实验](../evaluation/skills/index.html)。
     ```

4. **L51 §6 证据补 openworker 数据与 skills 数据路径**
   - 旧文本：
     ```md
     - 原始结果：`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/result.json`（权威，含 5 次逐次明细）与 `r{1..5}/summary.json`；日志 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223_full.log`。
     ```
   - 新文本：
     ```md
     - 原始结果：`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/result.json`（权威，含 5 次逐次明细）与 `r{1..5}/summary.json`；日志 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223_full.log`。openworker 修复后重跑：`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker/result.json` 与 `summary.json`、`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223_full.log`，分析 `ops/aihub-openworker-30m/REPORT.md` / `comparison.json`。Soft Skills 10m 诊断：`/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`，分析 `ops/aihub-skills/RESULTS_10M.md` / `comparison-10m.json`（仅诊断，不入 30m 主表）。
     ```

5. **L53 限制补一句 openworker 补跑方式**
   - 旧文本：
     ```md
     - 限制：同机独立工作区/HOME/进程组（非容器/cgroup、无硬配额），隐藏测试同机可读，依赖独立 verifier+事后扫描，详见 [测评标准](../standards/index.html)。
     ```
   - 新文本：
     ```md
     - 限制：同机独立工作区/HOME/进程组（非容器/cgroup、无硬配额），隐藏测试同机可读，依赖独立 verifier+事后扫描；openworker 修复后为单独同协议补跑（非原 7 臂同轮并发），Soft Skills 10m 为另组诊断运行，均不改变主口径，详见 [测评标准](../standards/index.html)。
     ```

---

## 2. `ops/opensource-deploy/ai-content/aihub/architecture/benchmark/index.md`

### 已应用（核验）

- L8 / L60 已加 Soft Skills 链接；L28 openworker 行已置顶并写 **415.16**/2/5/0.975/0；L36 已写根因/修复摘要。

### 待应用（含必须修正的旧口径矛盾）

1. **L4 description 补 openworker 修复与 Soft Skills 诊断**
   - 旧文本：
     ```md
     description: 五档、30m 正交 Harness 轴结果、3m/10m 小档诊断、旧协议历史、100m 例外、full 分桶。
     ```
   - 新文本：
     ```md
     description: 五档、30m 正交 Harness 轴结果（含 openworker 长 prompt 修复后重跑）、3m/10m 小档诊断、Soft Skills 10m A/B 诊断链接、旧协议历史、100m 例外、full 分桶。
     ```

2. **L24 数据说明仍混用单一目录且「35 次整档交付」口径不清**（必须修正）
   - 旧文本：
     ```md
     数据 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}`（5 份 summary 齐全，35 次整档交付，0 verify 异常/0 run_error；runner `run_project.py`，分析 `analyze_project.py --tiers 30m`）。整体交付耗时=**全部 5 次**均值(s)。
     ```
   - 新文本：
     ```md
     数据：其余 6 臂来自 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}`（30 次），openworker 修复后重跑来自 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}`（5 次，单独同协议补跑）；合计 35 次有效整档交付，0 verify 异常/0 run_error（旧 openworker 5/5 rc=1 保留历史、不计入）；runner `run_project.py`，分析 `analyze_project.py --tiers 30m` 与 `ops/aihub-openworker-30m/REPORT.md`。整体交付耗时=**全部 5 次**均值(s)。
     ```

3. **L29 opencode 不应再加粗（最低均值已是 openworker）**
   - 旧文本：
     ```md
     | opencode | **518.02** | 3/5 | 0.991 | 0 |
     ```
   - 新文本：
     ```md
     | opencode | 518.02 | 3/5 | 0.991 | 0 |
     ```

4. **L36 openworker 行补 5 次明细、范围、完整/通过数与单独补跑说明**
   - 旧文本：
     ```md
     - **openworker 修复后重跑**：30m 原 5/5 rc=1 是 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；shim 以 `PROJECT_TASKS.md`+短指针修复后 k=5 均值 **415.16s**、complete **2/5**、completeness **0.975**、0 超时；旧失败保留历史。
     ```
   - 新文本：
     ```md
     - **openworker 修复后重跑**：30m 原 5/5 rc=1 是 ~80KB 单条 prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障，旧 5 次 6–7s 无模型交付保留历史）；`owteams_shim.py` 将 >40KB 规格原样写入 `workspace/PROJECT_TASKS.md` + 短指针修复；k=5 单独同协议补跑（非原 7 臂同轮并发）耗时 421.03/385.59/400.21/438.60/430.39s，均值 **415.16s**（范围 385.6–438.6s）、完整 **2/5**（r1/r4）、completeness **0.975**（312/320）、0 超时、5/5 rc=0、stderr 全空、无 proxy 404；失败 r2 5 题（`data-structures-04`、`cli-tool-06/07/08`、`log-summary`）、r3 `data-processing-03`、r5 `json-to-env`+`data-structures-04`，均为任务测试失败；证据 `ops/aihub-openworker-30m/REPORT.md`。
     ```

5. **L37 「opencode 均值最低」已过时（必须修正）**
   - 旧文本：
     ```md
     - **耗时与完整性并列**：`opencode` 均值最低（518.02s）但完整 3/5（0.991，r4 62/64、r5 63/64）；`pi`/`claude-code`/`codex`/`antigravity` 均 4/5（0.997，均值 850.58–1021.65s）；`dsh` 均值 1446.75* 含 1 次 cap 右删失，非实际完成耗时。
     ```
   - 新文本：
     ```md
     - **耗时与完整性并列**：`openworker` 均值最低（415.16s）但仅完整 2/5（0.975）；`opencode` 518.02s/3/5（0.991，r4 62/64、r5 63/64）；4/5 完整臂中 `pi` 850.58s 最低，`antigravity` 916.43s、`claude-code` 940.63s、`codex` 1021.65s（均 0.997）；`dsh` 均值 1446.75* 含 1 次 cap 右删失，非实际完成耗时。**不宣称不完整/超时 run 更快**，均值不掩盖完整/5 与 completeness。
     ```

6. **L38 失败/备注补 openworker 实例**
   - 旧文本：
     ```md
     - **失败/超时**：`log-summary` 5 臂各失败 1 次（pi r4、opencode r4、claude-code r3、codex r4、dsh r2），为 hidden 尾部空白断言歧义（题面修订项），严格计入 completeness；另 opencode r4 `cli-tool-08`、opencode r5 `feature-04`、antigravity r2 `bugfix-03` 各 1 次。`dsh` r4 在 1800s cap 被 SIGKILL 但快照 64/64 全通过（deadline-full，全内容 4/5），不计 strict `complete`、单列不隐藏。5 次 wall 明细见 [测评结果](../../results/index.html)。
     ```
   - 新文本：
     ```md
     - **失败/超时**：原 6 臂中 `log-summary` 5 臂各失败 1 次（pi r4、opencode r4、claude-code r3、codex r4、dsh r2），为 hidden 尾部空白断言歧义（题面修订项），严格计入 completeness；另 opencode r4 `cli-tool-08`、opencode r5 `feature-04`、antigravity r2 `bugfix-03` 各 1 次；openworker 修复后另有 8 个任务测试失败实例（r2 5、r3 1、r5 2，任务见上），非 harness/模型 API 失败。`dsh` r4 在 1800s cap 被 SIGKILL 但快照 64/64 全通过（deadline-full，全内容 4/5），不计 strict `complete`、单列不隐藏。5 次 wall 明细见 [测评结果](../../results/index.html)。
     ```

7. **L47 之后插入 Soft Skills 10m A/B 诊断段**
   - 旧文本（在 L47 末尾追加；旧行原样保留）：
     ```md
     \* cap 右删失。**超时** dsh 3m/10m 各 4、codex 3m 2；**失败** 3m `log-summary`（pi r1、antigravity r4，7/8）、10m codex r2 `bugfix-03`（23/24）；antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0、213.433s）。两档仅诊断，不替代 30m 主档。
     ```
   - 新文本：
     ```md
     \* cap 右删失。**超时** dsh 3m/10m 各 4、codex 3m 2；**失败** 3m `log-summary`（pi r1、antigravity r4，7/8）、10m codex r2 `bugfix-03`（23/24）；antigravity 10m r2 首次 rc=-7 已整次重跑替换（rc=0、213.433s）。两档仅诊断，不替代 30m 主档。

     **Soft Skills 10m A/B 诊断（同诊断档，非 30m 主档）**：固定 `pi` + `deepseek-flash`，base vs 注入通用 `pack.md`（4 条通用原则 + 8 domain 检查清单，4,266B，sha256 `c720e6f1…`，不写题号/答案/hidden 断言）；bank-A 同源 k=5：246.30→236.91s（-9.39s/-3.8%，5/5 完整，配对 4 快 1 慢，噪声同量级，**无可确认收益**）；bank-B held-out 内容变体仅 k=1（base 600.08s* cap 右删失、24/24 通过但 strict complete=false；skill 488.66s，表观 -18.6%，仅方向性参考）；全部 12 个有效运行 24/24 通过、质量饱和；A 为 in-sample、样本/并发噪声/诊断档限制见 [Soft Skills 实验](../../evaluation/skills/index.html)。
     ```

8. **L60–61 复现与限制补数据路径/补跑方式**
   - 旧文本：
     ```md
     - **复现**：`run_project.py` 一次交付全题、仅档位级 cap，交付后独立 `verify.verify_episode` 校验；分析 `ops/aihub-project/analyze_project.py`；数据/日志 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223*`；口径见 [测评标准](../../standards/index.html) · [Soft Skills 实验](../../evaluation/skills/index.html)。
     - **限制**：k=5、单题库（bank-A），不作跨题库/domain/显著性结论；同机工作区/HOME/进程组（非容器/cgroup、无硬配额）；隐藏测试同机可读，依赖 verifier+扫描；Model 轴（固定 dsh）统一重跑待做。
     ```
   - 新文本：
     ```md
     - **复现**：`run_project.py` 一次交付全题、仅档位级 cap，交付后独立 `verify.verify_episode` 校验；分析 `ops/aihub-project/analyze_project.py`；数据/日志 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223*`；openworker 补跑数据/日志 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223*`（`ops/aihub-openworker-30m/REPORT.md`）；Soft Skills 10m 诊断 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223/`（`ops/aihub-skills/RESULTS_10M.md`）；口径见 [测评标准](../../standards/index.html) · [Soft Skills 实验](../../evaluation/skills/index.html)。
     - **限制**：k=5、单题库（bank-A），不作跨题库/domain/显著性结论；同机工作区/HOME/进程组（非容器/cgroup、无硬配额）；隐藏测试同机可读，依赖 verifier+扫描；openworker 修复后为单独同协议补跑（非原 7 臂同轮并发）；Model 轴（固定 dsh）统一重跑待做；Soft Skills 仅 10m 诊断（A k=5 无可确认收益、B k=1 且 base 删失），不可外推主档。
     ```

---

## 3. `ops/opensource-deploy/ai-content/aihub/standards/index.md`

### 已应用（核验）

- L8 已加 Soft Skills 链接；L27 已有 openworker 修复摘要；L30 已有 Soft-skill 可选层摘要。

### 待应用（补齐方法/结果/限制与当前状态）

1. **L27 openworker 条目补完整数字、补跑方式与保持失败记录原则**
   - 旧文本：
     ```md
     - **openworker 30m 修复**：原 5/5 rc=1 为 80KB prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；shim 写 `PROJECT_TASKS.md` + 短指针后重跑 k=5 得 415.16s/2/5/0.975（0 超时）；真实基础设施失败仍须如实标注/单列，不能伪造。
     ```
   - 新文本：
     ```md
     - **openworker 30m 修复**：原 5/5 rc=1（6–7s）为 ~80KB 单条 prompt 被 OpenWorker harness 拒绝（非 ModelHub API/proxy 故障）；`owteams_shim.py` 将 >40KB 规格原样写入 `workspace/PROJECT_TASKS.md` + 短指针，任务/模型/标准不变；同协议单独补跑（单臂顺序、非原 7 臂同轮并发）k=5 得 5 次 421.03/385.59/400.21/438.60/430.39s，均值 **415.16s**（范围 385.6–438.6s）、完整 **2/5**（r1/r4）、completeness **0.975**（312/320）、0 超时、5/5 rc=0；旧 5/5 rc=1 保留历史；真实基础设施失败仍须如实标注/单列，不能静默掩盖或伪造。
     ```

2. **L28 「当前状态」已过时（还写须 5 份 summary 齐全前不下结论）**
   - 旧文本：
     ```md
     - **当前状态**：Harness 轴 30m 项目级 k=5 数据在 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r1..r5` 产出，须 5 份 `summary.json` 齐全后才汇总为正式结论，见 [测评结果](../results/index.html)；Model 轴 30m 统一重跑待做；30m 5-bank 逐题结果仅历史/domain 诊断。
     ```
   - 新文本：
     ```md
     - **当前状态**：Harness 轴 30m 7 臂数据完整：6 臂在 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r1..r5`（各 5 份 `summary.json` 齐全），openworker 修复后补跑在 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r1..r5`（5 份 `summary.json` 齐全）；已汇总为正式结论，见 [测评结果](../results/index.html)；Model 轴 30m 统一重跑待做；30m 5-bank 逐题结果仅历史/domain 诊断。
     ```

3. **L30 Soft-skill 条目扩为方法/结果/限制（保持链接）**
   - 旧文本：
     ```md
     - **Soft-skill 软约束（可选层）**：可从 agent 解题日志提炼通用工作原则（禁止题目/答案/hidden 断言泄漏），经 anti-memorization 审计后作为可开关 prompt 注入；不改变模型/harness/题库/verifier；需用同协议 A/B 对照并披露样本/噪声限制（当前 10m pi 实验 -3.8% 均值、噪声同量级，尚未证明稳定收益，见 [Soft Skills 实验](../evaluation/skills/index.html)）。
     ```
   - 新文本：
     ```md
     - **Soft-skill 软约束（可选诊断层，不入 30m 主表）**：从 agent 解题日志提炼通用工作原则；**禁止**写题目 ID/答案/隐藏测试名或断言/逐题补丁，须经 anti-memorization 审计（`ops/aihub-skills/skills/pack.md` 4 条通用原则 + 8 domain 检查清单，4,266B，sha256 `c720e6f1…`）；skill 注入可开关、可版本化、记录 `skill_file`/`skill_sha256`，不改变模型/harness/题库/verifier/cap。**方法**：固定 `pi` + `deepseek-flash`，10m 诊断档（24 题=1 项目，cap 600s），base vs skill 同轮对照；bank-A（同源 in-sample，skill 提炼自 30m bank-A 日志）各 k=5，bank-B（同 task_id 集合的 held-out 内容变体）各对照。**结果**：A 均值 246.30→236.91s（表观 -9.39s/-3.8%，5/5 完整，配对 4 快 1 慢，95% 区间跨 0，**无可确认收益**）；B 各仅 k=1（计划 k=5，因时间停在 r1，不补造），base 600.08s* cap 右删失、24/24 通过但 strict complete=false，skill 488.66s（表观 -18.6%，仅方向性参考）；12 个有效运行全部 24/24、quality 5.0。**限制**：小样本、无随机化/显著性、并发噪声、A 同源、B 单次且删失、质量饱和无法检验通过率、10m 诊断不可外推 30m 主档；详见 [Soft Skills 实验](../evaluation/skills/index.html)。
     ```

4. **L42–44 公平性/复现补 openworker 补跑方式、数据路径与 `--skill-file`**
   - 旧文本：
     ```md
     - 所有 harness 同项目包、同工具链、同模型/版本/日期、同全局 cap、同隐藏测试/verifier；本次实现为同机独立工作区/HOME/进程组（非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发）；隐藏测试位于同机数据根可读，依赖独立 verifier 与事后轨迹/完整性扫描；不宣称容器级隔离/资源配额。
     - 每 repeat 7 臂并行 = 7 个独立项目交付环境（每臂一个项目），repeat 间顺序；不是 28 个逐题 worker；同一 harness 内部是否并行自定；不得为某方案放宽限制。
     - 旧逐题协议（300s/题、逐题 cgroup/目录、4 worker/臂、5-bank 逐题排名）仅历史/诊断，不作项目级正式结论；新 30m 结果由 `ops/aihub-benchmark/run_project.py --data-dir <bank-A> --out-root <dir> --tier 30m --repeats 5` 产出（每臂一个项目工作区，交付后独立 verifier），再由 `ops/aihub-project/analyze_project.py --root <dir> --tiers 30m --out <comparison.json>` 汇总；3m/10m 复现命令同（`--tier 3m|10m`）；5 份 `summary.json` 齐全前不写正式结论。
     ```
   - 新文本：
     ```md
     - 所有 harness 同项目包、同工具链、同模型/版本/日期、同全局 cap、同隐藏测试/verifier；本次实现为同机独立工作区/HOME/进程组（非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；原 7 臂同机同 uid 并发）；隐藏测试位于同机数据根可读，依赖独立 verifier 与事后轨迹/完整性扫描；不宣称容器级隔离/资源配额。
     - 每 repeat 7 臂并行 = 7 个独立项目交付环境（每臂一个项目），repeat 间顺序；不是 28 个逐题 worker；同一 harness 内部是否并行自定；openworker 修复后为单独同协议补跑（单臂顺序、非原 7 臂同轮并发），不改变任务/模型/cap 标准；不得为某方案放宽限制。
     - 旧逐题协议（300s/题、逐题 cgroup/目录、4 worker/臂、5-bank 逐题排名）仅历史/诊断，不作项目级正式结论；新 30m 结果由 `ops/aihub-benchmark/run_project.py --data-dir <bank-A> --out-root <dir> --tier 30m --repeats 5` 产出（每臂一个项目工作区，交付后独立 verifier），再由 `ops/aihub-project/analyze_project.py --root <dir> --tiers 30m --out <comparison.json>` 汇总；3m/10m 复现命令同（`--tier 3m|10m`）；openworker 修复后同命令单独补跑（数据 `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223`，见 `ops/aihub-openworker-30m/REPORT.md`）；Soft Skills 诊断在 10m 命令上增加 `--skill-file ops/aihub-skills/skills/pack.md`（结果 `ops/aihub-skills/RESULTS_10M.md`）；5 份 `summary.json` 齐全前不写正式结论。
     ```

---

## 4. `ops/opensource-deploy/ai-content/aihub/evaluation/harness/index.md`

### 已应用（核验）

- L8 已加 Soft Skills 链接；L16 已把 openworker 从「5/5 rc=1 失败」改为 `415.16s/2/5（长 prompt 修复后重跑，0 超时）`。

### 待应用

1. **L16 后追加 openworker 修复证据/明细 bullet**
   - 旧文本（在 L16 之后插入新 bullet，旧行原样保留）：
     ```md
     - **当前 30m 结果（k=5，整体交付耗时均值/完整/5）**：openworker 415.16s/2/5（长 prompt 修复后重跑，0 超时）；opencode 518.02s/3/5；pi 850.58s/4/5；antigravity 916.43s/4/5；claude-code 940.63s/4/5；codex 1021.65s/4/5；dsh 1446.75s*/3/5（1 次 cap 右删失）。当前统一 30m 题库为 bank-A 64 题；旧 5-bank 逐题研究仅历史/domain 诊断；模型轴固定 dsh 的正交测评待统一 30m 重跑。
     ```
   - 新文本：
     ```md
     - **当前 30m 结果（k=5，整体交付耗时均值/完整/5）**：openworker 415.16s/2/5（长 prompt 修复后重跑，0 超时）；opencode 518.02s/3/5；pi 850.58s/4/5；antigravity 916.43s/4/5；claude-code 940.63s/4/5；codex 1021.65s/4/5；dsh 1446.75s*/3/5（1 次 cap 右删失）。当前统一 30m 题库为 bank-A 64 题；旧 5-bank 逐题研究仅历史/domain 诊断；模型轴固定 dsh 的正交测评待统一 30m 重跑。
     - **openworker 修复后重跑（同协议单独补跑）**：原 5/5 rc=1（6–7s）为 ~80KB 单条 prompt 被 OpenWorker harness 拒绝（非 ModelHub API/proxy 故障，旧失败保留历史）；`owteams_shim.py` 以 `PROJECT_TASKS.md` + 短指针修复后 k=5 耗时 421.03/385.59/400.21/438.60/430.39s（均值 415.16s，范围 385.6–438.6s）、完整 2/5（r1/r4）、completeness 0.975（312/320）、0 超时、5/5 rc=0、stderr 全空、无 proxy 404；失败为 r2 5 题、r3 1 题、r5 2 题的任务测试失败；证据 `ops/aihub-openworker-30m/REPORT.md`、`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/`。
     - **相关诊断（非 Harness 轴排名）**：Soft-skill 10m A/B（固定 pi + deepseek-flash）见 [Soft Skills 实验](../skills/index.html)（bank-A k=5 表观 -3.8%、噪声同量级无可确认收益；bank-B k=1 且 base 超时删失；仅 10m 诊断，不可外推 30m 主档）。
     ```
