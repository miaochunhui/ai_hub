"""Tests for the AIHub control-plane durable state store (stdlib unittest only)."""
from __future__ import annotations

import ast
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane.evidence import (
    EvidenceSink,
    SecretScrubber,
    TraceContext,
    deterministic_span_id,
    deterministic_trace_id,
)
from aihub_control_plane.governance import (
    ApprovalConflictError,
    ApprovalGate,
    BudgetLedger,
    DuplicateDispatchError,
    IdempotencyConflictError,
    IdempotencyStore,
    ResourceLease,
    StaleFencingTokenError,
    UnknownDispatchError,
)
from aihub_control_plane.schemas import (
    ApprovalEvent,
    BudgetLedger as BudgetLedgerRecord,
    PlanEvidence,
    ResourceLease as ResourceLeaseRecord,
    ScheduleDecision,
    compute_fingerprint,
)
from aihub_control_plane.state_store import (
    RECORD_NAMESPACES,
    SNAPSHOT_COMPONENTS,
    STATE_STORE_SCHEMA_VERSION,
    FencingState,
    RunCursor,
    RunEventGapError,
    RunEventNonMonotonicError,
    StateStore,
    StateStoreClosedError,
    StateStoreConflictError,
    StateStoreCorruptionError,
    StateStoreError,
    StateStoreNotFoundError,
    StateStoreValidationError,
    restore_approval_gate,
    restore_budget_ledger,
    restore_idempotency_store,
    restore_resource_lease,
)

_FP_A = "sha256:" + "a" * 64
_FP_B = "sha256:" + "b" * 64
_FP_C = "sha256:" + "c" * 64

TASK_PAYLOAD: dict[str, Any] = {
    "task_id": "task-1",
    "command": "deploy",
    "params": {"env": "prod", "replicas": 3},
}
TASK_PAYLOAD_TWO: dict[str, Any] = {"task_id": "task-2", "command": "deploy"}
POLICY = "policy.v1"


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.value = start

    def __call__(self) -> float:
        self.value += 1.0
        return self.value


def _decision(**overrides: Any) -> ScheduleDecision:
    data: dict[str, Any] = {
        "decision_id": "decision-1",
        "plan_id": "plan-1",
        "task_id": "task-1",
        "subtask_id": "subtask-1",
        "decision": "scheduled",
        "reason": "critical path placement",
        "decided_at_unix_s": 1000.0,
        "policy_version": POLICY,
        "estimator_version": "estimator.v1",
        "selected_endpoint_id": "endpoint-1",
        "lease_id": "lease-1",
        "score": 0.75,
        "plan_evidence_fingerprint": _FP_A,
        "replan_round": 0,
    }
    data.update(overrides)
    return ScheduleDecision(**data)


def _plan_evidence(**overrides: Any) -> PlanEvidence:
    data: dict[str, Any] = {
        "evidence_id": "evidence-1",
        "plan_id": "plan-1",
        "plan_version": 2,
        "policy_version": POLICY,
        "estimator_version": "estimator.v1",
        "created_at_unix_s": 1001.0,
        "decisions": (_decision(),),
        "budget_ledger_fingerprint": _FP_B,
        "lease_fingerprints": (_FP_A,),
        "approval_fingerprints": (_FP_C,),
        "replan_round": 1,
        "replan_limit": 2,
        "exploration_enabled": False,
    }
    data.update(overrides)
    return PlanEvidence(**data)


def _lease_record(**overrides: Any) -> ResourceLeaseRecord:
    data: dict[str, Any] = {
        "lease_id": "lease-1",
        "task_id": "task-1",
        "holder_id": "worker-1",
        "resource_id": "workspace-1",
        "fencing_token": 1,
        "acquired_at_unix_s": 1000.0,
        "expires_at_unix_s": 1060.0,
    }
    data.update(overrides)
    return ResourceLeaseRecord(**data)


def _ledger_record(**overrides: Any) -> BudgetLedgerRecord:
    data: dict[str, Any] = {
        "ledger_id": "ledger-1",
        "task_id": "task-1",
        "currency": "USD",
        "currency_minor_unit": 2,
        "limit_minor_units": 1000,
        "reserved_minor_units": 250,
        "spent_minor_units": 100,
        "updated_at_unix_s": 1002.0,
    }
    data.update(overrides)
    return BudgetLedgerRecord(**data)


def _approval(**overrides: Any) -> ApprovalEvent:
    data: dict[str, Any] = {
        "approval_id": "approval-1",
        "task_id": "task-1",
        "seq": 0,
        "state": "pending",
        "actor_id": "planner-1",
        "action_fingerprint": _FP_A,
        "occurred_at_unix_s": 1000.0,
        "reason": "approval requested for deployment",
        "previous_event_fingerprint": None,
    }
    data.update(overrides)
    return ApprovalEvent(**data)


def _next_approval(previous: ApprovalEvent, **overrides: Any) -> ApprovalEvent:
    data: dict[str, Any] = {
        "approval_id": previous.approval_id,
        "task_id": previous.task_id,
        "seq": previous.seq + 1,
        "state": "approved",
        "actor_id": "reviewer-1",
        "action_fingerprint": previous.action_fingerprint,
        "occurred_at_unix_s": previous.occurred_at_unix_s + 5.0,
        "reason": "reviewed and approved",
        "previous_event_fingerprint": previous.fingerprint,
    }
    data.update(overrides)
    return ApprovalEvent(**data)


def _run_event(
    *,
    run_id: str = "run-1",
    seq: int = 0,
    kind: str = "started",
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "seq": seq,
        "kind": kind,
        "payload": {} if payload is None else payload,
    }


def _harness_result(
    *,
    task_id: str = "task-1",
    run_id: str = "run-1",
    status: str = "succeeded",
    output: dict[str, Any] | None = None,
    artifacts: tuple[str, ...] = (),
    error: str | None = None,
) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "output": {"text": "ok"} if output is None else output,
        "artifacts": list(artifacts),
        "error": error,
    }


def _trace(tag: str) -> TraceContext:
    return TraceContext(
        trace_id=deterministic_trace_id(tag),
        span_id=deterministic_span_id(tag + "-span"),
        trace_state="aihub=1",
    )


def _budget_manager() -> BudgetLedger:
    manager = BudgetLedger(clock=FakeClock())
    manager.open_ledger("ledger-1", "task-1", "USD", 2, 500, now_unix_s=1000.0)
    manager.reserve("res-1", "task-1", "USD", 400, now_unix_s=1001.0)
    manager.commit("res-1", 250, now_unix_s=1002.0)
    manager.reserve("res-2", "task-1", "USD", 100, now_unix_s=1003.0)
    manager.release("res-2", now_unix_s=1004.0)
    manager.charge("charge-1", "task-1", "USD", 50, now_unix_s=1005.0)
    manager.reserve("res-3", "task-1", "USD", 100, now_unix_s=1006.0)
    manager.settle("res-3", fallback=True, now_unix_s=1007.0)
    return manager


