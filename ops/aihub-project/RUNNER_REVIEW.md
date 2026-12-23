# RUNNER_REVIEW — 项目级整档交付 runner 与 3m/10m 结果审查

审查对象：`ops/aihub-benchmark/run_project.py`（+ 其依赖 `run_sixarm.py` / `verify.py`）与项目级结果数据
`/hf3fs-jd/data/tmp/aihub-project-20261223/`（3m 5 repeats + 10m 5 repeats）。
审查方式：只读取数据与代码，未修改 runner（10m 仍在跑），未启动任何 agent，未读取密钥/宿主 auth 配置。

口径基线（当前正式口径）：**每个 (harness × 档位/题库 × repeat) 一个完整项目交付环境**，一项目一工作区一进程；不按单题拆容器/沙箱/cgroup/逐题 timeout；关注 **completeness + 整体交付 makespan**；3m cap=180s、10m cap=600s；独立 verifier 在交付后校验。
本文所有"成绩"均来自 project 级数据；旧 `run_sixarm` 的 30m 多题库**逐题**结果只属历史/旧协议，不作为新结论依据。

审查快照元信息（便于复现/对账）：

| 项 | 值 |
| --- | --- |
| 审查数据截止 | 2026-12-23 11:23 CST（3m 5/5 repeats + 10m 5/5 repeats 全部 summary.json 就绪） |
| `run_project.py` sha256 | `6f7fcddb8db3492d…` |
| `verify.py` sha256 | `f626929feb9b74df…` |
| `run_sixarm.py` sha256 | `2c1e9e3751abdbbc…` |
| 题库 manifest | `/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/manifest.json`（`aihub.benchmark30.v1`，64 tasks）sha256 `14ae81759e0fcdb3…` |
| 档位任务集 | 3m = 8 tasks，10m = 24 tasks，cap 180s / 600s |
| project prompt | 3m 9,563 B（sha256 `e5ad9f97288aec62…`），10m 29,928 B（`ef7015a578e74a68…`） |

---

## 1. 总体结论（TL;DR）

1. **架构符合当前项目级整档交付口径**：`build_bundle` 为每个 (tier, repeat, arm) 建一个 workspace（`tasks/<task_id>/` 并列放全部任务），`run_one_arm` 只 `Popen` 一次、只用 tier 级 `cap` 硬杀（`killpg` SIGKILL），交付阶段**没有**逐题沙箱/逐题 timeout/cgroup；verifier 在交付进程退出后对**交付快照副本**逐题独立校验。这一核心口径在代码与数据上都成立。
2. **语义层面有 3 个必须统一的报告问题**（不是 bug，但会导致结论误读）：
   - `complete` 单布尔把"三件事"混在一起（24 题全过 + 未超 cap + 无 run_error），于是 dsh 出现 `completeness=1.0` 但 `complete=false`（3m 4/5、10m 已出现的 repeat 全部如此），下游 `comparison.json` 把它算成 `complete_rate=0.2`，与 `completeness_mean=1.0` 并存 → **严重误读风险**。
   - 超 cap 的 `wall_s` 是**右删失（censored）下界**（恒等于 180.0/600.1），不能当实测 makespan 与未删失样本一起算均值/中位数。
   - `quality_mean` 饱和在 5.0（1120 次 task 校验里 1117 次 = 5.0，2 次 = 4.67，1 次 = 4.4），几乎无区分度；`verdict=fail` 但 quality 4.4–4.67/5.0（88–93%）也不适合单独呈现。
3. **完整性/归因有 1 个实证缺陷（+1 个同类风险）**：3m 的 2 次 `completeness=0.875`（pi r1、antigravity r4）都且仅都失败在 `log-summary` 的同一条 hidden 断言 `test_message_spacing_preserved`，它要求的"message 去掉尾部空白、保留内部连续空格"在 prompt 与 repo README 中**均未文档化**（README 只说 "message may contain spaces"）。这属于**规范歧义被记到 arm 头上**，不是能力差异。10m 唯一一次失败（codex r2 `bugfix-03`）则是**真实实现缺陷但只在 hidden 边界暴露**：`from_roman("I ")` 因未校验下一字符直接 `_VALUES[text[index+1]]` 抛 `KeyError` 而非 `ValueError`（prompt 已写"非规范/未知字符 raise ValueError"，归因正确，但 visible 测试全通过 → 再次印证 hidden 边界决定分数）。
3b. **`complete` 判据漏掉信号死亡（实证）**：`10m/r2/antigravity` `returncode=-7`（SIGBUS），`stdout.log`/`stderr.log` **均为 0 字节**（`--output-format json` 全量缓冲，崩溃即丢全部轨迹），但 `complete=true` 且 completeness=1.0 —— `complete` 只看 `timed_out`/`run_error`，不看 `returncode`。这是一次**基础设施/信号级故障**，必须单列并重跑，不能当"干净完成"。
4. **公平性/隔离的主要缺口在"非交付侧"**：交付前无任何文件系统隔离（agent 可读题库 hidden tests 目录、同 tier 其他 arm 的 workspace、runner 源码），verify 子进程沿用 `os.environ.copy()`（若 shell 导出了 key 会被被测代码读到），7 臂在同一主机并发且无资源隔离，模型/effort 只在部分 arm 里被 pin（dsh 依赖宿主 `~/.dsh`+`modelhub.env`，codex 依赖宿主 `~/.codex/config.toml`），openworker 额外经 shim + 本机共享代理 `127.0.0.1:18199`。
5. **已核查的作弊/越界行为：未发现**。全量扫描 70 个 `stdout.log`（交付轨迹）：无任何一处访问 `aihub-30m-banks*`（题库/`hidden_tests`）、无任何一处引用其他 arm 的 run 目录、无 subagent/Task 调用痕迹；32 个任务 fixture 中无 hidden 测试内容泄漏；交付 workspace 顶层只有 `tasks/`（无 `.git` 残留）。
6. **3m 与 10m 任务集不互斥**：`lru-cache`、`task3-migration-config` 同时出现在 3m(8) 与 10m(24) 里（同一 manifest task id = 同一 fixture + 同一 hidden 集）。跨档复用会引入跨档相关性并稀释 10m 的难度覆盖，需要明确"是否允许复用"，若不允许应替换 10m 中这两个 id 并重跑 10m。
7. 修复建议见 §6（P0/P1/P2），**当前不要动 runner**（10m 还在跑）；其中 P0 全部是"报告/文档/数据保留"层面的改动，可在不改变已产生数据的前提下补齐。

