"""Durable restart/recovery layer for the P1 control-plane loop (stdlib-only).

This module bridges :class:`aihub_control_plane.control_plane.ControlPlane` and
:class:`aihub_control_plane.state_store.StateStore` without modifying either
existing module.  It adds the crash/restart guarantees the in-memory loop
cannot provide on its own:

* every performed attempt is journaled durably (write-ahead ``dispatched``
  marker before ``harness.start`` plus a ``terminal`` outcome afterwards) in
  the state-store records namespace ``control_plane_attempt``;
* every side-effecting dispatch is guarded twice: by the in-memory
  ``IdempotencyStore`` restored from its snapshot and by the durable
  ``dispatch_records`` CAS in the state store;
* a dispatched attempt with no provable terminal outcome is fail-closed:
  for a non-read-only task it is reported as ``unknown_outcome`` and
  :meth:`DurableControlPlane.run` raises :class:`UnknownOutcomeError` until an
  explicit reconciliation record is appended; for a configured read-only
  task kind the attempt is abandoned and retried with a fresh attempt
  task_id/idempotency_key (still bounded by ``RetryPolicy.max_attempts``);
* governance state (budget ledger, leases/fencing, approvals, idempotency)
  and the evidence snapshot are saved in the state store on submit, approval
  transitions, pre-dispatch and terminal outcome, then restored on reload;
* submissions are replayed at their original timestamp so scheduler/plan
  evidence and budget snapshots dedupe instead of conflicting.

The read-only classification is explicit: only subtask task kinds listed in
``read_only_task_kinds`` are treated as safe-to-retry; by default the set is
empty (fail-closed: every unknown dispatched attempt needs reconciliation).
The module imports only the Python standard library, harness_contract and
sibling P1 modules; no provider SDK or adapter is imported.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

try:
    from harness_contract import Harness, HarnessDescriptor, TaskEnvelope
except ModuleNotFoundError:  # pragma: no cover - exercised outside repo layout
    _CONTRACT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "aihub-harness-contract")
    if _CONTRACT_DIR not in sys.path:
        sys.path.insert(0, _CONTRACT_DIR)
    from harness_contract import Harness, HarnessDescriptor, TaskEnvelope  # noqa: E402

from .control_plane import (
    ATTEMPT_OUTCOMES,
    OUTCOME_ACCEPTANCE_FAILED,
    OUTCOME_ACCEPTED,
    OUTCOME_BUDGET_OVERRUN,
    OUTCOME_FENCED_STALE,
    OUTCOME_HARNESS_ERROR,
    AttemptOutcome,
    ControlPlane,
    ControlPlaneError,
    ControlPlanePolicy,
    ControlPlaneSubmission,
    EvidenceRef,
    SubtaskOptions,
    _envelope_payload,
    _normalize_endpoint_states,
    _normalize_tag_vocabulary,
)
from .evidence import DuplicateEvidenceConflict, EvidenceSink, SecretScrubber
from .governance import BudgetError, DuplicateDispatchError, LeaseError
from .registry import HarnessRegistry
from .schemas import EndpointResourceProfile, SubtaskContract, canonical_json
from .state_store import StateStore

OUTCOME_UNKNOWN = "unknown_outcome"
RECONCILE_APPROVE_RETRY = "approve_retry"
RECONCILE_APPROVE_FAIL = "approve_fail"
RECONCILE_DECISIONS = (RECONCILE_APPROVE_RETRY, RECONCILE_APPROVE_FAIL)
RESOLUTION_READ_ONLY_RETRY = "read_only_retry"

CRASH_AFTER_DISPATCH_BEFORE_START = "after_dispatch_before_start"
CRASH_AFTER_START = "after_start"
CRASH_POINTS = (CRASH_AFTER_DISPATCH_BEFORE_START, CRASH_AFTER_START)

RECORD_SUBMISSION = "control_plane_submission"
RECORD_ATTEMPT = "control_plane_attempt"
RECORD_APPROVAL = "control_plane_approval"
RECORD_RECONCILIATION = "control_plane_reconciliation"

ATTEMPT_DISPATCHED = "dispatched"
ATTEMPT_TERMINAL = "terminal"
ATTEMPT_ABANDONED = "abandoned"


class RecoveryError(ControlPlaneError):
    """Base class for durable control-plane recovery errors."""


class RecoveryValidationError(RecoveryError):
    """Raised when a recovery API argument is malformed."""


class RecoveryStateError(RecoveryError):
    """Raised when durable recovery state is inconsistent or unsafe."""


class UnknownOutcomeError(RecoveryError):
    """Fail-closed error: dispatched attempt(s) have no provable outcome."""

    def __init__(
        self,
        message: str,
        *,
        unknown_outcomes: Iterable["UnknownOutcome"] = (),
    ) -> None:
        super().__init__(message)
        self.unknown_outcomes = tuple(unknown_outcomes)


class SimulatedCrash(BaseException):
    """Test-only fault injection marker; escapes ControlPlane's Exception handlers."""


@dataclass(frozen=True)
class UnknownOutcome:
    """A dispatched attempt with no provable terminal outcome after restart."""

    plan_id: str
    subtask_id: str
    attempt_no: int
    task_id: str
    idempotency_key: str
    task_kind: str
    read_only: bool
    dispatched_at_unix_s: float | None = None
    status: str = OUTCOME_UNKNOWN

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "subtask_id": self.subtask_id,
            "attempt_no": self.attempt_no,
            "task_id": self.task_id,
            "idempotency_key": self.idempotency_key,
            "task_kind": self.task_kind,
            "read_only": self.read_only,
            "dispatched_at_unix_s": self.dispatched_at_unix_s,
            "status": self.status,
        }


@dataclass(frozen=True)
class RecoveryReport:
    """Non-mutating classification of durable attempt journal state."""

    completed_attempts: tuple[AttemptOutcome, ...] = ()
    abandoned_attempts: tuple[AttemptOutcome, ...] = ()
    unknown_outcomes: tuple[UnknownOutcome, ...] = ()
    retryable_read_only: tuple[UnknownOutcome, ...] = ()
    reconciled: tuple[UnknownOutcome, ...] = ()

    @property
    def blocked(self) -> bool:
        return bool(self.unknown_outcomes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "completed_attempts": [item.to_dict() for item in self.completed_attempts],
            "abandoned_attempts": [item.to_dict() for item in self.abandoned_attempts],
            "unknown_outcomes": [item.to_dict() for item in self.unknown_outcomes],
            "retryable_read_only": [item.to_dict() for item in self.retryable_read_only],
            "reconciled": [item.to_dict() for item in self.reconciled],
        }


@dataclass
class _AttemptTimeline:
    plan_id: str
    subtask_id: str
    attempt_no: int
    task_id: str
    idempotency_key: str
    task_kind: str
    read_only: bool
    dispatched: Mapping[str, Any] | None = None
    terminal: Mapping[str, Any] | None = None
    abandoned: Mapping[str, Any] | None = None

    @property
    def key(self) -> tuple[str, str, int]:
        return (self.plan_id, self.subtask_id, self.attempt_no)


@dataclass
class _CleanupResult:
    lease_id: str | None = None
    fencing_token: int | None = None
    lease_outcome: str | None = None
    lease_error: str | None = None
    reservation_id: str | None = None
    settlement_kind: str | None = None
    settlement_amount_minor_units: int | None = None
    budget_changed: bool = False
    evidence: list[EvidenceRef] = field(default_factory=list)


def _attempt_event_key(
    store_key: str, plan_id: str, subtask_id: str, attempt_no: int, event: str
) -> tuple[str, str, str, int, str]:
    return ("attempt", store_key, plan_id, subtask_id, attempt_no, event)


