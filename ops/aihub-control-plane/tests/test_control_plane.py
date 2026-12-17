"""Offline tests for the AIHub P1 minimal control-plane loop.

Run with the system Python from the repository root:

    python3 -B -m unittest discover -s ops/aihub-control-plane/tests \
        -p 'test_control_plane.py' -v

Tests use fake Harness implementations only; no provider SDK or adapter is
imported.
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys
import unittest
from collections import Counter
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
from aihub_control_plane.acceptance import (  # noqa: E402
    AcceptanceCriteriaError,
    VERDICT_ACCEPTANCE_FAILED,
    VERDICT_ACCEPTED,
)
from aihub_control_plane.control_plane import (  # noqa: E402
    APPROVAL_CLASS_NONE,
    OUTCOME_ACCEPTANCE_FAILED,
    OUTCOME_ACCEPTED,
    OUTCOME_DEADLINE_EXCEEDED,
    OUTCOME_DEPENDENCY_FAILED,
    OUTCOME_FENCED_STALE,
    OUTCOME_HARNESS_FAILED,
    RUN_ACCEPTED,
    RUN_FAILED,
    ControlPlane,
    ControlPlaneConflictError,
    ControlPlanePolicy,
    ControlPlaneProtocolError,
    ControlPlaneSchedulingError,
    ControlPlaneValidationError,
    EvidenceRef,
    RetryPolicy,
    SubtaskOptions,
    UnknownPlanError,
)
from aihub_control_plane.governance import (  # noqa: E402
    ApprovalConflictError,
    ApprovalPendingError,
    ApprovalRejectedError,
    ApprovalRequiredError,
    DuplicateDispatchError,
    IdempotencyConflictError,
    OverBudgetError,
    ResourceClaimConflictError,
    StaleFencingTokenError,
)
from aihub_control_plane.registry import HarnessRegistry  # noqa: E402
from aihub_control_plane.schemas import (  # noqa: E402
    EndpointResourceProfile,
    SubtaskContract,
    VerifierMetadata,
    compute_fingerprint,
)
from aihub_control_plane.scheduler import (  # noqa: E402
    SchedulingRequirements,
    make_attempt_task_id,
    make_idempotency_key,
)

NOW = 1000.0
TASK_ID = "task-1"
HARNESS_ID = "aihub.leaf.coding.v1"
PROFILE_ID = "profile-1"
ENDPOINT_ID = "endpoint-1"

SCORE_CRITERION = json.dumps(
    {
        "criterion_id": "score",
        "selector": "$.score",
        "operator": "gte",
        "expected": 0.9,
    }
)
ARTIFACT_CRITERION = json.dumps(
    {
        "criterion_id": "report",
        "artifact_ids": ["artifact://report"],
        "operator": "exists",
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
        on_start: Callable[[TaskEnvelope], None] | None = None,
        on_result: Callable[[str], None] | None = None,
    ) -> None:
        self._descriptor = descriptor
        self.result_factory = result_factory or _default_result
        self.events_factory = events_factory or _default_events
        self.on_start = on_start
        self.on_result = on_result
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
        if self.on_start is not None:
            self.on_start(task)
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
        if self.on_result is not None:
            self.on_result(run_id)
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


class ControlPlaneTestCase(unittest.TestCase):
    def build(
        self,
        *,
        clock: FakeClock | None = None,
        policy: ControlPlanePolicy | None = None,
        profile_overrides: dict[str, Any] | None = None,
        descriptor_overrides: dict[str, Any] | None = None,
        harness: FakeHarness | None = None,
        harness_kwargs: dict[str, Any] | None = None,
    ) -> tuple[ControlPlane, FakeClock, FakeHarness]:
        clock = clock or FakeClock()
        descriptor = _descriptor(**(descriptor_overrides or {}))
        if harness is None:
            harness = FakeHarness(descriptor, **(harness_kwargs or {}))
        registry = HarnessRegistry()
        registry.register(descriptor, harness)
        profile = _profile(**(profile_overrides or {}))
        control_plane = ControlPlane(
            registry=registry,
            profiles=[profile],
            policy=policy,
            clock=clock,
        )
        return control_plane, clock, harness


class HappyPathTests(ControlPlaneTestCase):
    def test_happy_dag_with_dependencies_and_capacity(self) -> None:
        cp, clock, harness = self.build(profile_overrides={"max_concurrency": 1})
        s1 = _subtask(subtask_id="s1", input={"prompt": "fix bug"})
        s2 = _subtask(
            subtask_id="s2",
            task_kind="test.run",
            input={"prompt": "run tests"},
            dependencies=("s1",),
        )
        submission = cp.submit(
            TASK_ID,
            [s1, s2],
            options={
                "s1": SubtaskOptions(workspace_ref="ws-shared"),
                "s2": SubtaskOptions(workspace_ref="ws-shared"),
            },
            plan_id="plan-happy",
        )
        # Dependencies serialize waves 0 and 1, so max_concurrency=1 fits both.
        records = {record.subtask_id: record for record in submission.schedule.records}
        self.assertEqual(records["s1"].decision.decision, "scheduled")
        self.assertEqual(records["s2"].decision.decision, "scheduled")
        self.assertEqual((records["s1"].wave, records["s2"].wave), (0, 1))
        self.assertEqual(submission.schedule.dispatch_for("s2").depends_on, ("s1",))
        self.assertEqual(
            submission.schedule.dispatch_for("s2").depends_on_attempt_task_ids,
            ("s1:a1",),
        )
        # PlanEvidence + ScheduleDecision are appended at submit time.
        self.assertEqual(
            [e.kind for e in cp.evidence.entries],
            ["schedule_decision", "schedule_decision", "plan_evidence", "budget_ledger"],
        )
        self.assertEqual(len(submission.schedule.decisions), 2)
        plan_entry = next(e for e in cp.evidence.entries if e.kind == "plan_evidence")
        self.assertEqual(
            plan_entry.payload["evidence_id"], submission.schedule.evidence.evidence_id
        )
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(cp.leases.events, ())

        result = cp.run(submission)
        self.assertEqual(result.status, RUN_ACCEPTED)
        self.assertTrue(result.accepted)
        self.assertEqual([outcome.subtask_id for outcome in result.outcomes], ["s1", "s2"])
        for outcome in result.outcomes:
            self.assertEqual(outcome.status, OUTCOME_ACCEPTED)
            self.assertTrue(outcome.accepted)
            self.assertEqual(outcome.verdict, VERDICT_ACCEPTED)
            self.assertEqual(len(outcome.attempts), 1)
            self.assertEqual(len(outcome.attempts[0].evidence), 8)
            self.assertIsNotNone(outcome.run_id)
            self.assertIsNotNone(outcome.task_id)
            self.assertTrue(outcome.evidence)
            for ref in outcome.evidence:
                self.assertTrue(ref.trace_id)
                self.assertTrue(ref.span_id)

        self.assertEqual(
            [task.task_id for task in harness.start_calls], ["s1:a1", "s2:a1"]
        )
        self.assertEqual(
            harness.start_calls[0].idempotency_key, make_idempotency_key(s1, 1)
        )
        self.assertEqual(
            harness.start_calls[1].idempotency_key, make_idempotency_key(s2, 1)
        )
        self.assertEqual(
            [task.contract_version for task in harness.start_calls],
            [HARNESS_CONTRACT_VERSION, HARNESS_CONTRACT_VERSION],
        )
        # Shared workspace: exclusive leases serialize with monotonic tokens.
        attempts = [outcome.attempts[0] for outcome in result.outcomes]
        self.assertEqual([attempt.fencing_token for attempt in attempts], [1, 2])
        self.assertEqual(
            [cp.leases.lease_state(attempt.lease_id) for attempt in attempts],
            ["released", "released"],
        )
        self.assertEqual(cp.leases.fencing_token("ws-shared"), 2)
        self.assertIsNone(cp.leases.current_lease("ws-shared"))
        # Budget: two 100-minor-unit holds, 80 actual each.
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(ledger.limit_minor_units, 1000)
        self.assertEqual(ledger.reserved_minor_units, 0)
        self.assertEqual(ledger.spent_minor_units, 160)
        # RunEvents ingested cursor-based: seq 0,1,2 per run.
        for outcome in result.outcomes:
            self.assertEqual(cp.evidence.last_seq(outcome.run_id), 2)
            self.assertEqual(len(cp.evidence.read_run_events(outcome.run_id)), 3)
        # Evidence trace/span ids recorded and match the sink entries.
        span_ids = {span["span_id"] for span in cp.tracer.spans}
        for ref in result.evidence:
            self.assertIsInstance(ref, EvidenceRef)
            self.assertTrue(ref.trace_id)
            self.assertTrue(ref.span_id)
            entry = cp.evidence.get_entry(ref.key)
            self.assertIsNotNone(entry)
            self.assertEqual(entry.trace_id, ref.trace_id)
            self.assertEqual(entry.span_id, ref.span_id)
            self.assertIn(ref.span_id, span_ids)
            self.assertEqual(ref.trace_id, submission.plan_trace_id)

    def test_workspace_lease_conflict_fails_closed_then_resumes(self) -> None:
        cp, clock, harness = self.build()
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={"s1": SubtaskOptions(workspace_ref="ws-busy")},
            plan_id="plan-workspace",
        )
        other = cp.leases.acquire(
            "ws-busy", "other-holder", "other-task", 100.0, now_unix_s=clock.now
        )
        with self.assertRaises(ResourceClaimConflictError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))
        record = cp.idempotency.lookup(make_idempotency_key(s1, 1))
        self.assertIsNotNone(record)
        self.assertEqual(record.state, "pending")
        self.assertEqual(cp.leases.lease_state(other.lease_id), "active")
        # After the other holder releases, the same submission resumes cleanly.
        cp.leases.release(other.lease_id, other.fencing_token, now_unix_s=clock.now)
        result = cp.run(submission)
        self.assertTrue(result.accepted)
        self.assertEqual(len(harness.start_calls), 1)
        attempt = result.outcomes[0].attempts[0]
        self.assertEqual(attempt.fencing_token, 2)
        self.assertEqual(cp.leases.lease_state(attempt.lease_id), "released")
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 80))


class SchedulingFailureTests(ControlPlaneTestCase):
    def test_hard_filter_empty_eligible_set_fails_without_side_effects(self) -> None:
        cp, clock, harness = self.build()
        s1 = _subtask(subtask_id="s1")
        requirements = SchedulingRequirements(required_capability_tags=("gpu",))
        with self.assertRaises(ControlPlaneSchedulingError) as ctx:
            cp.submit(
                TASK_ID,
                [s1],
                options={"s1": SubtaskOptions(requirements=requirements)},
                plan_id="plan-rejected",
            )
        error = ctx.exception
        self.assertEqual(error.plan_id, "plan-rejected")
        self.assertEqual(error.unscheduled_subtask_ids, ("s1",))
        decision = error.schedule.decision_for("s1")
        self.assertEqual(decision.decision, "rejected")
        decoded = json.loads(decision.reason)
        self.assertIn("missing_capability_tags", decoded["decision_codes"])
        self.assertEqual(
            [ref.kind for ref in error.evidence], ["schedule_decision", "plan_evidence"]
        )
        self.assertEqual(
            [entry.kind for entry in cp.evidence.entries],
            ["schedule_decision", "plan_evidence"],
        )
        # Fail closed: no adapter call, no lease, no budget, no idempotency record.
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(harness.result_calls, [])
        self.assertEqual(cp.leases.events, ())
        self.assertEqual(cp.budget_ledger.events, ())
        self.assertEqual(cp.idempotency.events, ())
        with self.assertRaises(UnknownPlanError):
            cp.run("plan-rejected")

    def test_harness_descriptor_drift_fails_closed_before_side_effects(self) -> None:
        drifted = _descriptor(capability_tags=("coding", "test", "python", "drift"))
        harness = FakeHarness(drifted)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-protocol")
        with self.assertRaises(ControlPlaneProtocolError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(cp.leases.events, ())
        self.assertEqual(cp.idempotency.events, ())
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))

    def test_free_text_criteria_rejected_fail_closed(self) -> None:
        cp, clock, harness = self.build()
        s1 = _subtask(subtask_id="s1", acceptance_criteria=("unit tests pass",))
        with self.assertRaises(AcceptanceCriteriaError):
            cp.submit(TASK_ID, [s1], plan_id="plan-free-text")
        self.assertEqual(cp.evidence.entry_count, 0)
        self.assertEqual(harness.start_calls, [])

    def test_plan_id_reuse_with_different_input_conflicts(self) -> None:
        cp, clock, harness = self.build()
        s1 = _subtask(subtask_id="s1")
        first = cp.submit(TASK_ID, [s1], plan_id="plan-same")
        self.assertIs(cp.submit(TASK_ID, [s1], plan_id="plan-same"), first)
        with self.assertRaises(ControlPlaneConflictError):
            cp.submit(
                TASK_ID,
                [_subtask(subtask_id="s1", input={"prompt": "changed"})],
                plan_id="plan-same",
            )


class ApprovalGateTests(ControlPlaneTestCase):
    def _submit_approval_plan(self, cp: ControlPlane, plan_id: str) -> Any:
        s1 = _subtask(subtask_id="s1")
        return cp.submit(
            TASK_ID,
            [s1],
            options={"s1": SubtaskOptions(approval_class="change_control")},
            plan_id=plan_id,
        )

    def test_missing_approval_fails_before_side_effects(self) -> None:
        cp, clock, harness = self.build()
        submission = self._submit_approval_plan(cp, "plan-appr-missing")
        with self.assertRaises(ApprovalRequiredError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(cp.leases.events, ())
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))
        self.assertFalse(
            any(
                entry.kind in ("harness_result", "resource_lease", "evaluation")
                for entry in cp.evidence.entries
            )
        )

    def test_pending_approval_blocks_dispatch(self) -> None:
        cp, clock, harness = self.build()
        submission = self._submit_approval_plan(cp, "plan-appr-pending")
        request = cp.request_approval(
            submission,
            "s1",
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
        )
        self.assertEqual(request.state, "pending")
        with self.assertRaises(ApprovalPendingError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(cp.leases.events, ())
        pending = [e for e in cp.evidence.entries if e.kind == "approval_event"]
        self.assertEqual([e.payload["state"] for e in pending], ["pending"])

    def test_rejected_approval_blocks_dispatch_and_is_audited(self) -> None:
        cp, clock, harness = self.build()
        submission = self._submit_approval_plan(cp, "plan-appr-rejected")
        request = cp.request_approval(
            submission,
            "s1",
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
        )
        rejected = cp.reject(request.approval_id, "reviewer-1", reason="unsafe change")
        self.assertEqual(rejected.state, "denied")
        with self.assertRaises(ApprovalRejectedError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(cp.leases.events, ())
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))
        entries = [e for e in cp.evidence.entries if e.kind == "approval_event"]
        self.assertEqual([e.payload["state"] for e in entries], ["pending", "denied"])
        for entry in entries:
            self.assertTrue(entry.trace_id)
            self.assertTrue(entry.span_id)

    def test_approved_approval_dispatches_and_replay_is_idempotent(self) -> None:
        cp, clock, harness = self.build()
        submission = self._submit_approval_plan(cp, "plan-appr-approved")
        request = cp.request_approval(
            submission,
            "s1",
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
        )
        approved = cp.approve(request.approval_id, "reviewer-1")
        self.assertEqual(approved.state, "approved")
        # Approval decisions are single-shot: replaying approve is a conflict.
        with self.assertRaises(ApprovalConflictError):
            cp.approve(request.approval_id, "reviewer-2")
        result = cp.run(submission)
        self.assertTrue(result.accepted)
        self.assertEqual(len(harness.start_calls), 1)
        entries_after_run = cp.evidence.entry_count
        replay = cp.run(submission)
        self.assertIs(replay, result)
        self.assertEqual(len(harness.start_calls), 1)
        self.assertEqual(cp.evidence.entry_count, entries_after_run)
        entries = [e for e in cp.evidence.entries if e.kind == "approval_event"]
        self.assertEqual([e.payload["state"] for e in entries], ["pending", "approved"])
        attempt = result.outcomes[0].attempts[0]
        self.assertEqual(attempt.task_id, make_attempt_task_id("s1", 1))
        self.assertEqual(attempt.verdict, VERDICT_ACCEPTED)

    def test_retry_attempt_requires_approval_bound_to_new_envelope(self) -> None:
        def fail_first(task: TaskEnvelope, run_id: str) -> HarnessResult:
            if task.task_id == "s1:a1":
                return HarnessResult(
                    task_id=task.task_id,
                    run_id=run_id,
                    status="failed",
                    output={},
                    artifacts=(),
                    error="transient",
                )
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.95, "cost_minor_units": 10},
                artifacts=("artifact://report",),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=fail_first)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={
                "s1": SubtaskOptions(
                    approval_class="change_control",
                    retry_policy=RetryPolicy(
                        max_attempts=2,
                        retryable_classes=(OUTCOME_HARNESS_FAILED,),
                    ),
                )
            },
            plan_id="plan-appr-retry",
        )
        request = cp.request_approval(
            submission,
            "s1",
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
        )
        cp.approve(request.approval_id, "reviewer-1")
        # Attempt 1 dispatches and fails; attempt 2 has a new envelope and no
        # approval, so the run stops fail-closed before a second dispatch.
        with self.assertRaises(ApprovalRequiredError):
            cp.run(submission)
        self.assertEqual(len(harness.start_calls), 1)
        self.assertEqual(harness.start_calls[0].task_id, "s1:a1")
        # Approval for the second attempt's exact envelope lets the run resume.
        second_request = cp.request_approval(
            submission,
            "s1",
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
            attempt_no=2,
        )
        self.assertEqual(second_request.task_id, "s1:a2")
        cp.approve(second_request.approval_id, "reviewer-1")
        result = cp.run(submission)
        self.assertTrue(result.accepted)
        self.assertEqual([t.task_id for t in harness.start_calls], ["s1:a1", "s1:a2"])
        self.assertEqual(
            [a.status for a in result.outcomes[0].attempts],
            [OUTCOME_HARNESS_FAILED, OUTCOME_ACCEPTED],
        )


class BudgetTests(ControlPlaneTestCase):
    def test_budget_unit_mismatch_rejected_fail_closed_before_side_effects(self) -> None:
        cases = (
            (
                "currency",
                {"currency": "EUR"},
                _subtask(subtask_id="s1"),
                "budget_currency_mismatch",
            ),
            (
                "minor-unit",
                {"currency_minor_unit": 6, "cost_per_run_minor_units": 70000},
                _subtask(
                    subtask_id="s1",
                    budget_limit_minor_units=100,
                    budget_currency_minor_unit=2,
                ),
                "budget_minor_unit_mismatch",
            ),
        )
        for name, profile_overrides, subtask, expected_code in cases:
            with self.subTest(case=name):
                cp, _, harness = self.build(profile_overrides=profile_overrides)
                plan_id = f"plan-unit-mismatch-{name}"
                with self.assertRaises(ControlPlaneSchedulingError) as ctx:
                    cp.submit(TASK_ID, [subtask], plan_id=plan_id)
                error = ctx.exception
                self.assertEqual(error.plan_id, plan_id)
                self.assertEqual(error.unscheduled_subtask_ids, ("s1",))
                decision = error.schedule.decision_for("s1")
                self.assertEqual(decision.decision, "rejected")
                decoded = json.loads(decision.reason)
                self.assertIn(expected_code, decoded["decision_codes"])
                self.assertEqual(
                    [ref.kind for ref in error.evidence],
                    ["schedule_decision", "plan_evidence"],
                )
                self.assertEqual(
                    [entry.kind for entry in cp.evidence.entries],
                    ["schedule_decision", "plan_evidence"],
                )
                # Fail closed: no adapter call, lease, budget ledger/reserve or idempotency.
                self.assertEqual(harness.start_calls, [])
                self.assertEqual(harness.result_calls, [])
                self.assertEqual(cp.leases.events, ())
                self.assertEqual(cp.budget_ledger.events, ())
                self.assertEqual(cp.idempotency.events, ())
                with self.assertRaises(UnknownPlanError):
                    cp.run(plan_id)

    def test_matching_minor_unit_budget_reserves_in_contract_units(self) -> None:
        def micro_cost(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.95, "cost_minor_units": 70000, "text": "PASS: all green"},
                artifacts=("artifact://report",),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=micro_cost)
        cp, _, _ = self.build(
            profile_overrides={
                "currency_minor_unit": 6,
                "cost_per_run_minor_units": 70000,
            },
            harness=harness,
        )
        s1 = _subtask(
            subtask_id="s1",
            budget_limit_minor_units=200000,
            budget_currency_minor_unit=6,
        )
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-unit-match")
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(ledger.currency_minor_unit, 6)
        self.assertEqual(ledger.limit_minor_units, 200000)
        result = cp.run(submission)
        self.assertTrue(result.accepted)
        attempt = result.outcomes[0].attempts[0]
        self.assertEqual(attempt.settlement_amount_minor_units, 70000)
        reservation = cp.budget_ledger.get_reservation(attempt.budget_reservation_id)
        self.assertEqual(reservation.amount_minor_units, 70000)
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(
            (ledger.reserved_minor_units, ledger.spent_minor_units),
            (0, 70000),
        )

    def test_budget_overrun_reserve_rejected_before_dispatch(self) -> None:
        cp, clock, harness = self.build(
            profile_overrides={"cost_per_run_minor_units": 500}
        )
        s1 = _subtask(subtask_id="s1", budget_limit_minor_units=100)
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-budget-overrun")
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(ledger.limit_minor_units, 100)
        with self.assertRaises(OverBudgetError):
            cp.run(submission)
        self.assertEqual(harness.start_calls, [])
        self.assertEqual(harness.result_calls, [])
        self.assertEqual(cp.leases.events, ())
        after = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(
            (
                after.reserved_minor_units,
                after.spent_minor_units,
                after.available_minor_units,
            ),
            (0, 0, 100),
        )
        record = cp.idempotency.lookup(make_idempotency_key(s1, 1))
        self.assertIsNotNone(record)
        self.assertEqual(record.state, "pending")
        self.assertFalse(
            any(
                entry.kind in ("harness_result", "resource_lease", "evaluation")
                for entry in cp.evidence.entries
            )
        )

    def test_unknown_cost_settles_explicit_fallback_not_zero(self) -> None:
        def no_cost(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.95},
                artifacts=("artifact://report",),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=no_cost)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1", budget_limit_minor_units=500)
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-fallback")
        result = cp.run(submission)
        attempt = result.outcomes[0].attempts[0]
        self.assertEqual(attempt.status, OUTCOME_ACCEPTED)
        self.assertEqual(attempt.settlement_kind, "fallback")
        self.assertEqual(attempt.settlement_amount_minor_units, 100)
        reservation = cp.budget_ledger.get_reservation(attempt.budget_reservation_id)
        self.assertTrue(reservation.fallback)
        self.assertEqual(reservation.settled_minor_units, 100)
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100))


class FencingAndDeadlineTests(ControlPlaneTestCase):
    def test_stale_lease_completion_rejected(self) -> None:
        clock = FakeClock()
        cp, _, harness = self.build(
            clock=clock,
            policy=ControlPlanePolicy(lease_ttl_s=5.0),
            profile_overrides={"cost_per_run_minor_units": 100},
        )
        harness.on_start = lambda task: clock.advance(10.0)
        s1 = _subtask(subtask_id="s1", deadline_unix_s=5000.0001)
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={"s1": SubtaskOptions(workspace_ref="ws-fence")},
            plan_id="plan-fence",
        )
        # Deadline must stay in the future at submit time (now=1000).
        self.assertEqual(s1.deadline_unix_s, 5000.0001)
        result = cp.run(submission)
        self.assertEqual(result.status, RUN_FAILED)
        outcome = result.outcomes[0]
        attempt = outcome.attempts[0]
        self.assertEqual(attempt.status, OUTCOME_FENCED_STALE)
        self.assertFalse(attempt.accepted)
        self.assertEqual(harness.result_calls, [])
        self.assertEqual(len(harness.cancel_calls), 1)
        self.assertEqual(attempt.fencing_token, 1)
        # Budget settled by explicit fallback, never silent zero.
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100))
        reservation = cp.budget_ledger.get_reservation(attempt.budget_reservation_id)
        self.assertTrue(reservation.fallback)
        self.assertEqual(reservation.settled_minor_units, 100)
        # The stale holder's lease expired; a new holder takes token 2 and the
        # old token is fenced out.
        self.assertEqual(cp.leases.lease_state(attempt.lease_id), "expired")
        self.assertIsNone(cp.leases.current_lease("ws-fence"))
        new_lease = cp.leases.acquire(
            "ws-fence", "other-holder", "other-task", 100.0, now_unix_s=clock.now
        )
        self.assertEqual(new_lease.fencing_token, 2)
        with self.assertRaises(StaleFencingTokenError):
            cp.leases.validate(attempt.lease_id, attempt.fencing_token, now_unix_s=clock.now)
        self.assertEqual(cp.leases.lease_state(new_lease.lease_id), "active")
        # Stale result never accepted or recorded as harness_result.
        self.assertFalse(any(e.kind == "harness_result" for e in cp.evidence.entries))
        evaluations = [e for e in cp.evidence.entries if e.kind == "evaluation"]
        self.assertEqual(len(evaluations), 1)
        self.assertEqual(evaluations[0].payload["verdict"], OUTCOME_FENCED_STALE)
        self.assertEqual(len(cp.evaluator.records), 0)

    def test_deadline_cancels_harness_and_releases_lease(self) -> None:
        clock = FakeClock()
        cp, _, harness = self.build(
            clock=clock,
            policy=ControlPlanePolicy(lease_ttl_s=300.0),
            profile_overrides={"cost_per_run_minor_units": 100},
        )
        harness.on_start = lambda task: clock.advance(10.0)
        s1 = _subtask(subtask_id="s1", deadline_unix_s=NOW + 5.0)
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={"s1": SubtaskOptions(workspace_ref="ws-deadline")},
            plan_id="plan-deadline",
        )
        result = cp.run(submission)
        self.assertEqual(result.status, RUN_FAILED)
        outcome = result.outcomes[0]
        attempt = outcome.attempts[0]
        self.assertEqual(attempt.status, OUTCOME_DEADLINE_EXCEEDED)
        self.assertFalse(attempt.accepted)
        self.assertIsNotNone(attempt.run_id)
        self.assertEqual(harness.result_calls, [])
        self.assertEqual(len(harness.cancel_calls), 1)
        self.assertEqual(cp.leases.lease_state(attempt.lease_id), "cancelled")
        self.assertIsNone(cp.leases.current_lease("ws-deadline"))
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100))
        self.assertTrue(
            cp.budget_ledger.get_reservation(attempt.budget_reservation_id).fallback
        )
        evaluations = [e for e in cp.evidence.entries if e.kind == "evaluation"]
        self.assertEqual([e.payload["verdict"] for e in evaluations], [OUTCOME_DEADLINE_EXCEEDED])
        self.assertFalse(any(e.kind == "harness_result" for e in cp.evidence.entries))
        # Events emitted before cancellation were still ingested.
        self.assertEqual(cp.evidence.last_seq(attempt.run_id), 2)

    def test_attempt_timeout_timer_cancels_harness(self) -> None:
        clock = FakeClock()
        cp, _, harness = self.build(
            clock=clock,
            policy=ControlPlanePolicy(lease_ttl_s=300.0, attempt_timeout_s=5.0),
            profile_overrides={"cost_per_run_minor_units": 100},
        )
        harness.on_start = lambda task: clock.advance(10.0)
        s1 = _subtask(subtask_id="s1", deadline_unix_s=5000.0)
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={"s1": SubtaskOptions(workspace_ref="ws-timer")},
            plan_id="plan-timer",
        )
        result = cp.run(submission)
        attempt = result.outcomes[0].attempts[0]
        self.assertEqual(attempt.status, OUTCOME_DEADLINE_EXCEEDED)
        self.assertEqual(harness.result_calls, [])
        self.assertEqual(len(harness.cancel_calls), 1)
        self.assertEqual(cp.leases.lease_state(attempt.lease_id), "cancelled")
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100))
        evaluations = [e for e in cp.evidence.entries if e.kind == "evaluation"]
        self.assertEqual(
            [e.payload["verdict"] for e in evaluations], [OUTCOME_DEADLINE_EXCEEDED]
        )

    def test_acceptance_failed_when_harness_succeeds_but_criterion_fails(self) -> None:
        def low_score(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.2, "cost_minor_units": 40, "text": "FAIL"},
                artifacts=(),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=low_score)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-acceptance")
        result = cp.run(submission)
        self.assertEqual(result.status, RUN_FAILED)
        outcome = result.outcomes[0]
        attempt = outcome.attempts[0]
        self.assertEqual(attempt.status, OUTCOME_ACCEPTANCE_FAILED)
        self.assertEqual(attempt.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertFalse(outcome.accepted)
        self.assertEqual(harness.cancel_calls, [])
        self.assertEqual(cp.leases.lease_state(attempt.lease_id), "released")
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 40))
        reservation = cp.budget_ledger.get_reservation(attempt.budget_reservation_id)
        self.assertFalse(reservation.fallback)
        self.assertEqual(reservation.settled_minor_units, 40)
        verdict = cp.evaluator.get_verdict("s1:a1", attempt.run_id)
        self.assertIsNotNone(verdict)
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.harness_status, "succeeded")
        evaluations = [e for e in cp.evidence.entries if e.kind == "evaluation"]
        self.assertEqual(len(evaluations), 1)
        self.assertEqual(evaluations[0].payload["verdict"], OUTCOME_ACCEPTANCE_FAILED)
        self.assertEqual(evaluations[0].payload["details"]["harness_status"], "succeeded")
        harness_results = [e for e in cp.evidence.entries if e.kind == "harness_result"]
        self.assertEqual(len(harness_results), 1)
        self.assertEqual(harness_results[0].payload["status"], "succeeded")


class IdempotencyTests(ControlPlaneTestCase):
    def test_duplicate_start_replay_and_bitempotency_conflicts(self) -> None:
        cp, clock, harness = self.build()
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(TASK_ID, [s1], plan_id="plan-dup")
        first = cp.run(submission)
        self.assertTrue(first.accepted)
        self.assertEqual(len(harness.start_calls), 1)
        entries_after_first = cp.evidence.entry_count
        spent_after_first = cp.budget_ledger.get_ledger(TASK_ID, "USD").spent_minor_units
        second = cp.run(submission)
        self.assertIs(second, first)
        self.assertEqual(len(harness.start_calls), 1)
        self.assertEqual(cp.evidence.entry_count, entries_after_first)
        self.assertEqual(
            cp.budget_ledger.get_ledger(TASK_ID, "USD").spent_minor_units,
            spent_after_first,
        )
        # A second plan with the same deterministic idempotency key must fail
        # closed instead of repeating the side effect.
        submission2 = cp.submit(TASK_ID, [s1], plan_id="plan-dup-second")
        entries_after_second_submit = cp.evidence.entry_count
        lease_event_count = len(cp.leases.events)
        with self.assertRaises(DuplicateDispatchError):
            cp.run(submission2)
        self.assertEqual(len(harness.start_calls), 1)
        self.assertEqual(cp.evidence.entry_count, entries_after_second_submit)
        self.assertEqual(len(cp.leases.events), lease_event_count)
        self.assertEqual(
            cp.budget_ledger.get_ledger(TASK_ID, "USD").spent_minor_units,
            spent_after_first,
        )
        # Same idempotency key with a different payload meaning is a conflict.
        cp2, clock2, harness2 = self.build()
        s2 = _subtask(subtask_id="s1")
        submission3 = cp2.submit(TASK_ID, [s2], plan_id="plan-conflict")
        key = make_idempotency_key(s2, 1)
        cp2.idempotency.register(
            make_attempt_task_id("s1", 1), key, {"tampered": True}, now_unix_s=clock2.now
        )
        with self.assertRaises(IdempotencyConflictError):
            cp2.run(submission3)
        self.assertEqual(harness2.start_calls, [])
        self.assertEqual(cp2.leases.events, ())
        ledger2 = cp2.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger2.reserved_minor_units, ledger2.spent_minor_units), (0, 0))


class RetryTests(ControlPlaneTestCase):
    def test_retry_mints_new_attempt_key_and_charges_each_attempt(self) -> None:
        def fail_first(task: TaskEnvelope, run_id: str) -> HarnessResult:
            if task.task_id == "s1:a1":
                return HarnessResult(
                    task_id=task.task_id,
                    run_id=run_id,
                    status="failed",
                    output={},
                    artifacts=(),
                    error="transient",
                )
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.95, "cost_minor_units": 50},
                artifacts=("artifact://report",),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=fail_first)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1", budget_limit_minor_units=500)
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={
                "s1": SubtaskOptions(
                    workspace_ref="ws-retry",
                    retry_policy=RetryPolicy(
                        max_attempts=2,
                        retryable_classes=(OUTCOME_HARNESS_FAILED,),
                    ),
                )
            },
            plan_id="plan-retry",
        )
        result = cp.run(submission)
        self.assertTrue(result.accepted)
        outcome = result.outcomes[0]
        attempts = outcome.attempts
        self.assertEqual(
            [attempt.status for attempt in attempts],
            [OUTCOME_HARNESS_FAILED, OUTCOME_ACCEPTED],
        )
        self.assertEqual([attempt.task_id for attempt in attempts], ["s1:a1", "s1:a2"])
        self.assertEqual(
            [attempt.idempotency_key for attempt in attempts],
            [make_idempotency_key(s1, 1), make_idempotency_key(s1, 2)],
        )
        self.assertNotEqual(attempts[0].idempotency_key, attempts[1].idempotency_key)
        self.assertEqual(
            [task.task_id for task in harness.start_calls], ["s1:a1", "s1:a2"]
        )
        self.assertEqual(
            [task.idempotency_key for task in harness.start_calls],
            [attempts[0].idempotency_key, attempts[1].idempotency_key],
        )
        self.assertEqual([attempt.fencing_token for attempt in attempts], [1, 2])
        self.assertEqual(
            [cp.leases.lease_state(attempt.lease_id) for attempt in attempts],
            ["released", "released"],
        )
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 150))
        records = cp.idempotency.snapshot()["records"]
        self.assertEqual(len(records), 2)
        self.assertTrue(all(record["state"] == "dispatched" for record in records))
        self.assertEqual(
            sorted(record["task_id"] for record in records), ["s1:a1", "s1:a2"]
        )
        self.assertEqual(
            len([e for e in cp.evidence.entries if e.kind == "harness_result"]), 2
        )
        self.assertEqual(
            [
                e.payload["verdict"]
                for e in cp.evidence.entries
                if e.kind == "evaluation"
            ],
            [OUTCOME_HARNESS_FAILED, OUTCOME_ACCEPTED],
        )

    def test_retry_cap_stops_after_max_attempts(self) -> None:
        def always_fail(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="failed",
                output={},
                artifacts=(),
                error="always",
            )

        harness = FakeHarness(_descriptor(), result_factory=always_fail)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1", budget_limit_minor_units=500)
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={
                "s1": SubtaskOptions(
                    retry_policy=RetryPolicy(
                        max_attempts=2,
                        retryable_classes=(OUTCOME_HARNESS_FAILED,),
                    )
                )
            },
            plan_id="plan-retry-cap",
        )
        result = cp.run(submission)
        self.assertEqual(result.status, RUN_FAILED)
        outcome = result.outcomes[0]
        self.assertEqual(
            [attempt.status for attempt in outcome.attempts],
            [OUTCOME_HARNESS_FAILED, OUTCOME_HARNESS_FAILED],
        )
        self.assertEqual(len(harness.start_calls), 2)
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 200))
        # Replaying a completed failed plan performs no additional attempts.
        replay = cp.run(submission)
        self.assertIs(replay, result)
        self.assertEqual(len(harness.start_calls), 2)

    def test_only_allowed_classes_are_retried(self) -> None:
        def low_score(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.1, "cost_minor_units": 20},
                artifacts=(),
                error=None,
            )

        harness = FakeHarness(_descriptor(), result_factory=low_score)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1")
        submission = cp.submit(
            TASK_ID,
            [s1],
            options={
                "s1": SubtaskOptions(
                    retry_policy=RetryPolicy(
                        max_attempts=3,
                        retryable_classes=(OUTCOME_HARNESS_FAILED,),
                    )
                )
            },
            plan_id="plan-retry-class",
        )
        result = cp.run(submission)
        outcome = result.outcomes[0]
        self.assertEqual(outcome.status, OUTCOME_ACCEPTANCE_FAILED)
        self.assertEqual(len(outcome.attempts), 1)
        self.assertEqual(len(harness.start_calls), 1)
        with self.assertRaises(ControlPlaneValidationError):
            RetryPolicy(max_attempts=2, retryable_classes=(OUTCOME_FENCED_STALE,))


class ConsistencyTests(ControlPlaneTestCase):
    def test_full_evidence_ledger_lease_consistency_and_secret_scrubbing(self) -> None:
        secret = "sk-supersecret12345"

        def events_factory(task: TaskEnvelope, run_id: str) -> tuple[RunEvent, ...]:
            return (
                RunEvent(run_id=run_id, seq=0, kind="started", payload={"note": "start"}),
                RunEvent(
                    run_id=run_id,
                    seq=1,
                    kind="progress",
                    payload={
                        "api_key": secret,
                        "message": f"using token={secret}",
                    },
                ),
                RunEvent(
                    run_id=run_id,
                    seq=2,
                    kind="completed",
                    payload={"budget_tokens": 10},
                ),
            )

        def result_factory(task: TaskEnvelope, run_id: str) -> HarnessResult:
            if task.task_id.startswith("s1:"):
                return HarnessResult(
                    task_id=task.task_id,
                    run_id=run_id,
                    status="succeeded",
                    output={"score": 0.95, "cost_minor_units": 60, "text": "PASS"},
                    artifacts=("artifact://report",),
                    error=None,
                )
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"score": 0.99, "text": "PASS"},
                artifacts=("artifact://report",),
                error=None,
            )

        harness = FakeHarness(
            _descriptor(),
            result_factory=result_factory,
            events_factory=events_factory,
        )
        clock = FakeClock()
        cp, _, _ = self.build(clock=clock, harness=harness)
        s1 = _subtask(
            subtask_id="s1",
            acceptance_criteria=(SCORE_CRITERION, ARTIFACT_CRITERION),
        )
        s2 = _subtask(
            subtask_id="s2",
            task_kind="test.run",
            input={"prompt": "run tests"},
            dependencies=("s1",),
            acceptance_criteria=(SCORE_CRITERION, ARTIFACT_CRITERION),
        )
        submission = cp.submit(
            TASK_ID,
            [s1, s2],
            options={
                "s1": SubtaskOptions(
                    approval_class="change_control", workspace_ref="ws-full"
                ),
                "s2": SubtaskOptions(workspace_ref="ws-full"),
            },
            plan_id="plan-full",
        )
        requests = cp.request_approvals(
            submission,
            requested_by="planner-1",
            expires_at_unix_s=clock.now + 300.0,
        )
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].task_id, "s1:a1")
        approved = cp.approve(requests[0].approval_id, "reviewer-1")
        self.assertEqual(approved.state, "approved")

        result = cp.run(submission)
        self.assertEqual(result.status, RUN_ACCEPTED)
        self.assertTrue(result.accepted)
        self.assertEqual([o.subtask_id for o in result.outcomes], ["s1", "s2"])

        # Every evidence entry is trace-correlated and every ref points at it.
        self.assertEqual(
            {entry.trace_id for entry in cp.evidence.entries},
            {submission.plan_trace_id},
        )
        exported_spans = cp.tracer.spans
        span_ids = {span["span_id"] for span in exported_spans}
        self.assertTrue(
            all(span["trace_id"] == submission.plan_trace_id for span in exported_spans)
        )
        for ref in result.evidence:
            entry = cp.evidence.get_entry(ref.key)
            self.assertIsNotNone(entry)
            self.assertEqual(entry.sequence, ref.sequence)
            self.assertEqual(entry.fingerprint, ref.fingerprint)
            self.assertEqual(entry.trace_id, ref.trace_id)
            self.assertEqual(entry.span_id, ref.span_id)
            self.assertEqual(ref.trace_id, submission.plan_trace_id)
            self.assertIn(ref.span_id, span_ids)
        self.assertEqual(result.trace_id, submission.plan_trace_id)
        self.assertEqual(len(result.evidence), cp.evidence.entry_count)

        counts = Counter(entry.kind for entry in cp.evidence.entries)
        self.assertEqual(counts["schedule_decision"], 2)
        self.assertEqual(counts["plan_evidence"], 1)
        self.assertEqual(counts["approval_event"], 2)
        self.assertEqual(counts["resource_lease"], 2)
        self.assertEqual(counts["harness_result"], 2)
        self.assertEqual(counts["evaluation"], 2)
        self.assertEqual(counts["run_event"], 6)
        self.assertEqual(counts["budget_ledger"], 5)
        self.assertEqual(cp.evidence.entry_count, 22)

        # Secret-safe evidence: raw secret never persisted; cursor state matches.
        exported = cp.evidence.export_json()
        self.assertNotIn(secret, exported)
        self.assertIn("[REDACTED]", exported)
        progress_entries = [
            entry
            for entry in cp.evidence.entries
            if entry.kind == "run_event" and entry.payload["kind"] == "progress"
        ]
        self.assertEqual(len(progress_entries), 2)
        for entry in progress_entries:
            payload = entry.payload
            self.assertEqual(payload["payload"]["api_key"], "[REDACTED]")
            self.assertNotIn(secret, json.dumps(payload))
            self.assertIn("[REDACTED]", payload["payload"]["message"])
        for outcome in result.outcomes:
            self.assertEqual(cp.evidence.last_seq(outcome.run_id), 2)
            self.assertEqual(len(cp.evidence.read_run_events(outcome.run_id)), 3)

        # Ledger: two committed reservations, one actual + one fallback.
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual(ledger.limit_minor_units, 1000)
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 160))
        first_attempt = result.outcomes[0].attempts[0]
        second_attempt = result.outcomes[1].attempts[0]
        reservation1 = cp.budget_ledger.get_reservation(first_attempt.budget_reservation_id)
        self.assertEqual(
            (reservation1.status, reservation1.settled_minor_units, reservation1.fallback),
            ("committed", 60, False),
        )
        reservation2 = cp.budget_ledger.get_reservation(second_attempt.budget_reservation_id)
        self.assertEqual(
            (reservation2.status, reservation2.settled_minor_units, reservation2.fallback),
            ("committed", 100, True),
        )
        budget_entries = [
            entry for entry in cp.evidence.entries if entry.kind == "budget_ledger"
        ]
        last_budget = budget_entries[-1].payload
        self.assertEqual(last_budget["reserved_minor_units"], 0)
        self.assertEqual(last_budget["spent_minor_units"], 160)
        self.assertEqual(last_budget["updated_at_unix_s"], ledger.updated_at_unix_s)

        # Lease state and evidence fencing tokens are consistent and monotonic.
        attempts = [first_attempt, second_attempt]
        self.assertEqual([attempt.fencing_token for attempt in attempts], [1, 2])
        self.assertEqual(
            [cp.leases.lease_state(attempt.lease_id) for attempt in attempts],
            ["released", "released"],
        )
        self.assertEqual(cp.leases.fencing_token("ws-full"), 2)
        self.assertIsNone(cp.leases.current_lease("ws-full"))
        lease_entries = [
            entry for entry in cp.evidence.entries if entry.kind == "resource_lease"
        ]
        self.assertEqual(
            [entry.payload["fencing_token"] for entry in lease_entries], [1, 2]
        )
        self.assertEqual(
            sorted(entry.payload["lease_id"] for entry in lease_entries),
            sorted(attempt.lease_id for attempt in attempts),
        )

        # Idempotency store: one dispatched meaning per attempt, payload-bound.
        records = cp.idempotency.snapshot()["records"]
        self.assertEqual(len(records), 2)
        self.assertEqual(sorted(record["task_id"] for record in records), ["s1:a1", "s2:a1"])
        for record in records:
            self.assertEqual(record["state"], "dispatched")
            subtask_id = record["task_id"].split(":", 1)[0]
            envelope = submission.schedule.dispatch_for(subtask_id).envelope
            self.assertEqual(
                record["request_fingerprint"],
                compute_fingerprint(_envelope_payload(envelope)),
            )

        # Acceptance evaluator records and evidence evaluations agree.
        self.assertEqual(len(cp.evaluator.records), 2)
        for verdict in cp.evaluator.records:
            self.assertTrue(verdict.accepted)
            self.assertEqual(verdict.harness_status, "succeeded")
        evaluation_entries = [
            entry for entry in cp.evidence.entries if entry.kind == "evaluation"
        ]
        self.assertEqual(
            [entry.payload["verdict"] for entry in evaluation_entries],
            [VERDICT_ACCEPTED, VERDICT_ACCEPTED],
        )
        self.assertTrue(
            all(
                entry.payload["details"]["harness_status"] == "succeeded"
                for entry in evaluation_entries
            )
        )
        # Plan evidence embeds exactly the appended ScheduleDecision ids.
        decision_entries = [
            entry for entry in cp.evidence.entries if entry.kind == "schedule_decision"
        ]
        plan_entry = next(
            entry for entry in cp.evidence.entries if entry.kind == "plan_evidence"
        )
        self.assertEqual(
            sorted(item["decision_id"] for item in plan_entry.payload["decisions"]),
            sorted(entry.payload["decision_id"] for entry in decision_entries),
        )
        # Approval event chain is complete in evidence.
        approval_entries = [
            entry for entry in cp.evidence.entries if entry.kind == "approval_event"
        ]
        self.assertEqual(
            [entry.payload["state"] for entry in approval_entries],
            ["pending", "approved"],
        )

        # Replay is a pure cache hit: no new entries, no new harness calls.
        entries_before = cp.evidence.entry_count
        starts_before = len(harness.start_calls)
        replay = cp.run(submission)
        self.assertIs(replay, result)
        self.assertEqual(cp.evidence.entry_count, entries_before)
        self.assertEqual(len(harness.start_calls), starts_before)

    def test_dependency_failure_blocks_dependents(self) -> None:
        def fail_s1(task: TaskEnvelope, run_id: str) -> HarnessResult:
            return HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="failed",
                output={},
                artifacts=(),
                error="boom",
            )

        harness = FakeHarness(_descriptor(), result_factory=fail_s1)
        cp, clock, _ = self.build(harness=harness)
        s1 = _subtask(subtask_id="s1")
        s2 = _subtask(
            subtask_id="s2",
            task_kind="test.run",
            input={"prompt": "run tests"},
            dependencies=("s1",),
        )
        submission = cp.submit(TASK_ID, [s1, s2], plan_id="plan-dep-fail")
        result = cp.run(submission)
        self.assertEqual(result.status, RUN_FAILED)
        self.assertEqual(
            [o.status for o in result.outcomes],
            [OUTCOME_HARNESS_FAILED, OUTCOME_DEPENDENCY_FAILED],
        )
        self.assertEqual(len(harness.start_calls), 1)
        self.assertEqual(harness.start_calls[0].task_id, "s1:a1")
        self.assertEqual(result.outcomes[1].attempts, ())
        # No lease or budget was consumed for the blocked dependent.
        self.assertEqual(len(cp.leases.events), 2)
        ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 100))
        self.assertEqual(len(cp.idempotency.snapshot()["records"]), 1)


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
        ".acceptance",
        ".evidence",
        ".governance",
        ".registry",
        ".schemas",
        ".scheduler",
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

    def test_control_plane_imports_only_allowed_modules(self) -> None:
        path = (
            pathlib.Path(__file__).resolve().parents[1]
            / "aihub_control_plane"
            / "control_plane.py"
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
