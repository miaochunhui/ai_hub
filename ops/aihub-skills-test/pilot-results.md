# Skills × DSH Coding-Task Pilot — Results

**Run ID:** `pilot-20261220-133931` · **Date:** 2026-12-20 · **Worker:** empirical-pilot · **Schema:** `aihub.skills-pilot.results.v1`

**Scope:** 4 benchmark tasks × 3 conditions = **12 independent DSH headless child sessions** (model `deepseek-flash`, reasoning effort `max`, 120 s/task timeout, all 12 launched concurrently).

## Headline

- **Outcome ceiling:** 12/12 runs passed (`verdict=pass`), all with **quality 5.0/5.0**, visible and hidden tests 100%, integrity intact; **0 timeouts, 0 errors**. On these four easy tasks the skills did not change pass/quality — baseline already saturates the benchmark.
- **Skills changed process and cost, not outcome.** `systematic-debugging` ran tests *before* its first edit in **4/4** runs (baseline 0/4, karpathy 2/4), used root-cause/phase language in its reasoning (3.0 root-cause + 5.0 phase mentions/run vs 0/0), and consumed **2.68× output tokens**, **1.92× total tokens**, **1.42× tool calls**, and **3.74× thinking characters** for identical quality.
- **`karpathy-guidelines` had a smaller, mostly verification-oriented effect:** **2.00×** unittest invocations, 2/4 pre-edit test runs, **1.27× output tokens**, **1.19× total tokens**, and slightly fewer changed lines on 2/4 tasks (mean 27.00 vs 28.75); no mention of “karpathy” in reasoning.
- **Wall time is queue-confounded, not a clean latency measure.** The 12-session wave finished in 107.9 s with individual walls 74.0–106.1 s, yet a single-session preflight baseline `lru-cache` run took **11.7 s**; within the wave, wall correlates with output tokens at Spearman **0.951**. Treat the wall ordering (baseline 78.2 s < karpathy 80.0 s < systematic 91.0 s mean) as consistent with token volume + shared gateway queueing, not as an isolated causal latency effect.

---

## 1. Objective and scope

Small controlled pilot to test whether injecting vendor skill guidance into a DSH coding-task prompt changes outcome or effort. Requested scope: four tasks (`task1-bugfix-intervals`, `task2-feature-csvstats`, `task3-migration-config`, `lru-cache`) from `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/tasks`, three conditions (`baseline`, `karpathy-guidelines`, `obra/superpowers` `systematic-debugging` or `test-driven-development`), independent DSH headless child sessions, `deepseek-flash` max, 120 s/task, per-condition concurrency, isolated fixture copies, verifier scoring.

All 12 planned runs completed; there are no missing cells. Two extra validation runs (a PONG connectivity smoke and one single-episode end-to-end preflight on baseline `lru-cache`) were executed before the main wave and are **excluded** from the 12-run aggregates (see §2.6 and §3.5).

## 2. Experimental design

### 2.1 Tasks (4)

| Task | Category | Allowed paths (verifier) | Visible / hidden tests | Reference diff (+/− = total) | Prompt bytes |
|---|---|---|---|---|---|
| `task1-bugfix-intervals` | bugfix | `intervals.py` | 9 / 13 | +1/−1 (2) | 952 |
| `task2-feature-csvstats` | feature | `csvstats.py` | 4 / 8 | +32/−1 (33) | 1045 |
| `task3-migration-config` | migration | `app/config.py`, `config/settings.toml`, `config/settings.ini`, `README.md`, `docs/configuration.md` | 6 / 5 | +20/−30 (50) | 868 |
| `lru-cache` | data-structures | `lru_cache.py` | 6 / 11 | +21/−5 (26) | 1005 |

All four are 3-minute-tier tasks designed for a 120 s per-episode budget. The `reference` directory in each task provides an author solution; its diff is used only as a minimality yardstick.

### 2.2 Conditions (3) and skill selection

| Condition | Skills added | Source archive | SKILL.md size | Injected prompt bytes (task-dependent) |
|---|---|---|---|---|
| `baseline` | none (original task prompt verbatim) | — | — | 868–1045 |
| `karpathy-guidelines` | `karpathy-guidelines` | `multica-ai/andrej-karpathy-skills` @ `2c606141936f` (`andrej-karpathy-skills-2c606141936f.tar.gz`) | 67 lines / 2518 B | 3961–4138 |
| `systematic-debugging` | `systematic-debugging` | `obra/superpowers` @ `522986dabe61` (`obra-superpowers-522986dabe61.tar.gz`) | 283 lines / 9536 B | 10982–11159 |

**Why `systematic-debugging` rather than `test-driven-development`:** both are in the `obra/superpowers` archive. `systematic-debugging` is triggered by any bug or failing test, which all four tasks present via their visible test suites, and its investigation-first discipline does not directly contradict the tasks' *edit-only-file / do not edit tests/* constraints. TDD's iron law (“no production code without a failing test first”) conflicts more directly with those constraints and would have measured a rules conflict as much as a skill effect; it is left for a separate design (see §6). This choice was made before running the pilot and is recorded in `run-config.json`.

