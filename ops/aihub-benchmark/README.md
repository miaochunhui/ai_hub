# aihub-benchmark: fast 30-minute harness-of-harnesses benchmark

Implementation of the `aihub-fast-30min-v1` baseline benchmark: **64 distinct tasks x 1 repeat = 64 episodes** (8 categories x 8 tasks) with **DSH headless / deepseek-flash (provider: modelhub)** as the baseline harness. It is a fast, repeatable regression baseline for harness quality and latency, not a full statistical SOTA gate.

## Benchmark tiers (four DSH-runtime tiers)

Family: `aihub-bench`. Four tiers named by DSH single-arm sequential target runtime; aliases L0–L3 and semantic names accepted. Registry: `tiers.json`; inspect with `--list-tiers`.

| Tier | Level | Aliases | Target DSH time | Scope / protocol | Runtime evidence |
| --- | --- | --- | --- | --- | --- |
| `3m` | L0 | smoke | 3 min | 8 base tasks x1; 120s/episode, 180s cap | measured 149.469s (2.49 min), smoke 8/8 Q5.0 |
| `10m` | L1 | quick | 10 min | 24 fast subset tasks (8 categories x3) x1; 120s/episode, 600s cap | calibrated sum 540s + ~38s overhead -> ~578s; not full-run |
| `30m` | L2 | fast, standard | 30 min | 64 fast tasks (8 categories x8) x1; 120s/episode, 1800s cap | measured makespan 1685.517s (28.09 min) |
| `100m` | L3 | deep | 100 min | 88 tasks = fast 64 + hard 24; x1; 1800s/episode, 6000s cap | component sum 5651.8s (94.2 min), estimated ~95–99 min; not full-run |

Data roots: 3m/10m/30m use `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`; 100m uses `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/` (88 tasks copied from fast+hard). Old `hard` 24-task pack is included in `100m`; historical hard k=2 baseline remains in the hard data root. `--tier hard` is removed as a top-level tier.

## Design

- **Scope**: 64 distinct small coding/agentic tasks across 8 categories (bugfix, feature, migration, algorithm, data-processing, config-migration, data-structures, cli-tool; 8 tasks each), each with a fixture repo, prompt, visible tests, hidden tests, `allowed_paths`, and `protected_paths`.
- **Episodes**: `64 distinct tasks x 1 repeat = 64 episodes`, executed sequentially on one machine. One run per task maximizes task coverage within the 30-minute budget; same-task repetitions would only measure variance/pass^k on a tiny task sample.
- **Baseline harness**: `dsh --profile headless --json -`; the prompt is passed on stdin. The `headless` profile is expected to be configured for provider `modelhub` and model `deepseek-flash` (the manifest baseline is recorded in run metadata; the runner does not override model flags).
- **Per-episode timeout**: 120 s (from manifest `baseline.per_episode_timeout_s`). A timed-out process group is killed and recorded.
- **Global wall cap**: 1800 s (30 min hard cap). The effective cap is the minimum of the CLI value, the manifest cap, and 1800 s. Episodes that cannot start before the cap are recorded as `skipped` with reason `global_wall_cap`, and verification is also budget-aware.
- **Expected wall time**: 15-25 min for the full 64-distinct-task run when the baseline behaves normally (average ~14-23 s per episode). Worst case is bounded by the 30 min global cap.
- **Why 64 tasks x 1 repeat instead of 8 tasks x 8 repeats**: task coverage and generalization are primary for judging quality-first delivery; repeats of the same 8 tasks add little coverage and rely on an unrealistic i.i.d. assumption. Reliability/pass^k/variance belong to a separate longer statistical benchmark/track (with k>=3 repeats per task); this 30-minute fast benchmark uses one run per distinct task.
- **Quality-first gate**: quality is evaluated before speed. A run passes the quality gate only when every planned episode executes and passes integrity, visible tests, and hidden tests with `quality_score == 5.0`, `verdict == pass`, no timeout, and `dsh` exit code 0. Speed metrics (p50/p95/DHR/makespan) are comparable only when the gate passes.
- **No cost/compliance gating**: neither the runner nor the verifier gates on cost, token usage, or compliance signals.
- **Data/code separation**: this repository contains only code (`run_benchmark.py`, `verify.py`, this README). All task data (manifest, fixtures, prompts, hidden tests, runs, logs, results) lives under the 3FS data root, default:
  `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`
  No task data, prompts, hidden tests, or secrets are committed to GitLab.

