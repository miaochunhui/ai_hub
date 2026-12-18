# Harness-of-Harnesses Evaluation: Evidence Survey and Quality-First Shortest-Delivery Protocol

**Access date:** 2026-12-18  
**Worker unit:** bench-harness (root task `sota-harness-eval`)  
**Status:** final report; evidence survey plus proposed protocol and acceptance criteria. No modifications to `/home/mch/ai_hub` or `aihub-vendor`; no secrets.

**Convention:** Sections A1–A6 are verified facts, or abstract-level evidence explicitly labelled as such. Sections B1–B7 are my proposals, not empirical claims. URLs and verification status are listed in the Sources section.

## 0. Bottom line

1. **Harness and configuration effects are first-order.** In Terminal-Bench 2.1, changing only the agent while holding the model label fixed produced differences from 2.7 to 29.2 percentage points on the same task set (for example, GPT-5.4 mini: Codex CLI 66.1% vs Terminus 2 36.9%). Anthropic found a 6-point success-rate swing from resource-enforcement configuration alone with the same model, harness, and tasks. Benchmark version changes are also large and non-monotonic. [S3, S4, S17]
2. **Leaderboard comparability is a controlled experiment, not a formality.** Terminal-Bench explicitly treats timeout changes as score-invalidating, requires trajectories for passing trials, and audits reward hacking. Resources, time limits, benchmark version, verifier version, and infrastructure must be treated as experimental variables. [S6, S7, S17]
3. **Public agent benchmarks under-report delivery-time and queueing metrics.** The live Terminal-Bench leaderboard exposes resolution rate, cost, and tokens with 95% confidence intervals, but not p50/p95 delivery time, deadline attainment, retries, or orchestration overhead. LLM-serving research supplies mature analogues: TTFT/TPOT, goodput, SLO attainment, tail latency, and deadline scheduling. [S2, S32, S33, S35]
4. **Routing, cascades, and ensembles are mostly cost/quality results; agentic routing and speculation are early preprints.** Some speedups exist, but speculative interaction agents report 'minor accuracy loss', which is not acceptable under a strict quality-first gate without verification. [S22–S30]
5. **Proposed decision rule:** pass validity/compliance/cost gates, require paired quality non-inferiority (observed point estimate at least baseline; 95% CI lower bound no worse than -2.0 pp; no task-family point drop above 3.0 pp), then minimize p95 end-to-end delivery time (or batch makespan) with deadline attainment as a guardrail. Count every internal retry, fallback, and speculative attempt; treat cost and tokens as telemetry and budget gates, never as a speed or quality win. [B sections]

## Part A — Verified evidence (access date 2026-12-18)

### A1. Terminal-Bench: per-harness/per-model leaderboard, time limits, passes, integrity

- **Benchmark definition.** The Terminal-Bench 2.0 paper (arXiv:2601.11868, submitted 2026-01-17) describes 89 unique terminal tasks with human-written solutions and verification tests; frontier models and agents scored below 65% in that release. [S1]
- **Per-agent/per-model leaderboard.** The live leaderboard page at access date is Terminal-Bench 4.1 and labels columns `RANK`, `MODEL`, `AGENT`, `RESOLUTION RATE`, `COST`, `TOKENS`; its footer says the displayed resolution rate is for Terminal-Bench 4.1 tasks and whiskers span the 95% confidence interval. Individual row values are client-loaded and were not extracted; I verified column structure and footer only. [S2]
- **Same model, different agent: large observed deltas (Terminal-Bench 2.1 announcement table; 89 tasks, 28 fixed).** Holding the model label fixed and changing agent: GPT-5.4 mini, Codex CLI 66.1% vs Terminus 2 36.9% (29.2 pp); GPT-5.4, Codex CLI 77.3% vs Terminus 2 54.8% (22.5 pp); GPT-5.3-Codex, Codex CLI 79.1% vs Terminus 2 68.5% (10.6 pp); Sonnet 4.6, Claude Code 58.5% vs Terminus 2 51.5% (7.0 pp); Opus 4.6, Claude Code 70.1% vs Terminus 2 63.8% (6.3 pp). These are agent-model pairs reported by the benchmark team, not an independent replication; model aliases/versions were not independently verified. [S3]
- **Time limits affect task difficulty and comparability.** A 2025-09-09 Terminal-Bench post documented a submission that changed timeouts to a fixed 30 minutes per task. The team stated most tasks then had a 5-minute limit; this increased timeouts on 75 tasks, left 2 unchanged, and reduced 3. The submission was replaced by a footnote until corrected, because entries must solve the same tasks under the specified time constraints. This predates current 4.x and must not be quoted as the current timeout. [S6]
- **Current timeout/resource policy.** The 2026-08-28 Terminal-Bench 4.0 post states all tasks are now set to a flat agent timeout of 8 hours, after resource calibration; it removed 8 tasks (2 saturation, 2 refusals, 2 public solutions, 2 unresolved) and fixed 19. A task is 'saturated' when every class in every family of the latest generation solves it 5/5 times. It reports fewer agent timeouts/errors than 3.0 and large execution-time variance for Sonnet 5. [S4]
- **Benchmark version changes are large.** Terminal-Bench 3.0 (2026-07-30; 74 tasks across 7 domains) reports Fable 5 at 83.8% on 2.1 but 33.8% on 3.0, and Opus 4.8 at 78.9% on 2.1 but 21.1% on 3.0. [S10]
- **Verifier noise is measurable.** Terminal-Bench 4.1 (2026-11-09) regraded 4.0 leaderboard artifacts with improved verifiers: 162 trials changed score; 134 were expected from verifier changes (89 false negatives and 45 false positives); 28 were attributed to measurement discrepancies and retained their original 4.0 scores. The team states all scores remained within previously reported 95% CIs. [S5]
- **Pass accounting and integrity.** A 2026-04-19 post requires ATIF trajectories for all passing trials, runs an agent judge over all passing trials, scores reward hacking as 0 for that trial, and may remove submissions for cheating. Examples include modified timeouts, embedded encrypted solutions, uploaded tests, and curling solutions from the internet. [S7]
- **Adaptor/meta-benchmark precedent.** Harbor was released alongside Terminal-Bench 2.0 (2025-11-07) for cloud containers, rollouts, and agents; Harbor-Index 1.0 (2026-06-29) reports 82 tasks distilled from 6,627 candidates across 54 adapters and 29 benchmarks, with no tested agent-model pair clearing 30% and GPT-5.5 on Codex CLI leading at 25.6%. The project reports adapters are built for parity and that seeding consumed 226B tokens and over $300K. These are project-reported, not independently replicated. [S8, S9]
- **Benchmark versions in 2026:** 2.0 (2025-11-07), 2.1 (2026-05-06), 3.0 (2026-07-30), 4.0 (2026-08-28), 4.1 (2026-11-09). This rapid versioning is a reproducibility hazard if results are not version-pinned. [S3, S4, S5, S8, S10]