---

## 2. 逐项检查

### 2.1 一项目一环境 / 一进程 —— 通过

代码证据（`run_project.py`）：

- `build_bundle()`：`run_dir = out_root/tier/r{rep}/{arm}`，`workspace = run_dir/workspace`，`tasks_root = workspace/tasks`；**每个任务一个子目录** `tasks/<task_id>/`（`copytree(fixture)`，忽略 `__pycache__/*.pyc/.git`），随后统一 `chmod +w`。整档任务在**同一个 workspace、同一次会话**里交付。
- 基线快照 `baselines[tid] = verify.snapshot_repo(dst)` 在**交付前**（copy 完成后）采集，写 `run_dir/baseline.json`，并**保留在内存**用于后续校验（见 2.3）。
- `run_one_arm()`：`subprocess.Popen(cmd, cwd=workspace, env=e, start_new_session=True)` —— 每个 (tier, repeat, arm) **恰好 1 个进程组**；`communicate/wait(timeout=TIERS[tier]['cap'])`，超时 `os.killpg(getpgid(pid), SIGKILL)`。
- 交付期**唯一**的时间约束是 tier 级 `cap`（3m=180、10m=600）。代码里不存在逐题 timeout、逐题容器、逐题沙箱、cgroup、`per_task_*` 之类的分支（已 grep 确认 `timeout` 只出现在 cap 与 verify 侧的 `test_timeout_s=60`）。

需要注意的两点（非违背口径）：

- **verify 侧有 60s/phase 的单题测试超时**（`verify_episode(..., test_timeout_s=60)`）。这不是交付期逐题 timeout，属于**校验**成本上限；实测余量充足（见 2.3）。建议在文档里显式写明"60s 是校验超时，不是交付预算"，避免与"不设逐题 timeout"的口径混淆。
- **进程组只有一层**：所有 arm 的 harness 都以 `--dangerously-bypass-*` / `bypassPermissions` / `DSH_PERMISSION_MODE=danger-full-access` / owteams `--sandbox off` 运行，即"一个项目环境内不做逐题隔离"是自洽的；但 harness 自己拉起的子进程若 `setsid` 脱离进程组，`killpg` 不会回收（当前数据里未观察到残留孤儿进程，因 owteams/opencode 均未自建 session）。建议超时后额外做一次"按 cwd/环境匹配的残留进程清理"。

### 2.2 任务工作区是否独立于 hidden tests —— 通过（静态）；运行时无隔离（风险）

- **静态隔离成立**：manifest 里 32 个 tier 任务的 `hidden_tests_dir` 都在题库侧（`tasks/<tid>/hidden_tests`），而交付 workspace 只 `copytree(fixture_rel)`（= `tasks/<tid>/repo`），已程序化核对：`hidden_tests_dir` 无一落在 `fixture_rel` 之内；grep 32 个 fixture 的 `repo/` 无 `hidden_test`/`hidden test` 字样；交付 workspace 顶层只有 `tasks/`。
- **校验时也不会污染交付快照**：verify 前把 `workspace/tasks/<tid>` 再 `copytree` 到 `run_dir/verify/<tid>/repo`，hidden 测试以 `PYTHONPATH = [repo, hidden_dir, …]` 指向题库目录、`cwd = verify/<tid>/repo` 运行；**交付 workspace 本身在校验期不被读写**。
- **但运行期零隔离**：交付进程以 `cwd=workspace` 运行在宿主上、同 uid、无 namespace/mount 隔离，理论上可以读取：
  - 题库 `/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/tasks/*/hidden_tests/*`（hidden 测试明文在盘上）；
  - 同 repeat 其他 arm 的 `workspace/` 与 `result.json`（都在同一 `out_root/tier/rN` 下）；
  - runner/verifier 源码。
  当前证据是"未被利用"（见 §1.5 的全量轨迹扫描），但这是**竞争性评测的完整性缺口**，不是可以长期依赖的假设。修复建议见 §6-P1#6。
- **verify 期路径遮蔽风险（低，但值得关掉）**：`PYTHONPATH` 里 `repo` 排在 `hidden_dir` 之前，且 `python -m unittest` 会把 `cwd=repo` 放在 `sys.path[0]`。理论上可在 repo 内用同名模块遮蔽 hidden 测试依赖的辅助模块，或用 `sitecustomize.py` 在被测代码加载阶段插入逻辑。**实测缓解成立**：64/64 任务的 `allowed_paths` 都是**精确文件路径**（无目录、无通配符，已程序化核对），因此新增任何文件都会触发 `disallowed_changes` → integrity gate → `quality=0` 且 `verdict=fail`。建议再加 `PYTHONNOUSERSITE=1`、`-B`，并把 hidden 目录放到 `repo` 之前（hidden 只 import 被测模块，用 `sys.path.insert(0, REPO)` 已显式处理，见 hidden 测试首行）。

### 2.3 verifier 是否"交付后独立校验" —— 通过，但有 3 个可审计性缺口

成立的部分：

