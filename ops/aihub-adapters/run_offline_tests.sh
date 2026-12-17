#!/usr/bin/env bash
# Run the P0 AI Hub adapter offline test suite reproducibly.
# Stdlib/shell only; no real credentials and no external network.
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
TEST_DIR="ops/aihub-adapters/tests"
OPENHANDS_PYTHON="/hf3fs-jd/data/tmp/aihub-module-tests-20261216/thorough/openhands_sweagent/openhands-venv/bin/python"

cd "${REPO_ROOT}" || exit 1

# Ensure no real credentials leak into the offline test phases.
unset OPENHANDS_MODEL OPENHANDS_API_KEY OPENHANDS_BASE_URL \
      DEEPSEEK_API_KEY OPENAI_API_KEY ANTHROPIC_API_KEY

status=0

echo "=== Phase 1: system python3 adapter suite ==="
python3 -B -m unittest discover -s "${TEST_DIR}" -p 'test_*.py' -v
phase1=$?
if [ "${phase1}" -ne 0 ]; then
  echo "Phase 1 FAILED (exit ${phase1})" >&2
  status=1
fi

echo "=== Phase 2: Python 3.12 OpenHands venv adapter suite ==="
if [ -x "${OPENHANDS_PYTHON}" ]; then
  LITELLM_LOCAL_MODEL_COST_MAP=True OPENHANDS_SUPPRESS_BANNER=1 \
    "${OPENHANDS_PYTHON}" -B -m unittest discover -s "${TEST_DIR}" -p 'test_*.py' -v
  phase2=$?
  if [ "${phase2}" -ne 0 ]; then
    echo "Phase 2 FAILED (exit ${phase2})" >&2
    status=1
  fi
else
  echo "SKIP: OpenHands venv python not found at ${OPENHANDS_PYTHON}; skipping Phase 2."
fi

if [ "${status}" -ne 0 ]; then
  echo "Offline adapter tests FAILED" >&2
else
  echo "Offline adapter tests PASSED"
fi
exit "${status}"