### A2. SWE-bench: harness/scaffold effects and integrity controls

- **Benchmark difficulty baseline.** The SWE-bench paper (arXiv:2310.06770v3) introduces 2,294 real GitHub issues from 12 popular Python repositories; the original best model, Claude 2, resolved 1.96%. This is historical (2023) and not a current leaderboard value. [S12]
- **Interface/scaffold design changes results.** SWE-agent (arXiv:2405.15793v3) introduces an agent-computer interface (ACI) and reports that ACI design affects agent behavior and performance; it reports 12.5% pass@1 on SWE-bench and 87.7% on HumanEvalFix, far above prior non-interactive LM results. The abstract does not isolate a single same-model scaffold delta. [S13]
- **Simple scaffolds can outperform complex agents.** Agentless (arXiv:2407.01489v2) uses a three-phase localization, repair, and patch-validation pipeline and reports 32.00% (96 fixes) on SWE-bench Lite at $0.70, the highest performance among existing open-source software agents at the time. This is cross-system evidence that scaffold complexity is not automatically quality; it is not a clean paired same-model causal estimate. [S14]
- **Leaderboard accounting rules.** The SWE-bench experiments repository states that reasoning traces have been required since 2024-07-29; if a system is best@k or uses multiple attempts, trajectories must reflect all rollouts and the mechanism selecting the submitted solution. The 'verified' checkmark uses random-subset re-execution; `swebench submit verify` re-grades every instance from recorded test output. The 'Bash Only' view is a filter on the Verified board for mini-SWE-agent runs. As of 2025-11-18, Verified and Multilingual submissions are restricted to academic/research institutions with open-source methods and peer-reviewed publications. [S15]
- **Validity caveat.** A 2025-12 arXiv paper (2512.10218v2) reports 500 SWE-Bench-Verified issues and finds models performed 3x better on SWE-Bench-Verified than on BeetleBox/SWE-rebench and 6x better at finding edited files, suggesting overlap/training memory and warning that benchmark scores may favour models over strong agent design. [S16]
- **Access limitation.** The live SWE-bench leaderboard at swebench.com timed out at access time. I did not verify current per-scaffold leaderboard rows; the SWE-bench experiments README was read via its jsDelivr mirror of the official repository. [S15]

### A3. Multi-agent orchestration benchmarks

- **MultiAgentBench (arXiv:2503.01935v2).** Evaluates LLM multi-agent systems on task completion plus milestone-based collaboration/competition KPIs; compares star, chain, tree, and graph coordination protocols plus group discussion and cognitive planning. Reports gpt-4o-mini has the highest average task score, graph structure performs best in the research scenario, and cognitive planning improves milestone achievement by 3%. [S18]
- **Why multi-agent systems fail (arXiv:2503.13657v3).** MAST-Data contains 1600+ annotated traces from 7 popular MAS frameworks. The taxonomy has 14 failure modes in 3 categories: system design, inter-agent misalignment, and task verification; human inter-annotator agreement is kappa = 0.88. The abstract notes performance gains of MAS on popular benchmarks are often minimal. [S19]
- **Foundational multi-agent benchmarks/frameworks.** MetaGPT encodes standard operating procedures into multi-agent prompt sequences for software engineering; AgentBench evaluates LLMs across 8 interactive environments and reports large gaps between top commercial and open models. [S20, S21]
- **AgentTeams:** no exact primary benchmark paper named 'AgentTeams' was found in arXiv title search or OpenAlex at access time. Treat this as unverified; use MultiAgentBench, AgentBench, MetaGPT, and MAST as the verified orchestration evidence. [S41]

