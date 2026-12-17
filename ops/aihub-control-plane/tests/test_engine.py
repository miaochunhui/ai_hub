"""Tests for the AIHub ExecutionEngine SPI and in-memory reference engine (stdlib only)."""
from __future__ import annotations

import ast
import json
import pathlib
import subprocess
import sys
import unittest

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane.engine import (
    EXECUTION_ENGINE_SPI_VERSION,
    ApprovalDecision,
    EngineConflictError,
    EngineNotFoundError,
    EngineStateError,
    EngineTimeoutError,
    EngineValidationError,
    ExecutionEngine,
    ExecutionRecord,
    InMemoryExecutionEngine,
    RetryPolicy,
    TimerRecord,
    WorkflowSpec,
    attempt_index,
    compute_approval_digest,
    derive_retry_spec,
    next_attempt_id,
)


def _spec(**overrides) -> WorkflowSpec:
    data = {
        "workflow_id": "wf-1",
        "attempt_id": "a1",
        "input": {"task": "echo"},
        "idempotency_key": "ik-wf-1-a1",
    }
    data.update(overrides)
    return WorkflowSpec(**data)


def _approval_spec(workflow_id: str = "wf-approve", attempt_id: str = "a1", **overrides) -> WorkflowSpec:
    input_obj = overrides.pop("input", {"task": "guarded"})
    digest = compute_approval_digest(workflow_id, attempt_id, input_obj)
    data = {
        "workflow_id": workflow_id,
        "attempt_id": attempt_id,
        "input": input_obj,
        "idempotency_key": f"ik-{workflow_id}-{attempt_id}",
        "approval_required": True,
        "approval_key": "approval-1",
        "approval_digest": digest,
    }
    data.update(overrides)
    return WorkflowSpec(**data)


def _decision(spec: WorkflowSpec, decision: str = "approved", **overrides) -> ApprovalDecision:
    data = {
        "approval_key": spec.approval_key,
        "decision": decision,
        "actor_id": "operator-1",
        "action_fingerprint": spec.approval_digest,
        "reason": "unit test",
    }
    data.update(overrides)
    return ApprovalDecision(**data)


class SpecAndRecordTests(unittest.TestCase):
    def test_spec_validation_and_roundtrip(self) -> None:
        spec = _spec(timer_seconds=2.5, deadline_seconds=10.0, retry_policy=RetryPolicy(max_attempts=3))
        self.assertEqual(spec.schema_version, EXECUTION_ENGINE_SPI_VERSION)
        self.assertTrue(spec.fingerprint.startswith("sha256:"))
        roundtrip = WorkflowSpec.from_dict(spec.to_dict())
        self.assertEqual(roundtrip.fingerprint, spec.fingerprint)
        self.assertEqual(roundtrip.retry_policy.max_attempts, 3)
        self.assertNotEqual(spec.fingerprint, _spec(timer_seconds=2.6).fingerprint)

    def test_spec_fail_closed_validation(self) -> None:
        with self.assertRaises(EngineValidationError):
            _spec(workflow_id="")
        with self.assertRaises(EngineValidationError):
            _spec(timer_seconds=0)
        with self.assertRaises(EngineValidationError):
            _spec(approval_required=True)
        with self.assertRaises(EngineValidationError):
            _spec(approval_key="k")
        with self.assertRaises(EngineValidationError):
            _spec(approval_digest="sha256:" + "a" * 64)
        with self.assertRaises(EngineValidationError):
            _spec(input={"bad": object()})
        with self.assertRaises(EngineValidationError):
            _spec(retry_policy=RetryPolicy(max_attempts=0))
        with self.assertRaises(EngineValidationError):
            _spec(retry_policy=RetryPolicy(initial_interval_s=5.0, max_interval_s=1.0))
        with self.assertRaises(EngineValidationError):
            WorkflowSpec.from_dict({"workflow_id": "wf"})
        with self.assertRaises(EngineValidationError):
            _spec(workflow_id="wf", schema_version="wrong")

    def test_approval_decision_and_timer_validation(self) -> None:
        spec = _approval_spec()
        decision = _decision(spec)
        self.assertEqual(decision.decision, "approved")
        with self.assertRaises(EngineValidationError):
            _decision(spec, decision="maybe")
        with self.assertRaises(EngineValidationError):
            _decision(spec, action_fingerprint="not-a-fingerprint")
        timer = TimerRecord(
            timer_id="t1",
            duration_s=1.0,
            state="pending",
            created_at_unix_s=0.0,
            due_at_unix_s=1.0,
        )
        self.assertFalse(timer.is_terminal)
        with self.assertRaises(EngineValidationError):
            TimerRecord(
                timer_id="t1",
                duration_s=1.0,
                state="bogus",
                created_at_unix_s=0.0,
                due_at_unix_s=1.0,
            )

    def test_record_roundtrip(self) -> None:
        record = ExecutionRecord(
            workflow_id="wf-1",
            attempt_id="a1",
            execution_id="exec-1",
            status="completed",
            phase="completed",
            result={"ok": True},
            submitted_at_unix_s=1.0,
            updated_at_unix_s=2.0,
        )
        self.assertTrue(record.is_terminal)
        self.assertEqual(ExecutionRecord.from_dict(record.to_dict()), record)
        with self.assertRaises(EngineValidationError):
            ExecutionRecord(workflow_id="wf", attempt_id="a1", execution_id="e", status="bogus")

    def test_retry_helpers_are_deterministic(self) -> None:
        self.assertEqual(next_attempt_id("a1"), "a1.r1")
        self.assertEqual(next_attempt_id("a1.r1"), "a1.r2")
        self.assertEqual(next_attempt_id("a1.r9"), "a1.r10")
        self.assertEqual(attempt_index("a1"), 1)
        self.assertEqual(attempt_index("a1.r1"), 2)
        self.assertEqual(attempt_index("a1.r10"), 11)
        previous = _spec()
        derived = derive_retry_spec(previous, new_attempt_id="a1.r1", reason="retry reason")
        self.assertNotEqual(derived.idempotency_key, previous.idempotency_key)
        self.assertEqual(derived.metadata["retry_of"], "a1")
        self.assertEqual(derived.metadata["retry_reason"], "retry reason")
        again = derive_retry_spec(previous, new_attempt_id="a1.r1", reason="retry reason")
        self.assertEqual(derived.fingerprint, again.fingerprint)


