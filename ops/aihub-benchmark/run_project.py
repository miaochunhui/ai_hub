#!/usr/bin/env python3
"""Project-level whole-tier delivery benchmark runner.

One isolated delivery environment/workspace per (tier, repeat, arm); all tasks of the
tier are delivered together as one project. No per-task sandbox/timeout. Only a tier-level
global deadline is enforced; completeness is verified after the delivery using the
independent verifier task-by-task on the delivered workspace snapshot.
"""
import argparse, concurrent.futures, hashlib, json, os, shutil, signal, subprocess, sys, time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import run_sixarm as six
import verify

DEFAULT_DATA_DIR = '/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/bank-A'
DEFAULT_OUT = '/hf3fs-jd/data/tmp/aihub-project-20261223'
SKILL_FILE = None
SKILL_TEXT = ''
SKILL_SHA = None
MODEL_SPEC = None
TIERS = {
    '3m': {'task_ids': ['task1-bugfix-intervals','task2-feature-csvstats','task3-migration-config','dedupe-events','gradebook','json-to-env','lru-cache','log-summary'], 'cap': 180.0},
    '10m': {'task_ids': ['algorithm-02','algorithm-03','algorithm-04','bugfix-02','bugfix-03','bugfix-04','cli-tool-02','cli-tool-03','cli-tool-04','config-migration-02','config-migration-03','config-migration-05','data-processing-02','data-processing-03','data-processing-04','data-structures-02','data-structures-05','lru-cache','feature-04','feature-05','feature-08','migration-02','migration-07','task3-migration-config'], 'cap': 600.0},
    '30m': {'cap': 1800.0},
}

def utc_now():
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')

def build_bundle(data_dir, tier, out_root, rep, arm, tasks, manifest_path):
    run_dir = out_root / tier / f'r{rep}' / arm
    if run_dir.exists(): shutil.rmtree(run_dir)
    workspace = run_dir / 'workspace'
    tasks_root = workspace / 'tasks'
    tasks_root.mkdir(parents=True)
    baselines = {}
    sections = []
    for i, t in enumerate(tasks, 1):
        tid = t['task_id']
        src = data_dir / t['fixture_rel']
        dst = tasks_root / tid
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
        # ensure writable
        for root, dirs, files in os.walk(dst):
            os.chmod(root, os.stat(root).st_mode | 0o700)
            for fn in files:
                try: os.chmod(Path(root)/fn, os.stat(Path(root)/fn).st_mode | 0o600)
                except OSError: pass
        baselines[tid] = verify.snapshot_repo(dst)
        p = data_dir / t['prompt_rel']
        ptxt = p.read_text(encoding='utf-8').strip() if p.exists() else ''
        sections.append(f'### Task {i}: {tid}\nDirectory: tasks/{tid}/\n\n{ptxt}\n')
    skill_prefix = ''
    if SKILL_TEXT:
        skill_prefix = (
            '## Soft-skill guidance (generic working principles; not task answers)\n'
            'Apply these methods where relevant; never memorize task IDs, fixtures, or hidden checks. '
            'If this guidance conflicts with a task README/prompt, the task contract wins.\n\n'
            + SKILL_TEXT.strip() + '\n\n---\n\n'
        )
        (run_dir / 'SKILL.md').write_text(SKILL_TEXT)
    prompt = skill_prefix + (
        f'You are delivering the complete {tier} benchmark project in the current directory. '
        f'This is ONE project delivery containing all {len(tasks)} tasks; complete ALL of them. '
        'Each task repository is under tasks/<task_id>/ and has its own README/tests. '
        'Work inside each task directory as needed; edit only the allowed paths for that task; '
        'do not modify tests/ in any task; do not use subagents or workflows; do not access the network. '
        'You are expected to deliver the whole project within one overall project time budget; '
        'there are no per-task time budgets. Finish with a concise summary of what was delivered and tested.\n\n'
        + '\n'.join(sections)
    )
    (run_dir / 'prompt.txt').write_text(prompt)
    (run_dir / 'baseline.json').write_text(json.dumps({'tier': tier, 'repeat': rep, 'arm': arm, 'tasks': baselines}, ensure_ascii=False))
    return run_dir, workspace, prompt, baselines