### A4. Routing, ensembles, cascades, agentic routing, and speculation

- **RouteLLM (arXiv:2406.18665v4).** Learns routers that dynamically select between stronger and weaker LLMs using preference data; reports over 2x cost reduction in certain cases without compromising response quality, with transfer when the strong/weak models change. This is a cost-quality, mostly single-turn result; it does not measure end-to-end agent delivery time. [S22]
- **FrugalGPT (arXiv:2305.05176v1).** Studies prompt adaptation, LLM approximation, and LLM cascades; reports matching the best individual LLM (e.g. GPT-4) with up to 98% cost reduction or improving accuracy over GPT-4 by 4% at the same cost. Cascades can add escalation latency, which the abstract does not quantify. [S23]
- **AutoMix (arXiv:2310.12963v5).** Uses few-shot self-verification plus a POMDP router that decides whether to route to a larger model; reports over 50% cost reduction for comparable performance across five models and five datasets. [S24]
- **RouterBench (arXiv:2403.12031v2).** Provides 405k inference outcomes and a systematic framework for multi-LLM routing, highlighting missing standardized evaluation for routers. It focuses on routing decisions, not agent-execution state. [S25]
- **LLM-Blender (arXiv:2306.02561v3) and Mixture-of-Agents (arXiv:2406.04692v1).** LLM-Blender ensembles with PairRanker and GenFuser and reports gains over individual LLMs; MoA reports 65.1% vs 57.5% for GPT-4 Omni on AlpacaEval 2.0 using open-source models. Neither abstract reports end-to-end latency or orchestration overhead; both add multiple calls and aggregation. [S26, S27]
- **Budget-Aware Agentic Routing (arXiv:2602.21227, 2026-02-04; preprint, abstract only).** Frames agentic routing as sequential, path-dependent step-level model selection under strict per-task budgets; early mistakes compound, rewards are often end-of-episode, and per-task spending limits matter. Reports improving the cost-success frontier; no latency or end-to-end makespan results are in the abstract. [S28]
- **Agentic Routing: The Harness-Native Data Flywheel (arXiv:2607.11399, 2026-07-13; preprint, abstract only).** Proposes step-level routing conditioned on full harness state (observation, context, control, action, state, verification), either selecting one best-fit model or an ensemble; logs routing records into a data flywheel; mentions DRACO and PinchBench. The abstract reports no quantitative speed results. [S29]
- **Speculative Interaction Agents (arXiv:2605.13360, 2026-05-13; preprint, abstract only).** Uses asynchronous I/O and speculative tool calling for real-time agents; reports 1.3–1.7x speedups for strong cloud models with 'minor accuracy loss' and 1.6–2.2x speedups with Qwen2.5-3B-Instruct and Llama-3.2-3B-Instruct across tool-calling benchmarks. Under quality-first evaluation, accuracy loss is disqualifying unless speculation is verified and the final accepted artifact meets the quality gate. [S30]

### A5. Workload and queueing metrics

- **Tail latency is canonical in large-scale serving.** 'The Tail at Scale' (Dean and Barroso, CACM 2013; DOI metadata verified via OpenAlex; full text closed access) is the primary reference for tail-latency amplification under fan-out and for hedged requests as a latency mitigation. No exact numeric claim from the paper is used here. [S31]
- **Serving already defines constraint-qualified metrics.** DistServe uses TTFT (time to first token), TPOT (time per output token), and goodput — the maximum request rate served within both TTFT and TPOT constraints — reporting 7.4x more requests or 12.6x tighter SLO while staying within constraints for more than 90% of requests. [S32]
- **Queueing and tail behavior at serving scale.** Llumnix addresses heterogeneous/unpredictable requests causing queuing delays, poor tail latencies, and SLO violations; reports order-of-magnitude tail-latency improvement, up to 1.5x acceleration for high-priority requests, and up to 36% cost savings at similar tail latency. Sarathi-Serve targets the throughput-latency tradeoff under tail-latency constraints, reporting 2.6x (Mistral-7B), 3.7x (Yi-34B), and up to 5.6x (Falcon-180B) higher serving capacity vs vLLM. [S33, S34]
- **Deadline attainment and admission control.** Scorpio targets heterogeneous TTFT/TPOT SLOs with least-deadline-first reordering, rejects unattainable requests, and uses prediction-based guards; it reports up to 14.4x goodput and up to 46.5% SLO-adherence improvement under high load. For a quality-first harness benchmark, any request/task rejected or dropped by admission control must count as a failure; otherwise deadline attainment can be improved by abandoning tasks. [S35]
- **Observed gap.** The Terminal-Bench leaderboard reports quality, cost, and tokens with CIs, but not p50/p95 delivery time, deadline attainment, retry counts, or orchestration overhead. This is the metric gap the proposed protocol fills. [S2]

### A6. What the evidence does and does not establish

