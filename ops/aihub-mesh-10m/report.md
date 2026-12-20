# Two-layer LLM mesh — standard 10m benchmark vs SOTA (2026-12-20)

## Protocol
- 10m tier: 24 fast tasks; per-episode timeout 120s; global wall cap 600s; 4 workers; model modelhub/deepseek-flash reasoning max; same independent verifier; k=3 independent runs.
- Task prompts preserved verbatim (including `Do not use subagents or workflows`) for both SOTA pi and two-layer mesh (mesh runs `--preserve-constraints`).
- SOTA scheme = current 10m mean rank #1 harness `pi`; re-run standalone with same protocol. Published seven-arm fair 10m k=3 (28 concurrency) retained as reference.

## Results
| Condition | Repeat makespans (s) | Mean makespan | Pass | Quality |
| --- | --- | ---: | ---: | ---: |
| SOTA pi (this run) | 56.6, 56.97, 52.41 | 55.32s | 72/72 | 5.00 |
| Two-layer LLM mesh | 169.36, 181.59, 174.6 | 175.19s | 72/72 | 5.00 |

- Mesh / pi mean makespan ratio: **3.17x** (mesh slower).
- Mesh overhead (mean): planner 6.12s, setup 26.92s, dispatch 142.05s, supervisor total 20.83s; attempts 24/24 each (no retries).
- Published fair 10m SOTA reference: pi 57.1s, opencode 64.5s, antigravity 67.1s, claude-code 70.1s, OpenWorker 95.9s, dsh 181.1s, codex 255.4s (7 arms concurrent, 28 concurrency; all 24/24 Q5 except codex two repeats 23/24).

## Conclusion
Two-layer LLM mesh completed the standard 10m benchmark (3x24 tasks, all pass Q5) but does **not** beat SOTA pi: ~3.17x slower on makespan with identical pass/quality. It is close to the published DSH arm (~181s) but under different concurrency protocol. The architecture is functionally validated on 10m; speed improvement requires faster child adapters (pi/OpenWorker), lower planner/setup/supervisor overhead, and deeper task decomposition/parallelism.
