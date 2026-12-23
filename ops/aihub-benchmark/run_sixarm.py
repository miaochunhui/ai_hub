#!/usr/bin/env python3
"""Parallel six-harness benchmark runner for aihub-fast-30min-v1.

Runs six harness arms (pi, opencode, claude-code, dsh, codex, antigravity)
concurrently on the same task fixtures from the 3FS data root. Code lives in
GitLab; task data, configs copied to temp homes, and results live outside GitLab.
No API keys are written to logs/argv/summary; models use ModelHub deepseek-flash.
"""
from __future__ import annotations

import argparse, concurrent.futures, hashlib, json, os, shutil, signal, subprocess, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import verify as verifier
import tier_registry

DEFAULT_DATA_DIR = '/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1'
DEFAULT_ARMS = ('pi', 'opencode', 'claude-code', 'dsh', 'codex', 'antigravity', 'openworker')
BIN = {
    'pi': '/home/mch/harness6-npm/node_modules/.bin/pi',
    'opencode': '/usr/local/bin/opencode',
    'claude-code': '/home/mch/harness6-npm/node_modules/.bin/claude',
    'dsh': '/usr/local/bin/dsh',
    'codex': '/opt/dsh/node-v24.23.0-linux-x64/bin/codex',
    'antigravity': '/home/mch/.local/bin/agy',
    'openworker': '/hf3fs-jd/data/tmp/aihub-openworker-20261218/tests/agent-teams-teamflow/install/node_modules/.bin/owteams',
}
MODEL = 'deepseek-flash'
BASE_URL = 'https://llm.modelhub.online/v1'
ANTHROPIC_URL = 'https://llm.modelhub.online'

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def load_key() -> str:
    k = os.environ.get('MODELHUB_API_KEY', '').strip()
    if k: return k
    p = Path.home() / '.config' / 'modelhub.env'
    if p.exists():
        for line in p.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                kk, vv = line.split('=', 1)
                if kk.strip() == 'MODELHUB_API_KEY': return vv.strip().strip('\"').strip("'")
    raise SystemExit('MODELHUB_API_KEY unavailable (env or ~/.config/modelhub.env)')

def redact(data: bytes, key: str) -> bytes:
    if not key: return data
    return data.replace(key.encode(), b'<REDACTED>')

def run_version(binary: str, extra: list[str] | None = None) -> str:
    try:
        p = subprocess.run([binary] + (extra or ['--version']), capture_output=True, timeout=15)
        text = (p.stdout or p.stderr).decode('utf-8', 'replace').strip().splitlines()
        return text[0][:160] if text else 'unknown'
    except Exception as e:
        return 'error: ' + str(e)[:120]

def prepare_home(arm: str, home: Path, key: str = '') -> None:
    home.mkdir(parents=True, exist_ok=True)
    real = Path.home()
    if arm == 'pi':
        pi_dir = home / '.pi' / 'agent'; pi_dir.mkdir(parents=True, exist_ok=True)
        doc = {'providers': {'modelhub': {'baseUrl': BASE_URL, 'api': 'openai-completions', 'apiKey': key, 'models': [{'id': MODEL, 'name': 'DeepSeek Flash', 'reasoning': True, 'thinkingLevelMap': {'max': 'max'}, 'contextWindow': 1000000, 'maxTokens': 32000, 'input': ['text', 'image']}]}}}
        (pi_dir / 'models.json').write_text(json.dumps(doc, indent=2) + '\n')
        os.chmod(pi_dir / 'models.json', 0o600)
    elif arm == 'opencode':
        dst = home / '.config' / 'opencode'; dst.mkdir(parents=True, exist_ok=True)
        for name in ('opencode.json', 'service.json'):
            src = real / '.config' / 'opencode' / name
            if src.exists(): shutil.copy2(src, dst / name)
    elif arm == 'claude-code':
        (home / '.claude').mkdir(parents=True, exist_ok=True)
    elif arm == 'dsh':
        dst = home / '.config'; dst.mkdir(parents=True, exist_ok=True)
        src = real / '.config' / 'modelhub.env'
        if src.exists(): shutil.copy2(src, dst / 'modelhub.env')
        dsh = home / '.dsh'; dsh.mkdir(parents=True, exist_ok=True)
        for rel in ('.dsh/cordis.patch.yml', '.dsh/profiles', '.dsh/.credentials.yaml'):
            src = real / rel
            if src.is_dir(): shutil.copytree(src, home / rel, dirs_exist_ok=True)
            elif src.exists(): shutil.copy2(src, home / rel)
    elif arm == 'codex':
        dst = home / '.codex'; dst.mkdir(parents=True, exist_ok=True)
        src = real / '.codex' / 'config.toml'
        if src.exists(): shutil.copy2(src, dst / 'config.toml')
    elif arm == 'antigravity':
        for rel in ('.gemini/config/config.json', '.gemini/config/projects/default-cli-project.json', '.gemini/antigravity-cli/settings.json'):
            src = real / rel
            if src.exists():
                dst = home / rel; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)
    elif arm == 'openworker':
        (home / 'openworker').mkdir(parents=True, exist_ok=True)
    os.chmod(home, 0o700)