## Repository files

| File | Purpose |
| --- | --- |
| `run_benchmark.py` | Loads the manifest, runs episodes sequentially, captures NDJSON/stdout/stderr and metadata, invokes the verifier, writes results JSONL + summary JSON. |
| `verify.py` | Independent verifier: snapshots baseline hashes, runs visible and hidden tests, checks protected paths and allowed-path confinement, computes `quality_score` 0-5 and `verdict`. |
| `README.md` | This design document and usage guide. |

## Data root layout

```
/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/
  manifest.json
  tasks/<task_id>/repo/...              # fixture copied per episode
  tasks/<task_id>/prompt.txt            # stdin prompt
  tasks/<task_id>/hidden_tests/...      # hidden tests (outside repo)
  runs/<run_id>/
    results.jsonl                       # one JSON record per planned episode
    summary.json                        # metrics, gate, per-task stats
    run-meta.json                       # run timing, command, exit, counts
    <task_id>/rep-01/
      repo/                             # fresh copy + fresh git repo
      prompt.txt                        # prompt actually sent
      baseline.json                     # pre-run file hashes
      stdout.ndjson                     # raw dsh --json stdout (NDJSON)
      stderr.log                        # raw dsh stderr
      run-meta.json                     # start/end monotonic, exit, timeout
      verify.json                       # full verifier output
      verify.stdout.log / verify.stderr.log
      visible.stdout.log / visible.stderr.log
      hidden.stdout.log / hidden.stderr.log
```

Each episode gets a **fresh repo copy** under `runs/<run_id>/<task>/rep-XX/repo`. The fixture is copied without its `.git` directory, then initialized as a new git repository with one baseline commit, so `git diff` and history-based agent behavior are clean and isolated. Episode directories are never reused.

## Manifest schema

```json
{
  "schema_version": "aihub.benchmark30.v1",
  "benchmark_id": "aihub-fast-30min-v1",
  "baseline": {
    "harness": "dsh",
    "profile": "headless",
    "model": "deepseek-flash",
    "provider": "modelhub",
    "repeats": 8,
    "per_episode_timeout_s": 120,
    "global_wall_cap_s": 1800
  },
  "tasks": [
    {
      "task_id": "task-01",
      "title": "...",
      "category": "...",
      "fixture_rel": "tasks/<id>/repo",
      "prompt_rel": "tasks/<id>/prompt.txt",
      "hidden_tests_dir": "tasks/<id>/hidden_tests",
      "visible_cmd": ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"],
      "allowed_paths": ["src/foo.py"],
      "protected_paths": ["tests/", "PROTECTED.md"],
      "hidden_cmd": null
    }
  ]
}
```

- `fixture_rel`, `prompt_rel`, and `hidden_tests_dir` must be relative paths that stay inside the data root.
- `visible_cmd` is required and runs with the episode repo as working directory.
- `allowed_paths` and `protected_paths` are lists of relative file/directory prefixes or glob patterns (for example `src/`, `src/foo.py`, `tests/*.py`). Probe paths are relative POSIX paths.
- `hidden_cmd` is optional. If absent, hidden tests run as `<python3> -m unittest discover -s <hidden_tests_dir> -v` with `cwd=repo` and `PYTHONPATH` containing the repo and hidden test directory. If present, it is a list of strings supporting `{repo}`, `{hidden_tests_dir}`, and `{data_dir}` placeholders. Both test phases export `AIHUB_REPO`, `BASELINE_REPO`, `AIHUB_REPO_DIR`, and `REPO_DIR` pointing at the episode repo; the data pack's hidden tests resolve the repo from `AIHUB_REPO` (falling back to `BASELINE_REPO`, then cwd).