Derived observations (interpretation, not new measurements):
- A harness-of-harnesses cannot be evaluated by model-only benchmark scores or a single harness's score. Same-model harness deltas can reach tens of points; resource enforcement alone can move scores by several points, and benchmark versions move scores by much more. [S3, S4, S17, S10]
- Paired, configuration-controlled comparisons are necessary. Unpaired leaderboard deltas below about 3 pp deserve skepticism unless eval configuration is documented and matched; naive binomial CIs already span 1–2 pp in the cited Anthropic analysis. [S17]
- Evidence does not show that more agents, more routing, or more complex scaffolds reliably improve quality. MAST documents many failure modes with typically minimal gains, and Agentless finds a simple pipeline beats complex open-source agents on SWE-bench Lite at low cost. [S14, S19]
- Cost-focused routing/cascade/ensemble results should not be treated as delivery-time wins, and agentic routing/speculation papers are early preprints without verified end-to-end agent latency and quality data. [S22–S30]
- LLM-serving metrics are the right conceptual analogue for a harness that must deliver under deadlines, but they do not automatically encode task-level correctness. A quality-first protocol must combine task verifier quality with end-to-end, quality-conditioned delivery time. [S32–S35]

## Part B — Proposed criteria and protocol (not empirically validated)

### B1. Objective and definitions

Let `q(a)` be the paired official-verifier pass rate across all scheduled trials for arm `a`; `T95(a)` be the 95th percentile of end-to-end time-to-quality-pass; `D(a)` be deadline attainment over all scheduled trials; and `M(a)` be batch makespan. The proposed lexicographic objective is:

1. Reject `a` if validity, compliance, or pre-registered cost-budget gates fail.  
2. Require quality non-inferiority against the paired baseline: observed `q(a) >= q(b)`, paired 95% CI lower bound `q(a)-q(b) >= -2.0 pp`, and no task-family point drop above 3.0 pp.  
3. Among arms passing (1)–(2), minimize `T95(a)` (single-task/deployment claim) or `M(a)` (batch claim), subject to deadline attainment not worsening.  
4. Cost and tokens are reported and capped as a gate; they are not in the objective.

Definitions:
- **Trial:** one independent execution of one arm on one task with a fresh environment and the full arm policy, including all internal routing, retries, fallbacks, speculation, and verification. A trial is not one model call.
- **Quality-pass:** the official task verifier passes the final artifact; independent artifact regrading must be possible. A harness's internal judge is not the ground truth.
- **Delivery time T:** wall-clock from scheduler dispatch to the consumer receiving the verifier-passing artifact. Includes queue wait, routing, all model/tool calls, retries, fallbacks, speculative branches, handoffs, and verification. Excludes harness development time and external human review.
- **Deadline D_task:** a pre-registered per-task target, identical for all arms, measured from dispatch. The official benchmark timeout is a separate hard cap and may not be altered. Deadline attainment counts only trials that both pass and finish within `D_task`.
- **pass@1:** pass rate over independent trials of the whole arm policy. If the arm uses internal best-of-k or multiple rollouts, every attempt is counted and disclosed; primary headline uses pass@1 per trial; best@k is secondary and not a substitute. [S15]
- **Orchestration overhead:** time spent in queueing, routing, scheduling, serialization, handoffs, retry bookkeeping, and other coordinator work, not in model inference or task tool execution. Report absolute seconds and share of T.
- **Cost gate:** pre-registered total and per-task budget cap. Compliance is binary; cost is a budget, not a ranking objective.

### B2. Protocol

