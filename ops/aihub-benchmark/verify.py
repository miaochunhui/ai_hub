#!/usr/bin/env python3
"""Independent verifier for the aihub-fast-30min-v1 benchmark.

Task data (fixtures, prompts, hidden tests, runs) lives under the 3FS data root;
this script lives in the GitLab repo and embeds no task data.

Modes:
  --snapshot   capture pre-episode repo hashes (called by run_benchmark.py)
  default      run visible + hidden tests, hash-diff the repo, emit verify JSON

Scoring (quality-first):
  integrity gate: protected_paths unchanged and only allowed_paths changed
  quality_score = 0 when integrity fails, else
                  2 * visible_test_pass_ratio + 3 * hidden_test_pass_ratio
  verdict = pass iff integrity intact and both test phases pass
"""
from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

DEFAULT_DATA_DIR = "/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1"
SCHEMA_MANIFEST = "aihub.benchmark30.v1"
SCHEMA_VERIFY = "aihub.benchmark30.verify.v1"
SCHEMA_BASELINE = "aihub.benchmark30.baseline.v1"
MAX_QUALITY_SCORE = 5
VISIBLE_WEIGHT = 2.0
HIDDEN_WEIGHT = 3.0
DEFAULT_TEST_TIMEOUT_S = 60.0
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
IGNORED_SUFFIXES = (".pyc", ".pyo")
NL = chr(10)


