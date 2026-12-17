"""Tests for the Temporal adapter against an injected fake async client (stdlib only)."""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import re
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane.engine import (
    ApprovalDecision,
    EngineConflictError,
    EngineNotFoundError,
    EngineStateError,
    EngineTimeoutError,
    EngineUnavailableError,
    EngineValidationError,
    RetryPolicy,
    WorkflowSpec,
    compute_approval_digest,
)
from aihub_control_plane import temporal_engine as te
from aihub_control_plane.temporal_engine import TemporalExecutionEngine

TEMPORAL_BIN = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/bin/temporal"
)
TEMPORAL_PY = pathlib.Path(
    "/hf3fs-jd/data/tmp/aihub-module-tests-20261216/durable/temporal/venv/bin/python"
)


class WorkflowAlreadyStartedError(Exception):
    pass


class WorkflowNotFoundError(Exception):
    pass


class FakeFailureError(Exception):
    """Fake Temporal workflow failure carrying ApplicationError-style details."""

    def __init__(self, message: str, details: tuple[Any, ...] = ()) -> None:
        super().__init__(message)
        self.details = details


class FakeWorkflowHandle:
    def __init__(self, client: "FakeTemporalClient", workflow_id: str) -> None:
        self._client = client
        self._workflow_id = workflow_id

    async def describe(self) -> SimpleNamespace:
        wf = self._client._require(self._workflow_id)
        return SimpleNamespace(
            status=SimpleNamespace(name=wf.status),
            run_id=wf.run_id,
            workflow_type=wf.workflow_type,
            task_queue=wf.task_queue,
            start_time=datetime.fromtimestamp(wf.start_time, tz=timezone.utc),
            close_time=(
                datetime.fromtimestamp(wf.close_time, tz=timezone.utc)
                if wf.close_time is not None
                else None
            ),
            memo=dict(wf.memo),
        )

    async def result(self) -> Any:
        wf = self._client._require(self._workflow_id)
        if wf.status == "RUNNING":
            if wf.kind == "timer":
                await asyncio.sleep(wf.duration_s)
                if wf.status == "RUNNING":
                    self._client._complete(wf, {"timer_id": wf.timer_id, "fired": True})
            elif wf.fake_auto is not None:
                delay = float(wf.fake_auto.get("delay", 0.0))
                await asyncio.sleep(delay)
                if wf.status == "RUNNING":
                    if "error" in wf.fake_auto:
                        self._client._fail(wf, str(wf.fake_auto["error"]))
                    else:
                        self._client._complete(wf, wf.fake_auto.get("result", {}))
            else:
                raise RuntimeError("fake workflow is still running; complete it explicitly")
        if wf.status == "COMPLETED":
            return wf.result
        details: tuple[Any, ...] = ()
        if wf.approval_meta is not None:
            details = ({"aihub_approval": dict(wf.approval_meta)},)
        raise FakeFailureError(wf.error or wf.status.lower(), details=details)

    async def signal(self, name: str, payload: dict[str, Any]) -> None:
        wf = self._client._require(self._workflow_id)
        self._client.signal_calls.append((self._workflow_id, name, dict(payload)))
        if name != "approval":
            raise RuntimeError(f"unexpected signal {name!r}")
        if wf.status != "RUNNING":
            raise RuntimeError("workflow is not running")
        if not wf.approval_required:
            wf.conflict = "workflow_not_waiting_approval"
            self._client._fail_approval(wf, "workflow_not_waiting_approval")
            return
        if wf.decision is None:
            if payload.get("approval_key") != wf.approval_key:
                wf.conflict = "approval_key_mismatch"
                self._client._fail_approval(wf, "approval_key_mismatch")
            elif payload.get("action_fingerprint") != wf.approval_digest:
                self._client._fail_approval(wf, "approval_binding_mismatch")
            elif payload.get("decision") == "rejected":
                wf.decision = "rejected"
                self._client._fail_approval(wf, "approval_rejected")
            else:
                wf.decision = "approved"
                if wf.timer_seconds is not None:
                    wf.phase = "timer"
                    wf.timer_due = self._client.now + float(wf.timer_seconds)
                else:
                    wf.phase = "executing"
        else:
            if (
                wf.decision != payload.get("decision")
                or wf.approval_digest != payload.get("action_fingerprint")
            ):
                wf.conflict = "approval_conflict"
                self._client._fail_approval(wf, "approval_conflict")

    async def cancel(self) -> None:
        wf = self._client._require(self._workflow_id)
        self._client.cancel_calls.append(self._workflow_id)
        if wf.status == "RUNNING":
            wf.status = "CANCELED"
            wf.phase = "canceled"
            wf.error = "canceled"
            wf.close_time = self._client.now

    async def query(self, name: str) -> Any:
        wf = self._client._require(self._workflow_id)
        if name == "phase":
            return wf.phase
        if name == "approval_state":
            return {
                "approval_key": wf.approval_key,
                "decision": wf.decision,
                "conflict": wf.conflict,
            }
        raise RuntimeError(f"unknown query {name!r}")


