# SOTA benchmark 调研与 harness-of-harnesses 质量标准（v1）

日期：2026-12-18（Asia/Shanghai）。本目录是调研方法/索引与标准文档（GitLab 只放代码/设计）；原始调研报告、来源快照与结构化数据存档在 3FS：`/hf3fs-jd/data/tmp/aihub-benchmark-research-20261218/sota-reports/`（含 SHA256SUMS）。公开摘要页为 `docs/opensource/aihub/architecture/benchmarks/index.html`（2 页 A4）。

## 结论摘要

- 单次 public leaderboard 分数（或模型分数）不能证明 harness-of-harnesses 优秀；同模型换 agent 可产生数十个百分点差异，资源/超时/benchmark 版本也会改变排名。
- 建议标准：**质量硬门（独立 verifier）→ 配对质量非劣 → 在预注册 deadline 下比较最短交付时间 T\***；成本/合规不作门控，token/费用仅作观测。
- 当前 AIHub 的 DSH 基线是 **E1 参考臂**（3 个合成编码任务、单配置、直接 CLI，3/3 通过、总墙钟 38.672s），不是 SOTA，也不支持“最快/最好”承诺。
- 要达到可公开声明的“质量优先最短交付”，至少需要 **E4**：经 AIHub 控制面/独立 verifier、真实 provider、≥2 harness（最好 ≥2 model）、配对重复试验并报告 CI/删失/pass^k。

## 调研范围（SOTA benchmark 地图）

| 类别 | 代表基准 | 已核验要点（2026-12-18） | 对 harness 判据的含义 |
| --- | --- | --- | --- |
| 编码/软件工程 | Terminal-Bench 4.1；SWE-bench Verified 500；SWE-Bench Pro 1,865（731 public/858 held-out/276 commercial）；ShellBench、编码 harness 研究 | TB 2.1 同模型换 agent 最高 29.2pp；模型 vs scaffold 方差约 81–91% vs 5–14%；step/timeout/资源影响排名；榜单缺交付时间列 | 必须固定版本/资源/模型快照，按 model×agent 配对；公开榜单只作校准 |
| 桌面/Web/工具 | OSWorld-Verified（2025-07 最佳 60.76%）；OSWorld 2.0（108 任务/500 步，最佳 20.6%）；WebArena/BrowserGym；tau-bench/tau2-bench；MCP-Universe（最佳 44.16%）；MultiAgentBench/MAST | 多数仅单次 pass@1；tau-bench 明确 pass^k（GPT-4o pass^1<50%、pass^8<25% retail）；OSWorld 2.0 长时程 bin 最佳 <10%、>163 分钟 0%；MAST 14 类失败模式 | horizon/step budget 主导；多数仅作能力/回归门；需补 repeats/pass^k、用户交互时间与端到端延迟 |
| 长时程/可靠性 | METR HCAST/RE-Bench；Anthropic 自主性遥测；PaperBench；评测统计/污染研究 | 50% horizon 是人类任务时长而非 agent 墙钟；Claude 3.7 Sonnet≈50min（2025-03），TH1.1 翻倍约 196.5 天；RE-Bench 2h/8h/32h 下 AI 与人类排名变化；Anthropic 区分 turn 时长与任务 horizon | 时限是操作点而非普适排名；报多 deadline、质量条件化分布、pass^k、删失和配对比较 |
| 编排/路由 | TB per-agent/per-model 榜；RouteLLM/FrugalGPT/AutoMix/RouterBench；LLM-Blender/MoA；LLM serving 指标 | 路由/级联/集成多为成本-质量结果；speculative agents 报 1.3–2.2× 加速但可能精度损失；serving 的 TTFT/TPOT/goodput/tail/deadline 可类比 | 质量优先下，除非最终产物过 verifier，否则精度损失不可接受；计量编排开销、排队、重试、fallback、验证与尾部延迟 |

详细表、来源、数值与未核验项见 3FS `sota-reports/`（文件可从 `/hf3fs-jd/data/tmp/aihub-benchmark-research-20261218/sota-reports/` 读取）：

- `sota-reports/bench-coding.md` / `.json`：编码/软件工程 benchmark、harness/scaffold 研究（Terminal-Bench、SWE-bench、SWE-Lancer、Aider、HarnessTax、LHTB 等）。
- `sota-reports/bench-agent.md` / `.json`：OSWorld/OSWorld 2.0、WebArena/BrowserGym、GAIA、tau-bench/tau2、BFCL、MCP-Universe、AppWorld、ScienceAgentBench、AgentBench、MultiAgentBench 等。
- `sota-reports/bench-longhorizon.md` / `.json`：METR HCAST/RE-Bench、Anthropic/OpenAI/Google 公共工作、pass^k、统计/样本量/删失、deadline 指标与评分细则。
- `sota-reports/bench-harness.md` / `.json`：Terminal-Bench/SWE-bench harness 效应、多 Agent/路由/级联/推测执行、serving/queueing 指标与协议。
- `sota-reports/bench-audit.md` / `.json`：对 AIHub 现有 benchmark 引用与 DSH 基线的 gap matrix、证据等级与下一步。

## 判断标准（质量优先的最短交付）

### 定义

评测基线/参考臂：冻结单一 `model × harness × protocol × environment × constraints` 配置下对固定任务集的测量。质量优先最短交付：只有通过独立 verifier 的产物才算交付；交付时间从任务派发到首次质量通过交付，包含排队、启动、路由、模型/工具调用、重试、fallback、交接与验证；失败/超时计为未命中，不得静默丢弃。质量保证是流程硬门，不是绝对成功率担保；结论限定受测矩阵、版本与失效期。成本与合规不作为门控，token/费用只作非门控观测。

### 门槛（预注册）