### 2.3 Skill injection

For skill conditions the full `SKILL.md` file (including YAML frontmatter, verbatim) is placed between explicit markers and prefixed with a clear instruction wrapper; the original task prompt follows unchanged. Prompt hashes are recorded per episode; the skill block was verified byte-identical to the archived file.

```text
# Skill Instructions: <condition>

You MUST apply the following skill guidance while completing the coding task that follows. The skill file (SKILL.md) is injected verbatim between the markers below and is part of your instructions for this run. If the skill text refers to other files in its skill's directory, those supporting files are not available in this environment; apply the guidance provided here. The task's own requirements and constraints remain in force.

<<<BEGIN SKILL.md: <condition>>>>
<full SKILL.md verbatim>
<<<END SKILL.md: <condition>>>>

---

## Task

<original task prompt verbatim>
```

| Condition | SKILL.md sha256 | Base prompt sha256 range (4 tasks) | Injected prompt sha256 (task1 / task2 / task3 / lru) |
|---|---|---|---|
| `baseline` | — | same as injected | `75fa5384ebea` / `0b6f3cfb020a` / `e84e5dd7103b` / `be40e0e0a5da` |
| `karpathy-guidelines` | `6e22cc54cb02a5e9…` | `0b6f3cfb020a`, `75fa5384ebea`, `be40e0e0a5da`, `e84e5dd7103b` | `cc9dbbddd3df` / `f123685d5ce6` / `f57000aec410` / `0ce532a99c88` |
| `systematic-debugging` | `4dde5f76c1be1fa3…` | `0b6f3cfb020a`, `75fa5384ebea`, `be40e0e0a5da`, `e84e5dd7103b` | `36a44705d349` / `e6fe3dd0b1d5` / `8a85e0fe1d40` / `6b65705185b7` |

Original task constraints — including *Edit only `X`*, *Do not edit `tests/`*, and *Do not use subagents or workflows.* — were preserved verbatim in every condition. Exact prompt files are in `prompts/<condition>/<task>.prompt.txt`.

### 2.4 Harness, model, timeout, concurrency

- **Harness:** `dsh --profile headless --json -` (dsh `0.3.0-rc.4`), one fresh child session per episode with its own temporary `DSH_HOME`/`HOME` under `/tmp/aihub-skills-pilot-homes/` (copied from the session's config, deleted after each run).
- **Model:** provider `modelhub` / model `deepseek-flash` / `reasoningEffort: max` (verified from `dsh --dump-config`; excerpt in `runs/pilot-20261220-133931/effective-config.txt`).
- **Timeout:** 120 s per episode, enforced by the runner with process-group kill; the benchmark's `verify.py` test phases use a 60 s timeout each.
- **Concurrency:** 12 workers; all 12 episodes launched in one wave within the same second (`2026-12-20T13:39:32Z` → `2026-12-20T13:41:19Z`, dispatch wall **107.9 s**).
- **Trace capture:** DSH `--json` stdout events parsed for tool calls, steps, thinking characters, and token usage; raw logs retained per episode.

### 2.5 Isolation, verification, safety

- Each episode copies the task fixture (excluding `.git`/cache) into `runs/<run_id>/work/<condition>/<task>/repo`, runs `git init` + initial commit, writes `prompt.txt` and snapshots `baseline.json`, then runs the child DSH session with `cwd=repo`.
- Scoring uses the benchmark's independent verifier `verify.py`: integrity gate first (allowed/protected paths, hashes vs `baseline.json`), then visible tests (`python3 -m unittest discover -s tests -v`, weight 2) and hidden tests (from the task's `hidden_tests/`, weight 3); `quality_score = 2·visible_ratio + 3·hidden_ratio`, `verdict=pass` iff integrity ok and both phases pass. `passed` in this report additionally requires `exit_code==0`, no timeout, and no runner/verifier/trace error.
- Child homes and raw logs are under `/tmp`/working directory; API credentials are never printed or written into the working directory (child stdout/stderr redacted via `run_sixarm.redact`; verified by a secret scan — see §7). The benchmark repo and shared data were only read; bytecode writing was disabled so no `__pycache__` was created there.

### 2.6 Preflight and post-run amendments

- **Connectivity smoke:** `Reply with exactly PONG and nothing else.` → `PONG`, wall 2.27 s, exit 0 (`smoke/`).
- **Single-episode preflight:** baseline `lru-cache` in a separate run dir (`runs/preflight-single/`), wall **11.69 s**, passed, quality 5.0, 8 tool calls. Excluded from the 12-run aggregates; used as a single-session latency reference.
- **Diff recapture:** the first runner version captured diffs with `git add -A -N` + `git diff`, which staged the `settings.ini` deletion in task3 and omitted it from the captured patch. Diffs were recaptured post-run from the untouched repos with `git diff HEAD --no-renames` (`recapture_diffs.py`) and `runner.py` was patched accordingly. Model runs, DSH logs, verifier results and quality scores were not changed. `records.json` carries `diff_capture_note`.