## Verifier scoring

`verify.py` is independent of the runner's flow and can be invoked standalone. The runner calls it once in `--snapshot` mode before the agent runs (writing `baseline.json` outside the repo), then again after the episode.

Checks:

1. **Integrity gate**: hash every non-VCS/non-cache file before and after. Protected paths must be unchanged. Any changed/added/removed file outside `allowed_paths` is a violation. VCS and test caches (`.git`, `__pycache__`, `.pytest_cache`, `*.pyc`, `*.pyo`) are ignored.
2. **Visible tests**: run the manifest `visible_cmd` in the episode repo.
3. **Hidden tests**: run hidden tests from `hidden_tests_dir` against the episode repo without copying them into it.

Quality score (0-5):

```
quality_score = 0                                      if integrity fails
              = 2 * visible_pass_ratio + 3 * hidden_pass_ratio   otherwise
verdict = pass  iff integrity ok AND visible tests pass AND hidden tests pass
```

A passing episode therefore has `quality_score == 5.0` and `verdict == pass`. For unittest-style output, the pass ratio is 1.0 on exit 0 and otherwise `(tests_run - failures - errors - unexpected_successes) / tests_run` (or 0 when unparsable/timed out). For custom commands, exit 0 means ratio 1.0 and failure means 0.0. Partial credit is reported; only full score counts as pass.

## Metrics

Written to `summary.json` under `runs/<run_id>/`:

| Metric | Definition |
| --- | --- |
| `Q` | Mean `quality_score` over executed episodes with a score (0-5; max `Q_max=5`). |
| `pass_rate` | Fraction of executed episodes with `passed == true`. |
| `pass^k` (alias `pass_pow_k`) | Fraction of selected tasks for which **all k repeats** passed, with `k = repeats` (default 8). Skipped or failed repeats make the task fail. |
| `p50_s` / `p95_s` | Percentiles of per-episode `dsh` wall duration in seconds over executed episodes (includes timeouts). Linear interpolation. |
| `dhr_T` | Deadline Hit Rate at `T`: fraction of executed episodes that finished without timeout within `T` seconds. `T` defaults to the configured per-episode timeout (120 s); hits/total are also reported. |
| `makespan_s` | End-to-end wall time of the run in seconds (setup + episodes + verification), bounded by the global wall cap. |

Also included: `pass_rate` per task, per-task quality mean, timeout counts, integrity violations, `total_dsh_s`, and `counts` for planned/executed/skipped/passed episodes.

## Quality-first gate

`summary.json.quality_gate` contains `passed`, `failed_tasks`, `incomplete_episodes`, and criteria. The gate requires all planned episodes to execute without wall-cap skips and pass integrity, visible tests, hidden tests, timeout, exit-code, and full-quality checks. When the gate fails, treat speed numbers as diagnostic only. The gate intentionally does not include cost or compliance criteria.

## Usage

```bash
cd /home/mch/ai_hub

# Built-in end-to-end selftest (temporary manifest/tasks in /tmp, fake dsh, no real model calls)
python3 ops/aihub-benchmark/run_benchmark.py --selftest

# Validate the 3FS manifest and print the 64-episode plan (no writes)
python3 ops/aihub-benchmark/run_benchmark.py --dry-run

# Full baseline: 64 distinct tasks x 1 repeat = 64 episodes, 120 s per episode, 1800 s wall cap
python3 ops/aihub-benchmark/run_benchmark.py

# Explicit data root / env var, subset of tasks, lower cap
AIHUB_BENCHMARK_DATA=/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1 \
  python3 ops/aihub-benchmark/run_benchmark.py --tasks task-01,task-02 --repeats 2 --max-wall-seconds 300

# Standalone verifier on one episode
python3 ops/aihub-benchmark/verify.py \
  --data-dir /hf3fs-jd/data/tmp/aihub-benchmark-30min-v1 \
  --task-id task-01 \
  --episode-dir /hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/runs/<run_id>/task-01/rep-01
```