def _lease_manager() -> ResourceLease:
    manager = ResourceLease(clock=FakeClock())
    manager.acquire(
        "workspace-1", "worker-1", "task-1", 60.0, lease_id="lease-1", now_unix_s=1000.0
    )
    manager.release("lease-1", 1, now_unix_s=1005.0)
    manager.acquire(
        "workspace-1", "worker-2", "task-2", 120.0, lease_id="lease-2", now_unix_s=1010.0
    )
    manager.acquire(
        "workspace-2", "worker-3", "task-3", 120.0, lease_id="lease-3", now_unix_s=1011.0
    )
    return manager


def _approval_manager() -> tuple[ApprovalGate, Any, Any]:
    gate = ApprovalGate(clock=FakeClock())
    first = gate.request(
        "task-1",
        TASK_PAYLOAD,
        POLICY,
        "requester",
        2000.0,
        now_unix_s=1000.0,
    )
    gate.approve(first.approval_id, "approver", now_unix_s=1010.0)
    second = gate.request(
        "task-2",
        TASK_PAYLOAD_TWO,
        POLICY,
        "requester",
        3000.0,
        now_unix_s=1001.0,
    )
    return gate, first, second


def _dispatch_manager() -> IdempotencyStore:
    manager = IdempotencyStore(clock=FakeClock())
    manager.register("task-1", "key-1", {"task": "one"}, now_unix_s=1000.0)
    manager.dispatch("task-1", "key-1", now_unix_s=1001.0)
    manager.register("task-2", "key-2", {"task": "two"}, now_unix_s=1002.0)
    return manager


def _evidence_sink() -> EvidenceSink:
    sink = EvidenceSink(scrubber=SecretScrubber(environ={}))
    trace = _trace("evidence-root")
    first_approval = _approval()
    sink.append_schedule_decision(_decision(), trace=trace)
    sink.append_plan_evidence(_plan_evidence())
    sink.append_run_event(_run_event(seq=0))
    sink.append_run_event(_run_event(seq=1, kind="progress", payload={"step": 1}))
    sink.append_harness_result(_harness_result())
    sink.append_budget_ledger(_ledger_record())
    sink.append_lease(_lease_record(lease_id="lease-e", resource_id="workspace-e"))
    sink.append_approval_event(first_approval)
    sink.append_approval_event(_next_approval(first_approval))
    return sink


class StateStoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = pathlib.Path(self._tmp.name)
        self.path = self.base / "state" / "control_plane.sqlite3"