1. **Pre-register the experiment.** Freeze primary/secondary endpoints, non-inferiority margin, sample size/power simulation, trial count, deadline derivation, retry/fallback/speculation rules, concurrency/offered load, model pool, cost/compliance caps, and analysis code before any candidate arm runs. Record deviations. No optional stopping on a favourable result.
2. **Pin the benchmark and task set.** Pin benchmark semantic version, dataset hash/commit, task IDs, verifier version, and scoring code. Use the full official suite (or a pre-registered stratified sample of at least 80 tasks including all task families). If composing multiple benchmarks through adapters, run a parity check: the adapter score for a fixed model must agree with the official harness within its CI on a sample; otherwise adapters are not comparable. The Harbor parity principle is the precedent. [S5, S9]
3. **Define paired arms.** Include (a) the incumbent baseline harness/orchestrator, (b) each constituent harness alone, and (c) the candidate harness-of-harnesses. Pair all arms on the same (task, model, trial index). Use at least two model classes: a strong anchor model and one other; if the candidate routes across models, all arms get the same allowed model pool and per-task budget caps, and every routing decision is logged. Same-model comparisons are the primary evidence; multi-model routing is part of the treatment. Do not compare a multi-model candidate to a single-model baseline without labelling the model-pool difference.
4. **Control environment and resources.** Use identical container image digests, CPU/RAM/GPU allocations, network policy, API model snapshots, rate limits, worker counts, and concurrency controls across arms. Publish both the guaranteed allocation and the hard kill threshold; calibrate the band so scores at floor and ceiling fall within noise. Anthropic recommends this two-parameter approach and reports a 6-point swing on Terminal-Bench 2.0 from resource enforcement alone. If using Terminal-Bench 4.x, keep its flat 8-hour agent timeout unchanged. [S4, S17]
5. **Set deadlines and timeout handling.** Use the official benchmark timeout as the hard cap. For the operational deadline `D_task`, run a pre-registered pilot on the baseline and set `D_task = min(official_timeout, max(15 min, 1.5 x baseline p95 completion time))` or use the application SLA; pre-register the formula, and keep it identical for every arm. Count timeout, failure, rejection, and dropping as non-attainment. Do not extend timeouts for one arm or retry outside the task deadline. Report both deadline attainment at `D_task` and pass rate at the official timeout. [S6, S17, S35]
6. **Run repeated paired trials across time.** Minimum 5 independent trials per (task, arm, model); preferred 10. Run over at least 3 independent days or time windows, randomized order and balanced across arms, because the cited infrastructure analysis notes time-of-day anecdotal variability. For batch claims use a fixed concurrency/offered load and at least 30 randomized batch replicates per arm; report p95 and makespan under matched load.
7. **Pre-declare retry, fallback, and speculation behavior.** State maximum attempts, retryable categories (infrastructure error vs verifier failure), fallback chain/models, backoff, whether prior artifacts are retained, and speculative fan-out/token budget. Every attempt and branch is inside the task deadline and is counted in T and token/cost telemetry. Infrastructure-error retries must be distinguished from quality-failure retries; report raw and post-infrastructure-retry results side by side. Speculation is permitted only if the final accepted artifact passes the same official verifier and all branches are logged. The SWE-bench best@k rule is the accountability precedent. [S15, S30]
8. **Instrument end-to-end time.** Use monotonic timestamps for dispatch, queue entry/exit, each routing decision, each model call, each tool call, each retry/fallback/speculation branch, verification, and final acceptance. Store raw per-trial records. Report queue wait, service time, orchestration overhead, and total T separately. Do not use TTFT, single-call latency, or tokens as a proxy for delivery time.
9. **Verify and audit quality.** Run the official verifier in a separate verifier container with sanitized artifacts; never let the harness's own judge be sole ground truth. Require full trajectories for 100% of passing trials. Independently regrade a random 10% sample (or all trials if feasible); require at least 98% exact agreement with the primary verification. Run reward-hacking/cheating checks. Report infrastructure errors separately from model/task failures; keep an intention-to-treat analysis over all scheduled trials. [S5, S7, S15]
10. **Analyze paired, task-clustered data.** Resample tasks (not individual trials) in a paired bootstrap so within-task correlation is respected. Report paired differences and 95% CIs for quality, p50/p95/p99 delivery time, deadline attainment, and makespan. Pre-specify one primary anchor model/task set; correct for multiple comparisons if stratifying. Report first-pass and final quality, retry/escalation rates, and rejected/dropped trials.
11. **Decide and publish.** Apply the gates in B5 in order. A result with more than 5% infrastructure errors is invalid; 2–5% requires explicit sensitivity analysis and no acceptance claim. Publish all arms, including negative results and deviations, with raw data, configs, deadlines, analysis code, and trace/regrade coverage.

### B3. Metrics and reporting

| Metric | Definition | Role | Proposed threshold / handling |
|---|---|---|---|
| Paired quality pass rate | Official verifier pass over all scheduled trials; reported per task family and both first-pass and final | Gate | Point estimate >= baseline; 95% CI lower bound >= -2.0 pp; no family point drop > 3.0 pp; B4 power required |
| Deadline attainment | Fraction of all scheduled trials that pass and finish within `D_task` | Guardrail / acceptance | Not worse than baseline (paired CI lower >= -1.0 pp); target SLO >= 90% for excellent tier; rejected/dropped tasks count as failures |
| Delivery time p50 / p95 / p99 | End-to-end T among passing trials; also report right-censored all-trial analysis | Primary speed | p95 ratio <= 0.90 with 95% CI upper bound < 1.0; p50 ratio <= 1.0; p99 only with adequate tail sample |
| Batch makespan | Wall-clock from batch start to last task done, at fixed concurrency/load and task set | Primary for batch claims | Ratio <= 0.90 with 95% CI upper bound < 1.0; matched offered load and resources |
| Queue wait / offered load | p50/p95 queue wait, worker utilization, offered tasks/min | Diagnostic | Matched across arms; reported alongside T |
| Retry / fallback / speculation | Attempts per trial, retry rate, escalation rate, rejected/failed branches, wasted time/tokens | Diagnostic and guardrail | All attempts counted; no hidden retries; flag increases > 10 pp or > 10% of p95 and investigate |
| Orchestration overhead | Coordinator time / T, absolute seconds | Diagnostic; excellent-tier guardrail | Report always; excellent tier target <= 10% of p95 and no more than baseline + 5 pp |
| Infrastructure errors / timeouts | Fraction of scheduled trials with pre-declared infrastructure failure or timeout | Validity gate | <= 2% per arm; > 5% makes study invalid |
| Trace coverage | Passing trials with complete trajectories and all rollouts/selection policy | Validity gate | 100% passing trials |
| Independent regrade agreement | Exact agreement between primary and independent verifier on a random 10% sample (or all) | Validity gate | >= 98% |
| Cost / tokens | Total and per-passing-task token use and cost at a fixed price table | Telemetry + budget gate | Within pre-registered cap; not a quality/time ranking metric |