def arm_command(arm: str, prompt: str, home: Path, env: dict[str, str]) -> tuple[list[str], bytes | None, dict[str, str]]:
    e = dict(env)
    e['HOME'] = str(home)
    e.setdefault('PATH', '/home/mch/harness6-npm/node_modules/.bin:/opt/dsh/node-v24.23.0-linux-x64/bin:/usr/local/bin:/usr/bin:/bin')
    if arm == 'pi':
        return [BIN[arm], '--mode', 'json', '--no-session', '--thinking', 'max', '--model', MODEL, '-p', prompt], None, e
    if arm == 'opencode':
        e['OPENCODE_DISABLE_AUTOUPDATE'] = '1'; e['OPENCODE_DISABLE_MODELS_FETCH'] = '1'
        spec = e.get('AIHUB_OPENCODE_MODEL_SPEC') or f'modelhub/{MODEL}#max'
        return [BIN[arm], 'run', '--format', 'json', '--thinking', '--auto', '--model', spec, '--', prompt], None, e
    if arm == 'claude-code':
        key = e.get('MODELHUB_API_KEY', '')
        e.update({'ANTHROPIC_BASE_URL': ANTHROPIC_URL, 'ANTHROPIC_AUTH_TOKEN': key, 'ANTHROPIC_MODEL': MODEL, 'ANTHROPIC_SMALL_FAST_MODEL': MODEL, 'CLAUDE_CODE_EFFORT_LEVEL': 'max', 'IS_SANDBOX': '1'})
        return [BIN[arm], '--verbose', '--output-format=stream-json', '--print', '--permission-mode=bypassPermissions'], prompt.encode(), e
    if arm == 'dsh':
        e['DSH_PERMISSION_MODE'] = 'danger-full-access'; e['DSH_HOME'] = str(home / '.dsh')
        return [BIN[arm], '--profile', 'headless', '--json', '-'], prompt.encode(), e
    if arm == 'codex':
        return [BIN[arm], 'exec', '--json', '--skip-git-repo-check', '--dangerously-bypass-approvals-and-sandbox', '--no-subagents', '--ephemeral', '--color', 'never', '--model', MODEL], prompt.encode(), e
    if arm == 'antigravity':
        key = e.get('MODELHUB_API_KEY', '')
        e['AGY_LLM_GATEWAY_API_KEY'] = key; e['AGY_LLM_GATEWAY_KEY'] = key
        return [BIN[arm], '-p', prompt, '--model', MODEL, '--no-server', '--output-format', 'json', '--dangerously-skip-permissions', '--print-timeout', '1810s', '--effort', 'high'], None, e
    if arm == 'openworker':
        e['AIHUB_OPENWORKER_BIN'] = BIN['openworker']
        e['AIHUB_OPENWORKER_HOME'] = str(home / 'openworker')
        return [sys.executable, str(SCRIPT_DIR / 'owteams_shim.py')], prompt.encode(), e
    raise ValueError('unknown arm ' + arm)

