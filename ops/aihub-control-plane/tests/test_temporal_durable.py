"""Offline Temporal durable workflow integration tests.

These tests exercise raw Temporal Python SDK durability semantics against the
local ``temporal server start-dev`` binary (SQLite; no Docker, Postgres, network,
or real credentials), not the AIHub ExecutionEngine adapter (see
``test_engine_temporal_real.py`` for the engine-level e2e). The unittest
discovery process (system Python 3.14, no ``temporalio``) spawns the prebuilt
Temporal Python 3.12 venv as a child process per scenario; each child gets a
fresh temp workdir, its own SQLite db and free loopback ports, starts the dev
server itself, and must stop it cleanly before exiting. The parent verifies the
reported server/worker pids are dead, the gRPC port is closed, and no process
command line still references the scenario workdir.

Observed coverage:
* durable timer + activity workflow completes; query reports running while the
  timer is pending and completed afterwards; history has one timer and one
  activity execution in order.
* idempotent start: ``USE_EXISTING`` attaches to the running execution and
  returns the same run id, ``FAIL`` rejects a running duplicate, and after
  completion ``REJECT_DUPLICATE`` rejects reuse; exactly one execution and one
  activity side effect occur.
* server stop/restart on the same SQLite db: completed workflow history, result
  and completion are preserved; describe/result/history work without a worker,
  query works after a fresh worker replays the workflow; duplicate start is
  still rejected after restart and a new workflow runs on the new worker.
* worker stop/start while a durable timer is pending: the timer elapses with no
  worker polling, a new worker resumes and completes the workflow with exactly
  one timer/activity in history and exactly one activity side effect.
* approval signal: waiting state, invalid signal ignored (key/fingerprint
  check), approve completes, conflicting signal does not flip the first
  decision, reject fails the workflow with ``approval_rejected`` and no
  activity side effect; signals sent while no worker is polling are persisted
  server-side and processed when a worker restarts.
* activity retry across a real worker crash: a worker subprocess is SIGKILLed
  while retry backoff is pending (retry scheduling observed via the server's
  pending-activity attempt number); a new worker process retries attempt 2 and
  completes. Markers show attempts [1, 2] on distinct worker pids; workflow
  history records a single scheduled/started/completed activity because Temporal
  does not write per-attempt retry events into workflow history.
* in-flight activity crash recovery: a worker subprocess is SIGKILLed while the
  activity is heartbeating; heartbeat timeout triggers retry on a new worker
  process. Markers show attempt 1 on the killed worker and attempt 2 on the new
  worker; history records one scheduled/started/completed activity (no
  ACTIVITY_TASK_TIMED_OUT event is written into workflow history).
* dev server stop/start clean teardown: distinct server pids, db file created,
  port closed after each stop, no lingering processes.

Honest limits (not simulated or faked):
* Only the local ``temporal server start-dev`` single binary + SQLite backend is
  exercised; ``start-dev`` is explicitly not for production. No Postgres,
  HA/failover, multi-node, namespace/auth/TLS, throughput or performance tests.
* "Server restart" is a graceful SIGTERM stop followed by start on the same db;
  there is no server SIGKILL/crash-consistency test and no backup/restore test.
* "Worker crash" is SIGKILL of a separate Python worker subprocess while the
  Temporal server stays up. Worker graceful shutdown is exercised in-process.
* Temporal queries require a worker poller: the completed-workflow query check
  restarts a worker before querying, and query-without-worker is not asserted
  as a durability property (it would time out by design). describe/result/
  history on closed executions are tested without a worker.
* Temporal workflow history does not include individual failed/timed-out
  activity retry attempts; retry/crash behavior is verified through activity
  attempt markers (attempt number + worker pid), server pending-activity state,
  and the final workflow history/result.
* Workers set ``sticky_queue_schedule_to_start_timeout=2s`` (instead of the
  10s default) so a SIGKILLed worker's sticky queue is reassigned quickly; this
  only shortens the test wall-clock, it does not bypass retry/recovery.
* Timing assertions use generous tolerances and wall-clock timeouts, so heavy
  host load can make them slower (not fake-clock deterministic).
* No real credentials, no network access, no external services; tests skip
  cleanly with an explicit reason when the Temporal binary or venv is absent or
  ``AIHUB_SKIP_TEMPORAL_DURABLE=1`` is set.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import os
import pathlib
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
import uuid
from datetime import timedelta
from typing import Any, Callable

TESTS_DIR = pathlib.Path(__file__).resolve().parent
TEMPORAL_BIN = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/bin/temporal"
)
TEMPORAL_PY = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/venv/bin/python"
)


# ---------------------------------------------------------------------------
# Small helpers usable from both system Python (parent) and venv Python (child)
# ---------------------------------------------------------------------------


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    stat_path = f"/proc/{pid}/stat"
    try:
        with open(stat_path, encoding="utf-8") as handle:
            fields = handle.read().split()
        if len(fields) > 2 and fields[2] == "Z":
            return False
    except OSError:
        return False
    return True


def _wait_pid_dead(pid: int, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            return True
        time.sleep(0.05)
    return not _pid_alive(pid)


def _kill_pid(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


def _port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _read_jsonl(path: str) -> list[dict[str, Any]]:
    if not os.path.exists(path):
        return []
    records: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _tail(path: str, limit: int = 6000) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            data = handle.read()
    except OSError as exc:
        return f"<no log: {exc}>"
    return data[-limit:] if len(data) > limit else data


def _workdir_processes(workdir: str) -> list[int]:
    """Return pids (other than this process) whose cmdline references workdir."""
    found: list[int] = []
    own = os.getpid()
    try:
        entries = os.listdir("/proc")
    except OSError:
        return found
    for entry in entries:
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid == own:
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as handle:
                raw = handle.read()
        except OSError:
            continue
        if workdir.encode("utf-8") in raw:
            found.append(pid)
    return found


def _kill_workdir_processes(workdir: str) -> list[int]:
    killed: list[int] = []
    for pid in _workdir_processes(workdir):
        try:
            os.kill(pid, signal.SIGKILL)
            killed.append(pid)
        except OSError:
            pass
    deadline = time.monotonic() + 5.0
    for pid in killed:
        while _pid_alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
    return killed


def _import_workflows():
    if str(TESTS_DIR) not in sys.path:
        sys.path.insert(0, str(TESTS_DIR))
    import temporal_durable_workflows

    return temporal_durable_workflows


def _event_name(event: Any) -> str:
    name = getattr(event.event_type, "name", None)
    if isinstance(name, str):
        return name
    from temporalio.api.enums.v1 import EventType

    return EventType.Name(event.event_type)


async def _history_snapshot(handle: Any) -> tuple[list[tuple[int, str]], list[str]]:
    history = await handle.fetch_history()
    pairs = [(int(event.event_id), _event_name(event)) for event in history.events]
    return pairs, [name for _, name in pairs]


async def _query(handle: Any, query_name: str) -> Any:
    return await handle.query(query_name, rpc_timeout=timedelta(seconds=5))


async def _wait_for(
    description: str,
    probe: Callable[[], Any],
    timeout: float = 20.0,
    interval: float = 0.1,
) -> Any:
    deadline = time.monotonic() + timeout
    last: Any = None
    last_error: BaseException | None = None
    while time.monotonic() < deadline:
        try:
            value = probe()
            if inspect.isawaitable(value):
                value = await value
            last = value
            if value:
                return value
        except Exception as exc:  # retry transient RPC/query errors until timeout
            last_error = exc
        await asyncio.sleep(interval)
    raise AssertionError(
        f"timed out waiting for {description} after {timeout}s "
        f"(last={last!r}, error={last_error!r})"
    )


async def _wait_query(
    handle: Any,
    query_name: str,
    predicate: Callable[[Any], bool],
    description: str,
    timeout: float = 20.0,
) -> Any:
    async def probe() -> Any:
        value = await _query(handle, query_name)
        return value if predicate(value) else None

    return await _wait_for(description, probe, timeout=timeout)


def _error_chain_text(exc: BaseException) -> str:
    parts: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        parts.append(f"{type(current).__name__}: {current}")
        cause = getattr(current, "cause", None)
        if not isinstance(cause, BaseException):
            cause = current.__cause__
        current = cause
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Scenario environment (runs in venv child process)
# ---------------------------------------------------------------------------


class _ScenarioEnv:
    def __init__(self, name: str, workdir: str) -> None:
        self.name = name
        self.workdir = workdir
        self.port: int | None = None
        self.http_port: int | None = None
        self.metrics_port: int | None = None
        self.server: subprocess.Popen | None = None
        self.server_log: Any = None
        self.server_pids: list[int] = []
        self.worker_procs: list[tuple[subprocess.Popen, Any]] = []
        self.worker_pids: list[int] = []
        self.inproc_workers: list[dict[str, Any]] = []
        self.worker_seq = 0
        self._cleaned = False

    @property
    def address(self) -> str:
        if self.port is None:
            raise RuntimeError("Temporal dev server has not been started")
        return f"127.0.0.1:{self.port}"

    @staticmethod
    def _free_port() -> int:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            return int(sock.getsockname()[1])

    def _allocate_ports(self) -> None:
        ports: list[int] = []
        while len(set(ports)) < 3:
            ports.append(self._free_port())
        self.port, self.http_port, self.metrics_port = ports

    def start_server(self) -> None:
        if self.server is not None:
            raise RuntimeError("Temporal dev server already running")
        if self.port is None:
            self._allocate_ports()
        db_path = os.path.join(self.workdir, "temporal.db")
        log_path = os.path.join(self.workdir, f"server-{len(self.server_pids)}.log")
        self.server_log = open(log_path, "ab")
        self.server = subprocess.Popen(
            [
                str(TEMPORAL_BIN),
                "server",
                "start-dev",
                "--ip",
                "127.0.0.1",
                "--port",
                str(self.port),
                "--http-port",
                str(self.http_port),
                "--metrics-port",
                str(self.metrics_port),
                "--db-filename",
                db_path,
                "--headless",
                "--log-level",
                "error",
            ],
            stdout=self.server_log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self.server_pids.append(self.server.pid)
        deadline = time.monotonic() + 30.0
        ready = False
        while time.monotonic() < deadline:
            if self.server.poll() is not None:
                break
            if _port_open(self.port):
                ready = True
                break
            time.sleep(0.1)
        if not ready:
            try:
                self.server_log.flush()
            except Exception:
                pass
            tail = _tail(log_path)
            self.stop_server(verify=False)
            raise RuntimeError(
                f"Temporal dev server did not become ready on port {self.port}; log tail:\n{tail}"
            )

    def stop_server(self, *, verify: bool = True) -> None:
        proc = self.server
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10.0)
                except subprocess.TimeoutExpired:
                    _kill_pid(proc.pid)
                    proc.wait(timeout=5.0)
            self.server = None
        if self.server_log is not None:
            try:
                self.server_log.close()
            except OSError:
                pass
            self.server_log = None
        if verify:
            if proc is not None and _pid_alive(proc.pid):
                raise RuntimeError(f"Temporal dev server pid {proc.pid} still alive after stop")
            if self.port is not None and _port_open(self.port):
                raise RuntimeError(f"Temporal dev server port {self.port} still open after stop")

    async def start_inproc_worker(self, client: Any, workflows: Any, activities: Any) -> dict[str, Any]:
        from temporalio.worker import Worker

        wf = _import_workflows()
        self.worker_seq += 1
        worker = Worker(
            client,
            task_queue=wf.TASK_QUEUE,
            workflows=workflows,
            activities=activities,
            identity=f"durable-inproc-{self.worker_seq}-{os.getpid()}",
            sticky_queue_schedule_to_start_timeout=timedelta(seconds=2),
        )
        ready = asyncio.Event()
        stop_event = asyncio.Event()

        async def _main() -> None:
            async with worker:
                ready.set()
                await stop_event.wait()

        task = asyncio.create_task(_main())
        wait_ready = asyncio.create_task(ready.wait())
        try:
            done, _ = await asyncio.wait(
                {task, wait_ready},
                timeout=15.0,
                return_when=asyncio.FIRST_COMPLETED,
            )
        finally:
            if not wait_ready.done():
                wait_ready.cancel()
        if task in done:
            exc = task.exception() if not task.cancelled() else None
            raise RuntimeError(f"in-process worker failed to start: {exc!r}")
        if not ready.is_set():
            stop_event.set()
            task.cancel()
            try:
                await task
            except BaseException:
                pass
            raise RuntimeError("in-process worker did not become ready")
        entry = {"worker": worker, "task": task, "stop_event": stop_event}
        self.inproc_workers.append(entry)
        return entry

    async def stop_inproc_worker(self, entry: dict[str, Any]) -> None:
        if entry not in self.inproc_workers:
            return
        self.inproc_workers.remove(entry)
        entry["stop_event"].set()
        try:
            await asyncio.wait_for(asyncio.shield(entry["task"]), timeout=15.0)
        except asyncio.TimeoutError:
            entry["task"].cancel()
            try:
                await entry["task"]
            except BaseException:
                pass
            raise RuntimeError("in-process worker did not stop within 15s")

    def start_worker_process(self, role: str) -> subprocess.Popen:
        wf = _import_workflows()
        log_path = os.path.join(self.workdir, f"worker-{role}.log")
        log = open(log_path, "ab")
        proc = subprocess.Popen(
            [
                sys.executable,
                str(pathlib.Path(__file__).resolve()),
                "--worker",
                "--address",
                self.address,
                "--task-queue",
                wf.TASK_QUEUE,
                "--workdir",
                self.workdir,
                "--role",
                role,
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self.worker_procs.append((proc, log))
        self.worker_pids.append(proc.pid)
        pid_path = os.path.join(self.workdir, f"worker-{role}.pid")
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                try:
                    log.flush()
                except Exception:
                    pass
                tail = _tail(log_path)
                raise RuntimeError(
                    f"worker {role} exited before ready (exit {proc.returncode}):\n{tail}"
                )
            if os.path.exists(pid_path):
                try:
                    with open(pid_path, encoding="utf-8") as handle:
                        recorded = handle.read().strip()
                except OSError:
                    recorded = ""
                if recorded == str(proc.pid):
                    return proc
            time.sleep(0.05)
        raise RuntimeError(f"worker {role} did not become ready:\n{_tail(log_path)}")

    def kill_worker_process(self, proc: subprocess.Popen) -> None:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                _kill_pid(proc.pid)
            proc.wait(timeout=10.0)
        for item in list(self.worker_procs):
            if item[0] is proc:
                try:
                    item[1].close()
                except OSError:
                    pass
                self.worker_procs.remove(item)

    async def cleanup(self) -> list[str]:
        errors: list[str] = []
        if self._cleaned:
            return errors
        self._cleaned = True
        for entry in list(self.inproc_workers):
            try:
                await self.stop_inproc_worker(entry)
            except BaseException as exc:
                errors.append(f"in-process worker shutdown failed: {exc!r}")
        for proc, log in list(self.worker_procs):
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    _kill_pid(proc.pid)
                try:
                    proc.wait(timeout=10.0)
                except subprocess.TimeoutExpired:
                    errors.append(f"worker pid {proc.pid} did not exit after SIGKILL")
            try:
                log.close()
            except OSError:
                pass
        self.worker_procs.clear()
        try:
            self.stop_server(verify=False)
        except BaseException as exc:
            errors.append(f"server stop failed: {exc!r}")
        for pid in self.server_pids + self.worker_pids:
            if _pid_alive(pid):
                errors.append(f"lingering process pid {pid}")
        if self.port is not None and _port_open(self.port):
            errors.append(f"port {self.port} still open after teardown")
        return errors


# ---------------------------------------------------------------------------
# Scenario implementations (run in venv child process)
# ---------------------------------------------------------------------------


async def scenario_timer_activity(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)
    marker = os.path.join(env.workdir, "timer_activity.jsonl")
    workflow_id = f"durable-timer-activity-{uuid.uuid4().hex[:8]}"
    timer_seconds = 2.0
    started_wall = time.time()
    started_mono = time.monotonic()
    handle = await client.start_workflow(
        wf.TimerActivityWorkflow.run,
        args=[timer_seconds, "timer-alpha", marker],
        id=workflow_id,
        task_queue=wf.TASK_QUEUE,
    )
    phase = await _wait_query(
        handle, "phase", lambda value: value == "timer", "phase == timer while timer pending"
    )
    checks["query_reports_timer_phase_while_pending"] = phase == "timer"
    running_desc = await handle.describe()
    checks["workflow_running_while_timer_pending"] = running_desc.status == WorkflowExecutionStatus.RUNNING
    result = await handle.result(rpc_timeout=timedelta(seconds=30))
    elapsed = time.monotonic() - started_mono
    records = _read_jsonl(marker)
    checks["timer_delay_observed"] = elapsed >= timer_seconds * 0.9
    checks["activity_result_matches"] = result.get("action") == "timer-alpha" and result.get("attempt") == 1
    checks["activity_ran_once"] = len(records) == 1 and records[0].get("attempt") == 1
    checks["activity_ran_after_timer"] = bool(records) and float(records[0]["time"]) >= started_wall + timer_seconds - 0.25
    pairs, names = await _history_snapshot(handle)
    checks["history_starts_with_workflow_started"] = names[:1] == ["EVENT_TYPE_WORKFLOW_EXECUTION_STARTED"]
    checks["history_ends_with_workflow_completed"] = names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED"]
    checks["history_one_timer"] = (
        names.count("EVENT_TYPE_TIMER_STARTED") == 1 and names.count("EVENT_TYPE_TIMER_FIRED") == 1
    )
    checks["history_one_activity"] = (
        names.count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED") == 1
        and names.count("EVENT_TYPE_ACTIVITY_TASK_STARTED") == 1
        and names.count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED") == 1
    )
    ordered = [
        names.index(name)
        for name in (
            "EVENT_TYPE_TIMER_STARTED",
            "EVENT_TYPE_TIMER_FIRED",
            "EVENT_TYPE_ACTIVITY_TASK_SCHEDULED",
            "EVENT_TYPE_ACTIVITY_TASK_COMPLETED",
            "EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED",
        )
    ]
    checks["history_order_timer_then_activity"] = ordered == sorted(ordered)
    final_phase = await _query(handle, "phase")
    checks["query_completed"] = final_phase == "completed"
    checks["status_completed"] = (await handle.describe()).status == WorkflowExecutionStatus.COMPLETED
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": handle.first_execution_run_id,
            "result": result,
            "elapsed_s": round(elapsed, 3),
            "event_types": names,
            "phase": final_phase,
            "marker_records": len(records),
        }
    )


async def scenario_idempotent(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus
    from temporalio.common import WorkflowIDConflictPolicy, WorkflowIDReusePolicy
    from temporalio.exceptions import WorkflowAlreadyStartedError

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)
    marker = os.path.join(env.workdir, "idempotent.jsonl")
    workflow_id = f"durable-idempotent-{uuid.uuid4().hex[:8]}"
    args = [1.0, "idem-alpha", marker]
    start_kwargs = {
        "id": workflow_id,
        "task_queue": wf.TASK_QUEUE,
        "id_conflict_policy": WorkflowIDConflictPolicy.USE_EXISTING,
        "id_reuse_policy": WorkflowIDReusePolicy.REJECT_DUPLICATE,
    }
    first = await client.start_workflow(wf.TimerActivityWorkflow.run, args=args, **start_kwargs)
    run_id = first.first_execution_run_id
    second = await client.start_workflow(wf.TimerActivityWorkflow.run, args=args, **start_kwargs)
    checks["use_existing_returns_same_run_id"] = bool(run_id) and second.first_execution_run_id == run_id
    try:
        await client.start_workflow(
            wf.TimerActivityWorkflow.run,
            args=args,
            id=workflow_id,
            task_queue=wf.TASK_QUEUE,
            id_conflict_policy=WorkflowIDConflictPolicy.FAIL,
        )
        raise AssertionError("FAIL conflict policy accepted a duplicate start while running")
    except WorkflowAlreadyStartedError as exc:
        facts["fail_conflict_error"] = str(exc)
    checks["fail_conflict_policy_rejects_running_duplicate"] = True
    result = await first.result(rpc_timeout=timedelta(seconds=30))
    try:
        await client.start_workflow(wf.TimerActivityWorkflow.run, args=args, **start_kwargs)
        raise AssertionError("REJECT_DUPLICATE accepted a start for a completed workflow id")
    except WorkflowAlreadyStartedError as exc:
        facts["reject_duplicate_error"] = str(exc)
    checks["reject_duplicate_rejects_completed_reuse"] = True
    handle = client.get_workflow_handle(workflow_id)
    desc = await handle.describe()
    checks["status_completed"] = desc.status == WorkflowExecutionStatus.COMPLETED
    result_again = await handle.result(rpc_timeout=timedelta(seconds=30))
    checks["result_same_after_duplicate_attempts"] = result_again == result
    _, names = await _history_snapshot(handle)
    checks["single_execution_in_history"] = names.count("EVENT_TYPE_WORKFLOW_EXECUTION_STARTED") == 1
    records = _read_jsonl(marker)
    checks["side_effect_ran_once"] = len(records) == 1 and records[0].get("attempt") == 1
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": run_id,
            "result": result,
            "event_types": names,
            "marker_records": len(records),
        }
    )


async def scenario_server_restart(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus
    from temporalio.common import WorkflowIDConflictPolicy, WorkflowIDReusePolicy
    from temporalio.exceptions import WorkflowAlreadyStartedError

    wf = _import_workflows()
    env.start_server()
    db_path = os.path.join(env.workdir, "temporal.db")
    client1 = await Client.connect(env.address, namespace="default")
    worker1 = await env.start_inproc_worker(client1, wf.WORKFLOWS, wf.ACTIVITIES)
    marker = os.path.join(env.workdir, "server_restart.jsonl")
    workflow_id = f"durable-restart-{uuid.uuid4().hex[:8]}"
    handle = await client1.start_workflow(
        wf.TimerActivityWorkflow.run,
        args=[1.0, "persist-gamma", marker],
        id=workflow_id,
        task_queue=wf.TASK_QUEUE,
    )
    run_id = handle.first_execution_run_id
    result_before = await handle.result(rpc_timeout=timedelta(seconds=30))
    pairs_before, names_before = await _history_snapshot(handle)
    phase_before = await _query(handle, "phase")
    checks["completed_before_restart"] = (
        (await handle.describe()).status == WorkflowExecutionStatus.COMPLETED and phase_before == "completed"
    )
    await env.stop_inproc_worker(worker1)
    first_server_pid = env.server_pids[0]
    env.stop_server()
    checks["server_stopped_cleanly"] = (not _pid_alive(first_server_pid)) and (not _port_open(env.port))
    checks["db_file_persisted"] = os.path.exists(db_path) and os.path.getsize(db_path) > 0
    env.start_server()
    checks["server_restarted_on_same_port"] = _port_open(env.port)
    client2 = await Client.connect(env.address, namespace="default")
    handle2 = client2.get_workflow_handle(workflow_id)
    desc_mid = await handle2.describe()
    checks["describe_completed_after_restart_without_worker"] = (
        desc_mid.status == WorkflowExecutionStatus.COMPLETED
        and str(getattr(desc_mid, "run_id", "")) == str(run_id)
    )
    result_after = await handle2.result(rpc_timeout=timedelta(seconds=30))
    checks["result_identical_after_restart_without_worker"] = result_after == result_before
    pairs_after, names_after = await _history_snapshot(handle2)
    checks["history_identical_after_restart"] = pairs_after == pairs_before
    worker2 = await env.start_inproc_worker(client2, wf.WORKFLOWS, wf.ACTIVITIES)
    phase_after = await _query(handle2, "phase")
    checks["query_completed_after_restart"] = phase_after == "completed"
    pairs_after_query, _ = await _history_snapshot(handle2)
    checks["history_unchanged_by_query"] = pairs_after_query == pairs_before
    try:
        await client2.start_workflow(
            wf.TimerActivityWorkflow.run,
            args=[1.0, "persist-gamma", marker],
            id=workflow_id,
            task_queue=wf.TASK_QUEUE,
            id_conflict_policy=WorkflowIDConflictPolicy.USE_EXISTING,
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        )
        raise AssertionError("duplicate start accepted after server restart")
    except WorkflowAlreadyStartedError:
        pass
    checks["duplicate_start_rejected_after_restart"] = True
    post_id = f"durable-post-restart-{uuid.uuid4().hex[:8]}"
    post_marker = os.path.join(env.workdir, "post_restart.jsonl")
    post_handle = await client2.start_workflow(
        wf.TimerActivityWorkflow.run,
        args=[0.2, "post-restart", post_marker],
        id=post_id,
        task_queue=wf.TASK_QUEUE,
    )
    post_result = await post_handle.result(rpc_timeout=timedelta(seconds=30))
    checks["new_workflow_runs_after_restart"] = post_result.get("action") == "post-restart"
    records = _read_jsonl(marker)
    checks["original_activity_ran_once"] = len(records) == 1 and records[0].get("action") == "persist-gamma"
    checks["worker_restarted"] = worker2 is not None
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": run_id,
            "result_before_restart": result_before,
            "result_after_restart": result_after,
            "phase_before_restart": phase_before,
            "phase_after_restart": phase_after,
            "history_before": pairs_before,
            "history_after": pairs_after,
            "history_event_count": len(pairs_before),
            "db_bytes": os.path.getsize(db_path),
            "post_restart_result": post_result,
        }
    )


async def scenario_worker_restart(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    worker1 = await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)
    marker = os.path.join(env.workdir, "worker_restart.jsonl")
    workflow_id = f"durable-worker-restart-{uuid.uuid4().hex[:8]}"
    timer_seconds = 2.0
    started_wall = time.time()
    started_mono = time.monotonic()
    handle = await client.start_workflow(
        wf.TimerActivityWorkflow.run,
        args=[timer_seconds, "resume-delta", marker],
        id=workflow_id,
        task_queue=wf.TASK_QUEUE,
    )
    await _wait_query(handle, "phase", lambda value: value == "timer", "phase == timer before stopping worker")
    await env.stop_inproc_worker(worker1)
    offline_started = time.monotonic()
    await asyncio.sleep(2.5)
    offline_elapsed = time.monotonic() - offline_started
    desc_offline = await handle.describe()
    checks["still_running_while_worker_offline"] = desc_offline.status == WorkflowExecutionStatus.RUNNING
    checks["timer_elapsed_without_worker"] = offline_elapsed >= timer_seconds
    checks["activity_not_run_while_worker_offline"] = not os.path.exists(marker)
    worker2 = await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)
    result = await handle.result(rpc_timeout=timedelta(seconds=30))
    elapsed = time.monotonic() - started_mono
    records = _read_jsonl(marker)
    checks["result_after_worker_restart"] = result.get("action") == "resume-delta" and result.get("attempt") == 1
    checks["activity_ran_once_after_resume"] = len(records) == 1 and records[0].get("attempt") == 1
    checks["activity_ran_after_offline_timer"] = (
        bool(records) and float(records[0]["time"]) >= started_wall + timer_seconds - 0.25
    )
    checks["total_elapsed_covers_offline_period"] = elapsed >= 2.5
    pairs, names = await _history_snapshot(handle)
    checks["single_timer_execution"] = (
        names.count("EVENT_TYPE_TIMER_STARTED") == 1 and names.count("EVENT_TYPE_TIMER_FIRED") == 1
    )
    checks["single_activity_execution"] = (
        names.count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED") == 1
        and names.count("EVENT_TYPE_ACTIVITY_TASK_STARTED") == 1
        and names.count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED") == 1
    )
    checks["history_completed"] = names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED"]
    final_phase = await _query(handle, "phase")
    checks["query_completed"] = final_phase == "completed"
    checks["status_completed"] = (await handle.describe()).status == WorkflowExecutionStatus.COMPLETED
    checks["resumed_by_second_worker"] = worker2 is not None
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": handle.first_execution_run_id,
            "result": result,
            "offline_elapsed_s": round(offline_elapsed, 3),
            "elapsed_s": round(elapsed, 3),
            "event_types": names,
            "phase": final_phase,
            "marker_records": len(records),
        }
    )


async def scenario_approval_signal(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus, WorkflowFailureError

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    worker = await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)

    approve_key = "ap-approve"
    approve_action = "approve-action"
    approve_fp = wf.action_fingerprint(approve_key, approve_action)
    approve_marker = os.path.join(env.workdir, "approve.jsonl")
    approve_id = f"durable-approve-{uuid.uuid4().hex[:8]}"
    handle = await client.start_workflow(
        wf.ApprovalWorkflow.run,
        args=[approve_key, approve_fp, approve_action, approve_marker],
        id=approve_id,
        task_queue=wf.TASK_QUEUE,
    )
    state = await _wait_query(
        handle, "approval_state", lambda value: value.get("phase") == "waiting", "approval phase == waiting"
    )
    checks["waiting_without_decision"] = state.get("decision") is None and state.get("phase") == "waiting"
    await handle.signal(
        "approval_decision",
        {
            "approval_key": approve_key,
            "fingerprint": "sha256:" + "0" * 64,
            "decision": "approved",
            "actor": "operator",
        },
    )
    state = await _wait_query(
        handle,
        "approval_state",
        lambda value: value.get("invalid_signals") == 1 and value.get("signals") == 1,
        "invalid signal counted",
    )
    checks["invalid_signal_ignored"] = state.get("decision") is None and state.get("phase") == "waiting"
    await handle.signal(
        "approval_decision",
        {
            "approval_key": approve_key,
            "fingerprint": approve_fp,
            "decision": "approved",
            "actor": "operator",
        },
    )
    state = await _wait_query(
        handle, "approval_state", lambda value: value.get("decision") == "approved", "approve decision recorded"
    )
    checks["approve_signal_recorded"] = state.get("decision") == "approved"
    await handle.signal(
        "approval_decision",
        {
            "approval_key": approve_key,
            "fingerprint": approve_fp,
            "decision": "rejected",
            "actor": "operator",
        },
    )
    state = await _wait_query(
        handle, "approval_state", lambda value: value.get("conflicts") == 1, "conflicting signal counted"
    )
    checks["conflicting_signal_keeps_first_decision"] = state.get("decision") == "approved" and state.get("conflicts") == 1
    await handle.signal("finalize", {"approval_key": approve_key})
    result = await handle.result(rpc_timeout=timedelta(seconds=30))
    checks["approved_workflow_completed"] = result.get("action") == approve_action and result.get("attempt") == 1
    approve_records = _read_jsonl(approve_marker)
    checks["approved_activity_ran_once"] = len(approve_records) == 1
    _, approve_names = await _history_snapshot(handle)
    checks["approve_history_has_four_signals"] = (
        approve_names.count("EVENT_TYPE_WORKFLOW_EXECUTION_SIGNALED") == 4
        and approve_names.count("EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED") == 1
    )

    reject_key = "ap-reject"
    reject_action = "reject-action"
    reject_fp = wf.action_fingerprint(reject_key, reject_action)
    reject_marker = os.path.join(env.workdir, "reject.jsonl")
    reject_id = f"durable-reject-{uuid.uuid4().hex[:8]}"
    reject_handle = await client.start_workflow(
        wf.ApprovalWorkflow.run,
        args=[reject_key, reject_fp, reject_action, reject_marker],
        id=reject_id,
        task_queue=wf.TASK_QUEUE,
    )
    await _wait_query(
        reject_handle, "approval_state", lambda value: value.get("phase") == "waiting", "reject workflow waiting"
    )
    await reject_handle.signal(
        "approval_decision",
        {
            "approval_key": reject_key,
            "fingerprint": reject_fp,
            "decision": "rejected",
            "actor": "operator",
        },
    )
    await reject_handle.signal("finalize", {"approval_key": reject_key})
    reject_error = ""
    try:
        await reject_handle.result(rpc_timeout=timedelta(seconds=30))
        raise AssertionError("expected rejected approval workflow to fail")
    except WorkflowFailureError as exc:
        reject_error = _error_chain_text(exc)
    checks["reject_error_mentions_approval_rejected"] = "approval_rejected" in reject_error
    desc_reject = await reject_handle.describe()
    checks["rejected_workflow_failed"] = desc_reject.status == WorkflowExecutionStatus.FAILED
    checks["rejected_activity_not_run"] = not os.path.exists(reject_marker)
    _, reject_names = await _history_snapshot(reject_handle)
    checks["rejected_history_failed_without_activity"] = (
        reject_names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_FAILED"]
        and "EVENT_TYPE_ACTIVITY_TASK_SCHEDULED" not in reject_names
    )

    offline_key = "ap-offline"
    offline_action = "offline-action"
    offline_fp = wf.action_fingerprint(offline_key, offline_action)
    offline_marker = os.path.join(env.workdir, "offline.jsonl")
    offline_id = f"durable-offline-{uuid.uuid4().hex[:8]}"
    offline_handle = await client.start_workflow(
        wf.ApprovalWorkflow.run,
        args=[offline_key, offline_fp, offline_action, offline_marker],
        id=offline_id,
        task_queue=wf.TASK_QUEUE,
    )
    await _wait_query(
        offline_handle, "approval_state", lambda value: value.get("phase") == "waiting", "offline workflow waiting"
    )
    await env.stop_inproc_worker(worker)
    await offline_handle.signal(
        "approval_decision",
        {
            "approval_key": offline_key,
            "fingerprint": offline_fp,
            "decision": "approved",
            "actor": "operator",
        },
    )
    await offline_handle.signal("finalize", {"approval_key": offline_key})
    _, offline_names_mid = await _history_snapshot(offline_handle)
    checks["signals_accepted_while_worker_offline"] = (
        offline_names_mid.count("EVENT_TYPE_WORKFLOW_EXECUTION_SIGNALED") == 2
    )
    desc_offline = await offline_handle.describe()
    checks["workflow_still_running_while_worker_offline"] = desc_offline.status == WorkflowExecutionStatus.RUNNING
    worker2 = await env.start_inproc_worker(client, wf.WORKFLOWS, wf.ACTIVITIES)
    offline_result = await offline_handle.result(rpc_timeout=timedelta(seconds=30))
    checks["offline_signals_resumed_after_worker_restart"] = (
        offline_result.get("action") == offline_action and offline_result.get("attempt") == 1
    )
    checks["offline_activity_ran_once"] = len(_read_jsonl(offline_marker)) == 1
    _, offline_names = await _history_snapshot(offline_handle)
    checks["offline_signal_before_activity"] = (
        offline_names.index("EVENT_TYPE_WORKFLOW_EXECUTION_SIGNALED")
        < offline_names.index("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED")
    )
    checks["offline_history_completed"] = offline_names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED"]
    offline_state = await _query(offline_handle, "approval_state")
    checks["offline_query_completed"] = offline_state.get("phase") == "completed"
    checks["offline_worker_restarted"] = worker2 is not None
    facts.update(
        {
            "approve_workflow_id": approve_id,
            "approve_result": result,
            "approve_event_types": approve_names,
            "reject_error": reject_error,
            "reject_event_types": reject_names,
            "offline_workflow_id": offline_id,
            "offline_result": offline_result,
            "offline_event_types": offline_names,
            "offline_state": offline_state,
        }
    )


async def scenario_activity_retry_crash(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    marker = os.path.join(env.workdir, "retry_crash.jsonl")
    workflow_id = f"durable-retry-crash-{uuid.uuid4().hex[:8]}"
    payload = {
        "action": "retry-crash",
        "marker_path": marker,
        "mode": "fail_once",
        "fail_attempts": 1,
    }
    retry = {
        "initial_interval_s": 2.0,
        "backoff_coefficient": 1.0,
        "maximum_interval_s": 2.0,
        "maximum_attempts": 4,
        "heartbeat_timeout_s": 15.0,
    }
    proc1 = env.start_worker_process("w1")
    handle = await client.start_workflow(
        wf.RetryActivityWorkflow.run,
        args=[payload, retry],
        id=workflow_id,
        task_queue=wf.TASK_QUEUE,
    )
    await _wait_for("first activity attempt marker", lambda: _read_jsonl(marker), timeout=20.0)
    records = _read_jsonl(marker)
    checks["first_attempt_failed_on_worker1"] = (
        len(records) == 1
        and records[0].get("attempt") == 1
        and records[0].get("worker_pid") == proc1.pid
    )

    async def retry_scheduled_probe() -> Any:
        desc = await handle.describe()
        pending = list(desc.raw_description.pending_activities)
        return True if any(int(item.attempt) >= 2 for item in pending) else None

    await _wait_for(
        "server scheduled retry attempt 2", retry_scheduled_probe, timeout=20.0, interval=0.05
    )
    checks["failure_recorded_before_crash"] = True
    env.kill_worker_process(proc1)
    checks["worker1_sigkilled"] = not _pid_alive(proc1.pid)
    checks["server_still_running_after_worker_kill"] = env.server is not None and env.server.poll() is None
    proc2 = env.start_worker_process("w2")
    result = await handle.result(rpc_timeout=timedelta(seconds=30))
    records = _read_jsonl(marker)
    checks["retry_attempt_2_on_worker2"] = result.get("attempt") == 2 and result.get("worker_pid") == proc2.pid
    checks["activity_attempts_recorded"] = (
        [record.get("attempt") for record in records] == [1, 2]
        and [record.get("worker_pid") for record in records] == [proc1.pid, proc2.pid]
    )
    checks["status_completed"] = (await handle.describe()).status == WorkflowExecutionStatus.COMPLETED
    _, names = await _history_snapshot(handle)
    checks["history_one_activity_scheduled"] = names.count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED") == 1
    checks["history_one_activity_started"] = names.count("EVENT_TYPE_ACTIVITY_TASK_STARTED") == 1
    checks["history_one_activity_completed"] = names.count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED") == 1
    checks["history_omits_retried_attempts"] = "EVENT_TYPE_ACTIVITY_TASK_FAILED" not in names
    checks["history_workflow_completed"] = names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED"]
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": handle.first_execution_run_id,
            "result": result,
            "attempts": [record.get("attempt") for record in records],
            "attempt_worker_pids": [record.get("worker_pid") for record in records],
            "event_types": names,
        }
    )


async def scenario_heartbeat_crash(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    from temporalio.client import Client, WorkflowExecutionStatus

    wf = _import_workflows()
    env.start_server()
    client = await Client.connect(env.address, namespace="default")
    marker = os.path.join(env.workdir, "heartbeat_crash.jsonl")
    workflow_id = f"durable-heartbeat-crash-{uuid.uuid4().hex[:8]}"
    payload = {
        "action": "heartbeat-crash",
        "marker_path": marker,
        "mode": "heartbeat_until_killed",
    }
    retry = {
        "initial_interval_s": 0.2,
        "backoff_coefficient": 1.0,
        "maximum_interval_s": 0.2,
        "maximum_attempts": 4,
        "heartbeat_timeout_s": 1.5,
    }
    proc1 = env.start_worker_process("hw1")
    handle = await client.start_workflow(
        wf.RetryActivityWorkflow.run,
        args=[payload, retry],
        id=workflow_id,
        task_queue=wf.TASK_QUEUE,
    )
    await _wait_for("heartbeat activity attempt 1 marker", lambda: _read_jsonl(marker), timeout=20.0)
    records = _read_jsonl(marker)
    checks["attempt1_started_on_worker1"] = (
        records[0].get("attempt") == 1 and records[0].get("worker_pid") == proc1.pid
    )
    await asyncio.sleep(0.5)
    env.kill_worker_process(proc1)
    checks["worker1_sigkilled"] = not _pid_alive(proc1.pid)
    proc2 = env.start_worker_process("hw2")
    result = await handle.result(rpc_timeout=timedelta(seconds=30))
    records = _read_jsonl(marker)
    checks["retry_attempt_2_on_worker2"] = result.get("attempt") == 2 and result.get("worker_pid") == proc2.pid
    checks["attempts_on_both_workers"] = (
        [record.get("attempt") for record in records] == [1, 2]
        and [record.get("worker_pid") for record in records] == [proc1.pid, proc2.pid]
    )
    checks["status_completed"] = (await handle.describe()).status == WorkflowExecutionStatus.COMPLETED
    _, names = await _history_snapshot(handle)
    checks["history_one_activity_scheduled"] = names.count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED") == 1
    checks["history_one_activity_started"] = names.count("EVENT_TYPE_ACTIVITY_TASK_STARTED") == 1
    checks["history_one_activity_completed"] = names.count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED") == 1
    checks["history_omits_timed_out_attempt"] = "EVENT_TYPE_ACTIVITY_TASK_TIMED_OUT" not in names
    checks["workflow_completed"] = names[-1:] == ["EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED"]
    facts.update(
        {
            "workflow_id": workflow_id,
            "run_id": handle.first_execution_run_id,
            "result": result,
            "attempts": [record.get("attempt") for record in records],
            "attempt_worker_pids": [record.get("worker_pid") for record in records],
            "event_types": names,
        }
    )


async def scenario_server_lifecycle(env: _ScenarioEnv, checks: dict[str, bool], facts: dict[str, Any]) -> None:
    env.start_server()
    first_pid = env.server_pids[0]
    checks["first_server_listening"] = _port_open(env.port)
    env.stop_server()
    checks["first_server_stopped_cleanly"] = (not _port_open(env.port)) and (not _pid_alive(first_pid))
    db_path = os.path.join(env.workdir, "temporal.db")
    checks["db_file_created"] = os.path.exists(db_path) and os.path.getsize(db_path) > 0
    env.start_server()
    second_pid = env.server_pids[1]
    checks["second_server_listening_same_port"] = _port_open(env.port)
    checks["restart_got_new_pid"] = second_pid != first_pid
    env.stop_server()
    checks["second_server_stopped_cleanly"] = (not _port_open(env.port)) and (not _pid_alive(second_pid))
    facts.update(
        {
            "first_pid": first_pid,
            "second_pid": second_pid,
            "db_bytes": os.path.getsize(db_path),
        }
    )


SCENARIO_FUNCS: dict[str, Callable[..., Any]] = {
    "timer_activity": scenario_timer_activity,
    "idempotent": scenario_idempotent,
    "server_restart": scenario_server_restart,
    "worker_restart": scenario_worker_restart,
    "approval_signal": scenario_approval_signal,
    "activity_retry_crash": scenario_activity_retry_crash,
    "heartbeat_crash": scenario_heartbeat_crash,
    "server_lifecycle": scenario_server_lifecycle,
}


# ---------------------------------------------------------------------------
# Child entry points
# ---------------------------------------------------------------------------


async def _run_scenario(name: str, workdir: str) -> dict[str, Any]:
    env = _ScenarioEnv(name, workdir)
    checks: dict[str, bool] = {}
    facts: dict[str, Any] = {}
    body_error: str | None = None
    try:
        await SCENARIO_FUNCS[name](env, checks, facts)
    except BaseException:
        body_error = traceback.format_exc()
        raise
    finally:
        cleanup_errors = await env.cleanup()
        if cleanup_errors:
            if body_error is None:
                raise RuntimeError("scenario teardown failed: " + "; ".join(cleanup_errors))
            sys.stderr.write(
                "SCENARIO_CLEANUP_ERRORS " + "; ".join(cleanup_errors) + "\n" + body_error + "\n"
            )
    if not checks or not all(checks.values()):
        raise AssertionError(
            f"scenario {name} did not satisfy all checks: {checks}; facts={json.dumps(facts, sort_keys=True)}"
        )
    facts.update(
        {
            "scenario": name,
            "checks": checks,
            "server_pids": list(env.server_pids),
            "worker_pids": list(env.worker_pids),
            "port": env.port,
            "workdir": workdir,
        }
    )
    return facts


def _scenario_main(name: str, workdir: str) -> int:
    try:
        facts = asyncio.run(_run_scenario(name, workdir))
    except BaseException:
        traceback.print_exc()
        return 1
    print("DURABLE_RESULT " + json.dumps(facts, sort_keys=True))
    print(f"DURABLE_SCENARIO_OK:{name}")
    return 0


def _worker_process_main(
    address: str, task_queue: str | None, workdir: str | None, role: str
) -> int:
    from temporalio.client import Client
    from temporalio.worker import Worker

    wf = _import_workflows()
    queue = task_queue or wf.TASK_QUEUE

    async def run() -> None:
        client = await Client.connect(address, namespace="default")
        worker = Worker(
            client,
            task_queue=queue,
            workflows=wf.WORKFLOWS,
            activities=wf.ACTIVITIES,
            identity=f"durable-subproc-{role}-{os.getpid()}",
            sticky_queue_schedule_to_start_timeout=timedelta(seconds=2),
        )
        if workdir:
            pid_path = os.path.join(workdir, f"worker-{role}.pid")
            tmp_path = pid_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as handle:
                handle.write(str(os.getpid()))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, pid_path)
        await worker.run()

    try:
        asyncio.run(run())
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


def _child_main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Temporal durable offline test child")
    parser.add_argument("--scenario", choices=sorted(SCENARIO_FUNCS))
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--address")
    parser.add_argument("--task-queue")
    parser.add_argument("--workdir")
    parser.add_argument("--role", default="w")
    args = parser.parse_args(argv)
    if args.worker:
        if not args.address:
            parser.error("--worker requires --address")
        return _worker_process_main(args.address, args.task_queue, args.workdir, args.role)
    if args.scenario:
        if not args.workdir:
            parser.error("--scenario requires --workdir")
        return _scenario_main(args.scenario, args.workdir)
    parser.error("one of --scenario or --worker is required")
    return 2


# ---------------------------------------------------------------------------
# Parent unittest discovery (system Python 3.14, no temporalio import)
# ---------------------------------------------------------------------------


class TemporalDurableOfflineTest(unittest.TestCase):
    """End-to-end durability scenarios against local Temporal dev server + SQLite."""

    maxDiff = None

    def setUp(self) -> None:
        if not TEMPORAL_BIN.exists():
            self.skipTest(f"Temporal CLI binary not present: {TEMPORAL_BIN}")
        if not TEMPORAL_PY.exists():
            self.skipTest(f"Temporal Python 3.12 venv not present: {TEMPORAL_PY}")
        if os.environ.get("AIHUB_SKIP_TEMPORAL_DURABLE") == "1":
            self.skipTest("AIHUB_SKIP_TEMPORAL_DURABLE=1 set")

    def _run_scenario(self, name: str, timeout: float = 150.0) -> dict[str, Any]:
        workdir = tempfile.mkdtemp(prefix=f"aihub-temporal-durable-{name}-")
        cmd = [
            str(TEMPORAL_PY),
            str(pathlib.Path(__file__).resolve()),
            "--scenario",
            name,
            "--workdir",
            workdir,
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    _kill_pid(proc.pid)
                stdout, stderr = proc.communicate()
                _kill_workdir_processes(workdir)
                self.fail(
                    f"scenario {name!r} timed out after {timeout}s (workdir={workdir})\n"
                    f"STDOUT:\n{stdout}\nSTDERR:\n{stderr}"
                )
            self.assertEqual(
                proc.returncode,
                0,
                f"scenario {name!r} failed (exit {proc.returncode}, workdir={workdir})\n"
                f"STDOUT:\n{stdout}\nSTDERR:\n{stderr}",
            )
            self.assertIn(f"DURABLE_SCENARIO_OK:{name}", stdout)
            result_lines = [line for line in stdout.splitlines() if line.startswith("DURABLE_RESULT ")]
            self.assertTrue(result_lines, f"missing DURABLE_RESULT for {name}: {stdout!r}")
            info = json.loads(result_lines[-1][len("DURABLE_RESULT "):])
            self.assertEqual(info.get("scenario"), name)
            checks = info.get("checks") or {}
            self.assertTrue(checks, f"scenario {name} reported no checks")
            self.assertTrue(all(checks.values()), f"scenario {name} failed checks: {checks}")
            self.assertTrue(info.get("server_pids"), f"scenario {name} reported no server pids")
            for pid in list(info.get("server_pids", [])) + list(info.get("worker_pids", [])):
                self.assertTrue(
                    _wait_pid_dead(int(pid), 5.0),
                    f"lingering process pid={pid} after scenario {name} (workdir={workdir})",
                )
            self.assertFalse(
                _port_open(int(info["port"])),
                f"Temporal port {info['port']} still open after scenario {name}",
            )
            leftovers = _workdir_processes(workdir)
            self.assertEqual(
                leftovers,
                [],
                f"processes still referencing workdir after scenario {name}: {leftovers}",
            )
            print(f"\n[{name}] " + json.dumps(checks, sort_keys=True))
            return info
        finally:
            if _workdir_processes(workdir):
                _kill_workdir_processes(workdir)
            if os.environ.get("AIHUB_KEEP_TEMPORAL_DURABLE_WORKDIR") == "1":
                print(f"[kept workdir] {workdir}")
            else:
                shutil.rmtree(workdir, ignore_errors=True)

    def test_durable_timer_and_activity_completes(self) -> None:
        info = self._run_scenario("timer_activity")
        self.assertGreaterEqual(info["elapsed_s"], 1.8)
        self.assertEqual(info["phase"], "completed")
        self.assertEqual(info["event_types"][0], "EVENT_TYPE_WORKFLOW_EXECUTION_STARTED")
        self.assertEqual(info["event_types"][-1], "EVENT_TYPE_WORKFLOW_EXECUTION_COMPLETED")
        self.assertEqual(info["event_types"].count("EVENT_TYPE_TIMER_FIRED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED"), 1)
        self.assertEqual(info["marker_records"], 1)

    def test_idempotent_start_reuses_and_rejects_duplicate_id(self) -> None:
        info = self._run_scenario("idempotent")
        self.assertTrue(info["run_id"])
        self.assertEqual(info["event_types"].count("EVENT_TYPE_WORKFLOW_EXECUTION_STARTED"), 1)
        self.assertEqual(info["marker_records"], 1)
        self.assertEqual(info["result"]["action"], "idem-alpha")

    def test_server_restart_preserves_history_and_query_after_restart(self) -> None:
        info = self._run_scenario("server_restart")
        self.assertEqual(len(info["server_pids"]), 2)
        self.assertNotEqual(info["server_pids"][0], info["server_pids"][1])
        self.assertEqual(info["phase_before_restart"], "completed")
        self.assertEqual(info["phase_after_restart"], "completed")
        self.assertEqual(info["history_before"], info["history_after"])
        self.assertEqual(info["result_before_restart"], info["result_after_restart"])
        self.assertGreater(info["db_bytes"], 0)
        self.assertEqual(info["post_restart_result"]["action"], "post-restart")

    def test_worker_stop_start_resumes_pending_timer_workflow(self) -> None:
        info = self._run_scenario("worker_restart")
        self.assertEqual(info["result"]["action"], "resume-delta")
        self.assertGreaterEqual(info["offline_elapsed_s"], 2.0)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_TIMER_FIRED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED"), 1)
        self.assertEqual(info["marker_records"], 1)
        self.assertEqual(info["phase"], "completed")

    def test_approval_signal_approve_reject_and_offline_delivery(self) -> None:
        info = self._run_scenario("approval_signal")
        self.assertEqual(info["approve_result"]["action"], "approve-action")
        self.assertIn("approval_rejected", info["reject_error"])
        self.assertEqual(info["reject_event_types"][-1], "EVENT_TYPE_WORKFLOW_EXECUTION_FAILED")
        self.assertNotIn("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED", info["reject_event_types"])
        self.assertEqual(
            info["offline_event_types"].count("EVENT_TYPE_WORKFLOW_EXECUTION_SIGNALED"), 2
        )
        self.assertEqual(info["offline_result"]["action"], "offline-action")
        self.assertEqual(info["offline_state"]["phase"], "completed")

    def test_activity_retry_resumes_after_worker_sigkill(self) -> None:
        info = self._run_scenario("activity_retry_crash")
        self.assertEqual(info["attempts"], [1, 2])
        self.assertEqual(len(info["worker_pids"]), 2)
        self.assertNotEqual(info["worker_pids"][0], info["worker_pids"][1])
        self.assertEqual(info["result"]["worker_pid"], info["worker_pids"][1])
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_STARTED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED"), 1)

    def test_inflight_activity_recovered_after_worker_sigkill(self) -> None:
        info = self._run_scenario("heartbeat_crash")
        self.assertEqual(info["attempts"], [1, 2])
        self.assertNotEqual(info["worker_pids"][0], info["worker_pids"][1])
        self.assertEqual(info["result"]["worker_pid"], info["worker_pids"][1])
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_SCHEDULED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_STARTED"), 1)
        self.assertEqual(info["event_types"].count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED"), 1)

    def test_dev_server_stop_start_clean_teardown(self) -> None:
        info = self._run_scenario("server_lifecycle")
        self.assertEqual(len(info["server_pids"]), 2)
        self.assertNotEqual(info["server_pids"][0], info["server_pids"][1])
        self.assertEqual(info["first_pid"], info["server_pids"][0])
        self.assertEqual(info["second_pid"], info["server_pids"][1])
        self.assertGreater(info["db_bytes"], 0)


if __name__ == "__main__":
    if "--scenario" in sys.argv or "--worker" in sys.argv:
        sys.exit(_child_main(sys.argv[1:]))
    unittest.main()
