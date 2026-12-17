"""DSH leaf-harness adapter over the public ``dsh --profile headless --json`` CLI.

The adapter parses DSH's newline-delimited JSON projection and never imports a
DSH/Node module. Provider details stay in event payloads as JSON primitives.
"""
from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import threading
from pathlib import Path
from typing import Any, Mapping, Sequence

from .common import (
    ADAPTER_VERSION,
    BaseHarnessAdapter,
    HarnessConfigurationError,
    compute_implementation_digest,
    leaf_descriptor,
)

_SECRET_ENV_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD")
_SECRET_MIN_LENGTH = 6
_REDACTED = "[REDACTED]"


class DshHarnessAdapter(BaseHarnessAdapter):
    """Run one leaf task through DSH's public headless JSON event stream."""

    backend_name = "dsh"

    def __init__(
        self,
        workspace: str | Path,
        *,
        dsh_bin: str = "dsh",
        profile: str = "headless",
        dsh_home: str | Path | None = None,
        env: Mapping[str, str] | None = None,
        inherit_env: bool = True,
        launcher_args: Sequence[str] = (),
        permission_mode: str | None = None,
        approval_policy: str | None = "never",
        add_dirs: Sequence[str | Path] = (),
        extra_args: Sequence[str] = (),
        implementation_digest: str | None = None,
        result_timeout_s: float | None = None,
        cancel_grace_s: float = 2.0,
    ) -> None:
        self.workspace = Path(workspace).resolve()
        if not self.workspace.is_dir():
            raise HarnessConfigurationError(f"workspace does not exist or is not a directory: {self.workspace}")
        if not dsh_bin or not profile:
            raise HarnessConfigurationError("dsh_bin and profile must be non-empty")
        self.dsh_bin = str(dsh_bin)
        self.profile = profile
        self.dsh_home = Path(dsh_home).resolve() if dsh_home is not None else None
        self._base_env = dict(env) if env is not None else {}
        self.inherit_env = inherit_env
        self.launcher_args = tuple(launcher_args)
        self.permission_mode = permission_mode
        self.approval_policy = approval_policy
        self.add_dirs = tuple(str(Path(p).resolve()) for p in add_dirs)
        self.extra_args = tuple(extra_args)
        self.cancel_grace_s = cancel_grace_s
        self._explicit_digest = implementation_digest
        self._descriptor = None  # built lazily after version probe
        self._kill_timers: dict[str, threading.Timer] = {}
        self._timer_lock = threading.Lock()
        super().__init__(self._build_descriptor(), result_timeout_s=result_timeout_s)

    def _effective_env(self) -> dict[str, str]:
        effective = dict(os.environ) if self.inherit_env else {}
        effective.update(self._base_env)
        if self.dsh_home is not None:
            effective["DSH_HOME"] = str(self.dsh_home)
        return effective

    @staticmethod
    def _secret_env_values(env: Mapping[str, str]) -> tuple[str, ...]:
        """Return configured secret-like environment values that must never leak."""
        values: set[str] = set()
        for key, value in env.items():
            if not isinstance(key, str) or not isinstance(value, str):
                continue
            if len(value) < _SECRET_MIN_LENGTH or not value.strip():
                continue
            if any(marker in key.upper() for marker in _SECRET_ENV_MARKERS):
                values.add(value)
        # Longest first so overlapping secrets cannot leave a fragment behind.
        return tuple(sorted(values, key=len, reverse=True))

    @staticmethod
    def _redact_text(text: str, secrets: Sequence[str]) -> str:
        for secret in secrets:
            if secret and secret in text:
                text = text.replace(secret, _REDACTED)
        return text

    @classmethod
    def _redact_value(cls, value: Any, secrets: Sequence[str]) -> Any:
        if isinstance(value, str):
            return cls._redact_text(value, secrets)
        if isinstance(value, dict):
            return {key: cls._redact_value(item, secrets) for key, item in value.items()}
        if isinstance(value, list):
            return [cls._redact_value(item, secrets) for item in value]
        return value

    def _probe_version(self, env: Mapping[str, str]) -> str:
        try:
            proc = subprocess.run(
                [self.dsh_bin, *self.launcher_args, "--version"],
                cwd=str(self.workspace),
                env=dict(env),
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return "unavailable"
        output = (proc.stdout or proc.stderr or "").strip().splitlines()
        return output[0].strip() if output else "unavailable"

    def _build_descriptor(self):
        if self._explicit_digest is not None:
            digest = self._explicit_digest
            version = "explicit"
            notes = (
                f"AIHub leaf adapter for DSH headless CLI; profile={self.profile}; "
                f"adapter={ADAPTER_VERSION}; implementation_digest=explicit"
            )
        else:
            version = self._probe_version(self._effective_env())
            digest = compute_implementation_digest(
                ("aihub-adapters:dsh", ADAPTER_VERSION, self.profile, version)
            )
            notes = (
                f"AIHub leaf adapter for DSH headless CLI; dsh_version={version}; "
                f"profile={self.profile}; adapter={ADAPTER_VERSION}"
            )
        return leaf_descriptor(backend=self.backend_name, implementation_digest=digest, notes=notes)

    def _command(self) -> list[str]:
        cmd = [self.dsh_bin, *self.launcher_args, "--profile", self.profile, "--json"]
        if self.approval_policy is not None:
            cmd += ["--approval-policy", self.approval_policy]
        if self.permission_mode is not None:
            cmd += ["--permission-mode", self.permission_mode]
        for directory in self.add_dirs:
            cmd += ["--add-dir", directory]
        cmd += list(self.extra_args)
        cmd.append("-")
        return cmd

    def _launch(self, run) -> None:
        thread = threading.Thread(
            target=self._worker,
            args=(run,),
            name=f"aihub-dsh-{run.run_id[:16]}",
            daemon=True,
        )
        self._set_backend(run, "thread", thread)
        thread.start()

    def _worker(self, run) -> None:
        try:
            self._run_process(run)
        except Exception as exc:
            if self._cancel_requested(run):
                self._finish_cancelled(run, output={"backend": self.backend_name})
            else:
                # Worker-level failures bypass _run_process's own redaction, so
                # scrub configured secret values before exposing the exception.
                try:
                    secrets = self._secret_env_values(self._effective_env())
                except Exception:
                    secrets = ()
                error_text = self._redact_text(f"{type(exc).__name__}: {exc}", secrets)
                self._finish_failure(run, error_text, output={"backend": self.backend_name})

    def _run_process(self, run) -> None:
        prompt = self._extract_prompt(run.task)
        if self._cancel_requested(run):
            # Cancellation arrived before spawn: never start DSH; the cancelled
            # run resolves promptly without an external process.
            self._finish_cancelled(
                run,
                output={
                    "backend": self.backend_name,
                    "backend_run_id": self._get_backend(run, "session_id"),
                },
            )
            return
        env = self._effective_env()
        secrets = self._secret_env_values(env)
        cmd = self._command()
        proc: subprocess.Popen[str] | None = None
        stderr_lines: list[str] = []
        err_thread: threading.Thread | None = None
        out_thread: threading.Thread | None = None
        returncode: int | None = None
        error_text: str | None = None
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(self.workspace),
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                start_new_session=True,
            )
            self._set_backend(run, "proc", proc)
            if self._cancel_requested(run):
                self._terminate_process(run, proc)

            def drain_stderr() -> None:
                assert proc is not None and proc.stderr is not None
                try:
                    for line in proc.stderr:
                        if len(stderr_lines) < 400:
                            stderr_lines.append(line.rstrip("\n"))
                except Exception:
                    pass

            err_thread = threading.Thread(target=drain_stderr, name=f"aihub-dsh-err-{run.run_id[:16]}", daemon=True)
            err_thread.start()
            try:
                assert proc.stdin is not None
                proc.stdin.write(prompt)
                proc.stdin.close()
            except (BrokenPipeError, OSError):
                pass

            stdout_queue: queue.Queue[str | None] = queue.Queue()

            def drain_stdout() -> None:
                assert proc is not None and proc.stdout is not None
                try:
                    for raw_line in proc.stdout:
                        stdout_queue.put(raw_line)
                except Exception:
                    pass
                finally:
                    stdout_queue.put(None)

            out_thread = threading.Thread(
                target=drain_stdout, name=f"aihub-dsh-out-{run.run_id[:16]}", daemon=True
            )
            out_thread.start()
            cancel_signalled = False
            while True:
                if not cancel_signalled and self._cancel_requested(run):
                    self._terminate_process(run, proc)
                    cancel_signalled = True
                try:
                    raw_line = stdout_queue.get(timeout=0.1)
                except queue.Empty:
                    if proc.poll() is None:
                        continue
                    # The leader exited. Give buffered output a brief window to
                    # drain, but never hang on a pipe held open by a descendant.
                    try:
                        raw_line = stdout_queue.get(timeout=0.5)
                    except queue.Empty:
                        break
                if raw_line is None:
                    break
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    self._set_backend(run, "parse_error", self._redact_text(line, secrets)[:500])
                    continue
                if isinstance(message, dict):
                    self._handle_dsh_message(run, self._redact_value(message, secrets))
                else:
                    self._set_backend(run, "parse_error", self._redact_text(line, secrets)[:500])
            returncode = proc.wait()
        except FileNotFoundError as exc:
            if proc is None:
                error_text = f"DSH executable not found: {self.dsh_bin} ({exc})"
            else:
                error_text = f"FileNotFoundError: {exc}"
        except Exception as exc:
            error_text = f"{type(exc).__name__}: {exc}"
        finally:
            if proc is not None:
                self._cleanup_process(run, proc)
            if out_thread is not None:
                out_thread.join(timeout=5)
            if err_thread is not None:
                err_thread.join(timeout=5)
            if proc is not None:
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception:
                            pass
        if error_text is not None:
            if self._cancel_requested(run):
                self._finish_cancelled(run, output={"backend": self.backend_name})
            else:
                self._finish_failure(
                    run, self._redact_text(error_text, secrets), output={"backend": self.backend_name}
                )
            return
        assert proc is not None and returncode is not None
        stderr_text = self._redact_text("\n".join(stderr_lines).strip(), secrets)
        self._finalize(run, returncode, stderr_text)

    def _handle_dsh_message(self, run, message: Mapping[str, Any]) -> None:
        event_type = message.get("type")
        if event_type == "session":
            session_id = message.get("sessionId")
            if isinstance(session_id, str):
                self._set_backend(run, "session_id", session_id)
            self._append_event(
                run,
                "progress",
                {
                    "backend": self.backend_name,
                    "phase": "session",
                    "session_id": session_id if isinstance(session_id, str) else None,
                    "cwd": message.get("cwd") if isinstance(message.get("cwd"), str) else None,
                },
            )
            return
        if event_type == "final":
            self._set_backend(run, "final", dict(message))
            return
        if event_type == "error":
            error_text = message.get("message")
            if isinstance(error_text, str):
                self._set_backend(run, "stream_error", error_text)
        payload: dict[str, Any] = {"backend": self.backend_name, "dsh_event": event_type}
        if event_type == "text":
            payload["stream"] = "text"
            payload["text"] = message.get("text", "")
        elif event_type == "thinking":
            payload["stream"] = "thinking"
            payload["text"] = message.get("text", "")
        elif event_type == "status":
            payload["phase"] = message.get("phase")
            for key in ("turn", "step", "reason", "usage"):
                if key in message:
                    payload[key] = message[key]
        elif event_type == "tool_call":
            payload["tool"] = message.get("tool")
            payload["call_id"] = message.get("callId")
            payload["input"] = message.get("input")
        elif event_type == "tool_result":
            payload["call_id"] = message.get("callId")
            payload["status"] = message.get("status")
            payload["result"] = message.get("result")
            if "error" in message:
                payload["error"] = message["error"]
        elif event_type == "error":
            payload["message"] = message.get("message")
        else:
            payload["raw"] = message
        self._append_event(run, "progress", payload)

    def _finalize(self, run, returncode: int, stderr_text: str) -> None:
        final = self._get_backend(run, "final")
        session_id = self._get_backend(run, "session_id")
        reason = final.get("reason") if isinstance(final, dict) else None
        reason_kind = reason.get("kind") if isinstance(reason, dict) else None
        output: dict[str, Any] = {
            "backend": self.backend_name,
            "backend_run_id": session_id,
            "reason": reason,
        }
        if isinstance(final, dict) and isinstance(final.get("text"), str):
            output["text"] = final["text"]
        # Natural completion wins over a cancel that arrived only as the turn
        # was already finishing: the backend produced its completed result.
        if returncode == 0 and isinstance(final, dict) and reason_kind == "completed":
            output["text"] = final.get("text", "") if isinstance(final.get("text"), str) else ""
            self._finish_success(run, output=output)
            return
        if self._cancel_requested(run):
            # Cancellation actually won: no completed exit/final outcome exists.
            self._finish_cancelled(
                run,
                output={"backend": self.backend_name, "backend_run_id": session_id},
            )
            return
        error = ""
        if isinstance(reason, dict) and isinstance(reason.get("error"), dict):
            message = reason["error"].get("message")
            if isinstance(message, str) and message.strip():
                error = message.strip()
        stream_error = self._get_backend(run, "stream_error")
        if not error and isinstance(stream_error, str) and stream_error.strip():
            error = stream_error.strip()
        if not error and stderr_text:
            error = stderr_text[-4000:]
        if not error and isinstance(final, dict) and reason_kind:
            error = f"DSH turn ended with reason {reason_kind!r}"
        if not error:
            error = f"DSH exited with code {returncode} without a completed final event"
        self._finish_failure(run, error, output=output)

    @staticmethod
    def _signal_process_group(proc: subprocess.Popen[str], sig: int) -> None:
        """Signal the child's dedicated process group without touching other jobs."""
        try:
            os.killpg(proc.pid, sig)
            return
        except (ProcessLookupError, PermissionError):
            pass
        if proc.poll() is None:
            try:
                os.kill(proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                pass

    def _terminate_process(self, run, proc: subprocess.Popen[str]) -> None:
        self._signal_process_group(proc, signal.SIGTERM)
        with self._timer_lock:
            existing = self._kill_timers.get(run.run_id)
            if existing is not None and existing.is_alive():
                return
            timer = threading.Timer(
                self.cancel_grace_s, self._kill_process, args=(run.run_id, proc)
            )
            timer.daemon = True
            self._kill_timers[run.run_id] = timer
            timer.start()

    def _kill_process(self, run_id: str, proc: subprocess.Popen[str]) -> None:
        with self._timer_lock:
            self._kill_timers.pop(run_id, None)
        if proc.poll() is not None:
            return
        self._signal_process_group(proc, signal.SIGKILL)

    def _cancel_kill_timer(self, run) -> None:
        with self._timer_lock:
            timer = self._kill_timers.pop(run.run_id, None)
        if timer is not None:
            timer.cancel()

    def _cleanup_process(self, run, proc: subprocess.Popen[str]) -> None:
        """Ensure the child and its process group are gone and reaped before the result."""
        self._cancel_kill_timer(run)
        if proc.poll() is None:
            self._signal_process_group(proc, signal.SIGTERM)
            try:
                proc.wait(timeout=max(0.0, float(self.cancel_grace_s)))
            except subprocess.TimeoutExpired:
                pass
        # The leader is now gone (already reaped, exited during grace, or was
        # just SIGKILLed), but descendants may still be alive in its dedicated
        # process group. SIGKILL the group unconditionally; a vanished group
        # raises ProcessLookupError, which _signal_process_group ignores.
        self._signal_process_group(proc, signal.SIGKILL)
        if proc.poll() is None:
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass

    def _request_cancel(self, run) -> None:
        proc = self._get_backend(run, "proc")
        if isinstance(proc, subprocess.Popen):
            self._terminate_process(run, proc)
