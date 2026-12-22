import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
TASK_IDS = ['config-migration-02', 'config-migration-03', 'config-migration-04',
            'config-migration-05', 'config-migration-06', 'config-migration-07',
            'config-migration-08', 'json-to-env']
BANKS = ['B', 'C', 'D', 'E']


def snapshot_tree(root):
    out = {}
    for p in sorted(root.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            rel = p.relative_to(root).as_posix()
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def run_cmd(cmd, cwd, env_extra=None):
    env = dict(os.environ)
    env.pop('AIHUB_REPO', None)
    if env_extra:
        env.update(env_extra)
    start = time.monotonic()
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True,
                          text=True, timeout=20)
    elapsed = time.monotonic() - start
    return proc.returncode, elapsed, proc.stdout, proc.stderr


def main():
    failures = []
    total = 0
    max_visible = 0.0
    max_hidden = 0.0
    for bank in BANKS:
        for task_id in TASK_IDS:
            total += 1
            label = f'bank-{bank}/{task_id}'
            task_root = ROOT / f'bank-{bank}' / 'tasks' / task_id
            repo = task_root / 'repo'
            ref = task_root / 'reference'
            hidden = task_root / 'hidden_tests'
            prompt = task_root / 'prompt.txt'
            meta_path = task_root / 'meta.json'
            problems = []

            for p in (repo, ref, hidden, prompt, meta_path):
                if not p.exists():
                    problems.append(f'missing {p}')
            if problems:
                failures.append((label, problems))
                continue

            meta = json.loads(meta_path.read_text())
            allowed = set(meta.get('allowed_paths', []))
            if meta.get('task_id') != task_id or meta.get('bank') != bank or meta.get('category') != 'config-migration':
                problems.append('meta identity mismatch')
            if meta.get('protected_paths') != ['tests']:
                problems.append('protected_paths mismatch')
            if not allowed:
                problems.append('empty allowed_paths')
            if any(p.startswith('tests/') or p == 'tests' for p in allowed):
                problems.append('allowed_paths includes tests')

            repo_snap = snapshot_tree(repo)
            ref_snap = snapshot_tree(ref)
            repo_tests = {k: v for k, v in repo_snap.items() if k.startswith('tests/')}
            ref_tests = {k: v for k, v in ref_snap.items() if k.startswith('tests/')}
            if not repo_tests:
                problems.append('no visible tests')
            if repo_tests != ref_tests:
                problems.append('tests differ between repo and reference')
            changed = sorted(p for p in set(repo_snap) | set(ref_snap)
                             if repo_snap.get(p) != ref_snap.get(p))
            if not changed:
                problems.append('no reference changes')
            for p in changed:
                if p not in allowed:
                    problems.append(f'reference change not allowed: {p}')
            if set(changed) != allowed:
                # allowed may include paths that did not change; emit sets exactly changed
                problems.append(f'allowed_paths mismatch changed={changed} allowed={sorted(allowed)}')
            hidden_files = sorted(p.name for p in hidden.glob('test_*_hidden.py'))
            if not hidden_files:
                problems.append('no hidden tests')
            if sorted(meta.get('hidden_tests', [])) != hidden_files:
                problems.append('hidden_tests meta mismatch')
            prompt_text = prompt.read_text()
            if not prompt_text.strip():
                problems.append('empty prompt')

            with tempfile.TemporaryDirectory(prefix='selfcheck-') as td:
                tmp = Path(td)
                fixture_copy = tmp / 'fixture'
                ref_copy = tmp / 'reference'
                shutil.copytree(repo, fixture_copy)
                shutil.copytree(ref, ref_copy)
                hidden_copy = tmp / 'hidden_tests'
                shutil.copytree(hidden, hidden_copy)

                vis_cmd = ['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
                fv_rc, fv_t, fv_out, fv_err = run_cmd(vis_cmd, fixture_copy)
                rh_rc, rh_t, rh_out, rh_err = run_cmd(
                    ['python3', '-m', 'unittest', 'discover', '-s', str(hidden_copy),
                     '-p', 'test_*_hidden.py', '-v'],
                    ref_copy, {'AIHUB_REPO': str(ref_copy)})
                fh_rc, fh_t, fh_out, fh_err = run_cmd(
                    ['python3', '-m', 'unittest', 'discover', '-s', str(hidden_copy),
                     '-p', 'test_*_hidden.py', '-v'],
                    fixture_copy, {'AIHUB_REPO': str(fixture_copy)})
                rv_rc, rv_t, rv_out, rv_err = run_cmd(vis_cmd, ref_copy)
                max_visible = max(max_visible, rv_t)
                max_hidden = max(max_hidden, rh_t)

                if fv_rc == 0:
                    problems.append('fixture_visible did not fail')
                if fh_rc == 0:
                    problems.append('fixture_hidden did not fail')
                if rv_rc != 0:
                    problems.append('reference_visible failed')
                if rh_rc != 0:
                    problems.append('reference_hidden failed')
                if rv_t >= 1.0:
                    problems.append(f'reference_visible slow: {rv_t:.3f}s')
                if rh_t >= 1.0:
                    problems.append(f'reference_hidden slow: {rh_t:.3f}s')

                if problems:
                    detail = []
                    for name, rc, out, err in (
                        ('fixture_visible', fv_rc, fv_out, fv_err),
                        ('reference_visible', rv_rc, rv_out, rv_err),
                        ('fixture_hidden', fh_rc, fh_out, fh_err),
                        ('reference_hidden', rh_rc, rh_out, rh_err),
                    ):
                        if (name.startswith('reference') and rc != 0) or \
                           (name.startswith('fixture') and rc == 0):
                            detail.append(f'--- {name} rc={rc} ---\n{out[-2000:]}\n{err[-2000:]}')
                    failures.append((label, problems, '\n'.join(detail)))

    print(f'checked {total} tasks')
    print(f'max reference visible time: {max_visible:.3f}s')
    print(f'max reference hidden time: {max_hidden:.3f}s')
    if failures:
        print(f'FAILURES: {len(failures)}')
        for item in failures:
            label, problems = item[0], item[1]
            print(f'[{label}]')
            for p in problems:
                print('  -', p)
            if len(item) > 2 and item[2]:
                print(item[2][:4000])
        sys.exit(1)
    print('ALL 32 TASKS PASSED')


if __name__ == '__main__':
    main()
