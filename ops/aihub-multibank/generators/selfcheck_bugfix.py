#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, '/tmp')
from bank_common import TASKS

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
BANKS = ['B', 'C', 'D', 'E']
TASK_IDS = TASKS['bugfix']
PY = sys.executable
TIMEOUT = 15

def tree_files(base):
    base = Path(base)
    if not base.exists():
        return set()
    return {str(p.relative_to(base)) for p in base.rglob('*') if p.is_file()}

def tree_bytes(base):
    base = Path(base)
    out = {}
    for p in sorted(base.rglob('*')):
        if p.is_file():
            out[str(p.relative_to(base))] = p.read_bytes()
    return out

def run_cmd(cmd, cwd, env):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        return p.returncode, p.stdout, p.stderr, time.time() - t0, False
    except subprocess.TimeoutExpired as e:
        return -999, (e.stdout or b'').decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or ''), (e.stderr or b'').decode(errors='replace') if isinstance(e.stderr, bytes) else (e.stderr or ''), time.time() - t0, True

def main():
    failures = []
    results = []
    for bank in BANKS:
        for task_id in TASK_IDS:
            task_dir = ROOT / f'bank-{bank}' / 'tasks' / task_id
            errs = []
            meta = {}
            if not task_dir.is_dir():
                failures.append((bank, task_id, ['missing task dir']))
                continue
            meta_path = task_dir / 'meta.json'
            if not meta_path.is_file():
                errs.append('missing meta.json')
            else:
                meta = json.loads(meta_path.read_text())
                if meta.get('task_id') != task_id or meta.get('bank') != bank or meta.get('category') != 'bugfix':
                    errs.append('meta identity mismatch')
            prompt_path = task_dir / 'prompt.txt'
            if not prompt_path.is_file() or len(prompt_path.read_text().strip()) < 50:
                errs.append('missing/short prompt.txt')
            hidden_src = task_dir / 'hidden_tests'
            hidden_files = sorted(p.name for p in hidden_src.glob('test_*_hidden.py')) if hidden_src.is_dir() else []
            if not hidden_files:
                errs.append('no hidden tests')
            repo_src = task_dir / 'repo'
            ref_src = task_dir / 'reference'
            if not repo_src.is_dir() or not ref_src.is_dir():
                errs.append('missing repo/reference')
                failures.append((bank, task_id, errs))
                continue
            # verify visible tests exist in both
            if not (repo_src / 'tests').is_dir() or not list((repo_src / 'tests').glob('test_*.py')):
                errs.append('no visible tests in repo')
            # protected tests unchanged
            repo_tests = tree_bytes(repo_src / 'tests') if (repo_src / 'tests').is_dir() else {}
            ref_tests = tree_bytes(ref_src / 'tests') if (ref_src / 'tests').is_dir() else {}
            if repo_tests != ref_tests:
                errs.append('tests/ differs between repo and reference')
            # reference changes only allowed paths
            repo_all = tree_bytes(repo_src)
            ref_all = tree_bytes(ref_src)
            changed = sorted(k for k in set(repo_all) | set(ref_all) if repo_all.get(k) != ref_all.get(k))
            allowed = meta.get('allowed_paths', [])
            if not changed:
                errs.append('no reference changes')
            if set(changed) != set(allowed):
                errs.append(f'changed paths {changed} != allowed_paths {allowed}')
            if any(c.startswith('tests/') for c in changed):
                errs.append('tests changed in reference')
            if any(c.startswith('tests/') for c in allowed):
                errs.append('tests in allowed_paths')

            with tempfile.TemporaryDirectory(prefix=f'selfcheck-{bank}-{task_id}-') as td:
                td = Path(td)
                repo_tmp = td / 'repo'
                ref_tmp = td / 'reference'
                hidden_repo_tmp = td / 'hidden_repo'
                hidden_ref_tmp = td / 'hidden_reference'
                shutil.copytree(repo_src, repo_tmp)
                shutil.copytree(ref_src, ref_tmp)
                shutil.copytree(hidden_src, hidden_repo_tmp)
                shutil.copytree(hidden_src, hidden_ref_tmp)

                base_env = os.environ.copy()
                base_env['PYTHONDONTWRITEBYTECODE'] = '1'
                vis_cmd = [PY, '-m', 'unittest', 'discover', '-s', 'tests', '-v']
                hid_cmd = [PY, '-m', 'unittest', 'discover', '-s', '.', '-p', 'test_*_hidden.py', '-v']

                env_repo = dict(base_env, AIHUB_REPO=str(repo_tmp))
                env_ref = dict(base_env, AIHUB_REPO=str(ref_tmp))

                rc_rv, out_rv, err_rv, t_rv, to_rv = run_cmd(vis_cmd, repo_tmp, env_repo)
                rc_rh, out_rh, err_rh, t_rh, to_rh = run_cmd(hid_cmd, hidden_repo_tmp, env_repo)
                rc_fv, out_fv, err_fv, t_fv, to_fv = run_cmd(vis_cmd, ref_tmp, env_ref)
                rc_fh, out_fh, err_fh, t_fh, to_fh = run_cmd(hid_cmd, hidden_ref_tmp, env_ref)

                checks = {
                    'fixture_visible_fail': rc_rv != 0 and not to_rv,
                    'fixture_hidden_fail': rc_rh != 0 and not to_rh,
                    'reference_visible_pass': rc_fv == 0 and not to_fv,
                    'reference_hidden_pass': rc_fh == 0 and not to_fh,
                }
                for name, ok in checks.items():
                    if not ok:
                        errs.append(f'{name} failed')
                if not checks['fixture_visible_fail']:
                    errs.append(f'  repo visible rc={rc_rv} timeout={to_rv}\n{out_rv[-1500:]}\n{err_rv[-1500:]}')
                if not checks['fixture_hidden_fail']:
                    errs.append(f'  repo hidden rc={rc_rh} timeout={to_rh}\n{out_rh[-1500:]}\n{err_rh[-1500:]}')
                if not checks['reference_visible_pass']:
                    errs.append(f'  ref visible rc={rc_fv} timeout={to_fv}\n{out_fv[-1500:]}\n{err_fv[-1500:]}')
                if not checks['reference_hidden_pass']:
                    errs.append(f'  ref hidden rc={rc_fh} timeout={to_fh}\n{out_fh[-1500:]}\n{err_fh[-1500:]}')
                max_t = max(t_rv, t_rh, t_fv, t_fh)
                if max_t >= 1.0:
                    errs.append(f'  slowest test run {max_t:.2f}s (target <1s)')
            status = 'PASS' if not errs else 'FAIL'
            results.append((bank, task_id, status, meta.get('title', ''), max_t if 'max_t' in locals() else 0.0))
            if errs:
                failures.append((bank, task_id, errs))
            print(f'[{status}] bank-{bank}/{task_id}  {meta.get("title", "")}')
    print('\n===== SUMMARY =====')
    print(f'Tasks checked: {len(BANKS) * len(TASK_IDS)}')
    print(f'Passed: {sum(1 for r in results if r[2] == "PASS")}')
    print(f'Failed: {len(failures)}')
    if failures:
        print('\nFailure details:')
        for bank, task_id, errs in failures:
            print(f'--- bank-{bank}/{task_id} ---')
            for e in errs:
                print(e)
        sys.exit(1)
    print('All 32 tasks passed all checks.')

if __name__ == '__main__':
    main()