def copy_fixture(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
    # Shared task data is read-only; make the private working copy writable.
    import stat as _stat
    for root, dirs, files in os.walk(dst):
        m = os.stat(root).st_mode
        os.chmod(root, m | _stat.S_IWUSR | _stat.S_IXUSR)
        for fn in files:
            fp = Path(root) / fn
            try:
                fm = os.stat(fp).st_mode
                os.chmod(fp, fm | _stat.S_IWUSR)
            except OSError:
                pass

def pctl(values: list[float], q: float) -> float:
    if not values: return 0.0
    s = sorted(values); idx = min(len(s)-1, max(0, int(round((len(s)-1)*q))))
    return s[idx]

def run_episode(arm: str, task: dict[str, Any], data_dir: Path, run_dir: Path, key: str, episode_timeout: float, deadline_mono: float, repeat: int = 1) -> dict[str, Any]:
    task_id = task['task_id']; ep = run_dir / arm / task_id / ('rep-%02d' % repeat)
    if ep.exists(): shutil.rmtree(ep)
    ep.mkdir(parents=True)
    repo = ep / 'repo'
    copy_fixture(data_dir / task['fixture_rel'], repo)
    subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
    subprocess.run(['git', 'config', 'user.email', 'sixarm@example.com'], cwd=repo, check=True)
    subprocess.run(['git', 'config', 'user.name', 'AIHub SixArm'], cwd=repo, check=True)
    subprocess.run(['git', 'add', '-A'], cwd=repo, check=True)
    subprocess.run(['git', 'commit', '-q', '-m', 'initial'], cwd=repo, check=True)
    prompt = (data_dir / task['prompt_rel']).read_text(encoding='utf-8')
    (ep / 'prompt.txt').write_text(prompt, encoding='utf-8')
    verifier.snapshot_episode(ep, ep / 'baseline.json', task_id)
    home = Path('/tmp') / 'aihub-sixarm-homes' / run_dir.name / arm / task_id / ('rep-%02d' % repeat)
    if home.exists(): shutil.rmtree(home)
    prepare_home(arm, home, key)
    env = os.environ.copy(); env['MODELHUB_API_KEY'] = key; env['MODELHUB_BASE_URL'] = BASE_URL; env['MODELHUB_MODEL'] = MODEL
    cmd, stdin_data, e = arm_command(arm, prompt, home, env)
    remaining = max(0.0, deadline_mono - time.monotonic())
    timeout = min(episode_timeout, remaining) if remaining > 0 else 0
    started = utc_now_iso(); t0 = time.monotonic()
    timed_out = False; exit_code = None; err_note = None; stdout = b''; stderr = b''
    if timeout <= 0:
        timed_out = True; err_note = 'global_wall_cap'
    else:
        try:
            proc = subprocess.Popen(cmd, cwd=repo, env=e, stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            try:
                stdout, stderr = proc.communicate(input=stdin_data, timeout=timeout)
                exit_code = proc.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
                try: os.killpg(proc.pid, signal.SIGKILL)
                except Exception: pass
                try: stdout, stderr = proc.communicate(timeout=5)
                except Exception: stdout, stderr = b'', b''
                exit_code = -9
        except Exception as exc:
            err_note = str(exc)[:300]
    harness_wall = round(time.monotonic() - t0, 3)
    (ep / 'stdout.log').write_bytes(redact(stdout or b'', key))
    (ep / 'stderr.log').write_bytes(redact(stderr or b'', key))
    (ep / 'run-meta.json').write_text(json.dumps({'arm': arm, 'task_id': task_id, 'started_at': started, 'harness_wall_s': harness_wall, 'exit_code': exit_code, 'timed_out': timed_out, 'error': err_note, 'command_binary': cmd[0], 'timeout_s': timeout}, ensure_ascii=False, indent=2)+'\n')
    verify_result = None; verify_error = None
    if err_note != 'global_wall_cap':
        try:
            verify_result = verifier.verify_episode(data_dir=data_dir, manifest_path=str(data_dir / 'manifest.json'), task_id=task_id, episode_dir=ep, test_timeout_s=60, max_wall_seconds=None)
            (ep / 'verify.json').write_text(json.dumps(verify_result, ensure_ascii=False, indent=2, sort_keys=True)+'\n')
        except Exception as exc:
            verify_error = str(exc)[:300]
    try: shutil.rmtree(home)
    except Exception: pass
    passed = bool(verify_result and verify_result.get('verdict') == 'pass' and not timed_out and exit_code == 0 and err_note is None)
    record = {'arm': arm, 'task_id': task_id, 'repeat': repeat, 'category': task.get('category'), 'started_at': started, 'harness_wall_s': harness_wall, 'exit_code': exit_code, 'timed_out': timed_out, 'run_error': err_note, 'verify_error': verify_error, 'verdict': verify_result.get('verdict') if verify_result else None, 'quality_score': verify_result.get('quality_score') if verify_result else None, 'passed': passed, 'reasons': verify_result.get('reasons') if verify_result else (['timeout'] if timed_out else ['verify_error'])}
    return record

def main() -> int:
    ap = argparse.ArgumentParser(description='Parallel six-harness benchmark runner (aihub-fast-30min-v1)')
    ap.add_argument('--data-dir', default=None, help='Data root (default: tier data_root, else AIHUB_BENCHMARK_DATA or ' + DEFAULT_DATA_DIR + ')')
    ap.add_argument('--run-id', default=datetime.now().strftime('sixarm-%Y%m%d-%H%M%S'))
    ap.add_argument('--arms', default=','.join(DEFAULT_ARMS))
    ap.add_argument('--tasks', default=None, help='comma-separated task ids (default: all manifest tasks)')
    ap.add_argument('--workers-per-arm', type=int, default=4)
    ap.add_argument('--repeats', type=int, default=None, help='Repeats per task (default: tier repeats or 1)')
    ap.add_argument('--episode-timeout', type=float, default=None)
    ap.add_argument('--max-wall-seconds', type=float, default=None)
    ap.add_argument('--tier', default=None, help='Benchmark tier short name: 3m (L0), 10m (L1), 30m (L2), 100m (L3)')
    ap.add_argument('--list-tiers', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    if args.list_tiers:
        tier_registry.print_tiers(); return 0
    tier = None
    if args.tier:
        try:
            tier = tier_registry.find_tier(args.tier); tier_registry.require_available(tier)
        except tier_registry.TierError as exc:
            print('run_sixarm error: ' + str(exc), file=sys.stderr); return 2
    if args.data_dir is None:
        data_root = (tier or {}).get('data_root') or os.environ.get('AIHUB_BENCHMARK_DATA') or DEFAULT_DATA_DIR
    else:
        data_root = args.data_dir
    data_dir = Path(data_root); manifest = json.loads((data_dir/'manifest.json').read_text())
    baseline = manifest.get('baseline', {})
    episode_timeout = float(args.episode_timeout if args.episode_timeout is not None else ((tier or {}).get('per_episode_timeout_s', baseline.get('per_episode_timeout_s', 120))))
    max_wall = float(args.max_wall_seconds if args.max_wall_seconds is not None else ((tier or {}).get('global_wall_cap_s', baseline.get('global_wall_cap_s', 1800))))
    repeats = int(args.repeats if args.repeats is not None else ((tier or {}).get('repeats', 1)))
    if repeats < 1: raise SystemExit('repeats must be >= 1')
    arms = [a.strip() for a in args.arms.split(',') if a.strip()]
    for a in arms:
        if a not in DEFAULT_ARMS: raise SystemExit('unknown arm ' + a)
    tasks = manifest['tasks']
    if args.tasks:
        wanted = {x.strip() for x in args.tasks.split(',') if x.strip()}; tasks = [t for t in tasks if t['task_id'] in wanted]
        missing = wanted - {t['task_id'] for t in tasks}
        if missing: raise SystemExit('unknown tasks: ' + ','.join(sorted(missing)))
    elif tier and tier.get('task_ids'):
        wanted = set(tier['task_ids']); tasks = [t for t in tasks if t['task_id'] in wanted]
        missing = wanted - {t['task_id'] for t in tasks}
        if missing: raise SystemExit('unknown tasks in tier ' + str(tier.get('name')) + ': ' + ','.join(sorted(missing)))
    if not tasks: raise SystemExit('no tasks selected')
    if args.dry_run:
        print(json.dumps({'tier': (tier or {}).get('name'), 'arms': arms, 'tasks': len(tasks), 'repeats': repeats, 'planned_episodes': len(tasks)*len(arms)*repeats, 'workers_per_arm': args.workers_per_arm, 'episode_timeout_s': episode_timeout, 'max_wall_seconds': max_wall}, ensure_ascii=False, indent=2)); return 0
    key = load_key()
    run_dir = data_dir / 'runs' / args.run_id
    if run_dir.exists(): raise SystemExit('run dir exists: ' + str(run_dir))
    run_dir.mkdir(parents=True)
    versions = {a: run_version(BIN[a]) for a in arms}
    started_at = utc_now_iso(); start_mono = time.monotonic(); deadline_mono = start_mono + max_wall
    print('SIXARM_START', json.dumps({'run_id': args.run_id, 'arms': arms, 'tasks': len(tasks), 'workers_per_arm': args.workers_per_arm, 'timeout_s': episode_timeout, 'wall_cap_s': max_wall, 'versions': versions}, ensure_ascii=False), flush=True)
    results: list[dict[str, Any]] = []
    lock = __import__('threading').Lock()
    per_arm_results: dict[str, list[dict[str, Any]]] = {a: [] for a in arms}
    # dedicated thread per arm; each arm submits tasks to its own pool -> all six arms run concurrently
    arm_threads = []
    def arm_worker(arm: str):
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers_per_arm) as ex:
            futs = {}
            for t in tasks:
                for rep in range(1, repeats + 1):
                    futs[ex.submit(run_episode, arm, t, data_dir, run_dir, key, episode_timeout, deadline_mono, rep)] = (t, rep)
            for fut in concurrent.futures.as_completed(futs):
                t, rep = futs[fut]
                try: rec = fut.result()
                except Exception as exc:
                    rec = {'arm': arm, 'task_id': t['task_id'], 'repeat': rep, 'category': t.get('category'), 'harness_wall_s': None, 'exit_code': None, 'timed_out': False, 'run_error': 'exception: ' + str(exc)[:200], 'verdict': None, 'quality_score': None, 'passed': False, 'reasons': ['runner_exception']}
                with lock:
                    results.append(rec); per_arm_results[arm].append(rec)
                print('SIXARM_EPISODE', json.dumps({'arm': arm, 'task': rec['task_id'], 'repeat': rep, 'passed': rec['passed'], 'verdict': rec.get('verdict'), 'quality': rec.get('quality_score'), 'wall_s': rec.get('harness_wall_s'), 'timeout': rec.get('timed_out'), 'error': rec.get('run_error')}, ensure_ascii=False), flush=True)
    import threading
    for arm in arms:
        th = threading.Thread(target=arm_worker, args=(arm,), daemon=True); th.start(); arm_threads.append(th)
    for th in arm_threads: th.join()
    ended_at = utc_now_iso(); total_wall = round(time.monotonic() - start_mono, 3)
    (run_dir / 'results.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in sorted(results, key=lambda x: (x['arm'], x['task_id']))) + '\n')
    # arm summaries
    arm_summaries = {}
    for arm in arms:
        rs = sorted(per_arm_results[arm], key=lambda x: x['task_id'])
        walls = [float(r['harness_wall_s']) for r in rs if r.get('harness_wall_s') is not None]
        passed = [r for r in rs if r.get('passed')]
        cats = {}
        for r in rs:
            c = r.get('category') or 'unknown'; cats.setdefault(c, {'planned': 0, 'passed': 0, 'failed': 0}); cats[c]['planned'] += 1; cats[c]['passed' if r.get('passed') else 'failed'] += 1
        qs = [float(r['quality_score']) for r in rs if r.get('quality_score') is not None]
        starts=[datetime.fromisoformat(r['started_at'].replace('Z','+00:00')) for r in rs if r.get('started_at')]
        ends=[datetime.fromisoformat(r['started_at'].replace('Z','+00:00'))+timedelta(seconds=float(r.get('harness_wall_s') or 0)) for r in rs if r.get('started_at')]
        arm_makespan = round((max(ends)-min(starts)).total_seconds(), 3) if starts else None
        arm_summaries[arm] = {'harness_version': versions.get(arm), 'arm_makespan_s': arm_makespan, 'planned': len(tasks) * repeats, 'executed': len(rs), 'passed': len(passed), 'failed': len(rs)-len(passed), 'timeouts': sum(1 for r in rs if r.get('timed_out')), 'run_errors': sum(1 for r in rs if r.get('run_error')), 'verify_errors': sum(1 for r in rs if r.get('verify_error')), 'pass_rate': round(len(passed)/len(rs), 4) if rs else 0, 'quality_mean': round(sum(qs)/len(qs), 4) if qs else None, 'p50_s': round(pctl(walls, 0.5), 3), 'p95_s': round(pctl(walls, 0.95), 3), 'dhr_120s_rate': round(sum(1 for w in walls if w <= 120)/len(walls), 4) if walls else 0, 'arm_wall_s': round(max((r.get('harness_wall_s') or 0) for r in rs), 3) if rs else 0, 'categories': cats, 'quality_gate_passed': bool(len(rs)==len(tasks)*repeats and len(passed)==len(tasks)*repeats and all(not r.get('timed_out') and not r.get('run_error') and not r.get('verify_error') for r in rs))}
    summary = {'schema_version': 'aihub.benchmark30.sixarm-summary.v1', 'benchmark_id': manifest.get('benchmark_id'), 'run_id': args.run_id, 'started_at': started_at, 'ended_at': ended_at, 'total_wall_s': total_wall, 'max_wall_seconds': max_wall, 'parallel': {'arms_concurrent': True, 'workers_per_arm': args.workers_per_arm, 'arms': arms}, 'episode_timeout_s': episode_timeout, 'model': MODEL, 'provider': 'modelhub', 'harness_versions': versions, 'tasks_planned': len(tasks), 'repeats': repeats, 'episodes_planned': len(tasks)*len(arms)*repeats, 'episodes_executed': len(results), 'arms': arm_summaries}
    (run_dir / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print('SIXARM_DONE', json.dumps({'run_id': args.run_id, 'total_wall_s': total_wall, 'arms': {a: {'passed': arm_summaries[a]['passed'], 'planned': arm_summaries[a]['planned'], 'p50_s': arm_summaries[a]['p50_s'], 'p95_s': arm_summaries[a]['p95_s']} for a in arms}}, ensure_ascii=False), flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
