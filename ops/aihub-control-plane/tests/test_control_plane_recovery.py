"""Offline restart/recovery tests for the AIHub P1 control-plane loop.

Run with the system Python from the repository root:

    python3 -B -m unittest discover -s ops/aihub-control-plane/tests \
        -p 'test_control_plane_recovery.py' -v

These tests use the durable state store with fake Harness implementations and
temporary file/SQLite stores only; no provider SDK or adapter is imported.
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys
import tempfile
import unittest
from typing import Any, Callable

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = PACKAGE_ROOT.parent / "aihub-harness-contract"
for _path in (CONTRACT_ROOT, PACKAGE_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from harness_contract import (  # noqa: E402
    HARNESS_CONTRACT_VERSION,
    HarnessDescriptor,
    HarnessResult,
    RunEvent,
    TaskEnvelope,
)
from aihub_control_plane.control_plane import (  # noqa: E402
    OUTCOME_ACCEPTED,
    OUTCOME_HARNESS_ERROR,
    OUTCOME_HARNESS_FAILED,
    RUN_ACCEPTED,
    RUN_FAILED,
    ControlPlanePolicy,
    RetryPolicy,
    SubtaskOptions,
)
from aihub_control_plane.control_plane_recovery import (  # noqa: E402
    CRASH_AFTER_START,
    OUTCOME_UNKNOWN,
    RECONCILE_APPROVE_RETRY,
    RESOLUTION_READ_ONLY_RETRY,
    DurableControlPlane,
    RecoveryStateError,
    SimulatedCrash,
    UnknownOutcomeError,
)
from aihub_control_plane.evidence import (  # noqa: E402
    EvidencePersistenceError,
    EvidenceSink,
)
from aihub_control_plane.governance import (  # noqa: E402
    ApprovalRequiredError,
    BudgetConflictError,
    DuplicateDispatchError,
    StaleFencingTokenError,
)
from aihub_control_plane.registry import HarnessRegistry  # noqa: E402
from aihub_control_plane.schemas import (  # noqa: E402
    EndpointResourceProfile,
    SubtaskContract,
    VerifierMetadata,
    canonical_json,
)
from aihub_control_plane.scheduler import make_idempotency_key  # noqa: E402
from aihub_control_plane.state_store import StateStore  # noqa: E402

NOW = 1000.0
TASK_ID = "task-1"
HARNESS_ID = "aihub.leaf.coding.v1"
PROFILE_ID = "profile-1"
ENDPOINT_ID = "endpoint-1"
PLAN_ID = "plan-recovery"

SCORE_CRITERION = json.dumps(
    {
        "criterion_id": "score",
        "selector": "$.score",
        "operator": "gte",
        "expected": 0.9,
    }
)


class FakeClock:
    def __init__(self, now: float = NOW) -> None:
        self.now = float(now)

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += float(seconds)


def _descriptor(**overrides: Any) -> HarnessDescriptor:
    data: dict[str, Any] = {
        "harness_id": HARNESS_ID,
        "backend": "fake",
        "contract_version": HARNESS_CONTRACT_VERSION,
        "task_kinds": ("coding.patch", "test.run"),
        "input_schema": "aihub.input.coding.v1",
        "output_schema": "aihub.output.coding.v1",
        "capability_tags": ("coding", "test", "python"),
        "implementation_digest": "fake-impl-v1",
        "notes": "fake harness descriptor",
    }
    data.update(overrides)
    return HarnessDescriptor(**data)


def _profile(**overrides: Any) -> EndpointResourceProfile:
    data: dict[str, Any] = {
        "profile_id": PROFILE_ID,
        "endpoint_id": ENDPOINT_ID,
        "harness_id": HARNESS_ID,
        "backend": "fake",
        "max_concurrency": 2,
        "currency": "USD",
        "currency_minor_unit": 2,
        "cost_per_run_minor_units": 100,
        "harness_contract_version": HARNESS_CONTRACT_VERSION,
        "capability_tags": ("coding", "test"),
        "latency_p50_s": 1.0,
        "latency_p95_s": 2.0,
        "notes": "fake profile",
    }
    data.update(overrides)
    return EndpointResourceProfile(**data)


def _verifier() -> VerifierMetadata:
    return VerifierMetadata(
        verifier_id="verifier.pytest",
        verifier_version="verifier.v1",
        kind="command",
        entrypoint="python3 -m pytest -q",
        timeout_s=120.0,
        deterministic=True,
        parameters={"cwd": "repo"},
    )


def _subtask(**overrides: Any) -> SubtaskContract:
    data: dict[str, Any] = {
        "task_id": TASK_ID,
        "subtask_id": "s1",
        "task_kind": "coding.patch",
        "harness_contract_version": HARNESS_CONTRACT_VERSION,
        "input": {"prompt": "fix bug", "files": ["a.py"]},
        "acceptance_criteria": (SCORE_CRITERION,),
        "verifier": _verifier(),
        "dependencies": (),
        "deadline_unix_s": 5000.0,
        "budget_limit_minor_units": 500,
        "budget_currency": "USD",
        "budget_currency_minor_unit": 2,
    }
    data.update(overrides)
    return SubtaskContract(**data)


def _default_result(task: TaskEnvelope, run_id: str) -> HarnessResult:
    return HarnessResult(
        task_id=task.task_id,
        run_id=run_id,
        status="succeeded",
        output={"score": 0.95, "cost_minor_units": 80, "text": "PASS: all green"},
        artifacts=("artifact://report",),
        error=None,
    )


def _default_events(task: TaskEnvelope, run_id: str) -> tuple[RunEvent, ...]:
    return (
        RunEvent(run_id=run_id, seq=0, kind="started", payload={"task_id": task.task_id}),
        RunEvent(run_id=run_id, seq=1, kind="progress", payload={"message": "working"}),
        RunEvent(run_id=run_id, seq=2, kind="completed", payload={"ok": True}),
    )


class FakeHarness:
    """Fake harness_contract.Harness implementation; no provider code involved."""

    def __init__(
        self,
        descriptor: HarnessDescriptor,
        *,
        result_factory: Callable[[TaskEnvelope, str], HarnessResult] | None = None,
        events_factory: Callable[[TaskEnvelope, str], tuple[RunEvent, ...]] | None = None,
    ) -> None:
        self._descriptor = descriptor
        self.result_factory = result_factory or _default_result
        self.events_factory = events_factory or _default_events
        self.start_calls: list[TaskEnvelope] = []
        self.events_calls: list[str] = []
        self.result_calls: list[str] = []
        self.cancel_calls: list[str] = []
        self._run_by_key: dict[tuple[str, str], str] = {}
        self._tasks: dict[str, TaskEnvelope] = {}
        self._results: dict[str, HarnessResult] = {}
        self._events: dict[str, tuple[RunEvent, ...]] = {}
        self._counter = 0

    def describe(self) -> HarnessDescriptor:
        return self._descriptor

    def start(self, task: TaskEnvelope) -> str:
        self.start_calls.append(task)
        key = (task.task_id, task.idempotency_key)
        existing = self._run_by_key.get(key)
        if existing is not None:
            return existing
        self._counter += 1
        run_id = f"run-{self._counter}"
        self._run_by_key[key] = run_id
        self._tasks[run_id] = task
        self._results[run_id] = self.result_factory(task, run_id)
        self._events[run_id] = tuple(self.events_factory(task, run_id))
        return run_id

    def events(self, run_id: str) -> tuple[RunEvent, ...]:
        self.events_calls.append(run_id)
        return self._events[run_id]

    def result(self, run_id: str) -> HarnessResult:
        self.result_calls.append(run_id)
        return self._results[run_id]

    def cancel(self, run_id: str) -> None:
        self.cancel_calls.append(run_id)


def _envelope_payload(envelope: TaskEnvelope) -> dict[str, Any]:
    return {
        "task_id": envelope.task_id,
        "task_kind": envelope.task_kind,
        "contract_version": envelope.contract_version,
        "input": dict(envelope.input),
        "idempotency_key": envelope.idempotency_key,
        "deadline_unix_s": envelope.deadline_unix_s,
        "budget_usd": envelope.budget_usd,
    }


class RecoveryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = pathlib.Path(self._tmp.name)
        self.store_path = self.dir / "state.sqlite"
        self.evidence_path = self.dir / "evidence.jsonl"
        self.clock = FakeClock()
        self.descriptor = _descriptor()

    def open_store(self) -> StateStore:
        return StateStore(self.store_path, clock=self.clock)

    def new_harness(self, **kwargs: Any) -> FakeHarness:
        return FakeHarness(self.descriptor, **kwargs)

    def build(self, store: StateStore, harness: FakeHarness, **kwargs: Any) -> DurableControlPlane:
        registry = HarnessRegistry()
        registry.register(self.descriptor, harness)
        kwargs.setdefault("clock", self.clock)
        kwargs.setdefault("evidence_path", self.evidence_path)
        return DurableControlPlane(store, registry=registry, profiles=[_profile()], **kwargs)

    def assertCanonicalEqual(self, left: Any, right: Any, msg: str = "") -> None:
        self.assertEqual(canonical_json(left), canonical_json(right), msg)


class RestartReplayTests(RecoveryTestCase):
    def test_completed_attempt_not_reexecuted_after_restart_and_duplicate_denied(self) -> None:
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1)
            sub = cp1.submit(
                TASK_ID,
                [_subtask(subtask_id="s1")],
                options={
                    "s1": SubtaskOptions(
                        approval_class="operator", workspace_ref="ws-replay"
                    )
                },
                plan_id=PLAN_ID,
            )
            request = cp1.request_approval(sub, "s1", requested_by="requester")
            cp1.approve(request.approval_id, "approver")
            result = cp1.run(sub)
            self.assertTrue(result.accepted)
            self.assertEqual([task.task_id for task in harness1.start_calls], ["s1:a1"])
            attempt = result.outcomes[0].attempts[0]
            evidence_before = cp1.evidence.snapshot()
            entry_count_before = cp1.evidence.entry_count
            sequences_before = [entry.sequence for entry in cp1.evidence.entries]
            cursors_before = cp1.evidence.cursors()
            budget_before = cp1.budget_ledger.snapshot()
            lease_before = cp1.leases.snapshot()
            approval_before = cp1.approvals.snapshot()
            idempotency_before = cp1.idempotency.snapshot()
            dispatch_before = [
                (item.task_id, item.idempotency_key, item.state)
                for item in store.dispatch_records()
            ]
            attempt_record_count_before = store.record_count("control_plane_attempt")
            self.assertEqual(len(dispatch_before), 1)
            self.assertEqual(dispatch_before[0][0], "s1:a1")
            self.assertEqual(dispatch_before[0][2], "dispatched")
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), evidence_before
            )

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), evidence_before)
            self.assertCanonicalEqual(cp2.budget_ledger.snapshot(), budget_before)
            self.assertCanonicalEqual(cp2.leases.snapshot(), lease_before)
            self.assertCanonicalEqual(cp2.approvals.snapshot(), approval_before)
            self.assertCanonicalEqual(cp2.idempotency.snapshot(), idempotency_before)
            self.assertEqual(cp2.evidence.cursors(), cursors_before)
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(report.completed_attempts), 1)
            self.assertEqual(report.completed_attempts[0].status, OUTCOME_ACCEPTED)
            self.assertEqual(report.abandoned_attempts, ())
            self.assertEqual(report.unknown_outcomes, ())
            self.assertFalse(report.blocked)

            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(replay.status, RUN_ACCEPTED)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual([task.task_id for task in harness1.start_calls], ["s1:a1"])
            self.assertEqual(len(replay.outcomes[0].attempts), 1)
            self.assertEqual(
                replay.outcomes[0].attempts[0].to_dict(), attempt.to_dict()
            )
            self.assertEqual(cp2.evidence.entry_count, entry_count_before)
            self.assertEqual(
                [entry.sequence for entry in cp2.evidence.entries], sequences_before
            )
            self.assertEqual(cp2.evidence.cursors(), cursors_before)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), evidence_before)
            self.assertCanonicalEqual(cp2.budget_ledger.snapshot(), budget_before)
            self.assertCanonicalEqual(cp2.idempotency.snapshot(), idempotency_before)
            self.assertEqual(
                [
                    (item.task_id, item.idempotency_key, item.state)
                    for item in store.dispatch_records()
                ],
                dispatch_before,
            )
            self.assertEqual(
                store.record_count("control_plane_attempt"),
                attempt_record_count_before,
            )

            # The durable dispatch CAS and restored in-memory idempotency store
            # both refuse a second start for the completed attempt.
            key = attempt.idempotency_key
            self.assertTrue(store.is_dispatched(key, task_id=attempt.task_id))
            with self.assertRaises(DuplicateDispatchError):
                store.dispatch(attempt.task_id, key, now_unix_s=self.clock.now)
            with self.assertRaises(DuplicateDispatchError):
                cp2.idempotency.dispatch(attempt.task_id, key, now_unix_s=self.clock.now)
            self.assertTrue(cp2.idempotency.is_dispatched(key, task_id=attempt.task_id))

            replay_again = cp2.run(PLAN_ID)
            self.assertTrue(replay_again.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(cp2.evidence.entry_count, entry_count_before)


class EvidenceAndLedgerReplayTests(RecoveryTestCase):
    def test_evidence_cursor_sequence_and_ledger_settlement_dedupe_after_replay(self) -> None:
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1)
            sub = cp1.submit(
                TASK_ID,
                [_subtask(subtask_id="s1")],
                options={"s1": SubtaskOptions(workspace_ref="ws-evidence")},
                plan_id=PLAN_ID,
            )
            result = cp1.run(sub)
            self.assertTrue(result.accepted)
            attempt = result.outcomes[0].attempts[0]
            envelope = harness1.start_calls[0]
            entry_count_before = cp1.evidence.entry_count
            sequences_before = [entry.sequence for entry in cp1.evidence.entries]
            cursors_before = cp1.evidence.cursors()
            budget_entries_before = [
                (entry.key, entry.fingerprint)
                for entry in cp1.evidence.entries
                if entry.kind == "budget_ledger"
            ]
            evidence_snapshot_before = cp1.evidence.snapshot()
            reservation_id = attempt.budget_reservation_id
            self.assertIsNotNone(reservation_id)
            self.assertEqual(cursors_before, {"run-1": 2})
            self.assertEqual(sequences_before, list(range(1, entry_count_before + 1)))

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), evidence_snapshot_before)
            self.assertEqual(cp2.evidence.cursors(), {"run-1": 2})
            self.assertEqual(cp2.evidence.last_seq("run-1"), 2)
            self.assertEqual(
                [entry.sequence for entry in cp2.evidence.entries], sequences_before
            )
            self.assertEqual(
                [
                    item["seq"]
                    for item in cp2.evidence.read_run_events("run-1")
                ],
                [0, 1, 2],
            )

            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(cp2.evidence.entry_count, entry_count_before)
            self.assertEqual(cp2.evidence.cursors(), {"run-1": 2})
            self.assertEqual(
                [entry.sequence for entry in cp2.evidence.entries], sequences_before
            )
            self.assertEqual(
                [
                    (entry.key, entry.fingerprint)
                    for entry in cp2.evidence.entries
                    if entry.kind == "budget_ledger"
                ],
                budget_entries_before,
            )

            # Replaying the same run events through the evidence cursor/sequence
            # validator is a deduplicated no-op after reload.
            events = _default_events(envelope, "run-1")
            ingest_results = cp2.evidence.ingest_events(
                events,
                task_id=attempt.task_id,
                harness_id=attempt.harness_id,
                idempotency_key=attempt.idempotency_key,
                lease_id=attempt.lease_id,
                fencing_token=attempt.fencing_token,
                attempt=attempt.attempt_no,
            )
            self.assertEqual(len(ingest_results), 3)
            self.assertTrue(all(item.duplicate for item in ingest_results))
            self.assertEqual(cp2.evidence.entry_count, entry_count_before)
            self.assertEqual(cp2.evidence.cursors(), {"run-1": 2})

            # Replaying the exact settlement key returns the original receipt
            # and never double-charges the restored ledger.
            restored_ledger = cp2.budget_ledger
            ledger_snapshot_before = restored_ledger.snapshot()
            settlement_key = f"{reservation_id}:settle"
            receipt = restored_ledger.commit(
                reservation_id,
                80,
                settlement_key=settlement_key,
                now_unix_s=self.clock.now + 5.0,
            )
            self.assertEqual(receipt.kind, "commit")
            self.assertEqual(receipt.amount_minor_units, 80)
            self.assertEqual(receipt.settlement_key, settlement_key)
            self.assertCanonicalEqual(
                restored_ledger.snapshot(), ledger_snapshot_before
            )
            with self.assertRaises(BudgetConflictError):
                restored_ledger.commit(
                    reservation_id,
                    81,
                    settlement_key=settlement_key,
                    now_unix_s=self.clock.now + 6.0,
                )
            with self.assertRaises(BudgetConflictError):
                restored_ledger.settle_fallback(
                    reservation_id,
                    settlement_key=settlement_key,
                    now_unix_s=self.clock.now + 7.0,
                )
            reservation = restored_ledger.get_reservation(reservation_id)
            self.assertEqual(reservation.status, "committed")
            self.assertEqual(reservation.settlement_kind, "commit")
            self.assertEqual(restored_ledger.available(TASK_ID, "USD"), 420)
            self.assertEqual(
                restored_ledger.get_ledger(TASK_ID, "USD").spent_minor_units,
                80,
            )
            cp2.persist()
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), cp2.evidence.snapshot()
            )
            self.assertCanonicalEqual(
                store.load_snapshot("budget_ledger"), restored_ledger.snapshot()
            )


class EvidenceSnapshotReconciliationTests(RecoveryTestCase):
    def _run_completed_plan(self, store: StateStore) -> tuple[DurableControlPlane, FakeHarness, Any]:
        harness = self.new_harness()
        cp = self.build(store, harness)
        sub = cp.submit(
            TASK_ID,
            [_subtask(subtask_id="s1")],
            options={"s1": SubtaskOptions(workspace_ref="ws-evidence-prefix")},
            plan_id=PLAN_ID,
        )
        result = cp.run(sub)
        self.assertTrue(result.accepted)
        return cp, harness, result

    def test_append_only_evidence_ahead_of_snapshot_is_reconciled_and_persisted(self) -> None:
        with self.open_store() as store:
            cp1, _, _ = self._run_completed_plan(store)
            saved_snapshot = store.load_snapshot("evidence_sink")
            saved_revision = store.snapshot_state("evidence_sink").revision
            self.assertCanonicalEqual(saved_snapshot, cp1.evidence.snapshot())
            saved_count = cp1.evidence.entry_count

        # Simulate the crash window: evidence entries are appended to the JSONL
        # file but the durable evidence snapshot was never saved.
        ahead = EvidenceSink(self.evidence_path)
        self.assertEqual(ahead.entry_count, saved_count)
        ahead.append_run_event(
            RunEvent(
                run_id="run-1",
                seq=3,
                kind="progress",
                payload={"message": "appended before snapshot save"},
            )
        )
        ahead.append_evaluation(
            "task-extra",
            run_id="run-extra",
            evaluator_version="verifier.v1",
            verdict="accepted",
            details={"crash_before_snapshot": True},
        )
        actual_snapshot = ahead.snapshot()
        self.assertEqual(actual_snapshot["entry_count"], saved_count + 2)
        self.assertEqual(actual_snapshot["cursors"], {"run-1": 3})

        harness2 = self.new_harness()
        with self.open_store() as store:
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), saved_snapshot
            )
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), actual_snapshot)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), actual_snapshot
            )
            state = store.snapshot_state("evidence_sink")
            self.assertIsNotNone(state)
            self.assertGreater(state.revision, saved_revision)
            self.assertEqual(cp2.evidence.cursors(), {"run-1": 3})
            self.assertEqual(
                [entry.sequence for entry in cp2.evidence.entries],
                list(range(1, saved_count + 3)),
            )
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(report.completed_attempts), 1)
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(cp2.evidence.entry_count, saved_count + 2)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), actual_snapshot)

        harness3 = self.new_harness()
        with self.open_store() as store:
            cp3 = self.build(store, harness3)
            self.assertCanonicalEqual(cp3.evidence.snapshot(), actual_snapshot)
            self.assertEqual(cp3.evidence.cursors(), {"run-1": 3})
            replay3 = cp3.run(PLAN_ID)
            self.assertTrue(replay3.accepted)
            self.assertEqual(harness3.start_calls, [])
            self.assertEqual(cp3.evidence.entry_count, saved_count + 2)

    def test_crash_after_evidence_append_before_snapshot_restores_unknown_outcome_flow(self) -> None:
        options = {
            "s1": SubtaskOptions(
                approval_class="operator",
                workspace_ref="ws-crash-evidence",
                retry_policy=RetryPolicy(
                    max_attempts=2,
                    retryable_classes=(OUTCOME_HARNESS_ERROR, OUTCOME_HARNESS_FAILED),
                ),
            )
        }
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1)
            sub = cp1.submit(
                TASK_ID, [_subtask(subtask_id="s1")], options=options, plan_id=PLAN_ID
            )
            request = cp1.request_approval(sub, "s1", requested_by="requester")
            cp1.approve(request.approval_id, "approver")

            def crash_before_terminal_record(*args: Any, **kwargs: Any) -> Any:
                raise SimulatedCrash(
                    "crash in _record_terminal_outcome after evidence appends"
                )

            cp1._record_terminal_outcome = crash_before_terminal_record  # type: ignore[method-assign]
            with self.assertRaises(SimulatedCrash):
                cp1.run(sub)
            self.assertEqual([task.task_id for task in harness1.start_calls], ["s1:a1"])
            file_snapshot = cp1.evidence.snapshot()
            saved_snapshot = store.load_snapshot("evidence_sink")
            self.assertGreater(
                file_snapshot["entry_count"], saved_snapshot["entry_count"]
            )
            self.assertEqual(store.record_count("control_plane_attempt"), 1)
            self.assertEqual(len(store.dispatch_records()), 1)

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), file_snapshot
            )
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(report.completed_attempts, ())
            self.assertEqual(len(report.unknown_outcomes), 1)
            self.assertTrue(report.blocked)
            with self.assertRaises(UnknownOutcomeError):
                cp2.run(PLAN_ID)
            self.assertEqual(harness2.start_calls, [])
            cp2.record_reconciliation(
                PLAN_ID,
                "s1",
                1,
                approver_id="supervisor-1",
                reason="operator confirmed the crashed attempt and approves a new attempt",
                decision=RECONCILE_APPROVE_RETRY,
            )
            request2 = cp2.request_approval(
                PLAN_ID, "s1", requested_by="requester", attempt_no=2
            )
            cp2.approve(request2.approval_id, "approver")
            result = cp2.run(PLAN_ID)
            self.assertTrue(result.accepted)
            self.assertEqual([task.task_id for task in harness2.start_calls], ["s1:a2"])
            attempts = result.outcomes[0].attempts
            self.assertEqual(
                [attempt.task_id for attempt in attempts], ["s1:a1", "s1:a2"]
            )
            self.assertEqual(attempts[0].status, OUTCOME_HARNESS_ERROR)
            self.assertEqual(attempts[0].error, OUTCOME_UNKNOWN)
            self.assertEqual(attempts[0].settlement_kind, "fallback")
            self.assertEqual(attempts[0].settlement_amount_minor_units, 100)
            self.assertEqual(attempts[1].status, OUTCOME_ACCEPTED)
            self.assertEqual(attempts[1].settlement_kind, "commit")
            self.assertEqual(attempts[1].settlement_amount_minor_units, 80)
            self.assertEqual(
                cp2.leases.lease_state("lease-ws-crash-evidence-1"), "cancelled"
            )
            self.assertEqual(
                cp2.leases.lease_state("lease-ws-crash-evidence-2"), "released"
            )
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 180)
            )
            self.assertCanonicalEqual(
                cp2.evidence.snapshot(), store.load_snapshot("evidence_sink")
            )
            final_count = cp2.evidence.entry_count
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual([task.task_id for task in harness2.start_calls], ["s1:a2"])
            self.assertEqual(cp2.evidence.entry_count, final_count)

        harness3 = self.new_harness()
        with self.open_store() as store:
            cp3 = self.build(store, harness3)
            report3 = cp3.recovery_report(PLAN_ID)
            self.assertEqual(len(report3.abandoned_attempts), 1)
            self.assertEqual(len(report3.completed_attempts), 1)
            replay3 = cp3.run(PLAN_ID)
            self.assertTrue(replay3.accepted)
            self.assertEqual(harness3.start_calls, [])
            self.assertEqual(cp3.evidence.entry_count, final_count)

    def test_crash_after_terminal_journal_before_snapshot_save_repairs_ledger_and_evidence(self) -> None:
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1)
            sub = cp1.submit(
                TASK_ID,
                [_subtask(subtask_id="s1")],
                options={"s1": SubtaskOptions(workspace_ref="ws-terminal-crash")},
                plan_id=PLAN_ID,
            )
            original_record = cp1._record_terminal_outcome
            original_persist = cp1._persist_all

            def crash_after_terminal_journal(*args: Any, **kwargs: Any) -> Any:
                def crash_persist() -> None:
                    raise SimulatedCrash(
                        "crash after terminal journal, before snapshot save"
                    )

                cp1._persist_all = crash_persist  # type: ignore[method-assign]
                try:
                    return original_record(*args, **kwargs)
                finally:
                    cp1._persist_all = original_persist  # type: ignore[method-assign]

            cp1._record_terminal_outcome = crash_after_terminal_journal  # type: ignore[method-assign]
            with self.assertRaises(SimulatedCrash):
                cp1.run(sub)
            self.assertEqual([task.task_id for task in harness1.start_calls], ["s1:a1"])
            file_snapshot = cp1.evidence.snapshot()
            saved_snapshot = store.load_snapshot("evidence_sink")
            self.assertGreater(
                file_snapshot["entry_count"], saved_snapshot["entry_count"]
            )
            attempt_events = [
                record.payload.get("event")
                for record in store.list_records("control_plane_attempt")
            ]
            self.assertIn("terminal", attempt_events)

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), file_snapshot)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), file_snapshot
            )
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(report.completed_attempts), 1)
            self.assertEqual(report.completed_attempts[0].status, OUTCOME_ACCEPTED)
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 80)
            )
            reservation = cp2.budget_ledger.get_reservation("reserve:s1:a1:c1")
            self.assertEqual(reservation.status, "committed")
            self.assertEqual(reservation.settlement_kind, "commit")
            self.assertEqual(reservation.settled_minor_units, 80)
            self.assertEqual(
                cp2.leases.lease_state("lease-ws-terminal-crash-1"), "released"
            )
            self.assertCanonicalEqual(
                store.load_snapshot("budget_ledger"), cp2.budget_ledger.snapshot()
            )
            self.assertCanonicalEqual(
                store.load_snapshot("resource_lease"), cp2.leases.snapshot()
            )
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(replay.outcomes[0].attempts[0].task_id, "s1:a1")
            self.assertEqual(cp2.evidence.entry_count, file_snapshot["entry_count"])

        harness3 = self.new_harness()
        with self.open_store() as store:
            cp3 = self.build(store, harness3)
            self.assertEqual(
                cp3.budget_ledger.get_ledger(TASK_ID, "USD").spent_minor_units, 80
            )
            self.assertEqual(
                cp3.leases.lease_state("lease-ws-terminal-crash-1"), "released"
            )
            replay3 = cp3.run(PLAN_ID)
            self.assertTrue(replay3.accepted)
            self.assertEqual(harness3.start_calls, [])

    def test_divergent_evidence_prefix_fails_closed(self) -> None:
        with self.open_store() as store:
            self._run_completed_plan(store)
            saved_snapshot = store.load_snapshot("evidence_sink")
            saved_revision = store.snapshot_state("evidence_sink").revision
        lines = self.evidence_path.read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(lines), 2)
        divergent_sink = EvidenceSink(self.dir / "divergent.jsonl")
        divergent_entry = divergent_sink.append_evaluation(
            TASK_ID,
            run_id="divergent-run",
            evaluator_version="verifier.v1",
            verdict="accepted",
            details={"divergent": True},
        ).entry
        rewritten = [canonical_json(divergent_entry.to_dict())] + lines[1:]
        self.evidence_path.write_text(
            "\n".join(rewritten) + "\n", encoding="utf-8"
        )
        # The rewritten file is a structurally valid evidence journal, but its
        # first entry conflicts with the durable snapshot prefix.
        probe = EvidenceSink(self.evidence_path)
        self.assertEqual(probe.entry_count, len(rewritten))
        harness2 = self.new_harness()
        with self.open_store() as store:
            with self.assertRaises(RecoveryStateError):
                self.build(store, harness2)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), saved_snapshot
            )
            self.assertEqual(
                store.snapshot_state("evidence_sink").revision, saved_revision
            )

    def test_evidence_behind_durable_snapshot_fails_closed(self) -> None:
        with self.open_store() as store:
            self._run_completed_plan(store)
            saved_snapshot = store.load_snapshot("evidence_sink")
        lines = self.evidence_path.read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(lines), 2)
        self.evidence_path.write_text(
            "\n".join(lines[:-1]) + "\n", encoding="utf-8"
        )
        harness2 = self.new_harness()
        with self.open_store() as store:
            with self.assertRaises(RecoveryStateError):
                self.build(store, harness2)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), saved_snapshot
            )

    def test_invalid_append_sequence_in_evidence_file_fails_closed(self) -> None:
        with self.open_store() as store:
            cp1, _, _ = self._run_completed_plan(store)
            saved_snapshot = store.load_snapshot("evidence_sink")
            count = cp1.evidence.entry_count
        extra = EvidenceSink(self.dir / "extra.jsonl").append_evaluation(
            "task-extra",
            run_id="run-extra",
            evaluator_version="verifier.v1",
            verdict="accepted",
            details={"extra": True},
        ).entry
        payload = extra.to_dict()
        payload["sequence"] = count + 2
        lines = self.evidence_path.read_text(encoding="utf-8").splitlines()
        lines.append(canonical_json(payload))
        self.evidence_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        harness2 = self.new_harness()
        with self.open_store() as store:
            with self.assertRaises(EvidencePersistenceError):
                self.build(store, harness2)
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), saved_snapshot
            )


class UnknownOutcomeRecoveryTests(RecoveryTestCase):
    def test_dispatched_non_read_only_unknown_outcome_fails_closed_until_reconciled(self) -> None:
        options = {
            "s1": SubtaskOptions(
                approval_class="operator",
                workspace_ref="ws-guarded",
                retry_policy=RetryPolicy(
                    max_attempts=2,
                    retryable_classes=(OUTCOME_HARNESS_ERROR, OUTCOME_HARNESS_FAILED),
                ),
            )
        }
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1, simulate_crash_at=CRASH_AFTER_START)
            sub = cp1.submit(
                TASK_ID, [_subtask(subtask_id="s1")], options=options, plan_id=PLAN_ID
            )
            request = cp1.request_approval(sub, "s1", requested_by="requester")
            cp1.approve(request.approval_id, "approver")
            with self.assertRaises(SimulatedCrash):
                cp1.run(sub)
            self.assertEqual([task.task_id for task in harness1.start_calls], ["s1:a1"])
            old_key = make_idempotency_key(_subtask(subtask_id="s1"), 1)
            dispatched = store.dispatch_records()
            self.assertEqual(len(dispatched), 1)
            self.assertEqual(dispatched[0].task_id, "s1:a1")
            self.assertEqual(dispatched[0].state, "dispatched")
            self.assertEqual(dispatched[0].idempotency_key, old_key)
            self.assertEqual(store.record_count("control_plane_attempt"), 1)
            crash_evidence_count = cp1.evidence.entry_count
            self.assertCanonicalEqual(
                store.load_snapshot("evidence_sink"), cp1.evidence.snapshot()
            )
            self.assertEqual(
                store.load_snapshot("resource_lease")["current"].get("ws-guarded"),
                "lease-ws-guarded-1",
            )
            reservations = store.load_snapshot("budget_ledger")["reservations"]
            self.assertEqual(
                [(item["reservation_id"], item["status"]) for item in reservations],
                [("reserve:s1:a1:c1", "reserved")],
            )

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(report.completed_attempts, ())
            self.assertEqual(report.retryable_read_only, ())
            self.assertEqual(len(report.unknown_outcomes), 1)
            unknown = report.unknown_outcomes[0]
            self.assertEqual(unknown.status, OUTCOME_UNKNOWN)
            self.assertEqual(unknown.task_id, "s1:a1")
            self.assertEqual(unknown.idempotency_key, old_key)
            self.assertEqual(unknown.task_kind, "coding.patch")
            self.assertFalse(unknown.read_only)
            self.assertTrue(report.blocked)
            self.assertEqual(
                report.to_dict()["unknown_outcomes"][0]["status"], OUTCOME_UNKNOWN
            )

            with self.assertRaises(UnknownOutcomeError) as caught:
                cp2.run(PLAN_ID)
            self.assertEqual(len(caught.exception.unknown_outcomes), 1)
            self.assertEqual(caught.exception.unknown_outcomes[0].status, OUTCOME_UNKNOWN)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(len(store.dispatch_records()), 1)
            self.assertEqual(store.record_count("control_plane_attempt"), 1)
            self.assertEqual(cp2.evidence.entry_count, crash_evidence_count)
            self.assertEqual(cp2.leases.lease_state("lease-ws-guarded-1"), "active")
            self.assertEqual(
                cp2.budget_ledger.get_reservation("reserve:s1:a1:c1").status,
                "reserved",
            )
            self.assertEqual(
                cp2.approvals.get_request(
                    request.approval_id, now_unix_s=self.clock.now
                ).state,
                "approved",
            )

            reconciliation = cp2.record_reconciliation(
                PLAN_ID,
                "s1",
                1,
                approver_id="supervisor-1",
                reason="operator confirmed the side effect and approves a new attempt",
                decision=RECONCILE_APPROVE_RETRY,
            )
            self.assertEqual(reconciliation["approver_id"], "supervisor-1")
            reconciled_report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(reconciled_report.unknown_outcomes, ())
            self.assertEqual(len(reconciled_report.reconciled), 1)
            self.assertFalse(reconciled_report.blocked)

            # Attempt 2 has a new envelope digest, so a fresh approval is still
            # required after the reconciliation; no side effect may happen yet.
            with self.assertRaises(ApprovalRequiredError):
                cp2.run(PLAN_ID)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(len(store.dispatch_records()), 1)
            abandoned_report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(abandoned_report.abandoned_attempts), 1)
            abandoned = abandoned_report.abandoned_attempts[0]
            self.assertEqual(abandoned.task_id, "s1:a1")
            self.assertEqual(abandoned.error, OUTCOME_UNKNOWN)
            self.assertEqual(abandoned.settlement_kind, "fallback")
            self.assertEqual(abandoned.settlement_amount_minor_units, 100)
            self.assertEqual(cp2.leases.lease_state("lease-ws-guarded-1"), "cancelled")
            self.assertEqual(
                cp2.budget_ledger.get_reservation("reserve:s1:a1:c1").status,
                "committed",
            )
            ledger_after_cleanup = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger_after_cleanup.reserved_minor_units, ledger_after_cleanup.spent_minor_units),
                (0, 100),
            )
            self.assertEqual(
                store.get_record(
                    "control_plane_reconciliation",
                    ("reconcile", "default", PLAN_ID, "s1", 1),
                ).payload["decision"],
                RECONCILE_APPROVE_RETRY,
            )

            attempt2_request = cp2.request_approval(
                PLAN_ID, "s1", requested_by="requester", attempt_no=2
            )
            cp2.approve(attempt2_request.approval_id, "approver")
            result = cp2.run(PLAN_ID)
            self.assertTrue(result.accepted)
            self.assertEqual([task.task_id for task in harness2.start_calls], ["s1:a2"])
            attempts = result.outcomes[0].attempts
            self.assertEqual(len(attempts), 2)
            self.assertEqual(attempts[0].task_id, "s1:a1")
            self.assertEqual(attempts[0].status, OUTCOME_HARNESS_ERROR)
            self.assertEqual(attempts[0].error, OUTCOME_UNKNOWN)
            self.assertEqual(attempts[0].settlement_kind, "fallback")
            self.assertEqual(attempts[0].settlement_amount_minor_units, 100)
            self.assertEqual(attempts[0].lease_id, "lease-ws-guarded-1")
            self.assertEqual(attempts[0].fencing_token, 1)
            self.assertEqual(attempts[1].task_id, "s1:a2")
            self.assertEqual(attempts[1].status, OUTCOME_ACCEPTED)
            self.assertEqual(attempts[1].settlement_kind, "commit")
            self.assertEqual(attempts[1].settlement_amount_minor_units, 80)
            self.assertEqual(attempts[1].lease_id, "lease-ws-guarded-2")
            self.assertEqual(attempts[1].fencing_token, 2)
            new_key = make_idempotency_key(_subtask(subtask_id="s1"), 2)
            self.assertEqual(attempts[1].idempotency_key, new_key)
            self.assertNotEqual(new_key, old_key)
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 180)
            )
            self.assertEqual(cp2.leases.lease_state("lease-ws-guarded-2"), "released")
            self.assertEqual(store.fencing_token("ws-guarded"), 2)
            dispatch_records = {item.task_id: item for item in store.dispatch_records()}
            self.assertEqual(set(dispatch_records), {"s1:a1", "s1:a2"})
            self.assertEqual(dispatch_records["s1:a1"].idempotency_key, old_key)
            self.assertEqual(dispatch_records["s1:a2"].idempotency_key, new_key)
            self.assertTrue(all(item.state == "dispatched" for item in dispatch_records.values()))
            approval_events = [
                entry.payload
                for entry in cp2.evidence.entries
                if entry.kind == "approval_event"
            ]
            self.assertEqual([item["seq"] for item in approval_events], [0, 1, 0, 1])
            self.assertEqual(
                [item["state"] for item in approval_events],
                ["pending", "approved", "pending", "approved"],
            )
            final_count = cp2.evidence.entry_count
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual([task.task_id for task in harness2.start_calls], ["s1:a2"])
            self.assertEqual(cp2.evidence.entry_count, final_count)


class ReadOnlyRetryTests(RecoveryTestCase):
    def _crash_read_only_plan(self, *, max_attempts: int) -> tuple[FakeHarness, str]:
        options = {
            "s1": SubtaskOptions(
                workspace_ref="ws-ro",
                retry_policy=RetryPolicy(
                    max_attempts=max_attempts,
                    retryable_classes=(OUTCOME_HARNESS_ERROR,),
                ),
            )
        }
        harness = self.new_harness()
        with self.open_store() as store:
            cp = self.build(
                store,
                harness,
                simulate_crash_at=CRASH_AFTER_START,
                read_only_task_kinds=("test.run",),
            )
            sub = cp.submit(
                TASK_ID,
                [_subtask(subtask_id="s1", task_kind="test.run")],
                options=options,
                plan_id=PLAN_ID,
            )
            with self.assertRaises(SimulatedCrash):
                cp.run(sub)
        self.assertEqual([task.task_id for task in harness.start_calls], ["s1:a1"])
        return harness, make_idempotency_key(
            _subtask(subtask_id="s1", task_kind="test.run"), 2
        )

    def test_read_only_retry_mints_new_task_id_and_idempotency_key(self) -> None:
        harness1, expected_new_key = self._crash_read_only_plan(max_attempts=2)
        old_key = make_idempotency_key(
            _subtask(subtask_id="s1", task_kind="test.run"), 1
        )
        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2, read_only_task_kinds=("test.run",))
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(report.unknown_outcomes, ())
            self.assertEqual(report.reconciled, ())
            self.assertFalse(report.blocked)
            self.assertEqual(len(report.retryable_read_only), 1)
            retryable = report.retryable_read_only[0]
            self.assertEqual(retryable.status, OUTCOME_UNKNOWN)
            self.assertTrue(retryable.read_only)
            self.assertEqual(retryable.task_kind, "test.run")
            self.assertEqual(retryable.idempotency_key, old_key)
            self.assertEqual(retryable.task_id, "s1:a1")

            result = cp2.run(PLAN_ID)
            self.assertTrue(result.accepted)
            self.assertEqual(report.blocked, False)
            self.assertEqual(
                [task.task_id for task in harness2.start_calls], ["s1:a2"]
            )
            self.assertEqual(len(harness1.start_calls), 1)
            attempts = result.outcomes[0].attempts
            self.assertEqual(len(attempts), 2)
            self.assertEqual(attempts[0].task_id, "s1:a1")
            self.assertEqual(attempts[0].idempotency_key, old_key)
            self.assertEqual(attempts[0].status, OUTCOME_HARNESS_ERROR)
            self.assertEqual(attempts[0].error, OUTCOME_UNKNOWN)
            self.assertEqual(attempts[0].settlement_kind, "fallback")
            self.assertEqual(attempts[0].settlement_amount_minor_units, 100)
            self.assertEqual(attempts[0].lease_id, "lease-ws-ro-1")
            self.assertEqual(attempts[0].fencing_token, 1)
            self.assertEqual(attempts[1].task_id, "s1:a2")
            self.assertEqual(attempts[1].idempotency_key, expected_new_key)
            self.assertNotEqual(expected_new_key, old_key)
            self.assertEqual(
                attempts[1].idempotency_key, harness2.start_calls[0].idempotency_key
            )
            self.assertEqual(attempts[1].status, OUTCOME_ACCEPTED)
            self.assertEqual(attempts[1].settlement_kind, "commit")
            self.assertEqual(attempts[1].settlement_amount_minor_units, 80)
            self.assertEqual(attempts[1].lease_id, "lease-ws-ro-2")
            self.assertEqual(attempts[1].fencing_token, 2)
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 180)
            )
            self.assertEqual(cp2.leases.lease_state("lease-ws-ro-1"), "cancelled")
            self.assertEqual(cp2.leases.lease_state("lease-ws-ro-2"), "released")
            dispatch_records = {
                item.task_id: item.idempotency_key for item in store.dispatch_records()
            }
            self.assertEqual(
                dispatch_records,
                {"s1:a1": old_key, "s1:a2": expected_new_key},
            )
            self.assertEqual(cp2.evidence.cursors(), {"run-1": 2})
            after_report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(after_report.abandoned_attempts), 1)
            self.assertEqual(len(after_report.completed_attempts), 1)
            self.assertEqual(after_report.retryable_read_only, ())
            final_count = cp2.evidence.entry_count
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(len(harness2.start_calls), 1)
            self.assertEqual(cp2.evidence.entry_count, final_count)

        # A second restart reconstructs both the abandoned attempt and the
        # accepted retry without any further side effect.
        harness3 = self.new_harness()
        with self.open_store() as store:
            cp3 = self.build(store, harness3, read_only_task_kinds=("test.run",))
            report3 = cp3.recovery_report(PLAN_ID)
            self.assertEqual(len(report3.abandoned_attempts), 1)
            self.assertEqual(report3.abandoned_attempts[0].task_id, "s1:a1")
            self.assertEqual(len(report3.completed_attempts), 1)
            self.assertEqual(report3.completed_attempts[0].task_id, "s1:a2")
            replay3 = cp3.run(PLAN_ID)
            self.assertTrue(replay3.accepted)
            self.assertEqual(harness3.start_calls, [])
            self.assertEqual(
                [attempt.task_id for attempt in replay3.outcomes[0].attempts],
                ["s1:a1", "s1:a2"],
            )
            self.assertEqual(cp3.evidence.entry_count, final_count)

    def test_read_only_retry_respects_max_attempts_cap(self) -> None:
        harness1, expected_new_key = self._crash_read_only_plan(max_attempts=1)
        old_key = make_idempotency_key(
            _subtask(subtask_id="s1", task_kind="test.run"), 1
        )
        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2, read_only_task_kinds=("test.run",))
            report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(report.retryable_read_only), 1)
            self.assertEqual(report.unknown_outcomes, ())
            result = cp2.run(PLAN_ID)
            self.assertFalse(result.accepted)
            self.assertEqual(result.status, RUN_FAILED)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(len(harness1.start_calls), 1)
            attempts = result.outcomes[0].attempts
            self.assertEqual(len(attempts), 1)
            self.assertEqual(attempts[0].task_id, "s1:a1")
            self.assertEqual(attempts[0].idempotency_key, old_key)
            self.assertEqual(attempts[0].status, OUTCOME_HARNESS_ERROR)
            self.assertEqual(attempts[0].error, OUTCOME_UNKNOWN)
            self.assertEqual(
                [item.task_id for item in store.dispatch_records()], ["s1:a1"]
            )
            self.assertEqual(cp2.evidence.cursors(), {})
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100)
            )
            self.assertEqual(cp2.leases.lease_state("lease-ws-ro-1"), "cancelled")
            after_report = cp2.recovery_report(PLAN_ID)
            self.assertEqual(len(after_report.abandoned_attempts), 1)
            self.assertEqual(after_report.completed_attempts, ())
            self.assertEqual(after_report.retryable_read_only, ())
            self.assertNotEqual(expected_new_key, old_key)
            self.assertNotIn(
                expected_new_key,
                {item.idempotency_key for item in store.dispatch_records()},
            )
            replay = cp2.run(PLAN_ID)
            self.assertFalse(replay.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(len(store.dispatch_records()), 1)


class GovernanceReloadConsistencyTests(RecoveryTestCase):
    def test_budget_lease_fencing_and_approval_evidence_consistent_across_reload(self) -> None:
        with self.open_store() as store:
            harness1 = self.new_harness()
            cp1 = self.build(store, harness1)
            sub = cp1.submit(
                TASK_ID,
                [_subtask(subtask_id="s1")],
                options={
                    "s1": SubtaskOptions(
                        approval_class="operator", workspace_ref="ws-consistency"
                    )
                },
                plan_id=PLAN_ID,
            )
            request = cp1.request_approval(sub, "s1", requested_by="requester")
            approval_id = request.approval_id
            cp1.approve(approval_id, "approver")
            result = cp1.run(sub)
            self.assertTrue(result.accepted)
            envelope = harness1.start_calls[0]
            attempt = result.outcomes[0].attempts[0]
            reservation_id = attempt.budget_reservation_id
            lease_id = attempt.lease_id
            self.assertEqual(reservation_id, "reserve:s1:a1:c1")
            self.assertEqual(lease_id, "lease-ws-consistency-1")
            budget_before = cp1.budget_ledger.snapshot()
            lease_before = cp1.leases.snapshot()
            approval_before = cp1.approvals.snapshot()
            idempotency_before = cp1.idempotency.snapshot()
            evidence_before = cp1.evidence.snapshot()
            entry_count_before = cp1.evidence.entry_count
            approval_entries_before = [
                entry.key
                for entry in cp1.evidence.entries
                if entry.kind == "approval_event"
            ]
            lease_entries_before = [
                entry.key
                for entry in cp1.evidence.entries
                if entry.kind == "resource_lease"
            ]
            ledger_entries_before = [
                entry.key
                for entry in cp1.evidence.entries
                if entry.kind == "budget_ledger"
            ]

        harness2 = self.new_harness()
        with self.open_store() as store:
            cp2 = self.build(store, harness2)
            self.assertCanonicalEqual(cp2.budget_ledger.snapshot(), budget_before)
            self.assertCanonicalEqual(cp2.leases.snapshot(), lease_before)
            self.assertCanonicalEqual(cp2.approvals.snapshot(), approval_before)
            self.assertCanonicalEqual(cp2.idempotency.snapshot(), idempotency_before)
            self.assertCanonicalEqual(cp2.evidence.snapshot(), evidence_before)

            # Approval gate binding and evidence chain survive reload.
            loaded_request = cp2.approvals.get_request(
                approval_id, now_unix_s=self.clock.now
            )
            self.assertEqual(loaded_request.state, "approved")
            authorized = cp2.approvals.authorize(
                envelope.task_id,
                _envelope_payload(envelope),
                cp2.policy.approval_policy_version,
                approval_id=approval_id,
                now_unix_s=self.clock.now,
            )
            self.assertEqual(authorized.approval_id, approval_id)
            self.assertEqual(authorized.state, "approved")
            approval_entries = [
                entry.payload
                for entry in cp2.evidence.entries
                if entry.kind == "approval_event"
            ]
            self.assertEqual([item["seq"] for item in approval_entries], [0, 1])
            self.assertEqual(
                [item["state"] for item in approval_entries],
                ["pending", "approved"],
            )
            tail = cp2.evidence.approval_tail(approval_id)
            self.assertIsNotNone(tail)
            self.assertEqual(tail.seq, 1)
            self.assertEqual(tail.state, "approved")

            # Budget reservation/settlement totals and evidence survive reload.
            ledger = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
            self.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 80)
            )
            self.assertEqual(cp2.budget_ledger.available(TASK_ID, "USD"), 420)
            reservation = cp2.budget_ledger.get_reservation(reservation_id)
            self.assertEqual(reservation.status, "committed")
            self.assertEqual(reservation.settlement_kind, "commit")
            self.assertEqual(reservation.settlement_key, f"{reservation_id}:settle")
            self.assertEqual(reservation.settled_minor_units, 80)
            self.assertEqual(
                [
                    entry.key
                    for entry in cp2.evidence.entries
                    if entry.kind == "budget_ledger"
                ],
                ledger_entries_before,
            )

            # Lease/fencing state and strict evidence fencing survive reload; the
            # next acquisition continues monotonically from the persisted token.
            self.assertEqual(cp2.leases.lease_state(lease_id), "released")
            self.assertEqual(cp2.leases.fencing_token("ws-consistency"), 1)
            self.assertEqual(store.fencing_token("ws-consistency"), 1)
            self.assertEqual(cp2.evidence.last_fencing_token("ws-consistency"), 1)
            self.assertEqual(
                [
                    entry.key
                    for entry in cp2.evidence.entries
                    if entry.kind == "resource_lease"
                ],
                lease_entries_before,
            )
            replay = cp2.run(PLAN_ID)
            self.assertTrue(replay.accepted)
            self.assertEqual(harness2.start_calls, [])
            self.assertEqual(cp2.evidence.entry_count, entry_count_before)
            self.assertEqual(
                [
                    entry.key
                    for entry in cp2.evidence.entries
                    if entry.kind == "approval_event"
                ],
                approval_entries_before,
            )
            self.assertCanonicalEqual(cp2.evidence.snapshot(), evidence_before)

            next_lease = cp2.leases.acquire(
                "ws-consistency",
                "holder-2",
                "task-2",
                300.0,
                now_unix_s=self.clock.now + 10.0,
            )
            self.assertEqual(next_lease.lease_id, "lease-ws-consistency-2")
            self.assertEqual(next_lease.fencing_token, 2)
            self.assertEqual(
                cp2.leases.validate(
                    next_lease.lease_id, 2, now_unix_s=self.clock.now + 11.0
                ).lease_id,
                next_lease.lease_id,
            )
            with self.assertRaises(StaleFencingTokenError):
                cp2.leases.validate(
                    next_lease.lease_id, 1, now_unix_s=self.clock.now + 11.0
                )
            cp2.persist()
            self.assertEqual(store.fencing_token("ws-consistency"), 2)

        harness3 = self.new_harness()
        with self.open_store() as store:
            cp3 = self.build(store, harness3)
            self.assertEqual(cp3.leases.fencing_token("ws-consistency"), 2)
            self.assertEqual(cp3.leases.lease_state("lease-ws-consistency-2"), "active")
            self.assertEqual(cp3.budget_ledger.available(TASK_ID, "USD"), 420)
            self.assertEqual(cp3.approvals.get_request(
                approval_id, now_unix_s=self.clock.now
            ).state, "approved")
            replay3 = cp3.run(PLAN_ID)
            self.assertTrue(replay3.accepted)
            self.assertEqual(harness3.start_calls, [])
            self.assertEqual(cp3.evidence.entry_count, entry_count_before)
            self.assertCanonicalEqual(cp3.evidence.snapshot(), evidence_before)


class ImportIsolationTests(unittest.TestCase):
    FORBIDDEN_IMPORT_ROOTS = (
        "aihub_adapters",
        "openhands",
        "dsh",
        "deepseek",
        "langgraph",
        "langchain",
        "temporalio",
        "hatchet",
    )
    ALLOWED_RELATIVE_MODULES = {
        ".control_plane",
        ".evidence",
        ".governance",
        ".registry",
        ".schemas",
        ".state_store",
    }

    @staticmethod
    def _imported_modules(path: pathlib.Path) -> set[str]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    modules.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    modules.add("." * node.level + (node.module or ""))
                else:
                    modules.add(node.module or "")
        return modules

    def test_recovery_module_imports_only_allowed_modules(self) -> None:
        path = (
            pathlib.Path(__file__).resolve().parents[1]
            / "aihub_control_plane"
            / "control_plane_recovery.py"
        )
        modules = self._imported_modules(path)
        self.assertTrue(modules)
        relative = {module for module in modules if module.startswith(".")}
        self.assertEqual(relative, self.ALLOWED_RELATIVE_MODULES)
        roots = {module.split(".")[0] for module in modules if not module.startswith(".")}
        self.assertLessEqual(roots, set(sys.stdlib_module_names) | {"harness_contract"})
        self.assertIn("harness_contract", roots)
        for module in modules:
            lowered = module.lower()
            for forbidden in self.FORBIDDEN_IMPORT_ROOTS:
                self.assertNotIn(forbidden, lowered, msg=f"forbidden import {module!r}")

    def test_no_provider_or_adapter_modules_loaded(self) -> None:
        loaded_roots = {module.split(".")[0] for module in sys.modules}
        for forbidden in self.FORBIDDEN_IMPORT_ROOTS:
            self.assertNotIn(
                forbidden,
                loaded_roots,
                msg=f"loaded forbidden module {forbidden}",
            )
        self.assertNotIn("aihub_adapters", loaded_roots)
        self.assertIn("harness_contract", loaded_roots)
        self.assertIn("aihub_control_plane.control_plane", sys.modules)
        self.assertIn("aihub_control_plane.control_plane_recovery", sys.modules)


if __name__ == "__main__":
    unittest.main()