- **时序独立**：`verify.verify_episode` 在交付进程 `wait()`/`killpg` 之后才被调用，逐题循环校验。
- **状态独立**：交付前基线（`baselines`，内存 dict）→ 写 `verify/<tid>/baseline.json`；被校验的是**交付快照副本** `verify/<tid>/repo`。即使 arm 篡改 `run_dir/baseline.json`（在 workspace 的父目录，可写），也不影响校验，因为校验用的基线与这个磁盘文件无关（runner 直接写内存里的 `baselines`）。这一点做得对。
- **判据合理**：`verdict=pass` 需 `integrity.ok` 且 visible、hidden 两阶段 `passed`（`exit_code==0` 且 `tests_run!=0` 且未 timeout）；`quality = 0` 若 integrity 失败，否则 `2*visible_ratio + 3*hidden_ratio`。
- **单题 verify 异常不崩整轮**：`try/except → verdict=fail, reasons=['verify exception: …']`，可区分于真实测试失败（本批 70 次运行共 1120 次 task 校验，无一次 verify 异常）。
- **校验超时余量充足**：全部 verify 日志里最长单阶段测试耗时 **0.407s**（远小于 60s），无任何 `timed_out` 标记；2240 份 visible/hidden 日志（1120 题 × 2 阶段）均正常产出测试运行。

缺口：

1. **完整 verify 证据未落盘**：`run_project.py` 只把 `{task_id, passed, quality_score, reasons, verify_dir}` 写进 `result.json`，**没有**写 `verify.json`（integrity 的 `added/removed/modified/protected_changes/disallowed_changes`、两阶段的 `pass_ratio` / `duration_s` / `timeout_s` / `tests_run`）。而 `verify.py` 的 `main()` 才会写 `verify.json`，runner 走的是函数调用。结果：**integrity gate 是否触发过，无法从结果数据审计**（只能重跑 verify）。
2. **verify 与 runner 同进程、同 uid、同环境**：`build_test_env()` 用 `os.environ.copy()`，而 runner 用 `env = os.environ.copy(); env['MODELHUB_API_KEY']=key` 给交付子进程（未污染 `os.environ`，这点 OK）；但如果启动 runner 的 shell 已 `export MODELHUB_API_KEY`/`ANTHROPIC_AUTH_TOKEN`，**被交付代码在 verify 期能通过环境变量读到密钥**。建议白名单构造 env（剔除 `*API_KEY*`/`*TOKEN*`/`*AUTH*`）。
3. **verify 无总预算、耗时未计入任何指标**：`max_wall_seconds=None`（单阶段仍 60s 上限，24 题×2 阶段极端可达 ~48min 无全局闸门）；且 `wall_s` 在 verify 之前就结算，**校验尾巴不在 makespan 里也不在任何结果字段里**。实测校验尾巴（最后一次 `result.json` 落盘 − 最后一个 arm 的 `ended_at`）：3m ≈ 3–4s/repeat，10m ≈ 11s/repeat，量级小但口径上应记录。

### 2.4 completeness 与 makespan 语义

`completeness = round(tasks_passed / tasks_planned, 4)`，`tasks_passed` 由**独立 verifier** 对交付快照逐题给出 `verdict=pass` 计数；`tasks_planned` 固定等于档位任务数（8 / 24），不存在"跳过算过"或分母漂移。定义正确、可复算。

需要改进的语义点：

| 字段 | 现状 | 问题 | 建议 |
| --- | --- | --- | --- |
| `completeness` | 0–1 连续值（唯一一次 0.875 出现在 3m） | 无误，但和 `complete` 混用时被覆盖 | 保留为主指标 |
| `complete` | `passed==planned and not timed_out and not run_error` | **三重语义打包 + 漏判信号**：把"交付是否完整"与"进程是否干净退出/未触及 cap"混为一谈（dsh 3m 4/5、10m 4/5 判 false 而 completeness=1.0，下游 `comparison.json` 得到 `complete_rate=0.2` + `completeness_mean=1.0` 的自相矛盾组合）；且 `returncode=-7`（10m r2 antigravity SIGBUS）仍被判 `complete=true` —— 信号死亡完全没被检查 | 拆成 `delivered_complete=(completeness==1.0)`、`clean_exit=(not timed_out and returncode==0 and not run_error)`、`full_success=两者与无 verify 异常`；`returncode<0` 单独记为 `infra_error` |
| `wall_s` | 交付子进程 Popen→结束 | **超 cap 的样本是右删失下界**（3m 恒为 180.0–180.05，10m 600.08），与未删失样本混合统计会低估真实耗时、并让"均值/中位数"受 cap 值支配 | 输出 `censored: true/false`；报告 `≥cap (censored)`；统计只用未删失子集或做删失估计（如 Kaplan–Meier / 报"完成率 @ cap"） |
| `makespan` | 只有 per-arm `wall_s` | ① 无 tier/repeat 级 makespan 字段（`summary.json` 无 `started_at/ended_at`）；② **批次 makespan 几乎恒等于 cap**：3m 5/5 repeat 均 **181s**（dsh/codex 总有人顶 cap），10m 4/5 repeat = **601s**（dsh 顶 cap）、仅 r3 = 490s（dsh 489.3s 干净收尾）→ 批次 makespan 基本无区分度，且 4/5 是删失值 | 分开报：`arm_makespan_s`（每 arm，带 censored 标注）、`batch_makespan_s = max(arm wall)`、`batch_makespan_censored`；并在 `summary.json` 记录 `started_at/ended_at/verify_tail_s` |
| `quality_mean` | 0–5，均值 | 饱和：1120 次校验里 1117 次 = 5.0，2 次 = 4.67，1 次 = 4.4；`verdict=fail` 仍得 4.4–4.67/5.0（88–93%），单看分数会严重美化失败 | 主报 `completeness`；`quality_mean` 仅作为"部分完成度"辅助列，且与 `verdict` 同时呈现；或改为 `failed_task_credit = quality/5` 并在失败样本上标注 |

补充：`completeness` 是**二值 verdict 的均值**（每任务 pass/fail），`quality_score` 是**同一次校验的部分分**（`2*visible_ratio + 3*hidden_ratio`）。两者分母相同但含义不同：`completeness=0.875` 对应 `quality_mean=4.9588`；`quality=4.67` 对应 hidden 9 项中 1 项失败（8/9 → 3*0.8889=2.67，+2.0 visible = 4.67）——本文用它反推了失败粒度，这是目前**唯一**能定位失败细节的途径（因为没存 `verify.json`），也正好说明 §2.3 缺口 1 必须补。

### 2.5 timeout 但 completeness=1.0 的情况如何报告（dsh / codex）

