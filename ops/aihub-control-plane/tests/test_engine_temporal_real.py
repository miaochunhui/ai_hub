"""Real Temporal integration test for the AIHub ExecutionEngine adapter.

When discovered by the system python3 unittest runner, this test spawns the
Temporal Python 3.12 venv (which has temporalio 1.38.0) to run this same file as a
child process against a real local Temporal dev server + SQLite DB. When executed
directly with the venv python and ``--child <workdir>``, it runs the full scenario:
idempotent submit, server-side dedup across engine instances, durable global
idempotency-key conflict, durable timer, approval signal approve/reject/conflict,
activity retry, cancel, deadline timeout, engine-level retry hook, worker/server
crash-restart + resume/recover, and post-restart approval replay/conflict with
durable decision recovery.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPORAL_BIN = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/bin/temporal"
)
TEMPORAL_PY = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/venv/bin/python"
)


class TemporalRealE2ETest(unittest.TestCase):
    @unittest.skipUnless(
        TEMPORAL_BIN.exists() and TEMPORAL_PY.exists(),
        "Temporal CLI / Python 3.12 venv not present on this host",
    )
    @unittest.skipIf(
        os.environ.get("AIHUB_SKIP_REAL_TEMPORAL") == "1",
        "AIHUB_SKIP_REAL_TEMPORAL=1 set",
    )
    def test_real_temporal_engine_e2e(self) -> None:
        workdir = tempfile.mkdtemp(prefix="aihub-engine-e2e-")
        proc = subprocess.run(
            [str(TEMPORAL_PY), str(pathlib.Path(__file__).resolve()), "--child", workdir],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"real Temporal e2e failed (workdir={workdir})\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("REAL_TEMPORAL_E2E_OK", proc.stdout)
        print(proc.stdout.strip())


def _run_child(workdir: str) -> int:
    import asyncio
    import json
    import socket
    import time
    import traceback

    if str(PACKAGE_ROOT) not in sys.path:
        sys.path.insert(0, str(PACKAGE_ROOT))
    from aihub_control_plane import temporal_engine as te
    from aihub_control_plane.engine import (
        ApprovalDecision,
        EngineConflictError,
        EngineNotFoundError,
        EngineValidationError,
        RetryPolicy,
        WorkflowSpec,
        compute_approval_digest,
    )

    def free_port() -> int:
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        return port

    def port_open(port: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            return False

    def wait_port(port: int, timeout: float = 30.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if port_open(port):
                return True
            time.sleep(0.2)
        return False

    def start_server(
        port: int, http_port: int, metrics_port: int, db_path: str, log_path: str
    ):
        log_handle = open(log_path, "ab")
        proc = subprocess.Popen(
            [
                str(TEMPORAL_BIN),
                "server",
                "start-dev",
                "--ip",
                "127.0.0.1",
                "--port",
                str(port),
                "--http-port",
                str(http_port),
                "--metrics-port",
                str(metrics_port),
                "--db-filename",
                db_path,
                "--headless",
                "--log-level",
                "error",
            ],
            stdout=log_handle,
            stderr=subprocess.STDOUT,
        )
        if not wait_port(port, 30.0):
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
            log_handle.close()
            raise RuntimeError(f"Temporal dev server did not open port {port}")
        return proc, log_handle

    def stop_server(proc, log_handle) -> None:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
        if log_handle is not None:
            try:
                log_handle.close()
            except Exception:
                pass

    attempt_counts: dict[str, int] = {}

    async def step_handler(payload: dict) -> dict:
        input_obj = payload["input"]
        mode = input_obj.get("mode", "echo")
        attempt = payload["attempt_id"]
        if mode == "echo":
            return {"echo": input_obj.get("value"), "attempt_id": attempt}
        if mode == "fail_twice":
            key = str(payload["workflow_id"]) + "::" + str(attempt)
            attempt_counts[key] = attempt_counts.get(key, 0) + 1
            if attempt_counts[key] <= 2:
                raise RuntimeError("transient-activity-failure")
            return {"ok": True, "activity_attempts": attempt_counts[key]}
        if mode == "long":
            await asyncio.sleep(30)
            return {"done": True}
        if mode == "fail_first_attempt":
            if attempt == "a1":
                raise RuntimeError("terminal-attempt-failure")
            return {"retried": True, "attempt_id": attempt}
        raise RuntimeError("unknown mode " + str(mode))

    ports: list[int] = []
    while len(ports) < 3:
        candidate = free_port()
        if candidate not in ports:
            ports.append(candidate)
    port, http_port, metrics_port = ports
    address = f"127.0.0.1:{port}"
    task_queue = "aihub-engine-e2e"
    prefix = "aihub-e2e"
    db_path = os.path.join(workdir, "temporal.db")

    server_proc = None
    log_handle = None
    engines: list[object] = []
    workers: list[object] = []
    checks: dict[str, bool] = {}
    try:
        server_proc, log_handle = start_server(
            port, http_port, metrics_port, db_path, os.path.join(workdir, "server-first.log")
        )
        checks["server_started"] = True
        engine = te.TemporalExecutionEngine.connect(
            address, task_queue=task_queue, workflow_id_prefix=prefix
        )
        engines.append(engine)
        worker = engine.start_worker(step_handler)
        workers.append(worker)

        # 1. idempotent echo workflow
        spec_echo = WorkflowSpec(
            workflow_id="wf-echo",
            attempt_id="a1",
            input={"mode": "echo", "value": "hello"},
            idempotency_key="ik-wf-echo-a1",
            task_queue=task_queue,
        )
        first = engine.submit_workflow(spec_echo)
        assert not first.deduplicated, first
        echo_run_id = first.record.execution_id
        second = engine.submit_workflow(spec_echo)
        assert second.deduplicated, second
        assert second.record.execution_id == echo_run_id, second
        done_echo = engine.await_result("wf-echo", "a1", timeout_s=15.0)
        assert done_echo.status == "completed", done_echo
        assert done_echo.result == {"echo": "hello", "attempt_id": "a1"}, done_echo.result
        checks["echo_idempotent"] = True

        # 2. server-side idempotency across a fresh engine instance + conflict detection
        engine2 = te.TemporalExecutionEngine.connect(
            address, task_queue=task_queue, workflow_id_prefix=prefix
        )
        engines.append(engine2)
        again = engine2.submit_workflow(spec_echo)
        assert again.deduplicated, again
        assert again.record.execution_id == echo_run_id, again
        try:
            engine2.submit_workflow(
                WorkflowSpec(
                    workflow_id="wf-echo",
                    attempt_id="a1",
                    input={"mode": "echo", "value": "mutated"},
                    idempotency_key="ik-wf-echo-mutated",
                    task_queue=task_queue,
                )
            )
            raise AssertionError("expected EngineConflictError for mutated resubmission")
        except EngineConflictError:
            pass
        # durable global idempotency-key conflict: same key, different
        # workflow_id/attempt_id must be rejected by the claim workflow
        for other_wf, other_attempt in (("wf-echo-other", "a1"), ("wf-echo", "a2")):
            try:
                engine2.submit_workflow(
                    WorkflowSpec(
                        workflow_id=other_wf,
                        attempt_id=other_attempt,
                        input={"mode": "echo", "value": "other"},
                        idempotency_key="ik-wf-echo-a1",
                        task_queue=task_queue,
                    )
                )
                raise AssertionError("expected EngineConflictError for idempotency key reuse")
            except EngineConflictError:
                pass
            try:
                engine2.query(other_wf, other_attempt)
                raise AssertionError("conflicting idempotency key must not start a workflow")
            except EngineNotFoundError:
                pass
        checks["server_side_idempotency"] = True

        # 3. durable workflow timer + standalone durable timer
        spec_timer = WorkflowSpec(
            workflow_id="wf-timer",
            attempt_id="a1",
            input={"mode": "echo", "value": "timed"},
            idempotency_key="ik-wf-timer-a1",
            task_queue=task_queue,
            timer_seconds=1.0,
        )
        t0 = time.monotonic()
        engine.submit_workflow(spec_timer)
        time.sleep(0.2)
        mid = engine.query("wf-timer", "a1")
        assert mid.status == "running" and mid.phase == "timer", mid
        done_timer = engine.await_result("wf-timer", "a1", timeout_s=15.0)
        elapsed = time.monotonic() - t0
        assert done_timer.status == "completed", done_timer
        assert done_timer.result == {"echo": "timed", "attempt_id": "a1"}, done_timer.result
        assert elapsed >= 0.8, elapsed
        standalone = engine.start_timer("e2e-timer-1", 1.0)
        assert standalone.state == "pending", standalone
        t1 = time.monotonic()
        fired = engine.await_timer("e2e-timer-1", timeout_s=15.0)
        assert fired.state == "fired", fired
        assert time.monotonic() - t1 >= 0.8, "standalone timer fired too early"
        assert engine.start_timer("e2e-timer-1", 1.0).state == "fired"
        try:
            engine.start_timer("e2e-timer-1", 2.0)
            raise AssertionError("expected EngineConflictError for different timer duration")
        except EngineConflictError:
            pass
        checks["durable_timers"] = True

        # 4. approval signals: approve, reject, duplicate/conflict handling
        approve_input = {"mode": "echo", "value": "approved"}
        approve_digest = compute_approval_digest("wf-approve", "a1", approve_input)
        spec_approve = WorkflowSpec(
            workflow_id="wf-approve",
            attempt_id="a1",
            input=approve_input,
            idempotency_key="ik-wf-approve-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-1",
            approval_digest=approve_digest,
        )
        engine.submit_workflow(spec_approve)
        waiting = engine.query("wf-approve", "a1")
        assert waiting.status == "waiting_approval", waiting
        try:
            engine.signal_approval(
                "wf-approve",
                "a1",
                ApprovalDecision(
                    approval_key="ap-1",
                    decision="approved",
                    actor_id="operator",
                    action_fingerprint="sha256:" + "0" * 64,
                ),
            )
            raise AssertionError("expected EngineValidationError for wrong approval digest")
        except EngineValidationError:
            pass
        approve_decision = ApprovalDecision(
            approval_key="ap-1",
            decision="approved",
            actor_id="operator",
            action_fingerprint=approve_digest,
            reason="e2e approval",
        )
        engine.signal_approval("wf-approve", "a1", approve_decision)
        done_approve = engine.await_result("wf-approve", "a1", timeout_s=15.0)
        assert done_approve.status == "completed", done_approve
        assert done_approve.result == {"echo": "approved", "attempt_id": "a1"}, done_approve.result
        engine.signal_approval("wf-approve", "a1", approve_decision)
        reject_input = {"mode": "echo", "value": "rejected"}
        reject_digest = compute_approval_digest("wf-reject", "a1", reject_input)
        spec_reject = WorkflowSpec(
            workflow_id="wf-reject",
            attempt_id="a1",
            input=reject_input,
            idempotency_key="ik-wf-reject-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-2",
            approval_digest=reject_digest,
        )
        engine.submit_workflow(spec_reject)
        reject_decision = ApprovalDecision(
            approval_key="ap-2",
            decision="rejected",
            actor_id="operator",
            action_fingerprint=reject_digest,
            reason="e2e rejection",
        )
        engine.signal_approval("wf-reject", "a1", reject_decision)
        done_reject = engine.await_result("wf-reject", "a1", timeout_s=15.0)
        assert done_reject.status == "failed", done_reject
        assert "approval_rejected" in (done_reject.error or ""), done_reject.error
        conflict_input = {"mode": "echo", "value": "conflict"}
        conflict_digest = compute_approval_digest("wf-conflict", "a1", conflict_input)
        spec_conflict = WorkflowSpec(
            workflow_id="wf-conflict",
            attempt_id="a1",
            input=conflict_input,
            idempotency_key="ik-wf-conflict-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-3",
            approval_digest=conflict_digest,
        )
        engine.submit_workflow(spec_conflict)
        engine.signal_approval(
            "wf-conflict",
            "a1",
            ApprovalDecision(
                approval_key="ap-3",
                decision="approved",
                actor_id="operator",
                action_fingerprint=conflict_digest,
                reason="first",
            ),
        )
        try:
            engine.signal_approval(
                "wf-conflict",
                "a1",
                ApprovalDecision(
                    approval_key="ap-3",
                    decision="rejected",
                    actor_id="operator",
                    action_fingerprint=conflict_digest,
                    reason="conflicting",
                ),
            )
            raise AssertionError("expected EngineConflictError for conflicting approval")
        except EngineConflictError:
            pass
        done_conflict = engine.await_result("wf-conflict", "a1", timeout_s=15.0)
        assert done_conflict.status == "completed", done_conflict
        checks["approval_signals"] = True

        # 5. durable activity retry inside one workflow
        spec_activity_retry = WorkflowSpec(
            workflow_id="wf-retry-activity",
            attempt_id="a1",
            input={"mode": "fail_twice"},
            idempotency_key="ik-wf-retry-activity-a1",
            task_queue=task_queue,
            retry_policy=RetryPolicy(
                max_attempts=3, initial_interval_s=0.1, backoff_coefficient=1.0, max_interval_s=1.0
            ),
        )
        engine.submit_workflow(spec_activity_retry)
        done_activity_retry = engine.await_result("wf-retry-activity", "a1", timeout_s=20.0)
        assert done_activity_retry.status == "completed", done_activity_retry
        assert done_activity_retry.result == {"ok": True, "activity_attempts": 3}, (
            done_activity_retry.result
        )
        checks["activity_retry"] = True

        # 6. cancellation
        spec_cancel = WorkflowSpec(
            workflow_id="wf-cancel",
            attempt_id="a1",
            input={"mode": "long"},
            idempotency_key="ik-wf-cancel-a1",
            task_queue=task_queue,
        )
        engine.submit_workflow(spec_cancel)
        time.sleep(0.5)
        cancel_result = engine.cancel("wf-cancel", "a1", reason="e2e cancel")
        assert cancel_result.accepted, cancel_result
        assert not cancel_result.already_terminal, cancel_result
        done_cancel = engine.await_result("wf-cancel", "a1", timeout_s=15.0)
        assert done_cancel.status == "canceled", done_cancel
        checks["cancel"] = True

        # 7. execution deadline while waiting for approval => timed_out
        deadline_input = {"mode": "echo", "value": "deadline"}
        deadline_digest = compute_approval_digest("wf-deadline", "a1", deadline_input)
        spec_deadline = WorkflowSpec(
            workflow_id="wf-deadline",
            attempt_id="a1",
            input=deadline_input,
            idempotency_key="ik-wf-deadline-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-dead",
            approval_digest=deadline_digest,
            deadline_seconds=0.8,
        )
        engine.submit_workflow(spec_deadline)
        done_deadline = engine.await_result("wf-deadline", "a1", timeout_s=15.0)
        assert done_deadline.status == "timed_out", done_deadline
        checks["deadline_timeout"] = True

        # 8. engine-level retry hook mints a new attempt with a new workflow id/key
        spec_attempt_retry = WorkflowSpec(
            workflow_id="wf-retry-attempt",
            attempt_id="a1",
            input={"mode": "fail_first_attempt"},
            idempotency_key="ik-wf-retry-attempt-a1",
            task_queue=task_queue,
            retry_policy=RetryPolicy(
                max_attempts=1, initial_interval_s=0.05, backoff_coefficient=1.0, max_interval_s=0.1
            ),
        )
        engine.submit_workflow(spec_attempt_retry)
        failed_attempt = engine.await_result("wf-retry-attempt", "a1", timeout_s=15.0)
        assert failed_attempt.status == "failed", failed_attempt
        assert "terminal-attempt-failure" in (failed_attempt.error or ""), failed_attempt.error
        retried = engine.retry("wf-retry-attempt", "a1", reason="e2e retry", max_attempts=3)
        assert not retried.deduplicated, retried
        assert retried.record.attempt_id == "a1.r1", retried
        dup_retry = engine.retry("wf-retry-attempt", "a1", reason="e2e retry", max_attempts=3)
        assert dup_retry.deduplicated, dup_retry
        assert dup_retry.record.execution_id == retried.record.execution_id, dup_retry
        done_attempt = engine.await_result("wf-retry-attempt", "a1.r1", timeout_s=15.0)
        assert done_attempt.status == "completed", done_attempt
        assert done_attempt.result == {"retried": True, "attempt_id": "a1.r1"}, done_attempt.result
        checks["attempt_retry_hook"] = True

        # 9. crash/restart: worker stops, server stops, same SQLite DB restarts,
        #    new engine instance resumes/recover and completes the waiting workflow.
        recover_input = {"mode": "echo", "value": "recovered"}
        recover_digest = compute_approval_digest("wf-recover", "a1", recover_input)
        spec_recover = WorkflowSpec(
            workflow_id="wf-recover",
            attempt_id="a1",
            input=recover_input,
            idempotency_key="ik-wf-recover-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-rec",
            approval_digest=recover_digest,
        )
        rec_submitted = engine.submit_workflow(spec_recover)
        recover_run_id = rec_submitted.record.execution_id
        assert engine.query("wf-recover", "a1").status == "waiting_approval"
        live_input = {"mode": "echo", "value": "conflict-live"}
        live_digest = compute_approval_digest("wf-conflict-live", "a1", live_input)
        spec_live = WorkflowSpec(
            workflow_id="wf-conflict-live",
            attempt_id="a1",
            input=live_input,
            idempotency_key="ik-wf-conflict-live-a1",
            task_queue=task_queue,
            timer_seconds=20.0,
            approval_required=True,
            approval_key="ap-live",
            approval_digest=live_digest,
        )
        engine.submit_workflow(spec_live)
        live_decision = ApprovalDecision(
            approval_key="ap-live",
            decision="approved",
            actor_id="operator",
            action_fingerprint=live_digest,
            reason="approved before restart",
        )
        engine.signal_approval("wf-conflict-live", "a1", live_decision)
        live_record = engine.query("wf-conflict-live", "a1")
        assert live_record.status == "running" and live_record.phase == "timer", live_record
        worker.stop()
        workers.clear()
        stop_server(server_proc, log_handle)
        server_proc = None
        log_handle = None
        assert not port_open(port), "Temporal server did not stop"
        server_proc, log_handle = start_server(
            port, http_port, metrics_port, db_path, os.path.join(workdir, "server-second.log")
        )
        engine_new = te.TemporalExecutionEngine.connect(
            address, task_queue=task_queue, workflow_id_prefix=prefix
        )
        engines.append(engine_new)
        worker_new = engine_new.start_worker(step_handler)
        workers.append(worker_new)
        resumed = engine_new.resume("wf-recover", "a1")
        assert resumed.deduplicated, resumed
        assert resumed.record.execution_id == recover_run_id, resumed
        assert resumed.record.status == "waiting_approval", resumed
        report = engine_new.recover(prefix="wf-recover")
        assert {r.workflow_id for r in report.recovered} == {"wf-recover"}, report
        engine_new.signal_approval(
            "wf-recover",
            "a1",
            ApprovalDecision(
                approval_key="ap-rec",
                decision="approved",
                actor_id="operator",
                action_fingerprint=recover_digest,
                reason="after restart",
            ),
        )
        done_recover = engine_new.await_result("wf-recover", "a1", timeout_s=15.0)
        assert done_recover.status == "completed", done_recover
        assert done_recover.result == {"echo": "recovered", "attempt_id": "a1"}, (
            done_recover.result
        )
        assert done_recover.execution_id == recover_run_id, done_recover
        persisted_echo = engine_new.query("wf-echo", "a1")
        assert persisted_echo.status == "completed", persisted_echo
        assert persisted_echo.result == {"echo": "hello", "attempt_id": "a1"}, (
            persisted_echo.result
        )
        # durable global idempotency claim survives the SQLite server restart
        try:
            engine_new.submit_workflow(
                WorkflowSpec(
                    workflow_id="wf-after-restart",
                    attempt_id="a1",
                    input={"mode": "echo", "value": "new"},
                    idempotency_key="ik-wf-echo-a1",
                    task_queue=task_queue,
                )
            )
            raise AssertionError("expected durable idempotency key conflict after restart")
        except EngineConflictError:
            pass
        try:
            engine_new.query("wf-after-restart", "a1")
            raise AssertionError("conflicting key after restart must not start a workflow")
        except EngineNotFoundError:
            pass
        revived = engine_new.submit_workflow(spec_echo)
        assert revived.deduplicated, revived
        assert revived.record.execution_id == echo_run_id, revived
        # completed approval workflow: decision recovered from durable result envelope
        persisted_approve = engine_new.query("wf-approve", "a1")
        assert persisted_approve.status == "completed", persisted_approve
        assert persisted_approve.approval_decision == "approved", persisted_approve
        assert persisted_approve.result == {"echo": "approved", "attempt_id": "a1"}, (
            persisted_approve.result
        )
        replay_approve = engine_new.signal_approval("wf-approve", "a1", approve_decision)
        assert replay_approve.status == "completed", replay_approve
        assert replay_approve.approval_decision == "approved", replay_approve
        try:
            engine_new.signal_approval(
                "wf-approve",
                "a1",
                ApprovalDecision(
                    approval_key="ap-1",
                    decision="rejected",
                    actor_id="operator",
                    action_fingerprint=approve_digest,
                    reason="conflict after restart",
                ),
            )
            raise AssertionError("expected EngineConflictError for conflicting replay after restart")
        except EngineConflictError:
            pass
        # rejected approval workflow: decision recovered from failure details
        persisted_reject = engine_new.query("wf-reject", "a1")
        assert persisted_reject.status == "failed", persisted_reject
        assert persisted_reject.approval_decision == "rejected", persisted_reject
        replay_reject = engine_new.signal_approval("wf-reject", "a1", reject_decision)
        assert replay_reject.status == "failed", replay_reject
        assert replay_reject.approval_decision == "rejected", replay_reject
        try:
            engine_new.signal_approval(
                "wf-reject",
                "a1",
                ApprovalDecision(
                    approval_key="ap-2",
                    decision="approved",
                    actor_id="operator",
                    action_fingerprint=reject_digest,
                    reason="conflict after restart",
                ),
            )
            raise AssertionError("expected EngineConflictError for conflicting rejected replay")
        except EngineConflictError:
            pass
        # same-decision replay while running, then a post-approval conflicting
        # signal from a fresh engine must fail the real workflow closed
        live_replay = engine_new.signal_approval("wf-conflict-live", "a1", live_decision)
        assert live_replay.status == "running", live_replay
        assert live_replay.approval_decision == "approved", live_replay
        engine_conflict = te.TemporalExecutionEngine.connect(
            address, task_queue=task_queue, workflow_id_prefix=prefix
        )
        engines.append(engine_conflict)
        try:
            engine_conflict.signal_approval(
                "wf-conflict-live",
                "a1",
                ApprovalDecision(
                    approval_key="ap-live",
                    decision="rejected",
                    actor_id="operator",
                    action_fingerprint=live_digest,
                    reason="post-approval conflict",
                ),
            )
            raise AssertionError("expected EngineConflictError for post-approval conflict")
        except EngineConflictError:
            pass
        done_live = engine_conflict.await_result("wf-conflict-live", "a1", timeout_s=15.0)
        assert done_live.status == "failed", done_live
        assert "approval_conflict" in (done_live.error or ""), done_live.error
        assert done_live.approval_decision == "approved", done_live
        durable_live = engine_new.query("wf-conflict-live", "a1")
        assert durable_live.status == "failed", durable_live
        assert durable_live.approval_decision == "approved", durable_live
        # post-approval conflict while the activity is running also fails closed
        act_input = {"mode": "long"}
        act_digest = compute_approval_digest("wf-conflict-activity", "a1", act_input)
        spec_act_conflict = WorkflowSpec(
            workflow_id="wf-conflict-activity",
            attempt_id="a1",
            input=act_input,
            idempotency_key="ik-wf-conflict-activity-a1",
            task_queue=task_queue,
            approval_required=True,
            approval_key="ap-act",
            approval_digest=act_digest,
        )
        engine_new.submit_workflow(spec_act_conflict)
        act_approved = ApprovalDecision(
            approval_key="ap-act",
            decision="approved",
            actor_id="operator",
            action_fingerprint=act_digest,
            reason="approved before activity conflict",
        )
        engine_new.signal_approval("wf-conflict-activity", "a1", act_approved)
        time.sleep(0.5)
        act_record = engine_new.query("wf-conflict-activity", "a1")
        assert act_record.status == "running" and act_record.phase == "executing", act_record
        engine_conflict_act = te.TemporalExecutionEngine.connect(
            address, task_queue=task_queue, workflow_id_prefix=prefix
        )
        engines.append(engine_conflict_act)
        try:
            engine_conflict_act.signal_approval(
                "wf-conflict-activity",
                "a1",
                ApprovalDecision(
                    approval_key="ap-act",
                    decision="rejected",
                    actor_id="operator",
                    action_fingerprint=act_digest,
                    reason="activity conflict",
                ),
            )
            raise AssertionError("expected EngineConflictError for activity conflict")
        except EngineConflictError:
            pass
        done_act = engine_conflict_act.await_result(
            "wf-conflict-activity", "a1", timeout_s=15.0
        )
        assert done_act.status == "failed", done_act
        assert "approval_conflict" in (done_act.error or ""), done_act.error
        assert done_act.approval_decision == "approved", done_act
        checks["approval_restart_replay_conflict"] = True
        checks["durable_global_idempotency_key"] = True
        checks["crash_restart_resume_recover"] = True

        result = {
            "ok": True,
            "checks": checks,
            "temporal_cli": str(TEMPORAL_BIN),
            "temporal_python": str(TEMPORAL_PY),
            "db_path": db_path,
            "db_bytes": os.path.getsize(db_path),
            "workdir": workdir,
        }
        with open(os.path.join(workdir, "result.json"), "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, sort_keys=True)
        print(json.dumps(result, sort_keys=True))
        print("REAL_TEMPORAL_E2E_OK")
        return 0
    except BaseException:
        traceback.print_exc()
        return 1
    finally:
        for worker_obj in list(workers):
            try:
                worker_obj.stop()
            except Exception:
                pass
        workers.clear()
        for engine_obj in list(engines):
            try:
                engine_obj.close()
            except Exception:
                pass
        engines.clear()
        stop_server(server_proc, log_handle)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--child":
        sys.exit(_run_child(sys.argv[2]))
    unittest.main()