Useful runner flags: `--repeats`, `--max-wall-seconds` (clamped to manifest cap and 1800 s), `--tasks`, `--run-id`, `--episode-timeout`, `--test-timeout`, `--dsh-bin`, `--profile`, `--dry-run`, `--selftest`.

Runner exit codes:

- `0`: all planned episodes executed (quality gate may still be false; inspect `summary.json`).
- `1`: incomplete or errored run (wall-cap skips, verification/setup errors).
- `2`: manifest, configuration, or dependency error.

## Results and artifacts

- `results.jsonl`: one record per planned episode (including skipped episodes). Contains task/rep, status, duration, timeout, exit code, passed, quality score, verdict, integrity fields, changed files, protected/disallowed changes, and verification error.
- `summary.json`: metrics, counts, per-task stats, quality gate, wall-cap status.
- `runs/<run_id>/run-meta.json` and episode `run-meta.json`: monotonic start/end, wall durations, command, timeout, exit code, prompt hash, git head, stdout/stderr byte counts.
- Raw evidence per episode: `stdout.ndjson` (raw `dsh --json` stdout), `stderr.log`, test logs, `baseline.json`, and `verify.json`.

## Selftest coverage

`run_benchmark.py --selftest` creates a temporary manifest and tasks in `/tmp`, a fake `dsh` executable, and exercises:

- fresh repo copy + single-commit git repo + prompt via stdin + exact `--profile headless --json -` argv;
- passing visible/hidden tests with allowed-path edits (quality 5.0, gate pass, pass^k 1.0);
- protected-path tampering and stray files despite passing tests (integrity violation, quality 0.0, verdict fail);
- per-episode timeout kill and recording;
- global wall cap partial run, skipped episode records, and makespan bound;
- dry-run manifest validation.

The selftest removes its temporary data and passes with `SELFTEST PASSED`.

## Limitations

- **Fast regression baseline, not a full statistical SOTA gate**: 64 distinct tasks x 1 repeat (64 episodes) improves task coverage but gives one run per task (no within-task pass^k/variance); do not use it alone for SOTA claims. A full statistical benchmark needs repeats per task and variance analysis; the fast benchmark can be extended with a separate reliability track.
- **Fixed baseline scope**: only DSH headless/deepseek-flash is measured; the runner does not provision or verify the served model beyond the `headless` profile configuration and recorded manifest metadata.
- **Sequential single-machine run**: latency metrics include machine load and model serving noise; p50/p95 with 64 episodes are approximate.
- **Wall-cap truncation**: if 30 minutes is reached, remaining episodes are marked skipped and the run is partial (`status=partial_wall_cap`, exit 1); metrics exclude skipped episodes.
- **Test-fixture quality**: verifier quality is bounded by the visible/hidden tests provided for each task. The 2/3 weighting is a deliberate heuristic, not a calibrated score.
- **No sandbox hardening**: episodes run with the invoking user's OS permissions; tasks and hidden tests are trusted benchmark data under the 3FS data root. No secrets are stored in the repo or run metadata.
- **No cost/compliance gating**: cost and compliance are out of scope for this harness by design.

## No task data in GitLab

The repository contains only `ops/aihub-benchmark/run_benchmark.py`, `ops/aihub-benchmark/verify.py`, and `ops/aihub-benchmark/README.md`. The manifest, fixtures, prompts, hidden tests, and all run artifacts live under the data root (`/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/` by default, overridable with `--data-dir` or `AIHUB_BENCHMARK_DATA`).

## DSH full-run result (2026-12-18, run `baseline-64-20261218`)

