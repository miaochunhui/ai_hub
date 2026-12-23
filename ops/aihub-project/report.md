# AIHub 项目级整档交付基准报告（3m / 10m，k=5，七臂）

日期：2026-12-23（3m 运行 10:18:34–10:33:59 +0800；10m 运行 10:34:07–11:23:21 +0800）
口径：**正式项目级整档交付**（每 `harness × 档位 × repeat` 一个完整项目环境，不按单题拆容器/沙箱/限额）
数据根：`/hf3fs-jd/data/tmp/aihub-project-20261223/`

## 1. 正式口径与旧逐题协议的差异

- **正式口径（本报告）**：交付单元是整个档位项目。每个（harness×档位/repeat）获得一个包含全部题目的项目工作区及独立环境/HOME/进程组，harness 自行安排工作；交付结束后由独立 verifier 对产物快照逐题校验。主指标是**完整性 completeness（先）**和**整体交付耗时 makespan（后）**：`complete delivery` 要求全部题目 pass、完整性通过且无超时/基础设施异常；速度只在完整交付之间比较，**不完整交付不得与完整交付比速度**。
- **旧逐题协议（仅历史/诊断）**：每个（harness×档位/题库×repeat）拆成多个逐题 episode，每题有独立目录/cgroup/逐题 300s 安全上限，旧 30m 多题库还采用 4 worker/臂、28 并发，指标为逐题正确交付率、质量包容交付对比、条件耗时比与逐题超时/耗时分布。其交付单元、超时层级、并发方式和统计指标均与项目级不同，不能混算，也不能据此给出项目级完整性或 makespan 结论。

## 2. 方法

- **档位与规模**：3m = 8 题，全局 cap 180s；10m = 24 题，全局 cap 600s（题目来自 Bank A 的 fast 子集，由 `run_project.py` 的 `TIERS` 固定）。
- **重复与臂**：k=5 次重复（r1–r5）；7 臂 `pi`、`opencode`、`claude-code`、`dsh`、`codex`、`antigravity`、`openworker`；同模型、同日期、同初始项目包、同全局 cap。每个 repeat 内 7 臂并行 = 7 个独立项目环境，不是 28 个逐题 worker。
- **整项目一环境**：runner 为每次（档位×repeat×臂）复制全部任务到独立的 `workspace/tasks/<task_id>/`，建立独立 `home/`、`prompt.txt`、`baseline.json`；prompt 要求完成全部题目、不修改 tests、不使用 subagents/workflows、不访问网络；无逐题容器/沙箱/cgroup/逐题交付 timeout，仅设档位级全局 cap，超时杀整个进程组（SIGKILL）。
- **独立 verifier**：交付结束后复制交付工作区快照到 `verify/<task_id>/repo`，由独立 `verify.verify_episode` 逐题对照 baseline 运行可见/隐藏测试与允许路径检查（verifier 内测试运行超时 60s 仅属校验阶段，不是 agent 逐题交付 timeout）；0 verify 异常。
- **指标**：`completeness = tasks_passed / tasks_planned`；`complete = (tasks_passed == tasks_planned and not timed_out and not run_error)`；`makespan/wall_s` 为项目进程从启动到退出/被杀的墙钟。完整交付耗时统计仅取 `complete=true` 的 run；超时 run 的 `wall_s≈cap` 只是被杀时间，不作为真实完成时间。

## 3. 每臂结果

质量说明：所有通过题目的 quality_score 为 5.0；未通过题目的 quality_score 为 4.67（`log-summary`）或 4.4（`bugfix-03`）。以下耗时均为**仅完整交付**的统计。

### 3m（8 题，cap 180s，k=5）

| 臂 | complete/5 | completeness 均值（最小–最大） | 完整交付耗时中位数（范围，s） | 超时 | 失败任务 |
|---|---:|---|---|---:|---|
| pi | 4/5 | 0.9750（0.875–1.0） | 44.269（36.224–71.528） | 0 | `log-summary`（r1，hidden tests failed，Q4.67） |
| opencode | 5/5 | 1.0000（1.0–1.0） | 33.270（28.210–40.387） | 0 | 无 |
| claude-code | 5/5 | 1.0000（1.0–1.0） | 40.449（28.212–72.644） | 0 | 无 |
| dsh | 1/5 | 1.0000（1.0–1.0） | 140.682（仅 r4，单样本） | 4 | 无（4 个超时 run 的 completeness 仍为 1.0） |
| codex | 3/5 | 1.0000（1.0–1.0） | 175.244（164.061–178.298） | 2 | 无（2 个超时 run 的 completeness 仍为 1.0） |
| antigravity | 4/5 | 0.9750（0.875–1.0） | 98.521（82.559–103.795） | 0 | `log-summary`（r4，hidden tests failed，Q4.67） |
| openworker | 5/5 | 1.0000（1.0–1.0） | 65.608（55.662–78.346） | 0 | 无 |

