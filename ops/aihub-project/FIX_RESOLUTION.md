# 审计问题修复与复核（2026-12-23.3）

依据 `FINAL_AUDIT.md`（2026-12-23 11:52）逐项处理：

1. **P0/P1 10m r2 antigravity SIGBUS**：该 run 首次 `returncode=-7`、24/24 通过；按标准不计异常样本，已整次重跑替换为 `returncode=0`、wall=213.433s、24/24、Q5.0；`run_project.py` 的 `complete` 现同时要求 `returncode==0`；results/benchmark/report/共享证据同步更新（antigravity 10m: 5/5，中位 343.083s，范围 213.433–407.664s）。
2. **P1 隔离/配额过度声明**：standards/results/benchmark/report 已明确：本次为同机独立工作区/HOME/进程组（非容器/cgroup 隔离，无 CPU/内存/磁盘/网络硬配额）；隐藏测试不在工作区但同机数据根可读，依赖独立 verifier 与事后轨迹/完整性扫描（70 个 stdout/stderr 扫描未发现 hidden_tests/429/越界）。
3. **P1 comparison 滞后/双 schema**：用最终 `ops/aihub-project/analyze_project.py` 重新生成 `comparison.json`（schema `aihub.project-delivery-analysis.v1`），同步覆盖共享 `comparison.json`；两份一致，10m 为完整 5 repeats（非 preliminary）。
4. **P1 3m log-summary 规范歧义**：results/benchmark/report 已披露：hidden 要求 message 去尾部空白/保留内部空格未在 prompt/README 文档化，pi r1 / antigravity r4 因此 7/8；当前严格计入 completeness，已记录为题面修订项，未静默改题。
5. **P2 证据路径**：results 页改为 `ops/aihub-project/analyze_project.py`。
6. **P2 standards 30m 状态**：已改为“项目级重跑待做（当前仅旧逐题历史）”；results/benchmark 一致。
7. **P2 题集重叠**：已披露 3m/10m 共享 `lru-cache`、`task3-migration-config`（10m 独立题 22/24）。
8. **P2 codex 3m 归因**：report 已写明 r3 仅工具结果/清单，r4 才有 `final_answer`/`turn.completed`。
9. **P2 results 措辞**：已改为“慢于全部 5/5 臂（排名低于）”。
10. **P2 可观测性/字段命名**：报告限制已覆盖部分；`comparison.json` 的 `makespan_full_delivery_*` 在 `metric_definitions` 中注明为内容完整交付口径（含 cap 截断）不可当严格 complete 耗时；严格排名用 `makespan_complete_*`。
11. **P2 README/HANDOFF 历史声明**：保留时间线，新增 2026-12-23.3 说明将旧 30m 逐题标为历史；旧条目不改写。

复核命令：`gen_ai_pages.py --check` PASS（134 页 stale=0）；A4 132 页全部 ≤2 A4；独立数值复核（`EVIDENCE_VERIFY.md`）与最终 `comparison.json` 一致；audit 的旧行作为历史记录保留（`FINAL_AUDIT.md`），本文件说明修复后状态。


## 2026-12-23.4 主指标调整（用户要求）

- 结果表主指标改为**整体交付耗时**：每个项目交付 run 从开始到进程结束的 wall-clock，k=5 全部 run 纳入；报告每臂 5 次均值 + 5 次明细/范围；超时/未退出 run 在全局 cap 时刻右删失并标 `*`，不得把 cap 当实际完成时间。
- 完整性与整体交付耗时并列：保留 `完整/5`、completeness 均值/范围；complete-only makespan 降为辅助诊断，不再作为结果表主耗时列。
- 更新页面：standards（定义）、results（3m/10m 两表与结论）、benchmark（结果表/说明）；report 重写；`analyze_project.py`/`comparison.json` 新增 `overall_delivery_mean_s` 与 `overall_delivery_values`；同步共享证据、metadata 与 changelog。
- 完整性与耗时结论：整体交付耗时均值两档最低均为 opencode（3m 33.44s、10m 164.98s），且两档 5/5；其余见 results/report。超时 run 与不完整交付不得宣称比完整交付更快。