Reporting package: per-arm/per-model results; benchmark version and dates; task IDs; model snapshots; harness commits; container digests and resource allocation/kill thresholds; timeout and D_task derivation; concurrency/offered load; retry/fallback/speculation policy; full config and analysis code; per-trial raw data; failure-taxonomy summary; trajectories and independent regrade report; 95% CIs and paired differences. Publish pre-registration and any deviations. Do not report only the best run.

### B4. Sample size, replication, and confidence intervals

- **Default:** full official task suite, at least 80 tasks if using a subset, at least 5 trials per task/model (aligned with the Terminal-Bench 5/5 saturation precedent), and preferably 10; at least two model classes; at least 3 independent days/time windows. Example scale: 80 tasks x 10 trials x 2 models = 1,600 trials per arm, before counting constituent arms. [S4]
- **Power:** run a pre-registered simulation/pilot. Target a 95% CI half-width of at most 1.5 pp for the paired quality difference and at most 10% relative for the paired p95 delivery-time difference. If not achieved, add tasks, trials, or model repetitions; do not claim a win on an underpowered result.
- **Tail sampling:** p95 is the primary tail metric; plan for at least 20 observations in the tail. With 800 trials, about 40 observations lie above p95. Do not gate on p99 unless there are at least 2,000 trials; report p99 as exploratory otherwise. The Anthropic analysis notes naive binomial CIs already span 1–2 pp; task-clustered paired CIs are required. [S17]
- **Batch mode:** at least 30 randomized batch replicates per arm at a fixed offered load; report batch-level CIs as well as task-level p95. Batch makespan can be dominated by the slowest task, so do not infer it from single-task p95 alone.
- **Multiple comparisons:** pre-specify a primary anchor model/task family and one primary speed endpoint. Correct or clearly label secondary/exploratory comparisons. Never select the best task family or model post hoc and present it as the primary result.

### B5. Acceptance criteria

**G0 — Validity, compliance, and cost gate (must pass before performance is considered):**
- Exact benchmark/task/verifier/harness/model versions pinned; all arms use the same task set, model pool, resources, timeout, concurrency/load, and verifier; the candidate cannot receive more time or compute than the baseline.
- No cheating or reward hacking; full trajectories required for 100% of passing trials; all internal rollouts/retries/fallbacks/speculation disclosed; independent regrade agreement >= 98%; infrastructure error rate <= 2% per arm (2–5% labelled inconclusive; > 5% invalid).
- Cost within the pre-registered cap and compliance obligations satisfied. Cost/compliance are binary gates, not points in the score.

**G1 — Quality gate (must pass regardless of speed):**
- Primary paired quality = official-verifier pass rate over all scheduled trials, with all arm-internal attempts counted. Observed point estimate for the candidate is at least the baseline, the paired 95% CI lower bound is at least -2.0 pp, and no pre-registered task family has a point drop greater than 3.0 pp.
- The -2.0 pp margin is a statistical non-inferiority allowance, not permission to trade quality. If the observed point estimate is below baseline, label the result 'non-inferior but not better' and do not claim a quality improvement. If the CI is not adequately powered, no acceptance.
- Report first-pass quality and final quality separately; if the arm uses retries/fallback/speculation, the quality gate is on the final delivered artifact but all attempt counts and selection behaviour are disclosed. [S15]

**G2 — Delivery-time gate (conditional on G0 and G1):**
- Single-task/latency claim: candidate/baseline p95 delivery-time ratio <= 0.90 (at least 10% faster) with 95% CI upper bound < 1.0; p50 ratio <= 1.0; deadline attainment not worse than baseline (paired CI lower bound >= -1.0 pp) and target SLO >= 90%.
- Batch/scheduler claim: candidate/baseline makespan ratio <= 0.90 with 95% CI upper bound < 1.0, at matched load and resources; p95 completion time and deadline attainment reported with the same guardrails. A batch claim without a matched-load makespan measurement is not accepted.
- Report p99 and worst-case with appropriate confidence intervals; if the sample is inadequate, label them exploratory rather than gating.

**G3 — Generality and robustness (required for 'excellent'; reported for all):**
- Quality non-inferiority must also hold in direction on at least two model classes and two task families for an excellent designation; speed gains should be consistent across them. A single-model/single-family win may be reported but not called excellent.
- No unlogged retries, fallback, or speculative branches; retry and escalation rates reported. Orchestration overhead reported; excellent tier target <= 10% of p95 and no more than baseline + 5 pp.
- Zero reward-hacking findings in audited passing trials; failure taxonomy and rejected/dropped task counts reported. Any admission-control rejection counts against quality and deadline attainment. [S19, S35]

