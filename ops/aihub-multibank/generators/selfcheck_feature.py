import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
TASK_IDS = ['feature-02', 'feature-03', 'feature-04', 'feature-05',
            'feature-06', 'feature-07', 'feature-08', 'task2-feature-csvstats']
BANKS = ['B', 'C', 'D', 'E']


def run_cmd(cmd, cwd, env):
    return subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=20)


def walk_files(base):
    out = {}
    for p in sorted(base.rglob('*')):
        if p.is_file():
            out[str(p.relative_to(base))] = p.read_bytes()
    return out


def check_task(bank, task_id):
    task_dir = ROOT / f'bank-{bank}' / 'tasks' / task_id
    errors = []
    if not task_dir.is_dir():
        return [f'missing task dir {task_dir}']
    meta_path = task_dir / 'meta.json'
    if not meta_path.is_file():
        return ['missing meta.json']
    meta = json.loads(meta_path.read_text())
    allowed = set(meta.get('allowed_paths', []))
    prompt_path = task_dir / 'prompt.txt'
    if not prompt_path.is_file() or not prompt_path.read_text().strip():
        errors.append('missing/empty prompt.txt')
    else:
        prompt = prompt_path.read_text()
        for path in allowed:
            if path not in prompt:
                errors.append(f'allowed path {path} not mentioned in prompt')
    hidden_files = sorted((task_dir / 'hidden_tests').glob('test_*_hidden.py'))
    if sorted(x.name for x in hidden_files) != sorted(meta.get('hidden_tests', [])):
        errors.append('hidden test files mismatch meta')
    if not hidden_files:
        errors.append('no hidden tests')
    for hf in hidden_files:
        text = hf.read_text()
        if 'AIHUB_REPO' not in text or 'hidden_preamble' in text:
            errors.append(f'hidden test preamble check failed for {hf.name}')

    with tempfile.TemporaryDirectory(prefix='selfcheck_feature_') as td:
        td = Path(td)
        repo = td / 'repo'
        ref = td / 'reference'
        hidden = td / 'hidden_tests'
        shutil.copytree(task_dir / 'repo', repo)
        shutil.copytree(task_dir / 'reference', ref)
        shutil.copytree(task_dir / 'hidden_tests', hidden)

        repo_files = walk_files(repo)
        ref_files = walk_files(ref)
        changed = sorted(p for p in set(repo_files) | set(ref_files)
                         if repo_files.get(p) != ref_files.get(p))
        extra = [p for p in changed if p not in allowed]
        if extra:
            errors.append(f'reference changes outside allowed_paths: {extra}')
        uncovered = [p for p in allowed if p not in changed]
        if uncovered:
            errors.append(f'allowed_paths not changed: {uncovered}')
        repo_tests = {p: v for p, v in repo_files.items() if p.startswith('tests/')}
        ref_tests = {p: v for p, v in ref_files.items() if p.startswith('tests/')}
        if not repo_tests:
            errors.append('no visible tests')
        if repo_tests != ref_tests:
            errors.append('tests changed between repo and reference')

        env = os.environ.copy()
        env['PYTHONDONTWRITEBYTECODE'] = '1'

        # fixture visible: must fail
        env_repo = dict(env, AIHUB_REPO=str(repo))
        res = run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], repo, env_repo)
        if res.returncode == 0:
            errors.append(f'fixture visible unexpectedly passed\n{res.stdout}')
        # fixture hidden: must fail
        res = run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', str(hidden), '-v'],
                      td, env_repo)
        if res.returncode == 0:
            errors.append(f'fixture hidden unexpectedly passed\n{res.stdout}')

        # reference visible: must pass
        env_ref = dict(env, AIHUB_REPO=str(ref))
        res = run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], ref, env_ref)
        if res.returncode != 0:
            errors.append(f'reference visible failed\n{res.stdout}')
        # reference hidden: must pass
        res = run_cmd([sys.executable, '-m', 'unittest', 'discover', '-s', str(hidden), '-v'],
                      td, env_ref)
        if res.returncode != 0:
            errors.append(f'reference hidden failed\n{res.stdout}')
    return errors


def main():
    total = 0
    failures = []
    for bank in BANKS:
        for task_id in TASK_IDS:
            total += 1
            errs = check_task(bank, task_id)
            if errs:
                failures.append((bank, task_id, errs))
                print(f'FAIL bank-{bank}/{task_id}:')
                for err in errs:
                    print('  ' + err)
            else:
                print(f'PASS bank-{bank}/{task_id}')
    print(f'\nchecked {total} tasks, {len(failures)} failed')
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
