#!/usr/bin/env python3
"""Harness-of-harnesses MVP with LLM task decomposer and LLM supervisor.

Master orchestrator (this script) asks an LLM to decompose the workspace into
work packages and to supervise every child result; child harness sessions are
independent DSH sessions. Verification is independent (aihub-benchmark verifier).
"""
from __future__ import annotations
import argparse, concurrent.futures, json, os, re, subprocess, sys, threading, time, urllib.request, urllib.error
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import harness_mesh_mvp as base

DATA_DIR = base.DATA_DIR
MODEL = base.MODEL
LLM_URL = 'https://llm.modelhub.online/v1/chat/completions'
_usage_lock = threading.Lock()

def utc():
    return base.utc()

def parse_json_object(text: str):
    s = (text or '').strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', s, re.S)
    if m: s = m.group(1).strip()
    a = s.find('{'); b = s.rfind('}')
    if a < 0 or b < a: raise ValueError('no JSON object in LLM output: ' + s[:160])
    return json.loads(s[a:b+1])

def llm_json(system: str, user: str, max_tokens: int = 4000, timeout_s: float = 180.0):
    key = base.sixarm.load_key()
    payload = {'model': MODEL, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}], 'max_tokens': max_tokens, 'reasoning_effort': 'max'}
    req = urllib.request.Request(LLM_URL, data=json.dumps(payload).encode(), method='POST', headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout_s) as r:
        raw = json.loads(r.read().decode('utf-8', 'replace'))
    wall = round(time.monotonic() - t0, 3)
    content = raw.get('choices', [{}])[0].get('message', {}).get('content', '')
    data = parse_json_object(content)
    meta = {'wall_s': wall, 'usage': raw.get('usage'), 'content_len': len(content)}
    return data, meta

PLANNER_SYSTEM = 'You are the AIHub master planner/decomposer for a harness-of-harnesses system. You only plan; do not solve tasks. Return ONLY a strict JSON object with key work_packages.'

def validate_plan(plan, task_dirs):
    errors = []
    pkgs = plan.get('work_packages') if isinstance(plan, dict) else None
    if not isinstance(pkgs, list) or not pkgs:
        return ['work_packages must be a non-empty list'], []
    seen = {}; ids = set(); valid = []
    for i, pkg in enumerate(pkgs):
        if not isinstance(pkg, dict): errors.append('package %d not object' % i); continue
        pid = str(pkg.get('id', '')).strip()
        if not pid: errors.append('package %d missing id' % i); continue
        if pid in ids: errors.append('duplicate package id ' + pid); continue
        ids.add(pid)
        dirs = pkg.get('task_dirs')
        if not isinstance(dirs, list) or not dirs: errors.append('package %s missing non-empty task_dirs' % pid); continue
        for d in dirs:
            if d not in task_dirs: errors.append('package %s unknown task_dir %s' % (pid, d))
            if d in seen: errors.append('task_dir %s assigned more than once' % d)
            seen[d] = pid
        prompt = pkg.get('prompt')
        if not isinstance(prompt, str) or len(prompt.strip()) < 20: errors.append('package %s prompt too short' % pid)
        deps = pkg.get('depends_on', [])
        if deps is None: deps = []
        if not isinstance(deps, list): errors.append('package %s depends_on must be list' % pid); deps = []
        for dep in deps:
            if dep not in ids and dep not in [str(x.get('id','')).strip() for x in pkgs if isinstance(x, dict)]: errors.append('package %s unknown dependency %s' % (pid, dep))
        if pid in deps: errors.append('package %s depends on itself' % pid)
        valid.append({'id': pid, 'task_dirs': dirs, 'prompt': prompt.strip(), 'depends_on': deps, 'priority': pkg.get('priority', 1), 'acceptance': pkg.get('acceptance', '')})
    missing = [d for d in task_dirs if d not in seen]
    if missing: errors.append('missing task_dirs: ' + ','.join(missing))
    if len(pkgs) < min(4, len(task_dirs)): errors.append('must create at least %d work packages to enable safe parallelism' % min(4, len(task_dirs)))
    # dependency cycle check
    graph = {p['id']: [d for d in p['depends_on']] for p in valid}
    visiting = set(); done = set()
    def visit(n):
        if n in done: return True
        if n in visiting: return False
        visiting.add(n)
        for d in graph.get(n, []):
            if d in graph and not visit(d): return False
        visiting.remove(n); done.add(n); return True
    for p in valid:
        if not visit(p['id']): errors.append('dependency cycle at ' + p['id']); break
    return errors, valid