def _approval_key(
    store_key: str, plan_id: str, subtask_id: str, attempt_no: int
) -> tuple[str, str, str, int]:
    return ("approval", store_key, plan_id, subtask_id, attempt_no)


def _reconciliation_key(
    store_key: str, plan_id: str, subtask_id: str, attempt_no: int
) -> tuple[str, str, str, int]:
    return ("reconcile", store_key, plan_id, subtask_id, attempt_no)


def _attempt_outcome_from_dict(data: Mapping[str, Any]) -> AttemptOutcome:
    evidence: list[EvidenceRef] = []
    for item in data.get("evidence", ()):
        evidence.append(
            EvidenceRef(
                kind=item["kind"],
                key=tuple(item["key"]),
                sequence=item["sequence"],
                fingerprint=item["fingerprint"],
                trace_id=item.get("trace_id"),
                span_id=item.get("span_id"),
                appended=bool(item.get("appended", False)),
            )
        )
    return AttemptOutcome(
        subtask_id=data["subtask_id"],
        attempt_no=data["attempt_no"],
        task_id=data["task_id"],
        idempotency_key=data["idempotency_key"],
        status=data["status"],
        verdict=data.get("verdict"),
        harness_id=data["harness_id"],
        profile_id=data["profile_id"],
        endpoint_id=data["endpoint_id"],
        run_id=data.get("run_id"),
        lease_id=data.get("lease_id"),
        fencing_token=data.get("fencing_token"),
        budget_reservation_id=data.get("budget_reservation_id"),
        settlement_kind=data.get("settlement_kind"),
        settlement_amount_minor_units=data.get("settlement_amount_minor_units"),
        error=data.get("error"),
        detail=data.get("detail", ""),
        evidence=tuple(evidence),
        trace_id=data.get("trace_id"),
        span_id=data.get("span_id"),
    )


_EVIDENCE_SNAPSHOT_FIELDS = frozenset(
    {"envelope_version", "entry_count", "entries", "cursors"}
)


def _evidence_snapshot_parts(
    snapshot: Any, *, label: str
) -> tuple[str, list[Any], dict[str, int]]:
    """Validate the shape of an evidence snapshot and derive its cursor state."""
    if not isinstance(snapshot, Mapping):
        raise RecoveryStateError(f"{label} must be a mapping")
    fields = set(snapshot)
    if fields != _EVIDENCE_SNAPSHOT_FIELDS:
        raise RecoveryStateError(
            f"{label} has unexpected fields {sorted(fields)!r}; expected "
            f"{sorted(_EVIDENCE_SNAPSHOT_FIELDS)!r}"
        )
    version = snapshot.get("envelope_version")
    if not isinstance(version, str) or not version.strip():
        raise RecoveryStateError(f"{label} has an invalid envelope_version")
    entries = snapshot.get("entries")
    if not isinstance(entries, list):
        raise RecoveryStateError(f"{label} entries must be a list")
    entry_count = snapshot.get("entry_count")
    if (
        isinstance(entry_count, bool)
        or not isinstance(entry_count, int)
        or entry_count != len(entries)
    ):
        raise RecoveryStateError(
            f"{label} entry_count {entry_count!r} does not match {len(entries)} entries"
        )
    cursors_raw = snapshot.get("cursors")
    if not isinstance(cursors_raw, Mapping):
        raise RecoveryStateError(f"{label} cursors must be a mapping")
    cursors: dict[str, int] = {}
    for run_id, last_seq in cursors_raw.items():
        if not isinstance(run_id, str) or not run_id.strip():
            raise RecoveryStateError(f"{label} cursors contain an invalid run_id")
        if (
            isinstance(last_seq, bool)
            or not isinstance(last_seq, int)
            or last_seq < -1
        ):
            raise RecoveryStateError(
                f"{label} cursor for run {run_id!r} is invalid: {last_seq!r}"
            )
        cursors[run_id] = last_seq
    derived: dict[str, int] = {}
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping):
            raise RecoveryStateError(f"{label} entry #{index + 1} must be a mapping")
        sequence = entry.get("sequence")
        if (
            isinstance(sequence, bool)
            or not isinstance(sequence, int)
            or sequence != index + 1
        ):
            raise RecoveryStateError(
                f"{label} entry #{index + 1} has non-contiguous sequence {sequence!r}"
            )
        if entry.get("envelope_version") != version:
            raise RecoveryStateError(
                f"{label} entry #{index + 1} envelope_version does not match the snapshot"
            )
        if entry.get("kind") != "run_event":
            continue
        payload = entry.get("payload")
        if not isinstance(payload, Mapping):
            raise RecoveryStateError(
                f"{label} run_event entry #{index + 1} has an invalid payload"
            )
        run_id = payload.get("run_id")
        seq = payload.get("seq")
        if not isinstance(run_id, str) or not run_id.strip():
            raise RecoveryStateError(
                f"{label} run_event entry #{index + 1} has an invalid run_id"
            )
        if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
            raise RecoveryStateError(
                f"{label} run_event entry #{index + 1} has an invalid seq"
            )
        last = derived.get(run_id, -1)
        if seq != last + 1:
            raise RecoveryStateError(
                f"{label} run_event entries for run {run_id!r} are not contiguous "
                f"at seq {seq}"
            )
        derived[run_id] = seq
    if canonical_json(cursors) != canonical_json(derived):
        raise RecoveryStateError(f"{label} cursors do not match the run_event entries")
    return version, entries, cursors


def _reconcile_evidence_snapshot(
    saved: Any, actual: Any
) -> tuple[bool, dict[str, Any]]:
    """Validate an append-only evidence file that is ahead of its saved snapshot.

    Returns a (changed, normalized_snapshot) pair.  changed is true only when
    the evidence source has additional append-only entries beyond the saved
    snapshot prefix.  Any divergence inside the overlapping prefix, a cursor
    regression, an inconsistent cursor/count, or saved-ahead-of-evidence state
    fails closed with RecoveryStateError.
    """
    saved_version, saved_entries, saved_cursors = _evidence_snapshot_parts(
        saved, label="durable evidence snapshot"
    )
    actual_version, actual_entries, actual_cursors = _evidence_snapshot_parts(
        actual, label="loaded evidence state"
    )
    if saved_version != actual_version:
        raise RecoveryStateError(
            "evidence envelope_version mismatch between the durable snapshot "
            f"({saved_version!r}) and the evidence source ({actual_version!r})"
        )
    if len(saved_entries) > len(actual_entries):
        raise RecoveryStateError(
            f"durable evidence snapshot has {len(saved_entries)} entries but the "
            f"evidence source only has {len(actual_entries)}; refusing to discard "
            "or rewrite append-only evidence"
        )
    for index, saved_entry in enumerate(saved_entries):
        if canonical_json(saved_entry) != canonical_json(actual_entries[index]):
            raise RecoveryStateError(
                f"evidence entry sequence {index + 1} diverges from the durable "
                "evidence snapshot prefix; refusing unsafe recovery"
            )
    for run_id, last_seq in saved_cursors.items():
        actual_seq = actual_cursors.get(run_id)
        if actual_seq is None or actual_seq < last_seq:
            raise RecoveryStateError(
                f"evidence cursor for run {run_id!r} regressed from {last_seq} "
                f"to {actual_seq!r}"
            )
    normalized = {
        "envelope_version": actual_version,
        "entry_count": len(actual_entries),
        "entries": actual_entries,
        "cursors": actual_cursors,
    }
    return len(saved_entries) != len(actual_entries), normalized