class RecordRoundTripTests(StateStoreTestCase):
    def test_all_control_plane_state_round_trips_across_reopen(self) -> None:
        decision = _decision()
        plan = _plan_evidence()
        lease = _lease_record()
        approval_zero = _approval()
        approval_one = _next_approval(approval_zero)
        trace = _trace("roundtrip")
        child = trace.child(deterministic_span_id("roundtrip-child"))
        budget_manager = _budget_manager()
        budget_snapshot = budget_manager.snapshot()
        lease_manager = _lease_manager()
        lease_snapshot = lease_manager.snapshot()
        gate, _first_approval, _second_approval = _approval_manager()
        gate_snapshot = gate.snapshot()
        dispatch_manager = _dispatch_manager()
        dispatch_snapshot = dispatch_manager.snapshot()
        sink = _evidence_sink()
        evidence_snapshot = sink.snapshot()

        first_run = _run_event(seq=0)
        second_run = _run_event(seq=1, kind="progress", payload={"step": 1})
        result = _harness_result(output={"text": "ok"})
        with StateStore(self.path, clock=FakeClock()) as store:
            store.append_schedule_decision(decision, trace_id=trace.trace_id)
            store.append_plan_evidence(plan)
            store.append_run_event(first_run)
            store.append_run_event(second_run)
            store.append_harness_result(result)
            store.append_approval_event(approval_zero)
            store.append_approval_event(approval_one)
            store.append_resource_lease(lease)
            dispatch_before = store.register_dispatch(
                "task-1", "key-1", {"task": "one"}, now_unix_s=1000.0
            ).record
            self.assertTrue(store.save_trace(trace).created)
            self.assertTrue(store.save_trace(child).created)
            self.assertEqual(
                store.save_snapshot("budget_ledger", budget_manager).snapshot,
                budget_snapshot,
            )
            self.assertEqual(
                store.save_snapshot("resource_lease", lease_manager).snapshot,
                lease_snapshot,
            )
            self.assertEqual(
                store.save_snapshot("approval_gate", gate).snapshot, gate_snapshot
            )
            self.assertEqual(
                store.save_snapshot("idempotency_store", dispatch_manager).snapshot,
                dispatch_snapshot,
            )
            self.assertEqual(
                store.save_snapshot("evidence_sink", sink).snapshot, evidence_snapshot
            )
            store.save_snapshot(
                "budget_ledger", {"note": "secondary"}, key="secondary"
            )
            self.assertEqual(store.record_count(), 8)

        with StateStore(self.path, clock=FakeClock()) as store:
            decision_stored = store.get_record(
                "schedule_decision",
                (
                    "schedule_decision",
                    decision.decision_id,
                    decision.policy_version,
                    decision.estimator_version,
                ),
            )
            self.assertIsNotNone(decision_stored)
            assert decision_stored is not None
            self.assertEqual(decision_stored.payload, decision.to_dict())
            self.assertEqual(decision_stored.trace_id, trace.trace_id)
            self.assertEqual(
                store.list_records("plan_evidence")[0].payload, plan.to_dict()
            )
            self.assertEqual(store.run_events("run-1"), (first_run, second_run))
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 1))
            self.assertEqual(store.last_seq("run-1"), 1)
            self.assertEqual(
                store.list_records("harness_result")[0].payload, result
            )
            self.assertEqual(
                [
                    record.payload
                    for record in store.list_records("approval_event")
                ],
                [approval_zero.to_dict(), approval_one.to_dict()],
            )
            self.assertEqual(
                store.list_records("resource_lease")[0].payload, lease.to_dict()
            )
            self.assertEqual(store.fencing_token("workspace-1"), 2)
            self.assertEqual(store.fencing_token("workspace-2"), 1)
            fencing = store.fencing_state("workspace-1")
            self.assertIsNotNone(fencing)
            assert fencing is not None
            self.assertEqual(
                (fencing.resource_ref, fencing.token, fencing.holder_id, fencing.lease_id),
                ("workspace-1", 2, "worker-2", "lease-2"),
            )
            self.assertEqual(store.lookup_dispatch("key-1"), dispatch_before)
            self.assertFalse(store.is_dispatched("key-1"))
            self.assertFalse(store.is_dispatched("key-1", task_id="task-1"))
            self.assertEqual(store.get_trace(trace.trace_id, trace.span_id), trace)
            self.assertEqual(
                store.list_trace_spans(trace.trace_id), (trace, child)
            )
            self.assertEqual(store.trace_ids(), (trace.trace_id,))
            self.assertEqual(
                store.load_snapshot("budget_ledger"), budget_snapshot
            )
            self.assertEqual(
                store.load_snapshot("resource_lease"), lease_snapshot
            )
            self.assertEqual(
                store.load_snapshot("approval_gate"), gate_snapshot
            )
            self.assertEqual(
                store.load_snapshot("idempotency_store"), dispatch_snapshot
            )
            self.assertEqual(
                store.load_snapshot("evidence_sink"), evidence_snapshot
            )
            self.assertEqual(
                store.load_snapshot("budget_ledger", key="secondary"),
                {"note": "secondary"},
            )
            self.assertEqual(
                [state.revision for state in store.list_snapshots("budget_ledger")],
                [1, 1],
            )
            # Replayed operations after restart are idempotent no-ops.
            self.assertFalse(store.append_schedule_decision(decision).appended)
            self.assertFalse(store.append_run_event(first_run).appended)
            self.assertFalse(store.append_resource_lease(lease).appended)
            self.assertFalse(
                store.register_dispatch(
                    "task-1", "key-1", {"task": "one"}
                ).created
            )
            self.assertFalse(
                store.save_snapshot("budget_ledger", budget_manager).updated
            )
            self.assertEqual(store.record_count(), 8)
            # Cursor continues from the durable value.
            self.assertTrue(
                store.append_run_event(
                    _run_event(seq=2, kind="completed")
                ).appended
            )
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 2))

    def test_duplicate_dedupe_keys_do_not_create_duplicates(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            first = store.append_record("custom", ("a", 1), {"v": 1})
            duplicate = store.append_record("custom", ("a", 1), {"v": 1})
            self.assertTrue(first.appended)
            self.assertFalse(duplicate.appended)
            self.assertEqual(first.record.seq, duplicate.record.seq)
            self.assertEqual(store.record_count("custom"), 1)
            with self.assertRaises(StateStoreConflictError):
                store.append_record("custom", ("a", 1), {"v": 2})
            self.assertEqual(store.record_count("custom"), 1)
            other_namespace = store.append_record("other", ("a", 1), {"v": 2})
            self.assertTrue(other_namespace.appended)
            self.assertEqual(store.record_count("other"), 1)
            string_key = store.append_record("custom", "a", {"v": 3})
            self.assertTrue(string_key.appended)
            self.assertNotEqual(
                string_key.record.dedupe_key, first.record.dedupe_key
            )
            self.assertEqual(
                store.get_record("custom", ("a", 1)).payload, {"v": 1}
            )
            self.assertEqual(
                store.get_record("custom", "a").payload, {"v": 3}
            )
            self.assertIsNone(store.get_record("custom", ("missing", 1)))

        with StateStore(self.path) as store:
            self.assertEqual(store.record_count("custom"), 2)
            self.assertTrue(
                store.append_record("custom", ("a", 1), {"v": 1}).duplicate
            )

    def test_typed_record_conflicts_fail_closed(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            decision = _decision()
            self.assertTrue(store.append_schedule_decision(decision).appended)
            self.assertFalse(store.append_schedule_decision(decision).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_schedule_decision(_decision(reason="different"))
            plan = _plan_evidence()
            self.assertTrue(store.append_plan_evidence(plan).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_plan_evidence(
                    _plan_evidence(exploration_enabled=True)
                )
            event = _run_event(seq=0)
            self.assertTrue(store.append_run_event(event).appended)
            self.assertFalse(store.append_run_event(event).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_run_event(_run_event(seq=0, payload={"changed": True}))
            result = _harness_result()
            self.assertTrue(store.append_harness_result(result).appended)
            self.assertFalse(store.append_harness_result(result).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_harness_result(_harness_result(status="failed"))
            approval = _approval()
            self.assertTrue(store.append_approval_event(approval).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_approval_event(_approval(reason="changed"))
            self.assertEqual(store.record_count(), 5)


class RunCursorTests(StateStoreTestCase):
    def test_cursor_persists_and_rejects_gaps_and_non_monotonic_events(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", -1))
            self.assertIsNone(store.last_seq("run-1"))
            self.assertFalse(store.cursor("run-1").has_events)
            self.assertTrue(store.append_run_event(_run_event(seq=0)).appended)
            self.assertTrue(
                store.append_run_event(
                    _run_event(seq=1, kind="progress", payload={"step": 1})
                ).appended
            )
            with self.assertRaises(RunEventGapError):
                store.append_run_event(_run_event(seq=3, kind="completed"))
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 1))
            with self.assertRaises(RunEventNonMonotonicError):
                store.append_run_event(_run_event(seq=1), dedupe_key="replay")
            self.assertEqual(store.last_seq("run-1"), 1)

        with StateStore(self.path) as store:
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 1))
            self.assertEqual(
                store.run_events("run-1"),
                (
                    _run_event(seq=0),
                    _run_event(seq=1, kind="progress", payload={"step": 1}),
                ),
            )
            self.assertEqual(
                store.run_events("run-1", after_seq=0),
                (_run_event(seq=1, kind="progress", payload={"step": 1}),),
            )
            self.assertTrue(
                store.append_run_event(
                    _run_event(seq=2, kind="completed")
                ).appended
            )
            self.assertFalse(
                store.append_run_event(_run_event(seq=0)).appended
            )
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 2))
            # A second run keeps an independent cursor.
            self.assertTrue(store.append_run_event(_run_event(run_id="run-2")).appended)
            self.assertEqual(store.cursor("run-2"), RunCursor("run-2", 0))
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 2))
            with self.assertRaises(RunEventGapError):
                store.append_run_event(_run_event(run_id="run-2", seq=2))

    def test_harness_result_survives_restart(self) -> None:
        result = _harness_result(
            output={"text": "ok"},
            artifacts=("artifact-1",),
        )
        with StateStore(self.path) as store:
            self.assertTrue(store.append_harness_result(result).appended)
            self.assertFalse(store.append_harness_result(result).appended)
        with StateStore(self.path) as store:
            stored = store.list_records("harness_result")
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0].payload, result)
            self.assertEqual(
                stored[0].payload["artifacts"], ["artifact-1"]
            )
            self.assertFalse(store.append_harness_result(result).appended)


