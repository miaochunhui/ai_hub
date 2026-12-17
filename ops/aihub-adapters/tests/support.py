"""Offline test helpers for AIHub leaf adapters: local model stub and fake DSH CLI."""
from __future__ import annotations

import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


class _StubHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class StubModelServer:
    """Local OpenAI-compatible chat-completions endpoint; never uses real credentials."""

    def __init__(self, response_text: str = "STUB_MODEL_OK", *, block: bool = False, delay_s: float = 0.0) -> None:
        self.response_text = response_text
        self.block = block
        self.delay_s = delay_s
        self.requests: list[tuple[str, Any]] = []
        self.started_event = threading.Event()
        self.release_event = threading.Event()
        self._lock = threading.Lock()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
                return

            def _send(self, code: int, payload: Any, content_type: str = "application/json") -> None:
                if isinstance(payload, bytes):
                    body = payload
                else:
                    body = json.dumps(payload).encode("utf-8")
                try:
                    self.send_response(code)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def _read_body(self) -> bytes:
                transfer = (self.headers.get("Transfer-Encoding") or "").lower()
                if "chunked" in transfer:
                    chunks: list[bytes] = []
                    while True:
                        line = self.rfile.readline().strip()
                        if not line:
                            continue
                        size = int(line.split(b";", 1)[0], 16)
                        if size == 0:
                            while True:
                                trailer = self.rfile.readline()
                                if trailer in (b"\r\n", b"\n", b""):
                                    break
                            break
                        chunks.append(self.rfile.read(size))
                        self.rfile.read(2)
                    return b"".join(chunks)
                length = int(self.headers.get("Content-Length", "0") or "0")
                return self.rfile.read(length) if length else b"{}"

            def do_POST(self) -> None:  # noqa: N802
                raw = self._read_body()
                try:
                    payload = json.loads(raw or b"{}")
                except json.JSONDecodeError:
                    payload = {"raw": raw.decode("utf-8", "replace")}
                with owner._lock:
                    owner.requests.append((self.path, payload))
                    owner.started_event.set()
                if owner.block:
                    owner.release_event.wait(30)
                elif owner.delay_s:
                    time.sleep(owner.delay_s)
                model = payload.get("model", "stub-model")
                content = owner.response_text
                if payload.get("stream"):
                    chunks = [
                        {
                            "id": "chatcmpl-stub",
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model,
                            "choices": [{"index": 0, "delta": {"role": "assistant", "content": content}, "finish_reason": None}],
                        },
                        {
                            "id": "chatcmpl-stub",
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model,
                            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                        },
                    ]
                    body = "".join("data: " + json.dumps(chunk) + "\n\n" for chunk in chunks) + "data: [DONE]\n\n"
                    self._send(200, body.encode("utf-8"), "text/event-stream")
                else:
                    self._send(
                        200,
                        {
                            "id": "chatcmpl-stub",
                            "object": "chat.completion",
                            "created": int(time.time()),
                            "model": model,
                            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                        },
                    )

            def do_GET(self) -> None:  # noqa: N802
                with owner._lock:
                    owner.requests.append((self.path, None))
                if self.path.endswith("/models"):
                    self._send(200, {"object": "list", "data": [{"id": "stub-model", "object": "model"}]})
                else:
                    self._send(200, {"status": "ok"})

        self._server = _StubHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    @property
    def post_requests(self) -> list[tuple[str, Any]]:
        with self._lock:
            return [(path, payload) for path, payload in self.requests if path.endswith("/chat/completions")]

    def wait_for_request(self, timeout: float = 20.0) -> bool:
        return self.started_event.wait(timeout)

    def stop(self) -> None:
        self.release_event.set()
        self._server.shutdown()
        self._server.server_close()

    def __enter__(self) -> "StubModelServer":
        return self

    def __exit__(self, *args: Any) -> None:
        self.stop()


def temp_workspace(prefix: str = "aihub-adapter-work-") -> tempfile.TemporaryDirectory[str]:
    return tempfile.TemporaryDirectory(prefix=prefix)


def wait_until(predicate, timeout: float = 10.0, interval: float = 0.05) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return bool(predicate())