class InMemoryEngineTests(unittest.TestCase):
    def test_is_execution_engine_and_capabilities(self) -> None:
        engine = InMemoryExecutionEngine()
        self.assertIsInstance(engine, ExecutionEngine)
        caps = engine.capabilities
        self.assertEqual(caps.engine_name, "in-memory-reference")
        self.assertFalse(caps.durable)
        self.assertTrue(caps.supports_approval_signals)
        self.assertTrue(caps.supports_timers)
        self.assertTrue(caps.supports_cancel)
        self.assertTrue(caps.supports_retry)
        self.assertTrue(caps.supports_resume)
        self.assertTrue(caps.supports_recovery)

    def test_idempotent_submit_and_conflicts(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec()
        first = engine.submit_workflow(spec)
        self.assertFalse(first.deduplicated)
        self.assertEqual(first.record.status, "running")
        self.assertEqual(first.record.phase, "executing")
        second = engine.submit_workflow(spec)
        self.assertTrue(second.deduplicated)
        self.assertEqual(second.record.execution_id, first.record.execution_id)
        self.assertEqual(engine.start_workflow(spec).deduplicated, True)
        # same (workflow_id, attempt_id) with different spec => hard conflict
        with self.assertRaises(EngineConflictError):
            engine.submit_workflow(_spec(input={"task": "different"}))
        # same idempotency_key used for a different submission => hard conflict
        with self.assertRaises(EngineConflictError):
            engine.submit_workflow(_spec(workflow_id="wf-2", attempt_id="a1", idempotency_key=spec.idempotency_key))
        self.assertEqual(len(engine.list_executions()), 1)

    def test_workflow_timer_and_completion_gate(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec(timer_seconds=5.0)
        record = engine.submit_workflow(spec).record
        self.assertEqual(record.status, "running")
        self.assertEqual(record.phase, "timer")
        self.assertFalse(record.timer_fired)
        with self.assertRaises(EngineStateError):
            engine.complete_workflow("wf-1", "a1", {"ok": True})
        with self.assertRaises(EngineTimeoutError):
            engine.await_result("wf-1", "a1", timeout_s=1.0)
        engine.advance(4.9)
        self.assertEqual(engine.query("wf-1", "a1").phase, "timer")
        engine.advance(0.1)
        current = engine.query("wf-1", "a1")
        self.assertEqual(current.phase, "executing")
        self.assertTrue(current.timer_fired)
        completed = engine.complete_workflow("wf-1", "a1", {"echo": "ok"})
        self.assertEqual(completed.status, "completed")
        self.assertEqual(completed.result, {"echo": "ok"})
        self.assertIs(engine.await_result("wf-1", "a1"), completed)
        with self.assertRaises(EngineStateError):
            engine.complete_workflow("wf-1", "a1", {"echo": "again"})

    def test_deadline_expires_even_while_waiting_approval(self) -> None:
        engine = InMemoryExecutionEngine(now=10.0)
        spec = _approval_spec(deadline_seconds=2.0)
        record = engine.submit_workflow(spec).record
        self.assertEqual(record.status, "waiting_approval")
        engine.advance(2.0)
        expired = engine.query(spec.workflow_id, spec.attempt_id)
        self.assertEqual(expired.status, "timed_out")
        self.assertEqual(expired.error, "deadline_exceeded")
        with self.assertRaises(EngineStateError):
            engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec))
        result = engine.cancel(spec.workflow_id, spec.attempt_id)
        self.assertFalse(result.accepted)
        self.assertTrue(result.already_terminal)

    def test_approval_approve_then_timer(self) -> None:
        engine = InMemoryExecutionEngine()
        plain = _spec()
        engine.submit_workflow(plain)
        spec = _approval_spec(timer_seconds=3.0)
        record = engine.submit_workflow(spec).record
        self.assertEqual(record.status, "waiting_approval")
        with self.assertRaises(EngineStateError):
            engine.complete_workflow(spec.workflow_id, spec.attempt_id, {"ok": True})
        # wrong key / wrong digest / wrong approval class fail closed
        with self.assertRaises(EngineValidationError):
            engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec, approval_key="other"))
        with self.assertRaises(EngineValidationError):
            engine.signal_approval(
                spec.workflow_id,
                spec.attempt_id,
                _decision(spec, action_fingerprint="sha256:" + "b" * 64),
            )
        with self.assertRaises(EngineValidationError):
            engine.signal_approval(plain.workflow_id, plain.attempt_id, _decision(spec))
        approved = engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec))
        self.assertEqual(approved.status, "running")
        self.assertEqual(approved.phase, "timer")
        self.assertEqual(approved.approval_decision, "approved")
        # duplicate identical approval is a no-op
        duplicate = engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec))
        self.assertEqual(duplicate, approved)
        # conflicting decision is rejected
        with self.assertRaises(EngineConflictError):
            engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec, decision="rejected"))
        engine.advance(3.0)
        done = engine.complete_workflow(spec.workflow_id, spec.attempt_id, {"ok": True})
        self.assertEqual(done.status, "completed")

    def test_approval_reject_is_terminal_and_idempotent(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _approval_spec()
        engine.submit_workflow(spec)
        rejected = engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec, decision="rejected"))
        self.assertEqual(rejected.status, "failed")
        self.assertEqual(rejected.error, "approval_rejected")
        self.assertEqual(rejected.approval_decision, "rejected")
        again = engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec, decision="rejected"))
        self.assertEqual(again, rejected)
        with self.assertRaises(EngineConflictError):
            engine.signal_approval(spec.workflow_id, spec.attempt_id, _decision(spec, decision="approved"))
        # a rejected attempt is terminal, but a retry mints a new attempt that must
        # wait for a fresh approval decision (no auto-dispatch)
        retried = engine.retry(spec.workflow_id, spec.attempt_id)
        self.assertEqual(retried.record.attempt_id, "a1.r1")
        self.assertEqual(retried.record.status, "waiting_approval")
        with self.assertRaises(EngineStateError):
            engine.complete_workflow(spec.workflow_id, "a1.r1", {"ok": True})

    def test_cancel_and_terminal_errors(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec()
        engine.submit_workflow(spec)
        first = engine.cancel(spec.workflow_id, spec.attempt_id, reason="deadline policy")
        self.assertTrue(first.accepted)
        self.assertFalse(first.already_terminal)
        self.assertEqual(first.record.status, "canceled")
        self.assertTrue(first.record.cancellation_requested)
        self.assertEqual(first.record.error, "canceled: deadline policy")
        second = engine.cancel(spec.workflow_id, spec.attempt_id, reason="again")
        self.assertFalse(second.accepted)
        self.assertTrue(second.already_terminal)
        self.assertEqual(second.record.status, "canceled")
        with self.assertRaises(EngineNotFoundError):
            engine.query("missing", "a1")
        with self.assertRaises(EngineNotFoundError):
            engine.await_result("missing", "a1")
        with self.assertRaises(EngineNotFoundError):
            engine.cancel("missing", "a1")
        with self.assertRaises(EngineNotFoundError):
            engine.signal_approval("missing", "a1", _decision(_approval_spec()))

    def test_retry_hook_mints_new_attempt_and_key(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec()
        engine.submit_workflow(spec)
        with self.assertRaises(EngineStateError):
            engine.retry(spec.workflow_id, spec.attempt_id)
        engine.fail_workflow(spec.workflow_id, spec.attempt_id, "activity_failed")
        retried = engine.retry(spec.workflow_id, spec.attempt_id, reason="transient", max_attempts=3)
        self.assertFalse(retried.deduplicated)
        new_record = retried.record
        self.assertEqual(new_record.attempt_id, "a1.r1")
        self.assertEqual(new_record.status, "running")
        self.assertNotEqual(new_record.submission_fingerprint, spec.fingerprint)
        duplicate = engine.retry(spec.workflow_id, spec.attempt_id, reason="transient", max_attempts=3)
        self.assertTrue(duplicate.deduplicated)
        self.assertEqual(duplicate.record.execution_id, new_record.execution_id)
        # retry cap enforced before creating a new attempt
        with self.assertRaises(EngineStateError):
            engine.retry(spec.workflow_id, spec.attempt_id, reason="transient", max_attempts=1)
        # completed attempts are not retryable
        engine.complete_workflow(spec.workflow_id, "a1.r1", {"ok": True})
        with self.assertRaises(EngineStateError):
            engine.retry(spec.workflow_id, "a1.r1")
        # explicit retry spec validation fails closed on wrong workflow/attempt id
        with self.assertRaises(EngineValidationError):
            engine.retry(spec.workflow_id, "a1", spec=_spec(attempt_id="a1"))
        with self.assertRaises(EngineValidationError):
            engine.retry(spec.workflow_id, "a1", spec=_spec(workflow_id="other", attempt_id="a2"))

    def test_explicit_retry_spec_path(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec(deadline_seconds=1.0)
        engine.submit_workflow(spec)
        engine.advance(1.0)
        self.assertEqual(engine.query("wf-1", "a1").status, "timed_out")
        explicit = _spec(attempt_id="manual-2", idempotency_key="ik-manual-2", metadata={"retry": "manual"})
        result = engine.retry("wf-1", "a1", spec=explicit, max_attempts=3)
        self.assertEqual(result.record.attempt_id, "manual-2")
        self.assertEqual(result.record.status, "running")
        duplicate = engine.retry("wf-1", "a1", spec=explicit, max_attempts=3)
        self.assertTrue(duplicate.deduplicated)
        with self.assertRaises(EngineStateError):
            too_many = _spec(attempt_id="a1.r5", idempotency_key="ik-manual-5")
            engine.retry("wf-1", "a1", spec=too_many, max_attempts=3)

    def test_standalone_timer_idempotent_and_fires(self) -> None:
        engine = InMemoryExecutionEngine()
        timer = engine.start_timer("timer-1", 5.0)
        self.assertEqual(timer.state, "pending")
        self.assertEqual(timer.due_at_unix_s, 5.0)
        self.assertEqual(engine.start_timer("timer-1", 5.0), timer)
        with self.assertRaises(EngineConflictError):
            engine.start_timer("timer-1", 6.0)
        with self.assertRaises(EngineTimeoutError):
            engine.await_timer("timer-1", timeout_s=1.0)
        engine.advance(5.0)
        fired = engine.await_timer("timer-1", timeout_s=1.0)
        self.assertEqual(fired.state, "fired")
        self.assertEqual(fired.fired_at_unix_s, 5.0)
        with self.assertRaises(EngineNotFoundError):
            engine.await_timer("no-such-timer")
        with self.assertRaises(EngineValidationError):
            engine.start_timer("timer-2", 0.0)

    def test_snapshot_restore_simulates_crash_and_recovery(self) -> None:
        engine = InMemoryExecutionEngine(now=0.0)
        approval = _approval_spec(workflow_id="wf-a", attempt_id="a1", deadline_seconds=100.0)
        timer_spec = _spec(
            workflow_id="wf-b",
            attempt_id="a1",
            idempotency_key="ik-wf-b-a1",
            timer_seconds=10.0,
        )
        running = _spec(workflow_id="wf-c", attempt_id="a1", idempotency_key="ik-wf-c-a1")
        engine.submit_workflow(approval)
        engine.submit_workflow(timer_spec)
        engine.submit_workflow(running)
        engine.complete_workflow("wf-c", "a1", {"done": True})
        engine.start_timer("t-1", 20.0)
        engine.advance(3.0)
        state_json = engine.export_state_json()
        # JSON string is portable across a process crash/restart
        restored = InMemoryExecutionEngine.from_state(json.loads(state_json))
        self.assertEqual(restored.now(), 3.0)
        self.assertEqual(restored.query("wf-a", "a1").status, "waiting_approval")
        self.assertEqual(restored.query("wf-b", "a1").phase, "timer")
        self.assertEqual(restored.query("wf-c", "a1").status, "completed")
        # idempotent re-submission after restart does not duplicate executions
        self.assertTrue(restored.submit_workflow(approval).deduplicated)
        self.assertEqual(len(restored.list_executions()), 3)
        # pending approval still works after restore
        restored.signal_approval("wf-a", "a1", _decision(approval))
        self.assertEqual(restored.query("wf-a", "a1").status, "running")
        # timers persist and fire
        restored.advance(7.0)
        self.assertEqual(restored.query("wf-b", "a1").phase, "executing")
        restored.advance(10.0)
        self.assertEqual(restored.await_timer("t-1").state, "fired")
        report = restored.recover()
        self.assertEqual({r.workflow_id for r in report.recovered}, {"wf-a", "wf-b"})
        self.assertEqual({r.workflow_id for r in report.terminal}, {"wf-c"})
        filtered = restored.recover(prefix="wf-b")
        self.assertEqual([r.workflow_id for r in filtered.recovered], ["wf-b"])
        self.assertEqual(filtered.terminal, ())
        self.assertTrue(restored.resume("wf-a", "a1").deduplicated)
        with self.assertRaises(EngineNotFoundError):
            restored.resume("wf-missing", "a1")

    def test_fail_workflow_and_recover_semantics(self) -> None:
        engine = InMemoryExecutionEngine()
        spec = _spec()
        engine.submit_workflow(spec)
        failed = engine.fail_workflow(spec.workflow_id, spec.attempt_id, "step_error")
        self.assertEqual(failed.status, "failed")
        self.assertEqual(failed.error, "step_error")
        report = engine.recover()
        self.assertEqual(report.recovered, ())
        self.assertEqual(len(report.terminal), 1)
        with self.assertRaises(EngineValidationError):
            engine.advance(-1.0)
        engine.advance(0.0)


class ImportHygieneTests(unittest.TestCase):
    PACKAGE_DIR = PACKAGE_ROOT / "aihub_control_plane"
    FORBIDDEN = {"temporalio", "aihub_adapters", "openhands", "dsh", "hatchet", "subprocess"}

    def _imported_roots(self, path: pathlib.Path) -> set[str]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    roots.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    roots.add(node.module.split(".")[0])
        return roots

    def test_schema_and_spi_layers_import_no_provider_or_harness_sdk(self) -> None:
        for name in ("schemas.py", "__init__.py", "engine.py"):
            imports = self._imported_roots(self.PACKAGE_DIR / name)
            self.assertEqual(imports & self.FORBIDDEN, set(), f"{name} imports forbidden modules")

    def test_engine_module_import_does_not_load_temporalio(self) -> None:
        code = (
            "import sys; "
            f"sys.path.insert(0, {str(PACKAGE_ROOT)!r}); "
            "import aihub_control_plane.engine; "
            'assert "temporalio" not in sys.modules; '
            'print("ENGINE_IMPORT_CLEAN")'
        )
        proc = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, timeout=60, check=False
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("ENGINE_IMPORT_CLEAN", proc.stdout)

    def test_temporal_engine_imports_only_chosen_engine_sdk(self) -> None:
        path = self.PACKAGE_DIR / "temporal_engine.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        absolute_sdk_imports: set[str] = set()
        forbidden = {"aihub_adapters", "openhands", "dsh", "hatchet"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in ("temporalio", "google", "grpc"):
                        absolute_sdk_imports.add(root)
                    self.assertNotIn(root, forbidden)
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    root = node.module.split(".")[0]
                    if root in ("temporalio", "google", "grpc"):
                        absolute_sdk_imports.add(root)
                    self.assertNotIn(root, forbidden)
        self.assertTrue(absolute_sdk_imports <= {"temporalio"})
        self.assertIn("temporalio", absolute_sdk_imports)


if __name__ == "__main__":
    unittest.main()