def run_one_arm(arm, tier, rep, tasks, data_dir, out_root, key):
    manifest_path = data_dir / 'manifest.json'
    run_dir, workspace, prompt, baselines = build_bundle(data_dir, tier, out_root, rep, arm, tasks, manifest_path)
    home = run_dir / 'home'; home.mkdir()
    six.prepare_home(arm, home, key)
    env = os.environ.copy(); env['MODELHUB_API_KEY'] = key
    if MODEL_SPEC: env['AIHUB_OPENCODE_MODEL_SPEC'] = MODEL_SPEC
    env.setdefault('PATH', '/home/mch/harness6-npm/node_modules/.bin:/opt/dsh/node-v24.23.0-linux-x64/bin:/usr/local/bin:/usr/bin:/bin')
    cmd, stdin_data, e = six.arm_command(arm, prompt, home, env)
    started = time.monotonic(); started_at = utc_now()
    out_f = (run_dir/'stdout.log').open('wb'); err_f = (run_dir/'stderr.log').open('wb')
    timed_out = False; returncode = None; run_error = None
    proc = None
    try:
        proc = subprocess.Popen(cmd, cwd=str(workspace), env=e, stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL, stdout=out_f, stderr=err_f, start_new_session=True)
        try:
            if stdin_data is not None:
                proc.communicate(input=stdin_data, timeout=TIERS[tier]['cap'])
            else:
                proc.wait(timeout=TIERS[tier]['cap'])
            returncode = proc.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try: os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception: pass
            try: proc.wait(timeout=10)
            except Exception: pass
            returncode = proc.returncode
    except Exception as exc:
        run_error = str(exc)
    finally:
        out_f.close(); err_f.close()
    wall = round(time.monotonic() - started, 3)
    ended_at = utc_now()
    # Independent verification of delivered workspace snapshot, task by task (post-delivery).
    task_results = []
    passed = 0
    for t in tasks:
        tid = t['task_id']
        vdir = run_dir / 'verify' / tid
        (vdir).mkdir(parents=True)
        delivered = workspace / 'tasks' / tid
        if delivered.is_dir():
            shutil.copytree(delivered, vdir / 'repo', ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
        else:
            (vdir / 'repo').mkdir()
        (vdir / 'baseline.json').write_text(json.dumps({'schema_version':'aihub.benchmark30.baseline.v1','task_id':tid,'files':baselines.get(tid,{})}))
        try:
            vr = verify.verify_episode(data_dir=data_dir, manifest_path=str(manifest_path), task_id=tid, episode_dir=vdir, test_timeout_s=60, max_wall_seconds=None)
        except Exception as exc:
            vr = {'task_id': tid, 'verdict': 'fail', 'passed': False, 'quality_score': 0.0, 'reasons': ['verify exception: '+str(exc)]}
        ok = vr.get('verdict') == 'pass'
        if ok: passed += 1
        task_results.append({'task_id': tid, 'passed': ok, 'quality_score': vr.get('quality_score'), 'reasons': vr.get('reasons', []), 'verify_dir': str(vdir)})
    planned = len(tasks)
    completeness = round(passed/planned, 4) if planned else 0.0
    result = {
        'schema_version': 'aihub.project-delivery.v1', 'tier': tier, 'repeat': rep, 'arm': arm,
        'started_at': started_at, 'ended_at': ended_at, 'wall_s': wall, 'global_cap_s': TIERS[tier]['cap'],
        'timed_out': timed_out, 'returncode': returncode, 'run_error': run_error,
        'tasks_planned': planned, 'tasks_passed': passed, 'completeness': completeness,
        'complete': bool(passed == planned and not timed_out and not run_error and returncode == 0),
        'quality_mean': round(sum((r.get('quality_score') or 0) for r in task_results)/planned, 4) if planned else 0.0,
        'task_results': task_results,
        'skill_file': SKILL_FILE, 'skill_sha256': SKILL_SHA, 'model_spec': MODEL_SPEC,
    }
    (run_dir / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default=DEFAULT_DATA_DIR)
    ap.add_argument('--out-root', default=DEFAULT_OUT)
    ap.add_argument('--tier', choices=['3m','10m','30m'], required=True)
    ap.add_argument('--arms', default='pi,opencode,claude-code,dsh,codex,antigravity,openworker')
    ap.add_argument('--repeats', type=int, default=5)
    ap.add_argument('--run-id', default=None)
    ap.add_argument('--skill-file', default=None, help='optional generic skill guidance file injected into project prompt')
    ap.add_argument('--model-spec', default=None, help='opencode-only full model spec, e.g. modelhub-responses/gpt-6.3-astra#max')
    a = ap.parse_args()
    global SKILL_FILE, SKILL_TEXT, SKILL_SHA, MODEL_SPEC
    if a.model_spec:
        MODEL_SPEC = a.model_spec
        print(f'MODEL_SPEC {MODEL_SPEC}', flush=True)
    if a.skill_file:
        sp = Path(a.skill_file).resolve()
        SKILL_FILE = str(sp); SKILL_TEXT = sp.read_text(encoding='utf-8') if sp.exists() else ''
        SKILL_SHA = hashlib.sha256(SKILL_TEXT.encode('utf-8')).hexdigest() if SKILL_TEXT else None
        print(f'SKILL_LOADED file={SKILL_FILE} sha256={SKILL_SHA} bytes={len(SKILL_TEXT.encode())}', flush=True)
    data_dir = Path(a.data_dir); out_root = Path(a.out_root); tier = a.tier
    manifest = json.loads((data_dir/'manifest.json').read_text())
    if tier == '30m':
        tasks = list(manifest['tasks'])
    else:
        wanted = set(TIERS[tier]['task_ids']); tasks = [t for t in manifest['tasks'] if t['task_id'] in wanted]
        if len(tasks) != len(wanted):
            raise SystemExit(f'task mismatch: expected {len(wanted)}, got {len(tasks)}')
    if tier == '30m' and len(tasks) < 64:
        raise SystemExit(f'30m task bank too small: {len(tasks)}')
    arms = [x.strip() for x in a.arms.split(',') if x.strip()]
    key = six.load_key()
    out_root.mkdir(parents=True, exist_ok=True)
    for rep in range(1, a.repeats+1):
        print(f'PROJECT_START tier={tier} repeat={rep} arms={arms} tasks={len(tasks)} cap={TIERS[tier]["cap"]} at={utc_now()}', flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(arms)) as ex:
            futs = {ex.submit(run_one_arm, arm, tier, rep, tasks, data_dir, out_root, key): arm for arm in arms}
            results = []
            for f in concurrent.futures.as_completed(futs):
                arm = futs[f]
                try:
                    r = f.result(); results.append(r)
                    print(f'PROJECT_ARM_DONE tier={tier} r{rep} {arm} wall={r["wall_s"]} complete={r["complete"]} completeness={r["completeness"]} timeout={r["timed_out"]}', flush=True)
                except Exception as exc:
                    print(f'PROJECT_ARM_ERROR tier={tier} r{rep} {arm} {exc}', flush=True)
        # summary for this tier/repeat
        rep_dir = out_root / tier / f'r{rep}'
        summary = {'tier': tier, 'repeat': rep, 'cap_s': TIERS[tier]['cap'], 'tasks_planned': len(tasks), 'skill_file': SKILL_FILE, 'skill_sha256': SKILL_SHA, 'model_spec': MODEL_SPEC, 'arms': {}}
        for arm in arms:
            rp = rep_dir / arm / 'result.json'
            if rp.exists():
                r = json.loads(rp.read_text()); summary['arms'][arm] = {k: r[k] for k in ['wall_s','timed_out','complete','completeness','tasks_passed','tasks_planned','quality_mean','returncode','run_error']}
        (rep_dir/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
        print(f'PROJECT_REP_DONE tier={tier} r{rep} at={utc_now()}', flush=True)
    print(f'PROJECT_TIER_DONE tier={tier} at={utc_now()}', flush=True)

if __name__ == '__main__':
    main()
