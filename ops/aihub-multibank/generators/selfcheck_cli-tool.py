#!/usr/bin/env python3
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "/tmp")
from bank_common import TASKS, ROOT

CATEGORY = "cli-tool"
BANKS = ["B", "C", "D", "E"]


def file_map(base):
    out = {}
    if not base.exists():
        return out
    for p in sorted(base.rglob("*")):
        if p.is_file():
            out[p.relative_to(base).as_posix()] = p.read_bytes()
    return out


def run_cmd(cmd, cwd, env):
    return subprocess.run(cmd, cwd=str(cwd), env=env, text=True, capture_output=True, timeout=60)


def check_task(bank, task_id):
    task_dir = ROOT / f"bank-{bank}" / "tasks" / task_id
    errors = []
    meta_path = task_dir / "meta.json"
    if not meta_path.exists():
        return bank, task_id, ["missing meta.json"], {}
    meta = json.loads(meta_path.read_text())
    allowed = set(meta.get("allowed_paths", []))
    repo_src = task_dir / "repo"
    ref_src = task_dir / "reference"
    hidden_src = task_dir / "hidden_tests"
    prompt_path = task_dir / "prompt.txt"
    if not prompt_path.exists() or not prompt_path.read_text().strip():
        errors.append("missing/empty prompt.txt")
    if not (repo_src / "tests").is_dir():
        errors.append("missing repo/tests")

    repo_files = file_map(repo_src)
    ref_files = file_map(ref_src)
    # Protected tests must be identical.
    for rel in sorted(set(repo_files) | set(ref_files)):
        if rel.startswith("tests/"):
            if repo_files.get(rel) != ref_files.get(rel):
                errors.append(f"tests changed: {rel}")
    # Reference changes must be exactly within allowed_paths.
    changed = {rel for rel in set(repo_files) | set(ref_files)
               if repo_files.get(rel) != ref_files.get(rel)}
    if not changed:
        errors.append("no reference changes")
    if not changed.issubset(allowed):
        errors.append(f"reference changes outside allowed: {sorted(changed - allowed)}")
    if allowed != changed:
        errors.append(f"allowed_paths != reference changes: allowed={sorted(allowed)} changed={sorted(changed)}")
    if any(p.startswith("tests/") for p in allowed):
        errors.append("allowed_paths includes tests")
    for p in allowed:
        if p not in ref_files:
            errors.append(f"allowed path missing in reference: {p}")

    hidden_files = sorted(hidden_src.glob("test_*_hidden.py"))
    if not hidden_files:
        errors.append("no hidden tests")
    hidden_src_text = "\n".join(p.read_text() for p in hidden_files)
    if "AIHUB_REPO" not in hidden_src_text:
        errors.append("hidden tests do not use AIHUB_REPO")

    timings = {}
    with tempfile.TemporaryDirectory(prefix=f"sc-{bank}-{task_id}-") as td:
        td = Path(td)
        repo_dst = td / "repo_fixture"
        ref_dst = td / "repo_reference"
        hidden_dst = td / "hidden_copy"
        shutil.copytree(repo_src, repo_dst)
        shutil.copytree(ref_src, ref_dst)
        shutil.copytree(hidden_src, hidden_dst)

        def env_for(repo_dir):
            env = dict(os.environ)
            env["AIHUB_REPO"] = str(repo_dir)
            env.pop("PYTHONPATH", None)
            return env

        visible_cmd = ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"]
        hidden_cmd = ["python3", "-m", "unittest", "discover", "-s", str(hidden_dst), "-v"]

        t0 = time.monotonic()
        fv = run_cmd(visible_cmd, repo_dst, env_for(repo_dst))
        timings["fixture_visible"] = time.monotonic() - t0
        t0 = time.monotonic()
        fh = run_cmd(hidden_cmd, repo_dst, env_for(repo_dst))
        timings["fixture_hidden"] = time.monotonic() - t0
        t0 = time.monotonic()
        rv = run_cmd(visible_cmd, ref_dst, env_for(ref_dst))
        timings["reference_visible"] = time.monotonic() - t0
        t0 = time.monotonic()
        rh = run_cmd(hidden_cmd, ref_dst, env_for(ref_dst))
        timings["reference_hidden"] = time.monotonic() - t0

        if fv.returncode == 0:
            errors.append("fixture visible tests unexpectedly PASS\n" + fv.stdout[-1500:] + fv.stderr[-1000:])
        if fh.returncode == 0:
            errors.append("fixture hidden tests unexpectedly PASS\n" + fh.stdout[-1500:] + fh.stderr[-1000:])
        if rv.returncode != 0:
            errors.append(f"reference visible tests FAIL rc={rv.returncode}\n" + rv.stdout[-1500:] + rv.stderr[-1000:])
        if rh.returncode != 0:
            errors.append(f"reference hidden tests FAIL rc={rh.returncode}\n" + rh.stdout[-1500:] + rh.stderr[-1000:])

    return bank, task_id, errors, timings


def main():
    jobs = [(bank, tid) for bank in BANKS for tid in TASKS[CATEGORY]]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(check_task, b, t) for b, t in jobs]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    results.sort(key=lambda x: (x[0], x[1]))
    failures = []
    max_visible = 0.0
    max_hidden = 0.0
    for bank, tid, errors, timings in results:
        status = "PASS" if not errors else "FAIL"
        if errors:
            failures.append((bank, tid, errors))
        if timings:
            max_visible = max(max_visible, timings.get("reference_visible", 0))
            max_hidden = max(max_hidden, timings.get("reference_hidden", 0))
        print(f"[{status}] bank-{bank} {tid}" + (f" ({len(errors)} errors)" if errors else ""))
    if failures:
        print("\n=== FAILURES ===")
        for bank, tid, errors in failures:
            print(f"\n--- bank-{bank}/{tid} ---")
            for e in errors:
                print(e)
    print(f"\nSummary: {len(results) - len(failures)}/{len(results)} tasks passed all checks.")
    print(f"Max reference test wall time: visible={max_visible:.2f}s hidden={max_hidden:.2f}s")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
