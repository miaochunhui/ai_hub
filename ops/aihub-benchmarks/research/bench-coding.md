# Coding / Software-Engineering Agent Benchmarks for a Harness-of-Harnesses

- **Access date:** 2026-12-18 (all URLs below accessed then unless noted)
- **Scope:** SWE-bench (Original/Verified/Lite/Pro/Multimodal/Live/Multilingual + 2026 successors), Terminal-Bench (2.0/2.1/3.0/4.0/4.1 + Science 0.1), SWE-Lancer, Aider polyglot, SWE-bench harness/scaffold variants, and 2026 coding-agent measurement studies.
- **Method:** primary sources only — arXiv abstracts/papers, official blogs, official GitHub repos/raw docs, official leaderboards/docs. Reported numbers are copied from the cited source; unverified items are flagged.
- **No secrets; no modification of /home/mch/ai_hub or aihub-vendor.**

## 1. Benchmark table

| Benchmark | Owner / version (date) | Tasks (sample) | Task format | Scoring / quality gates | Reported SOTA (source, date) | Time / token / cost | Harness confounds & caveats |
|---|---|---|---|---|---|---|---|
| **SWE-bench (Original)** | Jimenez et al. (Princeton / Stanford) — arXiv 2310.06770 (submitted 2023-10-10; v3) | 2,294 tasks (12 repos) | Resolve real GitHub issues by generating a patch; 2,294 task instances from 12 popular Python repositories. | Hidden tests from the original PR (FAIL_TO_PASS and PASS_TO_PASS); resolution rate. Not a time-bounded metric. | Not re-verified in this session. Official 2026 submission boards are organized as Lite, Verified, Multimodal, Multilingual (SWE-bench/experiments README, accessed 2026-12-18); original test-split numbers are stale/not the active frontier board. | No standardized time/token/cost budget in the benchmark. Every reported score is a model+scaffold result. | Static since 2023 (contamination risk). Leaderboard requires reasoning traces since 2024-07-29; submissions must reflect all best@k rollouts and selection mechanism. Harness/scaffold is not controlled. |
| **SWE-bench Verified** | OpenAI (announced 2024-08-13); leaderboard run by SWE-bench team — 500 human-validated tasks; submission policy update 2025-11-18 | 500 tasks | 500-task subset of SWE-bench reviewed by human annotators for solvability; patch generation against hidden tests. | Hidden tests per instance; % resolved. Public leaderboard also shows a 'Bash Only' filter (mini-SWE-agent bash-only runs are now ordinary Verified submissions). | Verified: most top models score over 70% on SWE-bench Verified (Scale AI blog, 2025-09-19). 2026 analysis of top-30 Verified submissions: they resolve 31% of overspecified-test tasks vs 88% of other tasks (arXiv 2611.31839, 2026-11-24). Exact 2026 #1 score not verified in-session because swebench.com timed out. | Not standardized in benchmark. Cost varies strongly by harness for a fixed model (up to 2.1x in HarnessTax, arXiv 2612.05657, 2026-12-03). | Submission records are model+harness; an audit of 166 Verified runs found 8 of 13 single-model top-20 entries in a complete model-harness square, but none with four submissions within 30 days and matching harness versions (arXiv 2612.00693, 2026-12-01). 23% of Verified tasks flagged overspecified tests (arXiv 2611.31839). 22.4% of 49 audited Verified tasks accept a wrong-but-test-passing patch, 57.8% against a stronger attacker (arXiv 2606.16062, v4 2026-12-09). |
| **SWE-bench Lite** | SWE-bench team — Official cost-reduced split (used in 2026 HarnessTax study) | count flagged unverified in-session | Subset of SWE-bench issues (intended as cheaper evaluation); exact 2026 task count not re-verified in-session (commonly reported 300). | Same hidden-test resolution scoring as SWE-bench. | Not verified in-session. Used as one of four benchmarks in HarnessTax (2026-12-03). | Cheaper to run than full SWE-bench; no standardized budget. HarnessTax reports harness cost differences with little success-rate effect. | Same model+scaffold coupling; static task set. |
| **SWE-bench Pro** | Scale AI (Scale Research Team) — Blog 2025-09-19; arXiv 2509.16941 v1 2025-09-21, v2 2025-11-14 | 1,865 total (731 public / 858 held-out / 276 commercial) | 1,865 long-horizon tasks across 41 repos: 731 public, 858 held-out, 276 commercial. Public set from 11 repos, held-out 12, commercial 18. Tasks may take a professional hours to days; multi-file patches. | Hidden tests; tasks human-verified and augmented with context; held-out/commercial instances not public; commercial-set results released but not reproducible by outside parties. | GPT-5 23.3% and Claude Opus 4.1 23.1% overall; public set GPT-5 23.1%, Opus 4.1 22.7%; commercial subset GPT-5 14.9%, Opus 4.1 17.8%; GPT-4o 4.9%, Qwen-3 32B 3.4% (Scale AI blog, 2025-09-19). | Long-horizon tasks; no standardized time/token budget; hidden/commercial audit restricted. | Scores are model+scaffold; hidden splits make independent harness comparisons impossible; 35% of the 731 public tasks flagged overspecified (arXiv 2611.31839, 2026-11-24). A 2026 audit mentions 'SWE-bench Pro V2' (23 of 100 tasks one-shot hacked) but no primary V2 spec was fetched (arXiv 2606.16062, v4 2026-12-09) - V2 existence/format unverified. |
| **SWE-bench Multimodal** | Yang et al. (SWE-bench team) — arXiv 2410.03859 (2024-10-04) | 617 tasks (17 JS libraries) | 617 task instances from 17 JavaScript libraries; each task has at least one image in the problem statement or tests (visual/front-end domains). | Hidden tests; predictions can only be evaluated via sb-cli (experiments README, accessed 2026-12-18). | At release (2024): SWE-agent resolved 12% vs 6% for the next best system (paper abstract). No 2026 SOTA verified in-session. | No standardized time/token/cost budget; multimodal inputs increase token costs. | Cross-language and visual generalization; submissions still model+scaffold; leaderboard open to all submitters (academic-only policy does not apply to Multimodal per README). |
| **SWE-bench-Live (SWE-bench Goes Live!)** | Microsoft Research et al. — arXiv 2505.23419 (v1 2025-05-29, v2 2025-06-01) | 1,319 initial tasks / 93 repos; 413 issues in the 2026 MultiLang study | Live-updatable benchmark: initial release 1,319 tasks from real GitHub issues created since 2024 across 93 repositories; per-task Docker images; automated curation pipeline. | Hidden tests; updates over time to resist contamination. | Not verified in-session; paper reports a substantial gap vs static SWE-bench under controlled conditions. 2026 study used 413 'SWE-bench-Live MultiLang' issues across 4 compact MoE models and 5 harnesses, publishing 8,260 retained results and 8,256 trajectories (arXiv 2611.38385, 2026-11-28). | Docker environments; no standardized time/token/cost budget; recency/versioning must be pinned for comparability. | Live updates mean scores are not comparable across dates unless a snapshot is pinned. Model+harness exclusive successes: on 411 jointly eligible issues, Qwen solved 100 in the DeepSeek harness and 101 in SWE-agent with only 63 shared (arXiv 2611.38385). |
| **SWE-bench Multilingual** | SWE-bench team — Official leaderboard split (submission policy 2025-11-18) | not verified in-session | Multilingual issue-resolution split; evaluation directory exists in SWE-bench/experiments (per README). Exact task count and language list not verified in-session. | Hidden tests, as other SWE-bench splits. | Not verified in-session. | No standardized budget. | After 2025-11-18 only academic/research submissions with open-source methods and arXiv/technical reports are accepted for Verified and Multilingual. Model+harness coupling; static set. |
| **SWE-Lancer** | OpenAI — arXiv 2502.12115 (2025-02-17; v4 2025-05-29); blog 2025-02-18; dataset/results update 2025-07-28 | >1,400 tasks; Diamond split size not verified in-session | Over 1,400 freelance software engineering tasks from Upwork, valued at $1M total payouts; independent tasks ($50 bug fixes to $32,000 features) and managerial tasks (choose between implementation proposals). | Independent tasks graded with end-to-end tests triple-verified by experienced software engineers; managerial decisions graded against original hired managers' choices. Public split: SWE-Lancer Diamond. | Paper (2025-02) reports frontier models cannot solve the majority of tasks; no exact 2026 SOTA verified in-session. 2025-07-28 update removes the internet-connectivity requirement, eliminating a primary source of variability (OpenAI page). | Economic framing ($ payout) but no standardized time/token budget; the internet-access requirement affected reproducibility before the 2025-07 update. | Mix of independent/managerial tasks; hidden test details; scores are model+scaffold; benchmark value weights can dominate averages. |
| **Terminal-Bench (current 4.1)** | Stanford / Harbor / Laude Institute — Current leaderboard and docs: Terminal-Bench 4.1; blog versions 2.0, 2.1, 3.0, 4.0, 4.1; Science 0.1 | TB 2.0 = 89 tasks (verified); 4.1 task count not verified in-session | Real terminal/computer-use tasks executed in sandboxes; run via Harbor: harbor run -d terminal-bench/terminal-bench@4.1.0 -e modal -a claude-code -m anthropic/claude-sonnet-5 -k 5. Tasks require GPU access (docs). | Per-task verifier/tests; leaderboard shows resolution rate with 95% CI whiskers, plus cost and tokens columns. 5 attempts (-k 5) in the documented command. | Current leaderboard rows are client-rendered and could not be extracted by web_fetch; exact 4.1 top scores not verified in-session. Terminal-Bench 2.0 = 89 tasks (arXiv 2611.08417). | Leaderboard exposes cost and token columns by model+agent. Harbor commands use GPU sandboxes (Modal); fixed wall-clock and output-token budgets materially change rankings: extending the time limit closes a 20pp harness gap on GPT 5.4 and shrinks a 30pp gap on GPT 5.4 mini to 5pp (arXiv 2611.08417, 2026-11-05). | TB 2.1 repairs issues in ~30% of TB 2.0, raising accuracy >10pp and moving ranks up to 3 (Spearman 0.958) (arXiv 2611.08417). Retries/timeouts are part of the protocol; tbench.ai blog lists 'Leaderboard Integrity Update' and 'Leaderboard Integrity and Timeouts' posts. Harness cost differs up to 2.1x with no detectable success gap (Claude Fable 5, TB 4.0, Claude Code vs Pi; arXiv 2612.05657); Codex subagents 3.0x cost with no success improvement on TB 2.0. |
| **Terminal-Bench-Science 0.1** | Stanford / Harbor / Laude Institute (tbench.ai blog) — 0.1 (listed on tbench.ai/blog, accessed 2026-12-18); used in HarnessTax 2026-12-03 | 61 tasks (from audit paper) | Science-oriented terminal tasks with science graders (61 tasks per audit paper). | Per-task science graders/verifiers. | An agentic red team passes 0 of 61 Terminal-Bench-Science tasks; 'science graders mostly hold' (arXiv 2606.16062, v4 2026-12-09). No leaderboard SOTA verified. | Used in HarnessTax cost/success comparison (2026-12-03); no standardized budget. | Grader validity; harness cost differences; same model+harness coupling. |
| **Aider polyglot code-editing benchmark** | Aider-AI (aider) — Polyglot benchmark announced 2024-12-21; leaderboard live as of 2026-12-18 | 225 exercises / 6 languages | 225 challenging Exercism coding exercises across C++, Go, Java, JavaScript, Python, and Rust; model edits code via Aider. | Leaderboard columns: percent correct (pass_rate_2 = second attempt), total cost, command, percent cases well formed (edit-format conformance), edit format. Two attempts; well-formedness gate. | Leaderboard data YAML could not be fetched (raw GitHub timeout); exact 2026 numbers not verified in-session. | Per-run total cost (USD) is shown on the leaderboard; token counts not a primary column. No wall-clock delivery metric. | Harness is Aider's own edit-format protocol (diff/whole/udiff etc.), not a general agentic terminal harness; scores are model+edit-format+Aider version. Costs depend on provider pricing at run time. Only comparable within Aider's protocol. |
| **Long-Horizon-Terminal-Bench 2.0 (LHTB 2.0)** | Li et al. (academic/industry collaborators) — arXiv 2610.14146 (2026-10-09) | 77 tasks; 1,145 model-task runs; 15 models | 77 tasks across 13 domains and 8 task types; preserves 46 original LHTB tasks, corrects defects, extends 31 tasks; 3-hour horizon with verifier checkpoints every 30 minutes; dense progress ladders. | Dense reward ladders + binary verifier; reports mean dense reward and tasks with R >= 0.95. | GPT-6-astra: dense mean reward 0.69, 37 tasks at R>=0.95; GPT-5.6-sol: 0.67, 32 tasks; across 1,145 scored model-task runs from 15 frontier models. On 30 reconstruction tasks, binary verifier scores average 0.221 vs dense 0.653 (paper abstract, 2026-10-09). | 3-hour evaluation horizon; checkpoints every 30 min; process-aware partial credit. Token/cost budget not standardized in abstract. | Scores are model+harness; dense reward vs binary scoring yields very different conclusions; long-horizon runs make timeout/wall-clock budgeting central. |

