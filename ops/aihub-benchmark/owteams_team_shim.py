#!/usr/bin/env python3
"""OpenWorker native Agent Teams (B protocol) shim for AIHub benchmark runner."""
from __future__ import annotations
import hashlib, json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

BIN = os.environ.get('AIHUB_OPENWORKER_BIN', '/hf3fs-jd/data/tmp/aihub-openworker-20261218/tests/agent-teams-teamflow/install/node_modules/.bin/owteams')
BASE = Path('/tmp/aihub-openworker-team-home')

def run_git(repo: Path, args: list[str]) -> str:
    r = subprocess.run(['git', '-C', str(repo)] + args, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()

def read_json(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:
        return None

def main() -> int:
    repo = Path.cwd().resolve()
    prompt = sys.stdin.buffer.read().decode('utf-8', 'replace')
    prompt = re.sub(r'(?im)^\s*(?:[-*]|\d+\.)?\s*Do not use subagents or workflows\.?\s*$', '', prompt)
    prompt += ('\n\n[Team mode] Use the OpenWorker Agent Teams native workflow in this repository: prepare the workspace, create implementation and independent verification tickets, have workers implement and verify, and integrate the verified commit into the local openworker branch. Work only inside this repository. Do not push. Ensure the final integrated result passes the visible tests and clean up __pycache__/.openworker artifacts before finishing.\n')
    for k, v in [('user.name','OpenWorker'),('user.email','openworker@localhost'),('commit.gpgsign','false')]:
        subprocess.run(['git', '-C', str(repo), 'config', k, v], capture_output=True, text=True)
    key = hashlib.sha1(str(repo).encode()).hexdigest()[:12]
    home = BASE / ('home-' + key)
    vendor_home = BASE / ('vendor-' + key)
    for d in [home, vendor_home / '.config', vendor_home / '.claude', vendor_home / '.codex']:
        d.mkdir(parents=True, exist_ok=True)
    cfg = home / 'config.json'
    cfg.write_text(json.dumps({
        'leadRuntime': 'openworker', 'model': 'modelhub/deepseek-flash',
        'approvalMode': 'bypass-approvals',
        'providers': [{'id':'modelhub','api':'responses','baseUrl':'http://127.0.0.1:18199/v1','apiKeyEnv':'MODELHUB_API_KEY'}],
        'workerRoles': {'implementer': {'runtime':'openworker','model':'modelhub/deepseek-flash'}, 'verifier': {'runtime':'openworker','model':'modelhub/deepseek-flash'}},
        'modelOutputLimits': {'modelhub/deepseek-flash': 32768},
        'workerConcurrency': {'implementer': 1, 'verifier': 1},
    }, indent=2) + '\n')
    env = os.environ.copy()
    env.update({
        'OW_HOME': str(home), 'HOME': str(vendor_home),
        'XDG_CONFIG_HOME': str(vendor_home / '.config'),
        'CLAUDE_CONFIG_DIR': str(vendor_home / '.claude'), 'CODEX_HOME': str(vendor_home / '.codex'),
        'ANTHROPIC_BASE_URL': 'http://127.0.0.1:18199', 'ANTHROPIC_API_KEY': 'local-proxy',
        'OPENAI_API_KEY': 'local-proxy', 'MODELHUB_API_KEY': 'local-proxy',
        'GIT_AUTHOR_NAME': 'OpenWorker', 'GIT_AUTHOR_EMAIL': 'openworker@localhost',
        'GIT_COMMITTER_NAME': 'OpenWorker', 'GIT_COMMITTER_EMAIL': 'openworker@localhost',
        'NO_COLOR': '1', 'TERM': 'dumb', 'PYTHONUNBUFFERED': '1',
        'PATH': '/opt/dsh/node-v24.23.0-linux-x64/bin:/usr/local/bin:/usr/bin:/bin',
    })
    args = [BIN, '--no-color', '--approval-mode', 'bypass-approvals', '--sandbox', 'off', '--dir', str(repo), prompt]
    proc = subprocess.Popen(args, cwd=str(repo), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    out_path = home / 'cli.stdout.log'; err_path = home / 'cli.stderr.log'
    locks = {'lock': threading.Lock(), 'stdout': '', 'stderr': '', 'last_output': time.time(), 'answered': {}, 'last_answer': 0.0}
    def reader(stream, name):
        f = open(out_path if name == 'stdout' else err_path, 'ab')
        while True:
            chunk = stream.read(4096)
            if not chunk: break
            f.write(chunk); f.flush()
            with locks['lock']:
                locks[name] = (locks[name] + chunk.decode('utf-8', 'replace'))[-12000:]
                locks['last_output'] = time.time()
        f.close()
    threading.Thread(target=reader, args=(proc.stdout, 'stdout'), daemon=True).start()
    threading.Thread(target=reader, args=(proc.stderr, 'stderr'), daemon=True).start()
    def send(text, why):
        now = time.time()
        if now - locks['last_answer'] < 1.5: return
        locks['last_answer'] = now
        try:
            proc.stdin.write((text + '\n').encode()); proc.stdin.flush()
        except Exception:
            pass
    def full_output():
        return locks['stdout'] + '\n' + locks['stderr']
    def handle_prompts():
        text = full_output()
        def answer_for(key, pattern, decide):
            matches = list(re.finditer(pattern, text))
            seen = locks['answered'].get(key, 0)
            if len(matches) <= seen: return
            m = matches[seen]
            if len(text) - m.start() > 4000: return
            ans = decide(text, m)
            if ans is None: return
            locks['answered'][key] = seen + 1
            send(ans, key)
        answer_for('approval', r'Allow this\?', lambda t, m: 'y')
        answer_for('allow2', r'Allow\? ›', lambda t, m: 'y')
        answer_for('publish', r'Publish for new tickets\? \[y/N\] › ', lambda t, m: 'y')
        def question(t, m):
            seg = t[m.start(): m.start()+1500]
            if not ('Type the number of your choice.' in seg or 'Choose a number or type custom instructions.' in seg or 'Type your answer' in seg): return None
            if 'Always use an independent Verifier' in seg: return '2'
            if re.search(r'^\s+1\. ', seg, re.M): return '1'
            return 'Please proceed with the simplest reasonable option and continue the requested work.'
        answer_for('question', r'The agent asks:', question)
    def board_items():
        best = None
        projects = home / 'projects'
        if projects.exists():
            for pd in projects.iterdir():
                if not pd.is_dir(): continue
                for bp in pd.glob('work-board-*.json'):
                    data = read_json(bp)
                    if data is None: continue
                    mt = bp.stat().st_mtime
                    if best is None or mt > best[0]: best = (mt, bp, data)
        return best[2].get('items', []) if best else []
    base_branch = run_git(repo, ['rev-parse', '--abbrev-ref', 'HEAD']).strip() or 'main'
    if base_branch == 'HEAD':
        base_branch = run_git(repo, ['symbolic-ref', '--short', 'HEAD']).strip() or 'main'
    start = time.time(); timeout = float(os.environ.get('AIHUB_OPENWORKER_TEAM_TIMEOUT', '900'))
    last_change = start; last_summary = None; done = False
    while True:
        now = time.time(); handle_prompts()
        items = board_items()
        summary = ' | '.join('%s:%s:%s:%s' % (it.get('id'), it.get('status'), it.get('assignee'), it.get('role')) for it in items)
        if summary != last_summary:
            last_summary = summary; last_change = now
        branches = run_git(repo, ['branch', '--list', 'openworker/*']).split()
        integrated = 0
        for b in branches:
            b = b.lstrip('+').strip()
            if not b.startswith('openworker/'): continue
            try: integrated += int(run_git(repo, ['rev-list', '--count', base_branch + '..' + b]) or '0')
            except Exception: pass
        all_closed = bool(items) and all(it.get('status') in ('done', 'closed', 'cancelled') for it in items)
        if integrated > 0 and all_closed and (now - last_change > 20) and (now - locks['last_output'] > 8):
            done = True; break
        if proc.poll() is not None:
            done = True; break
        if now - start > timeout:
            break
        if not items and now - last_change > 70 and now - start > 100:
            send('Please call workspace.prepare, create implementation and verification tickets, complete the requested work, integrate the verified commit, and do not push.', 'prep nudge'); last_change = now
        time.sleep(1)
    if proc.poll() is None:
        try: proc.stdin.write(b'/exit\n'); proc.stdin.flush()
        except Exception: pass
        try: proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.send_signal(signal.SIGINT)
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=10)
    # Merge integrated openworker branch into the base working tree
    merged_ok = False
    run_git(repo, ['checkout', base_branch])
    for b in run_git(repo, ['branch', '--list', 'openworker/*']).split():
        b = b.lstrip('+').strip()
        if not b.startswith('openworker/'): continue
        try: ahead = int(run_git(repo, ['rev-list', '--count', base_branch + '..' + b]) or '0')
        except Exception: ahead = 0
        if ahead > 0:
            r = subprocess.run(['git', '-C', str(repo), 'merge', '--ff-only', b], capture_output=True, text=True)
            if r.returncode == 0: merged_ok = True; break
            r = subprocess.run(['git', '-C', str(repo), 'merge', '--no-edit', b], capture_output=True, text=True)
            if r.returncode == 0: merged_ok = True; break
    shutil.rmtree(repo / '.openworker', ignore_errors=True)
    try: (repo / '.openworker-coding.lock').unlink()
    except OSError: pass
    for cache in list(repo.rglob('__pycache__')):
        shutil.rmtree(cache, ignore_errors=True)
    subprocess.run(['git', '-C', str(repo), 'worktree', 'prune'], capture_output=True, text=True)
    out = locks['stdout'] + '\n' + locks['stderr']
    sys.stdout.write(out); sys.stdout.flush()
    if not done or not merged_ok:
        return 124 if not done else 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
