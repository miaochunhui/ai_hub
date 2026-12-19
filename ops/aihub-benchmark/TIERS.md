# AIHub benchmark tiers

Family: `aihub-bench`. Short canonical names (aliases L0–L3 accepted):

| Name | Level | Status | Dataset / protocol | Expected |
| --- | --- | --- | --- | --- |
| `smoke` | L0 | available | 8 base tasks (one per category), x1; 120s/episode, 600s cap | ~2–4 min single harness; plumbing/verifier smoke |
| `fast` | L1 | available | 64 distinct tasks (8 categories x 8), x1; 120s/episode, 1800s cap; current `aihub-fast-30min-v1` | <=30 min single harness; six-arm parallel ~12 min; regression/triage, not ranking |
| `hard` | L2 | available | 24 validated multi-file/multi-step tasks (8 categories ×3); k=2; 1800s/episode; 7200s cap; data root `/hf3fs-jd/data/tmp/aihub-benchmark-hard-v1/`; DSH deepseek-flash max k=2 baseline: 44/48 (91.67%), above 40–80% calibration target; retune harder | reference validation 24/24; baseline data in hard data root |
| `sota` | L3 | planned | public/SOTA-anchored 24+ hard tasks (e.g. Terminal-Bench-style), pinned versions/protocol, k>=2 | external anchor; not built |

Usage: `python3 ops/aihub-benchmark/run_benchmark.py --tier smoke`, `--tier fast`, `--list-tiers`; six-arm: `run_sixarm.py --tier smoke` etc. Data stays on 3FS; tier registry (`tiers.json`) and runner code are in GitLab.

Rules: planned tiers fail closed; `hard` and `sota` names are reserved so future datasets can be added without renaming. Do not treat `fast` (or six-arm on `fast`) as a discriminative harness ranking; use `hard`/`sota` once built and validated with uncertainty.

Validation: smoke tier ran with DSH on 2026-12-18 (`tier-smoke-20261218`): 8/8 passed, Q 5.0, makespan 149.469s (~2.49 min; p50 14.643s, p95 26.402s, 0 timeout/skip).

Hard tier validation: 24/24 reference solutions pass visible+hidden tests; fixtures fail as expected; protected paths unchanged; allowed scope only (validation-report.json in hard data root).

DSH hard baseline (2026-12-19, dsh-hard-baseline-k2-20261219-final): DSH 0.3.0-rc.4, modelhub/deepseek-flash effort max, 24 tasks x k=2 = 48 episodes, 8 parallel workers; 44/48 passed (91.67%), quality mean 4.7604, total wall 1182.022s, p50 141.519s, p95 370.928s, 0 timeouts; failures: cli-tool-hard-02 x2 (hidden tests failed, quality 4.25), cli-tool-hard-03 x2 (visible+hidden failed, quality 0.0). Observed pass rate is above the 40-80% target -> hard tier should be retuned harder; results are baseline measurement, not ranking.
