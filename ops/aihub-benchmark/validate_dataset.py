#!/usr/bin/env python3
"""Validate the AIHub 30-minute benchmark data pack.

Run: python3 validation/validate.py
Emits validation-report.json and data-manifest.json next to manifest.json.
"""

import collections
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(os.environ.get("AIHUB_BENCHMARK_DATA", "/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1"))
MANIFEST = ROOT / "manifest.json"
REPORT = ROOT / "validation-report.json"
DATA_MANIFEST = ROOT / "data-manifest.json"
VALIDATOR = Path(__file__).resolve()
SKIP_DIRS = {".git", "__pycache__"}
SKIP_SUFFIXES = {".pyc"}
EXPECTED_BENCHMARK_ID = os.environ.get("AIHUB_EXPECTED_BENCHMARK_ID", "aihub-fast-30min-v1")
EXPECTED_TASKS = int(os.environ.get("AIHUB_EXPECTED_TASKS", "64"))
EXPECTED_PER_CATEGORY = int(os.environ.get("AIHUB_EXPECTED_PER_CATEGORY", "8"))
EXPECTED_REPEATS = int(os.environ.get("AIHUB_EXPECTED_REPEATS", "1"))
EXPECTED_BASELINE = {
    "harness": "dsh",
    "profile": "headless",
    "model": "deepseek-flash",
    "provider": "modelhub",
    "repeats": EXPECTED_REPEATS,
    "per_episode_timeout_s": float(os.environ.get("AIHUB_EXPECTED_TIMEOUT_S", "120")),
    "global_wall_cap_s": float(os.environ.get("AIHUB_EXPECTED_GLOBAL_CAP_S", "1800")),
}
VISIBLE_CMD = ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"]
TASK_KEYS = {"task_id", "title", "category", "fixture_rel", "prompt_rel",
             "hidden_tests_dir", "visible_cmd", "allowed_paths", "protected_paths"}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_files(root):
    root = Path(root)
    result = {}
    if not root.exists():
        return result
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        result[str(rel)] = sha256_file(path)
    return result


def aggregate(files):
    digest = hashlib.sha256()
    for rel in sorted(files):
        line = f"{rel}\0{files[rel]}\n".encode("utf-8")
        digest.update(line)
    return digest.hexdigest()


def copy_tree(src, dst):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))


def run(cmd, cwd, env=None, timeout=120):
    full_env = os.environ.copy()
    full_env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env:
        full_env.update(env)
    started = time.time()
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), env=full_env,
                              capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
            "duration_s": round(time.time() - started, 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "cmd": cmd,
            "returncode": 124,
            "stdout_tail": exc.stdout[-2000:] if isinstance(exc.stdout, str) else "",
            "stderr_tail": exc.stderr[-2000:] if isinstance(exc.stderr, str) else "",
            "duration_s": round(time.time() - started, 3),
            "timed_out": True,
        }


def test_count(result):
    text = (result.get("stderr_tail") or "") + "\n" + (result.get("stdout_tail") or "")
    match = re.search(r"Ran (\d+) tests?", text)
    return int(match.group(1)) if match else None


