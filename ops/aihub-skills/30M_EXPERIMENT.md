# 30m Skill 对照实验协议（pi / deepseek-flash，bank-A 64 题正式主档）

状态：协议已冻结；skill 30m 实验数据待 root 运行完成后追加摘要（见文末“结果摘要”）。本文件只定义实验口径与判据，不包含 hidden 测试内容、题目答案或逐题修复方法。

## 1. 目标与假设

在**正式主档**设置下检验通用 soft-skill 包（`ops/aihub-skills/skills/pack.md`，仅方法/检查清单，不含题号、答案、hidden 断言）是否能提升 pi 的整项目交付效率，且不明显损害完整性。

- H1（效率）：引入 skill 后同配置的整体交付耗时 `wall_s` 低于 baseline。
- H0：引入 skill 后耗时不优于 baseline，或完整性/超时/异常变差（视为无效或负收益）。
- 主档定位：30m bank-A（64 题=单项目，k=5，cap=1800s）为正式主档；3m/10m 仅作诊断/预实验，不代替本结论。

## 2. 固定配置（两组必须逐项一致）

| 项 | 值 |
|---|---|
| 模型 | ModelHub `deepseek-flash`（固定，不切换、不加 reasoning 变体） |
| Harness | `pi`（单臂，`--arms pi`） |
| Tier / 题库 | `30m`，bank-A，64 题合并为 1 个项目交付 |
| 数据源 | `/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A`（`manifest.json` 64 tasks） |
| 重复 | `k=5`（r1..r5，每次为独立整项目交付） |
| 预算 / 超时 | 项目级 `cap=1800s`，无单题超时；超时按 1800s 右删失 |
| 运行约束 | 每项目独立 workspace/home；禁止 subagents/workflows、改 `tests/`、访问网络；只允许改动任务允许路径 |
| 验证 | 交付后由独立 verifier 逐题验证；不修改 verifier/manifest/task fixtures |
| 运行脚本 | `ops/aihub-benchmark/run_project.py` |

两组**唯一允许差异**：是否通过 `--skill-file` 注入同一份 `pack.md`（prompt 前置通用指导，并写入 run 的 `SKILL.md`；result/summary 记录 `skill_file`/`skill_sha256`）。

## 3. 对照条件与目录

### Baseline（已有，只读）

- 目录：`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/pi/`
- 来源：既有 30m 多臂运行中的 `pi` 臂，无 `SKILL.md`，prompt 不含 `Soft-skill guidance`，无 `--skill-file`。
- 已核验（2026-12-23）：`r*/pi/result.json` 与 `summary.json` 均为 `tier=30m`、`tasks_planned=64`、`cap_s/global_cap_s=1800.0`；r1..r5 的 pi 结果均存在。旧版 runner 的 result 可能没有 `skill_file` 字段（`.get` 为 `None`），以目录内无 `SKILL.md`、prompt 无 skill 前缀、summary 中 `skill_file=null` 为准。
- 不纳入 baseline：其他 harness、openworker 旧 `rc=1`（长 prompt 被 harness 拒绝的基础设施问题，非模型 API 故障），以及任何 3m/10m 运行。

### Skill（root 运行时产生）

- 预期目录：`/hf3fs-jd/data/tmp/aihub-skills-30m-20261223/30m/r{1..5}/pi/`
- 完成标记：`/tmp/skills_30m_done`（root 在 5 个 repeat 完成并写好 summary 后创建；以实际数据为准）。
- Skill 文件：`/home/mch/ai_hub/ops/aihub-skills/skills/pack.md`
  - 冻结时 sha256：`c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169`
  - 若实验实际使用的 `skill_sha256` 与此不同，须记录实际 sha 并按“配置漂移/无效”处理（或由 root 明确为同版本重算说明），不得混用。
- 运行命令（仅记录，供 root/复现；实验期间 skill 文件不得修改）：

```bash
cd /home/mch/ai_hub
python3 -B ops/aihub-benchmark/run_project.py \
  --data-dir /hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A \
  --out-root /hf3fs-jd/data/tmp/aihub-skills-30m-20261223 \
  --tier 30m --arms pi --repeats 5 \
  --skill-file /home/mch/ai_hub/ops/aihub-skills/skills/pack.md
```

