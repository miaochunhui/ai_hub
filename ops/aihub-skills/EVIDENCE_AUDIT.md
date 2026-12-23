# 共享证据只读审计：skills 10m 与 OpenWorker 30m（2026-12-23）

## 审计范围与方法

- 触发条件：等待 `/tmp/shared_updated` 出现（2026-12-23 21:36:02 +08:00 检测到）后开始审计。
- 审计对象（只读，未修改共享目录任何文件）：
  - `/hf3fs-jd/shared/aihub/aihub-skills-20261223/`
  - `/hf3fs-jd/shared/aihub/aihub-openworker-30m-20261223/`
- 对照清单：`/hf3fs-jd/shared/aihub/MANIFEST.json`、`/hf3fs-jd/shared/aihub/manifests/SHA256SUMS`（仅核对本次两个目录条目）。
- 方法：
  1. 文件清单与目录树逐项核对（文件数、必需产物、缺失/多余文件）；
  2. 对两个目录在 `SHA256SUMS` 中的全部条目执行 `sha256sum -c`，并做磁盘文件 ↔ 清单文件集合 diff；
  3. 权限/属主/可写性/符号链接与特殊文件检查，并核对 ACL；
  4. 交叉核对 `summary.json`、`result.json`、`comparison.json`、`report.md`、`analysis.json`、`comparison-10m.json`、`RESULTS_10M.md` 的数值与口径；
  5. 全目录密钥/凭证/home 路径/隐藏内容样式扫描（只统计命中文件与模式，不打印任何密钥或 hidden 内容）。
- 说明：未访问或改动其他 worker 负责文件；未执行 git commit/push；未启动其他 agent。

## 总览

| 目录 | 文件数 | SHA256SUMS 条目 | SHA 校验 | 缺失/多余 | 权限/属主 | 符号链接/特殊文件 | 可写文件 |
|---|---:|---:|---|---|---|---|---|
| `aihub-skills-20261223` | 12 | 12 | **12/12 OK** | 0 / 0 | 目录 555、文件 444，全部 `mch:mch` | 无 | 0 |
| `aihub-openworker-30m-20261223` | 27 | 27 | **27/27 OK** | 0 / 0 | 目录 555、文件 444，全部 `mch:mch` | 无 | 0 |
| 合计 | 39 | 39 | **39/39 OK，0 FAILED** | 0 / 0 | 无异常 | 无 | 0 |

- 两个顶层目录均为 `mch:mch 555`，父目录 `/hf3fs-jd/shared/aihub` 为 `root:root 555`；ACL 仅 `r-x`，无组/其他写权限。
- `find -writable` 无命中；所有文件实际只读。
- 文件时间/大小/数量与打包记录一致（skills 12 文件、openworker 27 文件）。

## 一、`aihub-skills-20261223`（10m 诊断档）

### 内容完整性

- 实际 12 文件：`README.md`、`RESULTS_10M.md`、`SKILL_AUDIT.md`、`analysis.json`、`compare_skills.py`、`comparison-10m.json`，以及 `skills/` 下 4 个 global、1 个 domain checklists、1 个 `pack.md`。
- `SKILL_AUDIT.md` 中 6 个 skill 文件指纹与实际文件、`SHA256SUMS` 三方一致；`pack.md` sha256 为 `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`（4266 bytes），与 `comparison-10m.json` 记录的 `skill_sha` 一致。
- 原子 skill 正文逐行检查：4 个 global + `domains/checklists.md` 的全部正文行均在 `pack.md` 中存在，缺失 0 行；`SKILL_AUDIT.md` 的行数/字节数口径（合计 61 行、8253 字节）与实际一致。
- 反死记硬背快速扫描：`skills/` 未出现具体任务 ID/编号、具体断言或 hidden 测试名/答案；仅通用 domain 类别名与防护性表述。
- 数值复核（`comparison-10m.json` 与 `RESULTS_10M.md` 一致）：
  - `A_base` n=5，均值 246.302s、中位数 245.047s；`A_skill` n=5，均值 236.912s、中位数 242.169s；均值差 -9.39s（-3.8%），每 repeat 配对差与报告一致，均值/中位数/样本标准差可由 `walls` 复算。
  - `B_base` n=1，600.079s（cap 600s 右删失、`complete=0/1`、`complete=false`，任务 24/24）；`B_skill` n=1，488.662s（`complete=1/1`）；均值差 -111.417s（-18.6%）。
  - B 仅 k=1、r2 未纳入且未补造：共享快照中无伪造的 B r2 结果文件，与 README/RESULTS_10M 说明一致。
