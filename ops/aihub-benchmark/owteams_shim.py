#!/usr/bin/env python3
"""Minimal OpenAI/OpenWorker shim for AIHub benchmark runner (single-agent A protocol)."""
from __future__ import annotations
import json, os, shutil, subprocess, sys
from pathlib import Path

BIN = os.environ.get('AIHUB_OPENWORKER_BIN', '/hf3fs-jd/data/tmp/aihub-openworker-20261218/tests/agent-teams-teamflow/install/node_modules/.bin/owteams')
HOME = Path(os.environ.get('AIHUB_OPENWORKER_HOME', '/tmp/aihub-openworker-bench-home'))
def ensure_home() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    cfg = HOME / 'config.json'
    if not cfg.exists():
        cfg.write_text(json.dumps({
            'leadRuntime': 'openworker',
            'model': 'modelhub/deepseek-flash',
            'approvalMode': 'bypass-approvals',
            'providers': [{'id':'modelhub','api':'responses','baseUrl':'http://127.0.0.1:18199/v1','apiKeyEnv':'MODELHUB_API_KEY'}],
            'modelOutputLimits': {'modelhub/deepseek-flash': 32768},
        }, indent=2) + '\n')

def main() -> int:
    ensure_home()
    repo = Path.cwd().resolve()
    prompt = sys.stdin.buffer.read()
    # The OpenWorker harness rejects very large single prompts (the 30m 64-task
    # project prompt is ~80KB).  Keep the exact same project specification by
    # writing it to a workspace file and sending a short pointer prompt; this
    # preserves the task contract while avoiding the harness prompt-size limit.
    if len(prompt) > 40000:
        spec = repo / 'PROJECT_TASKS.md'
        spec.write_bytes(prompt)
        prompt = (b'The complete project specification (all tasks, directories, allowed paths, '
                  b'constraints and required test commands) is in ./PROJECT_TASKS.md in the '
                  b'current directory. Read it first, then deliver ALL tasks exactly as specified. '
                  b'Do not modify tests or protected files; finish with a concise summary.\n')
    env = os.environ.copy()
    env.update({
        'OW_HOME': str(HOME),
        'MODELHUB_API_KEY': 'local-proxy',
        'OPENAI_API_KEY': 'local-proxy',
        'ANTHROPIC_API_KEY': 'local-proxy',
        'NO_COLOR': '1', 'TERM': 'dumb',
        'PYTHONUNBUFFERED': '1',
    })
    cmd = [BIN, '--no-color', '--approval-mode', 'bypass-approvals', '--sandbox', 'off', '--model', 'modelhub/deepseek-flash', '--dir', str(repo), 'run', '--prompt-file', '-', '--format', 'json', '--auto-answer']
    proc = subprocess.Popen(cmd, cwd=str(repo), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = proc.communicate(input=prompt, timeout=float(os.environ.get('AIHUB_OPENWORKER_TIMEOUT', '1800')))
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill(); out, err = proc.communicate(); rc = 124
    sys.stdout.buffer.write(out or b''); sys.stdout.buffer.flush()
    sys.stderr.buffer.write(err or b''); sys.stderr.buffer.flush()
    lock = repo / '.openworker-coding.lock'
    try:
        if lock.exists(): lock.unlink()
    except OSError:
        pass
    return int(rc or 0)

if __name__ == '__main__':
    raise SystemExit(main())