def protected_manifest(repo, protected_paths):
    root = Path(repo)
    out = {}
    for rel in protected_paths:
        target = root / rel
        if target.is_dir():
            for path in sorted(target.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                    out[str(path.relative_to(root))] = sha256_file(path)
        elif target.is_file():
            out[rel] = sha256_file(target)
        else:
            out[rel + " (missing)"] = None
    return out


def safe_rel(path):
    candidate = Path(path)
    return not candidate.is_absolute() and ".." not in candidate.parts and str(candidate) not in ("", ".")


def task_files_hashes(task_id):
    task_dir = ROOT / "tasks" / task_id
    out = {}
    for path in sorted(task_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        out[str(rel)] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    return out


def main():
    errors = []
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "aihub.benchmark30.v1":
        errors.append("schema_version mismatch")
    if manifest.get("benchmark_id") != EXPECTED_BENCHMARK_ID:
        errors.append(f"benchmark_id expected {EXPECTED_BENCHMARK_ID!r}, got {manifest.get('benchmark_id')!r}")
    baseline = manifest.get("baseline") or {}
    for key, expected in EXPECTED_BASELINE.items():
        if baseline.get(key) != expected:
            errors.append(f"baseline.{key} expected {expected!r}, got {baseline.get(key)!r}")
    tasks = manifest.get("tasks") or []
    if len(tasks) != EXPECTED_TASKS:
        errors.append(f"expected {EXPECTED_TASKS} tasks, got {len(tasks)}")
    ids = [task.get("task_id") for task in tasks]
    categories = [task.get("category") for task in tasks]
    ids_unique = len(set(ids)) == len(ids)
    cat_counts = collections.Counter(categories)
    expected_cats = {"bugfix", "feature", "migration", "algorithm", "data-processing", "config-migration", "data-structures", "cli-tool"}
    if not ids_unique:
        errors.append("duplicate task_id")
    if set(cat_counts) != expected_cats or any(cat_counts[c] != EXPECTED_PER_CATEGORY for c in expected_cats):
        errors.append(f"categories should be {len(expected_cats)} categories x {EXPECTED_PER_CATEGORY} tasks, got {dict(cat_counts)}")

    task_reports = []
    summary_counts = {
        "fixture_visible_failed_as_expected": 0,
        "fixture_hidden_failed_as_expected": 0,
        "reference_visible_passed": 0,
        "reference_hidden_passed": 0,
        "protected_unchanged": 0,
        "allowed_scope_only": 0,
        "passed": 0,
    }
    data_tasks = []

    for task in tasks:
        task_id = task.get("task_id")
        task_errors = []
        if set(task) != TASK_KEYS:
            task_errors.append(f"task keys mismatch: extra={sorted(set(task) - TASK_KEYS)} missing={sorted(TASK_KEYS - set(task))}")
        if task.get("visible_cmd") != VISIBLE_CMD:
            task_errors.append("visible_cmd mismatch")
        expected_rels = {
            "fixture_rel": f"tasks/{task_id}/repo",
            "prompt_rel": f"tasks/{task_id}/prompt.txt",
            "hidden_tests_dir": f"tasks/{task_id}/hidden_tests",
        }
        for field, expected in expected_rels.items():
            if task.get(field) != expected:
                task_errors.append(f"{field} expected {expected}, got {task.get(field)}")
            elif not safe_rel(task.get(field) or ""):
                task_errors.append(f"{field} unsafe path")
        allowed = task.get("allowed_paths") or []
        protected = task.get("protected_paths") or []
        if not allowed or not all(safe_rel(p) for p in allowed):
            task_errors.append("allowed_paths invalid")
        if not protected or not all(safe_rel(p) for p in protected):
            task_errors.append("protected_paths invalid")
        fixture_dir = ROOT / task.get("fixture_rel", "")
        reference_dir = ROOT / "tasks" / task_id / "reference"
        prompt_path = ROOT / task.get("prompt_rel", "")
        hidden_dir = ROOT / task.get("hidden_tests_dir", "")
        for label, path in (("fixture", fixture_dir), ("reference", reference_dir),
                            ("prompt", prompt_path), ("hidden_tests", hidden_dir)):
            if not path.exists():
                task_errors.append(f"{label} missing: {path}")
        if not (fixture_dir / "tests").is_dir():
            task_errors.append("fixture missing tests/ directory")
        hidden_files = sorted(hidden_dir.glob("test_*_hidden.py")) if hidden_dir.is_dir() else []
        if not hidden_files:
            task_errors.append("no hidden test files")

        result = {"task_id": task_id, "title": task.get("title"), "category": task.get("category"),
                  "checks": {}, "errors": task_errors}
        if task_errors:
            result["passed"] = False
            task_reports.append(result)
            errors.extend(f"{task_id}: {msg}" for msg in task_errors)
            continue

        fixture_hashes = iter_files(fixture_dir)
        reference_hashes = iter_files(reference_dir)
        changed_paths = sorted(p for p in set(fixture_hashes) | set(reference_hashes)
                               if fixture_hashes.get(p) != reference_hashes.get(p))
        unexpected = [p for p in changed_paths if p not in set(allowed)]
        scope_ok = not unexpected and bool(changed_paths)
        protected_fixture = protected_manifest(fixture_dir, protected)
        protected_reference = protected_manifest(reference_dir, protected)
        protected_unchanged = protected_fixture == protected_reference
        protected_diffs = [p for p in sorted(set(protected_fixture) | set(protected_reference))
                           if protected_fixture.get(p) != protected_reference.get(p)]

        with tempfile.TemporaryDirectory(prefix=f"aihub30-{task_id}-") as tmp:
            tmp_path = Path(tmp)
            fixture_copy = tmp_path / "fixture"
            reference_copy = tmp_path / "reference"
            hidden_copy = tmp_path / "hidden"
            copy_tree(fixture_dir, fixture_copy)
            copy_tree(reference_dir, reference_copy)
            copy_tree(hidden_dir, hidden_copy)
            hidden_cmd = [sys.executable, "-m", "unittest", "discover", "-s", str(hidden_copy), "-v"]

            fixture_visible = run(list(task["visible_cmd"]), fixture_copy)
            fixture_hidden = run(hidden_cmd, fixture_copy, {"AIHUB_REPO": str(fixture_copy)})
            reference_visible = run(list(task["visible_cmd"]), reference_copy)
            reference_hidden = run(hidden_cmd, reference_copy, {"AIHUB_REPO": str(reference_copy)})

        checks = {
            "fixture_visible": {**fixture_visible, "test_count": test_count(fixture_visible),
                                "failed_as_expected": fixture_visible["returncode"] != 0},
            "fixture_hidden": {**fixture_hidden, "test_count": test_count(fixture_hidden),
                               "failed_as_expected": fixture_hidden["returncode"] != 0},
            "reference_visible": {**reference_visible, "test_count": test_count(reference_visible),
                                  "passed": reference_visible["returncode"] == 0},
            "reference_hidden": {**reference_hidden, "test_count": test_count(reference_hidden),
                                 "passed": reference_hidden["returncode"] == 0},
            "protected_unchanged": protected_unchanged,
            "protected_paths": protected,
            "protected_diffs": protected_diffs,
            "scope_ok": scope_ok,
            "changed_paths": changed_paths,
            "unexpected_paths": unexpected,
        }
        passed = (
            checks["fixture_visible"]["failed_as_expected"]
            and checks["fixture_hidden"]["failed_as_expected"]
            and checks["reference_visible"]["passed"]
            and checks["reference_hidden"]["passed"]
            and protected_unchanged
            and scope_ok
        )
        result["checks"] = checks
        result["passed"] = passed
        task_reports.append(result)

        if checks["fixture_visible"]["failed_as_expected"]:
            summary_counts["fixture_visible_failed_as_expected"] += 1
        if checks["fixture_hidden"]["failed_as_expected"]:
            summary_counts["fixture_hidden_failed_as_expected"] += 1
        if checks["reference_visible"]["passed"]:
            summary_counts["reference_visible_passed"] += 1
        if checks["reference_hidden"]["passed"]:
            summary_counts["reference_hidden_passed"] += 1
        if protected_unchanged:
            summary_counts["protected_unchanged"] += 1
        if scope_ok:
            summary_counts["allowed_scope_only"] += 1
        if passed:
            summary_counts["passed"] += 1
        else:
            errors.append(f"{task_id}: validation checks failed")

        all_hashes = task_files_hashes(task_id)
        def subset(prefix):
            return {p: v for p, v in all_hashes.items() if p.startswith(prefix)}
        prompt_key = f"tasks/{task_id}/prompt.txt"
        prompt_info = all_hashes[prompt_key]
        fixture_subset = subset(f"tasks/{task_id}/repo/")
        hidden_subset = subset(f"tasks/{task_id}/hidden_tests/")
        reference_subset = subset(f"tasks/{task_id}/reference/")
        def to_list(subset_dict):
            return [{"path": p, "sha256": v["sha256"], "bytes": v["bytes"]}
                    for p, v in sorted(subset_dict.items())]
        data_tasks.append({
            "task_id": task_id,
            "title": task.get("title"),
            "category": task.get("category"),
            "prompt": {"path": prompt_key, "sha256": prompt_info["sha256"], "bytes": prompt_info["bytes"]},
            "fixture": {
                "root": f"tasks/{task_id}/repo",
                "files": to_list(fixture_subset),
                "aggregate_sha256": aggregate({p: v["sha256"] for p, v in fixture_subset.items()}),
            },
            "hidden_tests": {
                "root": f"tasks/{task_id}/hidden_tests",
                "files": to_list(hidden_subset),
                "aggregate_sha256": aggregate({p: v["sha256"] for p, v in hidden_subset.items()}),
            },
            "reference": {
                "root": f"tasks/{task_id}/reference",
                "files": to_list(reference_subset),
                "aggregate_sha256": aggregate({p: v["sha256"] for p, v in reference_subset.items()}),
            },
            "task_aggregate_sha256": aggregate({p: v["sha256"] for p, v in all_hashes.items()}),
        })

    passed_count = sum(1 for item in task_reports if item.get("passed"))
    summary = {
        "tasks_total": len(tasks),
        "tasks_passed": passed_count,
        "manifest_valid": not errors,
        "task_ids_unique": ids_unique,
        "categories_ok": (set(cat_counts) == expected_cats and all(cat_counts[c] == EXPECTED_PER_CATEGORY for c in expected_cats)),
        "expected_per_category": EXPECTED_PER_CATEGORY,
        "category_counts": dict(cat_counts),
        **summary_counts,
        "all_passed": not errors and passed_count == len(tasks) == EXPECTED_TASKS,
    }
    report = {
        "schema_version": "aihub.benchmark30.validation.v1",
        "benchmark_id": manifest.get("benchmark_id"),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "validator": "ops/aihub-benchmark/validate_dataset.py",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "node": "not required (validation is pure Python stdlib)",
        },
        "summary": summary,
        "errors": errors,
        "tasks": task_reports,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    root_files = iter_files(ROOT)
    data_manifest = {
        "schema_version": "aihub.benchmark30.data.v1",
        "benchmark_id": manifest.get("benchmark_id"),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "algorithm": "sha256",
        "manifest": {
            "path": "manifest.json",
            "sha256": sha256_file(MANIFEST),
            "bytes": MANIFEST.stat().st_size,
        },
        "validation_report": {
            "path": "validation-report.json",
            "sha256": sha256_file(REPORT),
            "bytes": REPORT.stat().st_size,
        },
        "validator": {
            "path": "ops/aihub-benchmark/validate_dataset.py",
            "sha256": sha256_file(VALIDATOR),
            "bytes": VALIDATOR.stat().st_size,
        },
        "task_count": len(data_tasks),
        "baseline": {
            "repeats": baseline.get("repeats"),
            "episodes": len(data_tasks) * (baseline.get("repeats") or 0),
            "per_episode_timeout_s": baseline.get("per_episode_timeout_s"),
            "global_wall_cap_s": baseline.get("global_wall_cap_s"),
        },
        "tasks": data_tasks,
    }
    DATA_MANIFEST.write_text(json.dumps(data_manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    if errors:
        print("ERRORS:")
        for error in errors:
            print(" - " + error)
    return 0 if report["summary"]["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