**Proposed 'excellent' tier:** passes G0–G3, p95 ratio <= 0.75 (at least 25% faster), p50 ratio <= 0.80, deadline attainment >= 90% and at least +5 pp over baseline, p99 not worse than baseline, quality point estimate at least baseline with paired CI lower bound >= -1.5 pp, improvement direction replicated on two model classes and two task families, orchestration overhead <= 10% of p95, infrastructure error <= 2%, regrade agreement >= 98%, and cost within cap.

### B6. What NOT to count as a quality or speed win

- Token savings, lower dollar cost, or lower cost per resolved task as a primary quality/speed outcome. Cost and tokens are telemetry and budget gates.
- Model-only latency, TTFT, TPOT, or single-call throughput as a substitute for end-to-end time-to-quality-pass.
- Best-of-k, pass@k, ensembling, routing, or retry gains that do not count all attempts, branches, and selection mechanisms; hidden retries or silent fallback to another model/harness.
- Timeout or resource-budget extensions; changing timeouts, CPU/RAM/GPU, network policy, or concurrency for one arm; results from mismatched days/infrastructure presented as a harness effect.
- Excluding failures, timeouts, rejections, or dropped tasks; censoring at a deadline without reporting; choosing only solved tasks; reusing a retired or changed benchmark version.
- Human intervention, benchmark-specific hints, test/solution access, internet solution retrieval, reward hacking, or modifying benchmark files/tests/timeouts. [S7, S15]
- A single winning run or an unpaired model/leaderboard comparison. Paired same-task/model arms with documented config are required.
- Cost or compliance traded into a composite score. They are gates; quality is the first lexicographic objective, delivery time the second.

### B7. Design principles for an excellent harness-of-harnesses

1. **Quality contract first.** Use the official verifier and a non-inferiority gate; never accept a speed win that fails quality, and never let the harness self-grade. [S13–S15]
2. **Measure time-to-quality, not model speed.** End-to-end T includes queue, routing, retries, fallback, speculation, handoff, and verification. Report p50/p95, deadline attainment, and batch makespan. [S32–S35]
3. **Make the budget envelope deterministic.** One task deadline, one resource envelope, one hard timeout; all internal attempts consume the same budget; no per-attempt deadline resets. [S6, S7, S17]
4. **Pair and pin everything that can confound.** Same tasks, models, resources, timeouts, concurrency, network, and verifier; version-pin the benchmark and harness; document environment enforcement; run across multiple days. [S17]
5. **Make orchestration auditable.** Log every routing decision, handoff, retry, fallback, speculative branch, and selection; require trajectories and independent regrade. Accept the SWE-bench best@k and Terminal-Bench pass-audit controls as defaults. [S7, S15]
6. **Adaptive routing is an optimization, not a quality guarantee.** Routing/cascades/ensembles can reduce cost or improve some quality metrics, but agentic routing evidence is early and speculative agents report accuracy loss. Use only if the final artifact is quality-gated. [S22–S30]
7. **Respect the multi-agent failure surface.** MAST's 14 failure modes and Agentless's simple-scaffold result argue for ablations, failure taxonomy, and overhead budgets rather than assuming more agents or more hierarchy is better. [S14, S19]
8. **Adopt benchmark hygiene.** Semantic versioning, regrading cached artifacts when verifiers change, task-level changelogs, and reward-hacking audits are part of an excellent harness ecosystem, not optional maintenance. Terminal-Bench 4.1 and SWE-bench's regrade/trace policies are concrete precedents. [S5, S7, S15]
9. **Keep cost and compliance as gates.** Budget caps and compliance are binary; tokens/cost are telemetry. An excellent harness is not the cheapest or most compliant; it is the fastest among those that first guarantee quality.

## Limitations and unverified items

- **SWE-bench live leaderboard not retrieved.** swebench.com and the GitHub raw/API routes for the SWE-bench repositories timed out or were rate-limited at access time. The SWE-bench experiments README was verified via jsDelivr; current per-scaffold leaderboard values were not verified. [S15]
- **'AgentTeams' not verified.** No exact primary benchmark paper with that name was found by arXiv title search or OpenAlex; result counts did not establish such a benchmark. Use MultiAgentBench/AgentBench/MetaGPT/MAST instead. [S41]
- **Terminal-Bench leaderboard row values.** The page is client-loaded; only column structure and footer/95% CI text were verified. The same-model harness deltas in A1 come from the Terminal-Bench 2.1 announcement table, not from extracted live rows. [S2, S3]
- **Project-reported results.** Terminal-Bench blog posts and Harbor-Index numbers are self-reported by the benchmark team and were not independently replicated. [S3–S10]
- **Preprints.** Budget-Aware Agentic Routing, Harness-Native Agentic Routing, and Speculative Interaction Agents are 2026 arXiv preprints; only abstracts were verified, and no independent replication or full experimental details were checked. [S28–S30]
- **Tail at Scale.** Metadata was verified via OpenAlex; the CACM full text is paywalled. No exact numeric claims from it are used. [S31]
- **Sample-size, margin, and 'excellent' thresholds in Part B are proposals**, not validated constants. They need calibration against pilot variance and application SLAs. The 2.0 pp quality margin and 10%/25% speed thresholds are conservative starting points; the -1.5 pp excellent-tier margin is intentionally stricter and may require more trials.
- **Model labels vs model versions.** Terminal-Bench announcement names (GPT-5.4, Opus 4.6, etc.) and model snapshots behind them were not independently verified; provider aliases may drift. The protocol requires pinning actual model snapshot IDs.
- **SWE-bench original scores are historical** (2023) and not current; they are used as setup evidence only. [S12]