class TraceTests(StateStoreTestCase):
    def test_trace_ids_persist_and_conflicts_fail(self) -> None:
        root = _trace("trace-root")
        child = root.child(deterministic_span_id("trace-child"))
        conflicting = TraceContext(
            trace_id=root.trace_id,
            span_id=root.span_id,
            trace_state="aihub=2",
        )
        with StateStore(self.path, clock=FakeClock()) as store:
            first = store.save_trace(root)
            self.assertTrue(first.created)
            self.assertEqual(first.context, root)
            duplicate = store.save_trace(root.to_dict())
            self.assertFalse(duplicate.created)
            self.assertTrue(store.save_trace(child).created)
            with self.assertRaises(StateStoreConflictError):
                store.save_trace(conflicting)
            self.assertEqual(store.list_trace_spans(root.trace_id), (root, child))
            self.assertEqual(store.trace_ids(), (root.trace_id,))
        with StateStore(self.path) as store:
            self.assertEqual(store.get_trace(root.trace_id, root.span_id), root)
            self.assertEqual(store.get_trace(root.trace_id, child.span_id), child)
            self.assertEqual(store.list_trace_spans(root.trace_id), (root, child))
            self.assertIsNone(
                store.get_trace(root.trace_id, deterministic_span_id("absent"))
            )
            with self.assertRaises(StateStoreValidationError):
                store.get_trace("bad-trace", root.span_id)
            with self.assertRaises(StateStoreValidationError):
                store.save_trace({"trace_id": "bad", "span_id": root.span_id})
            with self.assertRaises(StateStoreValidationError):
                store.append_record(
                    "custom", "bad-trace", {"v": 1}, trace_id="bad"
                )