不要在实验中途改 `bank-A`、`manifest.json`、verifier、runner、`pack.md` 或环境模型配置；若必须重跑，保留旧目录并整体重来。

## 4. 指标定义

主指标（逐 repeat 均从 `30m/r{i}/pi/result.json` 读取，以 summary 交叉核对）：

1. **整体交付耗时 `wall_s`**：从启动 harness 到进程结束（含超时等待），单位秒；`timed_out=true` 时按 cap=1800s 右删失，**不剔除**。报告 5 次原始值、均值、中位数、min–max，以及 skill−baseline 的配对差（r1..r5 对应）、均值差（秒与 %）。
2. **完整交付 `complete`**：`tasks_passed==64 and not timed_out and returncode==0 and run_error is None`；报告 `完整/5`（baseline 与 skill）。
3. **完整性 `completeness`**：`tasks_passed/64`；报告 5 次值、均值、均值差，以及逐题失败集合差异（仅汇报任务 ID/是否通过，不扩散 hidden 内容）。
4. **任务通过数**：`tasks_passed / tasks_planned`（每 repeat、合计 320 题次）。
5. **质量均值 `quality_mean`**：辅助指标，报告均值与差值；不替代完整性。

过程/失败指标（辅助）：

- `timed_out` 次数、`returncode != 0` 次数、`run_error` 非空次数；
- `stderr.log`/stdout 中基础设施错误（如 API/harness 拒绝、proxy 404）单独分类，不当作 skill 效果；
- 可选 workflow 计数（测试命令数、traceback 数、广搜次数，基于 r1/r4 日志抽样）仅作机制解释，不作为主判据。

分析比较以**描述统计**为主：k=5，不做显著性宣称（不报 p 值/置信区间作为证明）；同时报告逐 repeat 配对差与方向一致性。

## 5. 样本、污染与重复限制（结论必须携带）

1. **同源/样本内风险（contamination / in-sample）**：skill 提炼自 30m bank-A 日志，bank-A 是训练/观察来源，存在过拟合与信息泄漏风险；本实验只说明“同题库对照”效果，**不能**单独宣称泛化。泛化需 bank-B held-out 结果（另见 10m/后续 held-out 实验），且本 30m bank-A 结论不得外推为跨题库 SOTA 提升。
2. **有效样本量很小**：k=5 只有 5 次整项目交付；64 题嵌套在一次交付内、共享墙钟与 agent 行为，**不是 64 个独立耗时样本**。任务级通过率仅作完整性描述，不能按 320 个独立样本做统计检验。
3. **重复与时间漂移**：baseline 与 skill 运行时段不同，机器负载/API 延迟可能漂移；配对差只能部分控制 repeat 顺序，需在结果中注明两批运行时间与并发情况；若 skill 运行与其它重负载任务并行，须披露。不得挑选/丢弃不利 repeat。
4. **超时右删失**：任意一次超时都按 1800s 计入均值并标 `timed_out`；不得把超时 run 排除出耗时均值后只报“有效 run 均值”。可另附“未超时子集均值”作敏感性分析，但须同时列出删失数。
5. **Skill 纯净性与可审计**：skill 不得出现任务 ID、答案、hidden 测试名/断言/具体数据值；`pack.md` sha256 必须记录在 result/summary，且实验期间不变。若 skill 审核发现泄漏或逐题技巧，本实验作废/重跑。
6. **配置一致性**：模型、harness、bank-A、64 题、cap=1800、k=5、机器/注入方式除 skill 外必须一致；任何不一致都不得进入效果结论。
7. **不得伪造/补写**：缺 repeat、缺 result、summary 未写、实验未完成时只报“未完成/不完整”，不得用 10m/3m 数据、其它 harness 或手工估算补 30m 结论。

## 6. 分析脚本与命令

### 6.1 就绪与配置/完整性校验（只读）

