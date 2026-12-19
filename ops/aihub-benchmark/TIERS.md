# AIHub benchmark tiers: four DSH-runtime tiers

Family: `aihub-bench`. Canonical names are DSH **single-arm sequential** target runtimes in minutes; aliases L0–L3 and smoke/quick/fast/standard/deep accepted. Registry: `tiers.json`; inspect with `--list-tiers`.

| Tier | Level | Aliases | Target DSH time | Data / protocol | Runtime evidence |
| --- | --- | --- | --- | --- | --- |
| `3m` | L0 | smoke | 3 min | 8 base tasks x1; 120s/episode, 180s cap; fast data root | measured DSH makespan 149.469s (2.49 min), 8/8 passed, Q 5.0 (`tier-smoke-20261218`) |
| `10m` | L1 | quick | 10 min | 24 fast tasks (8 categories x3) x1; 120s/episode, 600s cap; fast data root | calibrated: selected task DSH duration sum 540.0s + ~38s overhead estimate -> ~578s (9.63 min); full run not yet executed |
| `30m` | L2 | fast, standard | 30 min | 64 fast tasks (8 categories x8) x1; 120s/episode, 1800s cap; fast data root (`aihub-fast-30min-v1`) | measured DSH makespan 1685.517s (28.09 min), k=1 (`baseline-64-20261218`) |
| `100m` | L3 | deep | 100 min | 88 tasks = fast 64 + hard 24; x1; 1800s/episode, 6000s cap; composite root `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/` | component DSH sums: fast 1585.41s + hard k=1 rep1 4066.4s = 5651.8s (94.2 min); expected makespan ~95–99 min; full end-to-end run not yet executed |

Mapping from prior tiers: old `smoke` -> `3m`; new `10m` is a calibrated 24-task fast subset; old `fast` (64 tasks, 28.09 min) -> `30m`; old `hard` 24-task pack is included in `100m` (alongside fast 64); old planned `sota` is superseded by this four-tier runtime scheme. `--tier hard` is no longer a top-level tier; historical hard k=2 results page remains `aihub/architecture/benchmark/hard/index.html`. Data stays on 3FS; code/registry in GitLab.

Runtime definition: single DSH arm, sequential, k=1, per-episode 120s for 3m/10m/30m and 1800s for 100m. Time budgets are targets, not guarantees; full end-to-end verification pending for 10m and 100m. Do not use 30m/100m as a discriminative harness ranking without quality gate and uncertainty.

100m reference validation (2026-12-19): 88/88 tasks passed; fixture visible/hidden failed as expected 88/88; protected unchanged 88/88; allowed scope only 88/88; category counts 11 each (validation-report.json in the 100m data root).
