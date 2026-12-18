---
title: AIHub 详细：参考架构与产品 · SOTA Benchmark 与质量标准（v1）
lead: SOTA agent benchmark 调研与 harness-of-harnesses 判据：质量硬门 + 配对质量非劣 + 最短交付时间 T*。
description: SOTA benchmark 调研（编码/桌面/Web/工具/长时程/编排）与 harness-of-harnesses 质量标准 v1。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [参考架构与产品](../index.html)

## SOTA Benchmark 调研与 harness-of-harnesses 质量标准（v1）

**口径。** 2026-12-18 检索官方榜单、论文与项目页；榜单是动态快照，已核验事实与提案分开标注。外部 benchmark 只作市场/校准证据，不当作 AIHub 产品证据。成本与合规不作门控；token/费用仅作非门控观测。

**一、SOTA benchmark 地图。**

| 类别 | 基准（访问 2026-12-18） | 质量与关键事实 | 对 harness-of-harnesses 的含义 |
| --- | --- | --- | --- |
| 编码/软件工程 | Terminal-Bench 4.1；SWE-bench Verified（500）；SWE-Bench Pro（1,865：731 public/858 held-out/276 commercial）；ShellBench/编码 harness 研究 | 质量用可执行测试/verifier；Terminal-Bench 2.1 同模型换 agent 分差最高 29.2pp；模型 vs scaffold 方差约 81–91% vs 5–14%；step/timeout/资源/版本会改变排名；榜单给质量、成本、token，但缺交付时间 | 必须固定 benchmark 版本、timeout、资源与模型快照，按 model×agent 配对；公开榜单只作校准，不能替代交付时延证据 |
| 桌面/Web/工具 | OSWorld-Verified（2025-07 最佳 60.76%）；OSWorld 2.0（108 任务/500 步，最佳 20.6%）；WebArena/BrowserGym；tau-bench/tau2-bench；MCP-Universe（最佳 44.16%）；MultiAgentBench/MAST | 多数只报单次 pass@1/部分分；tau-bench 明确 pass^k（GPT-4o pass^1<50%、pass^8<25% retail）；OSWorld 2.0 在 137–163 分钟 bin 最佳 <10%、>163 分钟为 0%；MAST 归纳 14 类多 Agent 失败模式 | horizon/step budget 主导成功率；多数只适合作能力/回归门；必须补 repeats/pass^k、用户交互与端到端时间 |
| 长时程/可靠性 | METR HCAST/RE-Bench（50% time horizon）；Anthropic 自主性遥测；PaperBench（最佳 21.0%）；统计/污染研究 | 50% horizon 是人类专家任务时长、不是 agent 墙钟；Claude 3.7 Sonnet≈50min（2025-03），TH1.1 翻倍约 196.5 天；RE-Bench 2h AI 为人类 4×、8h 人类略胜、32h 人类 2×；Anthropic 指出 99.9 分位 turn 时长与任务难度 horizon 不同 | 时限是操作点而非普适排名：必须报多个 deadline、质量条件化时间分布、pass^k、删失与配对比较；horizon 不等于交付时间 |
| 编排/路由 | Terminal-Bench per-agent/per-model 榜；RouteLLM/FrugalGPT/AutoMix/RouterBench；LLM-Blender/MoA；serving 调度指标 | 路由/级联/集成多为成本-质量结果，缺端到端 agent 延迟；speculative agents 报 1.3–2.2× 加速但常伴精度损失；serving 的 TTFT/TPOT/goodput/tail latency/deadline 是概念类比 | 质量优先下，精度损失不可接受，除非最终产物通过 verifier；必须计量编排开销、排队、重试、fallback、验证与尾部延迟，不能把单次模型调用延迟当交付时间 |

**二、判断“优秀 harness of harnesses”的标准：质量优先的最短交付。**

**定义。** 只有通过独立 verifier 的产物才算交付；交付时间从任务派发到首次质量通过交付，包含排队、启动、路由、模型/工具调用、重试、fallback、交接与验证；失败/超时计为未命中，不得静默丢弃。质量保证是流程硬门（未通过不交付），不是对任意任务成功率的绝对担保；结论限定受测矩阵、版本与失效期。成本与合规不设门，token/费用仅作观测。

