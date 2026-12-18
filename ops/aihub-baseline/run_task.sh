#!/usr/bin/env bash
set -uo pipefail
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASK="${1:?usage: run_task.sh <task-id>}"
case "$TASK" in
  task1-bugfix-intervals|task2-feature-csvstats|task3-migration-config) ;;
  *) echo "unknown task: $TASK" >&2; exit 2 ;;
esac
OUT_ROOT="${AIHUB_BASELINE_OUT_ROOT:-$DATA_ROOT/run}"
RUN="$OUT_ROOT/$TASK"
DATA_ROOT="${AIHUB_BASELINE_DATA:-/hf3fs-jd/data/tmp/aihub-dsh-baseline-20261218}"
TEMPLATE="$DATA_ROOT/tasks/$TASK"
PROMPT="$DATA_ROOT/prompts/$TASK.txt"
[ -f "$PROMPT" ] || { echo "missing prompt $PROMPT" >&2; exit 2; }
[ -d "$TEMPLATE" ] || { echo "missing template $TEMPLATE" >&2; exit 2; }
mkdir -p "$OUT_ROOT" || exit 2
# Only ever remove our own run directory under $OUT_ROOT.
rm -rf -- "$RUN"
mkdir -p "$RUN/logs"
cp -a "$TEMPLATE/." "$RUN/repo/"
cd "$RUN/repo" || exit 1
git init -q
git config user.email "baseline@example.com"
git config user.name "AIHub Baseline"
git add -A
git commit -q -m "initial"
git rev-parse HEAD > "$RUN/initial-commit.txt"

START_EPOCH=$(python3 -c 'import time; print(f"{time.time():.6f}")')
START_ISO=$(date --iso-8601=seconds)
set +e
timeout 600 dsh --profile headless --json - < "$PROMPT" > "$RUN/logs/dsh-events.jsonl" 2> "$RUN/logs/dsh-stderr.log"
RC=$?
set -e
END_EPOCH=$(python3 -c 'import time; print(f"{time.time():.6f}")')
END_ISO=$(date --iso-8601=seconds)

python3 - "$RUN/run-meta.json" "$TASK" "$RUN" "$PROMPT" "$START_EPOCH" "$END_EPOCH" "$START_ISO" "$END_ISO" "$RC" <<'PY'
import json, sys, hashlib, os, platform, subprocess
out, task, rundir, prompt, s, e, siso, eiso, rc = sys.argv[1:]
start, end = float(s), float(e)
def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as ex:
        return f"error: {ex}"
prompt_text = open(prompt, "r", encoding="utf-8").read()
meta = {
  "task": task,
  "run_dir": rundir,
  "repo": os.path.join(rundir, "repo"),
  "command": "dsh --profile headless --json - < " + prompt,
  "prompt_file": prompt,
  "prompt_sha256": hashlib.sha256(prompt_text.encode()).hexdigest(),
  "prompt_chars": len(prompt_text),
  "start_epoch": start,
  "end_epoch": end,
  "started_at": siso,
  "finished_at": eiso,
  "wall_clock_seconds": round(end - start, 3),
  "dsh_exit_code": int(rc),
  "dsh_version": sh("dsh --version"),
  "dsh_wrapper": "/usr/local/bin/dsh",
  "dsh_entry": sh("readlink -f /opt/dsh/app/node_modules/.bin/dsh"),
  "dsh_package": sh("cat /opt/dsh/app-0.3.0-rc.2/node_modules/@deepseek-ai/dsh/package.json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get(\"name\"), d.get(\"version\"))'"),
  "node_version": sh("/opt/dsh/node-v24.23.0-linux-x64/bin/node --version"),
  "python_version": sh("python3 --version"),
  "hostname": platform.node(),
  "os": platform.platform(),
  "profile": "headless",
  "provider": "modelhub",
  "model": "deepseek-flash",
  "provider_endpoint": "https://llm.modelhub.online/v1",
  "provider_api": "openai-responses",
  "reasoning_effort": "max",
  "api_key_env": "MODELHUB_API_KEY (set by /usr/local/bin/dsh from /home/mch/.config/modelhub.env; value not recorded)",
  "workspace_cwd": os.getcwd(),
}
open(out, "w", encoding="utf-8").write(json.dumps(meta, indent=2) + "\n")
print(json.dumps({k: meta[k] for k in ("task", "started_at", "finished_at", "wall_clock_seconds", "dsh_exit_code", "dsh_version", "model", "provider")}))
PY

python3 "$BASE/summarize_events.py" "$RUN/logs/dsh-events.jsonl" "$RUN/events-summary.json" > "$RUN/logs/events-summary.stdout" 2> "$RUN/logs/events-summary.stderr" || true
python3 "$BASE/acceptance.py" "$TASK" --run-dir "$RUN" > "$RUN/logs/acceptance.stdout" 2> "$RUN/logs/acceptance.stderr" || true
cat "$RUN/logs/acceptance.stdout"

cd "$RUN/repo"
git status --porcelain -uall > "$RUN/git-status.txt"
git add -N -A 2>/dev/null || true
git diff HEAD > "$RUN/git-diff.patch"
git diff HEAD --stat > "$RUN/git-diffstat.txt"
echo "DONE task=$TASK rc=$RC run_dir=$RUN"