def plan_with_llm(run_dir: Path, tasks):
    task_dirs = [t['task_id'] for t in tasks]
    inv = []
    for t in tasks:
        ep = run_dir / 'work' / t['task_id']
        task_md = (ep / 'TASK.md').read_text(encoding='utf-8')
        inv.append('### ' + t['task_id'] + '\n' + task_md)
    base_user = 'Workspace task directories (each is an independent Python repository; TASK.md is at work/<id>/TASK.md):\n\n' + '\n\n'.join(inv) + '\n\nCreate work packages that cover every task dir exactly once. Prefer one package per independent task so child harness sessions can run in parallel; only add dependencies if truly required. Keep each package prompt concise (1 sentence, 20-160 chars) and acceptance short (<=120 chars): the orchestrator automatically appends the canonical TASK.md for every task_dirs entry to the child prompt, including all allowed/forbidden path and testing constraints; do not restate the full TASK.md. Say to work only in that repo and ask for a final summary.\nReturn ONLY JSON: {"work_packages":[{"id":"wp-1","task_dirs":["task-id"],"prompt":"...","depends_on":[],"priority":1,"acceptance":"..."}]}'
    attempts = []; planner_s = 0.0
    for attempt in range(1, 4):
        user = base_user + ('\n\nPrevious attempt was invalid; fix these errors:\n' + '\n'.join(attempts[-1]['errors']) if attempts else '')
        try:
            data, meta = llm_json(PLANNER_SYSTEM, user, max_tokens=20000)
        except Exception as exc:
            errs = ['llm/JSON error: ' + str(exc)[:240]]
            attempts.append({'attempt': attempt, 'meta': {}, 'errors': errs, 'raw_keys': []})
            continue
        errs, valid = validate_plan(data, task_dirs)
        planner_s += meta['wall_s']
        attempts.append({'attempt': attempt, 'meta': meta, 'errors': errs, 'raw_keys': list(data.keys()) if isinstance(data, dict) else []})
        if not errs:
            return valid, attempts, round(planner_s, 3)
    raise RuntimeError('LLM planner failed after 3 attempts: ' + '; '.join(attempts[-1]['errors']))

SUPERVISOR_SYSTEM = 'You are the AIHub supervisor. Review a child harness result and independent verifier evidence, then decide accept, retry, or reject. Return ONLY a strict JSON object with keys decision, reason, prompt_adjustment.'

def supervise_package(pkg, child_meta, verify_map, attempt, max_attempts, logs_tail):
    lines = ['Package: ' + pkg['id'], 'Task dirs: ' + ','.join(pkg['task_dirs']), 'Child harness: DSH isolated session', 'Attempt: %d/%d' % (attempt, max_attempts), 'Child exit_code=%s timed_out=%s wall_s=%s' % (child_meta.get('exit_code'), child_meta.get('timed_out'), child_meta.get('wall_s')), 'Verifier results:']
    for tid, v in verify_map.items():
        lines.append('- %s: verdict=%s quality=%s reasons=%s' % (tid, v.get('verdict'), v.get('quality_score'), v.get('reasons')))
    if logs_tail: lines.append('Child log tail:\n' + logs_tail[-1500:])
    lines.append('Accept if verifier passes and child succeeded without timeout. Choose retry only if failure is plausibly fixable with a refined prompt and attempts remain (%d/%d). Otherwise reject. Return JSON only.' % (attempt, max_attempts))
    user = '\n'.join(lines); sup_s = 0.0; last_err = None
    for _ in range(2):
        if last_err: user = user + '\nPrevious response was invalid: ' + last_err + '. Return valid JSON only.'
        try:
            data, meta = llm_json(SUPERVISOR_SYSTEM, user, max_tokens=1200, timeout_s=120.0)
            sup_s += meta['wall_s']
            d = str(data.get('decision', '')).lower().strip()
            if d in ('accept', 'retry', 'reject'):
                if d == 'retry' and attempt >= max_attempts: d = 'reject'
                return {'decision': d, 'reason': str(data.get('reason', ''))[:500], 'prompt_adjustment': str(data.get('prompt_adjustment', ''))[:1000], 'supervisor_wall_s': round(sup_s, 3), 'meta': meta}, meta
            last_err = 'decision must be accept|retry|reject'
        except Exception as exc:
            last_err = str(exc)[:200]
    return {'decision': 'reject', 'reason': 'supervisor invalid response: ' + str(last_err)[:200], 'prompt_adjustment': '', 'supervisor_wall_s': round(sup_s, 3)}, {}

