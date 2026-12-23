# OpenWorker 30m project delivery report (2026-12-23)

## Scope and protocol

- Tier: `30m`, 64 tasks delivered as one project, `k=5`, global wall cap `1800s`.
- Model: `modelhub/deepseek-flash` (fixed).
- Data (read-only): `/hf3fs-jd/data/tmp/aihub-openworker-30m-20261223/30m/r{1..5}`.
- Completion marker: `/tmp/openworker_30m_done` present; all 5 `summary.json` files present at analysis time.
- No changes made to `results/`, `benchmark/`, or `shared/`.

## Root cause (clarified)

The previous OpenWorker 30m failure was **not a ModelHub API fault**. The OpenWorker harness rejected the single ~80KB 64-task project prompt, so all 5 pre-fix repeats exited immediately with `rc=1` after only 6-7s. The fix in `ops/aihub-benchmark/owteams_shim.py` writes prompts larger than 40KB verbatim to `workspace/PROJECT_TASKS.md` and sends a short pointer prompt that directs the agent to read that file first.

## Before vs after

| State | Repeats | Wall | Return code | Result |
|---|---:|---|---|---|
| Before fix | 5 | 6-7s each | 5/5 `rc=1` | Harness rejected the ~80KB prompt; no model delivery |
| After fix | 5 | 385.586-438.596s, mean **415.162s** | 5/5 `rc=0` | Model read `PROJECT_TASKS.md` and delivered; 312/320 tasks passed, 2/5 fully complete |

## Per-repeat results (post-fix)

| Repeat | Wall (s) | Complete | Completeness | Timeout | rc | Passed/64 | Quality mean | Failed tasks |
|---|---:|---|---:|---|---:|---:|---:|---|
| 1 | 421.028 | true | 1.0 | false | 0 | 64/64 | 5.0 | none |
| 2 | 385.586 | false | 0.9219 | false | 0 | 59/64 | 4.6861 | `data-structures-04`, `cli-tool-06`, `cli-tool-07`, `cli-tool-08`, `log-summary` |
| 3 | 400.206 | false | 0.9844 | false | 0 | 63/64 | 4.9895 | `data-processing-03` |
| 4 | 438.596 | true | 1.0 | false | 0 | 64/64 | 5.0 | none |
| 5 | 430.392 | false | 0.9688 | false | 0 | 62/64 | 4.9805 | `json-to-env`, `data-structures-04` |

### Aggregates

- **Mean overall delivery wall:** `415.162s` (range 385.586-438.596s; max is 24.4% of the 1800s cap).
- **Complete / 5:** **2/5** (repeats 1 and 4). Pooled completeness **0.9750 = 312/320** (mean of rounded run completeness = 0.97502).
- **Passed tasks:** `312/320` (`97.5%`), mean quality `4.93122`.
- **Timeouts:** 0/5; `timed_out=false` and `rc=0` in all repeats.
- **Failed task instances:** 8 across 7 unique task IDs: `cli-tool-06`, `cli-tool-07`, `cli-tool-08`, `data-processing-03`, `data-structures-04`, `json-to-env`, `log-summary`.
  - Reasons are task verification failures (`hidden tests failed`, and for several r2 tasks also `visible tests failed`), not process/harness failures.

## PROJECT_TASKS.md fallback verification

- Each repeat received the full original prompt as `prompt.txt` (**80,805 bytes**, SHA-256 prefix `79ed9c305e4d156a`).
- The shim created `workspace/PROJECT_TASKS.md` at **80,805 bytes** in every repeat; SHA-256 matched `prompt.txt` byte-for-byte.
- In all 5 `stdout.log` files, the first tool event is `read_file` on `PROJECT_TASKS.md` returning `ok=true`; subsequent reads paginate the same file.
- The OpenWorker config used the expected local ModelHub proxy (`http://127.0.0.1:18199/v1`) and `modelhub/deepseek-flash`.

## stderr and proxy checks

- `stderr.log` is **0 bytes** (empty) in all 5 repeats.
- No `proxy 404` or proxy error appears in any `stderr.log` or `stdout.log`.
- All repeats finished with `run_error=null` and `returncode=0`.

## Conclusion

The `PROJECT_TASKS.md` fallback is effective: OpenWorker 30m moved from 5/5 harness rejection at 6-7s to 5/5 rc=0 deliveries averaging 415.16s, with empty stderr and no proxy 404. Two of five repeats delivered all 64/64 tasks; the remaining failures are ordinary task test/quality failures concentrated in repeat 2 (5 failures), repeat 3 (1), and repeat 5 (2). The evidence confirms the original incident was caused by the harness's long-prompt limit, not by ModelHub API availability.
