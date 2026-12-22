import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, '/tmp')
from bank_common import TASKS, THEMES, ROOT

BANKS = ['B', 'C', 'D', 'E']
CATEGORY = 'algorithm'
TASK_IDS = TASKS[CATEGORY]


def files_under(base):
    out = {}
    for p in sorted(base.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            out[str(p.relative_to(base))] = p.read_bytes()
    return out


def run_cmd(cmd, cwd, env, timeout=15):
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), env=env,
                              capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout + proc.stderr, time.time() - t0
    except subprocess.TimeoutExpired as exc:
        return 124, f'TIMEOUT {exc}', time.time() - t0


def main():
    failures = []
    max_time = 0.0
    checked = 0
    for bank in BANKS:
        for task_id in TASK_IDS:
            checked += 1
            task_dir = ROOT / f'bank-{bank}' / 'tasks' / task_id
            label = f'bank-{bank}/{task_id}'
            if not task_dir.is_dir():
                failures.append(f'{label}: missing task dir')
                print(f'FAIL {label}: missing task dir')
                continue
            repo = task_dir / 'repo'
            ref = task_dir / 'reference'
            hidden = task_dir / 'hidden_tests'
            prompt = task_dir / 'prompt.txt'
            meta_path = task_dir / 'meta.json'
            missing = [str(p) for p in (repo, ref, hidden, prompt, meta_path)
                       if not p.exists()]
            if missing:
                failures.append(f'{label}: missing {missing}')
                print(f'FAIL {label}: missing {missing}')
                continue

            meta = json.loads(meta_path.read_text())
            allowed = set(meta.get('allowed_paths', []))
            if meta.get('task_id') != task_id or meta.get('category') != CATEGORY or meta.get('bank') != bank:
                failures.append(f'{label}: meta mismatch')
                print(f'FAIL {label}: meta mismatch')
                continue

            # Tests unchanged between repo and reference
            repo_tests = files_under(repo / 'tests') if (repo / 'tests').exists() else {}
            ref_tests = files_under(ref / 'tests') if (ref / 'tests').exists() else {}
            tests_same = bool(repo_tests) and repo_tests == ref_tests
            # Diff repo vs reference
            repo_files = files_under(repo)
            ref_files = files_under(ref)
            changed = sorted(p for p in set(repo_files) | set(ref_files)
                             if repo_files.get(p) != ref_files.get(p))
            changes_covered = bool(changed) and set(changed) == allowed
            no_test_change = all(not p.startswith('tests/') for p in changed)
            hidden_files = sorted(p.name for p in hidden.iterdir() if p.is_file())
            hidden_ok = bool(hidden_files) and all(
                n.startswith('test_') and n.endswith('_hidden.py') for n in hidden_files)
            hidden_preamble_ok = all(
                'AIHUB_REPO' in (hidden / n).read_text() and
                'sys.path.insert(0, REPO)' in (hidden / n).read_text()
                for n in hidden_files)
            prompt_text = prompt.read_text()
            prompt_ok = ('Edit only these path(s): ' in prompt_text and
                         all(path in prompt_text for path in allowed))

            tmp_root = tempfile.mkdtemp(prefix=f'check_{bank}_{task_id}_')
            try:
                fixture_dir = Path(tmp_root) / 'fixture'
                ref_dir = Path(tmp_root) / 'reference'
                shutil.copytree(repo, fixture_dir)
                shutil.copytree(ref, ref_dir)
                env_base = dict(os.environ)
                env_base['PYTHONDONTWRITEBYTECODE'] = '1'

                visible_cmd = ['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
                fixture_env = dict(env_base, AIHUB_REPO=str(fixture_dir))
                ref_env = dict(env_base, AIHUB_REPO=str(ref_dir))

                fv_rc, fv_out, fv_t = run_cmd(visible_cmd, fixture_dir, fixture_env)
                max_time = max(max_time, fv_t)
                fh_cmd = ['python3', '-m', 'unittest', 'discover', '-s', str(hidden),
                          '-p', 'test_*_hidden.py', '-v']
                fh_rc, fh_out, fh_t = run_cmd(fh_cmd, fixture_dir, fixture_env)
                max_time = max(max_time, fh_t)
                rv_rc, rv_out, rv_t = run_cmd(visible_cmd, ref_dir, ref_env)
                max_time = max(max_time, rv_t)
                rh_rc, rh_out, rh_t = run_cmd(fh_cmd, ref_dir, ref_env)
                max_time = max(max_time, rh_t)

                checks = {
                    'tests_unchanged': tests_same and no_test_change,
                    'changes_covered': changes_covered,
                    'hidden_names': hidden_ok,
                    'hidden_preamble': hidden_preamble_ok,
                    'prompt_contract_footer': prompt_ok,
                    'fixture_visible_fail': fv_rc != 0,
                    'fixture_hidden_fail': fh_rc != 0,
                    'reference_visible_pass': rv_rc == 0,
                    'reference_hidden_pass': rh_rc == 0,
                }
                bad = [k for k, v in checks.items() if not v]
                if bad:
                    failures.append(f'{label}: {bad}')
                    print(f'FAIL {label}: {bad} (changed={changed}, allowed={sorted(allowed)})')
                    if not checks['fixture_visible_fail']:
                        print('  fixture visible unexpectedly PASSED\n' + fv_out[-1200:])
                    if not checks['fixture_hidden_fail']:
                        print('  fixture hidden unexpectedly PASSED\n' + fh_out[-1200:])
                    if not checks['reference_visible_pass']:
                        print('  reference visible FAILED\n' + rv_out[-2500:])
                    if not checks['reference_hidden_pass']:
                        print('  reference hidden FAILED\n' + rh_out[-3500:])
                    if not checks['tests_unchanged']:
                        print('  tests differ between repo and reference')
                    if not checks['changes_covered']:
                        print(f'  changed={changed} allowed={sorted(allowed)}')
                else:
                    print(f'PASS {label} (times: fv={fv_t:.2f}s fh={fh_t:.2f}s rv={rv_t:.2f}s rh={rh_t:.2f}s)')
            finally:
                shutil.rmtree(tmp_root, ignore_errors=True)

    print(f'\nChecked {checked} tasks; max single test command time {max_time:.2f}s')
    if failures:
        print(f'FAILURES ({len(failures)}):')
        for f in failures:
            print(' -', f)
        sys.exit(1)
    print('ALL 32 TASKS PASSED ALL CHECKS')


if __name__ == '__main__':
    main()