```bash
# 等待完成标记（需要时用；root 会创建）
timeout 1800 bash -c 'until [ -e /tmp/skills_30m_done ]; do sleep 30; done'

python3 - <<'PY'
import hashlib, json
from pathlib import Path
base = Path('/hf3fs-jd/data/tmp/aihub-harness-30m-20261223')
skill = Path('/hf3fs-jd/data/tmp/aihub-skills-30m-20261223')
pack = Path('/home/mch/ai_hub/ops/aihub-skills/skills/pack.md')
print('pack_sha256_expected', hashlib.sha256(pack.read_text(encoding='utf-8').encode('utf-8')).hexdigest())
for label, root in [('baseline', base), ('skill', skill)]:
    runs = []
    for p in sorted(root.glob('30m/r*/pi/result.json')):
        d = json.loads(p.read_text()); runs.append(d)
        s = p.parent.parent / 'summary.json'
        sm = json.loads(s.read_text()) if s.exists() else None
        print(label, p.parent.parent.name, {k: d.get(k) for k in
              ['tier','repeat','wall_s','timed_out','complete','completeness',
               'tasks_passed','tasks_planned','returncode','run_error',
               'quality_mean','skill_file','skill_sha256']},
              'summary_skill_sha=', None if not sm else sm.get('skill_sha256'),
              'SKILL.md=', (p.parent/'SKILL.md').exists())
    print(label, 'n=', len(runs))
PY
```

验收条件：两组各 5 个 `result.json`；均 `tier=30m`、`tasks_planned=64`、`global_cap_s=1800.0`；baseline 无 `SKILL.md`/无 skill 前缀；skill 组有 `SKILL.md` 且 `skill_sha256` 与 `pack.md` 一致；`prompt.txt` 除 skill 前缀外结构一致。

### 6.2 复用现有比较脚本（30m baseline vs skill）

`compare_skills.py` 读取 `<dir>/<cond>/30m/r*/pi/result.json`；用只读符号链接暂存 baseline/skill 为 `A_base`/`A_skill` 后汇总（仅写 `/tmp`）：

```bash
rm -rf /tmp/skills30_cmp && mkdir -p /tmp/skills30_cmp/A_base /tmp/skills30_cmp/A_skill
ln -s /hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m /tmp/skills30_cmp/A_base/30m
ln -s /hf3fs-jd/data/tmp/aihub-skills-30m-20261223/30m /tmp/skills30_cmp/A_skill/30m
python3 ops/aihub-skills/compare_skills.py \
  --dir /tmp/skills30_cmp --out /tmp/skills30_cmp/comparison-30m.json
```

注意其输出键名 `A_base`/`A_skill` 在本协议中对应 baseline/skill，解读时改名；`complete` 输出为完整次数（应为 x/5），若 skill 组缺失或未完成不得引用。

### 6.3 逐 repeat 配对与失败明细（无 hidden 内容）

```bash
python3 - <<'PY'
import json, statistics
from pathlib import Path
base = Path('/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m')
skill = Path('/hf3fs-jd/data/tmp/aihub-skills-30m-20261223/30m')
def load(root):
    out = {}
    for i in range(1, 6):
        p = root / f'r{i}' / 'pi' / 'result.json'
        if p.exists():
            d = json.loads(p.read_text()); out[i] = d
    return out
B, S = load(base), load(skill)
print('repeats', sorted(B), sorted(S))
for name, D in [('baseline', B), ('skill', S)]:
    rs = [D[i] for i in sorted(D)]
    walls = [r['wall_s'] for r in rs]
    print(name, 'n=', len(rs),
          'complete=', sum(1 for r in rs if r.get('complete')),
          'mean_wall=', round(statistics.mean(walls), 3) if walls else None,
          'median_wall=', round(statistics.median(walls), 3) if walls else None,
          'walls=', walls,
          'mean_completeness=', round(statistics.mean([r['completeness'] for r in rs]), 4) if rs else None,
          'tasks_passed=', [r['tasks_passed'] for r in rs],
          'timeouts=', sum(1 for r in rs if r.get('timed_out')),
          'nonzero_rc=', sum(1 for r in rs if r.get('returncode') != 0),
          'run_errors=', [r.get('run_error') for r in rs if r.get('run_error')],
          'failed_tasks=', {i: [t['task_id'] for t in D[i].get('task_results', []) if not t.get('passed')] for i in sorted(D)})
if set(B) == set(S) and B:
    db = [S[i]['wall_s'] - B[i]['wall_s'] for i in sorted(B)]
    mb = statistics.mean(r['wall_s'] for r in B.values())
    ms = statistics.mean(r['wall_s'] for r in S.values())
    print('paired_wall_diff_s=', [round(x, 3) for x in db])
    print('mean_wall_diff_s=', round(ms - mb, 3), 'pct=', round((ms / mb - 1) * 100, 1))
    print('complete_before_after=', [sum(1 for r in B.values() if r.get('complete')), sum(1 for r in S.values() if r.get('complete'))])
    print('mean_completeness_before_after=', [round(statistics.mean([r['completeness'] for r in B.values()]), 4), round(statistics.mean([r['completeness'] for r in S.values()]), 4)])
PY
```

