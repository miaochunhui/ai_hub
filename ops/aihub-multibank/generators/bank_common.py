import json, os, shutil, textwrap
from pathlib import Path
ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
TASKS = {
 'algorithm': ['algorithm-02','algorithm-03','algorithm-04','algorithm-05','algorithm-06','algorithm-07','algorithm-08','dedupe-events'],
 'bugfix': ['bugfix-02','bugfix-03','bugfix-04','bugfix-05','bugfix-06','bugfix-07','bugfix-08','task1-bugfix-intervals'],
 'cli-tool': ['cli-tool-02','cli-tool-03','cli-tool-04','cli-tool-05','cli-tool-06','cli-tool-07','cli-tool-08','log-summary'],
 'config-migration': ['config-migration-02','config-migration-03','config-migration-04','config-migration-05','config-migration-06','config-migration-07','config-migration-08','json-to-env'],
 'data-processing': ['data-processing-02','data-processing-03','data-processing-04','data-processing-05','data-processing-06','data-processing-07','data-processing-08','gradebook'],
 'data-structures': ['data-structures-02','data-structures-03','data-structures-04','data-structures-05','data-structures-06','data-structures-07','data-structures-08','lru-cache'],
 'feature': ['feature-02','feature-03','feature-04','feature-05','feature-06','feature-07','feature-08','task2-feature-csvstats'],
 'migration': ['migration-02','migration-03','migration-04','migration-05','migration-06','migration-07','migration-08','task3-migration-config'],
}
THEMES = {
 'B': ['inventory','clinic','library','transit','energy','factory','school','banking'],
 'C': ['logistics','hospital','museum','railway','solar','warehouse','campus','insurance'],
 'D': ['retail','pharmacy','archive','shipping','utility','assembly','academy','treasury'],
 'E': ['warehouse','laboratory','catalog','courier','microgrid','production','university','credit'],
}

def prompt_footer(allowed):
    return ('\nConstraints:\n- Edit only these path(s): ' + ', '.join(allowed) + '. Do not edit tests/ or any other file.\n- Standard library only; do not add dependencies.\n- Run `python3 -m unittest discover -s tests -v` and make all tests pass.\n- Do not use subagents or workflows. Finish with a concise summary of changes and test result.\n')

def emit(bank, category, task_id, title, prompt, repo_files, reference_changes, hidden_tests, expected_visible_cmd=None):
    # repo_files: dict rel->content (includes tests); reference_changes: dict rel->content for changed/new files only
    ref_files = dict(repo_files)
    for k, v in reference_changes.items():
        if k.startswith('tests/'):
            raise ValueError('cannot change tests: ' + k)
        ref_files[k] = v
    changed = sorted(p for p in set(repo_files) | set(ref_files) if repo_files.get(p) != ref_files.get(p))
    if not changed:
        raise ValueError('no reference changes for ' + task_id)
    allowed = changed
    if not any(k.startswith('tests/') for k in repo_files):
        raise ValueError('no visible tests for ' + task_id)
    root = ROOT / f'bank-{bank}' / 'tasks' / task_id
    if root.exists():
        shutil.rmtree(root)
    (root / 'repo').mkdir(parents=True)
    (root / 'reference').mkdir(parents=True)
    (root / 'hidden_tests').mkdir(parents=True)
    for base, files in [('repo', repo_files), ('reference', ref_files)]:
        for rel, content in files.items():
            p = root / base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
    for name, content in hidden_tests.items():
        if not name.startswith('test_') or not name.endswith('_hidden.py'):
            raise ValueError('bad hidden test name ' + name)
        (root / 'hidden_tests' / name).write_text(content)
    full_prompt = prompt.strip() + prompt_footer(allowed)
    (root / 'prompt.txt').write_text(full_prompt + '\n')
    meta = {'task_id': task_id, 'title': title, 'category': category, 'bank': bank, 'allowed_paths': allowed, 'protected_paths': ['tests'], 'hidden_tests': sorted(hidden_tests), 'synthetic_bank': bank != 'A'}
    (root / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
    entry = {
        'task_id': task_id, 'title': title, 'category': category,
        'fixture_rel': f'tasks/{task_id}/repo', 'prompt_rel': f'tasks/{task_id}/prompt.txt',
        'hidden_tests_dir': f'tasks/{task_id}/hidden_tests',
        'visible_cmd': ['python3','-m','unittest','discover','-s','tests','-v'],
        'allowed_paths': allowed, 'protected_paths': ['tests'],
    }
    return entry

def write_manifest(bank, entries):
    out = ROOT / f'bank-{bank}'
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        'schema_version': 'aihub.benchmark30.v1',
        'benchmark_id': f'aihub-30m-bank-{bank}-v1',
        'baseline': {'harness': 'dsh','profile': 'headless','model': 'deepseek-flash','provider': 'modelhub','repeats': 1,'per_episode_timeout_s': 300,'global_wall_cap_s': 1800},
        'tasks': entries,
    }
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')

def hidden_preamble():
    return 'import os, sys, unittest\nREPO = os.environ.get("AIHUB_REPO", os.getcwd())\nif REPO not in sys.path: sys.path.insert(0, REPO)\n'

VISIBLE_CMD = ['python3','-m','unittest','discover','-s','tests','-v']