def _load_timelines(
    store: StateStore, store_key: str
) -> dict[tuple[str, str, int], _AttemptTimeline]:
    timelines: dict[tuple[str, str, int], _AttemptTimeline] = {}
    for record in store.list_records(RECORD_ATTEMPT):
        payload = record.payload
        if payload.get("store_key") != store_key:
            continue
        try:
            plan_id = payload["plan_id"]
            subtask_id = payload["subtask_id"]
            attempt_no = int(payload["attempt_no"])
            task_id = payload["task_id"]
            idempotency_key = payload["idempotency_key"]
            task_kind = payload.get("task_kind")
            read_only = bool(payload.get("read_only", False))
            event = payload["event"]
        except (KeyError, TypeError, ValueError) as exc:
            raise RecoveryStateError(
                f"corrupt control-plane attempt record seq={record.seq}: {exc}"
            ) from exc
        key = (plan_id, subtask_id, attempt_no)
        timeline = timelines.get(key)
        if timeline is None:
            if not isinstance(task_kind, str) or not task_kind:
                raise RecoveryStateError(
                    f"attempt record seq={record.seq} is missing task_kind"
                )
            timeline = _AttemptTimeline(
                plan_id=plan_id,
                subtask_id=subtask_id,
                attempt_no=attempt_no,
                task_id=task_id,
                idempotency_key=idempotency_key,
                task_kind=task_kind,
                read_only=read_only,
            )
            timelines[key] = timeline
        else:
            if (
                timeline.task_id != task_id
                or timeline.idempotency_key != idempotency_key
                or timeline.task_kind != task_kind
                or timeline.read_only != read_only
            ):
                raise RecoveryStateError(
                    f"conflicting attempt identity for {key!r}"
                )
        if event == ATTEMPT_DISPATCHED:
            if timeline.dispatched is not None:
                raise RecoveryStateError(f"duplicate dispatched record for {key!r}")
            timeline.dispatched = payload
        elif event == ATTEMPT_TERMINAL:
            if timeline.terminal is not None:
                raise RecoveryStateError(f"duplicate terminal record for {key!r}")
            if "outcome" not in payload:
                raise RecoveryStateError(f"terminal record for {key!r} has no outcome")
            timeline.terminal = payload
        elif event == ATTEMPT_ABANDONED:
            if timeline.abandoned is not None:
                raise RecoveryStateError(f"duplicate abandoned record for {key!r}")
            if "outcome" not in payload:
                raise RecoveryStateError(f"abandoned record for {key!r} has no outcome")
            timeline.abandoned = payload
        else:
            raise RecoveryStateError(f"unknown attempt event {event!r} for {key!r}")
    for key, timeline in timelines.items():
        if timeline.terminal is not None and timeline.abandoned is not None:
            raise RecoveryStateError(f"attempt {key!r} is both terminal and abandoned")
        if (timeline.terminal is not None or timeline.abandoned is not None) and (
            timeline.dispatched is None
        ):
            raise RecoveryStateError(
                f"attempt {key!r} has a resolution record without a dispatched record"
            )
    return timelines


_MUTATING_EVIDENCE_METHODS = (
    "append",
    "append_schedule_decision",
    "append_plan_evidence",
    "append_budget_ledger",
    "append_lease",
    "append_approval_event",
    "append_run_event",
    "ingest_event",
    "ingest_events",
    "append_harness_result",
    "append_evaluation",
)


class _FrozenEvidenceSink:
    """Read-through view used after a simulated crash: all appends fail closed."""

    def __init__(self, inner: EvidenceSink) -> None:
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def _frozen(self, *args: Any, **kwargs: Any) -> Any:
        raise RecoveryStateError("evidence sink is frozen after a simulated crash")


for _method_name in _MUTATING_EVIDENCE_METHODS:
    setattr(_FrozenEvidenceSink, _method_name, _FrozenEvidenceSink._frozen)


class _DurableHarness:
    """Harness adapter that writes the durable dispatch marker before start()."""

    def __init__(self, inner: Harness, owner: "DurableControlPlane", harness_id: str) -> None:
        self._inner = inner
        self._owner = owner
        self._harness_id = harness_id

    def describe(self) -> HarnessDescriptor:
        return self._inner.describe()

    def start(self, task: TaskEnvelope) -> str:
        return self._owner._durable_start(self._inner, self._harness_id, task)

    def events(self, run_id: str) -> Iterable[Any]:
        return self._inner.events(run_id)

    def result(self, run_id: str) -> Any:
        return self._inner.result(run_id)

    def cancel(self, run_id: str) -> None:
        return self._inner.cancel(run_id)