class FakeAsyncIterator:
    def __init__(self, items: list[Any]) -> None:
        self._items = list(items)

    def __aiter__(self) -> "FakeAsyncIterator":
        return self

    async def __anext__(self) -> Any:
        if not self._items:
            raise StopAsyncIteration
        return self._items.pop(0)


class FakeWorkflow:
    def __init__(self, workflow_id: str) -> None:
        self.id = workflow_id
        self.kind = "run"
        self.workflow_type = ""
        self.task_queue = ""
        self.memo: dict[str, Any] = {}
        self.status = "RUNNING"
        self.phase = "starting"
        self.run_id = ""
        self.start_time = 0.0
        self.close_time: float | None = None
        self.result: Any = None
        self.error: str | None = None
        self.approval_required = False
        self.approval_key: str | None = None
        self.approval_digest: str | None = None
        self.decision: str | None = None
        self.conflict: str | None = None
        self.approval_meta: dict[str, Any] | None = None
        self.timer_seconds: float | None = None
        self.timer_due: float | None = None
        self.timer_id: str | None = None
        self.duration_s: float = 0.0
        self.fake_auto: dict[str, Any] | None = None
        self.execution_timeout: Any = None


class FakeTemporalClient:
    """Injected async test double with the temporalio Client/Handle method shape."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.workflows: dict[str, FakeWorkflow] = {}
        self.start_calls: list[dict[str, Any]] = []
        self.signal_calls: list[tuple[str, str, dict[str, Any]]] = []
        self.cancel_calls: list[str] = []
        self._seq = 0

    def _require(self, workflow_id: str) -> FakeWorkflow:
        if workflow_id not in self.workflows:
            raise WorkflowNotFoundError(f"workflow {workflow_id} not found")
        return self.workflows[workflow_id]

    def _complete(self, wf: FakeWorkflow, result: Any) -> None:
        wf.status = "COMPLETED"
        wf.phase = "completed"
        if wf.kind == "run" and wf.approval_required:
            result = {
                "aihub_run_envelope": 1,
                "result": result,
                "approval_key": wf.approval_key,
                "approval_decision": wf.decision,
                "action_fingerprint": wf.approval_digest,
            }
        wf.result = result
        wf.close_time = self.now

    def _fail(self, wf: FakeWorkflow, error: str) -> None:
        wf.status = "FAILED"
        wf.phase = "failed"
        wf.error = error
        wf.close_time = self.now

    def _fail_approval(self, wf: FakeWorkflow, error: str) -> None:
        wf.approval_meta = {
            "approval_key": wf.approval_key,
            "decision": wf.decision,
            "action_fingerprint": wf.approval_digest,
            "conflict": wf.conflict,
        }
        self._fail(wf, error)

    def complete(self, workflow_id: str, attempt_id: str, result: Any) -> None:
        wf = self._require(f"aihub:{workflow_id}:{attempt_id}")
        self._complete(wf, result)

    def fail(self, workflow_id: str, attempt_id: str, error: str) -> None:
        wf = self._require(f"aihub:{workflow_id}:{attempt_id}")
        self._fail(wf, error)

    def advance(self, seconds: float) -> None:
        self.now += seconds
        for wf in self.workflows.values():
            if wf.status != "RUNNING":
                continue
            if wf.kind == "timer":
                if wf.timer_due is not None and self.now >= wf.timer_due:
                    self._complete(wf, {"timer_id": wf.timer_id, "fired": True})
            elif wf.phase == "timer" and wf.timer_due is not None and self.now >= wf.timer_due:
                wf.phase = "executing"

    async def start_workflow(
        self,
        workflow: str,
        arg: Any = None,
        *,
        id: str,
        task_queue: str,
        execution_timeout: Any = None,
        id_reuse_policy: Any = None,
        memo: Any = None,
    ) -> FakeWorkflowHandle:
        self.start_calls.append(
            {
                "workflow": workflow,
                "arg": arg,
                "id": id,
                "task_queue": task_queue,
                "execution_timeout": execution_timeout,
                "id_reuse_policy": id_reuse_policy,
                "memo": dict(memo or {}),
            }
        )
        if id in self.workflows:
            raise WorkflowAlreadyStartedError(f"workflow {id} already started")
        wf = FakeWorkflow(id)
        wf.workflow_type = workflow
        wf.task_queue = task_queue
        wf.memo = dict(memo or {})
        if workflow == "AihubIdempotencyClaimWorkflow":
            wf.run_id = f"claim:{id}"
        else:
            self._seq += 1
            wf.run_id = f"run-{self._seq}"
        wf.start_time = self.now
        wf.execution_timeout = execution_timeout
        if workflow == "AihubIdempotencyClaimWorkflow":
            wf.kind = "claim"
            wf.result = dict(arg or {})
            wf.status = "COMPLETED"
            wf.phase = "completed"
            wf.close_time = self.now
        elif workflow == "AihubTimerWorkflow":
            wf.kind = "timer"
            wf.timer_id = arg["timer_id"]
            wf.duration_s = float(arg["duration_s"])
            wf.timer_due = self.now + wf.duration_s
            wf.phase = "timer"
        else:
            spec = arg
            wf.approval_required = bool(spec.get("approval_required"))
            wf.approval_key = spec.get("approval_key")
            wf.approval_digest = spec.get("approval_digest")
            wf.timer_seconds = spec.get("timer_seconds")
            input_obj = spec.get("input") or {}
            if isinstance(input_obj, dict):
                wf.fake_auto = input_obj.get("fake_auto")
            if wf.approval_required:
                wf.phase = "waiting_approval"
            elif wf.timer_seconds is not None:
                wf.phase = "timer"
                wf.timer_due = self.now + float(wf.timer_seconds)
            else:
                wf.phase = "executing"
        self.workflows[id] = wf
        return FakeWorkflowHandle(self, id)

    def get_workflow_handle(self, workflow_id: str, run_id: str | None = None) -> FakeWorkflowHandle:
        return FakeWorkflowHandle(self, workflow_id)

    def list_workflows(self, query: str | None = None) -> FakeAsyncIterator:
        items: list[Any] = []
        running_only = bool(query and "Running" in query)
        for wf in self.workflows.values():
            if running_only and wf.status != "RUNNING":
                continue
            items.append(SimpleNamespace(id=wf.id, run_id=wf.run_id))
        return FakeAsyncIterator(items)


def _spec(workflow_id: str = "wf-1", attempt_id: str = "a1", **overrides: Any) -> WorkflowSpec:
    data: dict[str, Any] = {
        "workflow_id": workflow_id,
        "attempt_id": attempt_id,
        "input": {"task": "echo"},
        "idempotency_key": f"ik-{workflow_id}-{attempt_id}",
        "task_queue": "tq",
    }
    data.update(overrides)
    return WorkflowSpec(**data)


def _approval_spec(
    workflow_id: str = "wf-approve",
    attempt_id: str = "a1",
    **overrides: Any,
) -> WorkflowSpec:
    input_obj = overrides.pop("input", {"task": "guarded"})
    digest = compute_approval_digest(workflow_id, attempt_id, input_obj)
    data: dict[str, Any] = {
        "workflow_id": workflow_id,
        "attempt_id": attempt_id,
        "input": input_obj,
        "idempotency_key": f"ik-{workflow_id}-{attempt_id}",
        "task_queue": "tq",
        "approval_required": True,
        "approval_key": "approval-1",
        "approval_digest": digest,
    }
    data.update(overrides)
    return WorkflowSpec(**data)


def _decision(spec: WorkflowSpec, decision: str = "approved", **overrides: Any) -> ApprovalDecision:
    data: dict[str, Any] = {
        "approval_key": spec.approval_key,
        "decision": decision,
        "actor_id": "operator-1",
        "action_fingerprint": spec.approval_digest,
        "reason": "fake test",
    }
    data.update(overrides)
    return ApprovalDecision(**data)


class TemporalAdapterFakeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = FakeTemporalClient()
        self.engine = TemporalExecutionEngine(
            self.client,
            task_queue="tq",
            workflow_id_prefix="aihub",
            clock=lambda: self.client.now,
        )
        self.addCleanup(self.engine.close)

    def _new_engine(self) -> TemporalExecutionEngine:
        engine = TemporalExecutionEngine(
            self.client,
            task_queue="tq",
            workflow_id_prefix="aihub",
            clock=lambda: self.client.now,
        )
        self.addCleanup(engine.close)
        return engine

    def test_capabilities_and_submit_idempotency(self) -> None:
        caps = self.engine.capabilities
        self.assertEqual(caps.engine_name, "temporal")
        self.assertTrue(caps.durable)
        self.assertEqual(caps.engine_name, "temporal")
        spec = _spec()
        first = self.engine.submit_workflow(spec)
        self.assertFalse(first.deduplicated)
        self.assertEqual(first.record.status, "running")
        self.assertEqual(first.record.phase, "executing")
        self.assertEqual(first.record.execution_id, "run-1")
        self.assertEqual(first.record.submission_fingerprint, spec.fingerprint)
        run_calls = [
            c for c in self.client.start_calls if c["workflow"] == "AihubRunWorkflow"
        ]
        claim_calls = [
            c
            for c in self.client.start_calls
            if c["workflow"] == te.IDEMPOTENCY_CLAIM_WORKFLOW_TYPE
        ]
        self.assertEqual(len(run_calls), 1)
        self.assertEqual(len(claim_calls), 1)
        call = run_calls[0]
        self.assertEqual(call["id"], "aihub:wf-1:a1")
        self.assertEqual(call["task_queue"], "tq")
        self.assertEqual(call["memo"]["aihub_spec_fingerprint"], spec.fingerprint)
        self.assertEqual(call["memo"]["aihub_idempotency_key"], spec.idempotency_key)
        if te._TemporalWorkflowIDReusePolicy is not None:
            self.assertIsNotNone(call["id_reuse_policy"])
        claim = claim_calls[0]
        self.assertTrue(claim["id"].startswith("aihub-idem:"))
        self.assertEqual(claim["task_queue"], "tq")
        self.assertEqual(claim["memo"]["aihub_idempotency_key"], spec.idempotency_key)
        self.assertEqual(claim["memo"]["aihub_workflow_id"], spec.workflow_id)
        self.assertEqual(claim["memo"]["aihub_attempt_id"], spec.attempt_id)
        self.assertEqual(claim["memo"]["aihub_spec_fingerprint"], spec.fingerprint)
        if te._TemporalWorkflowIDReusePolicy is not None:
            self.assertIsNotNone(claim["id_reuse_policy"])
        duplicate = self.engine.submit_workflow(spec)
        self.assertTrue(duplicate.deduplicated)
        self.assertEqual(duplicate.record.execution_id, "run-1")
        self.assertEqual(len(self.client.start_calls), 2)
        with self.assertRaises(EngineConflictError):
            self.engine.submit_workflow(_spec(input={"task": "different"}))
        with self.assertRaises(EngineConflictError):
            self.engine.submit_workflow(
                _spec(workflow_id="wf-2", attempt_id="a1", idempotency_key=spec.idempotency_key)
            )
        # a fresh control-plane engine instance still dedupes via Temporal memo
        engine2 = self._new_engine()
        restarted = engine2.submit_workflow(spec)
        self.assertTrue(restarted.deduplicated)
        self.assertEqual(restarted.record.execution_id, "run-1")
        with self.assertRaises(EngineConflictError):
            engine2.submit_workflow(_spec(input={"task": "mutated"}))
        # fresh engine reusing the same idempotency_key for another
        # workflow_id/attempt_id is rejected by the durable claim workflow
        before_run_count = len(
            [c for c in self.client.start_calls if c["workflow"] == "AihubRunWorkflow"]
        )
        with self.assertRaises(EngineConflictError):
            engine2.submit_workflow(
                _spec(workflow_id="wf-other", attempt_id="a9", idempotency_key=spec.idempotency_key)
            )
        with self.assertRaises(EngineConflictError):
            engine2.submit_workflow(
                _spec(workflow_id="wf-1", attempt_id="a2", idempotency_key=spec.idempotency_key)
            )
        self.assertEqual(
            len([c for c in self.client.start_calls if c["workflow"] == "AihubRunWorkflow"]),
            before_run_count,
        )
        self.assertNotIn("aihub:wf-other:a9", self.client.workflows)
        self.assertNotIn("aihub:wf-1:a2", self.client.workflows)
        engine2.close()

    def test_approval_signal_lifecycle(self) -> None:
        auto_spec = _approval_spec(
            workflow_id="wf-approve",
            attempt_id="a1",
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": True}}},
        )
        submitted = self.engine.submit_workflow(auto_spec)
        self.assertEqual(submitted.record.status, "waiting_approval")
        self.assertEqual(submitted.record.phase, "waiting_approval")
        with self.assertRaises(EngineValidationError):
            self.engine.signal_approval(
                auto_spec.workflow_id,
                auto_spec.attempt_id,
                _decision(auto_spec, approval_key="wrong-key"),
            )
        with self.assertRaises(EngineValidationError):
            self.engine.signal_approval(
                auto_spec.workflow_id,
                auto_spec.attempt_id,
                _decision(auto_spec, action_fingerprint="sha256:" + "c" * 64),
            )
        approved = self.engine.signal_approval(
            auto_spec.workflow_id, auto_spec.attempt_id, _decision(auto_spec)
        )
        self.assertEqual(approved.status, "running")
        self.assertEqual(approved.approval_decision, "approved")
        self.assertEqual(len(self.client.signal_calls), 1)
        self.assertEqual(self.client.signal_calls[0][1], "approval")
        self.assertEqual(self.client.signal_calls[0][2]["decision"], "approved")
        duplicate = self.engine.signal_approval(
            auto_spec.workflow_id, auto_spec.attempt_id, _decision(auto_spec)
        )
        self.assertEqual(len(self.client.signal_calls), 1)
        self.assertEqual(duplicate.status, "running")
        with self.assertRaises(EngineConflictError):
            self.engine.signal_approval(
                auto_spec.workflow_id, auto_spec.attempt_id, _decision(auto_spec, decision="rejected")
            )
        self.assertEqual(len(self.client.signal_calls), 1)
        done = self.engine.await_result(auto_spec.workflow_id, auto_spec.attempt_id, timeout_s=2.0)
        self.assertEqual(done.status, "completed")
        self.assertEqual(done.result, {"ok": True})
        self.assertEqual(done.approval_decision, "approved")
        # rejection path
        reject_spec = _approval_spec(
            workflow_id="wf-reject",
            attempt_id="a1",
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": False}}},
        )
        self.engine.submit_workflow(reject_spec)
        rejected = self.engine.signal_approval(
            reject_spec.workflow_id, reject_spec.attempt_id, _decision(reject_spec, decision="rejected")
        )
        self.assertEqual(rejected.status, "failed")
        self.assertIn("approval_rejected", rejected.error or "")
        terminal = self.engine.await_result(reject_spec.workflow_id, reject_spec.attempt_id, timeout_s=2.0)
        self.assertEqual(terminal.status, "failed")
        self.assertIn("approval_rejected", terminal.error or "")
        self.assertEqual(terminal.approval_decision, "rejected")
        # duplicate rejected decision after terminal is idempotent
        again = self.engine.signal_approval(
            reject_spec.workflow_id, reject_spec.attempt_id, _decision(reject_spec, decision="rejected")
        )
        self.assertEqual(again.status, "failed")
        with self.assertRaises(EngineConflictError):
            self.engine.signal_approval(
                reject_spec.workflow_id,
                reject_spec.attempt_id,
                _decision(reject_spec, decision="approved"),
            )
        # non-approval workflow rejects approval signals before any transport call
        plain = _spec(workflow_id="wf-plain", attempt_id="a1")
        self.engine.submit_workflow(plain)
        with self.assertRaises(EngineValidationError):
            self.engine.signal_approval(plain.workflow_id, plain.attempt_id, _decision(auto_spec))
        # approval + timer path transitions through timer phase
        timer_spec = _approval_spec(
            workflow_id="wf-approve-timer",
            attempt_id="a1",
            timer_seconds=5.0,
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": 2}}},
        )
        self.engine.submit_workflow(timer_spec)
        rec = self.engine.signal_approval(
            timer_spec.workflow_id, timer_spec.attempt_id, _decision(timer_spec)
        )
        self.assertEqual(rec.phase, "timer")
        self.client.advance(5.0)
        self.assertEqual(self.engine.query(timer_spec.workflow_id, timer_spec.attempt_id).phase, "executing")
        done2 = self.engine.await_result(timer_spec.workflow_id, timer_spec.attempt_id, timeout_s=2.0)
        self.assertEqual(done2.status, "completed")
        self.assertEqual(done2.result, {"ok": 2})

    def test_approval_durable_replay_conflict_after_restart(self) -> None:
        # completed approval: durable decision recoverable without cached spec
        auto_spec = _approval_spec(
            workflow_id="wf-appr-restart",
            attempt_id="a1",
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": True}}},
        )
        self.engine.submit_workflow(auto_spec)
        self.engine.signal_approval(
            auto_spec.workflow_id, auto_spec.attempt_id, _decision(auto_spec)
        )
        done = self.engine.await_result(
            auto_spec.workflow_id, auto_spec.attempt_id, timeout_s=2.0
        )
        self.assertEqual(done.status, "completed")
        self.assertEqual(done.result, {"ok": True})
        engine2 = self._new_engine()
        record = engine2.query(auto_spec.workflow_id, auto_spec.attempt_id)
        self.assertEqual(record.status, "completed")
        self.assertEqual(record.result, {"ok": True})
        self.assertEqual(record.approval_decision, "approved")
        signal_count = len(self.client.signal_calls)
        replay = engine2.signal_approval(
            auto_spec.workflow_id, auto_spec.attempt_id, _decision(auto_spec)
        )
        self.assertEqual(replay.status, "completed")
        self.assertEqual(replay.approval_decision, "approved")
        self.assertEqual(len(self.client.signal_calls), signal_count)
        with self.assertRaises(EngineConflictError):
            engine2.signal_approval(
                auto_spec.workflow_id,
                auto_spec.attempt_id,
                _decision(auto_spec, decision="rejected"),
            )
        self.assertEqual(len(self.client.signal_calls), signal_count)
        # rejected approval: durable decision recovered from failure details
        reject_spec = _approval_spec(
            workflow_id="wf-reject-restart",
            attempt_id="a1",
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": False}}},
        )
        self.engine.submit_workflow(reject_spec)
        self.engine.signal_approval(
            reject_spec.workflow_id,
            reject_spec.attempt_id,
            _decision(reject_spec, decision="rejected"),
        )
        failed = self.engine.await_result(
            reject_spec.workflow_id, reject_spec.attempt_id, timeout_s=2.0
        )
        self.assertEqual(failed.status, "failed")
        self.assertEqual(failed.approval_decision, "rejected")
        engine3 = self._new_engine()
        rejected = engine3.query(reject_spec.workflow_id, reject_spec.attempt_id)
        self.assertEqual(rejected.status, "failed")
        self.assertIn("approval_rejected", rejected.error or "")
        self.assertEqual(rejected.approval_decision, "rejected")
        signal_count = len(self.client.signal_calls)
        again = engine3.signal_approval(
            reject_spec.workflow_id,
            reject_spec.attempt_id,
            _decision(reject_spec, decision="rejected"),
        )
        self.assertEqual(again.status, "failed")
        self.assertEqual(again.approval_decision, "rejected")
        self.assertEqual(len(self.client.signal_calls), signal_count)
        with self.assertRaises(EngineConflictError):
            engine3.signal_approval(
                reject_spec.workflow_id,
                reject_spec.attempt_id,
                _decision(reject_spec, decision="approved"),
            )
        self.assertEqual(len(self.client.signal_calls), signal_count)
        # post-approval conflicting signal during a durable timer fails closed
        conflict_spec = _approval_spec(
            workflow_id="wf-conflict-restart",
            attempt_id="a1",
            timer_seconds=5.0,
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": 2}}},
        )
        self.engine.submit_workflow(conflict_spec)
        approved = self.engine.signal_approval(
            conflict_spec.workflow_id, conflict_spec.attempt_id, _decision(conflict_spec)
        )
        self.assertEqual(approved.phase, "timer")
        self.assertEqual(approved.approval_decision, "approved")
        engine4 = self._new_engine()
        with self.assertRaises(EngineConflictError):
            engine4.signal_approval(
                conflict_spec.workflow_id,
                conflict_spec.attempt_id,
                _decision(conflict_spec, decision="rejected"),
            )
        failed_conflict = engine4.await_result(
            conflict_spec.workflow_id, conflict_spec.attempt_id, timeout_s=2.0
        )
        self.assertEqual(failed_conflict.status, "failed")
        self.assertIn("approval_conflict", failed_conflict.error or "")
        self.assertEqual(failed_conflict.approval_decision, "approved")
        engine5 = self._new_engine()
        durable = engine5.query(conflict_spec.workflow_id, conflict_spec.attempt_id)
        self.assertEqual(durable.status, "failed")
        self.assertEqual(durable.approval_decision, "approved")
        replay_failed = engine5.signal_approval(
            conflict_spec.workflow_id,
            conflict_spec.attempt_id,
            _decision(conflict_spec),
        )
        self.assertEqual(replay_failed.status, "failed")
        with self.assertRaises(EngineConflictError):
            engine5.signal_approval(
                conflict_spec.workflow_id,
                conflict_spec.attempt_id,
                _decision(conflict_spec, decision="rejected"),
            )

    def test_cancel_idempotent(self) -> None:
        spec = _spec(input={"task": "long"})
        self.engine.submit_workflow(spec)
        first = self.engine.cancel(spec.workflow_id, spec.attempt_id, reason="policy")
        self.assertTrue(first.accepted)
        self.assertFalse(first.already_terminal)
        self.assertEqual(first.record.status, "canceled")
        self.assertTrue(first.record.cancellation_requested)
        second = self.engine.cancel(spec.workflow_id, spec.attempt_id, reason="again")
        self.assertFalse(second.accepted)
        self.assertTrue(second.already_terminal)
        self.assertEqual(len(self.client.cancel_calls), 1)
        done = self.engine.await_result(spec.workflow_id, spec.attempt_id, timeout_s=2.0)
        self.assertEqual(done.status, "canceled")
        with self.assertRaises(EngineNotFoundError):
            self.engine.query("missing", "a1")
        with self.assertRaises(EngineNotFoundError):
            self.engine.cancel("missing", "a1")

    def test_await_result_completed_failed_and_timeout(self) -> None:
        ok_spec = _spec(
            workflow_id="wf-ok",
            attempt_id="a1",
            input={"task": "fast", "fake_auto": {"delay": 0.02, "result": {"echo": "hi"}}},
        )
        self.engine.submit_workflow(ok_spec)
        done = self.engine.await_result(ok_spec.workflow_id, ok_spec.attempt_id, timeout_s=2.0)
        self.assertEqual(done.status, "completed")
        self.assertEqual(done.result, {"echo": "hi"})
        self.assertEqual(self.engine.query(ok_spec.workflow_id, ok_spec.attempt_id).status, "completed")
        fail_spec = _spec(
            workflow_id="wf-fail",
            attempt_id="a1",
            input={"task": "bad", "fake_auto": {"delay": 0.01, "error": "boom"}},
        )
        self.engine.submit_workflow(fail_spec)
        failed = self.engine.await_result(fail_spec.workflow_id, fail_spec.attempt_id, timeout_s=2.0)
        self.assertEqual(failed.status, "failed")
        self.assertIn("boom", failed.error or "")
        slow_spec = _spec(
            workflow_id="wf-slow",
            attempt_id="a1",
            input={"task": "slow", "fake_auto": {"delay": 1.0, "result": {"ok": True}}},
        )
        self.engine.submit_workflow(slow_spec)
        with self.assertRaises(EngineTimeoutError):
            self.engine.await_result(slow_spec.workflow_id, slow_spec.attempt_id, timeout_s=0.05)
        self.assertEqual(self.engine.query(slow_spec.workflow_id, slow_spec.attempt_id).status, "running")

    def test_timers(self) -> None:
        timer = self.engine.start_timer("t1", 10.0)
        self.assertEqual(timer.state, "pending")
        self.assertEqual(timer.due_at_unix_s, 1010.0)
        self.assertEqual(self.engine.start_timer("t1", 10.0), timer)
        with self.assertRaises(EngineConflictError):
            self.engine.start_timer("t1", 11.0)
        with self.assertRaises(EngineTimeoutError):
            self.engine.await_timer("t1", timeout_s=0.05)
        self.client.advance(11.0)
        fired = self.engine.await_timer("t1", timeout_s=2.0)
        self.assertEqual(fired.state, "fired")
        self.assertIsNotNone(fired.fired_at_unix_s)
        again = self.engine.start_timer("t1", 10.0)
        self.assertEqual(again.state, "fired")
        with self.assertRaises(EngineConflictError):
            self.engine.start_timer("t1", 12.0)
        self.engine.start_timer("t2", 0.05)
        quick = self.engine.await_timer("t2", timeout_s=2.0)
        self.assertEqual(quick.state, "fired")
        with self.assertRaises(EngineNotFoundError):
            self.engine.await_timer("missing-timer")
        with self.assertRaises(EngineValidationError):
            self.engine.start_timer("bad", 0.0)

    def test_retry_hook(self) -> None:
        spec = _spec(workflow_id="wf-r", attempt_id="a1")
        self.engine.submit_workflow(spec)
        self.client.fail("wf-r", "a1", "first failure")
        failed = self.engine.await_result("wf-r", "a1", timeout_s=2.0)
        self.assertEqual(failed.status, "failed")
        with self.assertRaises(EngineStateError):
            self.engine.retry("wf-r", "a1", max_attempts=1)
        retried = self.engine.retry("wf-r", "a1", reason="transient", max_attempts=3)
        self.assertFalse(retried.deduplicated)
        self.assertEqual(retried.record.attempt_id, "a1.r1")
        self.assertEqual(retried.record.status, "running")
        starts = len(self.client.start_calls)
        second_call = self.client.start_calls[-1]
        self.assertEqual(second_call["id"], "aihub:wf-r:a1.r1")
        self.assertNotEqual(
            second_call["arg"]["idempotency_key"], self.client.start_calls[0]["arg"]["idempotency_key"]
        )
        self.assertEqual(second_call["arg"]["metadata"]["retry_of"], "a1")
        duplicate = self.engine.retry("wf-r", "a1", reason="transient", max_attempts=3)
        self.assertTrue(duplicate.deduplicated)
        self.assertEqual(len(self.client.start_calls), starts)
        with self.assertRaises(EngineStateError):
            self.engine.retry("wf-r", "a1.r1")
        self.client.complete("wf-r", "a1.r1", {"ok": True})
        done = self.engine.await_result("wf-r", "a1.r1", timeout_s=2.0)
        self.assertEqual(done.status, "completed")
        with self.assertRaises(EngineStateError):
            self.engine.retry("wf-r", "a1.r1")
        # fresh engine instance without cached spec requires an explicit retry spec
        engine2 = self._new_engine()
        with self.assertRaises(EngineStateError):
            engine2.retry("wf-r", "a1")
        explicit = _spec(
            workflow_id="wf-r",
            attempt_id="a1.r2",
            idempotency_key="ik-wf-r-a1-r2",
            metadata={"operator": "manual retry"},
        )
        explicit_result = engine2.retry("wf-r", "a1", spec=explicit, max_attempts=3)
        self.assertEqual(explicit_result.record.attempt_id, "a1.r2")
        self.assertEqual(explicit_result.record.status, "running")
        with self.assertRaises(EngineStateError):
            engine2.retry(
                "wf-r",
                "a1",
                spec=_spec(workflow_id="wf-r", attempt_id="a1.r5", idempotency_key="ik-5"),
                max_attempts=3,
            )
        with self.assertRaises(EngineValidationError):
            engine2.retry("wf-r", "a1", spec=_spec(workflow_id="wf-r", attempt_id="a1"))
        with self.assertRaises(EngineValidationError):
            engine2.retry("wf-r", "a1", spec=_spec(workflow_id="other", attempt_id="a9"))

    def test_resume_recover_after_engine_restart(self) -> None:
        approval = _approval_spec(
            workflow_id="wf-a",
            attempt_id="a1",
            input={"task": "guarded", "fake_auto": {"delay": 0.01, "result": {"ok": "A"}}},
        )
        running = _spec(
            workflow_id="wf-b",
            attempt_id="a1",
            input={"task": "echo", "fake_auto": {"delay": 0.01, "result": {"ok": "B"}}},
        )
        completed = _spec(workflow_id="wf-c", attempt_id="a1", input={"task": "done"})
        self.engine.submit_workflow(approval)
        self.engine.submit_workflow(running)
        self.engine.submit_workflow(completed)
        self.client.complete("wf-c", "a1", {"done": True})
        self.engine.start_timer("t-slow", 100.0)
        self.engine.close()
        engine2 = self._new_engine()
        report = engine2.recover()
        self.assertEqual({r.workflow_id for r in report.recovered}, {"wf-a", "wf-b"})
        self.assertEqual(report.terminal, ())
        self.assertEqual(report.notes, ())
        filtered = engine2.recover(prefix="wf-a")
        self.assertEqual([r.workflow_id for r in filtered.recovered], ["wf-a"])
        resumed = engine2.resume("wf-a", "a1")
        self.assertTrue(resumed.deduplicated)
        self.assertEqual(resumed.record.status, "waiting_approval")
        self.assertEqual(resumed.record.execution_id, "run-1")
        self.assertEqual(engine2.query("wf-c", "a1").status, "completed")
        self.assertEqual(engine2.query("wf-c", "a1").result, {"done": True})
        with self.assertRaises(EngineNotFoundError):
            engine2.resume("wf-missing", "a1")
        # signal with a fresh engine instance (no cached spec) still validated by workflow
        approved = engine2.signal_approval("wf-a", "a1", _decision(approval))
        self.assertEqual(approved.status, "running")
        done = engine2.await_result("wf-a", "a1", timeout_s=2.0)
        self.assertEqual(done.status, "completed")
        self.assertEqual(done.result, {"ok": "A"})
        engine2.close()


class TemporalSdkEnvironmentTests(unittest.TestCase):
    def test_system_python_imports_adapter_without_sdk(self) -> None:
        if importlib.util.find_spec("temporalio") is not None:
            self.skipTest("temporalio is installed in this interpreter; system-python check not applicable")
        self.assertIsNone(te._temporalio)
        self.assertIsNone(te.AihubRunWorkflow)
        with self.assertRaises(EngineUnavailableError):
            te.make_step_activity(lambda payload: {})
        with self.assertRaises(EngineUnavailableError):
            te.TemporalExecutionEngine.connect("127.0.0.1:1")
        client = FakeTemporalClient()
        engine = TemporalExecutionEngine(client, task_queue="tq")
        try:
            with self.assertRaises(EngineUnavailableError):
                engine.start_worker(lambda payload: {})
        finally:
            engine.close()

    @unittest.skipUnless(
        TEMPORAL_PY.exists() and TEMPORAL_BIN.exists(),
        "Temporal Python 3.12 venv / CLI not present on this host",
    )
    def test_installed_temporal_sdk_imports_and_versions(self) -> None:
        version_check = subprocess.run(
            [str(TEMPORAL_BIN), "--version"], capture_output=True, text=True, timeout=30, check=False
        )
        self.assertEqual(version_check.returncode, 0, version_check.stderr)
        self.assertIn("temporal version 1.10.2", version_check.stdout)
        self.assertIn("Server 1.32.3", version_check.stdout)
        code = (
            "import importlib.metadata, sys; "
            f"sys.path.insert(0, {str(PACKAGE_ROOT)!r}); "
            "import temporalio; "
            "from aihub_control_plane import temporal_engine as te; "
            "from aihub_control_plane.engine import WorkflowSpec; "
            "assert te.AihubRunWorkflow is not None; "
            "assert te.AihubTimerWorkflow is not None; "
            "assert te.AihubIdempotencyClaimWorkflow is not None; "
            "assert te._TemporalWorkflowIDReusePolicy.REJECT_DUPLICATE.name == 'REJECT_DUPLICATE'; "
            "print('TEMPORAL_SDK_OK', temporalio.__version__,"
            " importlib.metadata.version('temporalio'))"
        )
        proc = subprocess.run(
            [str(TEMPORAL_PY), "-c", code],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertRegex(proc.stdout, r"TEMPORAL_SDK_OK\s+\d+\.\d+\.\d+\s+\d+\.\d+\.\d+")
        match = re.search(r"TEMPORAL_SDK_OK\s+(\S+)", proc.stdout)
        assert match is not None
        self.assertTrue(match.group(1).startswith("1."))


if __name__ == "__main__":
    unittest.main()