实测所有超时样本，逐条归因（读 `stdout.log` 尾部事件流）：

| run | wall | completeness | 尾事件 | 归因类别 |
| --- | --- | --- | --- | --- |
| 3m r1 dsh | 180.05 | 1.0 (8/8) | `tool_result → step_end → step_start(step 26)`，正在做 task8 的 ad-hoc 边界自检 | **post-delivery overrun**（交付已完整，harness 无终止条件，继续自检到被杀） |
| 3m r2 dsh | 180.02 | 1.0 | 同上（step_start） | post-delivery overrun |
| 3m r3 dsh | 180.00 | 1.0 | 同上 | post-delivery overrun |
| 3m r5 dsh | 180.00 | 1.0 | 同上 | post-delivery overrun |
| 10m r1 dsh | 600.08 | 1.0 (24/24) | `tool_result → step_end → step_start(step 57)` | post-delivery overrun |
| 3m r3 codex | 180.05 | 1.0 | `item.started → item.completed`（仍在工作/收束） | **cap-cut at finish line** |
| 3m r4 codex | 180.05 | 1.0 | `… → phase:"final_answer" → turn.completed` | **post-delivery teardown cut**（已输出最终交付摘要，随后在收尾/退出阶段被杀） |
| 3m r4 dsh（对照） | 140.68 | 1.0 | 干净退出 rc=0 | clean，说明 dsh 并非无法退出，只是**大多数时候会多做自检** |
| 10m r2/r4/r5 dsh | 600.08 | 1.0 (24/24) | `step_start` 仍在推进 | post-delivery overrun |
| 10m r3 dsh（对照） | 489.3 | 1.0 (24/24) | 干净退出 rc=0 | clean（10m 唯一一次 dsh 未触 cap） |
| 10m r2 antigravity | 262.5 | 1.0 (24/24) | 无日志（0 字节） | **infra：rc=-7 SIGBUS，非超时、非模型失败** |

**结论**：`timed_out=true && completeness=1.0` 不是"评测把完成算失败"，而是"**交付完成时刻早于 cap，但 harness 未在 cap 内退出**"。这类样本必须单独成一个类别，而不是并进 `complete=false` 的失败率。

建议的报告口径（可直接上结果页）：

- 三分法（互斥）：① `clean_complete`（completeness=1.0 且未触 cap 且 rc=0）；② `complete_but_capped`（completeness=1.0 但触 cap，`censored=true`）；③ `incomplete`（completeness<1.0）。
- makespan 报法：
  - `dsh` 3m = **完成 5/5（completeness 均值 1.0），其中 4 次触 cap，性能下界 ≥180s（4 次删失）**；唯一未删失样本 140.7s 证实其真实交付时间 < cap，但**无法**据此宣称其典型 makespan。
  - `codex` 3m = **完成 5/5，2 次触 cap（r3/r4，其中 r4 已发出 final_answer 后被杀）**，未删失 3 次为 175.2 / 164.1 / 178.3s → 其分布紧贴 3m 的 cap，**3m 档风险最高**（cap 内成功 60%）；10m 上 codex 5/5 未触 cap（中位 396s），说明"贴 cap"是 3m 档规模下的现象。
  - `dsh` 10m = **完成 5/5，4 次触 cap，1 次 489.3s 干净收尾** → 与 3m 完全同型（overrun），10m 规模下仍有 1/5 在 cap 内收尾。
  - 严格并行报 `cap 内干净完成率`：3m = pi 4/5、opencode 5/5、claude-code 5/5、dsh 1/5、codex 3/5、antigravity 4/5、openworker 5/5；10m = pi 5/5、opencode 5/5、claude-code 5/5、dsh 1/5、codex 4/5、antigravity 4/5（其中 1 次为 SIGBUS，非超时）、openworker 5/5。
- **不建议**把"触 cap 但 completeness=1.0"计成失败（会错杀 dsh），也**不建议**把它的 wall 当作实测 180/600 参与均值（会把删失当测点）。两者都是错误归因。
- 若要根治 dsh 类 overrun：在项目 prompt 收尾语里明确"所有任务完成并自测后立即输出摘要并结束，不要做额外自检"，或在 arm 配置上加 `max-steps/max-turns`（比提高 cap 更省时且不改变口径）。codex 类边界情况建议定义"final_answer 后 X 秒宽限"，并保留 `wall_to_final_answer`（当前日志没有统一时间戳字段，属可观测性缺口，见 §6）。

### 2.6 公平性

