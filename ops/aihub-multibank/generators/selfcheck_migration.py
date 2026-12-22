#!/usr/bin/env python3
"""Self-check generated migration tasks for banks B, C, D, E."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
TASK_IDS = ['migration-02', 'migration-03', 'migration-04', 'migration-05',
            'migration-06', 'migration-07', 'migration-08',
            'task3-migration-config']
BANKS = ['B', 'C', 'D', 'E']


def files_under(path):
    result = {}
    if not path.exists():
        return result
    for p in sorted(path.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            result[str(p.relative_to(path))] = p.read_bytes()
    return result


def run(cmd, cwd, env):
    full_env = os.environ.copy()
    full_env.update(env)
    full_env['PYTHONDONTWRITEBYTECODE'] = '1'
    proc = subprocess.run(cmd, cwd=str(cwd), env=full_env,
                          capture_output=True, text=True, timeout=30)
    return proc.returncode, proc.stdout + proc.stderr


def check_task(task_dir):
    errors = []
    meta_path = task_dir / 'meta.json'
    if not meta_path.exists():
        return ['missing meta.json']
    meta = json.loads(meta_path.read_text())
    allowed = set(meta.get('allowed_paths', []))
    repo = task_dir / 'repo'
    reference = task_dir / 'reference'
    hidden = task_dir / 'hidden_tests'
    if not (repo / 'tests').is_dir():
        errors.append('missing repo/tests')
    if not (reference / 'tests').is_dir():
        errors.append('missing reference/tests')
    if not hidden.is_dir():
        errors.append('missing hidden_tests')
    if errors:
        return errors

    # Protected tests unchanged.
    repo_tests = files_under(repo / 'tests')
    ref_tests = files_under(reference / 'tests')
    if not repo_tests:
        errors.append('no visible tests')
    if repo_tests != ref_tests:
        errors.append('visible tests differ between repo and reference')

    # Reference changes restricted to allowed paths and allowed covers all changes.
    repo_files = files_under(repo)
    ref_files = files_under(reference)
    changed = {p for p in set(repo_files) | set(ref_files)
               if repo_files.get(p) != ref_files.get(p)}
    if not changed:
        errors.append('no reference changes')
    if not changed <= allowed:
        errors.append('reference changes outside allowed: %s' % sorted(changed - allowed))
    if not allowed <= changed:
        errors.append('allowed paths not changed: %s' % sorted(allowed - changed))

    with tempfile.TemporaryDirectory(prefix='mig_check_') as td:
        td = Path(td)
        fix_repo = td / 'fixture_repo'
        ref_repo = td / 'reference_repo'
        fix_hidden = td / 'fixture_hidden'
        ref_hidden = td / 'reference_hidden'
        shutil.copytree(repo, fix_repo)
        shutil.copytree(reference, ref_repo)
        shutil.copytree(hidden, fix_hidden)
        shutil.copytree(hidden, ref_hidden)
        visible_cmd = ['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
        # Fixture visible must fail.
        rc, out = run(visible_cmd, fix_repo, {})
        if rc == 0:
            errors.append('fixture visible unexpectedly passed')
        # Fixture hidden must fail.
        rc, out = run(['python3', '-m', 'unittest', 'discover', '-s', str(fix_hidden), '-v'],
                      td, {'AIHUB_REPO': str(fix_repo)})
        if rc == 0:
            errors.append('fixture hidden unexpectedly passed')
        # Reference visible must pass.
        rc, out = run(visible_cmd, ref_repo, {})
        if rc != 0:
            errors.append('reference visible failed: ' + out[-500:])
        # Reference hidden must pass.
        rc, out = run(['python3', '-m', 'unittest', 'discover', '-s', str(ref_hidden), '-v'],
                      td, {'AIHUB_REPO': str(ref_repo)})
        if rc != 0:
            errors.append('reference hidden failed: ' + out[-1500:])
    return errors


def main():
    partial = '--partial' in sys.argv
    task_dirs = []
    for bank in BANKS:
        for task_id in TASK_IDS:
            d = ROOT / ('bank-' + bank) / 'tasks' / task_id
            if d.exists():
                task_dirs.append((bank, task_id, d))
    failures = {}
    for bank, task_id, d in task_dirs:
        errs = check_task(d)
        label = bank + '/' + task_id
        if errs:
            failures[label] = errs
            print('FAIL', label)
            for e in errs:
                print('  -', e)
        else:
            print('PASS', label)
    print('checked %d tasks; %d passed, %d failed' % (
        len(task_dirs), len(task_dirs) - len(failures), len(failures)))
    expected = 32
    if not partial and len(task_dirs) != expected:
        print('ERROR: expected %d tasks, found %d' % (expected, len(task_dirs)))
        return 2
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
