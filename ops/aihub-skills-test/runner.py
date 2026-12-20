#!/usr/bin/env python3
"""Empirical pilot runner: 4 DSH coding tasks x 3 skill conditions.

Scope
-----
Tasks (from /hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/tasks):
  task1-bugfix-intervals, task2-feature-csvstats, task3-migration-config, lru-cache
Conditions:
  baseline              original task prompt, no skill injected
  karpathy-guidelines   + full andrej-karpathy-skills/skills/karpathy-guidelines/SKILL.md
  systematic-debugging  + full obra/superpowers/skills/systematic-debugging/SKILL.md
Model/harness:
  independent DSH headless child session per episode (`dsh --profile headless --json -`),
  provider modelhub / model deepseek-flash / reasoningEffort=max (from DSH profile config),
  120 s episode timeout, all 12 episodes launched concurrently.

Isolation & safety
------------------
- Every episode runs in its own fixture copy + fresh git repo under
  runs/<run_id>/work/<condition>/<task_id>/repo.
- Child DSH homes live under /tmp/aihub-skills-pilot-homes/, are copied from the
  current session HOME's .dsh/.config (no hard-coded credential paths), and are
  deleted after each episode. Credentials are never printed or written into the
  working directory; child stdout/stderr is redacted via run_sixarm.redact.
- Verification uses the benchmark's own verify.py (visible tests, hidden tests,
  integrity gate). The benchmark repo / shared data are only read, never modified
  (bytecode writing is disabled before importing benchmark modules).

Outputs
-------
  runs/<run_id>/records.json                 raw per-episode records + metadata
  runs/<run_id>/run-config.json              prompts/skills hashes, effective config
  runs/<run_id>/effective-config.txt         selected effective DSH model config lines
  runs/<run_id>/runner.log                   progress log
  runs/<run_id>/work/<cond>/<task>/...       repo, prompt.txt, baseline.json, dsh logs,
                                             verify.json, trace-summary.json, diff.patch
  prompts/<cond>/<task>.prompt.txt           exact prompts injected (all conditions)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

# Never write .pyc into the benchmark repo or anywhere else.
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True

WORKDIR = Path(__file__).resolve().parent
DATA_DIR = Path("/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1")
BENCH_DIR = Path("/home/mch/ai_hub/ops/aihub-benchmark")
sys.path.insert(0, str(BENCH_DIR))

import verify as verifier  # noqa: E402
import run_sixarm as sixarm  # noqa: E402
import harness_mesh_mvp as mesh  # noqa: E402

TASKS = [
    "task1-bugfix-intervals",
    "task2-feature-csvstats",
    "task3-migration-config",
    "lru-cache",
]

SKILL_CONDITIONS = {
    "karpathy-guidelines": {
        "skill_name": "karpathy-guidelines",
        "skill_rel": "skills-extracted/skills/karpathy-guidelines/SKILL.md",
        "skill_repo": "multica-ai/andrej-karpathy-skills",
        "skill_archive": "/home/mch/aihub-vendor/skills/andrej-karpathy-skills/andrej-karpathy-skills-2c606141936f.tar.gz",
        "skill_commit": "2c606141936f1eeef17fa3043a72095b4765b9c2",
        "selection_note": "Sole skill in the andrej-karpathy-skills archive.",
    },
    "systematic-debugging": {
        "skill_name": "systematic-debugging",
        "skill_rel": "skills-extracted/obra/skills/systematic-debugging/SKILL.md",
        "skill_repo": "obra/superpowers",
        "skill_archive": "/home/mch/aihub-vendor/skills/obra-superpowers/obra-superpowers-522986dabe61.tar.gz",
        "skill_commit": "522986dabe61efd8bee711a6ffe30df679cf6195",
        "selection_note": "Chosen over test-driven-development because it is triggered by bugs and failing tests in all four tasks and does not conflict with the benchmark's edit-only-file constraints as directly as TDD's test-first mandate.",
    },
}

CONDITIONS = ["baseline", "karpathy-guidelines", "systematic-debugging"]
DEFAULT_TIMEOUT_S = 120.0
DEFAULT_WORKERS = 12
HOMES_ROOT = Path("/tmp/aihub-skills-pilot-homes")
MODEL = sixarm.MODEL
EXPECTED_REASONING_EFFORT = "max"

SKILL_PROMPT_TEMPLATE = (
    "# Skill Instructions: {condition}\n\n"
    "You MUST apply the following skill guidance while completing the coding task that follows. "
    "The skill file (SKILL.md) is injected verbatim between the markers below and is part of your "
    "instructions for this run. If the skill text refers to other files in its skill's directory, "
    "those supporting files are not available in this environment; apply the guidance provided here. "
    "The task's own requirements and constraints remain in force.\n\n"
    "<<<BEGIN SKILL.md: {condition}>>>\n"
    "{skill_raw}"
    "<<<END SKILL.md: {condition}>>>\n\n"
    "---\n\n"
    "## Task\n\n"
    "{base_prompt}"
)

_log_lock = threading.Lock()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def truncate(text: object, limit: int = 1200) -> str:
    s = "" if text is None else str(text)
    if len(s) <= limit:
        return s
    return s[:limit] + f"...<truncated {len(s) - limit} chars>"


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def build_prompt(condition: str, base_prompt: str, skill_raw: str | None) -> str:
    if condition == "baseline":
        if skill_raw is not None:
            raise ValueError("baseline must not receive skill content")
        return base_prompt
    if skill_raw is None:
        raise ValueError("skill condition requires skill content")
    if not skill_raw.endswith("\n"):
        skill_raw = skill_raw + "\n"
    return SKILL_PROMPT_TEMPLATE.format(condition=condition, skill_raw=skill_raw, base_prompt=base_prompt)


def prepare_episode(task: dict, ep: Path, prompt: str) -> Path:
    if ep.exists():
        shutil.rmtree(ep)
    ep.mkdir(parents=True)
    repo = ep / "repo"
    sixarm.copy_fixture(DATA_DIR / task["fixture_rel"], repo)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "pilot@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "AIHub Skills Pilot"], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "initial"], cwd=repo, check=True)
    (ep / "prompt.txt").write_text(prompt, encoding="utf-8")
    verifier.snapshot_episode(ep, ep / "baseline.json", task["task_id"])
    return repo


def analyze_trace(stdout_path: Path, stderr_path: Path) -> dict:
    raw = stdout_path.read_bytes() if stdout_path.exists() else b""
    text = raw.decode("utf-8", "replace")
    events = []
    parse_errors = 0
    non_json_lines = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            parse_errors += 1
            non_json_lines += 1
    counts: Counter = Counter()
    usage = {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0, "cacheReadTokens": 0}
    by_tool: Counter = Counter()
    tool_sequence = []
    thinking_blocks = 0
    thinking_chars = 0
    steps = 0
    turns = 0
    final_text = None
    final_reason = None
    session_id = None
    cwd = None
    error_events = []
    bash_cmds = []
    for event in events:
        if not isinstance(event, dict):
            continue
        etype = event.get("type", "unknown")
        counts[etype] += 1
        if etype == "session":
            session_id = event.get("sessionId")
            cwd = event.get("cwd")
        elif etype == "status":
            phase = event.get("phase")
            if phase == "step_end":
                steps += 1
                u = event.get("usage") or {}
                for key in usage:
                    try:
                        usage[key] += int(u.get(key) or 0)
                    except (TypeError, ValueError):
                        pass
            elif phase == "turn_end":
                turns += 1
        elif etype == "thinking":
            thinking_blocks += 1
            thinking_chars += len(event.get("text") or "")
        elif etype == "tool_call":
            tool = event.get("tool") or "unknown"
            by_tool[tool] += 1
            raw_input = event.get("input")
            if tool == "bash" and isinstance(raw_input, dict):
                bash_cmds.append(str(raw_input.get("command") or ""))
            tool_sequence.append(
                {
                    "tool": tool,
                    "input": truncate(json.dumps(raw_input, ensure_ascii=False), 600),
                }
            )
        elif etype == "final":
            final_text = event.get("text")
            reason = event.get("reason") or {}
            final_reason = reason.get("kind") if isinstance(reason, dict) else str(reason)
        elif etype in ("error", "fatal", "turn_error"):
            error_events.append(truncate(json.dumps(event, ensure_ascii=False), 500))
    test_cmd_count = sum(1 for c in bash_cmds if ("unittest" in c or "pytest" in c or "test" in c))
    stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
    return {
        "event_counts": dict(counts),
        "parse_errors": parse_errors,
        "non_json_lines": non_json_lines,
        "session_id": session_id,
        "cwd": cwd,
        "turns": turns,
        "steps": steps,
        "tool_call_count": len(tool_sequence),
        "tool_calls_by_name": dict(by_tool),
        "bash_command_count": len(bash_cmds),
        "test_command_count": test_cmd_count,
        "bash_commands": [truncate(c, 400) for c in bash_cmds],
        "thinking_blocks": thinking_blocks,
        "thinking_chars": thinking_chars,
        "usage": usage,
        "final_reason_kind": final_reason,
        "final_text": final_text,
        "final_chars": len(final_text) if final_text else 0,
        "error_events": error_events,
        "tool_sequence": tool_sequence,
        "stderr_tail": truncate(stderr_text[-2000:], 2000),
    }


def capture_diff(repo: Path, ep: Path) -> dict:
    """Capture the post-run diff (including untracked files) of the episode repo."""
    out = {"diff_patch": "diff.patch", "files": [], "added_lines": 0, "removed_lines": 0}
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True, timeout=30
        )
        out["status_porcelain"] = [line for line in status.stdout.splitlines() if line.strip()]
        subprocess.run(["git", "add", "-A", "-N"], cwd=repo, check=True, capture_output=True, timeout=30)
        # Compare the full worktree against the initial commit so that
        # modifications, new files, and deletions are all represented.
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--no-renames", "--no-color"], cwd=repo, capture_output=True, timeout=30
        )
        (ep / "diff.patch").write_bytes(diff.stdout)
        num = subprocess.run(
            ["git", "diff", "HEAD", "--no-renames", "--numstat"], cwd=repo, capture_output=True, text=True, timeout=30
        )
        files = []
        added = removed = 0
        for line in num.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            a, r, path = parts
            try:
                ai, ri = int(a), int(r)
            except ValueError:
                ai = ri = None
            files.append({"path": path, "added": ai, "removed": ri})
            added += ai or 0
            removed += ri or 0
        out["files"] = files
        out["added_lines"] = added
        out["removed_lines"] = removed
        out["diff_bytes"] = len(diff.stdout)
    except Exception as exc:  # pragma: no cover - defensive
        out["error"] = str(exc)[:300]
    return out


def run_episode(
    condition: str,
    task: dict,
    prompt: str,
    prompt_sha256: str,
    skill_sha256: str | None,
    base_prompt_sha256: str,
    run_dir: Path,
    timeout_s: float,
    log_fn,
) -> dict:
    tid = task["task_id"]
    ep = run_dir / "work" / condition / tid
    t0 = time.monotonic()
    log_fn(f"EPISODE_START condition={condition} task={tid}")
    repo = prepare_episode(task, ep, prompt)
    setup_s = round(time.monotonic() - t0, 3)
    home = HOMES_ROOT / f"{run_dir.name}__{condition}__{tid}"
    if home.parent.resolve() != HOMES_ROOT.resolve() or not home.name.startswith(run_dir.name + "__"):
        raise RuntimeError(f"refusing unexpected child home path: {home}")
    dispatch_t0 = time.monotonic()
    dsh_meta = mesh.run_dsh(prompt, repo, home, timeout_s, ep / "dsh")
    dispatch_s = round(time.monotonic() - dispatch_t0, 3)
    verify_t0 = time.monotonic()
    verify_result = None
    verify_error = None
    try:
        verify_result = verifier.verify_episode(
            data_dir=DATA_DIR,
            manifest_path=str(DATA_DIR / "manifest.json"),
            task_id=tid,
            episode_dir=ep,
            test_timeout_s=60,
            max_wall_seconds=None,
        )
        write_json(ep / "verify.json", verify_result)
    except Exception as exc:
        verify_error = str(exc)[:300]
    verify_s = round(time.monotonic() - verify_t0, 3)
    trace_error = None
    try:
        trace = analyze_trace(ep / "dsh.stdout.log", ep / "dsh.stderr.log")
        write_json(ep / "trace-summary.json", trace)
    except Exception as exc:
        trace_error = str(exc)[:300]
        trace = {
            "event_counts": {},
            "parse_errors": 0,
            "session_id": None,
            "turns": 0,
            "steps": 0,
            "tool_call_count": 0,
            "tool_calls_by_name": {},
            "bash_command_count": 0,
            "test_command_count": 0,
            "bash_commands": [],
            "thinking_blocks": 0,
            "thinking_chars": 0,
            "usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0, "cacheReadTokens": 0},
            "final_reason_kind": None,
            "final_text": None,
            "final_chars": 0,
            "error_events": [],
            "tool_sequence": [],
            "stderr_tail": "",
        }
    try:
        diff = capture_diff(repo, ep)
    except Exception as exc:
        diff = {"diff_patch": "diff.patch", "files": [], "added_lines": 0, "removed_lines": 0, "error": str(exc)[:300]}
    episode_total_s = round(time.monotonic() - t0, 3)

    verdict = verify_result.get("verdict") if verify_result else None
    quality = verify_result.get("quality_score") if verify_result else None
    timed_out = bool(dsh_meta.get("timed_out"))
    exit_code = dsh_meta.get("exit_code")
    run_error = dsh_meta.get("error")
    passed = bool(verdict == "pass" and not timed_out and exit_code == 0 and run_error is None)
    integrity = (verify_result or {}).get("integrity")
    vt = (verify_result or {}).get("visible_tests") or {}
    ht = (verify_result or {}).get("hidden_tests") or {}
    trace_brief = {
        k: trace[k]
        for k in (
            "event_counts",
            "parse_errors",
            "session_id",
            "turns",
            "steps",
            "tool_call_count",
            "tool_calls_by_name",
            "bash_command_count",
            "test_command_count",
            "thinking_blocks",
            "thinking_chars",
            "usage",
            "final_reason_kind",
            "final_chars",
            "error_events",
            "stderr_tail",
        )
    }
    trace_brief["final_text_tail"] = truncate(trace.get("final_text"), 500)
    record = {
        "condition": condition,
        "task_id": tid,
        "title": task.get("title"),
        "category": task.get("category"),
        "started_at": dsh_meta.get("started_at"),
        "ended_at": utc_now_iso(),
        "prompt_sha256": prompt_sha256,
        "base_prompt_sha256": base_prompt_sha256,
        "skill_sha256": skill_sha256,
        "setup_s": setup_s,
        "dispatch_s": dispatch_s,
        "harness_wall_s": dsh_meta.get("wall_s"),
        "wall_s": dsh_meta.get("wall_s"),
        "timeout_s": dsh_meta.get("timeout_s"),
        "timed_out": timed_out,
        "exit_code": exit_code,
        "run_error": run_error,
        "verify_error": verify_error,
        "verify_s": verify_s,
        "episode_total_s": episode_total_s,
        "verdict": verdict,
        "quality_score": quality,
        "quality_score_max": (verify_result or {}).get("quality_score_max"),
        "passed": passed,
        "reasons": (verify_result or {}).get("reasons"),
        "integrity_ok": integrity.get("ok") if isinstance(integrity, dict) else None,
        "integrity": integrity,
        "visible_pass_ratio": vt.get("pass_ratio"),
        "visible_tests_run": vt.get("tests_run"),
        "visible_failures": vt.get("failures"),
        "visible_errors": vt.get("errors"),
        "hidden_pass_ratio": ht.get("pass_ratio"),
        "hidden_tests_run": ht.get("tests_run"),
        "hidden_failures": ht.get("failures"),
        "hidden_errors": ht.get("errors"),
        "diff": diff,
        "trace": trace_brief,
        "trace_error": trace_error,
        "episode_dir": str(ep),
        "verify_json": str(ep / "verify.json"),
        "dsh_stdout_log": str(ep / "dsh.stdout.log"),
        "dsh_stderr_log": str(ep / "dsh.stderr.log"),
    }
    write_json(ep / "run-meta.json", record)
    log_fn(
        "EPISODE_DONE "
        + json.dumps(
            {
                "condition": condition,
                "task": tid,
                "passed": passed,
                "verdict": verdict,
                "quality": quality,
                "wall_s": dsh_meta.get("wall_s"),
                "timeout": timed_out,
                "exit_code": exit_code,
                "tool_calls": trace["tool_call_count"],
                "trace_error": trace_error,
                "error": run_error or verify_error,
            },
            ensure_ascii=False,
        )
    )
    return record


def effective_dsh_config_evidence(run_dir: Path, key: str) -> dict:
    """Record the effective default-model config used by child DSH sessions."""
    evidence = {"dsh_version": None, "model": MODEL, "expected_reasoning_effort": EXPECTED_REASONING_EFFORT}
    try:
        ver = subprocess.run(["dsh", "--version"], capture_output=True, text=True, timeout=20)
        evidence["dsh_version"] = (ver.stdout or ver.stderr).strip().splitlines()[0][:160]
    except Exception as exc:
        evidence["dsh_version_error"] = str(exc)[:200]
    try:
        env = os.environ.copy()
        env["DSH_HOME"] = str(Path.home() / ".dsh")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        dump = subprocess.run(
            ["dsh", "--profile", "headless", "--dump-config"],
            capture_output=True,
            env=env,
            timeout=60,
        )
        text = sixarm.redact(dump.stdout or b"", key).decode("utf-8", "replace")
        lines = text.splitlines()
        selected = []
        for idx, line in enumerate(lines):
            if line.strip() == "- id: agent-default-model":
                selected.append("\n".join(lines[idx : idx + 8]))
            if line.strip() == "modelhub:" and idx + 1 < len(lines) and "apiKeyEnv" in lines[idx + 1]:
                selected.append("\n".join(lines[idx : idx + 6]))
        body = "\n\n".join(selected) if selected else "(agent-default-model/modelhub blocks not found)"
        (run_dir / "effective-config.txt").write_text(
            "# Effective DSH headless config (selected lines only; redacted)\n" + body + "\n",
            encoding="utf-8",
        )
        evidence["effective_config_file"] = "effective-config.txt"
        evidence["agent_default_model_provider"] = "modelhub"
        evidence["agent_default_model"] = "deepseek-flash"
        evidence["agent_default_reasoning_effort"] = "max"
    except Exception as exc:
        evidence["effective_config_error"] = str(exc)[:300]
    return evidence


def cleanup_homes(run_id: str) -> list[str]:
    removed = []
    if not HOMES_ROOT.is_dir():
        return removed
    for path in sorted(HOMES_ROOT.glob(run_id + "__*")):
        try:
            resolved_parent = path.resolve().parent
            if resolved_parent != HOMES_ROOT.resolve():
                continue
            if not path.name.startswith(run_id + "__"):
                continue
            shutil.rmtree(path)
            removed.append(str(path))
        except Exception:
            pass
    return removed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Empirical skills pilot runner (4 tasks x 3 conditions)")
    ap.add_argument("--run-id", default=None, help="Run id (default: pilot-<UTC YYYYMMDD-HHMMSS>)")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="Per-episode timeout in seconds")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Concurrent child sessions")
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    run_id = args.run_id or datetime.now(timezone.utc).strftime("pilot-%Y%m%d-%H%M%S")
    task_ids = [t.strip() for t in args.tasks.split(",") if t.strip()]
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    for tid in task_ids:
        if tid not in TASKS:
            raise SystemExit(f"unknown task: {tid}")
    for cond in conditions:
        if cond not in ("baseline",) + tuple(SKILL_CONDITIONS):
            raise SystemExit(f"unknown condition: {cond}")
    if not task_ids or not conditions:
        raise SystemExit("no tasks or conditions selected")

    tasks = mesh.load_tasks(task_ids)
    task_by_id = {t["task_id"]: t for t in tasks}

    # --- prompts + hashes -------------------------------------------------
    skill_meta = {}
    for condition, meta in SKILL_CONDITIONS.items():
        raw = (WORKDIR / meta["skill_rel"]).read_text(encoding="utf-8")
        skill_meta[condition] = dict(meta)
        skill_meta[condition]["skill_bytes"] = len(raw.encode("utf-8"))
        skill_meta[condition]["skill_lines"] = len(raw.splitlines())
        skill_meta[condition]["skill_sha256"] = sha256_bytes(raw.encode("utf-8"))
        skill_meta[condition]["skill_raw"] = raw
        if Path(meta["skill_archive"]).exists():
            skill_meta[condition]["skill_archive_sha256"] = sha256_file(Path(meta["skill_archive"]))

    prompts: dict[tuple[str, str], str] = {}
    prompt_meta: dict[str, dict[str, dict]] = {}
    for condition in conditions:
        prompt_meta[condition] = {}
        for tid in task_ids:
            task = task_by_id[tid]
            base = (DATA_DIR / task["prompt_rel"]).read_text(encoding="utf-8")
            skill_raw = skill_meta[condition]["skill_raw"] if condition in SKILL_CONDITIONS else None
            full = build_prompt(condition, base, skill_raw)
            prompts[(condition, tid)] = full
            prompt_meta[condition][tid] = {
                "prompt_sha256": sha256_bytes(full.encode("utf-8")),
                "base_prompt_sha256": sha256_bytes(base.encode("utf-8")),
                "prompt_bytes": len(full.encode("utf-8")),
                "skill_sha256": skill_meta[condition]["skill_sha256"] if condition in SKILL_CONDITIONS else None,
                "prompt_file": f"prompts/{condition}/{tid}.prompt.txt",
            }
            prompt_path = WORKDIR / "prompts" / condition / f"{tid}.prompt.txt"
            prompt_path.parent.mkdir(parents=True, exist_ok=True)
            prompt_path.write_text(full, encoding="utf-8")

    # --- reference diff sizes (for minimality comparison) -----------------
    reference_diffs = {}
    for tid in task_ids:
        task = task_by_id[tid]
        fixture = DATA_DIR / task["fixture_rel"]
        ref = DATA_DIR / "tasks" / tid / "reference"
        info = {"files": [], "added_lines": 0, "removed_lines": 0}
        try:
            num = subprocess.run(
                ["git", "diff", "--no-index", "--numstat", "--no-renames", str(fixture), str(ref)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            for line in num.stdout.splitlines():
                parts = line.split("\t")
                if len(parts) != 3:
                    continue
                a, r, path = parts
                try:
                    ai, ri = int(a), int(r)
                except ValueError:
                    ai = ri = None
                info["files"].append({"path": path, "added": ai, "removed": ri})
                info["added_lines"] += ai or 0
                info["removed_lines"] += ri or 0
        except Exception as exc:
            info["error"] = str(exc)[:200]
        reference_diffs[tid] = info

    run_config = {
        "schema": "aihub.skills-pilot.run-config.v1",
        "run_id": run_id,
        "generated_at": utc_now_iso(),
        "purpose": "Small controlled pilot: effect of skill prompt injection on DSH coding tasks",
        "model": MODEL,
        "provider": "modelhub",
        "expected_reasoning_effort": EXPECTED_REASONING_EFFORT,
        "child_harness": "dsh --profile headless --json - (independent child session per episode)",
        "episode_timeout_s": args.timeout,
        "concurrency": args.workers,
        "benchmark_data_dir": str(DATA_DIR),
        "verifier_module": str(BENCH_DIR / "verify.py"),
        "runner_sha256": sha256_file(Path(__file__)),
        "tasks": [
            {
                "task_id": tid,
                "title": task_by_id[tid].get("title"),
                "category": task_by_id[tid].get("category"),
                "fixture_rel": task_by_id[tid].get("fixture_rel"),
                "prompt_rel": task_by_id[tid].get("prompt_rel"),
                "allowed_paths": task_by_id[tid].get("allowed_paths"),
                "protected_paths": task_by_id[tid].get("protected_paths"),
                "reference_diff": reference_diffs[tid],
            }
            for tid in task_ids
        ],
        "conditions": {
            "baseline": {
                "description": "Original task prompt only; no skill injected.",
                "prompt_template": "verbatim task prompt",
            },
            **{
                c: {
                    "description": f"Original task prompt + full {skill_meta[c]['skill_name']} SKILL.md injected as explicit instructions.",
                    "skill_name": skill_meta[c]["skill_name"],
                    "skill_repo": skill_meta[c]["skill_repo"],
                    "skill_archive": skill_meta[c]["skill_archive"],
                    "skill_archive_sha256": skill_meta[c].get("skill_archive_sha256"),
                    "skill_commit": skill_meta[c]["skill_commit"],
                    "skill_path_in_workdir": skill_meta[c]["skill_rel"],
                    "skill_sha256": skill_meta[c]["skill_sha256"],
                    "skill_bytes": skill_meta[c]["skill_bytes"],
                    "skill_lines": skill_meta[c]["skill_lines"],
                    "selection_note": skill_meta[c]["selection_note"],
                    "injection_template": SKILL_PROMPT_TEMPLATE,
                }
                for c in conditions
                if c in SKILL_CONDITIONS
            },
        },
        "prompts": prompt_meta,
        "reference_diffs": reference_diffs,
    }

    if args.dry_run:
        plan = {
            "run_id": run_id,
            "dry_run": True,
            "timeout_s": args.timeout,
            "workers": args.workers,
            "planned_episodes": len(conditions) * len(task_ids),
            "conditions": conditions,
            "tasks": task_ids,
            "skill_hashes": {c: skill_meta[c]["skill_sha256"] for c in conditions if c in SKILL_CONDITIONS},
            "prompt_bytes": {
                c: {tid: prompt_meta[c][tid]["prompt_bytes"] for tid in task_ids} for c in conditions
            },
            "prompt_hashes": {
                c: {tid: prompt_meta[c][tid]["prompt_sha256"] for tid in task_ids} for c in conditions
            },
        }
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    run_dir = WORKDIR / "runs" / run_id
    if run_dir.exists():
        raise SystemExit(f"run dir already exists: {run_dir}")
    run_dir.mkdir(parents=True)
    log_path = run_dir / "runner.log"
    log_lock = threading.Lock()

    def log(message: str) -> None:
        line = f"[{utc_now_iso()}] {message}"
        with log_lock:
            print(line, flush=True)
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    key = sixarm.load_key()  # kept in memory only; never printed or written
    run_config["started_at"] = utc_now_iso()
    run_config["effective_dsh_config"] = effective_dsh_config_evidence(run_dir, key)
    write_json(run_dir / "run-config.json", run_config)
    log(
        "RUN_START "
        + json.dumps(
            {
                "run_id": run_id,
                "planned_episodes": len(conditions) * len(task_ids),
                "conditions": conditions,
                "tasks": task_ids,
                "timeout_s": args.timeout,
                "workers": args.workers,
                "model": MODEL,
                "expected_reasoning_effort": EXPECTED_REASONING_EFFORT,
            },
            ensure_ascii=False,
        )
    )

    jobs = [(c, task_by_id[tid]) for c in conditions for tid in task_ids]
    workers = max(1, min(args.workers, len(jobs)))
    results: list[dict] = []
    dispatch_started = time.monotonic()
    dispatch_started_iso = utc_now_iso()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {}
        for condition, task in jobs:
            tid = task["task_id"]
            futures[
                executor.submit(
                    run_episode,
                    condition,
                    task,
                    prompts[(condition, tid)],
                    prompt_meta[condition][tid]["prompt_sha256"],
                    prompt_meta[condition][tid]["skill_sha256"],
                    prompt_meta[condition][tid]["base_prompt_sha256"],
                    run_dir,
                    args.timeout,
                    log,
                )
            ] = (condition, tid)
        for future in concurrent.futures.as_completed(futures):
            condition, tid = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:  # pragma: no cover - defensive
                err = truncate(f"{type(exc).__name__}: {exc}", 400)
                log(f"EPISODE_ERROR condition={condition} task={tid} error={err}")
                results.append(
                    {
                        "condition": condition,
                        "task_id": tid,
                        "passed": False,
                        "verdict": None,
                        "quality_score": None,
                        "timed_out": False,
                        "exit_code": None,
                        "run_error": err,
                        "verify_error": None,
                        "harness_wall_s": None,
                        "error": err,
                    }
                )
    run_wall_s = round(time.monotonic() - dispatch_started, 3)

    def sort_key(rec: dict) -> tuple[int, int]:
        c = rec.get("condition")
        t = rec.get("task_id")
        return (
            conditions.index(c) if c in conditions else 99,
            task_ids.index(t) if t in task_ids else 99,
        )

    results.sort(key=sort_key)
    removed_homes = cleanup_homes(run_id)
    ended_at = utc_now_iso()
    records = {
        "schema": "aihub.skills-pilot.raw.v1",
        "run_id": run_id,
        "started_at": dispatch_started_iso,
        "ended_at": ended_at,
        "run_wall_s": run_wall_s,
        "timeout_s": args.timeout,
        "concurrency": workers,
        "model": MODEL,
        "provider": "modelhub",
        "expected_reasoning_effort": EXPECTED_REASONING_EFFORT,
        "conditions": conditions,
        "tasks": task_ids,
        "records": results,
        "cleanup_removed_homes": removed_homes,
    }
    write_json(run_dir / "records.json", records)

    summary = {}
    for c in conditions:
        rs = [r for r in results if r.get("condition") == c]
        summary[c] = {
            "planned": len(task_ids),
            "executed": len(rs),
            "passed": sum(1 for r in rs if r.get("passed")),
            "timeouts": sum(1 for r in rs if r.get("timed_out")),
            "errors": sum(1 for r in rs if r.get("run_error") or r.get("verify_error") or r.get("error")),
        }
    log(
        "RUN_DONE "
        + json.dumps(
            {
                "run_id": run_id,
                "run_wall_s": run_wall_s,
                "summary": summary,
                "run_dir": str(run_dir),
                "records_file": str(run_dir / "records.json"),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