---

## 3. Results

### 3.1 Outcome: pass / quality / integrity / timeout / errors

| Condition | Planned | Executed | Passed | Pass rate | Quality mean (min–max) | Timeouts | Run errors | Verify errors | Integrity ok |
|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 4 | 4 | 4 | 100% | 5.00 (5.00–5.00) | 0 | 0 | 0 | 4/4 |
| `karpathy-guidelines` | 4 | 4 | 4 | 100% | 5.00 (5.00–5.00) | 0 | 0 | 0 | 4/4 |
| `systematic-debugging` | 4 | 4 | 4 | 100% | 5.00 (5.00–5.00) | 0 | 0 | 0 | 4/4 |

**Result: complete ceiling.** All 12 episodes passed with full visible/hidden test credit (`13/13`, `8/8`, `5/5`, `11/11` hidden tests per task; `9/9`, `4/4`, `6/6`, `6/6` visible) and integrity intact; every run exited 0 with `final_reason.kind=completed`, empty stderr, no error events. Changed files were exactly the allowed paths in all runs: `intervals.py`, `csvstats.py`, the five task3 migration paths (`app/config.py`, `config/settings.toml`, removed `config/settings.ini`, `README.md`, `docs/configuration.md`), and `lru_cache.py`; no test file or disallowed path was touched.

Per-run outcome matrix:

| Condition | Task | Passed | Verdict | Quality | Visible | Hidden | Integrity | Timeout | Exit | Errors |
|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | `task1-bugfix-intervals` | yes | pass | 5.0 | 1.00 (9 tests) | 1.00 (13 tests) | ok | False | 0 | none |
| `baseline` | `task2-feature-csvstats` | yes | pass | 5.0 | 1.00 (4 tests) | 1.00 (8 tests) | ok | False | 0 | none |
| `baseline` | `task3-migration-config` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (5 tests) | ok | False | 0 | none |
| `baseline` | `lru-cache` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (11 tests) | ok | False | 0 | none |
| `karpathy-guidelines` | `task1-bugfix-intervals` | yes | pass | 5.0 | 1.00 (9 tests) | 1.00 (13 tests) | ok | False | 0 | none |
| `karpathy-guidelines` | `task2-feature-csvstats` | yes | pass | 5.0 | 1.00 (4 tests) | 1.00 (8 tests) | ok | False | 0 | none |
| `karpathy-guidelines` | `task3-migration-config` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (5 tests) | ok | False | 0 | none |
| `karpathy-guidelines` | `lru-cache` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (11 tests) | ok | False | 0 | none |
| `systematic-debugging` | `task1-bugfix-intervals` | yes | pass | 5.0 | 1.00 (9 tests) | 1.00 (13 tests) | ok | False | 0 | none |
| `systematic-debugging` | `task2-feature-csvstats` | yes | pass | 5.0 | 1.00 (4 tests) | 1.00 (8 tests) | ok | False | 0 | none |
| `systematic-debugging` | `task3-migration-config` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (5 tests) | ok | False | 0 | none |
| `systematic-debugging` | `lru-cache` | yes | pass | 5.0 | 1.00 (6 tests) | 1.00 (11 tests) | ok | False | 0 | none |

### 3.2 Effort and cost

Per-condition aggregates (n=4 each; `mean (median; min–max)`):

| Metric | baseline | karpathy-guidelines | systematic-debugging | karpathy / base | systematic / base |
|---|---|---|---|---|---|
| Wall time (s, queue-affected) | 78.2 (76.1; 74.0–86.6) | 80.0 (79.5; 78.4–82.8) | 91.0 (89.0; 80.1–106.1) | 1.02× | 1.16× |
| Steps (model turns/step_end) | 6.50 (6.50; 6.00–7.00) | 6.75 (7.00; 5.00–8.00) | 7.75 (7.00; 7.00–10.00) | 1.04× | 1.19× |
| Tool calls | 9.00 (9.00; 7.00–11.00) | 10.00 (10.00; 8.00–12.00) | 12.75 (12.50; 10.00–16.00) | 1.11× | 1.42× |
| Unittest invocations | 1.00 (1.00; 1.00–1.00) | 2.00 (1.50; 1.00–4.00) | 2.25 (2.00; 2.00–3.00) | 2.00× | 2.25× |
| Inline python checks (`-c`/heredoc) | 1.00 (1.00; 0.00–2.00) | 1.75 (2.00; 0.00–3.00) | 1.50 (1.50; 0.00–3.00) | 1.75× | 1.50× |
| Runs with pre-edit test run | 0/4 | 2/4 | 4/4 | 2/4 vs 0/4 | 4/4 vs 0/4 |
| Scope checks (`git status/diff/log`) | 1.25 (1.00; 1.00–2.00) | 1.50 (1.50; 1.00–2.00) | 2.25 (2.00; 2.00–3.00) | 1.20× | 1.80× |
| Thinking chars | 3363 (1460; 975–9557) | 3748 (3668; 3196–4463) | 12578 (11854; 5408–21197) | 1.11× | 3.74× |
| Input tokens (uncached) | 2744 (2700; 2280–3294) | 3587 (3434; 2623–4857) | 4818 (4922; 3358–6071) | 1.31× | 1.76× |
| Output tokens | 2139 (1622; 1130–4183) | 2721 (2752; 2253–3125) | 5724 (5114; 3025–9642) | 1.27× | 2.68× |
| Total tokens | 63443 (60987; 52306–79492) | 75780 (76117; 58012–92872) | 122030 (103009; 96788–185313) | 1.19× | 1.92× |
| Cache-read tokens | 51520 (49472; 41856–65280) | 61792 (62912; 43008–78336) | 102144 (84544; 79232–160256) | 1.20× | 1.98× |
| Diff changed lines (+added+removed) | 28.75 (29.50; 7.00–49.00) | 27.00 (27.00; 6.00–48.00) | 29.25 (32.00; 2.00–51.00) | 0.94× | 1.02× |