| 项 | 现状 | 影响 | 建议 |
| --- | --- | --- | --- |
| 并发 | 每 repeat 内 `ThreadPoolExecutor(max_workers=len(arms))` → **7 臂同时**跑在同一主机，无 cgroup/CPU/IO 隔离 | makespan 互相干扰；任一臂 CPU 密集（如 10m 全量测试）会拉长他人 wall_s；这是"观测条件下的 makespan" | 记录主机负载/CPU 数；长档（10m/30m）降低并发或加限额；报告中声明 |
| 重复 | repeats 串行（r1..r5），同 repeat 内 7 臂并发 | 好处：无跨 repeat 干扰；坏处：与并发耦合 | 保留，但记录每 repeat 的起止与批次 makespan（见 §2.4） |
| 模型 pin | pi（`--model deepseek-flash --thinking max`，代码内 pin）、opencode（`modelhub/deepseek-flash#max`）、claude-code（`ANTHROPIC_MODEL=deepseek-flash`）、codex（`--model deepseek-flash`）、antigravity（`--model deepseek-flash`）、openworker（shim 内 `modelhub/deepseek-flash`）、**dsh 无 `--model`**，靠复制宿主 `~/.dsh/*` + `~/.config/modelhub.env` 决定 | dsh 的模型/参数**未被 runner pin**，宿主配置一改就静默改变实验条件；跨 repeat 可比性靠外部假设 | runner 显式 pin，并把解析出的 model/effort 记入 `result.json`（`run_sixarm` 有 `run_version` 记录版本，`run_project` **没有**记录任何 harness 版本/模型 → 可复现性缺口） |
| 推理预算 | pi `--thinking max`、opencode `--thinking … #max`、claude-code `CLAUDE_CODE_EFFORT_LEVEL=max`、antigravity `--effort high`、codex 无 effort 旗标、dsh `--profile headless` | 各臂"思考预算"不对齐，makespan 差异含预算差异 | 需在结果页声明为"各 harness 推荐配置";若要严格对齐，统一 effort 并复跑 |
| 无效配置 | antigravity `--print-timeout 880s`（> 3m 180s / 10m 600s cap） | 该参数永远不生效，靠外层 kill | 清理或与 cap 对齐，避免误读为"antigravity 允许 880s" |
| openworker 路径 | 经 `owteams_shim.py` 子进程 + 本地代理 `http://127.0.0.1:18199/v1`（`responses` API），该代理是**共享**进程（当前由其他用户会话持有） | 多一跳 + 共享代理的排队/重试会算到 openworker 的 wall_s；与直连臂不同源 | 改为直连 gateway，或至少记录代理状态/版本；shim 里 `AIHUB_OPENWORKER_TIMEOUT=1800` 无效值也应清理 |
| prompt | 把每任务 `prompt.txt` **原样拼接**进项目 prompt（10m = 29.9KB，24 段），每段都带 "Do not use subagents or workflows" + "Finish with a one-paragraph summary and the test result"，与项目级 "Finish with a concise summary…" 冲突 | 指令噪声/冲突；对"是否该在结束时长篇总结"给出矛盾信号（可能加剧 overrun）；不同 arm 对多轮重复指令的遵从度不同 → 隐性不公平 | 模板化：项目级指令 + 每任务只保留契约段（去掉收尾语/子代理语/跑测语），并记录 prompt sha256 |
| 任务集 | 3m/10m 共享 `lru-cache`、`task3-migration-config` | 跨档相关性；10m 有效独立任务 22/24 | 明确是否允许；不允许则替换并重跑 10m |
| 任务难度口径 | 3m=8 题/180s、10m=24 题/600s（都是"整档交付"预算，不是单题预算） | 3m 实测多数臂 ~30–70s，10m 多数臂 ~150–510s → 3m 对多数臂**偏松**（cap 未被有效约束），10m 开始有区分度（dsh 顶 cap、openworker 513s） | 若希望 3m 有区分度，靠"更严的 cap"或"更多任务"，不要改成逐题 timeout |

### 2.7 完整性 / 错误归因

1. **已定位的规范歧义（实证）**：3m `log-summary` hidden `test_message_spacing_preserved`：
   输入 `2026-01-01T00:00:00Z ERROR  disk  full  \n`，断言 `error_messages == ["disk  full"]`（**去尾部空白、保留内部双空格**）。
   prompt/README 只说 "每行三个空白分隔字段…message 可含空格"，**未**规定 message 需 rstrip。
   实测 pi r1 与 antigravity r4 的交付实现均为 `line.split(None, 2)`（这是对 README 最自然的实现），产出 `["disk  full  "]` → 隐藏断言失败 → `verdict=fail` → `completeness 0.875`、`quality 4.67`。
   **归因结论**：这是 hidden 测试的隐式要求，不是 arm 的契约违反。32 个 tier 任务的 hidden 测试普遍多于 visible（hidden 5–19 条 vs visible 3–15 条），此类"只存在于 hidden 的细节要求"存在系统性风险 → 建议做一次 prompt/README ↔ hidden 的系统审计（本文已核查 `cli-tool-02/03`、`feature-04` 的 trailing/whitespace 断言均在 README 有文档，属正常；`log-summary` 是当前唯一发现的例外）。
2. **runner 顶层异常会静默丢臂**：`run_one_arm` 抛异常（如 `build_bundle`/`prepare_home` 失败）时，`main()` 只 `print('PROJECT_ARM_ERROR …')`；既不写 `result.json`，`summary['arms']` 里也就**没有该臂**（无占位、无 error 字段）→ 结果页会少一行而不是显示失败。应写 `result.json`（含 `run_error`）并计入 summary。
3. **runner 自身日志未落盘**：`PROJECT_START/PROJECT_ARM_DONE/PROJECT_REP_DONE/PROJECT_TIER_DONE` 只打到 stdout，`out_root` 下没有 `run.log`/`tier_summary.json`；`summary.json` 也没有 `started_at/ended_at/tier 级聚合`。当前批次 makespan 只能用各臂 `result.json` 的 `started_at/ended_at` 反推（已据此算出 3m 每 repeat 批耗时 181s）。
4. **无 harness 版本/模型记录**：`run_project.py` 未调用 `six.run_version()`，`result.json`/`summary.json` 里没有 harness 版本、模型名、二进制路径 → 复现与审计缺环（`run_sixarm` 是有的）。
5. **环境噪声（不影响判分但应记录）**：claude-code 的 `stderr.log` 有 `[claude-code:unrecognized_model] {"model":"deepseek-flash",…}`（每 repeat 都有），codex 的 `stderr.log` 有 `Reading prompt from stdin...`；这些属正常噪声，建议在结果页注明"非错误"。
6. **verify 异常与测试失败已可区分**（`reasons` 前缀不同），良好。
7. **旧协议隔离**：`run_project` 与 `run_sixarm` 共享 `verify.py`（同一套 `allowed_paths/protected_paths/quality` 公式）与 `prepare_home/arm_command`，因此新结果的**校验判据**与旧逐题结果同源；旧 30m 多题库逐题成绩只可作历史对照，不可与新 project 口径混表。

---

## 3. 3m 结果：5 repeats（cap 180s，8 tasks，7 arms = 35 arm-runs / 280 task 校验）

逐臂（每 repeat 1 行；`*` = 触 cap 被 SIGKILL，`wall` 为删失下界）：

