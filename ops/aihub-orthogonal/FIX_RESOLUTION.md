# 30m 正交测评与页面整合：审计修复记录（2026-12-23）

依据 `FINAL_AUDIT.md`、`EVIDENCE_VERIFY.md`、`SOTA_AUDIT.md`：

1. **生成链路**：已在 `gen_ai_pages.py` 的 `PAGES` 与 `AI_PAGE_SET` 注册 3 个新增页（`aihub/evaluation/harness/index.html`、`aihub/evaluation/model-compare/index.html`、`aihub/standards/full-tests/domains/index.html`）；执行 `--write` 生成并 `--check` PASS，A4 全量校验通过。
2. **report.md antigravity r4/r5 披露错误**：已修正“其余 repeat 未重跑”为 r1–r3 未重跑；明确 r4/r5 首次因 antigravity CLI `--print-timeout 880s`（runner 参数）被截断，分别整次重跑为 r4 1106.751s/rc0/64-64、r5 1118.805s/rc0/64-64；r4/r5 首轮 result.json 已被覆盖（原 r5 首轮 rc 无法从结果文件恢复），属审计缺口；runner 已改为 1810s；results/benchmark 页已披露重跑与敏感度见 report。
3. **旧 3m/10m report/comparison**：`ops/aihub-project/report.md` 已更新 30m 状态（Harness 轴完成、指向 `ops/aihub-orthogonal/report.md`；Model 轴待重跑）；30m 分析另存 `ops/aihub-orthogonal/comparison.json` 与共享 `aihub-harness-30m-20261223/comparison.json`，不混入旧 3m/10m 文件。
4. **模型命名与 openworker**：统一写 ModelHub `deepseek-flash`（实际 wire id `deepseek-flash`；openworker 失败原因保留 `modelhub/deepseek-flash`→`deepseek-flash` 404 的说明）；全站改为“5/5 repeats rc=1 基础设施/proxy 失败”，不排名、不计能力。
5. **domain 舍入**：`full-tests/domains` 软件工程 42.20%→42.21%、Top3 加权 92.04%→92.05%，与独立复算一致；7 域合计仍 101,318（100%）。
6. **最新页面 SOTA 一致性**：`SOTA_AUDIT.md` 9 页 + 根 `aihub.md`、`technical/index.md` 已修复四档/旧 SOTA 残留；新增 evaluation 页与 domains 页，旧 harness/model 完整页保留旧入口链接，AIHub 新页提供摘要与链接（docs-publish-gateway 不发布未注册静态 legacy 副本，故不放入 docs 避免死链）。
7. **保留限制**：openworker 仍为 5/5 基础设施失败（未重试/未伪造；`result.json` 仍 `run_error=null`，下游需按 stderr/INFRA 排除，runner/analyzer 尚未结构化打标）；antigravity r4/r5 重跑属于事后参数修复而非预注册，结果页已披露；30m 仅 bank-A 64 题、k=5、同机无 cgroup/无硬配额，Model 轴统一 30m 重跑待做；旧 30m 五题库、v035、v006 仅历史参考。