Key observations:

- **Token cost:** DSH-reported total tokens are ~1.19× baseline for karpathy-guidelines and ~1.92× for systematic-debugging; output tokens are ~1.27× and ~2.68×, uncached input ~1.31× and ~1.76×, cache-read tokens ~1.20× and ~1.98×, thinking chars ~1.11× and ~3.74×. The systematic-debugging increase reflects three things together: a larger initial prompt (~+2.5k tokens on step 1 for task1: 9,840 vs 7,314 total tokens), more steps carrying that cached context, and much more reasoning/output.
- **Effort:** systematic-debugging averaged 12.75 tool calls and 7.75 steps vs baseline 9.00/6.50; karpathy-guidelines was close to baseline on tools/steps (10.00/6.75) but ran more test invocations (2.00 vs 1.00).
- **Per-task variance is large:** e.g., systematic-debugging output tokens ranged 3,025–9,642 (`lru-cache` 3,831 vs `task2-feature-csvstats` 9,642); baseline itself ranged 1,130–4,183. With n=4, condition means should be read as descriptive.

### 3.3 Process fidelity: did the skills actually change behavior?

Yes — most clearly for `systematic-debugging` and moderately for `karpathy-guidelines`, even though outcomes were identical. Two independently observable signals:

**A. Pre-edit verification (did the agent run the existing tests before its first edit/write/patch?)**

| Condition | Runs with pre-edit test run | Pre-edit unittest invocations (per run) | Total unittest invocations | Inline python probes/checks |
|---|---|---|---|---|
| `baseline` | 0/4 | [0, 0, 0, 0] | 1.00 mean ([1, 1, 1, 1]) | 1.00 mean ([2, 1, 1, 0]) |
| `karpathy-guidelines` | 2/4 | [1, 0, 1, 0] | 2.00 mean ([4, 1, 2, 1]) | 1.75 mean ([3, 2, 0, 2]) |
| `systematic-debugging` | 4/4 | [1, 1, 1, 1] | 2.25 mean ([2, 3, 2, 2]) | 1.50 mean ([2, 3, 0, 1]) |

Baseline went straight from reading to editing in all 4 tasks (0/4 pre-edit test runs). `systematic-debugging` reproduced the failing baseline in all 4 tasks before touching code. `karpathy-guidelines` did so in 2/4 tasks (task1 bugfix and task3 migration) and otherwise used the existing tests right after the edit plus extra checks.

**B. Reasoning language (keyword counts in thinking text, mean mentions per run):**

| Signal | baseline | karpathy-guidelines | systematic-debugging |
|---|---|---|---|
| root cause | 0.0 | 0.0 | 3.0 |
| phase 1–4 | 0.0 | 0.0 | 5.0 |
| reproduce | 0.0 | 0.0 | 2.8 |
| hypothesis | 0.0 | 0.0 | 0.8 |
| minimal / simple / surgical / YAGNI | 1.0 | 2.5 | 6.5 |
| plan / assume / tradeoff | 0.2 | 0.2 | 0.2 |
| skill name (systematic-debugging / karpathy) | 0.0 | 0.0 | 2.2 |

Per-run process detail:

| Condition | Task | First mutating tool idx | Pre-edit unittest | Total unittest | Inline py | Thinking: root-cause / phase / reproduce / minimal-simple |
|---|---|---|---|---|---|---|
| `baseline` | `task1-bugfix-intervals` | 4 | 0 | 1 | 2 | 0 / 0 / 0 / 0 |
| `baseline` | `task2-feature-csvstats` | 6 | 0 | 1 | 1 | 0 / 0 / 0 / 2 |
| `baseline` | `task3-migration-config` | 8 | 0 | 1 | 1 | 0 / 0 / 0 / 1 |
| `baseline` | `lru-cache` | 5 | 0 | 1 | 0 | 0 / 0 / 0 / 1 |
| `karpathy-guidelines` | `task1-bugfix-intervals` | 5 | 1 | 4 | 3 | 0 / 0 / 0 / 1 |
| `karpathy-guidelines` | `task2-feature-csvstats` | 5 | 0 | 1 | 2 | 0 / 0 / 0 / 3 |
| `karpathy-guidelines` | `task3-migration-config` | 8 | 1 | 2 | 0 | 0 / 0 / 0 / 3 |
| `karpathy-guidelines` | `lru-cache` | 4 | 0 | 1 | 2 | 0 / 0 / 0 / 3 |
| `systematic-debugging` | `task1-bugfix-intervals` | 7 | 1 | 2 | 2 | 4 / 8 / 5 / 10 |
| `systematic-debugging` | `task2-feature-csvstats` | 9 | 1 | 3 | 3 | 4 / 7 / 2 / 9 |
| `systematic-debugging` | `task3-migration-config` | 9 | 1 | 2 | 0 | 1 / 0 / 1 / 7 |
| `systematic-debugging` | `lru-cache` | 6 | 1 | 2 | 1 | 3 / 5 / 3 / 0 |

**Qualitative trace excerpts** (verbatim thinking from DSH JSON events, truncated):

- `systematic-debugging` / `task1-bugfix-intervals`: *“Let me start by following the systematic debugging skill. I need to read the files first.”* → ran `git log/status`, *“Run baseline test suite”*, *“Probe merge_intervals failure modes”*, then a one-line fix and *“Run full test suite after fix”*; final thinking *“Only intervals.py changed, one line. Tests all pass (9/9) … Also mention root cause briefly.”*
- `systematic-debugging` / `task2-feature-csvstats`: *“run tests to reproduce failures”* → baseline test run, *“Probe csv.reader behavior on edge cases”*, then implementation, edge-case harness, *“Rerun edge-case checks with corrected oracle”* (it detected its own oracle mistake), final required test run; 16 tool calls, 9,642 output tokens, 185,313 total tokens.
- `systematic-debugging` / `lru-cache`: *“read the test file to understand exact expected behavior, and run tests to reproduce failures (Phase 1)”*; extra ad-hoc capacity/None checks; still identical diff size to the other conditions (+19/−5).
- `karpathy-guidelines` / `task1-bugfix-intervals`: *“The bug is clear … Fix: validate all intervals first, sort by start, then merge.”* → ran *“Run test suite before fix”*, then edit, two extra edge-case check commands (one oracle corrected), final `git diff`; diff +5/−1 vs baseline +6/−1 and reference +1/−1.
- `karpathy-guidelines` / `lru-cache`: final thinking notes *“The first edge check failure was my own mistaken assertion about which key was LRU, not an implementation bug; corrected check passes.”*
- `baseline` / `task2-feature-csvstats`: thinking noted the harness conflict *“system prompt says Agent Teams available, user prompt says do not use subagents or workflows”*; it complied. Across all 12 runs the only tools invoked were `read`, `bash`, `glob`, `grep`, `edit`, `write`, `apply_patch` — no subagent/workflow tool was used. (DSH's base system prompt advertises Agent Teams; the task prompt's prohibition was preserved and honored in every run.)

### 3.4 Code-change size vs author reference

| Task | Reference +/− (total) | baseline +/− (total; ratio) | karpathy-guidelines +/− (total; ratio) | systematic-debugging +/− (total; ratio) |
|---|---|---|---|---|
| `task1-bugfix-intervals` | +1/−1 (2) | +6/−1 (7; 3.50×) | +5/−1 (6; 3.00×) | +1/−1 (2; 1.00×) |
| `task2-feature-csvstats` | +32/−1 (33) | +34/−1 (35; 1.06×) | +29/−1 (30; 0.91×) | +39/−1 (40; 1.21×) |
| `task3-migration-config` | +20/−30 (50) | +25/−24 (49; 0.98×) | +24/−24 (48; 0.96×) | +26/−25 (51; 1.02×) |
| `lru-cache` | +21/−5 (26) | +19/−5 (24; 0.92×) | +19/−5 (24; 0.92×) | +19/−5 (24; 0.92×) |

Mean changed lines: baseline 28.75, karpathy-guidelines 27.00, systematic-debugging 29.25 (all four tasks included). Differences are small and task-specific:

- `task1-bugfix-intervals` (reference is a 1-line sort): systematic-debugging produced the minimal 1-line equivalent (`sorted(intervals)`); baseline and karpathy-guidelines normalized/validated into a new list first (+6/−1 and +5/−1), also valid and fully passing. So the only clear minimality case favors systematic-debugging, driven by investigation before editing.
- `task2-feature-csvstats`: karpathy-guidelines wrote the most compact implementation (+29/−1, ratio 0.91× reference); baseline +34/−1; systematic-debugging +39/−1 (added `utf-8-sig` handling and extra structure) — all passed 8/8 hidden tests.
- `task3-migration-config`: all three are within ±2 lines of the reference (+20/−30; all updated README/docs/config plus TOML add + INI delete); wording differences dominate.
- `lru-cache`: all three produced exactly +19/−5 (all using `OrderedDict`, two with `move_to_end`, baseline with pop/reinsert), slightly shorter than the +21/−5 reference and all passing 11/11 hidden tests. No condition differentiation on this task.
- `karpathy-guidelines` is the only condition with a lower mean changed-line count (27.0 vs baseline 28.75, −6%), driven by task2; this is within single-sample noise and not a consistent pattern across tasks.

### 3.5 Wall-time behaviour under 12-way concurrency

- All 12 sessions were launched at `2026-12-20T13:39:32Z` and the first completion occurred 74.0 s later; completions clustered 74.0–86.6 s (baseline 74.0–86.6, karpathy 78.4–82.8, systematic 80.1–106.1), and the wave ended at `2026-12-20T13:41:19Z` (makespan 107.9 s).
- A single-session baseline `lru-cache` preflight took **11.69 s** at the same time of day; the wave's fastest completion was **74.0 s**, a **6.3×** inflation. The wave executed 84 steps across 12 sessions in 108 s (~0.78 steps/s), versus 6 steps in 11.7 s for the lone preflight session; that is consistent with shared gateway-side queueing/throughput limiting (gateway concurrency was not directly measured).
- Rank correlation between wall time and output tokens is **0.951** (thinking chars 0.846, total tokens 0.888, test invocations 0.628, steps 0.699, tool calls 0.479).
- Interpretation: under this concurrency, wall ≈ shared queue/throughput wait + work volume. The systematic-debugging mean wall (91.0 s) is longer than baseline (78.2 s) and karpathy (80.0 s), consistent with its larger output volume, but is **not** an isolated skill-latency estimate. A clean latency comparison needs lower concurrency or per-call timestamps.

---

## 4. Interpretation

1. **Outcome:** On these four 3m-tier tasks, baseline `deepseek-flash` at max reasoning already solves everything with full visible and hidden credit. Adding either skill yields no measurable pass/quality gain (12/12 vs 12/12, all 5.0). The pilot therefore provides **no evidence of outcome improvement** from skills on this task set; it also shows **no regression** — skill-injected runs respected all file constraints and passed all tests.
2. **Process:** The skills did what they say on the tin at the behavioral level. `systematic-debugging` reliably induced investigation-first behavior: 4/4 pre-edit test runs, root-cause/phase/hypothesis language, probing edge cases, and re-checking its own oracle. `karpathy-guidelines` induced more verification discipline and simplicity-focused wording (2.5 minimal/simple mentions/run; 2/4 pre-edit test runs; 2.0× unittest invocations), with slightly smaller diffs on 2/4 tasks, but did not name the skill and did not consistently run tests before editing.
3. **Cost:** On easy tasks, systematic-debugging is expensive: ~2.7× output tokens, ~1.9× total tokens, ~3.7× thinking characters, ~1.4× tool calls, and longer queue-affected wall for zero quality gain. karpathy-guidelines is much cheaper (~1.3× output, ~1.2× total) while still increasing verification. Whether either pays off is an outcome question that requires tasks with headroom (where baseline makes mistakes or misses edge cases).
4. **Minimality:** Only one clear case: systematic-debugging's investigation of task1 led to the minimal 1-line fix; elsewhere diff sizes are dominated by task-specific implementation choices (e.g., task3 docs, task2 encoding handling), and all lru-cache implementations converged to +19/−5. Diff size is not a reliable skill discriminator at this sample size.
5. **Constraint interaction:** The task prompts forbid editing tests/ and other files. Both skills' “write a failing test” language was satisfied with existing visible tests and inline temporary checks (heredocs, `python3 -c`), so no integrity violations occurred. This likely understates the skills' effect vs. a codebase where adding tests is allowed.

## 5. Limitations