| 编号 | 门槛/指标 | 建议判定（须预注册） |
| --- | --- | --- |
| Q1 | 质量强制 | 每份交付由与 harness 隔离的独立 verifier（测试/rubric/artifact/protected 文件校验）执行；0 未验证接受；verdict 绑定 artifact digest；含篡改测试负数用例 |
| Q2 | 质量非劣 | 对最强单一 harness/参考基线：配对 95% CI 下界 ≥ −2pp，点估计不低于基线，任务族点降幅 ≤3pp；报 pass^k、首轮/重试/失败/超时，分母为全部 attempt |
| Q3 | 质量下限 Q | Q=P(最终交付在 T_max 前通过质量门)；要求 LCB95(Q) ≥ q0（建议 q0=0.90，由利益相关方设定）；报点估计、CI、审计样本量 |
| Q4 | 最短交付 T* | DHR(T)=P(首次质量通过交付≤T)；T*=min{T: LCB95(DHR(T)) ≥ δ}（建议 δ=0.80）；预注册操作时限 T_op，并报敏感性时限与人工校准时限；合格者按较小 T* 排名 |
| Q5 | 速度分布 | 以 right-censoring at T_max 的 competing-risks CIF 报 p50/p95/RMST；报删失/超时/崩溃/放弃；p95 不可识别时报 bound/not estimable；批量报 makespan；内部重试/fallback/speculation 全部计时 |
| Q6 | 统计、复现与有效性 | N≥100 任务（目标 300–400 以分辨 5pp 配对 DHR；k≥3 独立 episodes，先做 power）；同一任务版本配对、随机顺序；冻结 definition/manifest（model snapshot、provider、profile、工具、权限、环境、verifier、任务哈希）；版本固定；污染/反作弊审计；预注册主要终点；按任务族/任务做 paired bootstrap，Holm 校正；配对 95% CI 排除 0 才称胜 |

**排名规则。** 先过 Q1–Q2；合格者按更小 T* 排序，T* 相同按 DHR(T_op) 高、p95/RMST 短；不得从重叠 CI、单一时限或事后挑时限宣布赢家；报告完整 DHR(T) 曲线、rank probability、失败与删失。

**三、证据等级与当前状态。** E0 外部引用 → E1 内部参考臂/管线验证 → E2 固定公开 benchmark 锚点校准（pin 版本/数据集哈希、官方兼容 verifier）→ E3 配对 model×harness 矩阵（≥2×2，重复与 CI）→ E4 经 AIHub 控制面 + 独立 verifier + 真实 provider 的配对质量非劣与交付时延试验 → E5 独立复现/外部审计。

当前 DSH 首版基线仅 **E1**：n=3 小型编码任务、单配置、直接 CLI 调用、未走 AIHub 控制面；3/3 通过、总墙钟 38.672s，只证明参考臂与验收管线可跑，不支持“最快/最好”结论。DSH 在 2026-12-18 的 Terminal-Bench 4.1 榜单无公开条目；公开承诺至少需 E4 通过并限定矩阵/版本/失效期。

**四、最小评测协议。**（1）同一冻结任务集、同一模型快照与资源/环境，各 harness 配对随机顺序；（2）每任务 5–10 次独立 trials，k≥3 独立 episodes，先做 power；（3）预注册 T_op/T_max/人工校准 deadline 与主终点；（4）记录每条 run 的 verifier verdict、artifact digest、时间戳、排队/启动/工具/重试/fallback/交接/验证耗时；（5）所有失败/超时/删失保留并计入分母；（6）报 Q、DHR(T)、T*、p50/p95/RMST、pass^k、ΔQ 与 CI、makespan、token/费用观测；（7）外部引用记录 URL、访问日期、版本/commit、状态（A/B/C/N）与快照哈希。

**五、结论。** 单次榜单分数或模型分数不能证明 harness-of-harnesses 优秀；本标准的可检验定义是：**在 Q1/Q2 质量硬门与质量非劣成立的前提下，用预注册 deadline 曲线比较 T*（首个达到置信要求的质量通过交付时限）**。仓库研究资料：`ops/aihub-benchmarks/`（详细调研与来源）；DSH 参考臂：`ops/aihub-baseline/` 与 [DSH 评测基线（首版）](../baseline/index.html)。
