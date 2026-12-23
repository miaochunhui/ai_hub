# OpenWorker 30m 长 Prompt 回退验证报告

验证对象：`/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}/openworker`

验证结论：**回退机制 5/5 生效；无 proxy / model_not_found 错误；无 hidden/proxy 泄漏。** 5 个 run 均以 `returncode=0` 完成，原始 80,805 字节项目规格完整落盘到 workspace 的 `PROJECT_TASKS.md`，实际传给 OpenWorker harness 的 prompt 为 297 字节短指针。未完整通过的任务属于交付质量失败，不是基础设施失败。

## 1. 逐运行结果

| Run | wall_s | rc | timed_out | complete | completeness | tasks_passed/planned | failed tasks |
|---|---:|---:|---|---:|---:|---:|---|
| r1 | 421.028 | 0 | false | true | 1.0000 | 64/64 | 无 |
| r2 | 385.586 | 0 | false | false | 0.9219 | 59/64 | data-structures-04, cli-tool-06, cli-tool-07, cli-tool-08, log-summary |
| r3 | 400.206 | 0 | false | false | 0.9844 | 63/64 | data-processing-03 |
| r4 | 438.596 | 0 | false | true | 1.0000 | 64/64 | 无 |
| r5 | 430.392 | 0 | false | false | 0.9688 | 62/64 | json-to-env, data-structures-04 |

汇总：

- 5 次整体交付耗时：总和 2075.808 s，均值 **415.162 s**，中位数 421.028 s，最小 385.586 s，最大 438.596 s，样本标准差 21.874 s。
- 完整交付（complete=true）：**2/5**（r1、r4）。
- 任务级通过：**312/320 = 97.5%**（即 5 次 completeness 的总体均值 0.975；与各 run 四舍五入后的均值一致）。
- 失败任务实例共 8 个，涉及 7 个不同 task ID；`data-structures-04` 在 r2、r5 重复失败。
- 全部 run 均 `returncode=0`、`timed_out=false`、`run_error=null`；`summary.json` 与 `result.json` 的各项指标逐项一致。

## 2. PROJECT_TASKS.md 与短指针检查

| Run | workspace/PROJECT_TASKS.md | bytes | 与 prompt.txt 完全一致 | SHA-256 | harness trace request | stdout 首个工具调用 | stderr |
|---|---|---:|---|---|---|---|---|
| r1 | 存在 | 80805 | 是 | `79ed9c305e4d156a5bcbe23b696eb3bd3db0fdb9dd08846bdd8698e25696b4f5` | 297 B，短指针 | `read_file PROJECT_TASKS.md`，ok=true | 0 B |
| r2 | 存在 | 80805 | 是 | 同上 | 297 B，短指针 | `read_file PROJECT_TASKS.md`，ok=true | 0 B |
| r3 | 存在 | 80805 | 是 | 同上 | 297 B，短指针 | `read_file PROJECT_TASKS.md`，ok=true | 0 B |
| r4 | 存在 | 80805 | 是 | 同上 | 297 B，短指针 | `read_file PROJECT_TASKS.md`，ok=true | 0 B |
| r5 | 存在 | 80805 | 是 | 同上 | 297 B，短指针 | `read_file PROJECT_TASKS.md`，ok=true | 0 B |

核对细节：

- 每个 run 的 `prompt.txt` 为 80,805 字节原始项目规格；`workspace/PROJECT_TASKS.md` 与之逐字节相同，且 5 个 run 的 SHA-256 完全一致，说明回退落盘没有截断、转码或改写。
- 每个 run 的 `home/openworker/projects/*/trace-*.json` 中，turn 的 `request` 字段均为 297 字节短指针（与 shim 中指针文本逐字节一致），模型为 `modelhub/deepseek-flash`，turn 状态 `completed`。
- 每个 run 的 `stdout.log` 第一个 `tool_start` 都是 `read_file`，路径 `PROJECT_TASKS.md`，且对应 `tool_end` 为 `ok=true`；随后各 run 以 5–10 次分块读取继续读取该文件，全部成功。
- 运行结束后 `PROJECT_TASKS.md` 仍在 workspace 中且内容未被修改；workspace 顶层仅有 `PROJECT_TASKS.md` 和 `tasks/`，`.openworker-coding.lock` 均在结束时清除。

## 3. proxy / model_not_found / hidden 泄漏检查

- `stderr.log`：5/5 为 0 字节，无任何内容。
- `stdout.log`：检索 `proxy`、`model_not_found`、`MODELHUB_API_KEY`、`OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`local-proxy`、`127.0.0.1:18199`、`Bearer `、`Authorization:`，5/5 命中数均为 0。
- workspace 全文件扫描：`hidden`、`hidden_tests`、`proxy`、`model_not_found`、上述 key/env 名及本地 proxy 地址命中数均为 0；未发现符号链接；仅出现各任务自带的 `.gitignore` 隐藏文件，无额外隐藏测试或代理配置。
- manifest 中 `hidden_tests_dir` 完整路径在 `stdout.log`/`stderr.log` 中命中数均为 0；未读取或输出任何 hidden 测试内容。
- run 级 `home/openworker/config.json` 按设计仅引用环境变量名 `MODELHUB_API_KEY` 并指向本地代理配置，不包含真实密钥值；未出现在 workspace、stdout 或 stderr 中。shim 注入的 API key 值为 `local-proxy` 占位值，无可泄漏真实凭证。
- 结论：**未发现 hidden 内容或 proxy 配置/错误向交付 workspace、stdout、stderr 泄漏。**

## 4. Shim 回退代码核对

核对文件：`ops/aihub-benchmark/owteams_shim.py`（工作区当前修改版）

- 第 24、29–35 行：读取 stdin 的完整 prompt；当 `len(prompt) > 40000` 时，将原始字节原样写入 `repo/PROJECT_TASKS.md`，然后把 stdin prompt 替换为 297 字节短指针。30m 64 题 prompt 为 80,805 字节，满足 `>40000`，实际 trace 证明回退路径生效。
- 第 36–45 行：保留原有 OpenWorker/ModelHub 调用配置与模型参数（`modelhub/deepseek-flash`、`--approval-mode bypass-approvals`、`--sandbox off`、`--prompt-file -`、`--format json` 等），未改变评测协议；环境变量仅使用 `local-proxy` 占位值。
- 第 47–53 行：超时返回 124；正常透传 stdout/stderr 与子进程退出码；本次 5 个 run 均未触发超时。
- 第 54–58 行：运行结束后清理 `.openworker-coding.lock`；5 个 run 的 workspace 中均确认无残留锁文件。
- `run_project.py` 侧仍将原始完整 prompt 写入 run 目录的 `prompt.txt` 并交给 `run_sixarm.py` 的 openworker `arm_command` 经 stdin 送入 shim；因此 `prompt.txt` 保留完整规格、workspace 落盘文件与之一致、harness 实收短指针，三者形成闭环。

## 5. 异常与说明

- 回退/基础设施层面**无异常**：5/5 rc=0，0 次超时，0 个 `run_error`，0 字节 stderr，无 proxy 或 `model_not_found`。
- 业务结果异常仅体现为 r2（5 题）、r3（1 题）、r5（2 题）未通过独立 verifier，导致这 3 个 run `complete=false`；r1、r4 为 64/64 全通过。
- 观察项：首次 `read_file PROJECT_TASKS.md` 的输出为截断预览（16,169 字符），模型随后分块继续读取并正常完成；这不影响规格可见性，也无需修改 shim。
- 未在报告中记录任何 hidden 测试内容、验证器内部细节或真实凭证。