- 范围限制：本共享快照按打包记录仅包含汇总/脚本/文档/skill 文本，不含原始 run 的 `result.json`、`summary.json`、`prompt.txt`、`SKILL.md` 或日志。因此 `RESULTS_10M.md` 中“12 个已完成 result.json 均有 24 条逐题记录”“各 result/summary 记录 skill_file/skill_sha”“skill prompt 前缀/无 SKILL.md”等运行级断言无法仅凭本共享目录独立复核，需以来源数据目录为准；这不构成快照内文件缺失，但属于可复核性边界。

### 发现的不一致（均为文档/口径级，非阻塞）

1. **broken 文件引用**：`README.md` 写“详细结果与脚本：`RESULTS.md`、`compare_skills.py`、`analysis.json`”，但共享目录中实际文件为 `RESULTS_10M.md`，`RESULTS.md` 不存在。建议将引用改为 `RESULTS_10M.md`。
2. **OpenWorker 旧失败归因表述过时**：`README.md`“日志结论”仍写“openworker 的 5/5 rc=1 属 proxy/基础设施失败”，与本次已澄清的根因（OpenWorker harness 拒绝约 80KB 长 prompt，**非** ModelHub API/代理故障，已由 `PROJECT_TASKS.md` 回退修复）不一致。该行不影响 skill 文本与 10m 结果，但应更新以免误导。
3. **原始运行证据未随快照提供**（见上“范围限制”）：文档引用原始 `result.json` 等，但共享快照有意排除；建议在 README 显式注明“原始 run 仅存于来源数据目录，不随共享快照分发”。

## 二、`aihub-openworker-30m-20261223`（修复后 30m 主档方向证据）

### 内容完整性

- 实际 27 文件：5 份 `30m/r{1..5}/summary.json` + 5 份 `30m/r{1..5}/openworker/result.json`、`logs/full.log` + 5 份 stdout + 5 份 stderr、`runner/` 4 个脚本（`owteams_shim.py`、`run_project.py`、`run_sixarm.py`、`verify.py`）、`report.md`、`comparison.json`。
- 4 个 runner 文件、`report.md`、`comparison.json` 的 sha256 与仓库 `ops/aihub-benchmark/`、`ops/aihub-openworker-30m/` 对应文件一致。
- 每个 `result.json` 均含 64 条 `task_results`；字段为 `task_id`、`passed`、`quality_score`、`reasons`、`verify_dir`，不含 hidden 测试内容/断言/答案细节；失败 `reasons` 仅为通用状态串（如 `visible tests failed`、`hidden tests failed`）。
- 5 个 repeat 的 `summary.json` 与对应 `result.json` 关键字段完全一致（wall/complete/completeness/timed_out/returncode/tasks_passed/tasks_planned/quality_mean/run_error），且与 `comparison.json` 逐项一致：
  - wall：421.028、385.586、400.206、438.596、430.392s；均值复算 **415.162s**，与报告一致。
  - 通过数：64、59、63、64、62 = **312/320**；严格 complete **2/5**（r1、r4）；失败实例 8 个、唯一任务 7 个，与报告一致。
  - 5/5 `returncode=0`、`timed_out=false`、`run_error=null`；5 份 stderr 均为 **0 字节**。
  - 全量/逐 run 日志扫描：无 `proxy 404`、`model_not_found`、`ECONNREFUSED` 或 `run_error` 命中。
  - 5 份 stdout 的首个 `tool_start` 均为 `read_file` 且 `path=PROJECT_TASKS.md`，其后首个 `tool_end` 为 `ok=true, executed=true`，与回退生效描述一致。
- 范围限制：按打包记录，共享快照不含 `prompt.txt`、`workspace/PROJECT_TASKS.md`、`baseline.json`、`verify/` 快照；因此“每 repeat prompt 80805 字节、PROJECT_TASKS.md 字节级等同、SHA 前缀 79ed9c…”不能仅凭本快照独立复算（stdout 可佐证首读成功）。这属于有意排除的原始/敏感面，不是清单缺失。

### 发现的数值/口径小项

1. **completeness 均值舍入差**：`comparison.json`/`report.md` 报 `mean_completeness=0.97502`，是将各 repeat 四舍五入到 4 位后的值求平均；按真实通过数 `312/320` 的严格均值应为 `0.97500`（差 `2e-5`）。不影响结论，建议报告注明“均值基于舍入后 completeness”或统一按 312/320 记为 0.9750。