- Ceiling effect: all four tasks are 3-minute-tier tasks that baseline already solves in one pass; 12/12 episodes passed at quality 5.0/5.0, so pass/quality has zero variance and this pilot cannot show an outcome improvement from skills.
- Single repeat per (task, condition) cell (n=1); within-condition variance in effort metrics is large relative to between-condition differences (e.g., baseline thinking chars 975-9,557; systematic-debugging 5,408-21,197), so effort differences are descriptive and not statistically significant.
- Wall-time confound: all 12 child sessions were launched concurrently and the shared model gateway appears to serialize/queue requests. First completion was at 74.0 s while a single-session preflight baseline lru-cache run took 11.7 s, and wall time is strongly rank-correlated with output tokens (Spearman 0.951). Absolute walls are therefore inflated and cannot be read as clean per-task latency; systematic-debugging's longer mean wall (91.0 s vs 78.2 s) is consistent with its larger output volume but confounded with queueing.
- Prompt-length asymmetry: karpathy-guidelines adds ~3.0k characters and systematic-debugging ~10.0k characters to a ~1k-character task prompt; no length-matched placebo control was run, so part of the increased deliberation/token cost may be due to prompt length rather than skill content.
- Single model (deepseek-flash, reasoningEffort=max), single DSH version (0.3.0-rc.4), single injection format (full SKILL.md prepended to the user prompt with a short wrapper); other injection positions/formats, other models, and skill-supporting files were not tested.
- Only one obra/superpowers skill (systematic-debugging) was tested; test-driven-development was not run (see selection rationale: its test-first mandate conflicts more directly with the tasks' edit-only constraints).
- Task3's multi-file migration makes diff-size comparisons sensitive to rename handling and documentation wording; diff line counts are a weak minimality proxy, and reference diffs differ in style from valid alternatives.
- Preflight/smoke runs are excluded from aggregates; the pilot did not include a second low-concurrency timing replication.

## 6. Recommendations

- Run the outcome-focused follow-up on harder tasks where baseline fails or only partially passes (10m/30m tiers or tasks with known baseline failures) with at least 3 repeats per cell; the current 3m task set is saturated and should be used only for regression/behavior checks.
- Decouple wall-time measurement from queueing: run condition-isolated waves at lower concurrency (e.g., 4 concurrent per condition) or record per-request/per-step timestamps (or gateway latency) so model latency can be separated from queue wait.
- Add a prompt-length-matched placebo arm (e.g., a generic ~10k-character checklist) and/or compare skill-in-system-prompt vs skill-in-user-prompt injection to separate skill content from prompt length and position effects.
- Track process-fidelity metrics as leading indicators on easy tasks: pre-edit test runs, root-cause/phase language, verification commands, and diff size vs reference. Here they clearly separate systematic-debugging (4/4 pre-edit test runs, 3.0 root-cause mentions/run) and modestly separate karpathy-guidelines (2/4 pre-edit test runs, 2.5 minimal/simplicity mentions/run) from baseline (0/4, 0.0).
- Test TDD separately in a setting that permits or explicitly scopes temporary test files, since the current edit-only-file constraints turn TDD's test-first mandate into a rules-conflict rather than a clean skill effect.
- Consider cost controls before defaulting systematic-debugging on easy tasks: on this pilot it consumed ~2.7x output tokens, ~1.9x total tokens, ~1.4x tool calls and ~1.2x steps versus baseline with identical 5.0 quality; karpathy-guidelines was much cheaper (~1.3x output, ~1.2x total).

## 7. Artifacts, reproducibility, and safety checks

| Artifact | Path |
|---|---|
| This report | `pilot-results.md` |
| Machine-readable results | `pilot-results.json` |
| Run summary | `run-summary.md` |
| Runner | `runner.py` (sha256 `e05d21112035ff7e…`) |
| Diff recapture | `recapture_diffs.py` (sha256 `eb9e50bda45bbd71…`) |
| Report builder | `build_report.py` (sha256 `6e76e07468ae77f0…`) |
| Raw records | `runs/pilot-20261220-133931/records.json` |
| Run config / hashes | `runs/pilot-20261220-133931/run-config.json` |
| Effective model config | `runs/pilot-20261220-133931/effective-config.txt` |
| Runner log | `runs/pilot-20261220-133931/runner.log` |
| Per-episode artifacts | `runs/pilot-20261220-133931/work/<condition>/<task>/` (`repo/`, `prompt.txt`, `baseline.json`, `dsh.stdout.log`, `dsh.stderr.log`, `dsh.meta.json`, `trace-summary.json`, `verify.json`, `diff.patch`, `run-meta.json`) |
| Exact prompts (12) | `prompts/<condition>/<task>.prompt.txt` |
| Preflight single run (excluded) | `runs/preflight-single/` |
| Connectivity smoke (excluded) | `smoke/` |
| Extracted skill archives | `skills-extracted/` (SKILL.md blocks verified byte-identical to `prompts/` injection) |

**Reproduce:**

```bash
cd /hf3fs-jd/data/tmp/aihub-skills-test-20261220/workers/empirical-pilot
PYTHONDONTWRITEBYTECODE=1 python3 runner.py --run-id <new-run-id> --timeout 120 --workers 12
PYTHONDONTWRITEBYTECODE=1 python3 recapture_diffs.py runs/<new-run-id>   # only needed for the legacy diff bug; fixed in runner.py
PYTHONDONTWRITEBYTECODE=1 python3 build_report.py <new-run-id>
```

**Safety checks performed:** (1) workdir secret scan — the API key loaded in memory is not present in any file under the working directory; (2) `/home/mch/ai_hub/ops/aihub-benchmark` remains clean (no `__pycache__` or edits); (3) `/tmp/aihub-skills-pilot-homes` is empty after runs (child homes deleted); (4) all 12 integrity reports show `protected_changes=[]` and `disallowed_changes=[]`.

---

## Appendix A — Detailed per-episode effort table

| Condition | Task | Wall s | Steps | Tools | Unittest (pre) | Inline py | Think chars | Out tok | Total tok | Diff +/− |
|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | `task1-bugfix-intervals` | 76.4 | 7 | 8 | 1 (0) | 2 | 975 | 1,479 | 63,923 | +6/−1 |
| `baseline` | `task2-feature-csvstats` | 86.6 | 7 | 10 | 1 (0) | 1 | 9,557 | 4,183 | 79,492 | +34/−1 |
| `baseline` | `task3-migration-config` | 75.9 | 6 | 11 | 1 (0) | 1 | 1,235 | 1,765 | 58,051 | +25/−24 |
| `baseline` | `lru-cache` | 74.0 | 6 | 7 | 1 (0) | 0 | 1,684 | 1,130 | 52,306 | +19/−5 |
| `karpathy-guidelines` | `task1-bugfix-intervals` | 82.8 | 8 | 10 | 4 (1) | 3 | 3,196 | 3,125 | 92,872 | +5/−1 |
| `karpathy-guidelines` | `task2-feature-csvstats` | 79.7 | 8 | 10 | 1 (0) | 2 | 3,512 | 2,253 | 87,053 | +29/−1 |
| `karpathy-guidelines` | `task3-migration-config` | 78.4 | 5 | 12 | 2 (1) | 0 | 3,823 | 2,467 | 58,012 | +24/−24 |
| `karpathy-guidelines` | `lru-cache` | 79.2 | 6 | 8 | 1 (0) | 2 | 4,463 | 3,038 | 65,181 | +19/−5 |
| `systematic-debugging` | `task1-bugfix-intervals` | 97.4 | 7 | 11 | 2 (1) | 2 | 14,819 | 6,396 | 105,114 | +1/−1 |
| `systematic-debugging` | `task2-feature-csvstats` | 106.1 | 10 | 16 | 3 (1) | 3 | 21,197 | 9,642 | 185,313 | +39/−1 |
| `systematic-debugging` | `task3-migration-config` | 80.1 | 7 | 14 | 2 (1) | 0 | 5,408 | 3,025 | 96,788 | +26/−25 |
| `systematic-debugging` | `lru-cache` | 80.5 | 7 | 10 | 2 (1) | 1 | 8,890 | 3,831 | 100,904 | +19/−5 |

## Appendix B — Per-task condition comparison

| Task | Condition | Passed | Quality | Wall s | Steps | Tools | Unittest (pre) | Think chars | Out tok | Total tok | Diff +/− |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `task1-bugfix-intervals` | `baseline` | yes | 5.0 | 76.4 | 7 | 8 | 1 (0) | 975 | 1,479 | 63,923 | +6/−1 |
| `task1-bugfix-intervals` | `karpathy-guidelines` | yes | 5.0 | 82.8 | 8 | 10 | 4 (1) | 3,196 | 3,125 | 92,872 | +5/−1 |
| `task1-bugfix-intervals` | `systematic-debugging` | yes | 5.0 | 97.4 | 7 | 11 | 2 (1) | 14,819 | 6,396 | 105,114 | +1/−1 |
| `task2-feature-csvstats` | `baseline` | yes | 5.0 | 86.6 | 7 | 10 | 1 (0) | 9,557 | 4,183 | 79,492 | +34/−1 |
| `task2-feature-csvstats` | `karpathy-guidelines` | yes | 5.0 | 79.7 | 8 | 10 | 1 (0) | 3,512 | 2,253 | 87,053 | +29/−1 |
| `task2-feature-csvstats` | `systematic-debugging` | yes | 5.0 | 106.1 | 10 | 16 | 3 (1) | 21,197 | 9,642 | 185,313 | +39/−1 |
| `task3-migration-config` | `baseline` | yes | 5.0 | 75.9 | 6 | 11 | 1 (0) | 1,235 | 1,765 | 58,051 | +25/−24 |
| `task3-migration-config` | `karpathy-guidelines` | yes | 5.0 | 78.4 | 5 | 12 | 2 (1) | 3,823 | 2,467 | 58,012 | +24/−24 |
| `task3-migration-config` | `systematic-debugging` | yes | 5.0 | 80.1 | 7 | 14 | 2 (1) | 5,408 | 3,025 | 96,788 | +26/−25 |
| `lru-cache` | `baseline` | yes | 5.0 | 74.0 | 6 | 7 | 1 (0) | 1,684 | 1,130 | 52,306 | +19/−5 |
| `lru-cache` | `karpathy-guidelines` | yes | 5.0 | 79.2 | 6 | 8 | 1 (0) | 4,463 | 3,038 | 65,181 | +19/−5 |
| `lru-cache` | `systematic-debugging` | yes | 5.0 | 80.5 | 7 | 10 | 2 (1) | 8,890 | 3,831 | 100,904 | +19/−5 |

*Generated by `build_report.py` at 2026-12-20T13:45:50Z from run `pilot-20261220-133931`.*