| arm | r1 | r2 | r3 | r4 | r5 | completeness(5 次) | 干净完成率 | 未删失 wall（中位数） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pi | 64.2 (7/8) | 45.8 | 42.7 | 36.2 | 71.5 | 0.875, 1, 1, 1, 1 | 4/5 | 45.8s |
| opencode | 33.3 | 40.4 | 31.9 | 33.4 | 28.2 | 5×1.0 | 5/5 | 33.3s |
| claude-code | 72.6 | 28.2 | 54.4 | 40.4 | 35.9 | 5×1.0 | 5/5 | 40.4s |
| dsh | 180.0* | 180.0* | 180.0* | 140.7 | 180.0* | 5×1.0 | **1/5** | 140.7s（仅 1 个未删失） |
| codex | 175.2 | 164.1 | 180.0* | 180.0* | 178.3 | 5×1.0 | **3/5** | 175.2s |
| antigravity | 95.4 | 101.6 | 82.6 | 60.8 (7/8) | 103.8 | 1,1,1,0.875,1 | 4/5 | 95.4s |
| openworker | 64.4 | 55.7 | 66.1 | 78.3 | 65.6 | 5×1.0 | 5/5 | 65.6s |

汇总：

- 35 arm-runs：**27 clean_complete + 6 complete_but_capped + 2 incomplete**。
- 280 次 task 校验：278 pass，2 fail，**两处失败同一任务同一断言**（`log-summary::test_message_spacing_preserved`，pi r1 与 antigravity r4）→ 见 §2.7。
- **整批 makespan 恒为 181s**（每 repeat 都有人顶到 cap），因此"3m 总交付耗时"这个指标在当前数据下**无区分度**；有信息量的是每臂 `wall_s` 的删失情况与分布。
- 3m 关键异常：
  1. `dsh` 4/5 触 cap，但 completeness 全 1.0 → overrun 类（已定位：持续 ad-hoc 自检，无终止条件）。
  2. `codex` 2/5 触 cap（r4 已输出 `final_answer`+`turn.completed` 后被杀）→ 边界类，风险最高（cap 内成功 60%）。
  3. `pi` r1 / `antigravity` r4 的 0.875 是 hidden 未文档化断言（归因问题，非能力差异）。
  4. `antigravity` wall 跨度 60.8–103.8s（波动 ~70%），`claude-code` 28.2–72.6s（2.6×），单 repeat 方差大 → 至少 5 repeats 的中位数才有意义，不要用单次值排名。

---

## 4. 10m 结果：5 repeats（cap 600s，24 tasks，7 arms = 35 arm-runs / 840 task 校验）

逐臂（每 repeat 1 行；`*` = 触 cap 被 SIGKILL，`wall` 为删失下界；`†` = 非超时异常退出）：

| arm | r1 | r2 | r3 | r4 | r5 | completeness(5 次) | 干净完成 | 未删失 wall（中位数） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pi | 275.8 | 184.8 | 282.1 | 141.5 | 253.7 | 5×1.0 | 5/5 | 253.7s |
| opencode | 157.4 | 129.4 | 171.2 | 232.9 | 134.0 | 5×1.0 | 5/5 | 157.4s |
| claude-code | 386.9 | 260.0 | 292.8 | 333.0 | 432.6 | 5×1.0 | 5/5 | 333.0s |
| dsh | 600.1* | 600.1* | 489.3 | 600.1* | 600.1* | 5×1.0 | **1/5** | 489.3s（仅 1 个未删失） |
| codex | 396.7 | 386.4 (23/24) | 396.0 | 370.3 | 397.5 | 1, 0.9583, 1, 1, 1 | **4/5** | 396.0s |
| antigravity | 343.1 | 262.5† (rc=-7) | 319.6 | 387.4 | 407.7 | 5×1.0 | **4/5**（1 次 SIGBUS，日志 0 字节） | 343.1s |
| openworker | 513.4 | 323.1 | 322.6 | 172.1 | 312.3 | 5×1.0 | 5/5 | 322.6s |

汇总：

- 35 arm-runs：**29 clean_complete + 4 complete_but_capped（dsh r1/r2/r4/r5）+ 1 clean_incomplete（codex r2）+ 1 infra_error（antigravity r2 SIGBUS，但 completeness=1.0）**。
- 840 次 task 校验：**839 pass / 1 fail**，唯一失败 = `10m/r2/codex` 的 `bugfix-03`（`quality=4.4` → hidden 5 项中 1 项 error；`from_roman("I ")` 抛 `KeyError: ' '` 而非 `ValueError`，真实实现缺陷，归因正确；该 run 仍拿到 `completeness=0.9583`、`quality_mean=4.975`，再次显示 quality 指标被饱和掩盖）。
- 批次 makespan：r1/r2/r4/r5 = **601s（删失）**，r3 = **490s**（dsh 489.3s 干净收尾）→ 批耗时完全由"谁顶到 cap"决定；校验尾巴 ≈ 11s/repeat（不计入任何字段）。
- **10m 关键异常**：
  1. `dsh` 4/5 触 cap（completeness 5/5 = 1.0）→ 同 3m 的 post-delivery overrun；r3 = 489.3s 干净收尾是唯一未删失样本。
  2. `antigravity` r2 = **SIGBUS（rc=-7）**，`stdout.log`/`stderr.log` 均 **0 字节**，`complete` 仍为 `true`（§2.4 判据缺 `returncode==0`）；因为 `--output-format json` 全量缓冲，崩溃即丢全部交付轨迹，只剩 workspace 可信（24/24 仍过验）→ 必须重跑该样本，并记为基础设施故障而非模型失败。
  3. `codex` r2 = 唯一 `completeness<1`（0.9583），且失败仅在 hidden 边界（visible 全过）。
  4. 未出现 run_error / verify exception；无环境（API rate limit / 429）重试痕迹（已扫全部 stdout，命中均为 token 计数等误匹配）。
  5. 唯一一次 `rc≠0 且 非超时` 就是 antigravity r2；其余 69/70 次正常退出或被 cap SIGKILL。

---

## 5. 跨档对照与"可比较性"结论

汇总口径（完整样本，70 arm-runs / 1120 task 校验）：

