#!/usr/bin/env bash
set -uo pipefail
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for TASK in task1-bugfix-intervals task2-feature-csvstats task3-migration-config; do
  bash "$BASE/run_task.sh" "$TASK"
done