def make_fake_dsh(directory: Path) -> Path:
    """Write a deterministic fake DSH executable supporting --version and --json."""
    script = directory / "fake_dsh.py"
    lines = [
        f"#!{sys.executable}",
        "import json, os, sys, time",
        "if '--version' in sys.argv:",
        "    print('0.3.0-fake')",
        "    sys.exit(0)",
        "mode = os.environ.get('FAKE_DSH_SCENARIO', 'success')",
        "text = os.environ.get('FAKE_DSH_TEXT', 'DSH_FAKE_OK')",
        "pidfile = os.environ.get('FAKE_DSH_PIDFILE')",
        "if pidfile:",
        "    open(pidfile, 'w', encoding='utf-8').write(str(os.getpid()))",
        "invfile = os.environ.get('FAKE_DSH_INVOCATIONS')",
        "if invfile:",
        "    with open(invfile, 'a', encoding='utf-8') as handle:",
        "        handle.write('run\\n')",
        "prompt = sys.stdin.read() if '-' in sys.argv else ''",
        "promptfile = os.environ.get('FAKE_DSH_PROMPT_FILE')",
        "if promptfile:",
        "    open(promptfile, 'w', encoding='utf-8').write(prompt)",
        "def emit(obj):",
        "    print(json.dumps(obj), flush=True)",
        "emit({'type': 'session', 'sessionId': 'session-fake-1', 'cwd': os.getcwd()})",
        "emit({'type': 'status', 'phase': 'turn_start', 'turn': 1})",
        "emit({'type': 'status', 'phase': 'step_start', 'turn': 1, 'step': 1})",
        "if mode == 'hang':",
        "    while True:",
        "        time.sleep(0.5)",
        "if mode == 'fail':",
        "    emit({'type': 'final', 'sessionId': 'session-fake-1', 'reason': {'kind': 'error', 'error': {'message': 'fake failure', 'code': 'FAKE'}}, 'text': ''})",
        "    print('dsh: FAKE: fake failure', file=sys.stderr, flush=True)",
        "    sys.exit(1)",
        "emit({'type': 'text', 'text': text})",
        "emit({'type': 'status', 'phase': 'step_end', 'turn': 1, 'step': 1})",
        "emit({'type': 'status', 'phase': 'turn_end', 'turn': 1, 'reason': {'kind': 'completed'}})",
        "emit({'type': 'final', 'sessionId': 'session-fake-1', 'reason': {'kind': 'completed'}, 'text': text})",
        "sys.exit(0)",
    ]
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script


def fake_dsh_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": "/tmp",
        "LANG": "C.UTF-8",
    }
    if extra:
        env.update(extra)
    return env


def make_dsh_home(home: Path, port: int) -> Path:
    """Create an isolated DSH_HOME with a headless profile pointed at a local stub."""
    profile = home / "profiles" / "headless"
    profile.mkdir(parents=True, exist_ok=True)
    (profile / "package.json").write_text(
        json.dumps(
            {
                "name": "dsh-profile-headless",
                "private": True,
                "dependencies": {},
                "dsh": {
                    "profile": {
                        "bundles": ["@deepseek-ai/dsh-base", "@deepseek-ai/dsh-headless"]
                    }
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (profile / "cordis.yml").write_text("[]\n", encoding="utf-8")
    (profile / "pnpm-workspace.yaml").write_text(
        "packages:\n  - .\n\nnodeLinker: hoisted\nautoInstallPeers: false\n",
        encoding="utf-8",
    )
    (profile / "cordis.patch.yml").write_text(
        "\n".join(
            [
                "- id: agent-default-model",
                "  config:",
                "    provider: local-stub",
                "    model: stub-model",
                "- id: llm-pi-ai",
                "  config:",
                "    providers:",
                "      local-stub:",
                "        apiKeyEnv: LOCAL_STUB_API_KEY",
                "        api: openai-completions",
                f"        baseURL: http://127.0.0.1:{port}/v1",
                "        models:",
                "          - id: stub-model",
                "            input: [text]",
                "            compat:",
                "              maxTokensField: max_tokens",
                "- id: session-title-llm",
                "  disabled: true",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return home


def clean_dsh_env(home: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    node_bin = "/opt/dsh/node-v24.23.0-linux-x64/bin"
    path = node_bin + ":/usr/local/bin:/usr/bin:/bin" if Path(node_bin).is_dir() else os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    env = {
        "PATH": path,
        "HOME": str(home),
        "DSH_HOME": str(home),
        "DSH_PERMISSION_MODE": "workspace-write",
        "LOCAL_STUB_API_KEY": "local-test-key",
        "DEEPSEEK_API_KEY": "",
        "LANG": "C.UTF-8",
        "TERM": "dumb",
        "NO_COLOR": "1",
    }
    if extra:
        env.update(extra)
    return env


def find_dsh_bin() -> str | None:
    override = os.environ.get("AIHUB_DSH_BIN")
    if override:
        return override
    installed = Path("/opt/dsh/app/node_modules/.bin/dsh")
    if installed.is_file():
        return str(installed)
    return shutil.which("dsh")