class FencingTests(StateStoreTestCase):
    def test_fencing_tokens_are_durable_monotonic_and_reject_stale(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            self.assertEqual(store.fencing_token("resource-1"), 0)
            self.assertIsNone(store.last_fencing_token("resource-1"))
            self.assertEqual(store.allocate_fencing_token("resource-1"), 1)
            self.assertEqual(store.allocate_fencing_token("resource-1"), 2)
            self.assertEqual(
                store.advance_fencing_token(
                    "resource-1", 5, holder_id="worker-1", lease_id="lease-5"
                ),
                5,
            )
            with self.assertRaises(StaleFencingTokenError):
                store.advance_fencing_token("resource-1", 5)
            with self.assertRaises(StaleFencingTokenError):
                store.advance_fencing_token("resource-1", 4)
            self.assertEqual(store.fencing_token("resource-1"), 5)
            state = store.fencing_state("resource-1")
            self.assertIsNotNone(state)
            assert state is not None
            self.assertEqual(state.token, 5)
            self.assertEqual(state.holder_id, "worker-1")
            self.assertEqual(state.lease_id, "lease-5")
            self.assertEqual(
                [item.resource_ref for item in store.fencing_states()],
                ["resource-1"],
            )
        with StateStore(self.path) as store:
            self.assertEqual(store.fencing_token("resource-1"), 5)
            self.assertEqual(store.last_fencing_token("resource-1"), 5)
            with self.assertRaises(StaleFencingTokenError):
                store.advance_fencing_token("resource-1", 5)
            self.assertEqual(store.allocate_fencing_token("resource-1"), 6)
            self.assertEqual(store.fencing_token("resource-1"), 6)

    def test_lease_record_append_advances_fencing_and_rejects_stale(self) -> None:
        first = _lease_record(
            lease_id="lease-a", resource_id="workspace-a", fencing_token=1
        )
        stale = _lease_record(
            lease_id="lease-b", resource_id="workspace-a", fencing_token=1
        )
        second = _lease_record(
            lease_id="lease-c",
            resource_id="workspace-a",
            fencing_token=2,
            holder_id="worker-2",
            acquired_at_unix_s=1001.0,
            expires_at_unix_s=1061.0,
        )
        with StateStore(self.path, clock=FakeClock()) as store:
            self.assertTrue(store.append_resource_lease(first).appended)
            self.assertEqual(store.fencing_token("workspace-a"), 1)
            with self.assertRaises(StaleFencingTokenError):
                store.append_resource_lease(stale)
            self.assertIsNone(
                store.get_record("resource_lease", ("resource_lease", "lease-b"))
            )
            self.assertEqual(store.fencing_token("workspace-a"), 1)
            self.assertTrue(store.append_resource_lease(second).appended)
            self.assertEqual(store.fencing_token("workspace-a"), 2)
            self.assertFalse(store.append_resource_lease(first).appended)
            with self.assertRaises(StateStoreConflictError):
                store.append_resource_lease(
                    _lease_record(
                        lease_id="lease-a",
                        resource_id="workspace-a",
                        fencing_token=1,
                        holder_id="other-worker",
                    )
                )
            self.assertEqual(store.fencing_token("workspace-a"), 2)
            self.assertEqual(store.record_count("resource_lease"), 2)
        with StateStore(self.path) as store:
            self.assertEqual(store.fencing_token("workspace-a"), 2)
            with self.assertRaises(StaleFencingTokenError):
                store.append_resource_lease(
                    _lease_record(
                        lease_id="lease-d",
                        resource_id="workspace-a",
                        fencing_token=1,
                    )
                )
            self.assertEqual(store.record_count("resource_lease"), 2)

    def test_lease_snapshot_fencing_cannot_regress(self) -> None:
        manager = _lease_manager()
        snapshot = manager.snapshot()
        with StateStore(self.path, clock=FakeClock()) as store:
            store.save_snapshot("resource_lease", snapshot)
            self.assertEqual(store.fencing_token("workspace-1"), 2)
            self.assertEqual(store.fencing_token("workspace-2"), 1)
            store.advance_fencing_token("workspace-1", 3)
            with self.assertRaises(StaleFencingTokenError):
                store.save_snapshot("resource_lease", snapshot)
            self.assertEqual(store.fencing_token("workspace-1"), 3)
            newer = manager.acquire(
                "workspace-1",
                "worker-4",
                "task-4",
                60.0,
                lease_id="lease-4",
                now_unix_s=1140.0,
            )
            self.assertEqual(newer.fencing_token, 3)
            saved = store.save_snapshot("resource_lease", manager.snapshot())
            self.assertTrue(saved.updated)
            self.assertEqual(saved.revision, 2)
            restored = store.restore_resource_lease(clock=FakeClock())
            self.assertEqual(restored.snapshot(), manager.snapshot())
            self.assertEqual(restored.fencing_token("workspace-1"), 3)
            self.assertEqual(restored.validate("lease-4", 3, now_unix_s=1150.0), newer)
            with self.assertRaises(StaleFencingTokenError):
                restored.validate("lease-4", 2, now_unix_s=1150.0)


class GovernanceRestoreTests(StateStoreTestCase):
    def test_budget_state_survives_restart(self) -> None:
        manager = _budget_manager()
        snapshot = manager.snapshot()
        with StateStore(self.path, clock=FakeClock()) as store:
            saved = store.save_snapshot("budget_ledger", manager)
            self.assertTrue(saved.updated)
            self.assertEqual(saved.revision, 1)
            self.assertFalse(store.save_snapshot("budget_ledger", manager).updated)
        manager_snapshot_before = snapshot
        with StateStore(self.path) as store:
            self.assertEqual(
                store.load_snapshot("budget_ledger"), manager_snapshot_before
            )
            self.assertEqual(
                manager_snapshot_before["reservations"][0]["reservation_id"], "res-1"
            )
            self.assertEqual(
                {item["settlement_key"] for item in manager_snapshot_before["settlements"]},
                {"res-1", "res-2", "charge-1", "res-3"},
            )
            restored = store.restore_budget_ledger(clock=FakeClock())
            self.assertEqual(restored.snapshot(), manager_snapshot_before)
            self.assertEqual(restored.available("task-1", "USD"), 100)
            self.assertEqual(
                restored.get_reservation("res-1").status, "committed"
            )
            self.assertEqual(
                restored.get_reservation("res-2").status, "released"
            )
            self.assertTrue(restored.get_reservation("res-3").fallback)
            replayed_release = restored.release("res-2", now_unix_s=1200.0)
            self.assertEqual(replayed_release.kind, "release")
            replayed_fallback = restored.settle(
                "res-3", fallback=True, now_unix_s=1200.0
            )
            self.assertEqual(replayed_fallback.kind, "fallback")
            self.assertTrue(replayed_fallback.fallback)
            new_reservation = restored.reserve(
                "res-4", "task-1", "USD", 50, now_unix_s=1210.0
            )
            self.assertEqual(new_reservation.status, "reserved")
            self.assertEqual(restored.available("task-1", "USD"), 50)
            self.assertTrue(
                store.save_snapshot("budget_ledger", restored.snapshot()).updated
            )
        with StateStore(self.path) as store:
            again = store.restore_budget_ledger(clock=FakeClock())
            self.assertEqual(again.get_reservation("res-4").status, "reserved")
            self.assertEqual(again.available("task-1", "USD"), 50)
            self.assertEqual(store.snapshot_state("budget_ledger").revision, 2)

    def test_lease_state_survives_restart(self) -> None:
        manager = _lease_manager()
        snapshot = manager.snapshot()
        with StateStore(self.path, clock=FakeClock()) as store:
            saved = store.save_snapshot("resource_lease", manager)
            self.assertTrue(saved.updated)
            self.assertEqual(store.fencing_token("workspace-1"), 2)
            self.assertEqual(store.fencing_token("workspace-2"), 1)
        with StateStore(self.path) as store:
            self.assertEqual(store.load_snapshot("resource_lease"), snapshot)
            restored = store.restore_resource_lease(clock=FakeClock())
            self.assertEqual(restored.snapshot(), snapshot)
            self.assertEqual(restored.fencing_token("workspace-1"), 2)
            self.assertEqual(restored.lease_state("lease-1"), "released")
            self.assertEqual(restored.lease_state("lease-2"), "active")
            self.assertEqual(
                restored.validate("lease-2", 2, now_unix_s=1030.0).lease_id,
                "lease-2",
            )
            with self.assertRaises(StaleFencingTokenError):
                restored.validate("lease-2", 1, now_unix_s=1030.0)
            receipt = restored.release("lease-2", 2, now_unix_s=1040.0)
            self.assertEqual(receipt.outcome, "released")
            self.assertEqual(receipt.fencing_token, 2)
            self.assertEqual(restored.lease_state("lease-2"), "released")
            next_lease = restored.acquire(
                "workspace-1",
                "worker-9",
                "task-9",
                30.0,
                lease_id="lease-9",
                now_unix_s=1050.0,
            )
            self.assertEqual(next_lease.fencing_token, 3)
            self.assertTrue(
                store.save_snapshot("resource_lease", restored.snapshot()).updated
            )
            self.assertEqual(store.fencing_token("workspace-1"), 3)
        with StateStore(self.path) as store:
            restored_again = store.restore_resource_lease(clock=FakeClock())
            self.assertEqual(restored_again.fencing_token("workspace-1"), 3)
            self.assertEqual(restored_again.lease_state("lease-9"), "active")
            self.assertEqual(
                restored_again.validate("lease-9", 3, now_unix_s=1060.0).lease_id,
                "lease-9",
            )
            with self.assertRaises(StaleFencingTokenError):
                restored_again.validate("lease-9", 2, now_unix_s=1060.0)

    def test_approval_state_survives_restart(self) -> None:
        gate, first, second = _approval_manager()
        snapshot = gate.snapshot()
        with StateStore(self.path, clock=FakeClock()) as store:
            saved = store.save_snapshot("approval_gate", gate)
            self.assertTrue(saved.updated)
        with StateStore(self.path) as store:
            self.assertEqual(store.load_snapshot("approval_gate"), snapshot)
            restored = store.restore_approval_gate(clock=FakeClock())
            self.assertEqual(restored.snapshot(), snapshot)
            authorized = restored.authorize(
                "task-1", TASK_PAYLOAD, POLICY, now_unix_s=1030.0
            )
            self.assertEqual(authorized.approval_id, first.approval_id)
            self.assertEqual(authorized.state, "approved")
            self.assertEqual(
                restored.get_request(second.approval_id, now_unix_s=1030.0).state,
                "pending",
            )
            replayed = restored.request(
                "task-2",
                TASK_PAYLOAD_TWO,
                POLICY,
                "requester",
                3000.0,
                now_unix_s=1031.0,
            )
            self.assertEqual(replayed.approval_id, second.approval_id)
            with self.assertRaises(ApprovalConflictError):
                restored.approve(first.approval_id, "approver", now_unix_s=1032.0)
            approved_second = restored.approve(
                second.approval_id, "approver", now_unix_s=1033.0
            )
            self.assertEqual(approved_second.state, "approved")
            authorized_second = restored.authorize(
                "task-2", TASK_PAYLOAD_TWO, POLICY, now_unix_s=1034.0
            )
            self.assertEqual(authorized_second.approval_id, second.approval_id)
            self.assertTrue(
                store.save_snapshot("approval_gate", restored.snapshot()).updated
            )
        with StateStore(self.path) as store:
            again = store.restore_approval_gate(clock=FakeClock())
            self.assertEqual(
                again.get_request(second.approval_id, now_unix_s=1100.0).state,
                "approved",
            )
            self.assertEqual(
                again.authorize("task-2", TASK_PAYLOAD_TWO, POLICY, now_unix_s=1100.0).state,
                "approved",
            )

    def test_idempotency_dispatch_state_survives_restart(self) -> None:
        manager = _dispatch_manager()
        snapshot = manager.snapshot()
        with StateStore(self.path, clock=FakeClock()) as store:
            saved = store.save_snapshot("idempotency_store", manager)
            self.assertTrue(saved.updated)
        with StateStore(self.path) as store:
            self.assertEqual(store.load_snapshot("idempotency_store"), snapshot)
            restored = store.restore_idempotency_store(clock=FakeClock())
            self.assertEqual(restored.snapshot(), snapshot)
            self.assertTrue(restored.is_dispatched("key-1"))
            self.assertFalse(restored.is_dispatched("key-2"))
            with self.assertRaises(DuplicateDispatchError):
                restored.dispatch("task-1", "key-1", now_unix_s=1100.0)
            replayed = restored.register(
                "task-2", "key-2", {"task": "two"}, now_unix_s=1101.0
            )
            self.assertEqual(replayed.state, "pending")
            dispatched = restored.dispatch("task-2", "key-2", now_unix_s=1102.0)
            self.assertEqual(dispatched.state, "dispatched")
            self.assertEqual(dispatched.dispatched_at_unix_s, 1102.0)
            self.assertTrue(restored.is_dispatched("key-2", task_id="task-2"))
            self.assertTrue(
                store.save_snapshot("idempotency_store", restored.snapshot()).updated
            )
        with StateStore(self.path) as store:
            again = store.restore_idempotency_store(clock=FakeClock())
            self.assertTrue(again.is_dispatched("key-2"))
            with self.assertRaises(IdempotencyConflictError):
                again.register(
                    "task-1", "key-3", {"task": "other"}, now_unix_s=1200.0
                )
            with self.assertRaises(DuplicateDispatchError):
                again.dispatch("task-2", "key-2", now_unix_s=1200.0)

    def test_evidence_snapshot_round_trips(self) -> None:
        sink = _evidence_sink()
        snapshot = sink.snapshot()
        with StateStore(self.path) as store:
            store.save_snapshot("evidence_sink", sink)
            self.assertEqual(store.load_snapshot("evidence_sink"), snapshot)
            loaded = store.load_snapshot("evidence_sink")
            loaded["mutated"] = True
            self.assertEqual(store.load_snapshot("evidence_sink"), snapshot)
        with StateStore(self.path) as store:
            self.assertEqual(store.load_snapshot("evidence_sink"), snapshot)
            self.assertEqual(snapshot["entry_count"], len(sink))
            self.assertEqual(snapshot["cursors"], {"run-1": 1})


class SnapshotTests(StateStoreTestCase):
    def test_snapshot_revisions_and_idempotent_upsert(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            first = store.save_snapshot("budget_ledger", {"a": 1})
            self.assertTrue(first.updated)
            self.assertEqual(first.revision, 1)
            duplicate = store.save_snapshot("budget_ledger", {"a": 1})
            self.assertFalse(duplicate.updated)
            self.assertEqual(duplicate.revision, 1)
            second = store.save_snapshot("budget_ledger", {"a": 2})
            self.assertTrue(second.updated)
            self.assertEqual(second.revision, 2)
            self.assertEqual(
                store.load_snapshot("budget_ledger"), {"a": 2}
            )
            other = store.save_snapshot(
                "budget_ledger", {"a": 3}, key="other"
            )
            self.assertEqual(other.revision, 1)
            self.assertEqual(
                store.load_snapshot("budget_ledger", key="other"), {"a": 3}
            )
            with self.assertRaises(StateStoreNotFoundError):
                store.load_snapshot("approval_gate")
            with self.assertRaises(StateStoreValidationError):
                store.save_snapshot("unknown", {"a": 1})
            with self.assertRaises(StateStoreValidationError):
                store.save_snapshot("budget_ledger", {"a": 1}, key="")
        with StateStore(self.path) as store:
            state = store.snapshot_state("budget_ledger")
            self.assertIsNotNone(state)
            assert state is not None
            self.assertEqual(state.revision, 2)
            self.assertEqual(state.snapshot, {"a": 2})
            self.assertEqual(
                [snap.revision for snap in store.list_snapshots()], [2, 1]
            )

    def test_invalid_snapshot_fingerprint_is_rejected_before_write(self) -> None:
        manager = _budget_manager()
        snapshot = manager.snapshot()
        tampered = json.loads(json.dumps(snapshot))
        tampered["ledgers"][0]["limit_minor_units"] = 999999
        with StateStore(self.path) as store:
            with self.assertRaises(StateStoreValidationError):
                store.save_snapshot("budget_ledger", tampered)
            self.assertIsNone(store.snapshot_state("budget_ledger"))
            saved = store.save_snapshot("budget_ledger", snapshot)
            self.assertTrue(saved.updated)
            restored = restore_budget_ledger(snapshot)
            self.assertEqual(restored.snapshot(), snapshot)
            with self.assertRaises(StateStoreValidationError):
                restore_budget_ledger(tampered)
            with self.assertRaises(StateStoreValidationError):
                store.save_snapshot("budget_ledger", {"bad": {1, 2}})
            self.assertEqual(store.snapshot_state("budget_ledger").revision, 1)


class DispatchRecordTests(StateStoreTestCase):
    def test_dispatch_records_are_idempotent_durable_and_cas_guarded(self) -> None:
        payload = {"task": "one", "params": {"replicas": 2}}
        with StateStore(self.path, clock=FakeClock()) as store:
            with self.assertRaises(UnknownDispatchError):
                store.dispatch("task-1", "missing", now_unix_s=1000.0)
            registered = store.register_dispatch(
                "task-1", "key-1", payload, now_unix_s=1000.0
            )
            self.assertTrue(registered.created)
            self.assertEqual(registered.record.state, "pending")
            self.assertEqual(
                registered.record.request_fingerprint,
                compute_fingerprint(payload),
            )
            replay = store.register_dispatch(
                "task-1", "key-1", payload, now_unix_s=1001.0
            )
            self.assertFalse(replay.created)
            self.assertEqual(replay.record, registered.record)
            with self.assertRaises(IdempotencyConflictError):
                store.register_dispatch(
                    "task-1", "key-1", {"changed": True}, now_unix_s=1002.0
                )
            with self.assertRaises(IdempotencyConflictError):
                store.register_dispatch(
                    "task-2", "key-1", payload, now_unix_s=1002.0
                )
            with self.assertRaises(IdempotencyConflictError):
                store.register_dispatch(
                    "task-1", "key-other", payload, now_unix_s=1002.0
                )
            with self.assertRaises(IdempotencyConflictError):
                store.dispatch("task-2", "key-1", now_unix_s=1003.0)
            dispatched = store.dispatch("task-1", "key-1", now_unix_s=1004.0)
            self.assertEqual(dispatched.state, "dispatched")
            self.assertEqual(dispatched.dispatched_at_unix_s, 1004.0)
            self.assertEqual(dispatched.updated_at_unix_s, 1004.0)
            with self.assertRaises(DuplicateDispatchError):
                store.dispatch("task-1", "key-1", now_unix_s=1005.0)
            self.assertTrue(store.is_dispatched("key-1"))
            self.assertTrue(store.is_dispatched("key-1", task_id="task-1"))
            self.assertFalse(store.is_dispatched("key-1", task_id="task-2"))
            self.assertEqual(
                store.get_dispatch("task-1", "key-1").state, "dispatched"
            )
            with self.assertRaises(IdempotencyConflictError):
                store.get_dispatch("task-2", "key-1")
            with self.assertRaises(UnknownDispatchError):
                store.get_dispatch("task-1", "missing")
            new_record = store.dispatch_new(
                "task-2", "key-2", {"task": "two"}, now_unix_s=1006.0
            )
            self.assertEqual(new_record.state, "dispatched")
            self.assertEqual(len(store.dispatch_records()), 2)
        with StateStore(self.path) as store:
            self.assertEqual(
                store.get_dispatch("task-1", "key-1").state, "dispatched"
            )
            self.assertTrue(store.is_dispatched("key-2"))
            self.assertFalse(
                store.register_dispatch(
                    "task-1", "key-1", payload, now_unix_s=1100.0
                ).created
            )
            with self.assertRaises(DuplicateDispatchError):
                store.dispatch("task-2", "key-2", now_unix_s=1101.0)
            with self.assertRaises(IdempotencyConflictError):
                store.register_dispatch(
                    "task-2", "key-3", {"task": "three"}, now_unix_s=1102.0
                )
            self.assertEqual(len(store.dispatch_records()), 2)
            # A fresh task/key pair continues to work after restart.
            self.assertEqual(
                store.dispatch_new(
                    "task-3", "key-3", {"task": "three"}, now_unix_s=1103.0
                ).state,
                "dispatched",
            )


class CrashSafetyTests(StateStoreTestCase):
    def test_failed_transaction_rolls_back_and_state_survives_reopen(self) -> None:
        with StateStore(self.path, clock=FakeClock()) as store:
            store.append_record("custom", "keep", {"v": 1})
            store.save_snapshot("budget_ledger", {"base": 1})
            with self.assertRaises(RuntimeError):
                with store.transaction():
                    store.append_record("custom", "temp", {"v": 2})
                    store.append_run_event(_run_event(seq=0))
                    store.save_snapshot("budget_ledger", {"base": 2})
                    raise RuntimeError("simulated crash mid-transaction")
            self.assertIsNone(store.get_record("custom", "temp"))
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", -1))
            self.assertEqual(
                store.load_snapshot("budget_ledger"), {"base": 1}
            )
            self.assertEqual(
                store.get_record("custom", "keep").payload, {"v": 1}
            )
            with self.assertRaises(RunEventGapError):
                with store.transaction():
                    store.append_record("custom", "temp2", {"v": 3})
                    store.append_run_event(_run_event(seq=5))
            self.assertIsNone(store.get_record("custom", "temp2"))
            with store.transaction():
                store.append_record("custom", "committed", {"v": 4})
                store.append_run_event(_run_event(seq=0))
            self.assertEqual(store.record_count("custom"), 2)
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 0))
        with StateStore(self.path) as store:
            self.assertIsNone(store.get_record("custom", "temp"))
            self.assertIsNone(store.get_record("custom", "temp2"))
            self.assertEqual(
                store.get_record("custom", "committed").payload, {"v": 4}
            )
            self.assertEqual(
                store.load_snapshot("budget_ledger"), {"base": 1}
            )
            self.assertEqual(store.cursor("run-1"), RunCursor("run-1", 0))

    def test_corrupt_json_and_tampered_fingerprints_fail_closed(self) -> None:
        trace = _trace("corrupt")
        with StateStore(self.path, clock=FakeClock()) as store:
            store.append_record("custom", "corrupt-me", {"v": 1})
            store.append_record("custom", "tampered", {"v": 1})
            store.save_snapshot("budget_ledger", {"base": 1})
            store.save_trace(trace)
        connection = sqlite3.connect(str(self.path))
        try:
            connection.execute(
                "UPDATE records SET payload_json = 'not-json' "
                "WHERE namespace = 'custom' AND dedupe_key = 's:corrupt-me'"
            )
            connection.execute(
                "UPDATE records SET payload_json = ? "
                "WHERE namespace = 'custom' AND dedupe_key = 's:tampered'",
                ('{"v": 2}',),
            )
            connection.execute(
                "UPDATE snapshots SET body_json = '{' "
                "WHERE component = 'budget_ledger' AND snapshot_key = 'default'"
            )
            connection.execute(
                "UPDATE traces SET context_json = '{' "
                "WHERE trace_id = ? AND span_id = ?",
                (trace.trace_id, trace.span_id),
            )
            connection.commit()
        finally:
            connection.close()
        with StateStore(self.path) as store:
            with self.assertRaises(StateStoreCorruptionError):
                store.get_record("custom", "corrupt-me")
            with self.assertRaises(StateStoreCorruptionError):
                store.list_records("custom")
            with self.assertRaises(StateStoreCorruptionError):
                store.append_record("custom", "corrupt-me", {"v": 1})
            with self.assertRaises(StateStoreCorruptionError):
                store.get_record("custom", "tampered")
            with self.assertRaises(StateStoreCorruptionError):
                store.load_snapshot("budget_ledger")
            with self.assertRaises(StateStoreCorruptionError):
                store.save_snapshot("budget_ledger", {"base": 3})
            with self.assertRaises(StateStoreCorruptionError):
                store.get_trace(trace.trace_id, trace.span_id)
            with self.assertRaises(StateStoreCorruptionError):
                store.list_trace_spans(trace.trace_id)
            # An unrelated namespace still reads successfully.
            self.assertEqual(store.record_count("custom"), 2)

    def test_corrupt_or_foreign_database_files_fail_closed(self) -> None:
        bad = self.base / "not_a_database.sqlite3"
        bad.write_bytes(b"this is not a sqlite database" * 128)
        with self.assertRaises(StateStoreCorruptionError):
            StateStore(bad)
        foreign = self.base / "foreign.sqlite3"
        connection = sqlite3.connect(str(foreign))
        try:
            connection.execute("CREATE TABLE foo (x INTEGER)")
            connection.execute("INSERT INTO foo VALUES (1)")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(StateStoreCorruptionError):
            StateStore(foreign)
        # A valid store whose metadata was removed must not be re-initialized.
        with StateStore(self.path) as store:
            store.append_record("custom", "keep", {"v": 1})
        connection = sqlite3.connect(str(self.path))
        try:
            connection.execute("DROP TABLE meta")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(StateStoreCorruptionError):
            StateStore(self.path)
        # A truncated store file must not be silently accepted either.
        truncated_path = self.base / "truncated.sqlite3"
        with StateStore(truncated_path) as store:
            for index in range(40):
                store.append_record("custom", ("bulk", index), {"v": index})
        raw = truncated_path.read_bytes()
        truncated_path.write_bytes(raw[: max(1, len(raw) // 2)])
        with self.assertRaises(StateStoreError):
            StateStore(truncated_path)

    def test_actual_subprocess_restart_preserves_state(self) -> None:
        script = "\n".join(
            [
                "import sys",
                "sys.path.insert(0, %r)" % str(PACKAGE_ROOT),
                "from aihub_control_plane.state_store import StateStore",
                "with StateStore(%r) as store:" % str(self.path),
                "    store.append_record('custom', 'from-subprocess', {'v': 7})",
                "    store.append_run_event({'run_id': 'run-proc', 'seq': 0, 'kind': 'started', 'payload': {}})",
                "    store.allocate_fencing_token('proc-resource')",
                "    store.save_snapshot('budget_ledger', {'proc': True})",
            ]
        )
        completed = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            completed.returncode,
            0,
            msg=f"subprocess failed: {completed.stdout}\n{completed.stderr}",
        )
        with StateStore(self.path) as store:
            self.assertEqual(
                store.get_record("custom", "from-subprocess").payload, {"v": 7}
            )
            self.assertEqual(store.cursor("run-proc"), RunCursor("run-proc", 0))
            self.assertEqual(store.fencing_token("proc-resource"), 1)
            self.assertEqual(
                store.load_snapshot("budget_ledger"), {"proc": True}
            )


class ValidationTests(StateStoreTestCase):
    def test_constructor_and_argument_validation(self) -> None:
        with self.assertRaises(StateStoreValidationError):
            StateStore("")
        with self.assertRaises(StateStoreValidationError):
            StateStore(":memory:")
        with self.assertRaises(StateStoreValidationError):
            StateStore(self.base)
        with self.assertRaises(StateStoreValidationError):
            StateStore(self.path, busy_timeout_ms=-1)
        with StateStore(self.path) as store:
            with self.assertRaises(StateStoreValidationError):
                store.append_record("custom", "k", ["not", "mapping"])
            with self.assertRaises(StateStoreValidationError):
                store.append_record("custom", "k", {"bad": {1, 2}})
            with self.assertRaises(StateStoreValidationError):
                store.append_record("custom", "", {"v": 1})
            with self.assertRaises(StateStoreValidationError):
                store.append_record("custom", ("bad", True), {"v": 1})
            with self.assertRaises(StateStoreValidationError):
                store.append_record("", "k", {"v": 1})
            with self.assertRaises(StateStoreValidationError):
                store.append_run_event({"run_id": "run-1", "seq": 0, "kind": "bogus"})
            with self.assertRaises(StateStoreValidationError):
                store.append_run_event({"run_id": "run-1", "seq": 0})
            with self.assertRaises(StateStoreValidationError):
                store.append_harness_result(_harness_result(status="bogus"))
            with self.assertRaises(StateStoreValidationError):
                store.append_schedule_decision({"decision_id": "x"})
            with self.assertRaises(StateStoreValidationError):
                store.append_resource_lease({"lease_id": "x"})
            with self.assertRaises(StateStoreValidationError):
                store.register_dispatch("task-1", "", {"task": "one"})
            with self.assertRaises(StateStoreValidationError):
                store.register_dispatch("", "key-1", {"task": "one"})
            with self.assertRaises(StateStoreError):
                store.register_dispatch("task-1", "key-1", {"bad": {1, 2}})
            with self.assertRaises(StateStoreValidationError):
                store.save_trace("not-a-trace")
            with self.assertRaises(StateStoreValidationError):
                store.save_snapshot("budget_ledger", "not-a-mapping")
            with self.assertRaises(StateStoreValidationError):
                store.append_record("custom", "k", {"v": 1}, trace_id="short")
        store = StateStore(self.path)
        store.close()
        self.assertTrue(store.closed)
        store.close()
        with self.assertRaises(StateStoreClosedError):
            store.get_record("custom", "k")
        with self.assertRaises(StateStoreClosedError):
            store.append_record("custom", "k", {"v": 1})
        with self.assertRaises(StateStoreClosedError):
            store.load_snapshot("budget_ledger")

    def test_restore_helpers_reject_malformed_snapshots(self) -> None:
        with self.assertRaises(StateStoreValidationError):
            restore_budget_ledger("not-a-mapping")
        with self.assertRaises(StateStoreValidationError):
            restore_budget_ledger({"ledgers": "not-a-list"})
        with self.assertRaises(StateStoreValidationError):
            restore_resource_lease({"leases": {"lease-1": {"lease_id": "other"}}})
        with self.assertRaises(StateStoreValidationError):
            restore_approval_gate({"requests": [{"approval_id": "only"}]})
        with self.assertRaises(StateStoreValidationError):
            restore_idempotency_store({"records": [{"idempotency_key": "only"}]})
        manager = _lease_manager()
        snapshot = manager.snapshot()
        with self.assertRaises(StateStoreValidationError):
            restore_budget_ledger(snapshot)  # wrong component body
        with self.assertRaises(StateStoreValidationError):
            restore_resource_lease({**snapshot, "fingerprint": _FP_A})

    def test_module_imports_stdlib_only(self) -> None:
        source = (
            PACKAGE_ROOT / "aihub_control_plane" / "state_store.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    roots.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    roots.add("__relative__")
                elif node.module:
                    roots.add(node.module.split(".")[0])
        allowed = set(sys.stdlib_module_names) | {"__future__", "__relative__"}
        self.assertFalse(
            roots - allowed,
            msg=f"non-stdlib imports in state_store.py: {sorted(roots - allowed)}",
        )
        self.assertIn("TraceContext", source)
        self.assertIn(STATE_STORE_SCHEMA_VERSION, source)
        self.assertIn("budget_ledger", SNAPSHOT_COMPONENTS)
        self.assertIn("run_event", RECORD_NAMESPACES)

    def test_two_instances_share_durable_state(self) -> None:
        first = StateStore(self.path, clock=FakeClock())
        second = StateStore(self.path, clock=FakeClock())
        try:
            self.assertTrue(
                first.append_record("custom", "shared", {"v": 1}).appended
            )
            self.assertEqual(
                second.get_record("custom", "shared").payload, {"v": 1}
            )
            self.assertFalse(
                second.append_record("custom", "shared", {"v": 1}).appended
            )
            self.assertTrue(
                second.append_record("custom", "shared-2", {"v": 2}).appended
            )
            self.assertEqual(
                first.get_record("custom", "shared-2").payload, {"v": 2}
            )
            with self.assertRaises(StateStoreConflictError):
                first.append_record("custom", "shared", {"v": 3})
        finally:
            first.close()
            second.close()


if __name__ == "__main__":
    unittest.main()