- 3m 仅 3 臂达到 5/5 完整交付：`opencode`（中位 33.270s）快于 `claude-code`（40.449s）快于 `openworker`（65.608s）；3m 只有 8 题，按标准仅作冒烟/诊断，不形成强排名结论。
- `pi`、`antigravity` 各因一次 `log-summary` hidden tests 失败为 4/5；`codex` 3/5；`dsh` 1/5。未完整交付的臂不与 5/5 完整交付臂比较速度，`dsh` 的单次完整交付耗时不作排名依据。

### 10m（24 题，cap 600s，k=5）

| 臂 | complete/5 | completeness 均值（最小–最大） | 完整交付耗时中位数（范围，s） | 超时 | 失败任务 |
|---|---:|---|---|---:|---|
| pi | 5/5 | 1.0000（1.0–1.0） | 253.741（141.491–282.130） | 0 | 无 |
| opencode | 5/5 | 1.0000（1.0–1.0） | 157.413（129.372–232.898） | 0 | 无 |
| claude-code | 5/5 | 1.0000（1.0–1.0） | 333.043（259.974–432.610） | 0 | 无 |
| dsh | 1/5 | 1.0000（1.0–1.0） | 489.349（仅 r3，单样本） | 4 | 无（4 个超时 run 的 completeness 仍为 1.0） |
| codex | 4/5 | 0.9917（0.9583–1.0） | 396.361（370.293–397.455） | 0 | `bugfix-03`（r2，hidden tests failed，Q4.4） |
| antigravity | 5/5 | 1.0000（1.0–1.0） | 343.083（213.433–407.664） | 0 | 无 |
| openworker | 5/5 | 1.0000（1.0–1.0） | 322.591（172.136–513.437） | 0 | 无 |

- 10m 有 5 臂达到 5/5 完整交付：`opencode`（中位 157.413s）最快，其后为 `pi`（253.741s）、`openworker`（322.591s）、`claude-code`（333.043s）、`antigravity`（343.083s）；该排序只适用于 k=5 次完整交付样本。
- `codex` 4/5（r2 的 `bugfix-03` hidden tests failed）；`dsh` 1/5（4 次在 600s cap 被杀），不与 5/5 完整交付臂比速度，也不据此宣称 SOTA。

## 4. 失败与异常归因

1. **任务级失败（3 个 run，均为 hidden tests failed）**
   - 3m r1 `pi`：`log-summary` 7/8，completeness=0.875，Q4.67，returncode=0，非超时/非基础设施异常。
   - 3m r4 `antigravity`：`log-summary` 7/8，completeness=0.875，Q4.67，returncode=0，非超时/非基础设施异常。
   - 10m r2 `codex`：`bugfix-03` 23/24，completeness=0.9583，Q4.4，returncode=0，非超时/非基础设施异常。
   - 其余 3m/10m 所有 run 无其他任务失败；0 verify 异常、0 `run_error`。

2. **超时但 completeness=1.0（关键边界）**
   - `dsh`：3m 4 次超时（wall 180.043–180.047s），10m 4 次超时（wall 600.076–600.080s）；每次超时 run 的交付快照经独立 verifier 校验均为 `completeness=1.0`（3m 8/8、10m 24/24，Q5.0）。
   - `codex`：3m r3/r4 超时（wall 180.048/180.046s），快照同样为 `completeness=1.0`（8/8，Q5.0）。
   - 归因：这是**交付进程未在 cap 内正常退出**（进程组被 SIGKILL，returncode=-9），而非任务未完成或 verifier 失败。日志显示 dsh 在 cap 时仍在持续 step；codex 3m r3 stdout 已输出完成总结但进程仍未在 cap 前退出。按正式规则 `complete` 要求“全部 pass + 无超时 + 无 run_error”，因此这些 run 一律记为不完整（`complete=false`）；表中 `wall_s≈cap` 是杀进程时刻，**不是**真实完成时间，不能用于完整交付耗时或速度排名。该现象也说明“快照完整性”与“进程正常交付退出”需分开诊断，后续应记录正常退出下的真实完成时间，或修复 harness 退出行为后重跑。

3. **异常退出信号**
   - 10m r2 `antigravity`：首次运行 returncode=-7（SIGBUS），未超时、completeness=1.0、24/24；按标准该异常样本不计为完整交付，已整次重跑并替换为 returncode=0、wall=213.433s、24/24、Q5.0；最终表不含异常样本。