失败原因只引用公开题面/verifier 失败类别，写入正式结论前须避免转述 hidden 测试细节；如需保留原文，放在受限原始结果中而非对外摘要。

## 7. 失败判据

### 7.1 实验无效/不可用于结论（方法学失败）

出现任一情况，结论必须标注“无效/待重跑”，不得计算或宣称 skill 收益：

- 模型不是 `deepseek-flash`、harness 不是 `pi`、不是 bank-A 64 题、tier 非 30m、cap≠1800s、k≠5；
- baseline 与 skill 除 skill 注入外存在 prompt/任务/verifier/允许路径差异；
- skill 组缺少 `SKILL.md`、`skill_sha256` 缺失/不匹配，或实验中途 `pack.md` 变更；
- 任一 repeat 缺失、`result.json`/summary 不完整或损坏，或 `/tmp/skills_30m_done` 未出现就声称完成；
- skill 含题目 ID/答案/hidden 泄漏（按 `SKILL_AUDIT.md` 等审计）；
- 基础设施故障（API 拒绝、proxy/404、harness 拒绝、机器 OOM 等）导致 run 失败且与 skill 无关：将该 run 标为 infra 失败并整体排除出效果比较（同时报告缺失了哪个 repeat），不得伪装成模型/ skill 差异；若仅 1 个 run infra 失败无法保持 k=5，则只报探索性结果或重跑。

### 7.2 效果判据（在实验有效、k=5 齐全时）

以 baseline（当前已知：完整 4/5，均值 wall≈850.58s，均值 completeness≈0.9969）为参照，方向性判据：

- **支持（正向）**：`complete` 次数高于 baseline（如 5/5 对 4/5），且 `mean wall_s` 不高于 baseline、`mean completeness` 不低于 baseline、`timed_out` 不增加；
  或 `mean wall_s` 相对 baseline 下降 ≥10%，且 `complete` 次数不低于 baseline、`mean completeness` 不下降超过 0.01、无新增超时/异常。
- **无显著收益 / 不确定**：`|mean wall_s 差| < 10%` 且完整次数、完整性、超时与 baseline 基本相同；或逐 repeat 配对差方向不一致（正负均有）。仅能报告“未见稳定收益”，不得宣称提升。
- **负向 / 回归**：`complete` 次数低于 baseline，或 `mean completeness` 低于 baseline 超过 0.02，或新增 `timed_out`/`run_error`/非零 rc 归因于 skill，或 `mean wall_s` 上升 ≥10%。
- **披露义务**：任何结论都必须同时写明 k=5、单项目 64 题嵌套、bank-A 同源/样本内污染风险、超时右删失、两批运行时间漂移、无统计显著性宣称；不得只报均值不报完整率/失败明细。

## 8. 结果摘要（待补）

截至本文件写入（2026-12-23T20:54+08:00）：

- `/tmp/skills_30m_done` 尚未出现；`/hf3fs-jd/data/tmp/aihub-skills-30m-20261223/` 尚未创建，表示 skill 30m 尚未开跑/未完成。**本协议不给出 skill 30m 效果结论**；待 root 完成 5 repeats 后按第 6 节命令补充实际数据、sha256 校验结果和按第 7 节判据的结论。
- 已有 baseline（`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/pi`，只读核对）：
  - `wall_s` = `[652.71, 879.913, 792.431, 633.991, 1293.864]`，均值 `850.582s`，中位数 `792.431s`，范围 `633.991–1293.864s`；
  - `complete` = `4/5`（r1、r2、r3、r5 完整；r4 为 63/64、`completeness=0.9844`）；
  - `mean completeness` = `0.9969`，`tasks_passed` 合计 `319/320`；
  - `timed_out` = 0，`returncode` 均为 0，`run_error` 均为空；`skill_file/skill_sha256` 未记录（旧 baseline 无 skill 注入，目录无 `SKILL.md`、prompt 无 skill 前缀）。
  - 这些数字仅作对照基线，不构成 skill 实验结论。