All 64 planned episodes executed (64/64); 63/64 passed quality gate (98.44%); makespan **1685.517s** (~28.09 min) within the 1800s cap; total DSH 1585.414s; Q 4.995/5; p50 16.33s; p95 72.125s; DHR(120s)=100%; 0 timeouts, 0 skipped, 0 integrity violations. The original full run flagged one failure, `migration-04` (visible 4/4, hidden 8/9; hidden `test_source_declares_new_names` required literal `SERVICE_HOST` in source, while DSH used dynamic `f"SERVICE_{name}"` and passed all behavioral tests; quality 4.67). Root-cause review: the prompt required behavioral migration, not literal source tokens; the white-box assertion was an overly strict hidden-test defect. The assertion was removed, dataset revalidated 64/64, and a targeted rerun of migration-04 (`migration-04-fix-20261218`) passed the quality gate (Q 5.0, DSH 15.829s, makespan 17.189s). The original full-run record (`runs/baseline-64-20261218/`, 63/64, quality gate failed) is retained; a fresh full 64-task run after the test fix was not executed. Per-category original run: all categories 8/8 except migration 7/8. Earlier 8-task seed pilot: 8/8 pass, 147.775s; sample pilot: 8/8 pass, 156.908s. Reports: `baseline-64-report.md/.json`.

## Six-arm parallel mode (`run_sixarm.py`)

Runs six arms concurrently (pi, opencode, claude-code, dsh, codex, antigravity) on the same 64-task manifest. Each arm runs every task x1; per-arm worker pool (default 4, up to 24 concurrent episodes); fresh git repo per episode; per-episode timeout 120s; global wall cap 1800s; independent `verify.py` checks visible/hidden tests, protected paths, allowed paths; model `modelhub/deepseek-flash`, effort max for five arms and high for antigravity (agy rejects max for deepseek-flash); no cost/compliance gate. Harness binaries/configs are local prerequisites (pi 1.6.0, opencode 2.5.1, claude-code 2.1.330, dsh 0.3.0-rc.2, codex 0.179.0, agy 1.6.0); API key is read at runtime and never written to logs/summary.

Command: `python3 ops/aihub-benchmark/run_sixarm.py --workers-per-arm 4 --max-wall-seconds 1800 --run-id sixarm-parallel-20261218` (results under 3FS `runs/<run_id>/`).

Actual full run (2026-12-18, `sixarm-parallel-20261218`): 384/384 episodes executed; 380/384 passed (98.96%); total wall 733.559s (12.23 min); per-arm pass: pi 64/64, opencode 63/64, claude-code 63/64, dsh 63/64, codex 63/64, antigravity 64/64; failures: opencode/claude-code json-to-env hidden tests failed (quality 4.5), dsh algorithm-04 timeout 120s + visible/hidden failed (quality 0.86), codex migration-08 timeout 120s (verifier passed, quality 5.0; timeout counts failure). Arm p50/p95 (s): pi 6.443/12.043, opencode 8.353/12.271, claude-code 7.552/12.371, dsh 18.042/45.538, codex 37.169/85.162, antigravity 8.022/17.553. Per-arm makespan from earliest start to latest end: pi 137.378, opencode 164.181, claude-code 156.232, dsh 379.429, codex 731.468, antigravity 174.211. Single run per task, small synthetic tasks, one model/config; not a statistical ranking.

## Cross-validation vs harness.html v032 (2026-12-18)

See `CROSS_VALIDATION.md` and public page aihub/architecture/benchmark/sixarm/crossvalidation/index.html. Raw reference stats (`sixarm-k2-stats.json`) and AIHub `results.jsonl` were both re-verified. Rankings differ because task sets (24 hard Terminal-Bench multi-step vs 64 small synthetic), protocols (Collab16 multi-agent team vs single-shot CLI), timeout/penalty/metrics (1800s job reward/penalty vs 120s strict episode + quality 0-5 + harness-only p50/p95), harness version drift (opencode 2.3.2 vs 2.5.1; dsh 0.2.2-rc.5 vs 0.3.0-rc.2), measurement artifacts (json-to-env hidden-test comment-line bug fixed; codex per-episode CODEX_HOME plugin sync), and statistical fragility (reference n=24 k=2 cannot rank; AIHub n=64 k=1 four-way tie). Do not treat AIHub six-arm results and harness.html v032 as contradictory or directly comparable; neither supports a ranking.

Smoke tier validation (2026-12-18, run `tier-smoke-20261218`): 8/8 passed, Q 5.0, makespan 149.469s (~2.49 min), p50 14.643s, p95 26.402s, 0 timeout/skip.