| 指标 | 3m（8 tasks, cap 180） | 10m（24 tasks, cap 600） |
| --- | --- | --- |
| arm-runs | 35 | 35 |
| 交付完整率 `delivered_complete`（completeness==1.0） | 33/35 = 0.943（pi r1、agy r4 各 0.875） | 34/35 = 0.971（codex r2 = 0.9583） |
| task 级 completeness 均值 | 278/280 = 0.9929 | 839/840 = 0.9988 |
| `clean_complete`（未触 cap + rc=0 + 全过） | 27/35 = 0.771 | 29/35 = 0.829 |
| `complete_but_capped`（completeness=1.0 但触 cap） | 6/35（dsh 4、codex 2） | 4/35（dsh 4） |
| `infra_error`（信号死亡，非超时） | 0 | 1（agy r2, SIGBUS） |
| 删失样本数 | 6 | 4 |
| 未删失 per-arm 中位 makespan（快→慢） | opencode 33.3 < claude-code 40.4 < pi 45.8 < openworker 65.6 < antigravity 95.4 < dsh 140.7(1) < codex 175.2 | opencode 157.4 < pi 253.7 < openworker 322.6 < claude-code 333.0 < antigravity 343.1 < codex 396.0 < dsh 489.3(1) |
| 批次 makespan | 5×181s（全删失） | 4×601s（删失）+ 1×490s |
| quality_mean 分布 | 5.0×278，4.67×2 | 5.0×839，4.4×1 |

可比较性结论：

1. **两档的"交付完整率"都已接近上限**（0.943 / 0.971），区分度主要来自 makespan 而非完整性；且两档的 3 次完整性损失中，**2 次是 hidden 未文档化断言（§2.7）**——去除归因偏差后，3m 的实际交付完整率是 35/35、10m 是 34/35（后者为真实 bug）。报告时应把"规范/题库问题导致的扣分"与"模型失败"分开。
2. **cap 内干净完成率**是当前唯一同时反映"交付质量 + 时间预算遵从"的指标：10m 上 dsh 1/5、antigravity 4/5（含1次基础设施故障）、codex 4/5 vs 其余 5/5；3m 上 dsh 1/5、codex 3/5、pi 4/5、antigravity 4/5、opencode/claude-code/openworker 5/5。
3. **不要用批次 makespan（181s / 601s）做排名**：它几乎总是等于 cap，只反映"有没有人顶到 cap"。
4. **3m / 10m 不可直接换算或混算**：任务集不互斥（共享 `lru-cache`、`task3-migration-config`，§2.6），臂间排序也不同（3m: opencode < claude-code < pi；10m: opencode < pi < claude-code），说明 5 repeats + 2 规模下排序不稳定，**任何单档、单 repeat 的结论都不稳**；建议呈现为"cap 内干净完成率 + 未删失 makespan 中位数 + 删失次数"三元组，并标注 repeats=5 的波动范围。
5. 跨档一致性：`dsh` 的 overrun、`codex` 的贴 cap（3m）与 hidden-边界敏感性、`opencode` 的最稳（两档均 5/5 干净且中位最快）、`openworker` 双档 5/5 干净但偏慢（可能与其 shim + 本机共享代理多一跳有关，§2.6）、`claude-code` 双档 5/5 但方差最大（28–73s / 260–433s）。

---

## 6. 修复建议（不改 runner 现状的前提下的清单）

**P0（口径/数据可用性，立刻可做，不依赖重跑）**

1. **拆分 `complete` 语义 + 补 `returncode<0` 为 infra_error**：`delivered_complete=(completeness==1.0)`、`clean_exit=(not timed_out and returncode==0 and not run_error)`、`infra_error=(returncode is not None and returncode<0 and not timed_out)`、`full_success=三者叠加`；`summary.json`/结果页按 §2.5 三分法（加第四类 infra_error）呈现（`clean_complete` / `complete_but_capped` / `incomplete` / `infra_error`）。**下游 `comparison.json` 的 `complete_rate` 目前把 dsh 记成 0.2（3m）、4/5 删失记 0，与 `completeness_mean=1.0` 并列；同时会把 10m r2 antigravity（SIGBUS）计成 clean complete，必须重命名/重算**（建议改叫 `clean_exit_rate`，另加 `delivered_complete_rate`、`infra_error_count`）。
2. **删失标注**：`timed_out=true` 时输出 `censored=true`、`wall_s` 表述为 `≥cap`；聚合统计只对未删失样本求中位数/均值，或输出"cap 内完成率"（生存分析的 censored 口径）。禁止把 180.0/600.1 当实测 makespan 参与均值。
3. **补写完整 verify 证据**：把 `verify_episode` 的返回（整份 JSON：`integrity`、`visible_tests`/`hidden_tests` 的 `pass_ratio/duration_s/tests_run/exit_code`、`scoring`）落到 `verify/<tid>/verify.json`，`result.json` 里存相对路径。当前无法从结果数据审计 integrity gate。
4. **记录 harness 版本 + 解析后模型 + prompt/manifest/verify 的 sha256** 到 `result.json`/`summary.json`；`summary.json` 增加 `started_at/ended_at/verify_tail_s/batch_makespan_s/batch_makespan_censored`；把 runner 的 stdout 落盘为 `run.log`。
5. **`log-summary` hidden 断言二选一**：(a) 在 prompt + repo README 明确 "message 需 rstrip 尾部空白、内部空白原样保留"（并加一条 visible 测试），(b) 或放宽 `test_message_spacing_preserved`。同时做一次 32 任务 prompt/README ↔ hidden 的契约审计（重点：hidden 独有断言、异常消息文本、排序稳定性、编码细节）。修完若改题库，需评估是否重跑受影响档位（当前仅影响 3m 的 2/35 次运行）。
6. **3m/10m 任务重叠**：明确规范是否允许跨档复用；若不允许，替换 10m 中的 `lru-cache`、`task3-migration-config` 并重跑 10m（当前 10m 的 24 题里有 2 题与 3m 完全相同）。
6b. **重跑 `10m/r2/antigravity`**（SIGBUS、日志 0 字节）：该样本不能作为 clean 样本计入（虽然 completeness=1.0 且交付可验）；并在结果页标注为基础设施故障。

