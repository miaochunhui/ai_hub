#!/usr/bin/env python3
"""Self-check all generated data-structures tasks."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
BANKS = ['B', 'C', 'D', 'E']
TASK_IDS = ['data-structures-02', 'data-structures-03', 'data-structures-04',
            'data-structures-05', 'data-structures-06', 'data-structures-07',
            'data-structures-08', 'lru-cache']


def file_map(base):
    out = {}
    for p in base.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc':
            out[str(p.relative_to(base))] = p.read_bytes()
    return out


def run_cmd(cmd, cwd, repo):
    env = dict(os.environ)
    env['AIHUB_REPO'] = str(repo)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    start = time.time()
    proc = subprocess.run(cmd, cwd=cwd, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=15)
    return proc.returncode, proc.stdout, time.time() - start


def summary_line(output):
    lines = [ln.strip() for ln in output.splitlines() if ln.strip()]
    return lines[-1] if lines else '<no output>'


def check_task(bank, task_id):
    errors = []
    task_dir = ROOT / f'bank-{bank}' / 'tasks' / task_id
    meta_path = task_dir / 'meta.json'
    prompt_path = task_dir / 'prompt.txt'
    repo = task_dir / 'repo'
    ref = task_dir / 'reference'
    hidden_src = task_dir / 'hidden_tests'
    if not meta_path.exists() or not prompt_path.exists() or not repo.is_dir() or not ref.is_dir() or not hidden_src.is_dir():
        return False, ['missing task files'], {}

    meta = json.loads(meta_path.read_text())
    allowed = sorted(meta.get('allowed_paths', []))
    if allowed != sorted(meta.get('allowed_paths', [])):
        errors.append('allowed_paths not sorted')
    prompt = prompt_path.read_text()
    if not prompt.strip():
        errors.append('empty prompt')
    for rel in allowed:
        if f'- {rel}' not in prompt and rel not in prompt:
            errors.append(f'prompt does not mention allowed path {rel}')

    repo_files = file_map(repo)
    ref_files = file_map(ref)
    if not any(rel.startswith('tests/') for rel in repo_files):
        errors.append('no visible tests')
    changed = sorted(rel for rel in set(repo_files) | set(ref_files)
                     if repo_files.get(rel) != ref_files.get(rel))
    if changed != allowed:
        errors.append(f'changed files {changed} != allowed {allowed}')
    test_rel_repo = sorted(rel for rel in repo_files if rel.startswith('tests/'))
    test_rel_ref = sorted(rel for rel in ref_files if rel.startswith('tests/'))
    if test_rel_repo != test_rel_ref:
        errors.append('visible test file set differs between repo and reference')
    for rel in test_rel_repo:
        if repo_files[rel] != ref_files[rel]:
            errors.append(f'visible test changed: {rel}')
    hidden_files = sorted(p.name for p in hidden_src.iterdir() if p.is_file())
    if not hidden_files:
        errors.append('no hidden tests')
    for name in hidden_files:
        if not (name.startswith('test_') and name.endswith('_hidden.py')):
            errors.append(f'bad hidden test name: {name}')
        body = (hidden_src / name).read_text()
        if 'AIHUB_REPO' not in body:
            errors.append(f'hidden test missing AIHUB_REPO: {name}')

    stats = {}
    with tempfile.TemporaryDirectory(prefix=f'sc-{bank}-{task_id}-') as td:
        tmp = Path(td)
        repo_run = tmp / 'repo_run'
        ref_run = tmp / 'ref_run'
        hidden_run = tmp / 'hidden_tests'
        shutil.copytree(repo, repo_run)
        shutil.copytree(ref, ref_run)
        shutil.copytree(hidden_src, hidden_run)
        hidden_cmd = ['python3', '-m', 'unittest', 'discover',
                      '-s', str(hidden_run), '-p', 'test_*_hidden.py', '-v']
        visible_cmd = ['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v']

        rc_fv, out_fv, t_fv = run_cmd(visible_cmd, repo_run, repo_run)
        rc_fh, out_fh, t_fh = run_cmd(hidden_cmd, repo_run, repo_run)
        rc_rv, out_rv, t_rv = run_cmd(visible_cmd, ref_run, ref_run)
        rc_rh, out_rh, t_rh = run_cmd(hidden_cmd, ref_run, ref_run)

        if not (rc_fv != 0 and 'FAILED' in out_fv):
            errors.append(f'fixture visible did not fail (rc={rc_fv}: {summary_line(out_fv)})')
        if 'SyntaxError' in out_fv or 'ImportError' in out_fv or 'ModuleNotFoundError' in out_fv:
            errors.append('fixture visible has import/syntax error')
        if not (rc_fh != 0 and 'FAILED' in out_fh):
            errors.append(f'fixture hidden did not fail (rc={rc_fh}: {summary_line(out_fh)})')
        if 'SyntaxError' in out_fh or 'ImportError' in out_fh or 'ModuleNotFoundError' in out_fh:
            errors.append('fixture hidden has import/syntax error')
        if not (rc_rv == 0 and 'OK' in out_rv):
            errors.append(f'reference visible failed (rc={rc_rv}: {summary_line(out_rv)})')
        if not (rc_rh == 0 and 'OK' in out_rh):
            errors.append(f'reference hidden failed (rc={rc_rh}: {summary_line(out_rh)})')
        max_time = max(t_fv, t_fh, t_rv, t_rh)
        for label, t in [('fv', t_fv), ('fh', t_fh), ('rv', t_rv), ('rh', t_rh)]:
            if t >= 1.0:
                errors.append(f'{label} took {t:.3f}s (>=1s)')
        stats = {
            'fixture_visible': (rc_fv, summary_line(out_fv), t_fv),
            'fixture_hidden': (rc_fh, summary_line(out_fh), t_fh),
            'reference_visible': (rc_rv, summary_line(out_rv), t_rv),
            'reference_hidden': (rc_rh, summary_line(out_rh), t_rh),
            'max_time': max_time,
        }
        if errors:
            stats['outputs'] = {
                'fixture_visible': out_fv,
                'fixture_hidden': out_fh,
                'reference_visible': out_rv,
                'reference_hidden': out_rh,
            }
    return (len(errors) == 0), errors, stats


def main():
    failures = []
    total = 0
    max_global = 0.0
    for bank in BANKS:
        for task_id in TASK_IDS:
            total += 1
            ok, errors, stats = check_task(bank, task_id)
            if ok:
                max_global = max(max_global, stats['max_time'])
                print(f'PASS {bank}/{task_id}: {stats["fixture_visible"][1]} | {stats["fixture_hidden"][1]} | {stats["reference_visible"][1]} | {stats["reference_hidden"][1]} ({stats["max_time"]:.3f}s)')
            else:
                print(f'FAIL {bank}/{task_id}:')
                for e in errors:
                    print(f'  - {e}')
                if 'outputs' in stats:
                    for key, out in stats['outputs'].items():
                        if out:
                            print(f'  [{key}]')
                            print('\n'.join('    ' + ln for ln in out.splitlines()[:80]))
                failures.append((bank, task_id, errors))
    print(f'\nChecked {total} tasks; {total - len(failures)} passed, {len(failures)} failed; max command time {max_global:.3f}s')
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