## 5. 旧 30m 多题库逐题结果的历史定位

- 旧 30m 五题库（A–E，各 64 题）k=5 七臂评估（25 run、11,200 episodes、单题 300s 安全上限、每 run 1800s 全局 cap、4 worker/臂、固定 28 并发）及其 per-bank/domain 排名、Wilson CI、质量包容交付对比、条件耗时比结果，**均为旧逐题协议的历史/诊断证据**（`ops/aihub-multibank/report.md` 等）。
- 它回答的是“逐题 episode 正确交付率与逐题耗时”，不能当作项目级整档交付的 completeness 或 makespan，也不能与本次 3m/10m 项目级结果拼接排名。旧单题库 k=5/120s、30m 单次基线、mesh/Agent Teams 等结果同样只作历史对照。
- 本报告的新正式结论仅基于项目级整档交付的 3m/10m 结果；30m/100m 项目级结果不在本报告证据范围内。

## 6. 限制

- **样本小**：k=5，3m 仅 8 题、10m 24 题且仅单题库（Bank A 的 fast 子集）；不足以支撑跨题库/跨 domain 稳定性或精确显著性结论。
- **协议边界**：7 臂在每个 repeat 内并行运行，共享机器资源与模型服务，存在资源/RPM 竞争等未单独控制的因素；结果文件未记录 harness 版本字段，跨日期/版本复现需另行固定并记录版本。
- **计时与生命周期**：`wall_s` 是整项目端到端进程墙钟，不含内部逐题耗时，无法定位项目内时间分布；未完整交付（尤其超时但 completeness=1.0）的 cap 时刻不能当完成时间；`antigravity` r2 的 -7 异常退出说明进程退出语义需进一步核验。
- **verifier**：完整性为任务级二值 pass 汇总，verifier 的 60s 测试超时属于交付后校验阶段；本报告未将 verifier 单题耗时计入交付 makespan。
- **不外推**：3m 为正式项目级档（8 题、样本小），10m 的最快观察限于本次 k=5 的 5/5 完整交付臂；不把未完整交付臂的部分完成时间与完整交付臂比较，也不据此给出 30m/100m/full 档结论。

## 7. 证据路径

- 运行器与校验器：`ops/aihub-benchmark/run_project.py`、`ops/aihub-benchmark/verify.py`（七臂命令构造见 `ops/aihub-benchmark/run_sixarm.py`）。
- 正式口径标准页：`ops/opensource-deploy/ai-content/aihub/standards/index.md`（§1 项目级交付与评分）。
- 项目级原始结果与汇总：`/hf3fs-jd/data/tmp/aihub-project-20261223/`
  - 3m：`3m/r{1..5}/summary.json`，每臂 `3m/r<rep>/<arm>/result.json`、`prompt.txt`、`baseline.json`、`stdout.log`、`stderr.log`、`verify/<task_id>/`；
  - 10m：`10m/r{1..5}/summary.json`，每臂 `10m/r<rep>/<arm>/result.json` 及同类工作区/verifier 产物；
  - 聚合对比：`comparison.json`。
- 历史逐题协议证据：`ops/aihub-multibank/report.md`、`/hf3fs-jd/shared/aihub/aihub-multibank-30m-20261222/`、`/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A/`（本次任务来源数据集）。

- **任务规范歧义（3m）**：`log-summary` 的 hidden 断言要求 message 去尾部空白且保留内部空格，未在 prompt/README 文档化；pi r1 与 antigravity r4 因此 7/8（completeness=0.875），当前严格计入，已作为题面修订项记录，未在本次结果中静默改题。
- **题集重叠**：3m 与 10m 共享 `lru-cache`、`task3-migration-config`（10m 独立题 22/24），预先存在，跨档相关性需注意。
- **隔离缺口**：本次为同机独立工作区/HOME/进程组，非容器/cgroup 隔离；无 CPU/内存/磁盘/网络硬配额；7 臂同机同 uid 并发；隐藏测试位于同机数据根，依赖独立 verifier 与事后轨迹扫描（本次扫描未发现越界/429）。
- **对比文件**：`ops/aihub-project/comparison.json` 与共享 `comparison.json` 均由最终 `analyze_project.py` 生成；`codex` 3m r3 仅工具结果/清单，r4 才有 `final_answer`/`turn.completed`。

- **3m log-summary 规范歧义**：hidden 要求 message 去尾部空白/保留内部空格，未在 prompt/README 文档化；pi r1、antigravity r4 7/8；严格计入，已记录为题面修订项，未静默改题。