### Source URLs
- **SWE-bench (Original)**: <https://arxiv.org/abs/2310.06770>, <https://github.com/SWE-bench/SWE-bench>
- **SWE-bench Verified**: <https://openai.com/index/introducing-swe-bench-verified/>, <https://github.com/SWE-bench/experiments>, <https://raw.githubusercontent.com/SWE-bench/experiments/main/README.md>
- **SWE-bench Lite**: <https://github.com/SWE-bench/experiments>, <https://arxiv.org/abs/2612.05657>
- **SWE-bench Pro**: <https://scale.com/blog/swe-bench-pro>, <https://arxiv.org/abs/2509.16941>
- **SWE-bench Multimodal**: <https://arxiv.org/abs/2410.03859>, <https://github.com/SWE-bench/experiments>
- **SWE-bench-Live (SWE-bench Goes Live!)**: <https://arxiv.org/abs/2505.23419>
- **SWE-bench Multilingual**: <https://raw.githubusercontent.com/SWE-bench/experiments/main/README.md>
- **SWE-Lancer**: <https://arxiv.org/abs/2502.12115>, <https://openai.com/index/swe-lancer/>
- **Terminal-Bench (current 4.1)**: <https://www.tbench.ai/leaderboard>, <https://www.tbench.ai/docs>, <https://www.tbench.ai/blog>, <https://github.com/laude-institute/terminal-bench>
- **Terminal-Bench-Science 0.1**: <https://www.tbench.ai/blog>, <https://arxiv.org/abs/2612.05657>, <https://arxiv.org/abs/2606.16062>
- **Aider polyglot code-editing benchmark**: <https://aider.chat/docs/leaderboards/>, <https://raw.githubusercontent.com/Aider-AI/aider/main/aider/website/docs/leaderboards/index.md>
- **Long-Horizon-Terminal-Bench 2.0 (LHTB 2.0)**: <https://arxiv.org/abs/2610.14146>

