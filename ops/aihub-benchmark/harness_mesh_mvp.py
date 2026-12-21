#!/usr/bin/env python3
"""Minimal harness-of-harnesses MVP for AIHub.

Master orchestrator (this script) decomposes a batch of known independent tasks
into isolated work packages, dispatches them to child harness sessions (DSH
currently), verifies each with the independent benchmark verifier, and aggregates
results. It never edits task repos directly.

Modes:
  baseline: one DSH session in one workspace containing all task repos (may use subagents)
  mesh:     master + N concurrent DSH child harness sessions, one per work package
"""
from __future__ import annotations
import argparse, concurrent.futures, json, os, re, shutil, signal, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import verify as verifier
import run_sixarm as sixarm

DATA_DIR = Path(os.environ.get('AIHUB_BENCHMARK_DATA', '/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1'))
TASKS_3M = ['task1-bugfix-intervals','task2-feature-csvstats','task3-migration-config','dedupe-events','gradebook','json-to-env','lru-cache','log-summary']
MODEL = sixarm.MODEL

def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def strip_subagent_constraint(text: str) -> str:
    text = re.sub(r'(?im)^\s*(?:[-*]|\d+\.)?\s*Do not use subagents or workflows\.?\s*$', '', text)
    return text.strip() + '\n'

def load_tasks(ids):
    manifest = json.loads((DATA_DIR / 'manifest.json').read_text())
    by = {t['task_id']: t for t in manifest['tasks']}
    missing = [x for x in ids if x not in by]
    if missing: raise SystemExit('unknown tasks: ' + ','.join(missing))
    return [by[x] for x in ids]

def prepare_episode(task, ep: Path, strip_subagent: bool = True):
    if ep.exists(): shutil.rmtree(ep)
    ep.mkdir(parents=True)
    repo = ep / 'repo'
    sixarm.copy_fixture(DATA_DIR / task['fixture_rel'], repo)
    subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
    subprocess.run(['git', 'config', 'user.email', 'mesh@example.com'], cwd=repo, check=True)
    subprocess.run(['git', 'config', 'user.name', 'AIHub Mesh'], cwd=repo, check=True)
    subprocess.run(['git', 'add', '-A'], cwd=repo, check=True)
    subprocess.run(['git', 'commit', '-q', '-m', 'initial'], cwd=repo, check=True)
    raw = (DATA_DIR / task['prompt_rel']).read_text(encoding='utf-8')
    prompt = strip_subagent_constraint(raw) if strip_subagent else raw
    (ep / 'prompt.txt').write_text(prompt, encoding='utf-8')
    (ep / 'TASK.md').write_text(prompt, encoding='utf-8')
    verifier.snapshot_episode(ep, ep / 'baseline.json', task['task_id'])
    return ep

