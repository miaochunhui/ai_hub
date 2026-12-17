"""Real DSH failure-path tests using only local stubs and no real credentials.

These tests exercise the installed DSH binary against closed local endpoints and
invalid profiles. They assert that failures terminate cleanly as ``failed`` and
never fabricate a successful result.
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sys
import tempfile
import threading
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

DSH_BIN = support.find_dsh_bin()


def make_task(task_id="task-dsh-real-failure", prompt="Reply with OK and finish."):
    return TaskEnvelope(
        task_id=task_id,
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": prompt},
        idempotency_key=f"idem-{task_id}",
    )


class _ClosedLocalStub:
    """Allocate a local model-stub port, stop the stub, and keep the port closed.

    The stub is a real local ``StubModelServer`` while its port is chosen. Once
    the stub is stopped, a bound-but-not-listening socket reserves the port, so
    DSH can only get connection refused and can never reach a real provider.
    """

    def __enter__(self):
        with support.StubModelServer() as stub:
            port = stub.port
        holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            holder.bind(("127.0.0.1", port))
        except OSError:
            holder.close()
            raise
        self._holder = holder
        self.port = port
        return self

    def __exit__(self, *args: object) -> None:
        self._holder.close()


def _marked_processes(home: pathlib.Path) -> list[int]:
    """Return PIDs whose environment carries this isolated DSH_HOME."""
    needle = f"DSH_HOME={pathlib.Path(home).resolve()}".encode("utf-8")
    pids: list[int] = []
    try:
        entries = os.listdir("/proc")
    except OSError:
        return pids
    for entry in entries:
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid == os.getpid():
            continue
        try:
            raw = pathlib.Path(f"/proc/{pid}/environ").read_bytes()
        except OSError:
            continue
        if needle in raw.split(b"\0"):
            pids.append(pid)
    return pids


def _process_stat(pid: int):
    """Return (state, ppid, pgrp) from /proc, or None when the process is gone."""
    try:
        raw = pathlib.Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    try:
        fields = raw.rsplit(")", 1)[1].split()
        return fields[0], int(fields[1]), int(fields[2])
    except (IndexError, ValueError):
        return None


def _process_alive(pid: int) -> bool:
    info = _process_stat(pid)
    return info is not None and info[0] not in ("Z", "X", "x")


def _processes_in_group(pgrp: int) -> list[int]:
    members: list[int] = []
    try:
        entries = os.listdir("/proc")
    except OSError:
        return members
    for entry in entries:
        if not entry.isdigit():
            continue
        pid = int(entry)
        info = _process_stat(pid)
        if info is not None and info[2] == pgrp and info[0] not in ("Z", "X", "x"):
            members.append(pid)
    return members


class _ProcessSampler:
    """Sample live DSH processes for this isolated home while a run executes."""

    def __init__(self, home: pathlib.Path, interval: float = 0.02) -> None:
        self._home = pathlib.Path(home).resolve()
        self._interval = interval
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._observed: dict[int, tuple[str, int, int]] = {}
        self._thread: threading.Thread | None = None

    def __enter__(self):
        self._thread = threading.Thread(target=self._loop, name="aihub-test-proc-sampler", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self.stop()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)

    def _loop(self) -> None:
        while not self._stop.is_set():
            for pid in _marked_processes(self._home):
                info = _process_stat(pid)
                if info is not None and info[0] not in ("Z", "X", "x"):
                    with self._lock:
                        self._observed[pid] = info
            self._stop.wait(self._interval)

    @property
    def observed(self) -> dict[int, tuple[str, int, int]]:
        with self._lock:
            return dict(self._observed)


@unittest.skipUnless(DSH_BIN, "DSH binary not available on this host")
class DshRealFailureTests(unittest.TestCase):
    def _adapter(self, home, workspace, *, profile="headless", result_timeout_s=60.0):
        home = pathlib.Path(home).resolve()
        return DshHarnessAdapter(
            workspace,
            dsh_bin=DSH_BIN,
            profile=profile,
            dsh_home=home,
            env=support.clean_dsh_env(home),
            inherit_env=False,
            approval_policy="never",
            result_timeout_s=result_timeout_s,
        )

    def _assert_no_lingering_marked_processes(self, home: pathlib.Path) -> None:
        self.assertTrue(
            support.wait_until(lambda: not _marked_processes(home), timeout=5),
            f"DSH child process lingered for {home}: {_marked_processes(home)}",
        )

    def test_unreachable_local_model_stub_fails_without_fabricated_success(self):
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-unreachable-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            with _ClosedLocalStub() as endpoint:
                home = support.make_dsh_home(base / "home", endpoint.port).resolve()
                adapter = self._adapter(home, workspace)
                run_id = adapter.start(make_task(task_id="task-dsh-unreachable"))
                result = adapter.result(run_id)
                events = adapter.events(run_id)
                self.assertEqual(result.status, "failed", result.error)
                self.assertTrue(
                    result.error and result.error.strip(),
                    "a failed result must carry a non-empty error",
                )
                self.assertEqual(result.output.get("backend"), "dsh")
                self.assertFalse(result.output.get("text"), "failure must not fabricate output text")
                reason = result.output.get("reason")
                reason_kind = reason.get("kind") if isinstance(reason, dict) else None
                self.assertNotEqual(reason_kind, "completed")
                self.assertEqual(events[0].kind, "started")
                self.assertEqual(events[-1].kind, "failed")
                self.assertEqual(events[-1].payload.get("status"), "failed")
                self.assertTrue(events[-1].payload.get("error"))
                self.assertNotIn("completed", [event.kind for event in events])
                self.assertEqual([event.seq for event in events], list(range(len(events))))
                for event in events:
                    json.dumps(dict(event.payload))
                json.dumps(dict(result.output))
                self._assert_no_lingering_marked_processes(home)

    def test_unknown_profile_fails_cleanly_with_failed_terminus(self):
        profile = "aihub-missing-profile-3f9c"
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-unknown-profile-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            with _ClosedLocalStub() as endpoint:
                home = support.make_dsh_home(base / "home", endpoint.port).resolve()
                adapter = self._adapter(home, workspace, profile=profile)
                run_id = adapter.start(make_task(task_id="task-dsh-unknown-profile"))
                result = adapter.result(run_id)
                events = adapter.events(run_id)
                self.assertEqual(result.status, "failed", result.error)
                self.assertTrue(result.error and result.error.strip())
                self.assertIn(profile, result.error)
                self.assertIn("does not exist", result.error)
                self.assertEqual(result.output.get("backend"), "dsh")
                self.assertFalse(result.output.get("text"))
                reason = result.output.get("reason")
                reason_kind = reason.get("kind") if isinstance(reason, dict) else None
                self.assertNotEqual(reason_kind, "completed")
                self.assertEqual([event.kind for event in events], ["started", "failed"])
                self.assertEqual(events[-1].payload.get("status"), "failed")
                self.assertTrue(events[-1].payload.get("error"))
                self._assert_no_lingering_marked_processes(home)

    def test_invalid_profile_name_fails_cleanly_with_failed_terminus(self):
        profile = "../escape"
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-invalid-profile-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            with _ClosedLocalStub() as endpoint:
                home = support.make_dsh_home(base / "home", endpoint.port).resolve()
                adapter = self._adapter(home, workspace, profile=profile)
                run_id = adapter.start(make_task(task_id="task-dsh-invalid-profile"))
                result = adapter.result(run_id)
                events = adapter.events(run_id)
                self.assertEqual(result.status, "failed", result.error)
                self.assertTrue(result.error and result.error.strip())
                self.assertIn("invalid profile name", result.error.lower())
                self.assertEqual(result.output.get("backend"), "dsh")
                self.assertFalse(result.output.get("text"))
                reason = result.output.get("reason")
                reason_kind = reason.get("kind") if isinstance(reason, dict) else None
                self.assertNotEqual(reason_kind, "completed")
                self.assertEqual([event.kind for event in events], ["started", "failed"])
                self.assertEqual(events[-1].payload.get("status"), "failed")
                self.assertTrue(events[-1].payload.get("error"))
                self._assert_no_lingering_marked_processes(home)

    def test_no_lingering_dsh_process_after_failure(self):
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-lingering-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            with _ClosedLocalStub() as endpoint:
                home = support.make_dsh_home(base / "home", endpoint.port).resolve()
                adapter = self._adapter(home, workspace)
                with _ProcessSampler(home) as sampler:
                    run_id = adapter.start(make_task(task_id="task-dsh-lingering"))
                    result = adapter.result(run_id)
                self.assertEqual(result.status, "failed", result.error)
                self.assertTrue(result.error and result.error.strip())
                self.assertEqual(adapter.events(run_id)[-1].kind, "failed")
                observed = sampler.observed
                self.assertTrue(observed, "no live DSH process was observed during the run")
                for pid, (state, _ppid, pgrp) in observed.items():
                    self.assertTrue(
                        support.wait_until(lambda pid=pid: not _process_alive(pid), timeout=5),
                        f"DSH process {pid} (state={state}, pgrp={pgrp}) still alive after terminal result",
                    )
                for group in {info[2] for info in observed.values()}:
                    self.assertTrue(
                        support.wait_until(lambda group=group: not _processes_in_group(group), timeout=5),
                        f"DSH process group {group} still has live members: {_processes_in_group(group)}",
                    )
                self._assert_no_lingering_marked_processes(home)


if __name__ == "__main__":
    unittest.main()
