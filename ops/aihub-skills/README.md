# AIHub skill distillation：从解题日志提炼通用工作原则

目标：收集/分析 agent 解题日志，把反复出现的低效工作方式和接口/边界/验证遗漏，提炼成**通用工作原则（soft skills）**，在不修改 harness 的前提下提升特定 domain 或整体交付速度。

## 反死记硬背约束

1. skill 只写**方法/原则/检查清单**，不写题目 ID、文件答案、隐藏测试名、具体断言、特定数据值或某题补丁。
2. 不从 verifier 的 hidden 失败信息反写“猜测 hidden”的具体修法；hidden 规范歧义应回到题面/README 或 verifier 修复，不进入 skill。
3. skill 必须能跨任务/跨 harness 复述为一般方法；每个 skill 条目检查“删除具体任务名后是否仍成立”。
4. 实验采用 held-out 内容变体（bank-B，同 task_id 集合、不同内容）与同题库对照（bank-A），并披露 in-sample 风险。
5. skill 注入可开关、可版本化、记录 sha256；不能改变任务/题库/verifier/模型/cap。

## 日志结论（30m bank-A 基线 pre-fix 历史快照，6 个有效 harness；openworker 旧失败已修复，见 `ops/aihub-openworker-30m/`）

- 1920 次有效任务评估中仅 8 次失败：`log-summary` 5 次（hidden 空白规范歧义，跨 harness 重复）、`bugfix-03` 1 次（异常类型/边界）、`cli-tool-08` 1 次（边界/格式）、`feature-04` 1 次（格式精确性）。这些失败提示的是**契约/边界/格式验证不足**或题面歧义，而不是某题专用技巧。
- 工作流日志样本（r1/r4）显示测试/验证命令与错误/回溯次数很高（claude-code、codex、dsh 等），而部分 harness 测试/回溯次数很低；共同可提炼原则是**契约先行、分批限时、边界与格式自检、收尾验证**，而不是增加更多探索。
- openworker 30m 修复前的 5/5 rc=1 是 80KB 长 prompt 被 OpenWorker harness 拒绝（非 ModelHub API 故障）；已用 `PROJECT_TASKS.md` 回退修复并重跑，见 `ops/aihub-openworker-30m/`；旧失败不进入 skill 收益结论。

## Skill 包

- `skills/global/01-contract-and-scope.md`：先读契约/README/可见测试，最小改动、仅允许路径、无第三方依赖。
- `skills/global/02-time-budget-and-batching.md`：项目级时间盒、批量读取、避免全仓扫描/重复全测、及时收尾。
- `skills/global/03-edge-cases-and-contracts.md`：边界/异常类型/格式精确性/确定性，禁止无依据归一化。
- `skills/global/04-verify-before-finish.md`：最终编辑后跑规定可见测试 + 针对性边界检查 + diff 检查。
- `skills/domains/checklists.md`：algorithm/data-structures/bugfix/feature/migration/config-migration/data-processing/cli-tool 通用检查清单（不写具体题名/答案）。
- `skills/pack.md`：注入用合并包（4 个通用原则 + domain checklists），约 4.3KB。

## 注入与实验

- runner：`ops/aihub-benchmark/run_project.py --skill-file ops/aihub-skills/skills/pack.md`；skill 注入 prompt 并写入 run 的 `SKILL.md`，result/summary 记录 `skill_file`/`skill_sha256`。
- 设计：固定模型 `ModelHub deepseek-flash`、固定 harness `pi`、10m 诊断档（24 题=1 项目、cap 600s）；bank-A（同源）base/skill 各 k=5；bank-B（held-out 任务内容）因时间只完成 r1（base/skill 各 k=1，其余不补造）。
- 指标：整体交付耗时（A k=5、B k=1；超时 cap 右删失）、完整/5、completeness 均值、失败明细；对比 baseline 的均值差与每 repeat 差，报告限制。
- 详细结果与脚本：`RESULTS_10M.md`、`compare_skills.py`、`analysis.json`。

> 共享快照只含汇总/脚本/文档/skill 文本；原始 `result.json`/`summary.json`/`prompt.txt`/日志仅存于来源数据目录 `/hf3fs-jd/data/tmp/aihub-skills-10m-20261223`，不随共享快照分发。
