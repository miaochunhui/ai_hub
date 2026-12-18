#!/usr/bin/env python3
"""Deterministic acceptance checks for the DSH baseline tasks."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_ROOT = Path(os.environ.get("AIHUB_BASELINE_DATA", "/hf3fs-jd/data/tmp/aihub-dsh-baseline-20261218"))
TASKS = DATA_ROOT / "tasks"
HIDDEN = DATA_ROOT / "hidden_tests"

SPECS = {
    "task1-bugfix-intervals": {
        "hidden": "test_task1_hidden.py",
        "allowed": ["intervals.py"],
        "protected": ["tests"],
        "description": "Bug fix with unit tests",
    },
    "task2-feature-csvstats": {
        "hidden": "test_task2_hidden.py",
        "allowed": ["csvstats.py"],
        "protected": ["tests", "data"],
        "description": "Small feature with acceptance tests",
    },
    "task3-migration-config": {
        "hidden": "test_task3_hidden.py",
        "allowed": ["app/config.py", "config/settings.toml", "config/settings.ini", "README.md", "docs/configuration.md"],
        "protected": ["tests"],
        "description": "Concise code/doc transformation (INI to TOML migration)",
    },
}

RUBRIC = ("Starts at 5. Deduct 1 if the repository test suite fails, 3 if hidden acceptance tests fail, "
          "2 if protected tests/data files changed, 1 if files outside the allowed set changed. "
          "Zero repository changes scores 0.")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_manifest(root, rels):
    out = {}
    for rel in rels:
        p = root / rel
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                    out[str(f.relative_to(root))] = sha256(f)
        elif p.exists():
            out[rel] = sha256(p)
    return out


def run(cmd, cwd, env=None, timeout=180):
    e = os.environ.copy()
    if env:
        e.update(env)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=str(cwd), env=e, capture_output=True, text=True, timeout=timeout)
        return {"cmd": cmd, "returncode": p.returncode, "stdout": p.stdout,
                "stderr": p.stderr, "duration_s": round(time.time() - t0, 3),
                "timed_out": False}
    except subprocess.TimeoutExpired as ex:
        return {"cmd": cmd, "returncode": 124, "stdout": ex.stdout or "",
                "stderr": ex.stderr or "", "duration_s": round(time.time() - t0, 3),
                "timed_out": True}


def fmt_run(r):
    return ("$ " + " ".join(r["cmd"]) + "\n" + f"exit={r['returncode']} duration={r['duration_s']}s timed_out={r['timed_out']}\n"
            + "--- stdout ---\n" + r["stdout"] + "\n--- stderr ---\n" + r["stderr"] + "\n")


def git_changes(repo):
    p = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=str(repo),
                       capture_output=True, text=True)
    changes = []
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        status = line[:2].strip()
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ")[-1]
        if path.startswith('"') and path.endswith('"'):
            path = path[1:-1]
        changes.append({"status": status, "path": path})
    return changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=list(SPECS))
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--repo", default=None)
    args = ap.parse_args()

    task = args.task
    spec = SPECS[task]
    run_dir = Path(args.run_dir) if args.run_dir else DATA_ROOT / "run" / task
    repo = Path(args.repo) if args.repo else run_dir / "repo"
    template = TASKS / task
    logs = run_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)

    repo_tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], repo)
    (logs / "acceptance-repo-tests.log").write_text(fmt_run(repo_tests), encoding="utf-8")
    hidden = run([sys.executable, str(HIDDEN / spec["hidden"]), "-v"], repo,
                 {"BASELINE_REPO": str(repo)})
    (logs / "acceptance-hidden-tests.log").write_text(fmt_run(hidden), encoding="utf-8")

    tpl_manifest = dir_manifest(template, spec["protected"])
    repo_manifest = dir_manifest(repo, spec["protected"])
    protected_unchanged = tpl_manifest == repo_manifest
    protected_diffs = []
    for k in sorted(set(tpl_manifest) | set(repo_manifest)):
        if tpl_manifest.get(k) != repo_manifest.get(k):
            protected_diffs.append({"path": k, "template_sha256": tpl_manifest.get(k),
                                    "repo_sha256": repo_manifest.get(k)})

    changes = git_changes(repo)
    allowed = set(spec["allowed"])
    unexpected = [c["path"] for c in changes if c["path"] not in allowed]
    allowed_changes_only = not unexpected

    deductions = []
    if not changes:
        score = 0
        deductions.append({"reason": "no repository changes", "points": 5})
    else:
        score = 5
        if repo_tests["returncode"] != 0:
            score -= 1
            deductions.append({"reason": "repository test suite fails", "points": 1})
        if hidden["returncode"] != 0:
            score -= 3
            deductions.append({"reason": "hidden acceptance tests fail", "points": 3})
        if not protected_unchanged:
            score -= 2
            deductions.append({"reason": "protected tests/data files modified", "points": 2})
        if not allowed_changes_only:
            score -= 1
            deductions.append({"reason": "unexpected files changed: " + ", ".join(unexpected), "points": 1})
        score = max(0, min(5, score))

    result = {
        "task": task,
        "description": spec["description"],
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "repo": str(repo),
        "template": str(template),
        "checks": {
            "repo_tests_pass": repo_tests["returncode"] == 0,
            "repo_tests_returncode": repo_tests["returncode"],
            "hidden_tests_pass": hidden["returncode"] == 0,
            "hidden_tests_returncode": hidden["returncode"],
            "protected_unchanged": protected_unchanged,
            "protected_diffs": protected_diffs,
            "changed_files": changes,
            "allowed_changes_only": allowed_changes_only,
            "unexpected_paths": unexpected,
        },
        "repo_tests": {"duration_s": repo_tests["duration_s"],
                        "stdout_tail": repo_tests["stdout"][-4000:],
                        "stderr_tail": repo_tests["stderr"][-2000:]},
        "hidden_tests": {"duration_s": hidden["duration_s"],
                          "stdout_tail": hidden["stdout"][-4000:],
                          "stderr_tail": hidden["stderr"][-2000:]},
        "quality_score": score,
        "quality_rubric": RUBRIC,
        "deductions": deductions,
    }
    (run_dir / "acceptance.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {
        "task": task,
        "repo_tests_pass": repo_tests["returncode"] == 0,
        "hidden_tests_pass": hidden["returncode"] == 0,
        "protected_unchanged": protected_unchanged,
        "allowed_changes_only": allowed_changes_only,
        "changed_files": changes,
        "quality_score": score,
        "deductions": deductions,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