## 2. Harness / scaffold variants and what they imply

- **SWE-agent** (2024-05-06 (v3 2024-11-11), <https://arxiv.org/abs/2405.15793>): Agent-computer interface; SWE-bench pass@1 12.5%, HumanEvalFix 87.7% at release. Later harness variant used in 2026 studies.
- **mini-SWE-agent / bash-only** (accessed 2026-12-18, <https://raw.githubusercontent.com/SWE-bench/experiments/main/README.md>): SWE-bench experiments README: mini-SWE-agent 'bash-only' runs now regular Verified submissions; leaderboard's Bash Only view is a filter on Verified.
- **Claude Code, Codex, Pi** (2026-12-03, <https://arxiv.org/abs/2612.05657>): Three production harnesses compared across 8 models on 4 benchmarks; large cost differences, small success differences; Pi has 4 tools and is on cost-success Pareto frontier.
- **Codex CLI, OpenCode, mini-SWE-agent, SWE-agent, DeepSeek harness** (2026-11-28, <https://arxiv.org/abs/2611.38385>): 5 harnesses x 4 models on 413 SWE-bench-Live MultiLang issues; exclusive successes by model and harness.
- **Terminus-2** (2026-12-04, <https://arxiv.org/abs/2612.06816>): Agent harness used in step-limit evaluation; completion-only understates every model at 10 steps by 16-52 points.
- **Harbor** (accessed 2026-12-18, <https://www.tbench.ai/docs>): Execution framework for Terminal-Bench (terminal-bench/terminal-bench@4.1.0), GPU sandboxes via Modal, -k 5 attempts.
- **Aider edit-format protocol** (accessed 2026-12-18, <https://raw.githubusercontent.com/Aider-AI/aider/main/aider/website/docs/leaderboards/index.md>): Aider polyglot leaderboard is tied to Aider edit formats (2 attempts, well-formedness, cost); not comparable to terminal/agent harnesses.

## 3. 2026 measurement / audit evidence (most relevant to a harness-of-harnesses)

### Can Coding-Agent Leaderboards Tell Whether a Harness Advantage Is Model-Specific? An Audit of Terminal-Bench and SWE-bench (arXiv 2612.00693, 2026-12-01)
<https://arxiv.org/abs/2612.00693>
- Top-20 public leaderboard records cannot certify a model x harness difference-in-differences for any entry.
- TB 2.0: 9 of 17 single-model top-20 entries lie in a complete square; Verified: 8 of 13.
- No square has all four submissions within 30 days and matching harness versions.
- Reusing submitted scores, 5 more model-harness runs on TB (6 stricter) and 3 on Verified give every single-model top-20 entry a square; a clean comparison needs at least 28 (TB) and 20 (Verified) runs.
- Reports designs and task-paired uncertainty.

### HarnessTax: How Much Does the Harness Matter for Coding Agents? (arXiv 2612.05657, 2026-12-03)
<https://arxiv.org/abs/2612.05657>
- 8 models x 3 production harnesses (Claude Code, Codex, Pi) on SWE-bench Lite, TB 2.0, TB 4.0, TB-Science 0.1.
- For a fixed model, harness has little effect on success rate but large effect on cost (harness tax).
- Claude Fable 5 on TB 4.0: Claude Code costs 2.1x Pi with no statistically detectable success gap.
- Pi (4 tools) is on the cost-success Pareto frontier on every benchmark.
- Enabling subagents in Codex increases cost 3.0x on TB 2.0 without improving success.
- Much extra cost comes from system prompt, tool definitions, and context re-sent every call, including unused tool definitions.

### Model or Scaffold? Decomposing the Ability of AI Coding Agents with Explanatory Item Response Theory (arXiv 2611.41619, 2026-11-30)
<https://arxiv.org/abs/2611.41619>
- 166 runs of SWE-bench Verified and 143 runs of TB 2.0 analyzed.
- On all SWE-bench runs, model and scaffold are largely confounded (most models appear in one scaffold).
- Where models and scaffolds cross: model 81-91% of ability variance, scaffold 5-14%, model-scaffold pair 4-5%.
- Held-out run predicted from model+scaffold within 4-7 percentage points.
- Adaptive testing recovers full-benchmark ability from 25 tasks with correlation .98.

### Same Runs, Different Winner: Step-Limit Leaderboards Can Pick the Wrong Coding Agent (arXiv 2612.06816, 2026-12-04)
<https://arxiv.org/abs/2612.06816>
- Completion-only scoring counts a task solved only if the agent submitted a passing answer within the step limit; stopped-state scoring grades code left behind at the limit.
- Pre-registered test: GPT-5.4-mini vs MiniMax-M3 at a real 30-step limit on 150 held-out SWE-bench Verified tasks under two harnesses; completion-only puts GPT-5.4-mini ahead by 22 and 32 points, stopped-state puts MiniMax-M3 ahead by 13 and 20; all four 95% CIs exclude zero.
- Post hoc, flip remains after dropping 93 tasks where MiniMax-M3 read outside copies of the code.
- In long runs of five models, completion-only understates every model at 10 steps by 16-52 points on terminus-2; the step limit itself reorders pairs.
- CURVE snapshots the repo after every step or replays logs; matched real 30-step runs in 3 of 4 cells for an extra third of agent container time.

### Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks (arXiv 2611.08417, 2026-11-05)
<https://arxiv.org/abs/2611.08417>
- TB 2.0 = 89 tasks.
- Audit finds issues in roughly 30% of the benchmark; repairs released as Terminal-Bench 2.1.
- Repairs raise accuracy >10pp and move leaderboard positions up to 3 ranks (Spearman rho = 0.958).
- Fixed wall-clock and output-token budgets materially change conclusions; extending time limit closes a 20pp harness gap on GPT 5.4 and shrinks a 30pp gap on GPT 5.4 mini to 5pp.
- Introduces 'benchmark maintenance debt' and a continuous-validation workflow.

### Spec-Test Coverage Gap: Detecting Overspecified Tests in SWE-Bench-Style Benchmarks (arXiv 2611.31839, 2026-11-24)
<https://arxiv.org/abs/2611.31839>
- Validated LLM judges on 206 human-labeled tasks: correctly flag 89% of overspecified, false-flag 4% of fine.
- Flags 23% of all 500 Verified and 35% of the 731 public SWE-bench Pro tasks.
- Top-30 Verified submissions resolve only 31% of flagged tasks vs 88% of other tasks on average.
- Relaxing tests lets 61% of 2,186 failed patches on flagged tasks pass; would add 33-60 tasks to each top-30 submission, raising resolve rates by up to 12pp.

### What Compact MoE Models Reveal About Coding Harnesses (arXiv 2611.38385, 2026-11-28)
<https://arxiv.org/abs/2611.38385>
- 4 compact MoE models x 5 harnesses (Codex CLI, OpenCode, mini-SWE-agent, SWE-agent, DeepSeek harness) on 413 SWE-bench-Live MultiLang issues.
- Every model and every harness contributes exclusive successes.
- On 411 jointly eligible issues, Qwen solves 100 in the DeepSeek harness and 101 in SWE-agent, with 63 shared successes.
- On 59 of 75 issues with different outcomes, both traces record an edit attempt.
- 8,260 retained results and 8,256 captured trajectories published.

### Auditing Reward Hackability in Code RL Training Environments (arXiv 2606.16062, v1 2026-06-14, v4 2026-12-09)
<https://arxiv.org/abs/2606.16062>
- 22.4% of 49 SWE-bench Verified tasks accept a Docker-verified patch behaving differently from gold; 57.8% against a stronger attacker.
- Gold-patch check necessary: attacker not shown gold returns it for 31% of passing 'exploits'.
- Across 134 public Verified submissions, models pass hackable tasks 28.6pp more often than same-difficulty tasks; hackable tasks still exceed matched passable ones (p=0.014).
- One-shot attacks hack 23 of 100 SWE-bench Pro V2 and 9 of 112 DeepSWE tasks; 12 of 1,344 passing DeepSWE leaderboard patches are model-judged wrong.
- Agentic red team passes 0 of 61 Terminal-Bench-Science tasks; science graders mostly hold.

## 4. Implications for shortest delivery time under guaranteed quality

- Current leaderboards are model+harness bundles and typically report final resolve rate, not time-to-quality. A harness-of-harnesses must define its own stopping rule and quality gate: e.g., wall-clock/container time until a patch passes held-out tests plus anti-hack checks.
- Completion-only scoring at a step/time cap can reverse the winner even with pre-registered tests; grade the repository state at the cap (stopped-state) and replay a long run to obtain time-to-quality curves (CURVE-style).
- Harness choice mostly moves cost, not success, for a fixed model; shortest delivery must therefore be evaluated as cost/tokens per quality-gated success, with budgets fixed a priori. Wall-clock extensions can close or shrink harness gaps by 20-25pp.
- Model-scaffold confounding is severe on SWE-bench; only crossed designs can attribute a speed/quality advantage. Plan complete model x harness squares with matched versions and dates; budget for >=20-28 runs for a clean comparison.
- Benchmark validity is not guaranteed: ~30% of TB 2.0 needed repair, 23% Verified / 35% Pro public tasks are overspecified, and hackable tasks inflate pass rates. Any 'guaranteed quality' claim needs executable validity checks, not just passing tests.
- Long-horizon and dense-process benchmarks (LHTB 2.0, 3-hour horizon with 30-min checkpoints; TB 4.1) are better aligned with sustained delivery-time measurement than static one-shot resolve rates, but they are newer and have fewer independent replications.

## 5. Concrete measurement recommendations

1. **Make executable quality gates the contract, not visible tests.** Score only with held-out tests plus anti-hack checks (gold-patch equivalence/counterexample checks, exploit red-team tasks) and report both raw and validity-adjusted scores. Evidence: 22.4% of 49 Verified tasks accept wrong patches; 23% Verified / 35% Pro public tasks overspecified; overspecified-test relaxation changes resolve rates by up to 12pp.
2. **Measure delivery time at fixed quality, with stopped-state scoring.** Define time-to-quality curves (wall-clock/container time to first patch that passes the held-out gate at threshold) and grade the repository state at every budget cap, not just submitted answers. Evidence: completion-only vs stopped-state scoring flips the winner at 30 steps (GPT-5.4-mini vs MiniMax-M3), and completion-only understates models by 16-52pp at 10 steps; CURVE replay adds ~1/3 container time.
3. **Run a full model x harness factorial with version and date matching.** For each model-harness pair, collect complete squares; do not compare entries whose harness versions or dates differ. Evidence: no top-20 public entry has a complete square with four submissions within 30 days and matching harness versions; a clean comparison needs at least 28 runs on Terminal-Bench and 20 on SWE-bench Verified.
4. **Report cost and tokens separately from success, and treat resource budget as part of the spec.** Fix wall-clock, output-token and dollar budgets in advance; publish sensitivity curves; report cost/tokens per resolved task and harness tax. Evidence: Claude Code costs 2.1x Pi on TB 4.0 with no detectable success gap; Codex subagents 3.0x cost with no gain on TB 2.0; extending TB time limits changes harness gaps by 20-25pp.
5. **Decompose model vs scaffold variance before claiming harness gains.** Cross models and scaffolds where possible, report variance components and pair effects, and avoid attributing a leaderboard delta to model or harness alone. Evidence: on SWE-bench model and scaffold are largely confounded; where crossed, model 81-91%, scaffold 5-14%, pair 4-5% of ability variance; adaptive testing from 25 tasks reaches correlation .98.
6. **Use paired, task-level uncertainty and pre-register the comparison.** Bootstrap over tasks and report paired differences with 95% CIs; pre-register stopping rules, step limits, retries and metrics (as in the step-limit study). Leaderboard point ranks with 95% CI whiskers still hide per-task variance. Evidence: 2612.06816 and 2612.00693 both emphasize task-paired uncertainty.
7. **Disclose retries and selection (best@k) explicitly.** Report k, selection oracle, and all rollouts; for harness-of-harnesses include orchestration overhead and repeated-context costs. Evidence: Terminal-Bench docs run with -k 5; SWE-bench requires reasoning traces covering all rollouts and selection mechanism for best@k systems; SWE-bench policy limits submissions to academic/open-research teams after 2025-11-18.
8. **Pin benchmark and harness versions; audit benchmark maintenance.** Record dataset snapshot/version (e.g., terminal-bench@4.1.0, TB 2.1, SWE-bench split), harness commit, environment and model snapshot; re-validate gold patches and tests, and report both pre- and post-repair scores. Evidence: TB 2.1 repairs ~30% of TB 2.0, changes accuracy >10pp and ranks up to 3; SWE-bench Live drifts by design; live leaderboards keep receiving entries.
9. **Prefer contamination-resistant and diverse splits, but verify reproducibility.** Use held-out/private or live/recency-filtered sets (SWE-bench Pro held-out/commercial, SWE-bench-Live, SWE-bench-Live MultiLang, SWE-bench Multimodal/Multilingual) and require public artifacts for re-grading. Evidence: SWE-bench Pro uses GPL/private repos to resist contamination but hides 858+276 tasks; SWE-bench-Live includes issues since 2024; SWE-bench experiments re-grades from recorded test output without Docker.
10. **Report economic and long-horizon process metrics, not just resolve rate.** For a harness-of-harnesses, report $/resolved task (e.g., SWE-Lancer payout framing), dense progress over long horizons (LHTB 2.0 checkpoints), and per-task distributions. Evidence: SWE-Lancer maps performance to $1M payouts with triple-verified tests; LHTB 2.0 dense mean reward 0.69 vs binary 0.221 on reconstruction tasks; HarnessTax shows cost can dominate even when success is flat.

## 6. Verified source list (access date 2026-12-18)

- [S1] SWE-bench: Can Language Models Resolve Real-World GitHub Issues? — <https://arxiv.org/abs/2310.06770> (paper)
- [S2] Introducing SWE-bench Verified — <https://openai.com/index/introducing-swe-bench-verified/> (official_blog)
- [S3] SWE-Lancer: Can Frontier LLMs Earn $1 Million from Real-World Freelance Software Engineering? — <https://arxiv.org/abs/2502.12115> (paper)
- [S4] SWE-Lancer benchmark (OpenAI page) — <https://openai.com/index/swe-lancer/> (official_page)
- [S5] SWE-bench Multimodal: Do AI Systems Generalize to Visual Software Domains? — <https://arxiv.org/abs/2410.03859> (paper)
- [S6] SWE-bench Goes Live! (SWE-bench-Live) — <https://arxiv.org/abs/2505.23419> (paper)
- [S7] SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks? — <https://arxiv.org/abs/2509.16941> (paper)
- [S8] SWE-Bench Pro: Raising the Bar for Agentic Coding — <https://scale.com/blog/swe-bench-pro> (official_blog)
- [S9] SWE-bench Experiments README (leaderboard policy, submission format, verification) — <https://raw.githubusercontent.com/SWE-bench/experiments/main/README.md> (official_repo)
- [S10] Terminal-Bench leaderboard (current Terminal-Bench 4.1) — <https://www.tbench.ai/leaderboard> (official_leaderboard)
- [S11] Terminal-Bench docs (run with Harbor, -k 5, GPU sandbox) — <https://www.tbench.ai/docs> (official_docs)
- [S12] Terminal-Bench blog index (versions 2.0, 2.1, 3.0, 4.0, 4.1, Science 0.1; integrity posts) — <https://www.tbench.ai/blog> (official_blog_index)
- [S13] Terminal-Bench GitHub repository — <https://github.com/laude-institute/terminal-bench> (official_repo)
- [S14] Aider LLM Leaderboards (polyglot benchmark source) — <https://raw.githubusercontent.com/Aider-AI/aider/main/aider/website/docs/leaderboards/index.md> (official_repo_docs)
- [S15] Aider LLM Leaderboards (site; timed out in-session) — <https://aider.chat/docs/leaderboards/> (official_site)
- [S16] SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering — <https://arxiv.org/abs/2405.15793> (paper)
- [S17] Can Coding-Agent Leaderboards Tell Whether a Harness Advantage Is Model-Specific? An Audit of Terminal-Bench and SWE-bench — <https://arxiv.org/abs/2612.00693> (paper)
- [S18] HarnessTax: How Much Does the Harness Matter for Coding Agents? — <https://arxiv.org/abs/2612.05657> (paper)
- [S19] Model or Scaffold? Decomposing the Ability of AI Coding Agents with Explanatory Item Response Theory — <https://arxiv.org/abs/2611.41619> (paper)
- [S20] Same Runs, Different Winner: Step-Limit Leaderboards Can Pick the Wrong Coding Agent — <https://arxiv.org/abs/2612.06816> (paper)
- [S21] Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks — <https://arxiv.org/abs/2611.08417> (paper)
- [S22] Spec-Test Coverage Gap: Detecting Overspecified Tests in SWE-Bench-Style Benchmarks — <https://arxiv.org/abs/2611.31839> (paper)
- [S23] What Compact MoE Models Reveal About Coding Harnesses — <https://arxiv.org/abs/2611.38385> (paper)
- [S24] Auditing Reward Hackability in Code RL Training Environments — <https://arxiv.org/abs/2606.16062> (paper)
- [S25] Long-Horizon-Terminal-Bench 2.0: Automating Diverse Task Construction and Measuring Sustained Agent Progress — <https://arxiv.org/abs/2610.14146> (paper)

## 7. Limitations, network failures, and unverified items

- swebench.com and aider.chat timed out from this environment (GitHub Pages connection timeout); exact 2026 top-1 leaderboard numbers were not read from the live sites.
- scale.com/leaderboard/swe_bench_pro_public redirects to labs.scale.com which returned Cloudflare 403; SWE-bench Pro numbers cited are from the accessible Scale AI blog and arXiv paper, not the live leaderboard.
- www.tbench.ai leaderboard rows are client-rendered; web_fetch returned only the shell and header ('Terminal-Bench 4.1', 95% CI whiskers, cost/token columns), not per-entry scores.
- GitHub API was rate-limited (403); SWE-bench/experiments submission directory could not be enumerated. Directory HTML loaded but names were not present in the static payload.
- Aider polyglot leaderboard YAML timed out; only the template/docs page was verified (225 tasks, 6 languages, pass_rate_2, cost, well-formedness columns).
- SWE-bench Lite task count (commonly 300), SWE-bench Multilingual size/languages, SWE-Lancer Diamond size, and Terminal-Bench 4.1 task count were not verified in-session and are marked unverified.
- Some 2026 studies report only aggregate/abstract results here (full HTML timed out for HarnessTax and SWE-Lancer paper); exact table values beyond the abstracts were not extracted.
- SWE-bench Pro V2 and 'DeepSWE' appear only as mentions in arXiv 2606.16062; no primary spec or leaderboard was fetched, so they are flagged unverified.

### Unverified / flagged items summary

- Exact 2026 top-1 scores on SWE-bench Verified, Terminal-Bench 4.1, and Aider polyglot leaderboards: **not verified** (site/JS/blockers above).
- SWE-bench Lite = 300 tasks, SWE-bench Multilingual size, SWE-Lancer Diamond size, Terminal-Bench 4.1 task count: **not verified in-session**.
- 'SWE-bench Pro V2' and 'DeepSWE': **only mentioned** in arXiv 2606.16062; no primary spec/leaderboard fetched.
- Reported SOTA numbers for SWE-bench Pro (GPT-5 23.3%, Opus 4.1 23.1%) are from Scale AI's 2025-09-19 blog, not the live 2026 leaderboard.
- Terminal-Bench leaderboard rows are client-rendered; the visible header confirms Terminal-Bench 4.1 and cost/token columns, but per-entry resolution rates were not extractable.

### Measurement takeaway in one line

Use a pinned, repaired benchmark version; enforce an executable held-out quality gate (plus anti-hack checks); run a crossed model x harness design with matched versions/dates; score stopped-state at pre-registered caps; and report cost/tokens alongside task-paired uncertainty for every quality-gated success.