## 三、权限与泄露检查

### 权限

- 39 个文件全部 `444`，所有目录 `555`，属主/属组全部 `mch:mch`；无异常条目。
- 无符号链接、设备、socket 或其他特殊文件；`find -writable` 无命中。

### 密钥/凭证

- 扫描模式与结果：AWS AKIA、`sk-…`、`ghp_…`、`Bearer …`、私钥 PEM、`api_key/password/secret/token = …`、`Authorization`、cookie、`.ssh`/`.aws`/`.netrc`/`auth.json` 均 **0 命中**；无字面 `MODELHUB_API_KEY=...` 赋值。
- `runner/` 中出现的 `MODELHUB_API_KEY`、`~/.config/modelhub.env`、`.dsh/.credentials.yaml` 仅为环境变量名/文件名引用，未包含任何密钥或凭证内容。
- 日志中 `credentials` 命中为任务题面文本（“Do not commit real credentials”），`.config` 命中为任务代码/测试路径（`app.config`、`CONFIG_PATH` 等），非本机私密配置或密钥。

### home 路径 / 私密文件

- 未包含 `home/` 目录、用户私有文件、`workspace/`、`prompt.txt`、`verify/` 快照或 `.env`/密钥文件。
- **但存在 3 个含本机路径字面量的文件**（非凭证、非文件内容泄漏，但属于路径信息暴露）：
  - `aihub-skills-20261223/RESULTS_10M.md`：记录 `skill_file=/home/mch/...` 运行字段；
  - `aihub-openworker-30m-20261223/runner/run_project.py`：默认 `PATH` 含 `/home/mch/...`；
  - `aihub-openworker-30m-20261223/runner/run_sixarm.py`：harness 可执行路径与 `PATH` 含 `/home/mch/...`。
- 若“无 home 泄漏”仅指无私密 home 文件/凭证，则当前满足；若要求连本机路径字符串也零出现，则需对上述 3 文件做路径脱敏（会改变已发布的 sha256，需重新生成清单）。

### hidden 内容

- 未发现任何 hidden 测试文件、断言、期望输出、参考解或答案内容。
- `runner/verify.py` 仅包含通用字段名/流程（如 `hidden_tests_dir`、`hidden_test_pass_ratio`），未内嵌具体 hidden 测试。
- `result.json` 仅保留逐题通过状态/质量分/通用原因；stderr/stdout 中无 hidden 内容命中。
- skill 文本无具体题号/答案/断言；`SKILL_AUDIT.md` 的结论与实际文件指纹一致。

## 结论

- **结构完整性：通过**。两个目录共 39 文件，与 `SHA256SUMS` 条目完全一致，39/39 sha256 校验 OK，0 缺失、0 多余；关键数值在 summary/result/comparison/report 之间自洽。
- **权限：通过**。全部 `mch:mch`，目录 555 / 文件 444，只读、无异常、无特殊文件。
- **密钥/凭证与 hidden 内容：通过**。未发现密钥、凭证、私密 home 文件或 hidden 测试/答案内容；openworker 日志显示回退 `PROJECT_TASKS.md` 在 5/5 repeat 首读成功，stderr 空，无 proxy 404。
- **非阻塞发现**：
  1. skills `README.md` 引用不存在的 `RESULTS.md`（应为 `RESULTS_10M.md`）；
  2. skills `README.md` 仍称 OpenWorker 旧 5/5 `rc=1` 为“proxy/基础设施失败”，与已澄清的 harness 长 prompt 拒绝根因不一致；
  3. openworker `mean_completeness=0.97502` 为舍入均值，严格值 `0.97500`（312/320）；
  4. skills 共享快照不含原始 run 的 result/summary/prompt/日志（openworker 亦不含 prompt/workspace/verify 快照），相关运行级声明需依赖来源数据目录复核；
  5. 3 个文件含 `/home/mch/...` 本机路径字面量（无凭证/私密文件），仅在“禁止任何 home 路径字符串”口径下需脱敏。
- **建议**：上述 1、2 可直接修正文档；3 可在报告中注明口径；4 可在 README 增加“原始 run 不随共享快照分发”说明；5 按仓库/共享发布的脱敏口径决定是否处理。均不阻塞当前证据作为 10m 诊断与 OpenWorker 修复后 30m 事实记录使用。
- 本次审计未修改共享目录，未读取或打印任何密钥/凭证；未写入除本文件外的其他文件。