**P1（公平性/完整性，建议在下一轮开跑前修）**

7. **交付期最小隔离**：用 bwrap/namespace 把 `workspace` 之外只读化或隐藏——尤其要阻断交付进程访问题库 `bank-A/tasks/*/hidden_tests`、其他 arm 的 `run_dir`、runner 源码。若暂不做隔离，至少：(a) 在报告中声明"当前为善意假设 + 事后轨迹审计"；(b) 固化本次已用的轨迹扫描（grep `aihub-30m-banks|hidden_tests` 与跨 arm 路径）为每次必跑的自动检查。
8. **verify 子进程环境脱敏**：`build_test_env` 改为白名单构造（剔除 `*API_KEY*/*TOKEN*/*AUTH*/*SECRET*`），并设 `PYTHONNOUSERSITE=1`、`PYTHONDONTWRITEBYTECODE=1`；verify 放到独立子进程/独立 uid 执行；hidden 目录优先于 `repo` 进 `sys.path`。
9. **并发与资源**：记录主机 CPU/负载；长档（10m 及以上）考虑降低同 repeat 并发或加 CPU/IO 限额；至少在文档里声明 makespan 是"7 臂并发条件下"的观测值。可选：同 repeat 内打乱启动顺序或加 1–2s 错峰，降低同步起跑造成的耦合。
10. **统一 pin 模型与推理预算**：给 dsh 显式 `--model`（或在使用宿主 config 时把解析结果写入 `result.json`）；记录各臂 effort/thinking 档位；删除 `antigravity --print-timeout 880s` 与 shim 里 `AIHUB_OPENWORKER_TIMEOUT=1800` 两个无效值。
11. **openworker 通路**：尽量直连 gateway；若必须经 `127.0.0.1:18199` 共享代理，则在结果里记录代理身份/采样点，并确认其不引入排队。
12. **prompt 模板化**：项目级指令 + 每任务仅拼接契约段，去掉每任务重复的 "Do not use subagents or workflows" 与 "Finish with a one-paragraph summary"（与项目级收尾语冲突）；10m prompt 可显著瘦身，并消除指令冲突。
13. **runner 异常不丢臂**：`run_one_arm` 顶层异常也写 `result.json`（`run_error` + `tasks_planned/completeness=0`），`summary.json` 永远有 7 个键（缺失/报错显式可见）。
14. **超时后残留清理**：`killpg` 之后补一轮按 `cwd` 前缀匹配的残留进程扫描/清理并记录（防 harness 自建 session 逃逸）。

**P2（体验/健壮性）**

15. **超时归因可观测**：在 `result.json` 记录 `last_event_type/last_event_at`（或统一抽出各 harness 事件流的时间戳 → `wall_to_final_answer`、`post_delivery_overrun_s`），用于把"cap 前完成但进程没退"与"cap 前没做完"区分开（当前只能靠人工读 `stdout.log`）。对 `antigravity` 这类**全量缓冲 JSON** 输出的 harness，超时会导致 stdout 为空、完全不可归因 → 建议改流式输出。
16. **overrun 抑制**：项目 prompt 明确"完成即输出摘要并结束，不要额外自检"；或对支持者加 `max-turns/--max-steps`（比抬高 cap 更省时，且不破坏"无逐题预算"口径）。
17. **把交付 workspace 顶层文件清单写进 `result.json`**（当前只校验 `tasks/<tid>/`；`/tmp/.../workspace/` 顶层遗留物、`.git`、缓存均不审计）。
18. **结果页表述统一**：3m/10m 都写清"cap 是整档交付预算，不是单题预算"；`cap 内干净完成率`、`交付完整率(delivered_complete)`、`未删失 makespan 中位数`、`删失次数` 四项并列，避免任何单一布尔或饱和的 `quality_mean` 当主指标。

---

## 7. 证据索引

- runner：`ops/aihub-benchmark/run_project.py`（`build_bundle` / `run_one_arm` / `main`）；依赖 `run_sixarm.py`（`prepare_home` / `arm_command` / `load_key`）、`verify.py`（`verify_episode` / `evaluate_integrity` / `build_test_env`）、`owteams_shim.py`。
- 数据：`/hf3fs-jd/data/tmp/aihub-project-20261223/{3m,10m}/r{1..5}/{arm}/{result.json,stdout.log,stderr.log,prompt.txt,baseline.json,verify/<tid>/*}`；`.../r{1..5}/summary.json`；`/hf3fs-jd/data/tmp/aihub-project-20261223/comparison.json`（他人产出的汇总，`complete_rate` 语义问题见 §2.4/§6-P0#1）。
- 题库：`/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/manifest.json`（64 tasks；`allowed_paths` 全为精确文件、`protected_paths` 全含 `tests`、`hidden_tests_dir` 全在 fixture 之外）。
- 关键失败样本：`3m/r1/pi/verify/log-summary/hidden.stderr.log`、`3m/r4/antigravity/verify/log-summary/hidden.stderr.log`（同一断言 `test_message_spacing_preserved`；两份交付实现均为 `line.split(None, 2)`）；`10m/r2/codex/verify/bugfix-03/hidden.stderr.log`（`from_roman("I ")` → `KeyError: ' '`）；`3m/r1/dsh/stdout.log`、`10m/r1/dsh/stdout.log`（overrun at `step_start`）；`3m/r4/codex/stdout.log`（`final_answer` + `turn.completed` 后被 kill）；`10m/r2/antigravity/{stdout,stderr}.log`（0 字节，rc=-7 SIGBUS）。
- 汇总表（他人产出，非本次审查所写）：`/hf3fs-jd/data/tmp/aihub-project-20261223/comparison.json`（其 `complete_rate` 把触 cap 记作未完成，与本审查 §2.4/§6-P0#1 的建议口径不一致，引用时需注明）。
- 旧协议对照（**仅历史**）：`run_sixarm.py` 的 30m 多题库逐题结果（`aihub-benchmark-30min-v1` / `tiers.json`），不作为本口径结论。