def run_llm_mesh(tasks, run_dir: Path, concurrency: int, child_timeout_s: float, max_attempts: int, max_wall_s: float | None = None, preserve_constraints: bool = False, child_arm: str = 'dsh'):
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic(); deadline = (t0 + max_wall_s) if max_wall_s else None; eps = {}
    for task in tasks:
        ep = run_dir / 'work' / task['task_id']
        base.prepare_episode(task, ep, strip_subagent=not preserve_constraints); eps[task['task_id']] = ep
    setup_s = round(time.monotonic() - t0, 3)
    plan_t0 = time.monotonic()
    packages, planner_attempts, planner_s = plan_with_llm(run_dir, tasks)
    plan_wall_s = round(time.monotonic() - plan_t0, 3)
    (run_dir / 'plan.json').write_text(json.dumps({'planner_attempts': planner_attempts, 'planner_s': planner_s, 'work_packages': packages}, ensure_ascii=False, indent=2) + '\n')
    dispatch_t0 = time.monotonic()
    task_by_id = {t['task_id']: t for t in tasks}
    pkgs_by_id = {p['id']: p for p in packages}
    def canonical_spec(task_dirs):
        parts = []
        for tid in task_dirs:
            parts.append('Canonical task constraints (' + tid + '):\n' + (eps[tid] / 'TASK.md').read_text(encoding='utf-8'))
        return '\n\n'.join(parts)
    def one(pkg):
        pid = pkg['id']; dirs = pkg['task_dirs']
        cwd = (eps[dirs[0]] / 'repo') if len(dirs) == 1 else (run_dir / 'work')
        base_prompt = pkg['prompt'] + '\n\n' + canonical_spec(dirs) + '\n'
        prompt = base_prompt; attempts = []; final_verify = {}; final_decision = None; final_child = None
        for attempt in range(1, max_attempts + 1):
            if deadline is not None and time.monotonic() >= deadline:
                child = {'exit_code': None, 'timed_out': True, 'wall_s': 0.0}
                verify_map = {tid: {'verdict': 'error', 'quality_score': 0.0, 'reasons': ['global_wall_cap']} for tid in dirs}
                sup = {'decision': 'reject', 'reason': 'global wall cap reached', 'prompt_adjustment': '', 'supervisor_wall_s': 0.0}
                attempts.append({'attempt': attempt, 'child': child, 'supervisor': sup, 'verify': {tid: {'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'reasons': v.get('reasons')} for tid, v in verify_map.items()}})
                final_verify = verify_map; final_decision = sup; final_child = child
                break
            home = Path('/tmp') / 'aihub-mesh-homes' / (run_dir.name + '-' + pid + '-a' + str(attempt))
            prefix = run_dir / 'packages' / pid / ('attempt-' + str(attempt)) / 'child_dsh'
            to = child_timeout_s if deadline is None else max(1.0, min(child_timeout_s, deadline - time.monotonic()))
            child = base.run_child(child_arm, prompt, cwd, home, to, prefix)
            verify_map = {tid: base.verify_episode(task_by_id[tid], eps[tid]) for tid in dirs}
            tail = ''
            try: tail = (prefix.with_suffix('.stdout.log')).read_text(errors='replace')[-1500:] + '\n' + (prefix.with_suffix('.stderr.log')).read_text(errors='replace')[-500:]
            except Exception: pass
            sup, sup_meta = supervise_package(pkg, child, verify_map, attempt, max_attempts, tail)
            attempts.append({'attempt': attempt, 'child': child, 'supervisor': sup, 'verify': {tid: {'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'reasons': v.get('reasons')} for tid, v in verify_map.items()}})
            final_verify = verify_map; final_decision = sup; final_child = child
            if sup.get('decision') == 'retry' and attempt < max_attempts:
                adj = sup.get('prompt_adjustment') or sup.get('reason') or 'Previous attempt failed verification; fix the issues and retry.'
                prompt = base_prompt + '\n\nSupervisor feedback from previous attempt:\n' + adj + '\n'
                continue
            break
        return {'package_id': pid, 'task_dirs': dirs, 'attempts': attempts, 'final_decision': final_decision, 'final_child': final_child, 'final_verify': {tid: {'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'reasons': v.get('reasons'), 'changed_paths': v.get('changed_paths')} for tid, v in final_verify.items()}}
    pkg_results = []
    order = {p['id']: i for i, p in enumerate(packages)}
    fut_map = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        for p in packages: fut_map[ex.submit(one, p)] = p['id']
        for fut in concurrent.futures.as_completed(fut_map): pkg_results.append(fut.result())
    pkg_results.sort(key=lambda x: order.get(x['package_id'], 0))
    dispatch_s = round(time.monotonic() - dispatch_t0, 3)
    results = []; sup_s_total = 0.0; verify_s_total = 0.0
    for pr in pkg_results:
        for att in pr['attempts']:
            sup_s_total += float(att['supervisor'].get('supervisor_wall_s') or 0)
            for v in att['verify'].values(): verify_s_total += 0  # verifier timing not separately recorded
        for tid in pr['task_dirs']:
            v = pr['final_verify'].get(tid, {}); ch = pr['final_child'] or {}; decision = (pr.get('final_decision') or {}).get('decision')
            passed = bool(v.get('verdict') == 'pass' and not ch.get('timed_out') and ch.get('exit_code') == 0 and decision == 'accept')
            results.append({'task_id': tid, 'package_id': pr['package_id'], 'passed': passed, 'verdict': v.get('verdict'), 'quality_score': v.get('quality_score'), 'attempts': len(pr['attempts']), 'decision': decision, 'child_wall_s': ch.get('wall_s'), 'timed_out': ch.get('timed_out'), 'verify': v})
    results.sort(key=lambda r: [t['task_id'] for t in tasks].index(r['task_id']))
    makespan = round(time.monotonic() - t0, 3)
    summary = {'schema': 'aihub.mesh-mvp.v2', 'mode': 'llm-mesh', 'run_id': run_dir.name, 'max_wall_seconds': max_wall_s, 'model': MODEL, 'master': 'LLM planner + LLM supervisor + deterministic execution/verifier', 'planner_model': MODEL, 'supervisor_model': MODEL, 'child_harness': child_arm + '-child-sessions', 'child_arm': child_arm, 'concurrency': concurrency, 'max_attempts': max_attempts, 'child_timeout_s': child_timeout_s, 'tasks': [t['task_id'] for t in tasks], 'work_packages': packages, 'planner_attempts': planner_attempts, 'planner_s': planner_s, 'plan_wall_s': plan_wall_s, 'setup_s': setup_s, 'dispatch_s': dispatch_s, 'supervisor_total_wall_s': round(sup_s_total, 3), 'makespan_s': makespan, 'passed': sum(1 for r in results if r['passed']), 'planned': len(results), 'quality_mean': round(sum(float(r.get('quality_score') or 0) for r in results) / max(1, len(results)), 4), 'results': results, 'package_results': [{'package_id': pr['package_id'], 'task_dirs': pr['task_dirs'], 'attempts': [{'attempt': a['attempt'], 'child_wall_s': a['child'].get('wall_s'), 'timed_out': a['child'].get('timed_out'), 'decision': a['supervisor'].get('decision'), 'reason': a['supervisor'].get('reason'), 'supervisor_wall_s': a['supervisor'].get('supervisor_wall_s'), 'verify': a['verify']} for a in pr['attempts']], 'final_decision': pr['final_decision']} for pr in pkg_results]}
    (run_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    return summary

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['baseline', 'llm-mesh'], required=True)
    ap.add_argument('--run-id', required=True)
    ap.add_argument('--tasks', nargs='*', default=None)
    ap.add_argument('--tier', default='3m')
    ap.add_argument('--concurrency', type=int, default=8)
    ap.add_argument('--baseline-timeout', type=float, default=600.0)
    ap.add_argument('--child-timeout', type=float, default=120.0)
    ap.add_argument('--max-attempts', type=int, default=2)
    ap.add_argument('--max-wall-seconds', type=float, default=None)
    ap.add_argument('--preserve-constraints', action='store_true', help='preserve original TASK prompt constraints (standard benchmark mode)')
    ap.add_argument('--child-arm', choices=['dsh', 'pi'], default='dsh')
    args = ap.parse_args()
    ids = args.tasks if args.tasks else base.TASKS_3M
    tasks = base.load_tasks(ids)
    run_dir = DATA_DIR / 'runs' / args.run_id
    if args.mode == 'baseline': summary = base.run_baseline(tasks, run_dir, args.baseline_timeout)
    else: summary = run_llm_mesh(tasks, run_dir, args.concurrency, args.child_timeout, args.max_attempts, args.max_wall_seconds, args.preserve_constraints, args.child_arm)
    print(json.dumps({'run_id': args.run_id, 'mode': args.mode, 'passed': summary['passed'], 'planned': summary['planned'], 'quality_mean': summary['quality_mean'], 'makespan_s': summary['makespan_s'], 'planner_s': summary.get('planner_s'), 'setup_s': summary.get('setup_s'), 'dispatch_s': summary.get('dispatch_s'), 'supervisor_total_wall_s': summary.get('supervisor_total_wall_s')}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