| 编号 | 门槛/指标 | 判定 |
| --- | --- | --- |
| Q1 | 质量强制 | 独立 verifier 执行 tests/rubric/artifact/protected 校验；0 未验证接受；verdict 绑定 artifact digest；含负数/篡改测试 |
| Q2 | 质量非劣 | 对最强单 harness/基线：配对 95% CI 下界 ≥ −2pp，点估计不低于基线，任务族点降幅 ≤3pp；报 pass^k、首轮/重试/失败/超时，分母全部 attempts |
| Q3 | 质量下限 Q | Q=P(最终交付在 T_max 前通过质量门)；LCB95(Q) ≥ q0（建议 q0=0.90，利益相关方设定）；报点估计、CI、审计样本量 |
| Q4 | 最短交付 T\* | DHR(T)=P(首次质量通过交付≤T)；T\*=min{T: LCB95(DHR(T)) ≥ δ}（建议 δ=0.80）；预注册 T_op，并报敏感性与人工校准 deadline；合格者按更小 T\* 排名 |
| Q5 | 速度分布 | right-censoring at T_max 的 competing-risks CIF 报 p50/p95/RMST；报删失/超时/崩溃/放弃；p95 不可识别时报 bound/not estimable；批量报 makespan；内部重试/fallback/speculation 全计时 |
| Q6 | 统计/复现/有效性 | N≥100 任务（目标 300–400 分辨 5pp 配对 DHR；k≥3 独立 episodes，先做 power）；同任务版本配对随机顺序；冻结 definition/manifest（模型快照、provider、profile、工具、权限、环境、verifier、任务哈希）；版本固定；污染/反作弊审计；预注册主要终点；按任务族 paired bootstrap + Holm；配对 CI 排除 0 才称胜 |

### 排名与报告

1. Q1/Q2 不通过直接淘汰。
2. 合格者按较小 T\* 排序；T\* 相同按 DHR(T_op) 更高、p95/RMST 更短。
3. 不从重叠 CI、单一时限或事后挑时限宣布赢家；报告完整 DHR(T) 曲线、rank probability、失败与删失。
4. 报告字段至少含：任务/族/时长分层、N/k、T_op/T_max/人工时限、Q + CI、DHR(T) + CI、T\* + δ、p50/p95/RMST + 可识别性、pass^3/pass^5、ΔQ/ΔDHR 配对 CI、makespan、token/费用观测、全部失败/超时/删失原因。

### 证据等级

- E0：外部引用/市场证据（仅定位）。
- E1：内部参考臂/管线验证（当前 DSH 基线：n=3、3/3、38.672s；仅证明可跑通与验收脚本工作）。
- E2：固定公开 benchmark 锚点校准（Terminal-Bench 4.1 pin 版本/哈希或 SWE-bench Verified/Pro public split，官方兼容 verifier）。
- E3：配对 model×harness 矩阵（≥2×2，重复、pass^k、CI、Δ）。
- E4：经 AIHub 控制面/独立 verifier + 真实 provider 的配对质量非劣与交付时延试验（公开“最快/最好”至少需 E4）。
- E5：独立复现/外部审计。

## 当前状态与缺口（来自 audit）

- DSH 首版基线 = E1，未走 AIHub adapter/ControlPlane，未冻结 definition/fingerprint，模型/环境/provenance 记录不完整；DSH 在 2026-12-18 Terminal-Bench 4.1 榜单无公开条目。
- P1 control plane 未执行 verifier entrypoint，仅输出文本谓词；基线验收是外部脚本；因此“质量保证”尚未在产品路径内实现。
- 旧 architecture §4.8/表 11 仍把成本/合规当门控，与已修正定位（成本/合规非约束）冲突，需统一。
- 现有公开引用抽查大部分属实，但无 archived snapshot；TB 4.1 任务数约 66 未核验（官方 payload 仅给 n_trials=330）；SWE-Bench Pro、tau2-bench 未进来源表 34；无 DSH public anchor。
- 建议下一步：冻结 `aihub.evaluation_baseline.v1` definition/manifest → 将 verifier 移入产品路径 → pin 公开 anchor（E2）→ ≥2 harness 经 AIHub 真实 provider 配对（E3/E4）。

## 主要来源（访问 2026-12-18；完整 URL 见 research/*.json）

- Terminal-Bench leaderboard / release posts；SWE-bench Verified / Pro / SWE-bench harness docs；ShellBench (arXiv 2611.32946)；编码 harness 研究 (arXiv 2611.38385, 2612.00693, 2612.05657, 2611.41619, 2612.06816)。
- OSWorld-Verified / OSWorld 2.0；WebArena/BrowserGym；tau-bench (arXiv 2406.12045) / tau2-bench；MCP-Universe；AppWorld；BFCL；MultiAgentBench；MAST (arXiv 2503.13657)。
- METR HCAST / RE-Bench / time-horizons；Anthropic autonomy telemetry；OpenAI PaperBench；pass^k 与评测统计/污染研究。
- RouteLLM、FrugalGPT、AutoMix、RouterBench、LLM-Blender、MoA、RouterArena、serving 调度（TTFT/TPOT/goodput/tail latency）。
- 全量来源见 3FS `sota-reports/bench-*.md/.json` 的 Source 列表与 audit 报告。

## Full-tests asset mirror (2026-12-19)

Top-10 benchmark code snapshots: GitLab mch/aihub-vendor (commit 82479fe) `benchmarks/`; data: 3FS `/hf3fs-jd/data/tmp/aihub-benchmarks-full-20261219/data/`; manifest `ops/aihub-benchmarks/assets-manifest.json`. Gaps: GAIA/GPQA gated or encrypted; OSWorld/WebArena task configs only; Terminal-Bench code+metadata only; tau2-bench partial data (8 files).
