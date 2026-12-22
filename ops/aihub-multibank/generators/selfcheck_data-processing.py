#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
BANKS = ['B', 'C', 'D', 'E']
TASK_IDS = ['data-processing-02', 'data-processing-03', 'data-processing-04', 'data-processing-05',
            'data-processing-06', 'data-processing-07', 'data-processing-08', 'gradebook']

failures = []
passed = 0
total = 0


def run(cmd, cwd, env):
    return subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=15)


def tree_files(base):
    out = {}
    for p in sorted(base.rglob('*')):
        if p.is_file():
            out[p.relative_to(base).as_posix()] = p.read_bytes()
    return out


for bank in BANKS:
    for tid in TASK_IDS:
        total += 1
        td = ROOT / f'bank-{bank}' / 'tasks' / tid
        label = f'{bank}/{tid}'
        errs = []
        if not td.is_dir():
            failures.append((label, ['task directory missing']))
            print('FAIL', label, 'missing')
            continue
        meta_path = td / 'meta.json'
        prompt_path = td / 'prompt.txt'
        if not meta_path.is_file() or not prompt_path.is_file():
            errs.append('meta.json or prompt.txt missing')
            meta = {}
        else:
            meta = json.loads(meta_path.read_text())
            if not prompt_path.read_text().strip():
                errs.append('prompt.txt empty')
        allowed = set(meta.get('allowed_paths', []))
        repo_dir = td / 'repo'
        ref_dir = td / 'reference'
        hid_src = td / 'hidden_tests'
        if not repo_dir.is_dir() or not ref_dir.is_dir() or not hid_src.is_dir():
            errs.append('repo/reference/hidden_tests missing')
            failures.append((label, errs))
            print('FAIL', label, errs)
            continue
        # File layout and change scope checks
        repo_files = tree_files(repo_dir)
        ref_files = tree_files(ref_dir)
        all_keys = set(repo_files) | set(ref_files)
        changed = {k for k in all_keys if repo_files.get(k) != ref_files.get(k)}
        if not (changed <= allowed):
            errs.append(f'changed outside allowed: {sorted(changed - allowed)}')
        if not changed:
            errs.append('no reference changes')
        visible_repo = {k: v for k, v in repo_files.items() if k.startswith('tests/')}
        visible_ref = {k: v for k, v in ref_files.items() if k.startswith('tests/')}
        if not visible_repo:
            errs.append('no visible tests')
        if visible_repo != visible_ref:
            errs.append('visible tests differ between repo and reference')
        if 'tests' not in meta.get('protected_paths', []):
            errs.append('protected_paths missing tests')
        hidden_files = sorted(p.name for p in hid_src.iterdir() if p.is_file())
        if not hidden_files:
            errs.append('no hidden tests')
        for n in hidden_files:
            if not (n.startswith('test_') and n.endswith('_hidden.py')):
                errs.append(f'bad hidden test name {n}')
            txt = (hid_src / n).read_text()
            if 'hidden_preamble' in txt or 'AIHUB_REPO' not in txt:
                errs.append(f'hidden test {n} does not use hidden preamble/AIHUB_REPO')
        # Runtime checks in temp copies
        tmp = Path(tempfile.mkdtemp(prefix='selfcheck_dp_'))
        try:
            for mode, src in [('repo', repo_dir), ('reference', ref_dir)]:
                work = tmp / mode
                shutil.copytree(src, work)
                hid = tmp / (mode + '_hidden')
                shutil.copytree(hid_src, hid)
                env = dict(os.environ)
                env['AIHUB_REPO'] = str(work)
                env['PYTHONDONTWRITEBYTECODE'] = '1'
                v = run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], work, env)
                h = run([sys.executable, '-m', 'unittest', 'discover', '-s', str(hid), '-v'], work, env)
                v_ran = 'Ran ' in (v.stdout + v.stderr) and 'Ran 0 tests' not in (v.stdout + v.stderr)
                h_ran = 'Ran ' in (h.stdout + h.stderr) and 'Ran 0 tests' not in (h.stdout + h.stderr)
                if mode == 'repo':
                    if v.returncode == 0 or not v_ran:
                        errs.append(f'fixture_visible_fail violated (rc={v.returncode}, ran={v_ran})')
                    if h.returncode == 0 or not h_ran:
                        errs.append(f'fixture_hidden_fail violated (rc={h.returncode}, ran={h_ran})')
                else:
                    if v.returncode != 0:
                        errs.append('reference_visible_pass violated: ' + (v.stdout + v.stderr)[-1200:])
                    if h.returncode != 0:
                        errs.append('reference_hidden_pass violated: ' + (h.stdout + h.stderr)[-1600:])
                    if not v_ran or not h_ran:
                        errs.append('reference tests did not run')
        finally:
            shutil.rmtree(tmp)
        if errs:
            failures.append((label, errs))
            print('FAIL', label)
            for e in errs:
                print('   -', e)
        else:
            passed += 1
            print('PASS', label)

print('\nSummary:', passed, '/', total, 'tasks passed')
if failures:
    print('Failures:', len(failures))
    sys.exit(1)