def verify_episode(task, ep: Path):
    try:
        result = verifier.verify_episode(data_dir=DATA_DIR, manifest_path=str(DATA_DIR / 'manifest.json'), task_id=task['task_id'], episode_dir=ep, test_timeout_s=60, max_wall_seconds=None)
        (ep / 'verify.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    except Exception as exc:
        result = {'verdict': 'error', 'quality_score': 0.0, 'error': str(exc)[:300]}
    return result

def run_child(arm: str, prompt: str, cwd: Path, home: Path, timeout_s: float, log_prefix: Path):
    key = sixarm.load_key()
    if home.exists(): shutil.rmtree(home)
    sixarm.prepare_home(arm, home, key)
    env = os.environ.copy()
    env['MODELHUB_API_KEY'] = key
    env['MODELHUB_BASE_URL'] = sixarm.BASE_URL
    env['MODELHUB_MODEL'] = MODEL
    cmd, stdin_data, e = sixarm.arm_command(arm, prompt, home, env)
    started = utc(); t0 = time.monotonic(); timed_out = False; err = None; stdout = b''; stderr = b''; code = None
    proc = subprocess.Popen(cmd, cwd=str(cwd), env=e, stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(input=stdin_data, timeout=timeout_s)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        try: os.killpg(proc.pid, signal.SIGKILL)
        except Exception: pass
        try: stdout, stderr = proc.communicate(timeout=5)
        except Exception: pass
        code = -9
    wall = round(time.monotonic() - t0, 3)
    (log_prefix.parent).mkdir(parents=True, exist_ok=True)
    (log_prefix.with_suffix('.stdout.log')).write_bytes(sixarm.redact(stdout or b'', key))
    (log_prefix.with_suffix('.stderr.log')).write_bytes(sixarm.redact(stderr or b'', key))
    meta = {'child_arm': arm, 'started_at': started, 'wall_s': wall, 'timeout_s': timeout_s, 'timed_out': timed_out, 'exit_code': code, 'error': err}
    (log_prefix.with_suffix('.meta.json')).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
    try: shutil.rmtree(home)
    except Exception: pass
    return meta

def run_dsh(prompt: str, cwd: Path, home: Path, timeout_s: float, log_prefix: Path):
    return run_child('dsh', prompt, cwd, home, timeout_s, log_prefix)

def run_baseline(tasks, run_dir: Path, timeout_s: float):
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    eps = {}
    for task in tasks:
        ep = run_dir / 'workspace' / task['task_id']
        prepare_episode(task, ep); eps[task['task_id']] = ep
    setup_s = round(time.monotonic() - t0, 3)
    lines = ['You are the root DSH session working in a parent workspace with %d independent Python repositories.' % len(tasks), 'Each subdirectory <task_id> contains a separate task in <task_id>/TASK.md and a repository in <task_id>/repo.', 'Solve ALL tasks. Edit only the allowed files (see each TASK.md); never edit tests or other files. You may use up to 8 parallel subagents if useful. Run tests in each repository and finish with a brief summary.', '']
    for task in tasks:
        p = (eps[task['task_id']] / 'prompt.txt').read_text(encoding='utf-8')
        lines.append('### ' + task['task_id']); lines.append('Repository: %s/repo' % task['task_id']); lines.append(p); lines.append('')
    prompt = '\n'.join(lines)
    (run_dir / 'combined_prompt.txt').write_text(prompt, encoding='utf-8')
    dispatch_t0 = time.monotonic();
    dsh = run_dsh(prompt, run_dir / 'workspace', Path('/tmp') / 'aihub-mesh-homes' / (run_dir.name + '-baseline'), timeout_s, run_dir / 'baseline_dsh')
    dispatch_s = round(time.monotonic() - dispatch_t0, 3)
    v0 = time.monotonic(); results = []
    for task in tasks:
        v = verify_episode(task, eps[task['task_id']])
        results.append({'task_id': task['task_id'], 'passed': bool(v.get('verdict') == 'pass' and not dsh.get('timed_out') and dsh.get('exit_code') == 0), 'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'verify': v})
    verify_s = round(time.monotonic() - v0, 3)
    makespan = round(time.monotonic() - t0, 3)
    summary = {'schema': 'aihub.mesh-mvp.v1', 'mode': 'baseline', 'run_id': run_dir.name, 'model': MODEL, 'child_harness': 'dsh-single-session', 'tasks': [t['task_id'] for t in tasks], 'setup_s': setup_s, 'dispatch_s': dispatch_s, 'verify_s': verify_s, 'makespan_s': makespan, 'overhead_s': round(setup_s + verify_s, 3), 'dsh': dsh, 'passed': sum(1 for r in results if r['passed']), 'planned': len(results), 'quality_mean': round(sum(float(r.get('quality_score') or 0) for r in results) / len(results), 4), 'results': results}
    (run_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    return summary

def run_mesh(tasks, run_dir: Path, concurrency: int, child_timeout_s: float):
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); eps = {}
    for task in tasks:
        ep = run_dir / 'work' / task['task_id']
        prepare_episode(task, ep); eps[task['task_id']] = ep
    setup_s = round(time.monotonic() - t0, 3)
    dispatch_t0 = time.monotonic()
    def one(task):
        tid = task['task_id']; ep = eps[tid]
        prompt = (ep / 'prompt.txt').read_text(encoding='utf-8')
        home = Path('/tmp') / 'aihub-mesh-homes' / (run_dir.name + '-' + tid)
        d = run_dsh(prompt, ep / 'repo', home, child_timeout_s, ep / 'child_dsh')
        return tid, d
    child_meta = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        for tid, d in ex.map(one, tasks):
            child_meta[tid] = d
    dispatch_s = round(time.monotonic() - dispatch_t0, 3)
    v0 = time.monotonic(); results = []
    for task in tasks:
        tid = task['task_id']; v = verify_episode(task, eps[tid]); d = child_meta[tid]
        results.append({'task_id': tid, 'passed': bool(v.get('verdict') == 'pass' and not d.get('timed_out') and d.get('exit_code') == 0), 'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'child_wall_s': d.get('wall_s'), 'timed_out': d.get('timed_out'), 'exit_code': d.get('exit_code'), 'verify': v})
    verify_s = round(time.monotonic() - v0, 3)
    makespan = round(time.monotonic() - t0, 3)
    summary = {'schema': 'aihub.mesh-mvp.v1', 'mode': 'mesh', 'run_id': run_dir.name, 'model': MODEL, 'child_harness': 'dsh-child-sessions', 'master': 'deterministic scheduler (no coding)', 'tasks': [t['task_id'] for t in tasks], 'concurrency': concurrency, 'child_timeout_s': child_timeout_s, 'setup_s': setup_s, 'dispatch_s': dispatch_s, 'verify_s': verify_s, 'makespan_s': makespan, 'overhead_s': round(setup_s + verify_s, 3), 'passed': sum(1 for r in results if r['passed']), 'planned': len(results), 'quality_mean': round(sum(float(r.get('quality_score') or 0) for r in results) / len(results), 4), 'results': results}
    (run_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    return summary

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['baseline','mesh'], required=True)
    ap.add_argument('--run-id', required=True)
    ap.add_argument('--tasks', nargs='*', default=None)
    ap.add_argument('--tier', default='3m')
    ap.add_argument('--concurrency', type=int, default=8)
    ap.add_argument('--baseline-timeout', type=float, default=600.0)
    ap.add_argument('--child-timeout', type=float, default=120.0)
    args = ap.parse_args()
    ids = args.tasks if args.tasks else TASKS_3M
    tasks = load_tasks(ids)
    run_dir = DATA_DIR / 'runs' / args.run_id
    if args.mode == 'baseline': summary = run_baseline(tasks, run_dir, args.baseline_timeout)
    else: summary = run_mesh(tasks, run_dir, args.concurrency, args.child_timeout)
    print(json.dumps({'run_id': args.run_id, 'mode': args.mode, 'passed': summary['passed'], 'planned': summary['planned'], 'quality_mean': summary['quality_mean'], 'makespan_s': summary['makespan_s'], 'setup_s': summary['setup_s'], 'dispatch_s': summary['dispatch_s'], 'verify_s': summary['verify_s']}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
