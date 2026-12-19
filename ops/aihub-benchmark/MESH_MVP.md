# Harness-of-harnesses MVP report — 2026-12-19

Primary MVP code: ops/aihub-benchmark/harness_mesh_llm.py (LLM task decomposer + LLM supervisor + DSH child harness sessions + independent verifier).
Deterministic fixed-plan prototype: ops/aihub-benchmark/harness_mesh_mvp.py (ablation).

Concrete example: 3m tier 8 independent tasks (task1-bugfix-intervals, task2-feature-csvstats, task3-migration-config, dedupe-events, gradebook, json-to-env, lru-cache, log-summary). Model modelhub/deepseek-flash max; same independent verifier; 120s child timeout; baseline timeout 600s; subagents allowed in both modes (baseline prompt explicitly allowed up to 8; baseline log shows 8 subagent tool calls); k=1.

## Results

| Mode | Passed | Quality | Makespan | Setup | Planner | Dispatch | Supervisor |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DSH single session baseline (1 session + 8 subagents) | 8/8 | 5.0 | 247.920s | 8.982s | — | 236.494s | — |
| **Master LLM decomposer + LLM supervisor + 8 DSH child sessions** | **8/8** | **5.0** | **186.896s** | 8.698s | 9.479s | 168.682s | 7.072s (sum) |
| Fixed-plan ablation (no LLM planner/supervisor) | 8/8 | 5.0 | 88.146s | 9.142s | — | 76.589s | — |

- LLM MVP vs baseline: makespan 1.33x faster (247.92s -> 186.896s); dispatch 1.40x faster (236.494s -> 168.682s); pass/quality equal 8/8 Q5.0.
- LLM planner: 1 attempt succeeded in 9.479s, 5449 tokens (2141 prompt, 3308 completion), generated 8 work packages, one per task, no dependencies.
- LLM supervisor: reviewed all 8 packages; accepted 7 on first try; gradebook child timeout at 120.028s (verifier still reported pass Q5, but child did not exit cleanly) -> supervisor chose retry -> attempt 2 succeeded in 45.518s and accepted. supervisor total call wall 7.072s (calls concurrent with child sessions).
- LLM MVP vs fixed-plan ablation: +98.75s makespan difference, mainly gradebook 120s timeout + retry chain (~165.5s on that package) plus planner/supervisor overhead; fixed-plan version had gradebook 74.5s first-try pass.
- Baseline log event types: 118 tool_call / 118 tool_result; subagent mentions 29 including 8 parallel subagent tool calls; baseline used 8 subagents.

## Gaps found

- Supervisor is post-completion review; it cannot intervene before the 120s child timeout or dynamically shrink/cancel. Real-time heartbeat/mid-run review is required next.
- 8 tasks equals the single-session 8-subagent ceiling; >8 work packages (16-32) not tested.
- k=1, only 3m small tasks; all tasks independent (no real dependency DAG/merge conflicts/shared interfaces).
- Planner receives a master-provided workspace inventory/TASK.md (no autonomous tool-use exploration); plan has 8 independent one-task packages; no complex decomposition yet.
- Only DSH child adapter; no mixed heterogeneous harness routing (OpenWorker/Claude Code/Codex/OpenCode/OpenHands/Antigravity).
- Fixed thread-pool concurrency; no dynamic scheduling, priority, heartbeat, retries beyond supervisor-triggered second attempt, budget/token accounting beyond recorded planner usage, provider quota admission, or evidence replay.
- Baseline and mesh use different orchestration strategies (one DSH session with internal subagents vs external master + external child sessions); this measures this architecture under the stated prompt, not identical internal tool traces.
- Production multi-level scheduler/online replanning/HA/TLS/auth and 10m/100m full end-to-end runs remain unimplemented/unmeasured.

Artifacts: runs/mesh-llm-3m-20261219/, runs/mesh-mvp-3m-20261219/, runs/mesh-mvp-dsh-baseline-3m-20261219/ under /hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/; summaries in mesh-mvp-report-20261219.json. Public design page: https://docs.miaochunhui.cn/projects/opensource/aihub/technical/index.html