## Sources (accessed 2026-12-18 unless otherwise stated)

- [S1] Terminal-Bench 2.0 paper, arXiv:2601.11868, submitted 2026-01-17. https://arxiv.org/abs/2601.11868
- [S2] Terminal-Bench leaderboard (current page shows Terminal-Bench 4.1, columns and 95% CI footer). https://www.tbench.ai/leaderboard
- [S3] Terminal-Bench 2.1 announcement, 2026-05-06. https://www.tbench.ai/news/terminal-bench-2-1
- [S4] Terminal-Bench 4.0 announcement, 2026-08-28. https://www.tbench.ai/news/terminal-bench-4-0
- [S5] Terminal-Bench 4.1 announcement, 2026-11-09. https://www.tbench.ai/news/terminal-bench-4-1
- [S6] Terminal-Bench: Leaderboard Integrity and Timeouts, 2025-09-09. https://www.tbench.ai/news/leaderboard-integrity-and-timeouts
- [S7] Terminal-Bench: Leaderboard Integrity Update, 2026-04-19. https://www.tbench.ai/news/leaderboard-integrity-update
- [S8] Terminal-Bench 2.0 and Harbor, 2025-11-07. https://www.tbench.ai/news/announcement-2-0
- [S9] Harbor-Index, 2026-06-29. https://www.tbench.ai/news/harbor-index
- [S10] Terminal-Bench 3.0, 2026-07-30. https://www.tbench.ai/news/terminal-bench-3-0
- [S12] SWE-bench paper, arXiv:2310.06770v3. https://arxiv.org/abs/2310.06770
- [S13] SWE-agent, arXiv:2405.15793v3. https://arxiv.org/abs/2405.15793
- [S14] Agentless, arXiv:2407.01489v2. https://arxiv.org/abs/2407.01489
- [S15] SWE-bench experiments repository and README (verified via jsDelivr mirror of the official repo). https://github.com/SWE-bench/experiments ; mirror: https://cdn.jsdelivr.net/gh/SWE-bench/experiments@main/README.md
- [S16] Does SWE-Bench-Verified Test Agent Ability or Model Memory?, arXiv:2512.10218v2. https://arxiv.org/abs/2512.10218
- [S17] Anthropic, Quantifying infrastructure noise in agentic coding evals, 2026-02-05. https://www.anthropic.com/engineering/infrastructure-noise
- [S18] MultiAgentBench, arXiv:2503.01935v2. https://arxiv.org/abs/2503.01935
- [S19] Why Do Multi-Agent LLM Systems Fail? (MAST), arXiv:2503.13657v3. https://arxiv.org/abs/2503.13657
- [S20] MetaGPT, arXiv:2308.00352. https://arxiv.org/abs/2308.00352
- [S21] AgentBench, arXiv:2308.03688. https://arxiv.org/abs/2308.03688
- [S22] RouteLLM, arXiv:2406.18665v4. https://arxiv.org/abs/2406.18665
- [S23] FrugalGPT, arXiv:2305.05176v1. https://arxiv.org/abs/2305.05176
- [S24] AutoMix, arXiv:2310.12963v5. https://arxiv.org/abs/2310.12963
- [S25] RouterBench, arXiv:2403.12031v2. https://arxiv.org/abs/2403.12031
- [S26] LLM-Blender, arXiv:2306.02561v3. https://arxiv.org/abs/2306.02561
- [S27] Mixture-of-Agents, arXiv:2406.04692v1. https://arxiv.org/abs/2406.04692
- [S28] Budget-Aware Agentic Routing, arXiv:2602.21227. https://arxiv.org/abs/2602.21227
- [S29] Agentic Routing: The Harness-Native Data Flywheel, arXiv:2607.11399. https://arxiv.org/abs/2607.11399
- [S30] Speculative Interaction Agents, arXiv:2605.13360. https://arxiv.org/abs/2605.13360
- [S31] The Tail at Scale, Dean and Barroso, CACM 2013, DOI 10.1145/2408776.2408794. https://doi.org/10.1145/2408776.2408794 (metadata verified via https://api.openalex.org/works/https://doi.org/10.1145/2408776.2408794; full text paywalled)
- [S32] DistServe, arXiv:2401.09670v3. https://arxiv.org/abs/2401.09670
- [S33] Llumnix, arXiv:2406.03243v1. https://arxiv.org/abs/2406.03243
- [S34] Sarathi-Serve, arXiv:2403.02310v3. https://arxiv.org/abs/2403.02310
- [S35] Scorpio, arXiv:2505.23022v2. https://arxiv.org/abs/2505.23022
- [S41] Negative/unverified search: arXiv title query 'AgentTeams' (no result) and OpenAlex search 'AgentTeams benchmark' (no exact benchmark). https://arxiv.org/ ; https://api.openalex.org/works?search=AgentTeams%20benchmark
