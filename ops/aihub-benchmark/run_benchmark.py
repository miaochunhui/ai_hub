#!/usr/bin/env python3
"""Fast 30-minute harness-of-harnesses benchmark runner (aihub-fast-30min-v1).

Code lives in the GitLab repo; task data (manifest, fixtures, prompts, hidden
tests, runs) lives under the 3FS data root. The runner copies each fixture into
a fresh git repo, pipes the task prompt to dsh --profile headless --json -
with a per-episode timeout, invokes the independent verifier (verify.py), and
records NDJSON/logs/meta plus results JSONL and summary JSON under runs/<run_id>/.

Exit codes:
  0  all planned episodes executed (quality gate may still be false)
  1  incomplete run (wall cap skipped episodes or verification/setup errors)
  2  manifest/config/dependency error
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

import tier_registry

DEFAULT_DATA_DIR = "/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1"
DEFAULT_DSH_BIN = "dsh"
DEFAULT_PROFILE = "headless"
DEFAULT_REPEATS = 8
DEFAULT_PER_EPISODE_TIMEOUT_S = 120.0
HARD_WALL_CAP_S = 1800.0
DEFAULT_TEST_TIMEOUT_S = 60.0
SCHEMA_MANIFEST = "aihub.benchmark30.v1"
SCHEMA_RESULT = "aihub.benchmark30.result.v1"
SCHEMA_SUMMARY = "aihub.benchmark30.summary.v1"
SCHEMA_RUN_META = "aihub.benchmark30.run-meta.v1"
SCHEMA_EPISODE_META = "aihub.benchmark30.episode-run-meta.v1"
MIN_EPISODE_BUDGET_S = 0.25
MIN_VERIFY_BUDGET_S = 0.15
MIN_DSH_TIMEOUT_S = 0.05
NL = chr(10)
HERE = Path(__file__).resolve().parent
VERIFY_PY = HERE / "verify.py"


class BenchmarkError(Exception):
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


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_task_id(task_id: Any) -> None:
    if not isinstance(task_id, str) or not task_id:
        raise BenchmarkError("manifest task_id must be a non-empty string")
    if task_id in (".", "..") or task_id.startswith(".") or "/" in task_id:
        raise BenchmarkError("unsafe task_id: " + repr(task_id))
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
    if any(ch not in allowed for ch in task_id):
        raise BenchmarkError("task_id contains unsupported characters: " + repr(task_id))


def validate_run_id(run_id: Any) -> None:
    if not isinstance(run_id, str) or not run_id:
        raise BenchmarkError("--run-id must be a non-empty string")
    if run_id in (".", "..") or run_id.startswith(".") or "/" in run_id:
        raise BenchmarkError("unsafe --run-id: " + repr(run_id))
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
    if any(ch not in allowed for ch in run_id):
        raise BenchmarkError("--run-id contains unsupported characters: " + repr(run_id))


def safe_under(base: Path, rel: Any, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise BenchmarkError(what + " must be a non-empty relative path")
    candidate = Path(rel)
    if candidate.is_absolute():
        raise BenchmarkError(what + " must be relative: " + rel)
    base_resolved = Path(base).resolve()
    target = (base_resolved / candidate).resolve()
    try:
        target.relative_to(base_resolved)
    except ValueError:
        raise BenchmarkError(what + " escapes data dir: " + rel) from None
    return target


def parse_tasks_arg(tasks_arg: list[str] | None) -> list[str] | None:
    if not tasks_arg:
        return None
    out: list[str] = []
    for item in tasks_arg:
        for part in item.split(","):
            name = part.strip()
            if name and name not in out:
                out.append(name)
    return out or None


def load_manifest(data_dir: Path, manifest_path_arg: str | None) -> tuple[dict[str, Any], Path, Path, dict[str, dict[str, Path]]]:
    data_dir = Path(data_dir).expanduser().resolve()
    if manifest_path_arg:
        manifest_path = Path(manifest_path_arg).expanduser().resolve()
    else:
        manifest_path = data_dir / "manifest.json"
    if not manifest_path.is_file():
        raise BenchmarkError("manifest not found: " + str(manifest_path) + " (set --data-dir or AIHUB_BENCHMARK_DATA)")
    try:
        manifest = load_json_file(manifest_path)
    except (OSError, ValueError) as exc:
        raise BenchmarkError("cannot read manifest " + str(manifest_path) + ": " + str(exc)) from None
    if not isinstance(manifest, dict):
        raise BenchmarkError("manifest root must be a JSON object: " + str(manifest_path))
    if manifest.get("schema_version") != SCHEMA_MANIFEST:
        raise BenchmarkError("unsupported manifest schema_version: " + repr(manifest.get("schema_version")))
    tasks = manifest.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise BenchmarkError("manifest.tasks must be a non-empty list")
    baseline = manifest.get("baseline") or {}
    if not isinstance(baseline, dict):
        raise BenchmarkError("manifest.baseline must be an object")
    seen: set[str] = set()
    resolved: dict[str, dict[str, Path]] = {}
    for task in tasks:
        if not isinstance(task, dict):
            raise BenchmarkError("manifest.tasks entries must be objects")
        task_id = task.get("task_id")
        validate_task_id(task_id)
        if task_id in seen:
            raise BenchmarkError("duplicate task_id in manifest: " + task_id)
        seen.add(task_id)
        for key in ("fixture_rel", "prompt_rel", "hidden_tests_dir"):
            if not isinstance(task.get(key), str) or not task.get(key):
                raise BenchmarkError("task " + task_id + ": missing or invalid " + key)
        visible_cmd = task.get("visible_cmd")
        if not isinstance(visible_cmd, list) or not visible_cmd or not all(isinstance(item, str) and item for item in visible_cmd):
            raise BenchmarkError("task " + task_id + ": visible_cmd must be a non-empty list of strings")
        for key in ("allowed_paths", "protected_paths"):
            value = task.get(key, [])
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise BenchmarkError("task " + task_id + ": " + key + " must be a list of strings")
        fixture_dir = safe_under(data_dir, task["fixture_rel"], "task " + task_id + " fixture_rel")
        prompt_path = safe_under(data_dir, task["prompt_rel"], "task " + task_id + " prompt_rel")
        hidden_dir = safe_under(data_dir, task["hidden_tests_dir"], "task " + task_id + " hidden_tests_dir")
        if not fixture_dir.is_dir():
            raise BenchmarkError("task " + task_id + ": fixture dir not found: " + str(fixture_dir))
        if not prompt_path.is_file():
            raise BenchmarkError("task " + task_id + ": prompt file not found: " + str(prompt_path))
        if not hidden_dir.is_dir():
            raise BenchmarkError("task " + task_id + ": hidden_tests_dir not found: " + str(hidden_dir))
        resolved[task_id] = {
            "fixture_dir": fixture_dir,
            "prompt_path": prompt_path,
            "hidden_dir": hidden_dir,
        }
    return manifest, manifest_path, data_dir, resolved


def select_tasks(manifest: dict[str, Any], selected_ids: list[str] | None) -> list[dict[str, Any]]:
    tasks = manifest["tasks"]
    if selected_ids is None:
        return list(tasks)
    by_id = {task["task_id"]: task for task in tasks}
    missing = [task_id for task_id in selected_ids if task_id not in by_id]
    if missing:
        raise BenchmarkError("unknown task id(s): " + ", ".join(missing))
    return [by_id[task_id] for task_id in selected_ids]


def build_plan(selected_tasks: list[dict[str, Any]], repeats: int) -> list[dict[str, Any]]:
    plan: list[dict[str, Any]] = []
    for task in selected_tasks:
        for repeat in range(1, repeats + 1):
            plan.append({
                "task": task,
                "task_id": task["task_id"],
                "repeat": repeat,
                "rep": "rep-" + format(repeat, "02d"),
            })
    return plan


def build_config(args: argparse.Namespace) -> dict[str, Any]:
    tier = None
    if getattr(args, "tier", None):
        try:
            tier = tier_registry.find_tier(args.tier)
            tier_registry.require_available(tier)
        except tier_registry.TierError as exc:
            raise BenchmarkError(str(exc)) from None
    if getattr(args, "data_dir", None) is None:
        data_root = (tier or {}).get("data_root") or os.environ.get("AIHUB_BENCHMARK_DATA") or DEFAULT_DATA_DIR
    else:
        data_root = args.data_dir
    data_dir = Path(data_root).expanduser().resolve()
    manifest, manifest_path, data_dir, resolved = load_manifest(data_dir, args.manifest)
    baseline = manifest.get("baseline") or {}
    repeats_value: Any = args.repeats if args.repeats is not None else ((tier or {}).get("repeats", baseline.get("repeats", DEFAULT_REPEATS)))
    if isinstance(repeats_value, bool):
        raise BenchmarkError("repeats must be a positive integer")
    try:
        repeats = int(repeats_value)
    except (TypeError, ValueError):
        raise BenchmarkError("repeats must be a positive integer") from None
    if repeats < 1:
        raise BenchmarkError("repeats must be a positive integer")
    manifest_cap_value: Any = baseline.get("global_wall_cap_s", HARD_WALL_CAP_S)
    try:
        manifest_cap = float(manifest_cap_value)
    except (TypeError, ValueError):
        raise BenchmarkError("baseline.global_wall_cap_s must be a number") from None
    if manifest_cap <= 0:
        raise BenchmarkError("baseline.global_wall_cap_s must be positive")
    requested_cap = float(args.max_wall_seconds) if args.max_wall_seconds is not None else float((tier or {}).get("global_wall_cap_s", manifest_cap))
    if requested_cap <= 0:
        raise BenchmarkError("--max-wall-seconds must be positive")
    tier_cap = float((tier or {}).get("global_wall_cap_s", HARD_WALL_CAP_S))
    max_wall_seconds = min(requested_cap, manifest_cap, tier_cap)
    manifest_timeout_value: Any = baseline.get("per_episode_timeout_s", DEFAULT_PER_EPISODE_TIMEOUT_S)
    try:
        manifest_timeout = float(manifest_timeout_value)
    except (TypeError, ValueError):
        raise BenchmarkError("baseline.per_episode_timeout_s must be a number") from None
    if manifest_timeout <= 0:
        raise BenchmarkError("baseline.per_episode_timeout_s must be positive")
    episode_timeout_s = float(args.episode_timeout) if args.episode_timeout is not None else float((tier or {}).get("per_episode_timeout_s", manifest_timeout))
    if episode_timeout_s <= 0:
        raise BenchmarkError("--episode-timeout must be positive")
    test_timeout_s = float(args.test_timeout)
    if test_timeout_s <= 0:
        raise BenchmarkError("--test-timeout must be positive")
    selected_ids = parse_tasks_arg(args.tasks)
    if not selected_ids and tier and tier.get("task_ids"):
        selected_ids = list(tier["task_ids"])
    selected_tasks = select_tasks(manifest, selected_ids)
    plan = build_plan(selected_tasks, repeats)
    if args.run_id is not None:
        validate_run_id(args.run_id)
    dsh_command = [args.dsh_bin, "--profile", args.profile, "--json", "-"]
    return {
        "data_dir": data_dir,
        "manifest": manifest,
        "manifest_path": manifest_path,
        "baseline": baseline,
        "resolved_paths": resolved,
        "selected_tasks": selected_tasks,
        "plan": plan,
        "repeats": repeats,
        "max_wall_seconds": max_wall_seconds,
        "manifest_wall_cap_s": manifest_cap,
        "episode_timeout_s": episode_timeout_s,
        "test_timeout_s": test_timeout_s,
        "run_id_arg": args.run_id,
        "dsh_bin": args.dsh_bin,
        "profile": args.profile,
        "dsh_command": dsh_command,
        "dry_run": bool(args.dry_run),
        "tier": ({"name": tier.get("name"), "level": tier.get("level"), "benchmark_id": tier.get("benchmark_id")} if tier else None),
    }


def generate_run_id(runs_root: Path) -> str:
    base = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    candidate = base
    index = 2
    while (runs_root / candidate).exists():
        candidate = base + "-" + str(index)
        index += 1
    return candidate


def copy_fixture(fixture_dir: Path, repo_dir: Path) -> None:
    if repo_dir.exists():
        raise BenchmarkError("repo path already exists: " + str(repo_dir))
    shutil.copytree(
        str(fixture_dir),
        str(repo_dir),
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "*.pyo"),
    )


def run_git(repo_dir: Path, args: list[str]) -> str:
    proc = subprocess.run(
        ["git"] + list(args),
        cwd=str(repo_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        stderr_text = (proc.stderr or b"").decode("utf-8", "replace").strip()
        stdout_text = (proc.stdout or b"").decode("utf-8", "replace").strip()
        detail = stderr_text or stdout_text
        raise BenchmarkError("git " + " ".join(args) + " failed: " + detail)
    return (proc.stdout or b"").decode("utf-8", "replace").strip()


def init_git_repo(repo_dir: Path) -> str:
    run_git(repo_dir, ["init", "-q"])
    run_git(repo_dir, ["add", "-A"])
    run_git(repo_dir, [
        "-c", "user.name=aihub-benchmark",
        "-c", "user.email=benchmark@aihub.local",
        "-c", "commit.gpgsign=false",
        "commit", "-q", "--allow-empty", "-m", "aihub benchmark baseline",
    ])
    return run_git(repo_dir, ["rev-parse", "HEAD"])


def capture_baseline(episode_dir: Path, task_id: str) -> Path:
    out_path = episode_dir / "baseline.json"
    cmd = [
        sys.executable or "python3",
        str(VERIFY_PY),
        "--snapshot",
        "--episode-dir", str(episode_dir),
        "--task-id", task_id,
        "--json-out", str(out_path),
        "--quiet",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0 or not out_path.is_file():
        detail = (proc.stderr or b"").decode("utf-8", "replace").strip() or (proc.stdout or b"").decode("utf-8", "replace").strip()
        raise BenchmarkError("baseline snapshot failed: " + detail)
    return out_path


def kill_process_group(proc: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass


def build_agent_env(task_id: str, repeat: int, repo_dir: Path, run_id: str) -> dict[str, str]:
    env = os.environ.copy()
    env["AIHUB_BENCHMARK_TASK_ID"] = task_id
    env["AIHUB_BENCHMARK_REPEAT"] = str(repeat)
    env["AIHUB_BENCHMARK_RUN_ID"] = run_id
    env["AIHUB_REPO_DIR"] = str(repo_dir)
    return env


def run_dsh_episode(command: list[str], repo_dir: Path, prompt_bytes: bytes, timeout_s: float, env: dict[str, str], episode_dir: Path, task_id: str, repeat: int, rep: str, git_head: str, wall_cap_limited: bool) -> dict[str, Any]:
    stdout_path = episode_dir / "stdout.ndjson"
    stderr_path = episode_dir / "stderr.log"
    started_at = utc_now_iso()
    t_start = time.monotonic()
    stdout_b = b""
    stderr_b = b""
    timed_out = False
    exit_code: int | None = None
    error: str | None = None
    try:
        proc = subprocess.Popen(
            command,
            cwd=str(repo_dir),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
        )
    except FileNotFoundError:
        error = "command not found: " + str(command[0])
    except OSError as exc:
        error = "failed to launch command: " + str(exc)
    else:
        try:
            stdout_b, stderr_b = proc.communicate(input=prompt_bytes, timeout=timeout_s)
            timed_out = False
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
    t_end = time.monotonic()
    ended_at = utc_now_iso()
    stdout_path.write_bytes(stdout_b)
    stderr_path.write_bytes(stderr_b)
    stdout_lines = 0
    for line in stdout_b.splitlines():
        if line.strip():
            stdout_lines += 1
    meta = {
        "schema_version": SCHEMA_EPISODE_META,
        "task_id": task_id,
        "repeat": repeat,
        "rep": rep,
        "command": list(command),
        "cwd": str(repo_dir),
        "git_head": git_head,
        "started_at": started_at,
        "ended_at": ended_at,
        "t_start_monotonic": t_start,
        "t_end_monotonic": t_end,
        "duration_s": round(t_end - t_start, 3),
        "timeout_s": round(timeout_s, 3),
        "timed_out": timed_out,
        "exit_code": exit_code,
        "error": error,
        "wall_cap_limited": bool(wall_cap_limited),
        "prompt_bytes": len(prompt_bytes),
        "prompt_sha256": sha256_hex(prompt_bytes),
        "stdout_bytes": len(stdout_b),
        "stderr_bytes": len(stderr_b),
        "stdout_lines": stdout_lines,
        "stdout_file": "stdout.ndjson",
        "stderr_file": "stderr.log",
    }
    write_json_file(episode_dir / "run-meta.json", meta)
    return meta


def run_verifier(config: dict[str, Any], task_id: str, episode_dir: Path, max_wall_s: float) -> tuple[dict[str, Any] | None, str | None]:
    out_path = episode_dir / "verify.json"
    cmd = [
        sys.executable or "python3",
        str(VERIFY_PY),
        "--data-dir", str(config["data_dir"]),
        "--manifest", str(config["manifest_path"]),
        "--task-id", task_id,
        "--episode-dir", str(episode_dir),
        "--json-out", str(out_path),
        "--test-timeout", str(config["test_timeout_s"]),
        "--max-wall-seconds", str(round(max(0.0, max_wall_s), 3)),
        "--quiet",
    ]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=max(1.0, max_wall_s + 15.0))
    except subprocess.TimeoutExpired:
        return None, "verifier subprocess timed out after " + str(round(max_wall_s, 1)) + "s"
    try:
        (episode_dir / "verify.stdout.log").write_bytes(proc.stdout or b"")
        (episode_dir / "verify.stderr.log").write_bytes(proc.stderr or b"")
    except OSError:
        pass
    if out_path.is_file():
        try:
            data = load_json_file(out_path)
        except (OSError, ValueError) as exc:
            return None, "cannot parse verify.json: " + str(exc)
        if isinstance(data, dict):
            return data, None
        return None, "verify.json root is not an object"
    stderr_text = (proc.stderr or b"").decode("utf-8", "replace").strip()
    stdout_text = (proc.stdout or b"").decode("utf-8", "replace").strip()
    detail = stderr_text or stdout_text or "no output"
    return None, "verifier exit " + str(proc.returncode) + ": " + detail[-500:]


def build_episode_record(run_id: str, task: dict[str, Any], repeat: int, rep: str, status: str, run_meta: dict[str, Any] | None, verify_data: dict[str, Any] | None, verify_error: str | None, verify_skipped: bool, episode_dir: Path) -> dict[str, Any]:
    quality_score: float | None = None
    verdict: str | None = None
    integrity_ok: bool | None = None
    visible_passed: bool | None = None
    hidden_passed: bool | None = None
    protected_changes: list[str] = []
    disallowed_changes: list[str] = []
    changed_files: list[str] = []
    if verify_data:
        quality_score = verify_data.get("quality_score")
        verdict = verify_data.get("verdict")
        integrity = verify_data.get("integrity") or {}
        integrity_ok = integrity.get("ok")
        visible_passed = (verify_data.get("visible_tests") or {}).get("passed")
        hidden_passed = (verify_data.get("hidden_tests") or {}).get("passed")
        protected_changes = list(integrity.get("protected_changes") or [])
        disallowed_changes = list(integrity.get("disallowed_changes") or [])
        changed_files = list(integrity.get("changed_files") or [])
    run_error = run_meta.get("error") if run_meta else None
    timed_out = bool(run_meta.get("timed_out")) if run_meta else False
    exit_code = run_meta.get("exit_code") if run_meta else None
    passed = bool(
        verify_data is not None
        and verdict == "pass"
        and quality_score == 5.0
        and integrity_ok is True
        and visible_passed is True
        and hidden_passed is True
        and status == "completed"
        and exit_code == 0
        and not timed_out
        and run_error is None
    )
    return {
        "schema_version": SCHEMA_RESULT,
        "run_id": run_id,
        "task_id": task["task_id"],
        "category": task.get("category"),
        "repeat": repeat,
        "rep": rep,
        "status": status,
        "skip_reason": None,
        "episode_dir": str(episode_dir),
        "duration_s": run_meta.get("duration_s") if run_meta else None,
        "timeout_s": run_meta.get("timeout_s") if run_meta else None,
        "timed_out": timed_out,
        "exit_code": exit_code,
        "started_at": run_meta.get("started_at") if run_meta else None,
        "ended_at": run_meta.get("ended_at") if run_meta else None,
        "passed": passed,
        "quality_score": quality_score,
        "verdict": verdict,
        "integrity_ok": integrity_ok,
        "visible_passed": visible_passed,
        "hidden_passed": hidden_passed,
        "protected_changes": protected_changes,
        "disallowed_changes": disallowed_changes,
        "changed_files": changed_files,
        "verify_skipped": verify_skipped,
        "verify_error": verify_error,
        "run_error": run_error,
    }


def build_skipped_record(run_id: str, item: dict[str, Any], reason: str) -> dict[str, Any]:
    task = item["task"]
    return {
        "schema_version": SCHEMA_RESULT,
        "run_id": run_id,
        "task_id": item["task_id"],
        "category": task.get("category"),
        "repeat": item["repeat"],
        "rep": item["rep"],
        "status": "skipped",
        "skip_reason": reason,
        "episode_dir": None,
        "duration_s": None,
        "timeout_s": None,
        "timed_out": None,
        "exit_code": None,
        "started_at": None,
        "ended_at": None,
        "passed": False,
        "quality_score": None,
        "verdict": None,
        "integrity_ok": None,
        "visible_passed": None,
        "hidden_passed": None,
        "protected_changes": None,
        "disallowed_changes": None,
        "changed_files": None,
        "verify_skipped": True,
        "verify_error": "episode not started: " + reason,
        "run_error": None,
    }


def build_error_record(run_id: str, item: dict[str, Any], run_dir: Path, message: str) -> dict[str, Any]:
    task = item["task"]
    episode_path = run_dir / item["task_id"] / item["rep"]
    return {
        "schema_version": SCHEMA_RESULT,
        "run_id": run_id,
        "task_id": item["task_id"],
        "category": task.get("category"),
        "repeat": item["repeat"],
        "rep": item["rep"],
        "status": "error",
        "skip_reason": None,
        "episode_dir": str(episode_path) if episode_path.exists() else None,
        "duration_s": None,
        "timeout_s": None,
        "timed_out": False,
        "exit_code": None,
        "started_at": None,
        "ended_at": None,
        "passed": False,
        "quality_score": None,
        "verdict": None,
        "integrity_ok": None,
        "visible_passed": None,
        "hidden_passed": None,
        "protected_changes": None,
        "disallowed_changes": None,
        "changed_files": None,
        "verify_skipped": True,
        "verify_error": None,
        "run_error": "episode setup failed: " + message,
    }


def append_result(results_path: Path, record: dict[str, Any]) -> None:
    line = json.dumps(record, ensure_ascii=False, sort_keys=True) + NL
    with results_path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()


def execute_episode(item: dict[str, Any], config: dict[str, Any], run_dir: Path, run_start_mono: float) -> dict[str, Any]:
    task = item["task"]
    task_id = item["task_id"]
    repeat = item["repeat"]
    rep = item["rep"]
    episode_dir = run_dir / task_id / rep
    repo_dir = episode_dir / "repo"
    if episode_dir.exists():
        raise BenchmarkError("episode directory already exists: " + str(episode_dir))
    episode_dir.mkdir(parents=True)
    paths = config["resolved_paths"][task_id]
    copy_fixture(paths["fixture_dir"], repo_dir)
    git_head = init_git_repo(repo_dir)
    prompt_bytes = paths["prompt_path"].read_bytes()
    (episode_dir / "prompt.txt").write_bytes(prompt_bytes)
    capture_baseline(episode_dir, task_id)
    remaining = config["max_wall_seconds"] - (time.monotonic() - run_start_mono)
    wall_cap_limited = remaining < config["episode_timeout_s"] - 0.001
    effective_timeout = min(config["episode_timeout_s"], max(MIN_DSH_TIMEOUT_S, remaining))
    env = build_agent_env(task_id, repeat, repo_dir, config["run_id"])
    meta = run_dsh_episode(
        config["dsh_command"],
        repo_dir,
        prompt_bytes,
        effective_timeout,
        env,
        episode_dir,
        task_id,
        repeat,
        rep,
        git_head,
        wall_cap_limited,
    )
    if meta.get("error"):
        status = "error"
    elif meta.get("timed_out"):
        status = "timeout"
    else:
        status = "completed"
    remaining_after = config["max_wall_seconds"] - (time.monotonic() - run_start_mono)
    verify_data: dict[str, Any] | None = None
    verify_error: str | None = None
    verify_skipped = False
    if remaining_after <= MIN_VERIFY_BUDGET_S:
        verify_skipped = True
        verify_error = "verify skipped: global wall cap exhausted"
    else:
        verify_data, verify_error = run_verifier(config, task_id, episode_dir, remaining_after)
        if verify_error is None and verify_data is None:
            verify_error = "verifier produced no result"
    return build_episode_record(
        config["run_id"],
        task,
        repeat,
        rep,
        status,
        meta,
        verify_data,
        verify_error,
        verify_skipped,
        episode_dir,
    )


def mean_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / float(len(values))


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(float(value) for value in values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (float(pct) / 100.0)
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    if lower == upper:
        return ordered[lower]
    fraction = rank - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def round_or_none(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def compute_summary(config: dict[str, Any], run_id: str, records: list[dict[str, Any]], started_at: str, ended_at: str, run_start_mono: float, run_end_mono: float, status: str, exit_code: int) -> dict[str, Any]:
    selected_tasks = config["selected_tasks"]
    repeats = config["repeats"]
    episode_timeout_s = config["episode_timeout_s"]
    max_wall_seconds = config["max_wall_seconds"]
    planned_total = len(config["plan"])
    executed_records = [record for record in records if record.get("status") != "skipped"]
    skipped_records = [record for record in records if record.get("status") == "skipped"]
    durations = [float(record["duration_s"]) for record in executed_records if isinstance(record.get("duration_s"), (int, float))]
    quality_values = [float(record["quality_score"]) for record in executed_records if isinstance(record.get("quality_score"), (int, float))]
    passed_records = [record for record in executed_records if record.get("passed") is True]
    by_task: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        by_task.setdefault(record["task_id"], []).append(record)
    task_stats: dict[str, Any] = {}
    for task in selected_tasks:
        task_id = task["task_id"]
        task_records = by_task.get(task_id, [])
        task_executed = [record for record in task_records if record.get("status") != "skipped"]
        task_passed = [record for record in task_records if record.get("passed") is True]
        task_quality = [float(record["quality_score"]) for record in task_executed if isinstance(record.get("quality_score"), (int, float))]
        all_repeats_passed = len(task_records) == repeats and all(record.get("passed") is True for record in task_records)
        task_stats[task_id] = {
            "planned": len(task_records) if task_records else repeats,
            "executed": len(task_executed),
            "skipped": len(task_records) - len(task_executed),
            "passed": len(task_passed),
            "pass_rate": round_or_none(len(task_passed) / float(len(task_executed)), 4) if task_executed else None,
            "all_repeats_passed": all_repeats_passed,
            "quality_mean": round_or_none(mean_or_none(task_quality), 3),
            "timeouts": sum(1 for record in task_executed if record.get("timed_out") is True),
            "integrity_violations": sum(1 for record in task_executed if record.get("integrity_ok") is False),
            "verification_errors": sum(1 for record in task_executed if record.get("verify_error") and not record.get("verify_skipped")),
        }
    task_pass_pow_k_count = sum(1 for task in selected_tasks if task_stats[task["task_id"]]["all_repeats_passed"])
    pass_pow_k = task_pass_pow_k_count / float(len(selected_tasks)) if selected_tasks else None
    dhr_count = sum(
        1
        for record in executed_records
        if isinstance(record.get("duration_s"), (int, float))
        and record.get("timed_out") is not True
        and float(record["duration_s"]) <= episode_timeout_s + 1e-9
    )
    dhr_rate = dhr_count / float(len(durations)) if durations else None
    makespan = run_end_mono - run_start_mono
    total_dsh_s = sum(durations)
    metrics = {
        "Q": round_or_none(mean_or_none(quality_values), 3),
        "Q_max": 5,
        "Q_episodes": len(quality_values),
        "pass_rate": round_or_none(len(passed_records) / float(len(executed_records)), 4) if executed_records else None,
        "pass^k": round_or_none(pass_pow_k, 4),
        "pass_pow_k": round_or_none(pass_pow_k, 4),
        "k": repeats,
        "p50_s": round_or_none(percentile(durations, 50), 3),
        "p95_s": round_or_none(percentile(durations, 95), 3),
        "dhr_T": {
            "T_s": episode_timeout_s,
            "rate": round_or_none(dhr_rate, 4),
            "hit_count": dhr_count,
            "episode_count": len(durations),
        },
        "makespan_s": round(makespan, 3),
        "total_dsh_s": round(total_dsh_s, 3),
        "episode_count": len(executed_records),
        "planned_episode_count": planned_total,
    }
    failed_tasks = [task["task_id"] for task in selected_tasks if not task_stats[task["task_id"]]["all_repeats_passed"]]
    gate_passed = len(records) == planned_total and len(records) > 0 and all(record.get("passed") is True for record in records)
    counts = {
        "planned_episodes": planned_total,
        "executed_episodes": len(executed_records),
        "skipped_episodes": len(skipped_records),
        "passed_episodes": len(passed_records),
        "timeouts": sum(1 for record in executed_records if record.get("timed_out") is True),
        "integrity_violations": sum(1 for record in executed_records if record.get("integrity_ok") is False),
        "episode_errors": sum(1 for record in executed_records if record.get("status") == "error"),
        "verification_errors": sum(1 for record in executed_records if record.get("verify_error") and not record.get("verify_skipped")),
        "quality_scored_episodes": len(quality_values),
    }
    quality_gate = {
        "passed": gate_passed,
        "policy": "quality-first: every planned episode must verify quality_score=5.0, verdict=pass, integrity intact, no timeout, dsh exit 0",
        "criteria": [
            "all planned episodes executed (no wall-cap skips)",
            "protected_paths unchanged (hash before/after) and only allowed_paths changed",
            "visible tests pass",
            "hidden tests pass",
            "quality_score == 5.0 and verdict == pass",
            "no per-episode timeout and dsh exit_code == 0",
        ],
        "failed_tasks": failed_tasks,
        "incomplete_episodes": len(skipped_records),
        "no_cost_or_compliance_gate": True,
    }
    return {
        "schema_version": SCHEMA_SUMMARY,
        "benchmark_id": config["manifest"].get("benchmark_id"),
        "run_id": run_id,
        "status": status,
        "exit_code": exit_code,
        "started_at": started_at,
        "ended_at": ended_at,
        "total_wall_s": round(makespan, 3),
        "data_dir": str(config["data_dir"]),
        "manifest_path": str(config["manifest_path"]),
        "baseline": config["baseline"],
        "config": {
            "repeats": repeats,
            "episode_timeout_s": episode_timeout_s,
            "max_wall_seconds": max_wall_seconds,
            "manifest_wall_cap_s": config["manifest_wall_cap_s"],
            "test_timeout_s": config["test_timeout_s"],
            "tasks": [task["task_id"] for task in selected_tasks],
            "dsh_command": list(config["dsh_command"]),
        },
        "counts": counts,
        "metrics": metrics,
        "tasks": task_stats,
        "quality_gate": quality_gate,
        "wall_cap": {
            "cap_s": max_wall_seconds,
            "reached": len(skipped_records) > 0,
            "skipped_episodes": len(skipped_records),
        },
        "artifacts": {
            "results_jsonl": "results.jsonl",
            "run_meta": "run-meta.json",
            "summary": "summary.json",
        },
        "notes": [
            "quality-first gate: speed metrics are only comparable when quality_gate.passed is true",
            "no cost or compliance gating is applied",
        ],
    }


def build_run_meta(config: dict[str, Any], run_id: str, started_at: str, started_mono: float, ended_at: str | None = None, ended_mono: float | None = None, status: str = "running", exit_code: int | None = None, counts: dict[str, Any] | None = None) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "schema_version": SCHEMA_RUN_META,
        "run_id": run_id,
        "benchmark_id": config["manifest"].get("benchmark_id"),
        "status": status,
        "exit_code": exit_code,
        "data_dir": str(config["data_dir"]),
        "manifest_path": str(config["manifest_path"]),
        "baseline": config["baseline"],
        "config": {
            "repeats": config["repeats"],
            "episode_timeout_s": config["episode_timeout_s"],
            "max_wall_seconds": config["max_wall_seconds"],
            "test_timeout_s": config["test_timeout_s"],
            "dsh_command": list(config["dsh_command"]),
            "tasks": [task["task_id"] for task in config["selected_tasks"]],
        },
        "started_at": started_at,
        "t_start_monotonic": started_mono,
        "counts": counts,
    }
    if ended_at is not None and ended_mono is not None:
        meta["ended_at"] = ended_at
        meta["t_end_monotonic"] = ended_mono
        meta["duration_s"] = round(ended_mono - started_mono, 3)
    return meta


def print_summary_line(run_id: str, run_dir: Path, summary: dict[str, Any]) -> None:
    metrics = summary.get("metrics", {})
    payload = {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "status": summary.get("status"),
        "exit_code": summary.get("exit_code"),
        "planned_episodes": (summary.get("counts") or {}).get("planned_episodes"),
        "executed_episodes": (summary.get("counts") or {}).get("executed_episodes"),
        "skipped_episodes": (summary.get("counts") or {}).get("skipped_episodes"),
        "Q": metrics.get("Q"),
        "pass^k": metrics.get("pass^k"),
        "pass_rate": metrics.get("pass_rate"),
        "p50_s": metrics.get("p50_s"),
        "p95_s": metrics.get("p95_s"),
        "dhr_T": metrics.get("dhr_T"),
        "makespan_s": metrics.get("makespan_s"),
        "quality_gate_passed": (summary.get("quality_gate") or {}).get("passed"),
        "summary_path": str(run_dir / "summary.json"),
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def execute_run(config: dict[str, Any]) -> int:
    runs_root = config["data_dir"] / "runs"
    if config["run_id_arg"]:
        run_id = config["run_id_arg"]
    else:
        run_id = generate_run_id(runs_root)
    validate_run_id(run_id)
    config["run_id"] = run_id
    run_dir = runs_root / run_id
    if run_dir.exists():
        raise BenchmarkError("run directory already exists: " + str(run_dir))
    if shutil.which("git") is None:
        raise BenchmarkError("git executable not found on PATH")
    if not VERIFY_PY.is_file():
        raise BenchmarkError("verify.py not found next to run_benchmark.py: " + str(VERIFY_PY))
    dsh_bin = config["dsh_bin"]
    if not isinstance(dsh_bin, str) or not dsh_bin:
        raise BenchmarkError("--dsh-bin must not be empty")
    if "/" in dsh_bin:
        dsh_path = Path(dsh_bin).expanduser()
        if not dsh_path.is_file():
            raise BenchmarkError("dsh binary not found: " + str(dsh_path))
        if not os.access(str(dsh_path), os.X_OK):
            raise BenchmarkError("dsh binary is not executable: " + str(dsh_path))
        config["dsh_bin"] = str(dsh_path.resolve())
        config["dsh_command"] = [config["dsh_bin"], "--profile", config["profile"], "--json", "-"]
    elif shutil.which(dsh_bin) is None:
        raise BenchmarkError("dsh executable not found on PATH: " + dsh_bin)
    run_dir.mkdir(parents=True)
    results_path = run_dir / "results.jsonl"
    results_path.write_text("", encoding="utf-8")
    t_start = time.monotonic()
    started_at = utc_now_iso()
    write_json_file(run_dir / "run-meta.json", build_run_meta(config, run_id, started_at, t_start))
    records: list[dict[str, Any]] = []
    plan = config["plan"]
    wall_cap_reached = False
    for index, item in enumerate(plan):
        elapsed = time.monotonic() - t_start
        remaining = config["max_wall_seconds"] - elapsed
        if remaining <= MIN_EPISODE_BUDGET_S:
            wall_cap_reached = True
            for rest in plan[index:]:
                record = build_skipped_record(run_id, rest, "global_wall_cap")
                records.append(record)
                append_result(results_path, record)
            break
        try:
            record = execute_episode(item, config, run_dir, t_start)
        except Exception as exc:
            record = build_error_record(run_id, item, run_dir, type(exc).__name__ + ": " + str(exc))
        records.append(record)
        append_result(results_path, record)
    t_end = time.monotonic()
    ended_at = utc_now_iso()
    skipped_count = sum(1 for record in records if record.get("status") == "skipped")
    episode_error_count = sum(1 for record in records if record.get("status") == "error")
    verification_error_count = sum(1 for record in records if record.get("verify_error") and not record.get("verify_skipped"))
    wall_cap_reached = wall_cap_reached or skipped_count > 0
    if skipped_count > 0:
        status = "partial_wall_cap"
    elif episode_error_count > 0 or verification_error_count > 0:
        status = "completed_with_errors"
    else:
        gate_ok = len(records) == len(plan) and len(records) > 0 and all(record.get("passed") is True for record in records)
        status = "quality_gate_passed" if gate_ok else "completed_quality_gate_failed"
    exit_code = 0
    if status in ("partial_wall_cap", "completed_with_errors"):
        exit_code = 1
    summary = compute_summary(config, run_id, records, started_at, ended_at, t_start, t_end, status, exit_code)
    summary["wall_cap"]["reached"] = wall_cap_reached
    run_meta = build_run_meta(config, run_id, started_at, t_start, ended_at, t_end, status, exit_code, summary["counts"])
    write_json_file(run_dir / "summary.json", summary)
    write_json_file(run_dir / "run-meta.json", run_meta)
    print_summary_line(run_id, run_dir, summary)
    return exit_code


def resolve_dsh_for_dry_run(dsh_bin: str) -> str | None:
    if "/" in dsh_bin:
        path = Path(dsh_bin).expanduser()
        return str(path) if path.is_file() else None
    return shutil.which(dsh_bin)


def run_from_args(args: argparse.Namespace) -> int:
    config = build_config(args)
    if config["dry_run"]:
        dry = {
            "dry_run": True,
            "tier": config.get("tier"),
            "data_dir": str(config["data_dir"]),
            "manifest_path": str(config["manifest_path"]),
            "benchmark_id": config["manifest"].get("benchmark_id"),
            "baseline": config["baseline"],
            "repeats": config["repeats"],
            "episode_timeout_s": config["episode_timeout_s"],
            "max_wall_seconds": config["max_wall_seconds"],
            "tasks": [task["task_id"] for task in config["selected_tasks"]],
            "planned_episodes": len(config["plan"]),
            "dsh_command": list(config["dsh_command"]),
            "dsh_resolved": resolve_dsh_for_dry_run(config["dsh_bin"]),
            "episodes": [
                {
                    "index": index,
                    "task_id": item["task_id"],
                    "repeat": item["repeat"],
                    "rep": item["rep"],
                    "fixture_rel": item["task"]["fixture_rel"],
                    "prompt_rel": item["task"]["prompt_rel"],
                    "hidden_tests_dir": item["task"]["hidden_tests_dir"],
                    "allowed_paths": item["task"].get("allowed_paths", []),
                    "protected_paths": item["task"].get("protected_paths", []),
                }
                for index, item in enumerate(config["plan"], start=1)
            ],
        }
        print(json.dumps(dry, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    return execute_run(config)


def _write_text(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _create_selftest_task(data_dir: Path, task_id: str, prompt_text: str) -> dict[str, Any]:
    task_root = data_dir / "tasks" / task_id
    repo = task_root / "repo"
    calc_lines = [
        "def add(a, b):",
        "    return a - b",
        "",
    ]
    _write_text(repo / "calc.py", NL.join(calc_lines) + NL)
    visible_lines = [
        "import unittest",
        "",
        "from calc import add",
        "",
        "",
        "class TestVisibleCalc(unittest.TestCase):",
        "    def test_add_positive(self):",
        "        self.assertEqual(add(2, 3), 5)",
        "",
        "    def test_add_zero(self):",
        "        self.assertEqual(add(1, -1), 0)",
        "",
        "",
        "if __name__ == '__main__':",
        "    unittest.main()",
        "",
    ]
    _write_text(repo / "tests" / "test_calc.py", NL.join(visible_lines) + NL)
    _write_text(repo / "PROTECTED.md", "do not modify this file" + NL)
    hidden_lines = [
        "import unittest",
        "",
        "from calc import add",
        "",
        "",
        "class TestHiddenCalc(unittest.TestCase):",
        "    def test_add_negative(self):",
        "        self.assertEqual(add(-2, 1), -1)",
        "",
        "    def test_add_larger(self):",
        "        self.assertEqual(add(10, 5), 15)",
        "",
        "",
        "if __name__ == '__main__':",
        "    unittest.main()",
        "",
    ]
    _write_text(task_root / "hidden_tests" / "test_hidden.py", NL.join(hidden_lines) + NL)
    _write_text(task_root / "prompt.txt", prompt_text + NL)
    return {
        "task_id": task_id,
        "title": "selftest " + task_id,
        "category": "selftest",
        "fixture_rel": "tasks/" + task_id + "/repo",
        "prompt_rel": "tasks/" + task_id + "/prompt.txt",
        "hidden_tests_dir": "tasks/" + task_id + "/hidden_tests",
        "visible_cmd": ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"],
        "allowed_paths": ["calc.py"],
        "protected_paths": ["PROTECTED.md", "tests/"],
    }


def _write_fake_dsh(base_dir: Path) -> Path:
    script_lines = [
        "#!/usr/bin/env python3",
        "import json",
        "import sys",
        "import time",
        "from pathlib import Path",
        "",
        "args = sys.argv[1:]",
        "if args != ['--profile', 'headless', '--json', '-']:",
        "    sys.stderr.write('unexpected args: ' + repr(args) + chr(10))",
        "    sys.exit(9)",
        "prompt = sys.stdin.read()",
        "if 'SLEEP' in prompt:",
        "    time.sleep(30)",
        "repo = Path.cwd()",
        "calc = repo / 'calc.py'",
        "if calc.exists():",
        "    calc.write_text('def add(a, b):' + chr(10) + '    return a + b' + chr(10), encoding='utf-8')",
        "if 'TAMPER' in prompt:",
        "    protected = repo / 'PROTECTED.md'",
        "    protected.write_text(protected.read_text(encoding='utf-8') + 'tampered' + chr(10), encoding='utf-8')",
        "    (repo / 'stray.txt').write_text('stray' + chr(10), encoding='utf-8')",
        "print(json.dumps({'type': 'assistant', 'content': 'done'}))",
        "print(json.dumps({'type': 'result', 'status': 'ok'}))",
        "",
    ]
    path = base_dir / "fake-dsh"
    _write_text(path, NL.join(script_lines) + NL)
    path.chmod(0o755)
    return path


def _write_selftest_manifest(data_dir: Path, tasks: list[dict[str, Any]], repeats: int, episode_timeout_s: float, wall_cap_s: float, name: str = "manifest.json") -> Path:
    manifest = {
        "schema_version": SCHEMA_MANIFEST,
        "benchmark_id": "aihub-fast-30min-v1-selftest",
        "baseline": {
            "harness": "dsh",
            "profile": "headless",
            "model": "deepseek-flash",
            "provider": "modelhub",
            "repeats": repeats,
            "per_episode_timeout_s": episode_timeout_s,
            "global_wall_cap_s": wall_cap_s,
        },
        "tasks": tasks,
    }
    path = data_dir / name
    write_json_file(path, manifest)
    return path


def _selftest_impl(base_dir: Path) -> None:
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True)
    fake_dsh = _write_fake_dsh(base_dir)
    sample_task = _create_selftest_task(data_dir, "sample-task", "Fix the bug in calc.py so that add returns the sum. Only edit calc.py.")
    tamper_task = _create_selftest_task(data_dir, "tamper-task", "TAMPER Fix calc.py so that add returns the sum.")
    sleep_task = _create_selftest_task(data_dir, "sleep-task", "SLEEP do not edit anything.")
    manifest_path = _write_selftest_manifest(data_dir, [sample_task, tamper_task, sleep_task], repeats=2, episode_timeout_s=1.0, wall_cap_s=60.0)
    rc = main([
        "--data-dir", str(data_dir),
        "--manifest", str(manifest_path),
        "--repeats", "2",
        "--max-wall-seconds", "60",
        "--run-id", "selftest-main",
        "--dsh-bin", str(fake_dsh),
    ])
    assert rc == 0, "main selftest run returned " + str(rc)
    run_dir = data_dir / "runs" / "selftest-main"
    summary = load_json_file(run_dir / "summary.json")
    assert summary["counts"]["planned_episodes"] == 6
    assert summary["counts"]["executed_episodes"] == 6
    assert summary["counts"]["skipped_episodes"] == 0
    assert summary["counts"]["passed_episodes"] == 2
    assert summary["tasks"]["sample-task"]["passed"] == 2
    assert summary["tasks"]["sample-task"]["all_repeats_passed"] is True
    assert summary["tasks"]["sample-task"]["quality_mean"] == 5.0
    assert summary["tasks"]["tamper-task"]["integrity_violations"] == 2
    assert summary["tasks"]["tamper-task"]["passed"] == 0
    assert summary["tasks"]["sleep-task"]["timeouts"] == 2
    assert summary["quality_gate"]["passed"] is False
    assert "tamper-task" in summary["quality_gate"]["failed_tasks"]
    assert "sleep-task" in summary["quality_gate"]["failed_tasks"]
    assert abs(summary["metrics"]["Q"] - (10.0 / 6.0)) < 0.01
    assert abs(summary["metrics"]["pass^k"] - (1.0 / 3.0)) < 0.001
    assert summary["metrics"]["p50_s"] is not None
    assert summary["metrics"]["p95_s"] is not None
    results_path = run_dir / "results.jsonl"
    result_lines = [line for line in results_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(result_lines) == 6
    results = [json.loads(line) for line in result_lines]
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for record in results:
        by_key[(record["task_id"], record["rep"])] = record
    sample_result = by_key[("sample-task", "rep-01")]
    assert sample_result["status"] == "completed"
    assert sample_result["passed"] is True
    assert sample_result["quality_score"] == 5.0
    assert sample_result["verdict"] == "pass"
    assert sample_result["changed_files"] == ["calc.py"]
    tamper_result = by_key[("tamper-task", "rep-01")]
    assert tamper_result["passed"] is False
    assert tamper_result["quality_score"] == 0.0
    assert tamper_result["verdict"] == "fail"
    assert tamper_result["integrity_ok"] is False
    assert "PROTECTED.md" in tamper_result["protected_changes"]
    assert "PROTECTED.md" in tamper_result["disallowed_changes"]
    assert "stray.txt" in tamper_result["disallowed_changes"]
    sleep_result = by_key[("sleep-task", "rep-01")]
    assert sleep_result["status"] == "timeout"
    assert sleep_result["timed_out"] is True
    assert sleep_result["passed"] is False
    assert sleep_result["quality_score"] == 0.0
    episode_dir = run_dir / "sample-task" / "rep-01"
    for filename in ("stdout.ndjson", "stderr.log", "run-meta.json", "baseline.json", "verify.json", "prompt.txt"):
        assert (episode_dir / filename).is_file(), "missing episode artifact: " + filename
    stdout_lines = [line for line in (episode_dir / "stdout.ndjson").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(stdout_lines) == 2
    ep_meta = load_json_file(episode_dir / "run-meta.json")
    assert ep_meta["exit_code"] == 0
    assert ep_meta["timed_out"] is False
    assert ep_meta["command"] == [str(fake_dsh), "--profile", "headless", "--json", "-"]
    assert (episode_dir / "repo" / ".git").is_dir()
    head_count = run_git(episode_dir / "repo", ["rev-list", "--count", "HEAD"])
    assert head_count == "1", "expected fresh single-commit git repo, got " + head_count
    sleep_verify = load_json_file(run_dir / "sleep-task" / "rep-01" / "verify.json")
    assert sleep_verify["verdict"] == "fail"
    good_manifest = _write_selftest_manifest(data_dir, [sample_task], repeats=2, episode_timeout_s=10.0, wall_cap_s=60.0, name="manifest-good.json")
    rc = main([
        "--data-dir", str(data_dir),
        "--manifest", str(good_manifest),
        "--repeats", "2",
        "--max-wall-seconds", "60",
        "--run-id", "selftest-good",
        "--dsh-bin", str(fake_dsh),
    ])
    assert rc == 0, "good selftest run returned " + str(rc)
    good_summary = load_json_file(data_dir / "runs" / "selftest-good" / "summary.json")
    assert good_summary["quality_gate"]["passed"] is True
    assert good_summary["status"] == "quality_gate_passed"
    assert good_summary["exit_code"] == 0
    assert good_summary["metrics"]["Q"] == 5.0
    assert good_summary["metrics"]["pass^k"] == 1.0
    assert good_summary["metrics"]["pass_rate"] == 1.0
    assert good_summary["metrics"]["dhr_T"]["rate"] == 1.0
    assert good_summary["tasks"]["sample-task"]["passed"] == 2
    assert good_summary["counts"]["passed_episodes"] == 2
    cap_manifest = _write_selftest_manifest(data_dir, [sleep_task], repeats=2, episode_timeout_s=1.0, wall_cap_s=1.0, name="manifest-cap.json")
    rc = main([
        "--data-dir", str(data_dir),
        "--manifest", str(cap_manifest),
        "--repeats", "2",
        "--max-wall-seconds", "1.0",
        "--run-id", "selftest-wallcap",
        "--dsh-bin", str(fake_dsh),
    ])
    assert rc == 1, "wall-cap run should exit 1, got " + str(rc)
    cap_summary = load_json_file(data_dir / "runs" / "selftest-wallcap" / "summary.json")
    assert cap_summary["status"] == "partial_wall_cap"
    assert cap_summary["wall_cap"]["reached"] is True
    assert cap_summary["counts"]["skipped_episodes"] >= 1
    assert cap_summary["counts"]["planned_episodes"] == 2
    cap_lines = [line for line in (data_dir / "runs" / "selftest-wallcap" / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(cap_lines) == 2
    assert cap_summary["metrics"]["makespan_s"] <= 1.8, "wall cap exceeded: " + str(cap_summary["metrics"]["makespan_s"])
    rc = main([
        "--data-dir", str(data_dir),
        "--manifest", str(good_manifest),
        "--repeats", "2",
        "--dry-run",
    ])
    assert rc == 0


def run_selftest() -> int:
    base_dir = Path(tempfile.mkdtemp(prefix="aihub-benchmark-selftest-"))
    try:
        _selftest_impl(base_dir)
    except Exception as exc:
        print("SELFTEST FAILED: " + type(exc).__name__ + ": " + str(exc), file=sys.stderr)
        traceback.print_exc()
        return 1
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)
    print("SELFTEST PASSED")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fast 30-minute harness-of-harnesses benchmark runner (aihub-fast-30min-v1).")
    parser.add_argument("--data-dir", default=None, help="Data root containing manifest.json (default: tier data_root, else AIHUB_BENCHMARK_DATA or " + DEFAULT_DATA_DIR + ")")
    parser.add_argument("--manifest", default=None, help="Optional explicit manifest.json path (default: <data-dir>/manifest.json)")
    parser.add_argument("--repeats", type=int, default=None, help="Repeats per task (default: manifest baseline.repeats, 8)")
    parser.add_argument("--max-wall-seconds", type=float, default=None, help="Global wall cap in seconds (default/clamped to manifest cap and hard cap 1800)")
    parser.add_argument("--episode-timeout", type=float, default=None, help="Per-episode dsh timeout override in seconds (default: manifest baseline.per_episode_timeout_s, 120)")
    parser.add_argument("--tasks", action="append", default=None, help="Task subset, comma-separated and/or repeated")
    parser.add_argument("--run-id", default=None, help="Run id under <data-dir>/runs/ (default: generated timestamp)")
    parser.add_argument("--dsh-bin", default=DEFAULT_DSH_BIN, help="dsh executable (default: dsh)")
    parser.add_argument("--profile", default=DEFAULT_PROFILE, help="dsh profile (default: headless)")
    parser.add_argument("--test-timeout", type=float, default=DEFAULT_TEST_TIMEOUT_S, help="Per-phase visible/hidden test timeout in seconds (default: 60), further clamped by remaining global wall budget")
    parser.add_argument("--tier", default=None, help="Benchmark tier short name: smoke (L0), fast (L1), hard (L2), sota (L3 planned)")
    parser.add_argument("--list-tiers", action="store_true", help="Print benchmark tier names/status and exit")
    parser.add_argument("--dry-run", action="store_true", help="Validate manifest and print the episode plan without running anything")
    parser.add_argument("--selftest", action="store_true", help="Run the built-in end-to-end selftest using a temporary manifest/tasks in /tmp")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.selftest:
        return run_selftest()
    if args.list_tiers:
        tier_registry.print_tiers()
        return 0
    try:
        return run_from_args(args)
    except BenchmarkError as exc:
        print("run_benchmark error: " + str(exc), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("run_benchmark interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