class DurableControlPlane(ControlPlane):
    """Control-plane loop with durable attempt journaling and restart recovery."""

    def __init__(
        self,
        store: StateStore,
        *,
        registry: HarnessRegistry,
        profiles: Iterable[EndpointResourceProfile | Mapping[str, Any]],
        harnesses: Mapping[str, Harness] | None = None,
        policy: ControlPlanePolicy | Mapping[str, Any] | None = None,
        budget_ledger: Any = None,
        leases: Any = None,
        approvals: Any = None,
        idempotency: Any = None,
        evidence: EvidenceSink | None = None,
        tracer: Any = None,
        evaluator: Any = None,
        clock: Callable[[], float] | None = None,
        scrubber: SecretScrubber | None = None,
        store_key: str = "default",
        read_only_task_kinds: Iterable[str] = (),
        evidence_path: str | os.PathLike[str] | None = None,
        restore: bool = True,
        simulate_crash_at: str | None = None,
    ) -> None:
        if not isinstance(store, StateStore):
            raise RecoveryValidationError("store must be a StateStore")
        if not isinstance(store_key, str) or not store_key.strip():
            raise RecoveryValidationError("store_key must be a non-empty string")
        if isinstance(read_only_task_kinds, (str, bytes)):
            raise RecoveryValidationError(
                "read_only_task_kinds must be an iterable of task kind strings"
            )
        try:
            read_only_kinds = tuple(read_only_task_kinds)
        except TypeError as exc:
            raise RecoveryValidationError(
                "read_only_task_kinds must be an iterable of task kind strings"
            ) from exc
        for item in read_only_kinds:
            if not isinstance(item, str) or not item.strip():
                raise RecoveryValidationError(
                    "read_only_task_kinds entries must be non-empty strings"
                )
        if simulate_crash_at is not None and simulate_crash_at not in CRASH_POINTS:
            raise RecoveryValidationError(
                f"simulate_crash_at must be one of {CRASH_POINTS!r} or None"
            )
        if clock is None:
            resolved_clock: Callable[[], float] = time.time
        elif callable(clock):
            resolved_clock = clock
        else:
            raise RecoveryValidationError("clock must be callable or None")

        submission_records: list[Mapping[str, Any]] = []
        if restore:
            submission_records = [
                record.payload
                for record in store.list_records(RECORD_SUBMISSION)
                if record.payload.get("store_key") == store_key
            ]
            if submission_records:
                stored_policy = submission_records[0].get("policy")
                if policy is None:
                    policy = dict(stored_policy)
                else:
                    candidate = (
                        policy.to_dict()
                        if isinstance(policy, ControlPlanePolicy)
                        else ControlPlanePolicy(**dict(policy)).to_dict()
                    )
                    if candidate != stored_policy:
                        raise RecoveryStateError(
                            "supplied ControlPlanePolicy does not match the policy "
                            "captured by the durable submission; refusing split-brain recovery"
                        )

        def restore_component(component: str, provided: Any, restorer: Callable[..., Any]) -> Any:
            if not restore:
                return provided
            if store.snapshot_state(component, key=store_key) is None:
                return provided
            if provided is not None:
                raise RecoveryStateError(
                    f"durable snapshot exists for {component!r} but a live manager "
                    "was supplied; refusing split-brain recovery"
                )
            return restorer(key=store_key, clock=resolved_clock)

        budget_ledger = restore_component(
            "budget_ledger", budget_ledger, store.restore_budget_ledger
        )
        leases = restore_component(
            "resource_lease", leases, store.restore_resource_lease
        )
        approvals = restore_component(
            "approval_gate", approvals, store.restore_approval_gate
        )
        idempotency = restore_component(
            "idempotency_store", idempotency, store.restore_idempotency_store
        )

        if evidence is not None and evidence_path is not None:
            raise RecoveryValidationError(
                "evidence and evidence_path are mutually exclusive"
            )
        evidence_snapshot = (
            store.snapshot_state("evidence_sink", key=store_key) if restore else None
        )
        if evidence is None:
            if evidence_path is not None:
                evidence = EvidenceSink(evidence_path, scrubber=scrubber)
            elif evidence_snapshot is not None:
                raise RecoveryStateError(
                    "durable evidence snapshot exists but no evidence_path was supplied; "
                    "refusing to start with an empty evidence sink"
                )
        if evidence is not None and evidence_snapshot is not None:
            saved = evidence_snapshot.snapshot
            actual = evidence.snapshot()
            if canonical_json(saved) != canonical_json(actual):
                changed, reconciled = _reconcile_evidence_snapshot(saved, actual)
                if not changed:
                    raise RecoveryStateError(
                        "restored evidence sink does not match the durable evidence "
                        "snapshot; evidence cursor/sequence state is inconsistent"
                    )
                # The append-only evidence file is ahead of the last persisted
                # snapshot (for example a crash after evidence appends but before
                # the terminal snapshot save).  Persist the reconciled snapshot
                # atomically so later restarts see an exact match.
                with store.transaction():
                    store.save_snapshot(
                        "evidence_sink",
                        reconciled,
                        key=store_key,
                        now_unix_s=resolved_clock(),
                    )

        super().__init__(
            registry=registry,
            profiles=profiles,
            harnesses=harnesses,
            policy=policy,
            budget_ledger=budget_ledger,
            leases=leases,
            approvals=approvals,
            idempotency=idempotency,
            evidence=evidence,
            tracer=tracer,
            evaluator=evaluator,
            clock=resolved_clock,
            scrubber=scrubber,
        )
        self.store = store
        self.store_key = store_key
        self._read_only_task_kinds = frozenset(read_only_kinds)
        self._evidence_path = evidence_path
        self._simulate_crash_at = simulate_crash_at
        self._crashed = False
        self._frozen_evidence: EvidenceSink | None = None
        self._attempt_local = threading.local()
        self._timelines: dict[tuple[str, str, int], _AttemptTimeline] = {}
        if restore:
            self._timelines = _load_timelines(store, store_key)
            self._reconcile_resolved_governance()
            self._restore_approval_mappings()
            for payload in submission_records:
                self._replay_submission(payload)
            self._load_resolved_attempts_into_cache()

    # -- accessors --------------------------------------------------------

    @property
    def read_only_task_kinds(self) -> tuple[str, ...]:
        return tuple(sorted(self._read_only_task_kinds))

    def is_read_only(self, contract: SubtaskContract) -> bool:
        return contract.task_kind in self._read_only_task_kinds

    # -- durable helpers --------------------------------------------------

    def _reload_timelines(self) -> None:
        self._timelines = _load_timelines(self.store, self.store_key)

    def _active_attempt(self) -> dict[str, Any] | None:
        return getattr(self._attempt_local, "ctx", None)

    def _append_record(
        self, namespace: str, dedupe_key: tuple[Any, ...], payload: Mapping[str, Any]
    ) -> None:
        now = self.now()
        full = dict(payload)
        full.setdefault("store_key", self.store_key)
        full.setdefault("recorded_at_unix_s", now)
        self.store.append_record(namespace, dedupe_key, full, now_unix_s=now)

    def _persist_all(self) -> None:
        if self._crashed:
            return
        now = self.now()
        with self.store.transaction():
            self.store.save_snapshot(
                "budget_ledger", self.budget_ledger.snapshot(), key=self.store_key, now_unix_s=now
            )
            self.store.save_snapshot(
                "resource_lease", self.leases.snapshot(), key=self.store_key, now_unix_s=now
            )
            self.store.save_snapshot(
                "approval_gate", self.approvals.snapshot(), key=self.store_key, now_unix_s=now
            )
            self.store.save_snapshot(
                "idempotency_store", self.idempotency.snapshot(), key=self.store_key, now_unix_s=now
            )
            self.store.save_snapshot(
                "evidence_sink", self.evidence.snapshot(), key=self.store_key, now_unix_s=now
            )

    def persist(self) -> None:
        """Persist current governance/evidence snapshots (no-op after a crash)."""
        self._persist_all()

    def _attempt_event_payload(
        self,
        timeline: _AttemptTimeline | Mapping[str, Any],
        event: str,
        *,
        extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if isinstance(timeline, _AttemptTimeline):
            plan_id = timeline.plan_id
            subtask_id = timeline.subtask_id
            attempt_no = timeline.attempt_no
            task_id = timeline.task_id
            idempotency_key = timeline.idempotency_key
            task_kind = timeline.task_kind
            read_only = timeline.read_only
        else:
            plan_id = timeline["plan_id"]
            subtask_id = timeline["subtask_id"]
            attempt_no = timeline["attempt_no"]
            task_id = timeline["task_id"]
            idempotency_key = timeline["idempotency_key"]
            task_kind = timeline["task_kind"]
            read_only = timeline["read_only"]
        payload: dict[str, Any] = {
            "store_key": self.store_key,
            "plan_id": plan_id,
            "subtask_id": subtask_id,
            "attempt_no": attempt_no,
            "event": event,
            "task_id": task_id,
            "idempotency_key": idempotency_key,
            "task_kind": task_kind,
            "read_only": bool(read_only),
            "recorded_at_unix_s": self.now(),
        }
        if extra:
            payload.update(dict(extra))
        return payload

    def _record_attempt_event(
        self,
        timeline: _AttemptTimeline,
        event: str,
        *,
        extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = self._attempt_event_payload(timeline, event, extra=extra)
        key = _attempt_event_key(
            self.store_key,
            timeline.plan_id,
            timeline.subtask_id,
            timeline.attempt_no,
            event,
        )
        self.store.append_record(RECORD_ATTEMPT, key, payload, now_unix_s=self.now())
        self._timelines = _load_timelines(self.store, self.store_key)
        return payload

    def _timeline_for(
        self, plan_id: str, subtask_id: str, attempt_no: int
    ) -> _AttemptTimeline | None:
        return self._timelines.get((plan_id, subtask_id, attempt_no))

    def _timelines_for_plan(self, plan_id: str) -> list[_AttemptTimeline]:
        return sorted(
            (item for item in self._timelines.values() if item.plan_id == plan_id),
            key=lambda item: (item.subtask_id, item.attempt_no),
        )

    def _reconciliation(self, timeline: _AttemptTimeline) -> Mapping[str, Any] | None:
        record = self.store.get_record(
            RECORD_RECONCILIATION,
            _reconciliation_key(
                self.store_key,
                timeline.plan_id,
                timeline.subtask_id,
                timeline.attempt_no,
            ),
        )
        return None if record is None else record.payload

    def _restore_approval_mappings(self) -> None:
        for record in self.store.list_records(RECORD_APPROVAL):
            payload = record.payload
            if payload.get("store_key") != self.store_key:
                continue
            try:
                plan_id = payload["plan_id"]
                subtask_id = payload["subtask_id"]
                attempt_no = int(payload["attempt_no"])
                approval_id = payload["approval_id"]
            except (KeyError, TypeError, ValueError) as exc:
                raise RecoveryStateError(
                    f"corrupt approval mapping record seq={record.seq}: {exc}"
                ) from exc
            owner = (plan_id, subtask_id, attempt_no)
            self._approval_ids[owner] = approval_id
            self._approval_owner[approval_id] = owner

    def _replay_submission(self, payload: Mapping[str, Any]) -> None:
        plan_id = payload["plan_id"]
        if plan_id in self._submissions:
            return
        original_clock = self._clock
        created_at = float(payload["created_at_unix_s"])
        self._clock = lambda: created_at
        try:
            ControlPlane.submit(
                self,
                payload["task_id"],
                payload["subtasks"],
                options=payload.get("options"),
                plan_id=plan_id,
                plan_version=int(payload.get("plan_version", 1)),
                scheduler_policy=payload.get("scheduler_policy"),
                endpoint_states=payload.get("endpoint_states"),
                tag_vocabulary=payload.get("tag_vocabulary"),
            )
        finally:
            self._clock = original_clock

    def _reconcile_resolved_governance(self) -> bool:
        """Repair governance snapshots that lag a journaled outcome.

        A crash in _record_terminal_outcome can persist the terminal (or
        abandoned) attempt record and the append-only evidence file while the
        governance snapshot save never commits.  The outcome record is
        authoritative: reconcile the restored budget reservation and lease to
        the recorded settlement/cleanup, then persist all snapshots atomically.
        """
        changed = False
        for timeline in sorted(self._timelines.values(), key=lambda item: item.key):
            record = (
                timeline.terminal
                if timeline.terminal is not None
                else timeline.abandoned
            )
            if record is None:
                continue
            try:
                outcome = _attempt_outcome_from_dict(record["outcome"])
            except (KeyError, TypeError, ValueError) as exc:
                raise RecoveryStateError(
                    f"corrupt resolved outcome for attempt {timeline.key!r}: {exc}"
                ) from exc
            recorded_at = record.get("recorded_at_unix_s")
            if isinstance(recorded_at, (int, float)) and not isinstance(recorded_at, bool):
                now = float(recorded_at)
            else:
                now = self.now()
            changed = self._reconcile_outcome_budget(outcome, now=now) or changed
            changed = (
                self._reconcile_outcome_lease(timeline, outcome, now=now) or changed
            )
        if changed:
            self._persist_all()
        return changed

    def _reconcile_outcome_budget(self, outcome: AttemptOutcome, *, now: float) -> bool:
        reservation_id = outcome.budget_reservation_id
        if not isinstance(reservation_id, str) or not reservation_id.strip():
            return False
        try:
            reservation = self.budget_ledger.get_reservation(reservation_id)
        except BudgetError as exc:
            raise RecoveryStateError(
                f"resolved outcome references missing budget reservation "
                f"{reservation_id!r}: {exc}"
            ) from exc
        kind = outcome.settlement_kind
        amount = outcome.settlement_amount_minor_units
        if kind in ("commit", "fallback"):
            if (
                isinstance(amount, bool)
                or not isinstance(amount, int)
                or amount < 0
            ):
                raise RecoveryStateError(
                    f"resolved outcome for reservation {reservation_id!r} has an "
                    f"invalid settlement amount {amount!r}"
                )
            if reservation.status == "committed":
                if (
                    reservation.settlement_kind != kind
                    or reservation.settled_minor_units != amount
                ):
                    raise RecoveryStateError(
                        f"restored budget reservation {reservation_id!r} conflicts "
                        f"with the durable outcome settlement ({kind}, {amount})"
                    )
                return False
            if reservation.status != "reserved":
                raise RecoveryStateError(
                    f"restored budget reservation {reservation_id!r} is "
                    f"{reservation.status!r} but the durable outcome settled it as {kind!r}"
                )
            settlement_key = f"{reservation_id}:settle"
            try:
                if kind == "commit":
                    self.budget_ledger.commit(
                        reservation_id,
                        amount,
                        settlement_key=settlement_key,
                        now_unix_s=now,
                    )
                else:
                    self.budget_ledger.settle_fallback(
                        reservation_id,
                        settlement_key=settlement_key,
                        now_unix_s=now,
                    )
            except BudgetError as exc:
                raise RecoveryStateError(
                    f"cannot reconcile budget reservation {reservation_id!r} with "
                    f"durable outcome: {exc}"
                ) from exc
            return True
        if kind in ("released", "release"):
            if reservation.status == "released":
                return False
            if reservation.status != "reserved":
                raise RecoveryStateError(
                    f"restored budget reservation {reservation_id!r} is "
                    f"{reservation.status!r} but the durable outcome released it"
                )
            try:
                self.budget_ledger.release(
                    reservation_id,
                    settlement_key=f"{reservation_id}:settle",
                    reason="recovered_released_outcome",
                    now_unix_s=now,
                )
            except BudgetError as exc:
                raise RecoveryStateError(
                    f"cannot reconcile released reservation {reservation_id!r} "
                    f"with durable outcome: {exc}"
                ) from exc
            return True
        if kind in (None, "none"):
            if reservation.status == "reserved":
                raise RecoveryStateError(
                    f"restored budget reservation {reservation_id!r} is still "
                    "reserved but the durable outcome recorded no settlement"
                )
            return False
        raise RecoveryStateError(
            f"resolved outcome for reservation {reservation_id!r} has unknown "
            f"settlement kind {kind!r}"
        )

    def _reconcile_outcome_lease(
        self, timeline: _AttemptTimeline, outcome: AttemptOutcome, *, now: float
    ) -> bool:
        lease_id = outcome.lease_id
        if not isinstance(lease_id, str) or not lease_id.strip():
            return False
        try:
            state = self.leases.lease_state(lease_id)
        except LeaseError as exc:
            raise RecoveryStateError(
                f"resolved outcome references missing lease {lease_id!r}: {exc}"
            ) from exc
        if state != "active":
            return False
        fencing_token = outcome.fencing_token
        if (
            isinstance(fencing_token, bool)
            or not isinstance(fencing_token, int)
            or fencing_token < 1
        ):
            raise RecoveryStateError(
                f"resolved outcome for lease {lease_id!r} has an invalid fencing "
                f"token {fencing_token!r}"
            )
        clean_completion = (
            timeline.abandoned is None
            and outcome.status
            in (OUTCOME_ACCEPTED, OUTCOME_ACCEPTANCE_FAILED, OUTCOME_BUDGET_OVERRUN)
        )
        try:
            if clean_completion:
                self.leases.release(
                    lease_id,
                    fencing_token,
                    reason="recovered_terminal_outcome",
                    now_unix_s=now,
                )
            else:
                self.leases.cancel(
                    lease_id,
                    fencing_token,
                    reason="recovered_terminal_outcome",
                    now_unix_s=now,
                )
        except LeaseError as exc:
            raise RecoveryStateError(
                f"cannot reconcile lease {lease_id!r} with durable outcome: {exc}"
            ) from exc
        return True

    def _load_resolved_attempts_into_cache(self) -> None:
        for timeline in self._timelines.values():
            if timeline.terminal is not None:
                outcome = _attempt_outcome_from_dict(timeline.terminal["outcome"])
            elif timeline.abandoned is not None:
                outcome = _attempt_outcome_from_dict(timeline.abandoned["outcome"])
            else:
                continue
            key = timeline.key
            existing = self._attempt_outcomes.get(key)
            if existing is not None and existing.to_dict() != outcome.to_dict():
                raise RecoveryStateError(
                    f"cached attempt outcome conflicts with durable record for {key!r}"
                )
            self._attempt_outcomes[key] = outcome

    # -- public API overrides ---------------------------------------------

    def submit(
        self,
        task_id: str,
        subtasks: Iterable[SubtaskContract | Mapping[str, Any]],
        *,
        options: Mapping[str, SubtaskOptions | Mapping[str, Any]] | None = None,
        plan_id: str | None = None,
        plan_version: int = 1,
        scheduler_policy: str | None = None,
        endpoint_states: Mapping[str, Any] | None = None,
        tag_vocabulary: Iterable[str] | None = None,
    ) -> ControlPlaneSubmission:
        if tag_vocabulary is not None and not isinstance(tag_vocabulary, (str, bytes)):
            try:
                tag_vocabulary = list(tag_vocabulary)
            except TypeError:
                pass
        submission = super().submit(
            task_id,
            subtasks,
            options=options,
            plan_id=plan_id,
            plan_version=plan_version,
            scheduler_policy=scheduler_policy,
            endpoint_states=endpoint_states,
            tag_vocabulary=tag_vocabulary,
        )
        normalized_states = _normalize_endpoint_states(endpoint_states)
        normalized_tags = _normalize_tag_vocabulary(tag_vocabulary)
        payload = {
            "store_key": self.store_key,
            "plan_id": submission.plan_id,
            "task_id": submission.task_id,
            "plan_version": submission.plan_version,
            "subtasks": [item.to_dict() for item in submission.graph.subtasks],
            "options": {
                subtask_id: option.to_dict()
                for subtask_id, option in sorted(submission.options.items())
            },
            "endpoint_states": normalized_states,
            "tag_vocabulary": list(normalized_tags) if normalized_tags is not None else None,
            "scheduler_policy": submission.schedule.policy,
            "policy": submission.policy.to_dict(),
            "created_at_unix_s": submission.created_at_unix_s,
        }
        self._append_record(
            RECORD_SUBMISSION,
            ("submission", self.store_key, submission.plan_id),
            payload,
        )
        self._persist_all()
        return submission

    def request_approval(
        self,
        submission: ControlPlaneSubmission | str,
        subtask_id: str,
        *,
        requested_by: str,
        expires_at_unix_s: float | None = None,
        attempt_no: int = 1,
        reason: str = "approval requested",
    ) -> Any:
        request = super().request_approval(
            submission,
            subtask_id,
            requested_by=requested_by,
            expires_at_unix_s=expires_at_unix_s,
            attempt_no=attempt_no,
            reason=reason,
        )
        sub = self._resolve_submission(submission)
        self._append_record(
            RECORD_APPROVAL,
            _approval_key(self.store_key, sub.plan_id, subtask_id, attempt_no),
            {
                "store_key": self.store_key,
                "plan_id": sub.plan_id,
                "subtask_id": subtask_id,
                "attempt_no": attempt_no,
                "approval_id": request.approval_id,
                "recorded_at_unix_s": self.now(),
            },
        )
        self._persist_all()
        return request

    def approve(
        self, approval_id: str, actor_id: str, *, reason: str = "approved"
    ) -> Any:
        request = super().approve(approval_id, actor_id, reason=reason)
        self._persist_all()
        return request

    def reject(
        self, approval_id: str, actor_id: str, *, reason: str = "rejected"
    ) -> Any:
        request = super().reject(approval_id, actor_id, reason=reason)
        self._persist_all()
        return request

    def _resolve_harness(self, harness_id: str) -> Harness:
        inner = super()._resolve_harness(harness_id)
        return _DurableHarness(inner, self, harness_id)  # type: ignore[return-value]

    # -- recovery inspection / reconciliation ------------------------------

    def recovery_report(self, plan_id: str | None = None) -> RecoveryReport:
        completed: list[AttemptOutcome] = []
        abandoned: list[AttemptOutcome] = []
        unknown: list[UnknownOutcome] = []
        retryable: list[UnknownOutcome] = []
        reconciled: list[UnknownOutcome] = []
        for timeline in sorted(
            self._timelines.values(),
            key=lambda item: (item.plan_id, item.subtask_id, item.attempt_no),
        ):
            if plan_id is not None and timeline.plan_id != plan_id:
                continue
            if timeline.terminal is not None:
                completed.append(_attempt_outcome_from_dict(timeline.terminal["outcome"]))
                continue
            if timeline.abandoned is not None:
                abandoned.append(_attempt_outcome_from_dict(timeline.abandoned["outcome"]))
                continue
            if timeline.dispatched is None:
                continue
            unknown_outcome = self._unknown_outcome(timeline)
            if timeline.read_only:
                retryable.append(unknown_outcome)
                continue
            reconciliation = self._reconciliation(timeline)
            if reconciliation is None:
                unknown.append(unknown_outcome)
            else:
                reconciled.append(unknown_outcome)
        return RecoveryReport(
            completed_attempts=tuple(completed),
            abandoned_attempts=tuple(abandoned),
            unknown_outcomes=tuple(unknown),
            retryable_read_only=tuple(retryable),
            reconciled=tuple(reconciled),
        )

    def _unknown_outcome(self, timeline: _AttemptTimeline) -> UnknownOutcome:
        dispatched = timeline.dispatched or {}
        dispatched_at = dispatched.get("recorded_at_unix_s")
        return UnknownOutcome(
            plan_id=timeline.plan_id,
            subtask_id=timeline.subtask_id,
            attempt_no=timeline.attempt_no,
            task_id=timeline.task_id,
            idempotency_key=timeline.idempotency_key,
            task_kind=timeline.task_kind,
            read_only=timeline.read_only,
            dispatched_at_unix_s=(
                float(dispatched_at) if isinstance(dispatched_at, (int, float)) else None
            ),
        )

    def record_reconciliation(
        self,
        plan_id: str,
        subtask_id: str,
        attempt_no: int,
        *,
        approver_id: str,
        reason: str,
        decision: str = RECONCILE_APPROVE_RETRY,
    ) -> dict[str, Any]:
        if not isinstance(plan_id, str) or not plan_id.strip():
            raise RecoveryValidationError("plan_id must be a non-empty string")
        if not isinstance(subtask_id, str) or not subtask_id.strip():
            raise RecoveryValidationError("subtask_id must be a non-empty string")
        if isinstance(attempt_no, bool) or not isinstance(attempt_no, int) or attempt_no < 1:
            raise RecoveryValidationError("attempt_no must be an integer >= 1")
        if not isinstance(approver_id, str) or not approver_id.strip():
            raise RecoveryValidationError("approver_id must be a non-empty string")
        if not isinstance(reason, str) or not reason.strip():
            raise RecoveryValidationError("reason must be a non-empty string")
        if decision not in RECONCILE_DECISIONS:
            raise RecoveryValidationError(
                f"decision must be one of {RECONCILE_DECISIONS!r}"
            )
        timeline = self._timeline_for(plan_id, subtask_id, attempt_no)
        if timeline is None:
            raise RecoveryValidationError(
                f"no durable attempt record for plan={plan_id!r} "
                f"subtask={subtask_id!r} attempt={attempt_no}"
            )
        if timeline.terminal is not None or timeline.abandoned is not None:
            raise RecoveryValidationError(
                "attempt already has a resolved outcome; reconciliation is not applicable"
            )
        if timeline.dispatched is None:
            raise RecoveryValidationError("attempt was never dispatched; nothing to reconcile")
        if timeline.read_only:
            raise RecoveryValidationError(
                "read-only attempt is safe to retry and does not require reconciliation"
            )
        payload = {
            "store_key": self.store_key,
            "plan_id": plan_id,
            "subtask_id": subtask_id,
            "attempt_no": attempt_no,
            "task_id": timeline.task_id,
            "idempotency_key": timeline.idempotency_key,
            "approver_id": approver_id,
            "reason": reason,
            "decision": decision,
            "recorded_at_unix_s": self.now(),
        }
        existing = self._reconciliation(timeline)
        if existing is not None:
            if (
                existing.get("approver_id") == approver_id
                and existing.get("decision") == decision
                and existing.get("reason") == reason
            ):
                return dict(existing)
            raise RecoveryStateError(
                "a different reconciliation decision is already recorded for this attempt"
            )
        self.store.append_record(
            RECORD_RECONCILIATION,
            _reconciliation_key(self.store_key, plan_id, subtask_id, attempt_no),
            payload,
            now_unix_s=self.now(),
        )
        return payload

    # -- run / attempt execution -------------------------------------------

    def run(self, submission: ControlPlaneSubmission | str) -> Any:
        sub = self._resolve_submission(submission)
        self._prepare_run(sub)
        result = super().run(submission)
        self._persist_all()
        return result

    def _prepare_run(self, submission: ControlPlaneSubmission) -> None:
        timelines = self._timelines_for_plan(submission.plan_id)
        unknown: list[UnknownOutcome] = []
        for timeline in timelines:
            if timeline.terminal is not None or timeline.abandoned is not None:
                continue
            if timeline.dispatched is None:
                continue
            if timeline.read_only:
                continue
            if self._reconciliation(timeline) is None:
                unknown.append(self._unknown_outcome(timeline))
        if unknown:
            rendered = ", ".join(
                f"{item.subtask_id}:a{item.attempt_no} task={item.task_id} "
                f"key={item.idempotency_key}"
                for item in unknown
            )
            raise UnknownOutcomeError(
                f"plan {submission.plan_id!r} has dispatched attempt(s) with no provable "
                f"terminal outcome (unknown_outcome): {rendered}; refusal to re-dispatch "
                "without reconciliation",
                unknown_outcomes=unknown,
            )
        for timeline in timelines:
            if timeline.terminal is not None or timeline.abandoned is not None:
                continue
            if timeline.dispatched is None:
                continue
            if timeline.read_only:
                self._resolve_abandoned_attempt(
                    submission,
                    timeline,
                    resolution=RESOLUTION_READ_ONLY_RETRY,
                    status=OUTCOME_HARNESS_ERROR,
                )
                continue
            reconciliation = self._reconciliation(timeline)
            if reconciliation is None:  # pragma: no cover - raised above
                continue
            decision = reconciliation["decision"]
            if decision == RECONCILE_APPROVE_RETRY:
                self._resolve_abandoned_attempt(
                    submission,
                    timeline,
                    resolution=f"reconciliation_retry:{reconciliation['approver_id']}",
                    status=OUTCOME_HARNESS_ERROR,
                )
            elif decision == RECONCILE_APPROVE_FAIL:
                self._resolve_abandoned_attempt(
                    submission,
                    timeline,
                    resolution=f"reconciliation_fail:{reconciliation['approver_id']}",
                    status=OUTCOME_FENCED_STALE,
                )
            else:  # pragma: no cover - validated on write
                raise RecoveryStateError(
                    f"unknown reconciliation decision {decision!r}"
                )

    def _resolve_abandoned_attempt(
        self,
        submission: ControlPlaneSubmission,
        timeline: _AttemptTimeline,
        *,
        resolution: str,
        status: str,
    ) -> AttemptOutcome:
        existing = self._timelines.get(timeline.key)
        if existing is not None and existing.abandoned is not None:
            outcome = _attempt_outcome_from_dict(existing.abandoned["outcome"])
            self._attempt_outcomes[timeline.key] = outcome
            return outcome
        cleanup = self._cleanup_abandoned_attempt(
            submission, timeline, resolution=resolution, status=status
        )
        try:
            base = submission.schedule.dispatch_for(timeline.subtask_id)
        except Exception as exc:
            raise RecoveryStateError(
                f"cannot resolve unknown attempt {timeline.key!r}: {exc}"
            ) from exc
        outcome = AttemptOutcome(
            subtask_id=timeline.subtask_id,
            attempt_no=timeline.attempt_no,
            task_id=timeline.task_id,
            idempotency_key=timeline.idempotency_key,
            status=status,
            verdict=status,
            harness_id=base.harness_id,
            profile_id=base.profile_id,
            endpoint_id=base.endpoint_id,
            run_id=None,
            lease_id=cleanup.lease_id,
            fencing_token=cleanup.fencing_token,
            budget_reservation_id=cleanup.reservation_id,
            settlement_kind=cleanup.settlement_kind,
            settlement_amount_minor_units=cleanup.settlement_amount_minor_units,
            error=OUTCOME_UNKNOWN,
            detail=(
                f"dispatched attempt had no provable terminal outcome; "
                f"resolved via {resolution}"
            ),
            evidence=tuple(cleanup.evidence),
        )
        self._record_attempt_event(
            timeline,
            ATTEMPT_ABANDONED,
            extra={"resolution": resolution, "outcome": outcome.to_dict()},
        )
        self._attempt_outcomes[timeline.key] = outcome
        self._persist_all()
        return outcome

    def _append_recovery_budget_ledger(
        self,
        contract: SubtaskContract,
        currency: str,
        timeline: _AttemptTimeline,
        resolution: str,
    ) -> EvidenceRef:
        """Append recovery cleanup ledger evidence without clashing with crash leftovers.

        The evidence file can be ahead of the restored budget-ledger snapshot when
        an attempt crashed after appending settlement evidence but before the
        snapshot was saved.  In that case the deterministic ledger-event key is
        already occupied by the crashed process's entry with different content;
        append the recovered ledger state under a deterministic recovery key
        instead of failing closed on a false duplicate.
        """
        try:
            return self._append_budget_ledger(contract.task_id, currency, None)
        except DuplicateEvidenceConflict:
            record = self.budget_ledger.get_ledger(contract.task_id, currency)
            key = (
                "budget_ledger",
                contract.task_id,
                record.ledger_id,
                "recovery",
                timeline.task_id,
                timeline.attempt_no,
                resolution,
                canonical_json(record.to_dict()),
            )
            result = self.evidence.append_budget_ledger(record, dedupe_key=key)
            return EvidenceRef.from_append(result)

    def _cleanup_abandoned_attempt(
        self,
        submission: ControlPlaneSubmission,
        timeline: _AttemptTimeline,
        *,
        resolution: str,
        status: str,
    ) -> _CleanupResult:
        result = _CleanupResult()
        try:
            contract = submission.subtask(timeline.subtask_id)
            option = submission.option(timeline.subtask_id)
        except KeyError as exc:
            raise RecoveryStateError(
                f"attempt {timeline.key!r} references unknown subtask {timeline.subtask_id!r}"
            ) from exc
        workspace_ref = self._workspace_ref(submission, contract, option)
        now = self.now()
        lease_snapshot = self.leases.snapshot()
        current = lease_snapshot.get("current", {})
        leases_raw = lease_snapshot.get("leases", {})
        lease_id = current.get(workspace_ref) if isinstance(current, Mapping) else None
        if lease_id is not None and isinstance(leases_raw, Mapping):
            lease_data = leases_raw.get(lease_id)
            if (
                isinstance(lease_data, Mapping)
                and lease_data.get("holder_id") == f"control-plane:{timeline.task_id}"
            ):
                try:
                    receipt = self.leases.cancel(
                        lease_id,
                        int(lease_data["fencing_token"]),
                        reason="recovery_unknown_outcome",
                        now_unix_s=now,
                    )
                    result.lease_id = lease_id
                    result.fencing_token = receipt.fencing_token
                    result.lease_outcome = receipt.outcome
                except LeaseError as exc:
                    result.lease_error = f"{type(exc).__name__}: {exc}"
        budget_snapshot = self.budget_ledger.snapshot()
        reservations = budget_snapshot.get("reservations", ())
        for item in reservations:
            if not isinstance(item, Mapping):
                continue
            reservation_id = item.get("reservation_id")
            if not isinstance(reservation_id, str):
                continue
            if (
                not reservation_id.startswith(f"reserve:{timeline.task_id}:")
                or item.get("status") != "reserved"
            ):
                continue
            receipt = self.budget_ledger.settle_fallback(
                reservation_id,
                settlement_key=f"{reservation_id}:settle",
                now_unix_s=now,
            )
            result.reservation_id = reservation_id
            result.settlement_kind = receipt.kind
            result.settlement_amount_minor_units = receipt.amount_minor_units
            result.budget_changed = True
            currency = item.get("currency", contract.budget_currency)
            ledger_ref = self._append_recovery_budget_ledger(
                contract, currency, timeline, resolution
            )
            result.evidence.append(ledger_ref)
        evaluation = self.evidence.append_evaluation(
            timeline.task_id,
            run_id=f"unknown:{timeline.task_id}",
            evaluator_version=self.evaluator.evaluator_version,
            verdict=status,
            details={
                "status": OUTCOME_UNKNOWN,
                "resolution": resolution,
                "recovered": True,
                "lease_id": result.lease_id,
                "lease_outcome": result.lease_outcome,
                "lease_error": result.lease_error,
                "reservation_id": result.reservation_id,
                "settlement_kind": result.settlement_kind,
                "settlement_amount_minor_units": result.settlement_amount_minor_units,
            },
            trace=None,
        )
        result.evidence.append(EvidenceRef.from_append(evaluation))
        return result

    def _execute_attempt(
        self,
        submission: ControlPlaneSubmission,
        contract: SubtaskContract,
        option: SubtaskOptions,
        dispatch: Any,
        attempt_no: int,
        span: Any,
    ) -> AttemptOutcome:
        plan_id = submission.plan_id
        subtask_id = contract.subtask_id
        key = (plan_id, subtask_id, attempt_no)
        timeline = self._timelines.get(key)
        if timeline is not None and timeline.terminal is not None:
            outcome = _attempt_outcome_from_dict(timeline.terminal["outcome"])
            self._attempt_outcomes[key] = outcome
            return outcome
        if timeline is not None and timeline.abandoned is not None:
            outcome = _attempt_outcome_from_dict(timeline.abandoned["outcome"])
            self._attempt_outcomes[key] = outcome
            return outcome
        if timeline is not None and timeline.dispatched is not None:
            raise RecoveryStateError(
                f"attempt {key!r} was dispatched without a resolved terminal outcome; "
                "run preparation must fail closed or reconcile it first"
            )
        kwargs = {
            "plan_id": plan_id,
            "subtask_id": subtask_id,
            "attempt_no": attempt_no,
            "task_id": dispatch.attempt_task_id,
            "idempotency_key": dispatch.idempotency_key,
            "task_kind": contract.task_kind,
            "read_only": self.is_read_only(contract),
            "submission": submission,
            "contract": contract,
            "option": option,
            "dispatch": dispatch,
            "guard_error": None,
        }
        self._attempt_local.ctx = kwargs
        try:
            try:
                outcome = super()._execute_attempt(
                    submission, contract, option, dispatch, attempt_no, span
                )
            except BaseException:
                raise
            else:
                guard_error = kwargs.get("guard_error")
                if guard_error is not None:
                    raise guard_error
                self._attempt_outcomes[key] = outcome
                self._record_terminal_outcome(
                    kwargs, dispatch, contract, outcome
                )
                return outcome
        finally:
            self._attempt_local.ctx = None

    def _record_terminal_outcome(
        self,
        ctx: Mapping[str, Any],
        dispatch: Any,
        contract: SubtaskContract,
        outcome: AttemptOutcome,
    ) -> None:
        timeline = self._timelines.get(
            (ctx["plan_id"], ctx["subtask_id"], ctx["attempt_no"])
        )
        if timeline is None or timeline.dispatched is None:
            raise RecoveryStateError(
                "refusing to record a terminal outcome without a durable dispatched marker"
            )
        self._record_attempt_event(
            timeline,
            ATTEMPT_TERMINAL,
            extra={"run_id": outcome.run_id, "outcome": outcome.to_dict()},
        )
        self._persist_all()

    def _durable_start(
        self, inner: Harness, harness_id: str, envelope: TaskEnvelope
    ) -> str:
        ctx = self._active_attempt()
        if ctx is None:
            raise RecoveryStateError(
                "harness.start was invoked outside a tracked durable attempt"
            )
        if ctx.get("guard_error") is not None:
            raise ctx["guard_error"]
        task_id = ctx["task_id"]
        idempotency_key = ctx["idempotency_key"]
        if envelope.task_id != task_id or envelope.idempotency_key != idempotency_key:
            raise RecoveryStateError(
                "harness envelope does not match the tracked attempt identity"
            )
        payload = _envelope_payload(envelope)
        plan_id = ctx["plan_id"]
        subtask_id = ctx["subtask_id"]
        attempt_no = ctx["attempt_no"]
        timeline = _AttemptTimeline(
            plan_id=plan_id,
            subtask_id=subtask_id,
            attempt_no=attempt_no,
            task_id=task_id,
            idempotency_key=idempotency_key,
            task_kind=ctx["task_kind"],
            read_only=ctx["read_only"],
        )
        now = self.now()
        try:
            with self.store.transaction():
                self.store.register_dispatch(
                    task_id, idempotency_key, payload, now_unix_s=now
                )
                self.store.dispatch(task_id, idempotency_key, now_unix_s=now)
                self._record_attempt_event(
                    timeline,
                    ATTEMPT_DISPATCHED,
                    extra={"harness_id": harness_id},
                )
                self._persist_all()
        except DuplicateDispatchError as exc:
            ctx["guard_error"] = exc
            self._reload_timelines()
            raise
        except BaseException:
            self._reload_timelines()
            raise
        if self._simulate_crash_at == CRASH_AFTER_DISPATCH_BEFORE_START:
            self._trigger_simulated_crash("after durable dispatch, before harness.start")
        run_id = inner.start(envelope)
        if not isinstance(run_id, str) or not run_id.strip():
            raise RecoveryStateError(
                f"harness {harness_id!r} returned invalid run_id {run_id!r}"
            )
        if self._simulate_crash_at == CRASH_AFTER_START:
            self._trigger_simulated_crash("after harness.start side effect, before terminal record")
        return run_id

    def _trigger_simulated_crash(self, detail: str) -> None:
        self._crashed = True
        inner = self.evidence
        if not isinstance(inner, _FrozenEvidenceSink):
            self._frozen_evidence = inner
            self.evidence = _FrozenEvidenceSink(inner)  # type: ignore[assignment]
        raise SimulatedCrash(f"simulated crash {detail}")


__all__ = [
    "ATTEMPT_ABANDONED",
    "ATTEMPT_DISPATCHED",
    "ATTEMPT_TERMINAL",
    "CRASH_AFTER_DISPATCH_BEFORE_START",
    "CRASH_AFTER_START",
    "DurableControlPlane",
    "OUTCOME_UNKNOWN",
    "RECONCILE_APPROVE_FAIL",
    "RECONCILE_APPROVE_RETRY",
    "RECONCILE_DECISIONS",
    "RESOLUTION_READ_ONLY_RETRY",
    "RecoveryError",
    "RecoveryReport",
    "RecoveryStateError",
    "RecoveryValidationError",
    "SimulatedCrash",
    "UnknownOutcome",
    "UnknownOutcomeError",
]
