# Harness-of-harnesses MVP report — 2026-12-19

Implementation: ops/aihub-benchmark/harness_mesh_mvp.py

Concrete example: 3m tier 8 independent tasks (task1-bugfix-intervals, task2-feature-csvstats, task3-migration-config, dedupe-events, gradebook, json-to-env, lru-cache, log-summary). Model modelhub/deepseek-flash max; same independent verifier; 120s child timeout; baseline timeout 600s; subagents allowed in both modes (baseline prompt explicitly allowed up to 8; baseline log shows 8 subagent tool calls); k=1.

## Results

| Mode | Passed | Quality | Makespan | Setup | Dispatch | Verify |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DSH single session baseline (1 session + 8 subagents) | 8/8 | 5.0 | 247.920s | 8.982s | 236.494s | 2.412s |
| Master + 8 DSH child harness sessions | 8/8 | 5.0 | 88.146s | 9.142s | 76.589s | 2.416s |

- Makespan speedup: 2.81x (247.92s -> 88.146s); dispatch speedup: 3.09x (236.494s -> 76.589s); extra setup+verify overhead: +0.164s; child wall range 9.964-76.499s; no timeouts; all 8/8 pass Q5.0 in both modes.
- Baseline DSH log event types: 118 tool_call / 118 tool_result; subagent mentions 29, including 8 parallel subagent tool calls. Mesh master did no repo edits; it prepared isolated episodes, dispatched child sessions, and ran independent verification.

## Gaps found

- 8 tasks equals the single-session 8-subagent ceiling; >8 work packages (16-32) not yet tested.
- Single run k=1; only 3m small tasks; all tasks independent, no dependency DAG/merge conflicts/shared interfaces; deterministic explicit work plan, no LLM decomposer.
- Only DSH child adapter; no mixed heterogeneous harness routing (OpenWorker/Claude Code/Codex/OpenCode/OpenHands/Antigravity).
- Fixed thread-pool concurrency; no dynamic scheduling, priority, heartbeat, retries, budget/token accounting, provider quota admission, or evidence replay.
- Baseline and mesh use different orchestration strategies (one DSH session with internal subagents vs external master + external child sessions); this measures this architecture under the stated prompt, not identical internal tool traces.
- Production multi-level scheduler/online replanning/HA/TLS/auth and 10m/100m full end-to-end runs remain unimplemented/unmeasured.

Artifacts: runs/mesh-mvp-3m-20261219/ and runs/mesh-mvp-dsh-baseline-3m-20261219/ under /hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/; summaries in mesh-mvp-report-20261219.json. Public design page: https://docs.miaochunhui.cn/projects/opensource/aihub/technical/index.html