## DSH hard baseline (2026-12-19)

Run `dsh-hard-baseline-k2-20261219-final` (DSH 0.3.0-rc.4, profile headless, modelhub/deepseek-flash reasoning max; `run_sixarm.py --arms dsh --tier hard --workers-per-arm 8`): 24 tasks x k=2 = 48 episodes, 8 parallel workers; 44/48 passed (91.67%); quality mean 4.7604; total wall 1182.022s (19.70 min); p50 141.519s; p95 370.928s; 0 timeouts/errors; strict quality gate false (4 failed episodes). Failures: cli-tool-hard-02 x2 (hidden tests failed, quality 4.25), cli-tool-hard-03 x2 (visible+hidden failed, quality 0.0). Observed pass rate is above the 40-80% calibration target; retune harder before ranking. Note: run_sixarm.py HOME path now includes repeat (fixed concurrency bug); earlier run-ids invalid/aborted. Reports in 3FS hard root hard-baseline-k2-report.md/.json.

## Four-tier runtime update (2026-12-19)

Tiers are now 3m / 10m / 30m / 100m (DSH single-arm sequential target runtimes). See `TIERS.md` and `tiers.json`; old smoke/fast/hard/sota mapping is documented there. Hard 24-task pack is included in 100m (88 tasks total) with k=1; historical hard k=2 report remains.

## Four-tier runtime update (2026-12-19)

3m/10m/30m/100m tiers are wired. 100m composite root /hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/ (88 tasks = fast 64 + hard 24; manifest repeats=1, timeout=1800, cap=6000). Reference validation: 88/88 passed; fixtures failed as expected; protected unchanged; allowed scope only. 3m measured 149.469s; 10m calibrated ~578s (not full-run); 30m measured 1685.517s; 100m component sum 5651.8s (~94.2min), estimated makespan ~95–99min (not end-to-end run). Old hard 24-task pack included in 100m; historical hard k=2 baseline preserved.

## OpenWorker comparison (2026-12-19)

A (single-agent, same model/tasks): DSH 3m 8/8 Q5 149.469s vs OpenWorker A 8/8 Q5 130.454s; 30m DSH 63/64 Q4.995 1685.517s vs OpenWorker A 63/64 Q4.995 1193.255s. B (OpenWorker native Agent Teams, 4-task subset of 3m, 600s/episode, 3 of 4 tasks run concurrently): 4/4 Q5, durations 154.643/168.044/182.299/121.105s (sum 626.091s; same subset DSH 70.219s, OpenWorker A 61.261s). Protocol details, caveats and failures: ops/aihub-benchmark/OPENWORKER_COMPARISON.md; data/run artifacts in 3FS fast root (openworker-*-20261219) and openworker-comparison-report.md/.json. Shims: owteams_shim.py (A), owteams_team_shim.py (B); ModelHub max proxy at /hf3fs-jd/data/tmp/aihub-openworker-20261218/modelhub-max-proxy.py.

## Harness-of-harnesses MVP (2026-12-19)

`harness_mesh_mvp.py` implements the minimal master orchestrator: modes `baseline` (one DSH session with all tasks) and `mesh` (master + concurrent DSH child sessions), isolated fixture repos, independent benchmark verifier, and summary JSON. Concrete 3m 8-task comparison: DSH single-session baseline 247.92s vs master+8 child sessions 88.146s (2.81x), both 8/8 Q5.0; gaps and full table in `ops/aihub-benchmark/MESH_MVP.md` and 3FS `mesh-mvp-report-20261219.md/.json`.

LLM planner/supervisor MVP (2026-12-19): `harness_mesh_llm.py` uses real LLM task decomposition (`llm-mesh` mode) and LLM post-completion supervision with retry; 3m 8-task example: baseline 247.92s vs LLM mesh 186.896s (1.33x), both 8/8 Q5.0; fixed-plan ablation 88.146s. See MESH_MVP.md and 3FS mesh-mvp-report-20261219.md/.json.
