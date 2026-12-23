# STANDARDS_REVIEW — aihub/standards/index.md

审查对象：`ops/opensource-deploy/ai-content/aihub/standards/index.md`（本次仅改该文件 + 本记录）
日期：2026-12-23 ｜ A4 校验：`check_a4.py aihub/standards/index.md aihub/standards/index.html` → **2 页**（≤2 A4，余量约 1.3KB）

## 口径逐项确认

| 项 | 状态 | 位置/说明 |
| --- | --- | --- |
| 五档 3m/10m/30m/100m/full | ✅ | 表格五行；100m 补全为 88 题（fast 64 + hard 24） |
| 30m bank-A 64 题 = 单项目、约 30 分钟题量、k=5、cap 1800s | ✅ | 表格 30m 行（去掉易与"非容器隔离"冲突的"单容器"表述）+ 统一题库段 |
| 正交 model×harness：固定 deepseek-flash 测 harness；固定 dsh 测模型（同标准待统一重跑） | ✅ | §1 两条；明确不同时改变模型与 harness |
| 整体交付耗时：5 次全部纳入、超时 cap 右删失标 `*` | ✅ | §2 整体交付耗时（含"不得把 cap 当实际完成时间"） |
| 整体交付耗时与完整性并列 | ✅ | §2 两条主指标 + "不得只报 complete-only makespan 隐藏失败/超时 run" |
| 独立 verifier | ✅ | §2 完整性；交付后对快照逐题校验可见/隐藏测试、protected 路径、allowed_paths |
| 隔离/无配额限制 | ✅ | §3：同机独立工作区/HOME/进程组，非容器/cgroup，无 CPU/内存/磁盘/网络硬配额；不宣称容器级隔离/配额 |
| 旧协议历史 | ✅ | §1 禁止混算（harness.html v035、model-compare v006）；§3 旧逐题协议（300s/题、4 worker/臂、5-bank 逐题排名）；统一题库段补旧 30m 逐题质量门（120s/题、k=1） |
| full 分桶 | ✅ | 表格 full 行 + §3 新增 full 分桶条目（按 benchmark 分别报告、固定版本/verifier、先 pilot 再聚类） |
| 100m 6000s 例外 | ✅ | 表格 100m 行 + 总时限 + 末条诊断口径 |

## 本次修改要点

1. **基础设施/proxy 失败单列（新增规则）**：明确 openworker 30m 首轮 rc=1（`Harness rejected the request...`、proxy `model_not_found`）须如实标注为基础设施/proxy 失败，不得当作能力失败、不得静默重试掩盖或伪造；排除时须写明理由。
2. **正式结论门槛**：Harness 轴 30m 数据在 `/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/r1..r5`，须 5 份 `summary.json` 齐全后才汇总为正式结论；§3 同步写入"5 份 summary 齐全前不写正式结论"。
3. **deadline-full-timeout 单列**：cap 时刻 `completeness==1.0` 但进程被 kill 的 run 不计入 strict `complete`，也不隐藏（与 analyze_project.py 语义一致）。
4. **复现/汇总命令补全**：新增 `analyze_project.py --root <dir> --tiers 30m --out <comparison.json>`。
5. **full 分桶**独立条目；100m 题量口径补全；修正 30m 表格"单容器"措辞与 §3 隔离口径矛盾。

## 剩余注意事项（非本文件可改）

- `results/index.md`、`evaluation/harness/index.md` 若需同步 openworker infra 失败标注与 30m 最终表，属其他 worker 范围。
- 30m 正式结果须等 r1–r5 全部 summary 后由分析脚本产出，本文件只固化口径与数据路径。
