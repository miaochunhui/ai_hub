# Pilot 2 — skills × DSH coding tasks: `verification-before-completion` and `tdd`

- **Generated:** 2026-12-20T13:50:01Z
- **New run id:** `pilot2-20261220-134847` — 2026-12-20T13:48:48Z → 2026-12-20T13:49:37Z (dispatch wall **49.591 s**)
- **Baseline:** ⚠️ **REUSED** from prior pilot `pilot-20261220-133931` (`workers/empirical-pilot/pilot-results.json`), **not re-executed** in pilot 2.
- **Harness:** DSH `0.3.0-rc.4` `--profile headless --json -`; one independent child session per episode; 8-way concurrency.
- **Model:** `modelhub/deepseek-flash`, `reasoningEffort: max`; **timeout:** 120 s/episode.
- **Verifier:** benchmark `verify.py` (visible tests + hidden tests + integrity gate), same as prior pilot.
- **Episodes:** 8 planned / 8 executed / **8 passed**; timeouts 0, run/verify errors 0, integrity-ok 8/8.

> [!IMPORTANT]
> **Baseline rows in every table below are reused from pilot 1 (`baseline`), not re-run in pilot 2.** Pilot 2 executed only the two new skill conditions (8 runs). Wall/token deltas vs baseline are therefore cross-wave comparisons and confounded by concurrency/queueing.

## Conditions

| Condition | Skill source | Injected content | Prompt bytes (range) |
|---|---|---|---|
| `baseline` *(reused)* | — | original task prompt only | — |
| `verification-before-completion` | obra/superpowers @ `522986dabe61` | full `verification-before-completion/SKILL.md` (3646 B / 120 lines), self-contained | 5204–5381 |
| `tdd` | mattpocock/skills @ `6634aff3416b` | full `engineering/tdd/SKILL.md` (3926 B / 39 lines) + supporting `tests.md` & `mocking.md` (7697 B total) | 9174–9351 |

Injection template keeps the task's own requirements and constraints explicitly in force, including edit restrictions; where skill guidance conflicts with task constraints, task constraints win.

## Results at a glance

