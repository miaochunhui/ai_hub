# Six-arm cross-validation: AIHub 64-task run vs harness.html v032

Date: 2026-12-18.

## Verified datasets

- harness.html v032 raw stats: `/hf3fs-jd/data/tmp/harness-sixarm-k3-20261218/analysis/out/sixarm-k2-stats.json` (schema `harness-sixarm-k2-stats/1`, verdict PASS). 6 arms x 24 Terminal-Bench single tasks x k=2 = 288 jobs; Collab16 elastic multi-agent team protocol; 1800s job-wall reward/timeout policy; 32 concurrent jobs. Page v032 per-arm numbers match raw stats (pi 0.875/42/741.083s, opencode 0.625/30/1155.458s, claude-code 0.8125/39/869.417s, dsh 0.875/42/768.208s, codex 0.895833/43/839.458s, antigravity 1.0/48/644.854s).
- AIHub run `sixarm-parallel-20261218`: `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/runs/sixarm-parallel-20261218/{summary.json,results.jsonl}`; 6 arms x 64 synthetic tasks x 1 = 384 episodes; 4 workers/arm (up to 24 concurrent); single-shot headless CLI per episode; 120s episode timeout, 1800s global cap; independent verifier; pass strict = verifier pass + exit 0 + no timeout. Verified per-arm: pi 64/64, opencode 63/64, claude-code 63/64, dsh 63/64, codex 63/64, antigravity 64/64; total 380/384 (98.96%); total wall 733.559s; p50/p95 as published.

## Why the apparent ranking differs

1. Task set/difficulty ceiling: reference 24 hard multi-step Terminal-Bench tasks (244/288 effective full, 44 timeouts/missing); AIHub 64 small synthetic tasks (380/384 pass, quality near ceiling). One AIHub failure shifts pass rate by 1.56pp; four arms tie at 63/64. The constructs are different and AIHub has low discrimination.
2. Protocol/construct: reference is a multi-agent Collab16 elastic team benchmark (lead + 4 primary workers + helpers + integrator inside Harbor containers); AIHub is one-shot single headless CLI per episode. Team orchestration, helper spawning, multi-turn context and long-horizon behavior are part of reference results, absent from AIHub.
3. Timeout/penalty/metric mismatch: reference job wall 1800s, reward 0/1 official verifier, timeout/missing reward 0 with 1800s penalized wall; AIHub 120s per-episode strict timeout, quality 0-5, p50/p95 measure harness call only (not setup/verifier), and timeout counts failure even when verifier passed (codex migration-08).
4. Harness version/config drift: reference job records pi 1.6.0, opencode 2.3.2, claude-code 2.1.330, dsh 0.2.2-rc.5, codex 0.179.0, antigravity 1.6.0; AIHub used pi 1.6.0, opencode 2.5.1, claude-code 2.1.330, dsh 0.3.0-rc.2, codex 0.179.0, antigravity 1.6.0. opencode and dsh differ; configs/environments differ (Collab16 pinned container configs vs local CLI configs).
5. AIHub measurement artifacts: (a) json-to-env hidden test `test_config_is_env_with_values` assumed every nonblank .env line contains `=`, contradicting prompt allowing # comments; claude-code failed only on a comment line. Fixed, dataset revalidated 64/64, targeted rerun `sixarm-json-to-env-fix2-20261218` passed all six arms on json-to-env (original opencode failure also did not reproduce -> single-run variance). (b) codex per-episode temp CODEX_HOME under /tmp lacked plugin cache, spawning GitHub plugins.git sync per episode (observed plugin-clone/ls-remote processes and stderr warning); its p50 37.2s, p95 85.2s and migration-08 120s timeout are partly setup artifact, not a clean harness comparison.
6. Statistical fragility: reference n=24 tasks x k=2 and explicitly says cannot rank (reward Holm-significant pairs 2/15; CIs overlap); AIHub n=64 x k=1 with no CIs and four arms tied. Neither supports a defensible ranking; cross-version differences are not a contradiction.

## Conclusion

The two results measure different benchmarks and must not be compared as if they were repeated measurements of one ranking. To compare harnesses, align task set, protocol (single-agent vs multi-agent), timeout/penalty, harness versions, concurrency, and k/repeats, and report uncertainty. AIHub's 64-task fast run and reference v032 are both descriptive only.

## Correction/follow-up evidence

- json-to-env hidden test fix: `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/tasks/json-to-env/hidden_tests/test_json_to_env_hidden.py`; validation 64/64; targeted rerun `runs/sixarm-json-to-env-fix2-20261218/`.
- Original full run retained: `runs/sixarm-parallel-20261218/`.
- Reference source: `https://docs.miaochunhui.cn/projects/opensource/harness.html`; raw stats path above.
