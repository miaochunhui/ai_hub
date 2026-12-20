# Pilot Run Summary — `pilot-20261220-133931`

Short operational summary of the skills × DSH coding-task pilot. Full analysis: `pilot-results.md`; machine-readable data: `pilot-results.json`.

## Execution

- **Window:** 2026-12-20T13:39:32Z → 2026-12-20T13:41:19Z (UTC); dispatch wall **107.9 s**.
- **Episodes:** 12 planned / 12 executed / **12 passed**; timeouts 0, errors 0, integrity-ok 12/12.
- **Harness:** DSH `0.3.0-rc.4` `--profile headless --json -`; one child session per episode; concurrency 12 (all 12 launched in one wave).
- **Model:** `modelhub/deepseek-flash` with `reasoningEffort: max` (from `runs/pilot-20261220-133931/effective-config.txt`).
- **Timeout:** 120 s/episode; 0 timeouts; all runs exit code 0, reason `completed`, empty stderr.
- **Verifier:** `/home/mch/ai_hub/ops/aihub-benchmark/verify.py`; visible tests (weight 2) + hidden tests (weight 3) + integrity gate; 12/12 `verdict=pass`, quality 5.0/5.0, `reasons=[]`.

## Conditions and results at a glance

| Condition | Runs | Passed | Quality | Wall mean (min–max) s | Steps | Tools | Unittest (pre-edit runs) | Think chars | Output tokens | Total tokens | Diff lines |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 4 | 4 | 5.0 | 78.2 (74.0–86.6) | 6.50 | 9.00 | 1.00 (0/4) | 3,363 | 2,139 | 63,443 | 28.8 |
| `karpathy-guidelines` | 4 | 4 | 5.0 | 80.0 (78.4–82.8) | 6.75 | 10.00 | 2.00 (2/4) | 3,748 | 2,721 | 75,780 | 27.0 |
| `systematic-debugging` | 4 | 4 | 5.0 | 91.0 (80.1–106.1) | 7.75 | 12.75 | 2.25 (4/4) | 12,578 | 5,724 | 122,030 | 29.2 |

## Per-task / per-condition outcome

| Task | baseline | karpathy-guidelines | systematic-debugging |
|---|---|---|---|
| `task1-bugfix-intervals` | pass / q=5.0 / 76.4s / 1,479 out-tok | pass / q=5.0 / 82.8s / 3,125 out-tok | pass / q=5.0 / 97.4s / 6,396 out-tok |
| `task2-feature-csvstats` | pass / q=5.0 / 86.6s / 4,183 out-tok | pass / q=5.0 / 79.7s / 2,253 out-tok | pass / q=5.0 / 106.1s / 9,642 out-tok |
| `task3-migration-config` | pass / q=5.0 / 75.9s / 1,765 out-tok | pass / q=5.0 / 78.4s / 2,467 out-tok | pass / q=5.0 / 80.1s / 3,025 out-tok |
| `lru-cache` | pass / q=5.0 / 74.0s / 1,130 out-tok | pass / q=5.0 / 79.2s / 3,038 out-tok | pass / q=5.0 / 80.5s / 3,831 out-tok |

## Key observations

- **Ceiling effect:** all 12 runs passed at max quality; these 4 easy tasks cannot discriminate outcome effects. No regressions or constraint violations occurred in any skill run.
- **Process change:** `systematic-debugging` ran pre-edit tests 4/4 (baseline 0/4, karpathy 2/4) and explicitly used root-cause/phase reasoning; `karpathy-guidelines` ran more verification (2.0× unittest invocations) and used minimality/simplicity language, with modest cost increase.
- **Cost:** systematic-debugging used ~2.7× output tokens / ~1.9× total tokens / ~1.4× tool calls; karpathy-guidelines ~1.3× output / ~1.2× total / ~1.1× tool calls, for identical quality.
- **Wall-time caveat:** 12-way concurrency queued on the shared gateway; first completion at 74.0 s vs 11.7 s single-session preflight; wall↔output-token Spearman 0.951. Treat wall ordering as confounded with queueing/token volume.

## Anomalies, deviations, amendments

- **No timeouts or run errors.** No episode needed retry; all 12 cells filled in a single wave.
- **Preflight runs excluded:** connectivity smoke (`smoke/`, PONG 2.27 s) and single-episode preflight (`runs/preflight-single/`, baseline lru-cache, 11.69 s, pass/5.0) were validation runs before the main wave and are not part of the 12-run aggregates.
- **Diff recapture amendment:** task3's `settings.ini` deletion was missing from the initial `git diff` capture because `git add -A -N` staged the deletion; recaptured post-run with `git diff HEAD --no-renames` via `recapture_diffs.py` (all verifier results unchanged; task3 baseline diff corrected from +25/−16 to +25/−24). `runner.py` was patched after the run for future runs; `run-config.json`'s `runner_sha256` reflects the runner as executed at run time.
- **Harness note:** DSH's base system prompt mentions Agent Teams; the task prompt's “Do not use subagents or workflows” was preserved in every condition and honored in all 12 runs (only read/bash/glob/grep/edit/write/apply_patch tools were used). Two task2 thinking traces explicitly noted the harness/task conflict and chose the task constraint.
- **Temporary homes:** `/tmp/aihub-skills-pilot-homes/` is empty after runs; no credentials were written to the working directory (secret scan clean).

## Artifact map

- `pilot-results.md`, `pilot-results.json`, `run-summary.md` — reports
- `runs/pilot-20261220-133931/records.json`, `run-config.json`, `runner.log`, `effective-config.txt` — raw run metadata
- `runs/pilot-20261220-133931/work/<condition>/<task>/` — isolated repo, prompt, DSH stdout/stderr, verify.json, trace-summary.json, diff.patch, run-meta.json
- `prompts/<condition>/<task>.prompt.txt` — exact 12 prompts injected
- `runner.py`, `recapture_diffs.py`, `build_report.py` — reproducible pipeline
- `runs/preflight-single/`, `smoke/`, `skills-extracted/` — preflight, connectivity smoke, extracted SKILL archives