| Condition | Runs | Passed | Quality | Wall mean (min–max) s | Steps | Tools | Unittest inv. | Pre-edit test runs | Think chars | Output tokens | Total tokens | Diff lines (+/−) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` *(reused)* | 4 | 4 | 5.0 | 78.2 (74.0–86.6) | 6.50 | 9.00 | 1.00 | 0/4 | 3363 | 2139 | 63443 | 21.0 / 7.8 |
| `verification-before-completion` | 4 | 4 | 5.0 | 20.7 (9.7–46.8) | 7.00 | 10.00 | 1.75 | 1/4 | 8136 | 4323 | 87392 | 22.5 / 7.8 |
| `tdd` | 4 | 4 | 5.0 | 23.2 (13.1–47.7) | 9.25 | 12.25 | 2.50 | 4/4 | 8874 | 5256 | 139511 | 20.5 / 7.8 |

Prior-pilot skill conditions (same reused wave, for context only — not re-executed in pilot 2): `karpathy-guidelines` pass 4/4, wall 80.0 s, out-tok 2721; `systematic-debugging` pass 4/4, wall 91.0 s, out-tok 5724.

## Deltas vs reused baseline

> ⚠️ **Wall-time deltas are not a skill-speed signal.** Pilot-2 ran in a faster window (8-way concurrency, 9.7–47.7 s/episode); the reused baseline ran in pilot-1's 12-way wave where the shared gateway queued requests (74.0–86.6 s/episode; pilot-1's single-session preflight took 11.7 s). Token/tool/step deltas are the meaningful cost signals; wall deltas mostly reflect queueing.

| Metric | baseline *(reused)* | verification-before-completion | tdd |
|---|---|---|---|
| Pass rate | 1.00 | 1.0 (+0.0%) | 1.0 (+0.0%) |
| Quality mean | 5.00 | 5.0 (+0.0%) | 5.0 (+0.0%) |
| Wall mean (s) | 78.22 | 20.702 (-73.5%) | 23.234 (-70.3%) |
| Steps mean | 6.50 | 7.0 (+7.7%) | 9.25 (+42.3%) |
| Tool calls mean | 9.00 | 10.0 (+11.1%) | 12.25 (+36.1%) |
| Unittest invocations mean | 1.00 | 1.75 (+75.0%) | 2.5 (+150.0%) |
| Pre-edit unittest invocations mean | 0.00 | 0.25 | 1.0 |
| Runs with pre-edit test | 0.00 | 1.0 | 4.0 |
| Inline python invocations mean | 1.00 | 1.75 (+75.0%) | 1.75 (+75.0%) |
| git status/diff commands mean | 1.25 | 1.0 (-20.0%) | 1.75 (+40.0%) |
| Thinking chars mean | 3362.75 | 8135.75 (+141.9%) | 8873.75 (+163.9%) |
| Input tokens mean | 2743.75 | 4285.25 (+56.2%) | 6319.75 (+130.3%) |
| Output tokens mean | 2139.25 | 4323.0 (+102.1%) | 5255.5 (+145.7%) |
| Total tokens mean | 63443.00 | 87392.25 (+37.7%) | 139511.25 (+119.9%) |
| Diff added lines mean | 21.00 | 22.5 (+7.1%) | 20.5 (-2.4%) |
| Diff removed lines mean | 7.75 | 7.75 (+0.0%) | 7.75 (+0.0%) |

## Per-task outcomes

| Task | baseline *(reused)* | verification-before-completion | tdd |
|---|---|---|---|
| `task1-bugfix-intervals` | *(reused)* pass / q=5.0 / 76.4s / 1479 out-tok / 1 unittest | pass / q=5.0 / 13.7s / 2619 out-tok / 2 unittest | pass / q=5.0 / 13.1s / 2461 out-tok / 2 unittest |
| `task2-feature-csvstats` | *(reused)* pass / q=5.0 / 86.6s / 4183 out-tok / 1 unittest | pass / q=5.0 / 46.8s / 10036 out-tok / 2 unittest | pass / q=5.0 / 47.7s / 12096 out-tok / 3 unittest |
| `task3-migration-config` | *(reused)* pass / q=5.0 / 75.9s / 1765 out-tok / 1 unittest | pass / q=5.0 / 12.7s / 2854 out-tok / 2 unittest | pass / q=5.0 / 18.5s / 3837 out-tok / 3 unittest |
| `lru-cache` | *(reused)* pass / q=5.0 / 74.0s / 1130 out-tok / 1 unittest | pass / q=5.0 / 9.7s / 1783 out-tok / 1 unittest | pass / q=5.0 / 13.6s / 2628 out-tok / 2 unittest |

## Per-run detail (pilot 2, new runs)

| Condition | Task | Pass | Verdict | Quality | Wall s | Steps | Tools | Unittest (pre-edit) | Inline py | Think chars | In tok | Out tok | Total tok | Diff +/− | Changed files |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `verification-before-completion` | `task1-bugfix-intervals` | ✅ | pass | 5.0 | 13.66 | 7 | 9 | 2 (1) | 1 | 4730 | 4880 | 2619 | 79563 | +6/-1 | intervals.py |
| `verification-before-completion` | `task2-feature-csvstats` | ✅ | pass | 5.0 | 46.77 | 9 | 12 | 2 (0) | 4 | 21869 | 4706 | 10036 | 138518 | +36/-1 | csvstats.py |
| `verification-before-completion` | `task3-migration-config` | ✅ | pass | 5.0 | 12.67 | 6 | 12 | 2 (0) | 1 | 4107 | 3743 | 2854 | 68805 | +24/-24 | README.md, app/config.py, config/settings.ini, config/settings.toml, docs/configuration.md |
| `verification-before-completion` | `lru-cache` | ✅ | pass | 5.0 | 9.71 | 6 | 7 | 1 (0) | 1 | 1837 | 3812 | 1783 | 62683 | +24/-5 | lru_cache.py |
| `tdd` | `task1-bugfix-intervals` | ✅ | pass | 5.0 | 13.06 | 8 | 11 | 2 (1) | 2 | 3492 | 5601 | 2461 | 95742 | +6/-1 | intervals.py |
| `tdd` | `task2-feature-csvstats` | ✅ | pass | 5.0 | 47.74 | 13 | 16 | 3 (1) | 3 | 19626 | 8402 | 12096 | 250898 | +31/-1 | csvstats.py |
| `tdd` | `task3-migration-config` | ✅ | pass | 5.0 | 18.49 | 9 | 13 | 3 (1) | 1 | 6528 | 5982 | 3837 | 126427 | +24/-24 | README.md, app/config.py, config/settings.ini, config/settings.toml, docs/configuration.md |
| `tdd` | `lru-cache` | ✅ | pass | 5.0 | 13.64 | 7 | 9 | 2 (1) | 1 | 5849 | 5294 | 2628 | 84978 | +21/-5 | lru_cache.py |

## Process evidence

Observed behavior from final messages and bash traces (new runs):

- **`verification-before-completion`:** 4/4 final messages tie claims to fresh command output (test counts, `OK`, exit codes, `git status` scope); 3/4 ran unittest twice (post-edit + a re-run bundled with a scope check); only 1/4 ran tests before the first edit. Thinking keywords show verification/evidence framing in all 4 runs.
- **`tdd`:** 4/4 runs ran the existing unittest suite before the first edit and 4/4 final messages explicitly report a red→green cycle (`failed first (red)`, `confirmed the red baseline first`, `failed 3/6 (red), then passed`); thinking keywords show red/green/TDD/seam framing in all 4 runs. No new test files were created because all task prompts forbid editing `tests/` and restrict edits to the target file.

### Test execution and verification behavior

- **`verification-before-completion`:** unittest invocations per run = [2, 2, 2, 1]; pre-edit test runs = 1/4 (task1-bugfix-intervals); tool calls by name = {'apply_patch': 2, 'bash': 19, 'edit': 1, 'read': 17, 'write': 1}.
- **`tdd`:** unittest invocations per run = [2, 3, 3, 2]; pre-edit test runs = 4/4 (task1-bugfix-intervals, task2-feature-csvstats, task3-migration-config, lru-cache); tool calls by name = {'apply_patch': 2, 'bash': 25, 'edit': 3, 'read': 16, 'todo_write': 2, 'write': 1}.

### Thinking keyword counts (heuristic, descriptive only)

| Condition | Task | Keyword counts |
|---|---|---|
| `verification-before-completion` | `task1-bugfix-intervals` | {'verif': 5, 'exit code': 4, 'tests pass': 3, 'fresh': 1, 'output': 5, 'fail': 5} |
| `verification-before-completion` | `task2-feature-csvstats` | {'verif': 8, 'claim': 1, 'fresh': 2, 'output': 5, 'fail': 12} |
| `verification-before-completion` | `task3-migration-config` | {'evidence': 1, 'verif': 3, 'exit code': 5, 'tests pass': 1, 'output': 1} |
| `verification-before-completion` | `lru-cache` | {'verif': 3, 'exit code': 1, 'tests pass': 2} |
| `tdd` | `task1-bugfix-intervals` | {'red': 5, 'green': 1, 'tdd': 4, 'test-first': 1} |
| `tdd` | `task2-feature-csvstats` | {'red': 20, 'green': 1, 'tdd': 8, 'test first': 1, 'failing test': 2, 'vertical slice': 1, 'seam': 3} |
| `tdd` | `task3-migration-config` | {'red': 10, 'green': 6, 'tdd': 4, 'failing test': 2, 'seam': 2} |
| `tdd` | `lru-cache` | {'red': 22, 'green': 3, 'tdd': 3, 'refactor': 1, 'vertical slice': 1, 'seam': 1} |

### Final-message evidence tails (new runs)

- **`verification-before-completion` / `task1-bugfix-intervals`:** by start, and then merging adjacent/overlapping intervals in a single ordered pass; validation (`start > end` raises `ValueError`) still occurs before sorting, the input is never mutated (including when it is a generator or when input pairs are lists), and the output remains a start-sorted list of tuples. Verified with a red run before the change (1 failure, `test_unsorted`), then ran `python3 -m unittest discover -s…
- **`verification-before-completion` / `task2-feature-csvstats`:** ders and cells, ignores empty/whitespace-only cells, tracks each column independently, and includes `{"count", "min", "max", "mean"}` only for columns whose non-empty cells all parse as floats (omitting all-empty and mixed columns); header-only or empty files return `{}`, and missing files propagate `FileNotFoundError`, which the existing CLI maps to a stderr message and exit code 2. I also verified extra edge cases …
- **`verification-before-completion` / `task3-migration-config`:** test_config_is_toml (test_migration.MigrationTests.test_config_is_toml) ... ok test_config_values (test_migration.MigrationTests.test_config_values) ... ok test_docs_use_toml (test_migration.MigrationTests.test_docs_use_toml) ... ok test_load_settings_custom_toml_path (test_migration.MigrationTests.test_load_settings_custom_toml_path) ... ok  ---------------------------------------------------------------------- Ran …
- **`verification-before-completion` / `lru-cache`:** h `ValueError`; `put` inserts or updates keys as most recently used and evicts the least recently used key only when inserting a new key at capacity; `get` returns the stored value (including `None`) and refreshes recency, returning `default` for missing keys without changing recency; and `__len__`/`__contains__` report size and membership without altering recency. Only `lru_cache.py` was modified (`git status` shows…
- **`tdd` / `task1-bugfix-intervals`:** materialize normalized `(start, end)` tuples into a new list so any iterable works and the caller's input is never mutated, sort that list by start, and then run the existing merge pass (which handles overlapping, adjacent/touching, nested, and degenerate intervals and produces tuples sorted by start). `total_length` remains a sum over the merged intervals and now works for unsorted input automatically. Running `pyth…
- **`tdd` / `task2-feature-csvstats`:** eric and non-numeric values, and returning `{}` for header-only/empty files; quoted fields (commas, escaped quotes, embedded newlines) are handled by the `csv` module with `newline=""`. The existing CLI `main` already mapped `FileNotFoundError` to a stderr message and exit code 2, which I verified directly (`python3 -m csvstats data/scores.csv` exits 0 with the JSON summary; a missing path exits 2 with an error on st…
- **`tdd` / `task3-migration-config`:** ally failed 3/6 (red), then passed after the config/loader slice and docs slice. Final run of `python3 -m unittest discover -s tests -v`:  ``` test_types (test_config.ConfigTests.test_types) ... ok test_values (test_config.ConfigTests.test_values) ... ok test_config_is_toml (test_migration.MigrationTests.test_config_is_toml) ... ok test_config_values (test_migration.MigrationTests.test_config_values) ... ok test_docs…
- **`tdd` / `lru-cache`:** without eviction) and evicts the least recently used entry only when inserting a new key past capacity; `get` returns the stored value (including `None`) while moving the key to most-recently-used, and returns the default for missing keys without touching recency; `__len__` and `__contains__` report size and membership without altering recency. I confirmed the failing red state first, then implemented against the doc…

## Key findings

1. Ceiling effect persists: 8/8 new runs pass at quality 5.0/5.0 (integrity-ok 8/8, 0 timeouts/errors), matching the reused baseline (4/4 pass, quality 5.0). These 4 easy tasks still cannot discriminate outcome effects.
2. verification-before-completion vs baseline: unittest invocations 1.0 → 1.75 (+75.0%); runs with pre-edit test 0.0 → 1.0 (of 4); output tokens 2139.25 → 4323.0 (+102.1%); total tokens 63443.0 → 87392.25 (+37.7%); wall 78.219 → 20.702 (-73.5%); tool calls 9.0 → 10.0 (+11.1%).
3. tdd vs baseline: unittest invocations 1.0 → 2.5 (+150.0%); runs with pre-edit test 0.0 → 4.0 (of 4); output tokens 2139.25 → 5255.5 (+145.7%); total tokens 63443.0 → 139511.25 (+119.9%); wall 78.219 → 23.234 (-70.3%); tool calls 9.0 → 12.25 (+36.1%); thinking chars 3362.75 → 8873.75 (+163.9%).
4. Constraint adherence & evidence behavior under verification-before-completion: 4/4 runs edited only allowed files (zero protected/disallowed changes); 4/4 final messages tie their claims to fresh command output (e.g., 'Ran 4 tests ... OK (4/4 passed)', 'Ran 6 tests ... OK', 'EXIT_CODE=0', `git status` scope); 3/4 ran unittest twice (post-edit run plus a re-run bundled with scope check), but only 1/4 ran tests before the first edit — the skill mainly increased end-of-run verification and evidence reporting.
5. Constraint/skill interplay under tdd: 4/4 runs edited only allowed files (zero protected/disallowed changes). The tasks' 'edit only <target>; do not edit tests/' rule overrode TDD's test-file-first step: no new test files were created, but 4/4 runs ran the existing unittest suite before their first edit to observe the red state and 4/4 final summaries explicitly report a red→green cycle (e.g., 'failed first (red)', 'confirmed the red baseline first', 'failed 3/6 (red), then passed').
6. Cost ordering: output tokens baseline 2139 → karpathy 2721 → verification-before-completion 4323 → tdd 5256 → systematic-debugging 5724; total tokens baseline 63443 → karpathy 75780 → verification-before-completion 87392 → systematic-debugging 122030 → tdd 139511 (prior conditions from the same reused pilot-1 wave, not re-executed). TDD is the most expensive condition by total tokens and tools/steps, driven by extra reasoning (thinking chars 8874 vs baseline 3363) and extra test/slice iterations.
7. Pre-edit red-test behavior is the clearest process discriminator: baseline 0/4, verification-before-completion 1/4, tdd 4/4 (prior pilot: karpathy 2/4, systematic-debugging 4/4). TDD achieved the same 4/4 red-first discipline as systematic-debugging with lower but still ~2.5× baseline output tokens.
8. Wall time is NOT a valid speed comparison here: pilot-2 episodes completed in 9.7–47.7 s under 8-way concurrency, while reused baseline episodes took 74.0–86.6 s under pilot-1's 12-way wave (same tasks took 11.7 s in pilot-1's single-session preflight), so pilot-1 wall numbers are dominated by gateway queueing. Compare token/tool/step counts instead.

## Limitations and caveats

- Baseline is REUSED from the prior pilot run pilot-20261220-133931 (same 4 tasks, model deepseek-flash reasoning=max, verifier verify.py, 120 s timeout, same isolation); it was not re-executed in pilot 2. Conditions are internally comparable per wave but baseline vs treatment wall/token deltas carry a wave/queueing confound (12-way vs 8-way concurrency, ~9 min apart, shared gateway).
- Ceiling effect: all 4 tasks are easy for this model; 8/8 new runs pass at 5.0/5.0, so pass/quality deltas have no room to show benefit or harm. No discrimination claim can be made from these outcomes.
- Skill effect is prompt-only: the full skill text is injected verbatim; no skill tool, scripts, checklists, or subagent machinery are provided. Actual skill behavior may differ when installed as a runtime skill.
- TDD injection includes SKILL.md plus its referenced Supporting files tests.md and mocking.md (marked as supporting files); verification-before-completion is a single self-contained SKILL.md. This differs slightly from the prior pilot's single-file injection protocol.
- All four task prompts restrict edits to the target file and forbid editing tests/. This structurally conflicts with TDD's test-first file-writing loop; the injection template keeps task constraints explicitly in force, so the tdd condition mostly measured red-green verification discipline, test-quality reasoning, and use of existing tests rather than authoring new test files.
- n=4 tasks per condition, single run per cell, single model/provider (deepseek-flash max), no repeats; token/thinking-keyword metrics are heuristic, and keyword counts on thinking text are descriptive only.
- An earlier launch attempt (pilot2-20261220-134833, preserved as runs/pilot2-20261220-134833-prepfail) failed before any DSH call because shared fixture copies were read-only (mode 555/444). runner.py now chmods only its private episode copy writable; shared benchmark data was never modified.

## Recommendations

- Use harder tasks or a weaker/faster model where baseline pass rate is below ceiling to test whether verification-before-completion or tdd changes correctness/quality, not only process.
- For TDD, either pick tasks that allow test-file edits in a separate tests directory or make the task constraints explicit about adapting TDD to no-new-test-file tasks (e.g., red via temporary scratch test outside repo, or running existing tests red first).
- Re-run baseline in the same wave as treatments when wall time is a primary metric, or serialize measurements / record gateway queueing; currently token counts are the more robust cost signal.
- Instrument whether the agent actually cites fresh command output in its final message (e.g., exact test counts) and whether it ran red-green cycles, via structured trace parsing rather than keyword counts.
- For a decision-grade comparison, increase to 3+ repeats per cell or a paired within-task design with multiple seeds, and include a harder benchmark subset.

## Operational notes / deviations

- **Read-only shared fixtures:** shared benchmark fixture trees are currently mode `555`/`444`, so `shutil.copytree` preserved read-only modes and the first launch (`pilot2-20261220-134833`) failed at `git init` before any DSH call. `runner.py` now adds `u+rwX` to **only its private episode copy** under `runs/<run_id>/work/.../repo`; shared benchmark data was never modified. The failed attempt is preserved as `runs/pilot2-20261220-134833-prepfail` and excluded from all aggregates.
- **Wall-time correlation (new runs, n=8):** wall↔output tokens Spearman = 0.833; wall↔total tokens = 0.905; wall↔tool calls = 0.699. Wall time still depends on gateway queueing and concurrent load from other workers in the shared environment.
- **Child homes:** `/tmp/aihub-skills-pilot2-homes/<run_id>__<condition>__<task>` removed after wave; no credentials written to workdir.
- **Prompt files:** exact injected prompts stored under `prompts/<condition>/<task>.prompt.txt`; hashes in `runs/<run_id>/run-config.json`.

## Artifact map

- `workdir`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2`
- `run_dir`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134847`
- `raw_records`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134847/records.json`
- `run_config`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134847/run-config.json`
- `effective_config`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134847/effective-config.txt`
- `runner_log`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134847/runner.log`
- `runner_py`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runner.py`
- `build_report_py`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/build_report2.py`
- `prompts_dir`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/prompts`
- `skills_extracted_dir`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/skills-extracted`
- `prior_pilot_results`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers/empirical-pilot/pilot-results.json`
- `prep_failure_run`: `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers2/empirical-pilot-2/runs/pilot2-20261220-134833-prepfail`

