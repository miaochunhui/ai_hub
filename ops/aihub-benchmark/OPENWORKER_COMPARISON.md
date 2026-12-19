# DSH vs OpenWorker comparison — 2026-12-19

Model: modelhub/deepseek-flash, reasoning effort max. OpenWorker requests used local loopback proxy injecting reasoning_effort=max; OpenWorker CLI: owteams-cli 0.1.0-beta.10. DSH baselines are existing 2026-12-18 runs; current DSH environment is 0.3.0-rc.4.

## Protocol A — single-agent apples-to-apples

DSH `--profile headless --json -` vs OpenWorker `owteams run --model modelhub/deepseek-flash --approval-mode bypass-approvals --sandbox off --format json --auto-answer`. Same tasks, verifier, model; 120s/episode; 30m cap 1800s; OpenWorker 3m run used 600s cap but actual 130.454s fits the 3m target. 

| Tier | System | Passed | Quality | Makespan | p50 | p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3m (8 tasks) | DSH | 8/8 (100%) | 5.0 | 149.469s | 14.643s | 26.402s |
| 3m (8 tasks) | OpenWorker A | 8/8 (100%) | 5.0 | 130.454s | 14.587s | 17.735s |
| 30m (64 tasks) | DSH | 63/64 (98.44%) | 4.995 | 1685.517s | 16.33s | 72.125s |
| 30m (64 tasks) | OpenWorker A | 63/64 (98.44%) | 4.995 | 1193.255s | 15.076s | 33.636s |

A findings: OpenWorker A is faster on both tiers (3m makespan -19.015s, 12.7% lower; 30m makespan -492.262s, 29.2% lower) with the same pass count and quality mean. Failures differ: DSH 30m failed migration-04 (historical hidden-test defect; fixed/rerun passed, original baseline retained); OpenWorker A 30m failed log-summary (real hidden-test mismatch: trailing spaces preserved; visible passed).

## Protocol B — OpenWorker native Agent Teams (4-task subset of 3m tier)

Team mode used native OpenWorker implementer/verifier workers, integrated commit merged into base worktree by shim before verifier. Subset: task1-bugfix-intervals, task2-feature-csvstats, json-to-env, log-summary. Per-episode timeout 600s; the task prompt's 'Do not use subagents or workflows' constraint was removed for Team mode; 3 of 4 tasks ran as separate concurrent runs (task1 standalone).

| Task | OpenWorker B result | Duration |
| --- | --- | ---: |
| task1-bugfix-intervals | pass, Q5.0 | 154.643s |
| task2-feature-csvstats | pass, Q5.0 | 168.044s |
| json-to-env | pass, Q5.0 | 182.299s |
| log-summary | pass, Q5.0 | 121.105s |
| **Total / mean** | **4/4 (100%), Q5.0** | **626.091s / 156.523s** |

Same 4 tasks: DSH sum 70.219s (4/4), OpenWorker A sum 61.261s (4/4), OpenWorker B sum 626.091s (4/4); B takes ~8.9x DSH and ~10.2x OpenWorker A wall time on this subset, while passing all 4 tasks. B was not run on the full 8-task 3m tier or 30m tier; concurrent execution affects wall-clock comparison; protocols A/B are not equivalent.

## Limitations

Single run k=1; DSH baselines from 2026-12-18 (current environment 0.3.0-rc.4; old run-meta lacks version); B is a 4-task subset with 600s/episode, prompt constraint removed, and 3 concurrent runs; no statistical ranking; 10m/100m not compared; OpenWorker tests use dummy local credentials and no real vendor accounts; only benchmark task execution, not full product feature comparison.

## Significance check (2026-12-19)

OpenWorker A is **not statistically significantly better** than DSH on pass/quality: 3m both 8/8 Q5.0; 30m both 63/64 Q4.995. On speed, OpenWorker A has lower total makespan (3m 130.454s vs 149.469s; 30m 1193.255s vs 1685.517s), but paired task-level analysis is inconclusive: 30m mean per-task difference (DSH - OpenWorker) = +7.753s (bootstrap 95% CI 2.47-13.90), median difference +0.641s (CI -1.556-3.657, crosses zero), 29 tasks DSH faster vs 35 OpenWorker faster, sign-test p=0.53. 3m mean CI (-2.402,7.707), sign-test p=1.0. Gains come from a few long-tail tasks; single run k=1, DSH baseline from 2026-12-18 vs OpenWorker proxy run 2026-12-19; no run-level repeats; failures differ (DSH migration-04 historical hidden-test defect vs OpenWorker log-summary real hidden-test mismatch). Therefore: descriptive speed advantage only, no significance/ranking claim.

## Fair seven-harness retest (2026-12-19)

30m tier 64 tasks, k=1, seven arms concurrent with 4 workers/arm, same model/timeout/verifier/date; total wall 716.28s. All 64/64 Q5.0 except opencode 63/64 (log-summary); total makespans: pi 141.508s, claude-code 167.219s, opencode 184.105s, antigravity 186.113s, OpenWorker 245.410s, dsh 381.937s, codex 713.803s. DSH vs OpenWorker: pass/quality equal; total OpenWorker -35.7%; paired task-level mean diff +7.904s (95% CI 4.691-12.048), median +4.392s (CI 1.995-6.259), 48/64 tasks faster, sign p=0.0001. Speed dimension significant, quality not superior; single run k=1. 3m fair retest: all 8/8 Q5, OpenWorker makespan 55.691s fastest, total wall 119.754s.
