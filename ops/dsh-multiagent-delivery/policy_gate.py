#!/usr/bin/env python3
"""Offline acceptance gate for the migrated single-level DSH delivery policy."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from statistics import mean
from typing import Any

SCHEMA = "aihub.delivery-policy-gate.v1"
REQUIRED_OBSERVABILITY = (
    "wall_seconds",
    "root_step_seconds",
    "root_poll_calls",
    "root_wait_agent_calls",
    "scheduler_tasks",
    "completed",
    "tokens_found",
    "tokens_total",
    "retries",
)


def _check(checks: list[dict[str, Any]], name: str, ok: bool, detail: str) -> None:
    checks.append({"name": name, "ok": bool(ok), "detail": detail})


def evaluate(manifest: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one normalized experiment manifest and return a verdict object."""
    checks: list[dict[str, Any]] = []
    if not isinstance(manifest, dict):
        _check(checks, "manifest_object", False, "manifest must be a JSON object")
        return {"verdict": "FAIL", "checks": checks, "failed": len(checks)}

    _check(checks, "schema", manifest.get("schema") == SCHEMA,
           f"schema={manifest.get('schema')!r} expected={SCHEMA!r}")
    target_tasks = int(manifest.get("target_tasks", 16))
    expected_tokens = int(manifest.get("expected_tokens", 16))
    required_speedup = float(manifest.get("required_speedup", 2.0))
    arms = manifest.get("arms") if isinstance(manifest.get("arms"), dict) else {}
    adaptive = arms.get("adaptive") if isinstance(arms.get("adaptive"), list) else []
    fixed = arms.get("fixed_fanout") if isinstance(arms.get("fixed_fanout"), list) else []
    _check(checks, "adaptive_runs_present", bool(adaptive), f"runs={len(adaptive)}")
    _check(checks, "fixed_fanout_runs_present", bool(fixed), f"runs={len(fixed)}")

    observability = manifest.get("observability")
    obs = set(observability) if isinstance(observability, list) else set()
    missing_obs = [x for x in REQUIRED_OBSERVABILITY if x not in obs]
    _check(checks, "observability_fields", not missing_obs,
           f"missing={missing_obs}" if missing_obs else "all required fields declared")

    for run in adaptive + fixed:
        rid = str(run.get("run_id", "?")) if isinstance(run, dict) else "?"
        if not isinstance(run, dict):
            _check(checks, "run_object", False, "run must be an object")
            continue
        missing = [f for f in REQUIRED_OBSERVABILITY if f not in run]
        _check(checks, f"{rid}.required_fields", not missing, f"missing={missing}")
        for field in ("wall_seconds", "root_step_seconds"):
            if field in run:
                _check(checks, f"{rid}.{field}_nonnegative", isinstance(run[field], (int, float)) and run[field] >= 0,
                       f"value={run[field]!r}")
        for field in ("root_poll_calls", "root_wait_agent_calls", "scheduler_tasks",
                      "tokens_found", "tokens_total", "retries"):
            if field in run:
                _check(checks, f"{rid}.{field}_nonnegative_int", isinstance(run[field], int) and run[field] >= 0,
                       f"value={run[field]!r}")
        _check(checks, f"{rid}.completed", run.get("completed") is True,
               f"value={run.get('completed')!r}")
        _check(checks, f"{rid}.tokens", run.get("tokens_found") == expected_tokens and run.get("tokens_total") == expected_tokens,
               f"{run.get('tokens_found')}/{expected_tokens}")
        _check(checks, f"{rid}.retries_zero", run.get("retries") == 0, f"value={run.get('retries')!r}")

    for run in adaptive:
        if not isinstance(run, dict):
            continue
        rid = str(run.get("run_id", "?"))
        _check(checks, f"{rid}.adaptive_no_fanout", run.get("scheduler_tasks") == 0,
               f"scheduler_tasks={run.get('scheduler_tasks')!r}")
        _check(checks, f"{rid}.adaptive_no_polling", run.get("root_poll_calls") == 0,
               f"root_poll_calls={run.get('root_poll_calls')!r}")
        _check(checks, f"{rid}.adaptive_no_blocking_wait", run.get("root_wait_agent_calls") == 0,
               f"root_wait_agent_calls={run.get('root_wait_agent_calls')!r}")

    for run in fixed:
        if not isinstance(run, dict):
            continue
        rid = str(run.get("run_id", "?"))
        _check(checks, f"{rid}.fixed_fanout_at_least_target",
               isinstance(run.get("scheduler_tasks"), int) and run["scheduler_tasks"] >= target_tasks,
               f"scheduler_tasks={run.get('scheduler_tasks')!r} target={target_tasks}")

    adaptive_walls = [r["wall_seconds"] for r in adaptive if isinstance(r, dict) and isinstance(r.get("wall_seconds"), (int, float))]
    fixed_walls = [r["wall_seconds"] for r in fixed if isinstance(r, dict) and isinstance(r.get("wall_seconds"), (int, float))]
    if adaptive_walls and fixed_walls:
        a_mean = mean(adaptive_walls)
        f_mean = mean(fixed_walls)
        _check(checks, "adaptive_mean_wall_advantage", a_mean < f_mean / required_speedup,
               f"adaptive_mean={a_mean:.3f}s fixed_mean={f_mean:.3f}s required_speedup={required_speedup}")
    else:
        _check(checks, "adaptive_mean_wall_advantage", False, "wall_seconds missing")

    failed = [c for c in checks if not c["ok"]]
    return {"verdict": "PASS" if not failed else "FAIL", "checks": checks,
            "failed": len(failed), "checks_total": len(checks)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline DSH delivery policy acceptance gate")
    parser.add_argument("--manifest", help="path to a normalized experiment manifest")
    parser.add_argument("--selftest", action="store_true", help="run the bundled synthetic manifest")
    args = parser.parse_args()
    if args.selftest:
        manifest_path = pathlib.Path(__file__).resolve().parent / "fixtures" / "synthetic_manifest.json"
    elif args.manifest:
        manifest_path = pathlib.Path(args.manifest)
    else:
        parser.error("--manifest or --selftest is required")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"DSH_MULTIAGENT_DELIVERY verdict=FAIL error={type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    result = evaluate(manifest)
    print(f"DSH_MULTIAGENT_DELIVERY verdict={result['verdict']} checks={result.get('checks_total', len(result['checks']))} failed={result['failed']}")
    for check in result["checks"]:
        if not check["ok"]:
            print(f"FAIL {check['name']}: {check['detail']}", file=sys.stderr)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
