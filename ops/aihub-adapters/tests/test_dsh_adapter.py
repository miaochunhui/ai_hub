import json
import os
import pathlib
import stat
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT.parent / "aihub-harness-contract"
TESTS = pathlib.Path(__file__).resolve().parent
for entry in (str(ROOT), str(CONTRACT_ROOT), str(TESTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from harness_contract import HARNESS_CONTRACT_VERSION, TaskEnvelope  # noqa: E402
from aihub_adapters import DshHarnessAdapter  # noqa: E402
import support  # noqa: E402


def make_task(task_id="task-dsh", prompt="Say hello and finish.", **overrides):
    values = dict(
        task_id=task_id,
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": prompt},
        idempotency_key=f"idem-{task_id}",
    )
    values.update(overrides)
    return TaskEnvelope(**values)


class DshFakeAdapterTests(unittest.TestCase):
    def _adapter(self, tmp, scenario="success", text="DSH_FAKE_OK", extra_env=None, result_timeout_s=10.0):
        base = pathlib.Path(tmp)
        fake = support.make_fake_dsh(base)
        workspace = base / "work"
        workspace.mkdir(exist_ok=True)
        env = {"FAKE_DSH_SCENARIO": scenario, "FAKE_DSH_TEXT": text}
        if extra_env:
            env.update(extra_env)
        return DshHarnessAdapter(
            workspace,
            dsh_bin=str(fake),
            env=support.fake_dsh_env(env),
            inherit_env=False,
            implementation_digest="sha256:fake-dsh",
            result_timeout_s=result_timeout_s,
            cancel_grace_s=0.5,
        )

    def test_success_idempotent_text_events_and_terminal_immutability(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            invocations = base / "invocations.txt"
            prompt_file = base / "prompt.txt"
            adapter = self._adapter(
                tmp,
                text="DSH_FAKE_OK_42",
                extra_env={
                    "FAKE_DSH_INVOCATIONS": str(invocations),
                    "FAKE_DSH_PROMPT_FILE": str(prompt_file),
                },
            )
            task = make_task(prompt="Prompt via stdin.")
            first = adapter.start(task)
            second = adapter.start(task)
            self.assertEqual(first, second)
            result = adapter.result(first)
            self.assertEqual(result.status, "succeeded")
            self.assertEqual(result.output["text"], "DSH_FAKE_OK_42")
            self.assertEqual(result.output["backend"], "dsh")
            self.assertEqual(result.output["backend_run_id"], "session-fake-1")
            events = adapter.events(first)
            self.assertEqual(events[0].kind, "started")
            self.assertEqual(events[-1].kind, "completed")
            self.assertEqual([event.seq for event in events], list(range(len(events))))
            self.assertEqual(events, adapter.events(first))
            self.assertEqual(invocations.read_text(encoding="utf-8").splitlines(), ["run"])
            self.assertEqual(prompt_file.read_text(encoding="utf-8"), "Prompt via stdin.")
            snapshot_events = tuple(events)
            snapshot_result = result
            adapter.cancel(first)
            self.assertEqual(adapter.result(first), snapshot_result)
            self.assertEqual(adapter.events(first), snapshot_events)
            for event in events:
                json.dumps(dict(event.payload))

    def test_failure_does_not_fabricate_success(self):
        with support.temp_workspace() as tmp:
            adapter = self._adapter(tmp, scenario="fail")
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("fake failure", result.error or "")
            events = adapter.events(run_id)
            self.assertEqual(events[-1].kind, "failed")
            self.assertEqual([event.seq for event in events], list(range(len(events))))

    def test_missing_executable_reports_failed_result(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=str(pathlib.Path(tmp) / "does-not-exist"),
                env=support.fake_dsh_env(),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
            )
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertTrue(result.error)
            self.assertIn("not found", (result.error or "").lower())
            self.assertEqual(adapter.events(run_id)[-1].kind, "failed")

    def test_cancel_running_process_marks_cancelled_and_kills_pid(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            pidfile = base / "pid.txt"
            adapter = self._adapter(
                tmp,
                scenario="hang",
                extra_env={"FAKE_DSH_PIDFILE": str(pidfile)},
                result_timeout_s=10.0,
            )
            run_id = adapter.start(make_task())
            self.assertTrue(support.wait_until(lambda: pidfile.exists() and pidfile.read_text().strip(), timeout=10))
            pid = int(pidfile.read_text().strip())
            adapter.cancel(run_id)
            result = adapter.result(run_id)
            self.assertEqual(result.status, "cancelled")
            self.assertIsNone(result.error)
            events = adapter.events(run_id)
            self.assertEqual(events[-1].kind, "cancelled")
            self.assertEqual([event.seq for event in events], list(range(len(events))))

            def gone():
                try:
                    os.kill(pid, 0)
                    return False
                except ProcessLookupError:
                    return True

            self.assertTrue(support.wait_until(gone, timeout=5), f"process {pid} still alive")

    def _write_script(self, base, name, body):
        script = pathlib.Path(base) / name
        script.write_text("\n".join([f"#!{sys.executable}", *body]) + "\n", encoding="utf-8")
        script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return script

    def test_cancel_kills_descendant_process_group(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            leader_pid = base / "leader.pid"
            child_pid = base / "child.pid"
            script = self._write_script(
                base,
                "group_dsh.py",
                [
                    "import json, os, subprocess, sys, time",
                    "if '--version' in sys.argv:",
                    "    print('0.0-group')",
                    "    sys.exit(0)",
                    "sys.stdin.read()",
                    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])",
                    "open(os.environ['CHILD_PIDFILE'], 'w', encoding='utf-8').write(str(child.pid))",
                    "open(os.environ['LEADER_PIDFILE'], 'w', encoding='utf-8').write(str(os.getpid()))",
                    "print(json.dumps({'type': 'session', 'sessionId': 'session-group'}), flush=True)",
                    "while True: time.sleep(0.2)",
                ],
            )
            adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=str(script),
                env=support.fake_dsh_env(
                    {"CHILD_PIDFILE": str(child_pid), "LEADER_PIDFILE": str(leader_pid)}
                ),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task())
            self.assertTrue(
                support.wait_until(
                    lambda: leader_pid.exists()
                    and child_pid.exists()
                    and leader_pid.read_text().strip()
                    and child_pid.read_text().strip(),
                    timeout=10,
                )
            )
            pids = [int(leader_pid.read_text().strip()), int(child_pid.read_text().strip())]
            adapter.cancel(run_id)
            self.assertEqual(adapter.result(run_id).status, "cancelled")

            def gone():
                for pid in pids:
                    try:
                        os.kill(pid, 0)
                        return False
                    except ProcessLookupError:
                        continue
                return True

            self.assertTrue(support.wait_until(gone, timeout=5), f"processes {pids} still alive")

    def test_descendant_holding_pipes_does_not_block_completion(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            child_pid = base / "child.pid"
            script = self._write_script(
                base,
                "orphan_dsh.py",
                [
                    "import json, os, subprocess, sys",
                    "if '--version' in sys.argv:",
                    "    print('0.0-orphan')",
                    "    sys.exit(0)",
                    "sys.stdin.read()",
                    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])",
                    "open(os.environ['CHILD_PIDFILE'], 'w', encoding='utf-8').write(str(child.pid))",
                    "print(json.dumps({'type': 'session', 'sessionId': 'session-orphan'}), flush=True)",
                    "print(json.dumps({'type': 'final', 'sessionId': 'session-orphan', 'reason': {'kind': 'completed'}, 'text': 'ORPHAN_OK'}), flush=True)",
                    "sys.exit(0)",
                ],
            )
            adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=str(script),
                env=support.fake_dsh_env({"CHILD_PIDFILE": str(child_pid)}),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertEqual(result.output.get("text"), "ORPHAN_OK")
            self.assertEqual(result.output.get("backend_run_id"), "session-orphan")
            pid = int(child_pid.read_text().strip())

            def gone():
                try:
                    os.kill(pid, 0)
                    return False
                except ProcessLookupError:
                    return True

            self.assertTrue(support.wait_until(gone, timeout=5), f"child {pid} still alive")

    def test_cleanup_kills_surviving_descendant_after_leader_exits_in_grace(self):
        class EventFailureAdapter(DshHarnessAdapter):
            def _handle_dsh_message(self, run, message):
                # Force the worker into its cleanup path while the leader is
                # still running, exercising the alive branch of _cleanup_process.
                raise RuntimeError("synthetic event handling failure")

        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            leader_pidfile = base / "leader.pid"
            child_ready = base / "child_ready.txt"
            script = self._write_script(
                base,
                "grace_dsh.py",
                [
                    "import json, os, subprocess, sys, time",
                    "if '--version' in sys.argv:",
                    "    print('0.0-grace')",
                    "    sys.exit(0)",
                    "sys.stdin.read()",
                    "child_code = (\"import os, signal, time; \"",
                    "              \"signal.signal(signal.SIGTERM, signal.SIG_IGN); \"",
                    "              \"open(os.environ['CHILD_READY'], 'w', encoding='utf-8').write(str(os.getpid())); \"",
                    "              \"time.sleep(60)\")",
                    "subprocess.Popen([sys.executable, '-c', child_code])",
                    "ready = os.environ['CHILD_READY']",
                    "while not (os.path.exists(ready) and os.path.getsize(ready) > 0):",
                    "    time.sleep(0.02)",
                    "open(os.environ['LEADER_PIDFILE'], 'w', encoding='utf-8').write(str(os.getpid()))",
                    "print(json.dumps({'type': 'session', 'sessionId': 'session-grace'}), flush=True)",
                    "while True: time.sleep(0.2)",
                ],
            )
            adapter = EventFailureAdapter(
                workspace,
                dsh_bin=str(script),
                env=support.fake_dsh_env(
                    {"CHILD_READY": str(child_ready), "LEADER_PIDFILE": str(leader_pidfile)}
                ),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task())
            self.assertTrue(
                support.wait_until(
                    lambda: leader_pidfile.exists()
                    and child_ready.exists()
                    and leader_pidfile.read_text().strip()
                    and child_ready.read_text().strip(),
                    timeout=10,
                )
            )
            pids = [int(leader_pidfile.read_text().strip()), int(child_ready.read_text().strip())]
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("synthetic event handling failure", result.error or "")

            def gone():
                for pid in pids:
                    try:
                        os.kill(pid, 0)
                        return False
                    except ProcessLookupError:
                        continue
                return True

            self.assertTrue(support.wait_until(gone, timeout=5), f"processes {pids} still alive")

    def test_completed_result_wins_over_cancel_requested_before_finalization(self):
        class CancelOnFinalizeAdapter(DshHarnessAdapter):
            def _request_cancel(self, run):
                return None

            def _finalize(self, run, returncode, stderr_text):
                # Simulate a cancel that raced in after the process already
                # produced a completed final event and exited cleanly.
                self.cancel(run.run_id)
                return super()._finalize(run, returncode, stderr_text)

        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            adapter = CancelOnFinalizeAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env({"FAKE_DSH_SCENARIO": "success", "FAKE_DSH_TEXT": "RACE_OK"}),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertEqual(result.output["text"], "RACE_OK")
            self.assertEqual(adapter.events(run_id)[-1].kind, "completed")

    def test_cancel_before_spawn_skips_dsh_process(self):
        class DeferredLaunchAdapter(DshHarnessAdapter):
            def _launch(self, run):
                # Hold the worker back so cancellation is guaranteed to be
                # requested before the process-spawn check runs.
                self.deferred_run = run

        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            invocations = base / "invocations.txt"
            adapter = DeferredLaunchAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env(
                    {
                        "FAKE_DSH_SCENARIO": "hang",
                        "FAKE_DSH_INVOCATIONS": str(invocations),
                    }
                ),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=5.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task())
            self.assertFalse(invocations.exists())
            adapter.cancel(run_id)
            DshHarnessAdapter._launch(adapter, adapter.deferred_run)
            result = adapter.result(run_id)
            self.assertEqual(result.status, "cancelled")
            self.assertIsNone(result.error)
            events = adapter.events(run_id)
            self.assertEqual(events[-1].kind, "cancelled")
            self.assertEqual([event.seq for event in events], list(range(len(events))))
            self.assertFalse(invocations.exists(), "DSH was spawned despite a pre-spawn cancel")

    def _make_leak_script(self, base):
        return self._write_script(
            base,
            "leak_dsh.py",
            [
                "import json, os, sys",
                "if '--version' in sys.argv:",
                "    print('0.0-leak')",
                "    sys.exit(0)",
                "sys.stdin.read()",
                "mode = os.environ.get('LEAK_MODE', 'output')",
                "api_key = os.environ.get('OPENAI_API_KEY', '')",
                "token = os.environ.get('GITHUB_TOKEN', '')",
                "password = os.environ.get('DB_PASSWORD', '')",
                "note = os.environ.get('BENIGN_NOTE', '')",
                "def emit(obj):",
                "    print(json.dumps(obj), flush=True)",
                "emit({'type': 'session', 'sessionId': 'session-leak'})",
                "if mode == 'output':",
                "    emit({'type': 'text', 'text': 'note=' + note + ' key=' + api_key})",
                "    emit({'type': 'final', 'sessionId': 'session-leak', 'reason': {'kind': 'completed'}, 'text': 'note=' + note + ' token=' + token + ' password=' + password})",
                "    sys.exit(0)",
                "if mode == 'stream':",
                "    emit({'type': 'error', 'message': 'stream key=' + api_key})",
                "    emit({'type': 'final', 'sessionId': 'session-leak', 'reason': {'kind': 'error'}, 'text': 'partial ' + password})",
                "    print('stderr token=' + token, file=sys.stderr, flush=True)",
                "    sys.exit(1)",
                "emit({'type': 'final', 'sessionId': 'session-leak', 'reason': {'kind': 'error'}, 'text': ''})",
                "print('stderr key=' + api_key + ' password=' + password, file=sys.stderr, flush=True)",
                "sys.exit(1)",
            ],
        )

    def _leak_adapter(self, base, mode):
        workspace = base / "work"
        workspace.mkdir(exist_ok=True)
        return DshHarnessAdapter(
            workspace,
            dsh_bin=str(self._make_leak_script(base)),
            env=support.fake_dsh_env(
                {
                    "OPENAI_API_KEY": "sk-secret-value-123456",
                    "GITHUB_TOKEN": "ghp-secret-token-654321",
                    "DB_PASSWORD": "password-secret-abcdef",
                    "BENIGN_NOTE": "public-note-ok",
                    "LEAK_MODE": mode,
                }
            ),
            inherit_env=False,
            implementation_digest="sha256:fake-dsh",
            result_timeout_s=10.0,
            cancel_grace_s=0.5,
        )

    def test_worker_fallback_exception_redacts_secret_env_values(self):
        class ExplodingAdapter(DshHarnessAdapter):
            def _run_process(self, run):
                secret = self._effective_env()["OPENAI_API_KEY"]
                raise RuntimeError(f"worker fallback leaked key={secret}")

        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            secret = "sk-worker-fallback-secret-123"
            adapter = ExplodingAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env({"OPENAI_API_KEY": secret}),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            run_id = adapter.start(make_task(task_id="task-worker-fallback"))
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("RuntimeError", result.error or "")
            self.assertIn("[REDACTED]", result.error or "")
            visible = (
                (result.error or "")
                + json.dumps(dict(result.output))
                + json.dumps([dict(event.payload) for event in adapter.events(run_id)])
            )
            self.assertNotIn(secret, visible)

    def test_secret_env_values_are_redacted_from_success_text_and_events(self):
        secrets = ("sk-secret-value-123456", "ghp-secret-token-654321", "password-secret-abcdef")
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            adapter = self._leak_adapter(base, "output")
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertIn("public-note-ok", result.output["text"])
            self.assertIn("[REDACTED]", result.output["text"])
            events = adapter.events(run_id)
            visible = json.dumps(dict(result.output)) + json.dumps(
                [dict(event.payload) for event in events]
            )
            for secret in secrets:
                self.assertNotIn(secret, visible)
            self.assertIn("[REDACTED]", visible)

    def test_secret_env_values_are_redacted_from_stream_errors_and_stderr(self):
        secrets = ("sk-secret-value-123456", "ghp-secret-token-654321", "password-secret-abcdef")
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            for mode in ("stream", "stderr"):
                adapter = self._leak_adapter(base, mode)
                run_id = adapter.start(make_task(task_id=f"task-leak-{mode}"))
                result = adapter.result(run_id)
                self.assertEqual(result.status, "failed")
                self.assertIn("[REDACTED]", result.error or "")
                events = adapter.events(run_id)
                visible = (
                    (result.error or "")
                    + json.dumps(dict(result.output))
                    + json.dumps([dict(event.payload) for event in events])
                )
                for secret in secrets:
                    self.assertNotIn(secret, visible)


if __name__ == "__main__":
    unittest.main()