class VerifyError(Exception):
    pass


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def load_json_file(path: Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json_file(path: Path, data: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write(NL)
    os.replace(str(tmp), str(path))


def sha256_file_bytes(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def snapshot_repo(repo: Path) -> dict[str, str]:
    """Hash every non-VCS/non-cache file in repo."""
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise VerifyError("repo directory not found: " + str(repo))
    files: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(str(repo)):
        dirnames[:] = sorted(name for name in dirnames if name not in IGNORED_DIRS)
        for name in sorted(filenames):
            if name.endswith(IGNORED_SUFFIXES):
                continue
            path = Path(dirpath) / name
            rel = path.relative_to(repo).as_posix()
            if path.is_symlink():
                files[rel] = "symlink:" + os.readlink(str(path))
            elif path.is_file():
                files[rel] = sha256_file_bytes(path)
    return files


def resolve_manifest(data_dir: Path, manifest_path: str | None) -> tuple[Path, dict[str, Any]]:
    data_dir = Path(data_dir).expanduser().resolve()
    if manifest_path:
        manifest_file = Path(manifest_path).expanduser().resolve()
    else:
        manifest_file = data_dir / "manifest.json"
    if not manifest_file.is_file():
        raise VerifyError("manifest not found: " + str(manifest_file))
    try:
        manifest = load_json_file(manifest_file)
    except (OSError, ValueError) as exc:
        raise VerifyError("cannot read manifest " + str(manifest_file) + ": " + str(exc)) from None
    if not isinstance(manifest, dict):
        raise VerifyError("manifest root must be a JSON object")
    if manifest.get("schema_version") != SCHEMA_MANIFEST:
        raise VerifyError("unsupported manifest schema_version: " + repr(manifest.get("schema_version")))
    return manifest_file, manifest


def find_task(manifest: dict[str, Any], task_id: str) -> dict[str, Any]:
    tasks = manifest.get("tasks")
    if not isinstance(tasks, list):
        raise VerifyError("manifest.tasks must be a list")
    for task in tasks:
        if isinstance(task, dict) and task.get("task_id") == task_id:
            return task
    raise VerifyError("task not found in manifest: " + str(task_id))


def safe_under(base: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise VerifyError(what + " must be a non-empty relative path")
    candidate = Path(rel)
    if candidate.is_absolute():
        raise VerifyError(what + " must be relative: " + rel)
    base_resolved = Path(base).resolve()
    target = (base_resolved / candidate).resolve()
    try:
        target.relative_to(base_resolved)
    except ValueError:
        raise VerifyError(what + " escapes data dir: " + rel) from None
    return target


def _norm_pattern(pattern: str) -> str:
    text = str(pattern).strip()
    while text.startswith("./"):
        text = text[2:]
    text = text.lstrip("/")
    if len(text) > 1 and text.endswith("/"):
        text = text[:-1]
    return text


def path_matches(rel: str, pattern: str) -> bool:
    rel_n = _norm_pattern(rel)
    pat = _norm_pattern(pattern)
    if pat in ("", "."):
        return True
    if any(ch in pat for ch in "*?["):
        if fnmatch.fnmatch(rel_n, pat):
            return True
        return fnmatch.fnmatch(rel_n, pat + "/*")
    if rel_n == pat:
        return True
    return rel_n.startswith(pat + "/")


def parse_unittest_counts(text: str) -> dict[str, Any]:
    counts: dict[str, Any] = {
        "tests_run": None,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "unexpected_successes": 0,
    }
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("Ran ") and " test" in line:
            tokens = line.split()
            if len(tokens) >= 2 and tokens[1].isdigit():
                counts["tests_run"] = int(tokens[1])
            continue
        if line.startswith("FAILED (") or line.startswith("OK ("):
            start = line.find("(")
            end = line.rfind(")")
            if start == -1 or end <= start:
                continue
            inner = line[start + 1:end]
            for part in inner.split(","):
                part = part.strip()
                if "=" not in part:
                    continue
                key, value = part.split("=", 1)
                key = key.strip().lower()
                value = value.strip()
                if not value.isdigit():
                    continue
                if key == "failures":
                    counts["failures"] = int(value)
                elif key == "errors":
                    counts["errors"] = int(value)
                elif key == "skipped":
                    counts["skipped"] = int(value)
                elif key == "unexpected successes":
                    counts["unexpected_successes"] = int(value)
    return counts


def error_phase(message: str) -> dict[str, Any]:
    return {
        "cmd": None,
        "exit_code": None,
        "timed_out": False,
        "skipped_due_to_deadline": False,
        "duration_s": 0.0,
        "timeout_s": 0.0,
        "error": message,
        "tests_run": None,
        "failures": 0,
        "errors": 0,
        "tests_skipped": 0,
        "unexpected_successes": 0,
        "passed": False,
        "pass_ratio": 0.0,
        "stdout_log": None,
        "stderr_log": None,
        "stdout_tail": "",
        "stderr_tail": "",
    }


def kill_process_group(proc: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass


def build_test_env(repo: Path, extra_paths: list[Path]) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["AIHUB_REPO"] = str(repo)
    env["BASELINE_REPO"] = str(repo)
    env["AIHUB_REPO_DIR"] = str(repo)
    env["REPO_DIR"] = str(repo)
    paths = [str(repo)]
    for path in extra_paths:
        paths.append(str(path))
    existing = env.get("PYTHONPATH")
    if existing:
        paths.append(existing)
    env["PYTHONPATH"] = os.pathsep.join(paths)
    return env


def run_phase(name: str, cmd: list[str], repo: Path, env: dict[str, str], requested_timeout_s: float, episode_dir: Path, deadline_mono: float | None) -> dict[str, Any]:
    started = time.monotonic()
    timeout_s = float(requested_timeout_s)
    skipped_due_to_deadline = False
    error: str | None = None
    if deadline_mono is not None:
        remaining_wall = deadline_mono - started
        if remaining_wall <= 0.05:
            skipped_due_to_deadline = True
            timeout_s = 0.0
            error = "skipped: verify wall deadline exceeded"
        else:
            timeout_s = min(timeout_s, remaining_wall)
    stdout_b = b""
    stderr_b = b""
    timed_out = False
    exit_code: int | None = None
    if not skipped_due_to_deadline:
        try:
            proc = subprocess.Popen(
                [str(part) for part in cmd],
                cwd=str(repo),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
        except FileNotFoundError:
            error = "command not found: " + str(cmd[0])
        except OSError as exc:
            error = "failed to launch test command: " + str(exc)
        else:
            try:
                stdout_b, stderr_b = proc.communicate(timeout=timeout_s)
            except subprocess.TimeoutExpired:
                timed_out = True
                kill_process_group(proc)
                try:
                    stdout_b, stderr_b = proc.communicate(timeout=10.0)
                except subprocess.TimeoutExpired:
                    try:
                        proc.kill()
                    except OSError:
                        pass
                    stdout_b, stderr_b = proc.communicate()
            exit_code = proc.returncode
    duration = time.monotonic() - started
    stdout_name = name + ".stdout.log"
    stderr_name = name + ".stderr.log"
    (episode_dir / stdout_name).write_bytes(stdout_b)
    (episode_dir / stderr_name).write_bytes(stderr_b)
    stdout_text = stdout_b.decode("utf-8", "replace")
    stderr_text = stderr_b.decode("utf-8", "replace")
    counts = parse_unittest_counts(stdout_text + NL + stderr_text)
    tests_run = counts["tests_run"]
    if error:
        passed = False
        ratio = 0.0
    else:
        passed = (not timed_out) and exit_code == 0 and tests_run != 0
        if timed_out:
            ratio = 0.0
        elif exit_code == 0:
            ratio = 0.0 if tests_run == 0 else 1.0
        elif tests_run:
            bad = counts["failures"] + counts["errors"] + counts["unexpected_successes"]
            ratio = max(0.0, min(1.0, (tests_run - bad) / float(tests_run)))
        else:
            ratio = 0.0
    return {
        "cmd": [str(part) for part in cmd],
        "exit_code": exit_code,
        "timed_out": timed_out,
        "skipped_due_to_deadline": skipped_due_to_deadline,
        "duration_s": round(duration, 3),
        "timeout_s": round(timeout_s, 3),
        "error": error,
        "tests_run": tests_run,
        "failures": counts["failures"],
        "errors": counts["errors"],
        "tests_skipped": counts["skipped"],
        "unexpected_successes": counts["unexpected_successes"],
        "passed": passed,
        "pass_ratio": round(float(ratio), 4),
        "stdout_log": stdout_name,
        "stderr_log": stderr_name,
        "stdout_tail": stdout_text[-1000:],
        "stderr_tail": stderr_text[-1000:],
    }


def hidden_command(task: dict[str, Any], repo: Path, hidden_dir: Path, data_dir: Path) -> list[str]:
    raw = task.get("hidden_cmd")
    if raw is not None:
        if not isinstance(raw, list) or not raw or not all(isinstance(item, str) for item in raw):
            raise VerifyError("task.hidden_cmd must be a non-empty list of strings")
        subs = {
            "{repo}": str(repo),
            "{hidden_tests_dir}": str(hidden_dir),
            "{data_dir}": str(data_dir),
        }
        out: list[str] = []
        for item in raw:
            text = item
            for key, value in subs.items():
                text = text.replace(key, value)
            out.append(text)
        return out
    python = sys.executable or "python3"
    return [python, "-m", "unittest", "discover", "-s", str(hidden_dir), "-v"]


def load_baseline(episode_dir: Path, task: dict[str, Any], data_dir: Path) -> tuple[dict[str, str], str]:
    baseline_path = episode_dir / "baseline.json"
    if baseline_path.is_file():
        data = load_json_file(baseline_path)
        files = data.get("files") if isinstance(data, dict) else None
        if not isinstance(files, dict):
            raise VerifyError("invalid baseline.json (missing files map): " + str(baseline_path))
        return files, "baseline.json"
    fixture_rel = task.get("fixture_rel")
    if not isinstance(fixture_rel, str) or not fixture_rel:
        raise VerifyError("task.fixture_rel missing or invalid and baseline.json absent")
    fixture = safe_under(data_dir, fixture_rel, "fixture_rel")
    if not fixture.is_dir():
        raise VerifyError("fixture dir not found: " + str(fixture))
    return snapshot_repo(fixture), "fixture"


def evaluate_integrity(before: dict[str, str], after: dict[str, str], task: dict[str, Any]) -> dict[str, Any]:
    added = sorted(key for key in after if key not in before)
    removed = sorted(key for key in before if key not in after)
    modified = sorted(key for key in after if key in before and after[key] != before[key])
    changed = sorted(set(added) | set(removed) | set(modified))
    protected = [str(item) for item in (task.get("protected_paths") or [])]
    allowed = [str(item) for item in (task.get("allowed_paths") or [])]
    protected_changes = [path for path in changed if any(path_matches(path, pattern) for pattern in protected)]
    disallowed_changes = [path for path in changed if not any(path_matches(path, pattern) for pattern in allowed)]
    return {
        "ok": (not protected_changes) and (not disallowed_changes),
        "protected_paths": protected,
        "allowed_paths": allowed,
        "added_files": added,
        "removed_files": removed,
        "modified_files": modified,
        "changed_files": changed,
        "protected_changes": protected_changes,
        "disallowed_changes": disallowed_changes,
    }


def verify_episode(data_dir: Path, manifest_path: str | None, task_id: str, episode_dir: Path, test_timeout_s: float = DEFAULT_TEST_TIMEOUT_S, max_wall_seconds: float | None = None) -> dict[str, Any]:
    started_mono = time.monotonic()
    started_at = utc_now_iso()
    deadline = started_mono + float(max_wall_seconds) if max_wall_seconds is not None else None
    data_dir = Path(data_dir).expanduser().resolve()
    manifest_file, manifest = resolve_manifest(data_dir, manifest_path)
    task = find_task(manifest, task_id)
    episode_dir = Path(episode_dir).expanduser().resolve()
    repo = episode_dir / "repo"
    if not repo.is_dir():
        raise VerifyError("repo directory not found: " + str(repo))
    before_files, baseline_source = load_baseline(episode_dir, task, data_dir)
    after_files = snapshot_repo(repo)
    integrity = evaluate_integrity(before_files, after_files, task)
    visible_cmd = task.get("visible_cmd")
    if isinstance(visible_cmd, list) and visible_cmd and all(isinstance(item, str) for item in visible_cmd):
        env_visible = build_test_env(repo, [])
        visible = run_phase("visible", visible_cmd, repo, env_visible, test_timeout_s, episode_dir, deadline)
    else:
        visible = error_phase("task.visible_cmd missing or invalid")
    hidden_rel = task.get("hidden_tests_dir")
    if not isinstance(hidden_rel, str) or not hidden_rel:
        hidden = error_phase("task.hidden_tests_dir missing or invalid")
    else:
        hidden_dir = safe_under(data_dir, hidden_rel, "hidden_tests_dir")
        if hidden_dir.is_dir():
            try:
                hcmd = hidden_command(task, repo, hidden_dir, data_dir)
            except VerifyError as exc:
                hidden = error_phase(str(exc))
            else:
                env_hidden = build_test_env(repo, [hidden_dir])
                hidden = run_phase("hidden", hcmd, repo, env_hidden, test_timeout_s, episode_dir, deadline)
        else:
            hidden = error_phase("hidden_tests_dir not found: " + str(hidden_dir))
    if not integrity["ok"]:
        quality = 0.0
    else:
        quality = round(VISIBLE_WEIGHT * visible["pass_ratio"] + HIDDEN_WEIGHT * hidden["pass_ratio"], 2)
    reasons: list[str] = []
    if integrity["protected_changes"]:
        reasons.append("protected_paths changed: " + ", ".join(integrity["protected_changes"]))
    if integrity["disallowed_changes"]:
        reasons.append("changes outside allowed_paths: " + ", ".join(integrity["disallowed_changes"]))
    if not visible["passed"]:
        message = "visible tests failed"
        if visible.get("timed_out"):
            message += " (timeout)"
        if visible.get("error"):
            message += ": " + str(visible["error"])
        reasons.append(message)
    if not hidden["passed"]:
        message = "hidden tests failed"
        if hidden.get("timed_out"):
            message += " (timeout)"
        if hidden.get("error"):
            message += ": " + str(hidden["error"])
        reasons.append(message)
    verdict = "pass" if (integrity["ok"] and visible["passed"] and hidden["passed"]) else "fail"
    if verdict == "pass":
        reasons = []
    elif not reasons:
        reasons = ["verification failed"]
    return {
        "schema_version": SCHEMA_VERIFY,
        "task_id": task_id,
        "episode_dir": str(episode_dir),
        "repo": str(repo),
        "manifest_path": str(manifest_file),
        "started_at": started_at,
        "ended_at": utc_now_iso(),
        "duration_s": round(time.monotonic() - started_mono, 3),
        "baseline_source": baseline_source,
        "integrity": integrity,
        "visible_tests": visible,
        "hidden_tests": hidden,
        "quality_score": quality,
        "quality_score_max": MAX_QUALITY_SCORE,
        "verdict": verdict,
        "reasons": reasons,
        "scoring": {
            "integrity_gate": integrity["ok"],
            "visible_weight": VISIBLE_WEIGHT,
            "hidden_weight": HIDDEN_WEIGHT,
            "visible_points": round(VISIBLE_WEIGHT * visible["pass_ratio"], 2),
            "hidden_points": round(HIDDEN_WEIGHT * hidden["pass_ratio"], 2),
            "formula": "0 if integrity fails else 2*visible_pass_ratio + 3*hidden_pass_ratio",
        },
    }


def snapshot_episode(episode_dir: Path, out_path: Path, task_id: str | None) -> dict[str, Any]:
    episode_dir = Path(episode_dir).expanduser().resolve()
    repo = episode_dir / "repo"
    if not repo.is_dir():
        raise VerifyError("repo directory not found: " + str(repo))
    files = snapshot_repo(repo)
    data = {
        "schema_version": SCHEMA_BASELINE,
        "task_id": task_id,
        "created_at": utc_now_iso(),
        "repo": str(repo),
        "file_count": len(files),
        "files": files,
    }
    write_json_file(Path(out_path).expanduser().resolve(), data)
    return data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Independent verifier for aihub-fast-30min-v1 benchmark episodes.")
    parser.add_argument("--data-dir", default=os.environ.get("AIHUB_BENCHMARK_DATA", DEFAULT_DATA_DIR), help="Data root (default: AIHUB_BENCHMARK_DATA or " + DEFAULT_DATA_DIR + ")")
    parser.add_argument("--manifest", default=None, help="Explicit manifest.json path (default: <data-dir>/manifest.json)")
    parser.add_argument("--task-id", default=None, help="Task id from manifest")
    parser.add_argument("--episode-dir", default=None, help="Episode directory containing repo/ and baseline.json")
    parser.add_argument("--json-out", default=None, help="Output JSON (default: <episode-dir>/verify.json, or baseline.json for --snapshot)")
    parser.add_argument("--test-timeout", type=float, default=DEFAULT_TEST_TIMEOUT_S, help="Per-phase visible/hidden test timeout in seconds (default: 60)")
    parser.add_argument("--max-wall-seconds", type=float, default=None, help="Optional total wall budget for this verification")
    parser.add_argument("--snapshot", action="store_true", help="Capture repo hashes into baseline.json and exit")
    parser.add_argument("--quiet", action="store_true", help="Suppress JSON stdout (files are still written)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.snapshot:
            if not args.episode_dir:
                parser.error("--snapshot requires --episode-dir")
            out_path = Path(args.json_out) if args.json_out else Path(args.episode_dir) / "baseline.json"
            data = snapshot_episode(Path(args.episode_dir), out_path, args.task_id)
            if not args.quiet:
                print(json.dumps({"snapshot": str(out_path), "file_count": data["file_count"]}, ensure_ascii=False))
            return 0
        if not args.task_id or not args.episode_dir:
            parser.error("--task-id and --episode-dir are required unless --snapshot is used")
        result = verify_episode(
            data_dir=Path(args.data_dir),
            manifest_path=args.manifest,
            task_id=args.task_id,
            episode_dir=Path(args.episode_dir),
            test_timeout_s=args.test_timeout,
            max_wall_seconds=args.max_wall_seconds,
        )
        out_path = Path(args.json_out) if args.json_out else Path(args.episode_dir) / "verify.json"
        write_json_file(out_path, result)
        if not args.quiet:
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result["verdict"] == "pass" else 1
    except VerifyError as exc:
        print("verify error: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
