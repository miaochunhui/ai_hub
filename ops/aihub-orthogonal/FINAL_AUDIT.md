# FINAL_AUDIT — 30m 正交 Harness 轴（独立审计）

审计时间：2026-12-23 15:50 +0800（5 份 `summary.json` 齐备、r5 summary 15:35:41 落盘后开始）
审计范围：只读 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r{1..5}/<arm>/`、`_full.log`、`_rerun_ag_r4/r5.log`、`/hf3fs-jd/shared/aihub/aihub-harness-30m-20261223/`、`ops/aihub-orthogonal/*`、`ops/opensource-deploy/ai-content/aihub/**`、`ops/aihub-project/*`。本文件为本次审计唯一写入。
审计方法：**不依赖** `analyze_project.py` / `comparison.json` 输出，直接读 35 个 `result.json` + 5 个 `summary.json` 独立重算（脚本 `/tmp/audit_recompute_30m.py`，输出 `/tmp/audit_recompute_30m.json`），再与 `analyze_project.py --root <dir> --tiers 30m --no-write`、共享 `comparison.json`、各页面/报告/共享证据逐项比对；另执行 `gen_ai_pages.py --check` 与 `/tmp/aihub-a4-tools/check_a4.py`（均只读）。

## 1. 独立重算结果（30m，bank-A 64 题=1 项目，cap 1800s，k=5，5/5 summary 齐全）

| Harness | 整体交付耗时均值(s) | r1–r5 明细(s) | 完整/5 (strict) | completeness 均值 / 5 值 | 超时 | 非零 rc / run_error | 失败任务 |
| --- | ---: | --- | ---: | --- | ---: | --- | --- |
| opencode | **518.022** | 430.759 / 425.326 / 540.453 / 504.799 / 688.774 | 3/5 (r1,r2,r3) | 0.9906 / 1,1,1,0.9688,0.9844 | 0 | rc 全 0 / 无 | r4 `cli-tool-08`+`log-summary`；r5 `feature-04` |
| pi | 850.582 | 652.710 / 879.913 / 792.431 / 633.991 / 1293.864 | 4/5 (r1,r2,r3,r5) | 0.9969 / 1,1,1,0.9844,1 | 0 | rc 全 0 / 无 | r4 `log-summary` |
| antigravity | 916.434 | 841.915 / 787.638 / 727.061 / **1106.751ᴿ** / **1118.805ᴿ** | 4/5 (r1,r3,r4,r5) | 0.9969 / 1,0.9844,1,1,1 | 0 | rc 全 0 / 无 | r2 `bugfix-03` |
| claude-code | 940.630 | 648.980 / 739.440 / 908.057 / 1368.394 / 1038.277 | 4/5 (r1,r2,r4,r5) | 0.9969 / 1,1,0.9844,1,1 | 0 | rc 全 0 / 无 | r3 `log-summary` |
| codex | 1021.650 | 638.762 / 816.741 / 1191.778 / 1330.307 / 1130.661 | 4/5 (r1,r2,r3,r5) | 0.9969 / 1,1,1,0.9844,1 | 0 | rc 全 0 / 无 | r4 `log-summary` |
| dsh | 1446.747* | 1073.392 / 1262.422 / 1679.650 / 1800.081* / 1418.189 | 3/5 (r1,r3,r5) | 0.9969 / 1,0.9844,1,1,1 | 1 (r4) | r4 rc=-9 / 无 | r2 `log-summary`；r4 deadline-full-timeout |
| openworker | **6.579（INFRA）** | 7.347 / 6.398 / 6.197 / 6.553 / 6.398 | 0/5 | 0.0000 / 全 0 | 0 | **5/5 rc=1** / run_error 全 null | 5×64 全失败（visible+hidden 均 fail，未改动基线） |

- `*` dsh r4：`timed_out=true`、`wall=1800.081`、`rc=-9`、`tasks_passed=64/64`、`completeness=1.0`、`complete=false` → deadline-full-timeout，不计 strict complete，wall 为 cap 右删失而非实际完成时间。
- `ᴿ` antigravity r4/r5 为事后重跑覆盖值（见 §4、§8）。
- 汇总：strict complete **22/35**；任务级通过 1,912/2,240 = 85.36%（排除 openworker 为 1,912/1,920 = 99.58%）；working 臂真实失败 8 条。
- 与 `analyze_project.py --root ... --tiers 30m --no-write`（15:49 运行，status=complete，repeats_done=[1,2,3,4,5]）逐项一致（complete/full/completeness/均值/明细/timeout/deadline-full/失败明细）；与共享 `comparison.json` 的 `tiers.30m` 逐项一致。
- 完整性：5/5 `summary.json` 存在；35 个 `result.json`；summary↔result 9+ 字段逐项 **0 差异**；`started_at/ended_at` 与 `wall_s` 误差 ≤2s；`run_error` 全 null；`verify/` 目录 35×64=2,240 个；5 份 summary 的 `cap_s=1800.0`、`tasks_planned=64` 一致；未发现缺/多 repeat/arm。

## 2. 页面 / 报告 / 共享证据一致性

| 对象 | 30m 数字/口径 | 与重算 | 问题 |
| --- | --- | --- | --- |
| `ai-content/aihub/results/index.md`（15:42） | 518.02 / 850.58 / 916.43 / 940.63 / 1021.65 / 1446.75* / openworker —；范围、完整/5、completeness、失败题、dsh r4、openworker 5/5 INFRA | ✅ 逐项一致 | 未标注 antigravity r4/r5 为重跑替换（报告有 †，结果页无）；lead 称 3m/10m“仅历史”与标准“小档诊断”措辞略异 |
| `architecture/benchmark/index.md`（15:40） | 同上表 + openworker 单列 | ✅ | 未披露 antigravity r4/r5 重跑；模型写 `modelhub/deepseek-flash` |
| `architecture/benchmark-30min|sixarm|hard`、`mesh-30m|10m`、`technical/index` | 旧协议明确标历史/参考、指向 results/standards | ✅ 无旧口径冒充当期 | `technical/index.md` §5 仍写“下一步…7 臂 k=5 重跑”（Harness 轴已完成）轻微滞后 |
| `standards/index.md`（13:31） | 五档、30m bank-A 64 题=1 项目/k=5/1800s、正交 Harness/Model、整体交付耗时+完整性、openworker infra 规则、5 份 summary 前不写结论 | ✅ 口径正确 | 规则里仍写“openworker 30m **首轮** rc=1”，实际 5/5 repeat 全失败（见 §3） |
| `aihub.md`（总览，13:32） | 五档/正交/30m 主档描述 | ⚠ | “openworker **首轮** rc=1 为 proxy 基础设施失败”应改为 5/5；其余正确 |
| `roadmap/index.md`（13:32） | 五档/30m 主档/待重跑 | ⚠ | 同上“openworker **首轮** rc=1” |
| `evaluation/harness/index.md`、`evaluation/model-compare/index.md`（13:17，未再更新） | Harness 轴口径/7 臂；Model 轴待重跑；历史 v035/v006 隔离 | ✅ 无矛盾 | 结果页面数据已齐但两页仍为数据前版本（仅指向 results）；harness 页未提 openworker infra 标注 |
| `technical/index.md`、`competitive.md`、`positioning/index.md` | 旧 30m/10m 数字明确“旧逐题历史参考” | ✅ | 无 |
| `standards/full-tests/domains/index.md` | 101,318 / 31 条，7 域求和一致 | ⚠ 舍入 | 软件工程 42,762/101,318=**42.2057%→42.21%**（页写 42.20%）；Top3 加权 93,261/101,318=**92.0478%→92.05%**（页写 92.04%）；页内已声明“四舍五入求和” |
| `ops/aihub-orthogonal/report.md`（15:39） | 表格数字/均值/明细/完整/失败与重算一致；披露 openworker 5/5 INFRA、dsh r4、antigravity **r5** 替换及替换均值 869.24s/3/5/0.994 | ⚠ | ① §4 称“其余 repeat 未重跑”**错误**：r4 同样被重跑替换（§4）；② 表只给 r5 标 †，r4 无标记；③ 断言 r5 首轮“rc=0”，但原 `result.json` 已删除、`EVIDENCE_VERIFY.md` 明确“原 r5 rc/失败题不可恢复”——该 rc=0 无原始证据；④ §2 r1–r5 列 r3 1679.7 正确；⑤ 时间线“tier 完成 15:20:28”与最终 r5 summary 15:35:41（外部 gate 重写）未区分 |
| `ops/aihub-orthogonal/EVIDENCE_VERIFY.md`（15:39） | 数字全部与重算一致（均值/明细/失败/quality/1912 等），独立确认 openworker 404 `model_not_found`、r4/r5 重跑、runner 参数漂移 | ⚠ | ① §5 “results/index.md、ops/aihub-project/report.md 都只有 3m/10m 表、尚无 30m 行”：results 页已于 15:42 更新（此条对 results 已过期；对 `ops/aihub-project/report.md` 仍成立）；② “6 臂 **25 run**”应为 **30 run**（6×5）；③ 未指出 report.md“其余 repeat 未重跑”错误 |
| `ops/aihub-project/report.md`、`comparison.json`（12:15，未更新） | 仅 3m/10m；§5 写“30m 项目级重跑待做” | ❌ 过期 | 30m 已产出正式结果后该报告口径与 results/standards 矛盾；`comparison.json` 无 30m 段 |
| 共享 `/hf3fs-jd/shared/aihub/aihub-harness-30m-20261223/` | `30m/` 数据与 live 逐文件 sha256 **0 差异**（除 live 无 comparison.json）；`comparison.json`/report/README/EVIDENCE_MANIFEST 齐全；56 条 `manifests/SHA256SUMS` 校验 **全部 OK**；manifest 计数 5/35/5/1/r4+r5 披露与实况一致 | ✅ | shared README/report 同为报告口径，继承 report 的 r4 未披露/“其余 repeat 未重跑”问题（README 已写 r4/r5 均重跑，与 report §4 自相矛盾） |
| `ops/opensource-deploy/aihub-page-changelog.json` | 已更新（15:40，135 页） | ✅ | — |

## 3. openworker 基础设施/proxy 失败分类确认

- 事实（直接读 5 个 run）：r1–r5 全部 `rc=1`、`wall 6.197–7.347s`、`tasks_passed=0/64`、`completeness=0.0`、`complete=false`、`quality_mean=0.7766`（未改动基线）、`stdout.log` 0 字节、`stderr.log` 均为 101B `owteams-cli failed: Harness rejected the request; inspect its configuration or durable session state`；64 条 task_results 均为 `visible tests failed`+`hidden tests failed`；`verify/` 64 目录存在但为基线失败。
- **不是“首轮”**：5/5 repeats 同一失败，属持续性基础设施/配置问题。`aihub.md`、`roadmap/index.md`、`standards/index.md` §1 规则示例仍写“首轮 rc=1”，与数据不符（results/benchmark/report/README 写 5/5 正确）。
- **数据层未打标**：`result.json` 的 `run_error=null`，`analyze_project.py` 将 openworker 归为 `incomplete_no_timeout`，`ranking_complete_tier` 把它排在第 7（makespan None）；页面/报告靠人工单列排除。建议 runner/analyzer 侧显式 `run_error`/infra 分类，避免下游误用 6.58s 均值。
- 根因与命名：`run_sixarm.py MODEL='deepseek-flash'`，而 `owteams_shim.py` 传 `--model modelhub/deepseek-flash`（3m/10m 同配置），proxy `/v1/responses` 对 `modelhub/deepseek-flash` 返回 404 `model_not_found`、裸名返回 200（EVIDENCE_VERIFY §4 只读探针）。页面/报告仍把固定模型写作 `modelhub/deepseek-flash`（standards/results/benchmark/harness/report），与 6 臂实际 wire id `deepseek-flash` 不一致，应在口径中统一（建议写 ModelHub `deepseek-flash`）。
- 未重试/未伪造：5 次均为首轮原样失败记录，未见 openworker 重跑；分类结论（基础设施/proxy 失败、不计能力排名）**正确**。

## 4. antigravity r4/r5 重跑与参数漂移（数据完整性风险）

- 原始首轮（`_full.log` 唯一留痕）：r4 `wall=882.871 complete=False completeness=1.0 timeout=False`；r5 `wall=882.833 complete=False completeness=0.9844 timeout=False`。
- 现 `result.json`：r4 `1106.751 64/64 rc=0 complete=true`；r5 `1118.805 64/64 rc=0 complete=true`（由 `/tmp/rerun_ag30m_r4.py`、`/tmp/rerun_ag30m_r5.py` 调用 `run_one_arm` 覆盖；重跑日志 `_rerun_ag_r4.log` 15:02、`_rerun_ag_r5.log` 15:35）。
- **原因（EVIDENCE_VERIFY §6）**：`ops/aihub-benchmark/run_sixarm.py` 在 30m 运行期间把 antigravity `--print-timeout` 由 `880s` 改为 `1810s`（git diff 可见）。首轮 r4/r5 恰在 ~882.8s 结束，与 880s+setup 截断一致；r1–r3（727–842s）低于 880s 未触发。故 r1–r3 与 r4–r5 的 harness 参数**不同口径**，报告/页面未披露该参数变更。
- **原记录未保留（违反“例外重跑须保留原始记录”）**：r5 原 `result.json` 被重跑 `build_bundle` 清除，`/tmp/r5_summary_old.json` 缺 antigravity；r4 原 `result.json` 同样被覆盖，无备份可查（仅 `_full.log` 一行）。r5 首轮 rc、失败题 ID 不可恢复；report.md 写“rc=0”无原始证据。
- **流程异常**：r5 `summary.json` 原 15:20:28 版被外部脚本 `/tmp/gate_r5_summary.py` 移走删除，待重跑结束后于 15:35:41 由该脚本重写（当前 r5 summary 与 result 一致，校验 0 差异）。此写路径不在 runner 内，可复现性/可审计性受损。
- **公平性影响**：若保留 r5 首轮（882.833，63/64），antigravity 为 869.24s / 3/5 / 0.994（report 已给出该敏感性）；现页/报告主表为替换后 916.43 / 4/5。r4 首轮若保留（882.871，completeness=1.0、complete=false）则完整率更低；现主表把 r4 计为 complete。**结果页与 benchmark 页未披露 r4/r5 任何重跑，report 仅披露 r5 且错误声称“其余 repeat 未重跑”**。

## 5. 正交 / 五档 / 轴口径检查

- 正交说明：全站一致为 **model×harness 两条测评轴**（Harness 轴固定 `deepseek-flash` 只变 harness；Model 轴固定 `dsh 0.3.0-rc.4` 只变模型、同 30m bank-A 64 题/k=5/1800s/整体交付耗时+完整性，**待统一重跑**），不同时改变模型与 harness；未发现“四轴”表述或第三/第四条测量轴；如果“四个轴”指四个轴相关页面（standards §1、results 矩阵、evaluation/harness、evaluation/model-compare），四页口径不矛盾（历史 v035/v006 均标历史、不混算）。
- 五档：`3m/10m/30m/100m/full` 在 standards（表格 5 行）、benchmark 入口、aihub.md、roadmap、results、domains 全部一致；30m=bank-A 64 题=单项目约 30 分钟题量/k=5/cap 1800s；100m=88 题/6000s 例外；full=full-tests Top30 101,318 分桶。3m/10m 统一标“小档诊断”（results lead 措辞“仅历史”略重，非矛盾）。
- 历史隔离：旧 30m 五题库逐题、旧 30m 逐题质量门（120s/题）、`harness.html` v035、`model-compare` v006 均明确历史/参考，无混算；旧 30m 数字在 competitive 等页均标“旧逐题历史参考”。
- 无“四档/4档”残留；未发现把旧 30m 写成“正式/SOTA 基线”（`pi 为 SOTA`/`k=3 SOTA` 无命中）；`SOTA` 仅出现在 standards 的“不得仅凭单次快宣称 SOTA”与方法论页。

## 6. gen 检查与 A4 检查（只读，不改）

- `python3 -B ops/opensource-deploy/gen_ai_pages.py --check` → **FAIL**：`page_set_changed`（`AI_PAGE_SET` 字面量未加入新增 3 页：`aihub/evaluation/harness/index.html`、`aihub/evaluation/model-compare/index.html`、`aihub/standards/full-tests/domains/index.html`）。
- 生成产物未重建（未跑 `--write`）：`docs/opensource/aihub/**` HTML 仍为 12:17 版本；独立比对 **15 页 stale**（`aihub/index.html`、positioning、technical、mesh-10m、mesh-30m、competitive、standards、full-tests、results、roadmap、data-sharing、benchmark、benchmark-30min、sixarm、hard），**3 页缺失**（上述新页）。即当前发布物**不含** 30m 新结果/五档修改。
- A4 校验（`check_a4.py`，源→目标 18 页）：全部 ≤2 页 —
  `aihub.md` 1；results 2；standards 2；standards/full-tests 2；domains 2；benchmark 2；benchmark-30min 2；sixarm 2；hard 2；evaluation/harness 2；evaluation/model-compare 1；technical/index 2；mesh-30m 2；mesh-10m 2；data-sharing 2；competitive 2；positioning 1；roadmap 2。

## 7. 矛盾/缺口清单（按严重度）

1. **【阻断】生成链路未收尾**：`gen --check` FAIL（AI_PAGE_SET 漂移）+ 18 页生成物 stale/缺失；需补 `AI_PAGE_SET` 后执行 `gen --write` 并复跑 `--check`、A4 校验。
2. **【高】`ops/aihub-project/report.md` 与 `comparison.json` 过期**：仍写“30m 项目级重跑待做”“未给出 30m 结论”，与 results/standards/共享报告矛盾；需指向 30m 报告或更新。
3. **【高】antigravity r4 重跑未披露 + report 事实错误**：report §4/表只标 r5 † 并称“其余 repeat 未重跑”，实际 r4 亦被重跑覆盖（882.871→1106.751）；results/benchmark 页对 r4/r5 重跑零披露。
4. **【高】r4/r5 首轮原始记录不可审计**：`result.json` 覆盖、无备份；r5 首轮 rc/失败题不可恢复，report 却断言 `rc=0`；`r5/summary.json` 由外部 gate 脚本删除重写（15:20:28→15:35:41）。
5. **【高】harness 参数中途漂移**：`run_sixarm.py` antigravity `--print-timeout` 880s→1810s，r1–r3 与 r4–r5 非同参数；报告/页面未披露；按同口径应对 antigravity 整档 5 次统一重跑或明确标注混合参数。
6. **【中】openworker 表述“首轮”不实**：`aihub.md`、`roadmap/index.md`、`standards/index.md` 规则示例仍写“首轮 rc=1”，实际 5/5 repeats 全部 rc=1。
7. **【中】固定模型命名不一致**：页面/报告写 `modelhub/deepseek-flash`，runner wire id 为 `deepseek-flash`，`owteams_shim.py` 的 `modelhub/deepseek-flash` 正是 openworker 404 根因；EVIDENCE_VERIFY 已识别但页面/口径未统一。
8. **【中】openworker 数据层未标 infra**：`run_error=null`，`analyze_project.py` 归类 `incomplete_no_timeout` 并把 6.58s 均值排入 ranking；页面/报告靠人工排除，存在下游误读风险。
9. **【中】EVIDENCE_VERIFY 自述过期/笔误**：§5 称 results 页无 30m 行（15:42 已更新）、称 benchmark 页仍旧口径（15:40 已更新）；§2 “6 臂 25 run”应为 30 run；未指出 report “其余 repeat 未重跑”错误。
10. **【低】domains 舍入**：软件工程 42.20%（应为 42.21%）、Top3 加权 92.04%（应为 92.05%）；页内已声明舍入，不影响结论。
11. **【低】评价页未随 30m 刷新**：`evaluation/harness`、`evaluation/model-compare` 仍为 13:17 版本（仅指向 results；harness 页未提 openworker infra 标注）。
12. **【低】小口径/文档缺口**：results lead 把 3m/10m 称“仅历史”（标准称小档诊断）；`technical/index.md` §5 “下一步…7 臂 k=5 重跑”已过时；`SOTA_AUDIT.md` “保留页仍未改/benchmark 页仍写旧 30m 待做”已过时；仓库 `ops/aihub-orthogonal/` 无 30m `comparison.json`（仅共享目录有）；`data-sharing` 引用不存在的 `manifests/MANIFEST.json`（既有缺口）；`_full.log` 无 returncode 字段导致仅凭日志无法复原被覆盖首轮 rc。

## 8. 结论

- **数字层面通过**：30m 5/5 summary、35 result、2,240 次 verify 齐备；独立重算与 `analyze_project.py`、共享 `comparison.json`、results/benchmark/report/EVIDENCE_VERIFY 主表**逐项一致**（opencode 518.02 < pi 850.58 < antigravity 916.43 < claude-code 940.63 < codex 1021.65 < dsh 1446.75*；openworker 6.58 INFRA；strict complete 22/35；唯一超时 dsh r4 deadline-full-timeout）。
- **openworker 分类通过（表述需改）**：5/5 rc=1 + stderr + proxy `model_not_found` 证据链成立，results/benchmark/report/共享 README 均如实标基础设施/proxy 失败、不排名、未重试/伪造；但三处页面仍写“首轮”，且数据层 `run_error=null` 未结构化标注。
- **发布链路不通过**：`gen --check` FAIL、18 页生成物 stale/缺失，30m 结果尚未进入 `docs/opensource` 产物。
- **审计信任缺口**：antigravity r4/r5 重跑替换覆盖了原始结果（r4 未披露、report 误称“其余 repeat 未重跑”、r5 原 rc 不可验证）、`r5/summary.json` 由外部脚本重写、harness `--print-timeout` 中途由 880s 改 1810s 造成混合参数；在统一口径前，antigravity 的 916.43s/4/5 应带“r4/r5 重跑替换”强标注（或按 869.24s/3/5 首轮口径处理），相关缺口需由对应 owner 修复后复检。
