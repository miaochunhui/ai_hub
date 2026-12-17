"""AIHub control-plane P1 minimal submission/run loop (stdlib-only).

This module wires the frozen P1 records and the standalone P1 modules into one
deterministic, offline-testable control-plane loop:

    SubtaskContract DAG
      -> compile_subtask_dag (validate/cycle/topo order/digests)
      -> hard filter + capability match + baseline schedule (schedule_baseline),
         producing ScheduleDecision + PlanEvidence
      -> pre-dispatch approval gate when approval_class != "none"
      -> idempotency register (one meaning per key, duplicate-dispatch guard)
      -> budget reserve before dispatch (BudgetLedger)
      -> exclusive workspace lease acquire with fencing token (ResourceLease)
      -> deterministic TaskEnvelope (attempt task id + idempotency key)
      -> harness.start() through the injected harness_contract.Harness protocol
      -> cursor-based RunEvent ingest into EvidenceSink (secret-scrubbed JSON)
      -> lease/fencing validation, deadline/timer cancellation
      -> acceptance evaluation on HarnessResult (AcceptanceEvaluator)
      -> budget settlement (explicit actual or explicit fallback, never silent 0)
      -> lease release and retry of only policy-allowed failure classes with a
         NEW attempt task id + NEW idempotency key.

Every record appended to the EvidenceSink carries OTel-compatible trace/span
ids from the local Tracer; the ids are returned on the submission/result as
EvidenceRef entries.

Layering: this module imports only the Python standard library,
harness_contract (the protocol/envelope types) and sibling P1 modules
(schemas, scheduler, governance, evidence, acceptance, registry). It never
imports aihub_adapters, OpenHands/DSH SDKs or any provider SDK, and never
instantiates a harness itself: concrete implementations are injected through
the HarnessRegistry implementation_ref or an explicit harnesses mapping.

Two contract details that the frozen SubtaskContract schema has no fields for
are supplied by the caller as per-subtask SubtaskOptions:

* approval_class: any value other than "none" requires a pre-dispatch approval
  bound to the exact TaskEnvelope payload and approval policy version;
* workspace_ref / retry_policy / scheduling requirements.

Structured acceptance criteria: SubtaskContract.acceptance_criteria is a tuple
of strings. This loop requires each string to be a JSON object encoding one
structured predicate for acceptance.parse_criteria (free-text criteria are
rejected fail-closed rather than silently treated as passing).

Budget model: the per-task ledger limit is the sum of the DAG's
budget_limit_minor_units per currency; each attempt reserves the selected
endpoint profile's cost_per_run_minor_units before dispatch. The selected
profile's currency and currency_minor_unit must exactly match the subtask's
budget_currency and budget_currency_minor_unit; mismatches fail closed in the
hard filter and at budget setup/reservation before any ledger or adapter side
effect. Settlement uses an explicit actual cost from
HarnessResult.output["cost_minor_units"] when present and valid; otherwise it
explicitly falls back to the reserved amount (never a silent zero).

Retries: a retry mints attempt n+1 (<subtask_id>:a<n+1>) with a new idempotency
key, keeps the scheduled harness/profile/endpoint, and requires a new approval
when the subtask's approval_class != "none" (the approval is bound to the exact
envelope of each attempt).
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

try:
    from harness_contract import Harness, HarnessDescriptor, HarnessResult, TaskEnvelope
except ModuleNotFoundError:  # pragma: no cover - exercised when run outside repo layout
    _CONTRACT_DIR = pathlib.Path(__file__).resolve().parents[2] / "aihub-harness-contract"
    if str(_CONTRACT_DIR) not in sys.path:
        sys.path.insert(0, str(_CONTRACT_DIR))
    from harness_contract import Harness, HarnessDescriptor, HarnessResult, TaskEnvelope  # noqa: E402

from .acceptance import (
    AcceptanceCriteriaError,
    AcceptanceCriterion,
    AcceptanceEvaluator,
    VERDICT_ACCEPTANCE_FAILED,
    VERDICT_ACCEPTED,
    VERDICT_CANCELLED,
    VERDICT_HARNESS_FAILED,
    parse_criteria,
)
from .evidence import (
    AppendResult,
    EvidenceSink,
    SecretScrubber,
    Span,
    TraceContext,
    Tracer,
)
from .governance import (
    ApprovalError,
    ApprovalGate,
    ApprovalRequest,
    BudgetLedger,
    DuplicateDispatchError,
    IdempotencyStore,
    LeaseError,
    LeaseExpiredError,
    LeaseTerminatedError,
    OverBudgetError,
    ResourceClaimConflictError,
    ResourceLease,
    StaleFencingTokenError,
)
from .registry import HarnessRegistry
from .schemas import (
    EndpointResourceProfile,
    SubtaskContract,
    compute_fingerprint,
)
from .scheduler import (
    POLICY_CAPABILITY_GREEDY,
    SUPPORTED_POLICIES,
    CompiledDAG,
    DispatchPlan,
    EndpointState,
    ScheduleResult,
    SchedulingRequirements,
    build_dispatch_plan,
    compile_subtask_dag,
    schedule_baseline,
)

CONTROL_PLANE_SCHEMA_VERSION = "aihub.control_plane.v1"

APPROVAL_CLASS_NONE = "none"
DEFAULT_APPROVAL_POLICY_VERSION = "aihub.approval_policy.v1"

OUTCOME_ACCEPTED = VERDICT_ACCEPTED
OUTCOME_ACCEPTANCE_FAILED = VERDICT_ACCEPTANCE_FAILED
OUTCOME_HARNESS_FAILED = VERDICT_HARNESS_FAILED
OUTCOME_CANCELLED = VERDICT_CANCELLED
OUTCOME_DEADLINE_EXCEEDED = "deadline_exceeded"
OUTCOME_FENCED_STALE = "fenced_stale"
OUTCOME_DEPENDENCY_FAILED = "dependency_failed"
OUTCOME_HARNESS_ERROR = "harness_error"
OUTCOME_BUDGET_OVERRUN = "budget_overrun"

ATTEMPT_OUTCOMES = (
    OUTCOME_ACCEPTED,
    OUTCOME_ACCEPTANCE_FAILED,
    OUTCOME_HARNESS_FAILED,
    OUTCOME_CANCELLED,
    OUTCOME_DEADLINE_EXCEEDED,
    OUTCOME_FENCED_STALE,
    OUTCOME_HARNESS_ERROR,
    OUTCOME_BUDGET_OVERRUN,
)
SUBTASK_OUTCOMES = ATTEMPT_OUTCOMES + (OUTCOME_DEPENDENCY_FAILED,)
# Failure classes that a RetryPolicy may opt into retrying. Fenced stale
# results, dependency failures and budget overruns are never retryable.
RETRYABLE_OUTCOMES = (
    OUTCOME_HARNESS_FAILED,
    OUTCOME_ACCEPTANCE_FAILED,
    OUTCOME_CANCELLED,
    OUTCOME_DEADLINE_EXCEEDED,
    OUTCOME_HARNESS_ERROR,
)

RUN_ACCEPTED = "accepted"
RUN_FAILED = "failed"
RUN_STATUSES = (RUN_ACCEPTED, RUN_FAILED)

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class ControlPlaneError(ValueError):
    """Base class for every control-plane loop error."""


class ControlPlaneValidationError(ControlPlaneError):
    """Raised when a submit/run option or record is malformed."""


class ControlPlaneConflictError(ControlPlaneError):
    """Raised when a plan_id/idempotency meaning is reused with different input."""


class UnknownPlanError(ControlPlaneError):
    """Raised when run()/request_approval() references an unknown plan_id."""


class ControlPlaneSchedulingError(ControlPlaneError):
    """Raised when the baseline schedule leaves any subtask unscheduled.

    The error carries the full ScheduleResult and the evidence refs appended
    for the rejected/deferred decisions so callers can inspect the explicit
    rejection codes. No budget, lease, idempotency or adapter side effect has
    happened when this is raised.
    """

    def __init__(
        self,
        message: str,
        *,
        plan_id: str,
        schedule: ScheduleResult,
        evidence: tuple["EvidenceRef", ...] = (),
    ) -> None:
        super().__init__(message)
        self.plan_id = plan_id
        self.schedule = schedule
        self.evidence = evidence

    @property
    def unscheduled_subtask_ids(self) -> tuple[str, ...]:
        return tuple(
            decision.subtask_id
            for decision in self.schedule.decisions
            if decision.decision != "scheduled"
        )


class ControlPlaneProtocolError(ControlPlaneError):
    """Raised when the harness implementation does not match the registry."""


# ---------------------------------------------------------------------------
# Small validation helpers
# ---------------------------------------------------------------------------


def _require_text(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ControlPlaneValidationError(f"{name} must be a non-empty string")
    return value


def _require_int(name: str, value: object, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ControlPlaneValidationError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ControlPlaneValidationError(f"{name} must be >= {minimum}")
    return value


def _require_positive_number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ControlPlaneValidationError(f"{name} must be a finite number > 0")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise ControlPlaneValidationError(f"{name} must be a finite number > 0")
    return number


def _envelope_payload(envelope: TaskEnvelope) -> dict[str, Any]:
    """Canonical JSON payload of a harness_contract.TaskEnvelope.

    The harness_contract TaskEnvelope is a frozen dataclass without to_dict();
    this is the exact payload used for the approval binding digest and the
    IdempotencyStore meaning fingerprint.
    """
    return {
        "task_id": envelope.task_id,
        "task_kind": envelope.task_kind,
        "contract_version": envelope.contract_version,
        "input": dict(envelope.input),
        "idempotency_key": envelope.idempotency_key,
        "deadline_unix_s": envelope.deadline_unix_s,
        "budget_usd": envelope.budget_usd,
    }


# ---------------------------------------------------------------------------
# Policy / options
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RetryPolicy:
    """Attempt-level retry policy restricted to explicit failure classes."""

    max_attempts: int = 1
    retryable_classes: tuple[str, ...] = (OUTCOME_HARNESS_FAILED,)

    def __post_init__(self) -> None:
        _require_int("max_attempts", self.max_attempts, minimum=1)
        if isinstance(self.retryable_classes, (str, bytes)) or not isinstance(
            self.retryable_classes, (list, tuple, set, frozenset)
        ):
            raise ControlPlaneValidationError(
                "retryable_classes must be a sequence of outcome names"
            )
        classes: list[str] = []
        for item in self.retryable_classes:
            name = _require_text("retryable_classes item", item)
            if name not in RETRYABLE_OUTCOMES:
                raise ControlPlaneValidationError(
                    f"retryable class {name!r} is not allowed; allowed: {list(RETRYABLE_OUTCOMES)!r}"
                )
            classes.append(name)
        object.__setattr__(self, "retryable_classes", tuple(sorted(set(classes))))

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "RetryPolicy":
        if not isinstance(data, Mapping):
            raise ControlPlaneValidationError("RetryPolicy requires a mapping")
        unknown = sorted(set(data) - {"max_attempts", "retryable_classes"})
        if unknown:
            raise ControlPlaneValidationError(
                f"RetryPolicy: unknown field(s): {unknown!r}"
            )
        return cls(
            max_attempts=data.get("max_attempts", 1),
            retryable_classes=tuple(data.get("retryable_classes", (OUTCOME_HARNESS_FAILED,))),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_attempts": self.max_attempts,
            "retryable_classes": list(self.retryable_classes),
        }


@dataclass(frozen=True)
class SubtaskOptions:
    """Per-subtask control-plane options the frozen SubtaskContract cannot carry."""

    approval_class: str = APPROVAL_CLASS_NONE
    workspace_ref: str | None = None
    retry_policy: RetryPolicy | None = None
    requirements: SchedulingRequirements | None = None

    def __post_init__(self) -> None:
        _require_text("approval_class", self.approval_class)
        if self.workspace_ref is not None:
            _require_text("workspace_ref", self.workspace_ref)
        if self.retry_policy is not None and not isinstance(self.retry_policy, RetryPolicy):
            if isinstance(self.retry_policy, Mapping):
                object.__setattr__(
                    self, "retry_policy", RetryPolicy.from_mapping(self.retry_policy)
                )
            else:
                raise ControlPlaneValidationError(
                    "retry_policy must be a RetryPolicy or mapping"
                )
        if self.requirements is not None and not isinstance(
            self.requirements, SchedulingRequirements
        ):
            if isinstance(self.requirements, Mapping):
                object.__setattr__(
                    self,
                    "requirements",
                    SchedulingRequirements.from_mapping(self.requirements),
                )
            else:
                raise ControlPlaneValidationError(
                    "requirements must be a SchedulingRequirements or mapping"
                )

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "SubtaskOptions":
        if not isinstance(data, Mapping):
            raise ControlPlaneValidationError("SubtaskOptions requires a mapping")
        unknown = sorted(
            set(data) - {"approval_class", "workspace_ref", "retry_policy", "requirements"}
        )
        if unknown:
            raise ControlPlaneValidationError(
                f"SubtaskOptions: unknown field(s): {unknown!r}"
            )
        return cls(**{key: data[key] for key in data})

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_class": self.approval_class,
            "workspace_ref": self.workspace_ref,
            "retry_policy": self.retry_policy.to_dict() if self.retry_policy else None,
            "requirements": self.requirements.to_dict() if self.requirements else None,
        }


@dataclass(frozen=True)
class ControlPlanePolicy:
    """Immutable policy snapshot captured by every submission."""

    scheduler_policy: str = POLICY_CAPABILITY_GREEDY
    approval_policy_version: str = DEFAULT_APPROVAL_POLICY_VERSION
    approval_ttl_s: float = 3600.0
    lease_ttl_s: float = 300.0
    attempt_timeout_s: float | None = None
    workspace_prefix: str = "workspace"
    default_retry_policy: RetryPolicy = field(default_factory=RetryPolicy)

    def __post_init__(self) -> None:
        if self.scheduler_policy not in SUPPORTED_POLICIES:
            raise ControlPlaneValidationError(
                f"unsupported scheduler_policy {self.scheduler_policy!r}; "
                f"supported: {list(SUPPORTED_POLICIES)!r}"
            )
        _require_text("approval_policy_version", self.approval_policy_version)
        object.__setattr__(
            self, "approval_ttl_s", _require_positive_number("approval_ttl_s", self.approval_ttl_s)
        )
        object.__setattr__(
            self, "lease_ttl_s", _require_positive_number("lease_ttl_s", self.lease_ttl_s)
        )
        if self.attempt_timeout_s is not None:
            object.__setattr__(
                self,
                "attempt_timeout_s",
                _require_positive_number("attempt_timeout_s", self.attempt_timeout_s),
            )
        _require_text("workspace_prefix", self.workspace_prefix)
        if not isinstance(self.default_retry_policy, RetryPolicy):
            if isinstance(self.default_retry_policy, Mapping):
                object.__setattr__(
                    self,
                    "default_retry_policy",
                    RetryPolicy.from_mapping(self.default_retry_policy),
                )
            else:
                raise ControlPlaneValidationError(
                    "default_retry_policy must be a RetryPolicy or mapping"
                )

    def to_dict(self) -> dict[str, Any]:
        return {
            "scheduler_policy": self.scheduler_policy,
            "approval_policy_version": self.approval_policy_version,
            "approval_ttl_s": self.approval_ttl_s,
            "lease_ttl_s": self.lease_ttl_s,
            "attempt_timeout_s": self.attempt_timeout_s,
            "workspace_prefix": self.workspace_prefix,
            "default_retry_policy": self.default_retry_policy.to_dict(),
        }


# ---------------------------------------------------------------------------
# Evidence / attempt / submission / result records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EvidenceRef:
    """Pointer to one appended evidence entry plus its trace/span ids."""

    kind: str
    key: tuple[str | int, ...]
    sequence: int
    fingerprint: str
    trace_id: str | None
    span_id: str | None
    appended: bool

    @classmethod
    def from_append(cls, result: AppendResult) -> "EvidenceRef":
        entry = result.entry
        return cls(
            kind=entry.kind,
            key=tuple(entry.key),
            sequence=entry.sequence,
            fingerprint=entry.fingerprint,
            trace_id=entry.trace_id,
            span_id=entry.span_id,
            appended=result.appended,
        )

    @property
    def duplicate(self) -> bool:
        return not self.appended

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "key": list(self.key),
            "sequence": self.sequence,
            "fingerprint": self.fingerprint,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "appended": self.appended,
        }


@dataclass(frozen=True)
class AttemptOutcome:
    """Terminal outcome of one dispatched (or pre-dispatch rejected) attempt."""

    subtask_id: str
    attempt_no: int
    task_id: str
    idempotency_key: str
    status: str
    verdict: str | None
    harness_id: str
    profile_id: str
    endpoint_id: str
    run_id: str | None = None
    lease_id: str | None = None
    fencing_token: int | None = None
    budget_reservation_id: str | None = None
    settlement_kind: str | None = None
    settlement_amount_minor_units: int | None = None
    error: str | None = None
    detail: str = ""
    evidence: tuple[EvidenceRef, ...] = ()
    trace_id: str | None = None
    span_id: str | None = None

    def __post_init__(self) -> None:
        if self.status not in ATTEMPT_OUTCOMES:
            raise ControlPlaneValidationError(
                f"unknown attempt status {self.status!r}"
            )
        if self.verdict is not None and not isinstance(self.verdict, str):
            raise ControlPlaneValidationError("verdict must be a string or None")

    @property
    def accepted(self) -> bool:
        return self.status == OUTCOME_ACCEPTED

    def to_dict(self) -> dict[str, Any]:
        return {
            "subtask_id": self.subtask_id,
            "attempt_no": self.attempt_no,
            "task_id": self.task_id,
            "idempotency_key": self.idempotency_key,
            "status": self.status,
            "accepted": self.accepted,
            "verdict": self.verdict,
            "harness_id": self.harness_id,
            "profile_id": self.profile_id,
            "endpoint_id": self.endpoint_id,
            "run_id": self.run_id,
            "lease_id": self.lease_id,
            "fencing_token": self.fencing_token,
            "budget_reservation_id": self.budget_reservation_id,
            "settlement_kind": self.settlement_kind,
            "settlement_amount_minor_units": self.settlement_amount_minor_units,
            "error": self.error,
            "detail": self.detail,
            "evidence": [ref.to_dict() for ref in self.evidence],
            "trace_id": self.trace_id,
            "span_id": self.span_id,
        }


@dataclass(frozen=True)
class SubtaskOutcome:
    """Final outcome of one subtask after its retry loop converged."""

    subtask_id: str
    status: str
    harness_id: str
    profile_id: str
    endpoint_id: str
    attempts: tuple[AttemptOutcome, ...] = ()
    error: str | None = None
    detail: str = ""
    evidence: tuple[EvidenceRef, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in SUBTASK_OUTCOMES:
            raise ControlPlaneValidationError(
                f"unknown subtask status {self.status!r}"
            )

    @property
    def accepted(self) -> bool:
        return self.status == OUTCOME_ACCEPTED

    @property
    def final_attempt(self) -> AttemptOutcome | None:
        return self.attempts[-1] if self.attempts else None

    @property
    def verdict(self) -> str | None:
        final = self.final_attempt
        return final.verdict if final is not None else self.status

    @property
    def task_id(self) -> str | None:
        final = self.final_attempt
        return final.task_id if final is not None else None

    @property
    def idempotency_key(self) -> str | None:
        final = self.final_attempt
        return final.idempotency_key if final is not None else None

    @property
    def run_id(self) -> str | None:
        final = self.final_attempt
        return final.run_id if final is not None else None

    @property
    def lease_id(self) -> str | None:
        final = self.final_attempt
        return final.lease_id if final is not None else None

    @property
    def fencing_token(self) -> int | None:
        final = self.final_attempt
        return final.fencing_token if final is not None else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "subtask_id": self.subtask_id,
            "status": self.status,
            "accepted": self.accepted,
            "verdict": self.verdict,
            "harness_id": self.harness_id,
            "profile_id": self.profile_id,
            "endpoint_id": self.endpoint_id,
            "task_id": self.task_id,
            "idempotency_key": self.idempotency_key,
            "run_id": self.run_id,
            "lease_id": self.lease_id,
            "fencing_token": self.fencing_token,
            "error": self.error,
            "detail": self.detail,
            "attempts": [attempt.to_dict() for attempt in self.attempts],
            "evidence": [ref.to_dict() for ref in self.evidence],
        }


@dataclass(frozen=True)
class ControlPlaneSubmission:
    """Scheduled plan ready to be run (approval/budget/lease/dispatch happen in run)."""

    plan_id: str
    task_id: str
    graph: CompiledDAG
    schedule: ScheduleResult
    options: Mapping[str, SubtaskOptions]
    criteria: Mapping[str, tuple[AcceptanceCriterion, ...]]
    policy: ControlPlanePolicy
    trace_context: TraceContext
    evidence: tuple[EvidenceRef, ...]
    created_at_unix_s: float
    plan_version: int = 1

    @property
    def plan_trace_id(self) -> str:
        return self.trace_context.trace_id

    @property
    def plan_span_id(self) -> str:
        return self.trace_context.span_id

    def subtask(self, subtask_id: str) -> SubtaskContract:
        for contract in self.graph.subtasks:
            if contract.subtask_id == subtask_id:
                return contract
        raise KeyError(subtask_id)

    def dispatch(self, subtask_id: str) -> DispatchPlan:
        return self.schedule.dispatch_for(subtask_id)

    def option(self, subtask_id: str) -> SubtaskOptions:
        try:
            return self.options[subtask_id]
        except KeyError:
            raise KeyError(subtask_id) from None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": CONTROL_PLANE_SCHEMA_VERSION,
            "plan_id": self.plan_id,
            "task_id": self.task_id,
            "plan_version": self.plan_version,
            "graph": self.graph.to_dict(),
            "schedule": self.schedule.to_dict(),
            "options": {
                subtask_id: option.to_dict()
                for subtask_id, option in sorted(self.options.items())
            },
            "criteria": {
                subtask_id: [criterion.to_dict() for criterion in criteria]
                for subtask_id, criteria in sorted(self.criteria.items())
            },
            "policy": self.policy.to_dict(),
            "trace_context": self.trace_context.to_dict(),
            "created_at_unix_s": self.created_at_unix_s,
            "evidence": [ref.to_dict() for ref in self.evidence],
        }


@dataclass(frozen=True)
class ControlPlaneResult:
    """Result of running a submission (idempotent: replay returns the same object)."""

    plan_id: str
    task_id: str
    status: str
    outcomes: tuple[SubtaskOutcome, ...]
    evidence: tuple[EvidenceRef, ...]
    trace_id: str | None
    span_id: str | None

    def __post_init__(self) -> None:
        if self.status not in RUN_STATUSES:
            raise ControlPlaneValidationError(f"unknown run status {self.status!r}")

    @property
    def accepted(self) -> bool:
        return self.status == RUN_ACCEPTED

    def outcome_for(self, subtask_id: str) -> SubtaskOutcome:
        for outcome in self.outcomes:
            if outcome.subtask_id == subtask_id:
                return outcome
        raise KeyError(subtask_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": CONTROL_PLANE_SCHEMA_VERSION,
            "plan_id": self.plan_id,
            "task_id": self.task_id,
            "status": self.status,
            "accepted": self.accepted,
            "outcomes": [outcome.to_dict() for outcome in self.outcomes],
            "evidence": [ref.to_dict() for ref in self.evidence],
            "trace_id": self.trace_id,
            "span_id": self.span_id,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_subtask_criteria(contract: SubtaskContract) -> tuple[AcceptanceCriterion, ...]:
    """Decode the string acceptance_criteria as JSON structured predicates."""
    raw_items: list[Mapping[str, Any]] = []
    for index, item in enumerate(contract.acceptance_criteria):
        if not isinstance(item, str):
            raise AcceptanceCriteriaError(
                f"subtask {contract.subtask_id!r} acceptance_criteria[{index}] must be a string"
            )
        try:
            decoded = json.loads(item)
        except (TypeError, ValueError) as exc:
            raise AcceptanceCriteriaError(
                f"subtask {contract.subtask_id!r} acceptance_criteria[{index}] must be a "
                "JSON object encoding a structured predicate; free-text criteria are not "
                "supported by the P1 control-plane loop"
            ) from exc
        if not isinstance(decoded, Mapping):
            raise AcceptanceCriteriaError(
                f"subtask {contract.subtask_id!r} acceptance_criteria[{index}] must decode "
                "to a JSON object"
            )
        raw_items.append(decoded)
    return parse_criteria(raw_items)


def _normalize_endpoint_states(endpoint_states: Any) -> dict[str, dict[str, Any]] | None:
    if endpoint_states is None:
        return None
    if not isinstance(endpoint_states, Mapping):
        raise ControlPlaneValidationError("endpoint_states must be a mapping or None")
    normalized: dict[str, dict[str, Any]] = {}
    for key in sorted(endpoint_states, key=lambda item: str(item)):
        if not isinstance(key, str) or not key.strip():
            raise ControlPlaneValidationError(
                "endpoint_states keys must be non-empty strings"
            )
        value = endpoint_states[key]
        if isinstance(value, EndpointState):
            state = value
        elif isinstance(value, Mapping):
            try:
                state = EndpointState.from_mapping(value)
            except Exception as exc:
                raise ControlPlaneValidationError(str(exc)) from exc
        else:
            raise ControlPlaneValidationError(
                "endpoint_states values must be EndpointState or mappings"
            )
        normalized[key] = state.to_dict()
    return normalized


def _normalize_tag_vocabulary(tag_vocabulary: Any) -> tuple[str, ...] | None:
    if tag_vocabulary is None:
        return None
    if isinstance(tag_vocabulary, (str, bytes)) or not isinstance(tag_vocabulary, Iterable):
        raise ControlPlaneValidationError(
            "tag_vocabulary must be an iterable of non-empty strings or None"
        )
    tags: list[str] = []
    for item in tag_vocabulary:
        tags.append(_require_text("tag_vocabulary item", item))
    return tuple(sorted(set(tags)))


def _dedupe_refs(refs: Iterable[EvidenceRef]) -> tuple[EvidenceRef, ...]:
    seen: set[tuple[Any, ...]] = set()
    ordered: list[EvidenceRef] = []
    for ref in refs:
        key = (ref.kind, ref.key, ref.sequence)
        if key in seen:
            continue
        seen.add(key)
        ordered.append(ref)
    return tuple(ordered)


def _assert_budget_units_match(
    profile: EndpointResourceProfile, contract: SubtaskContract
) -> None:
    """Fail closed unless profile cost units exactly match subtask budget units."""
    if contract.budget_limit_minor_units is None:
        return
    if (
        profile.currency != contract.budget_currency
        or profile.currency_minor_unit != contract.budget_currency_minor_unit
    ):
        raise ControlPlaneValidationError(
            f"profile {profile.profile_id!r} cost unit "
            f"{profile.currency!r}/{profile.currency_minor_unit} does not match subtask "
            f"{contract.subtask_id!r} budget unit "
            f"{contract.budget_currency!r}/{contract.budget_currency_minor_unit}; "
            "refusing reservation across mismatched minor units"
        )


def _failure_detail(decision: Any, record: Any) -> str:
    codes: tuple[str, ...] = ()
    try:
        payload = json.loads(decision.reason)
        if isinstance(payload, Mapping):
            raw_codes = payload.get("decision_codes", ())
            if isinstance(raw_codes, (list, tuple)):
                codes = tuple(str(code) for code in raw_codes)
    except (TypeError, ValueError):
        codes = ()
    suffix = f" codes={list(codes)!r}" if codes else ""
    return f"{decision.subtask_id}:{decision.decision}{suffix}"


class ControlPlane:
    """Minimal P1 control-plane loop over P1 governance/scheduler/evidence modules."""

    def __init__(
        self,
        *,
        registry: HarnessRegistry,
        profiles: Iterable[EndpointResourceProfile | Mapping[str, Any]],
        harnesses: Mapping[str, Harness] | None = None,
        policy: ControlPlanePolicy | Mapping[str, Any] | None = None,
        budget_ledger: BudgetLedger | None = None,
        leases: ResourceLease | None = None,
        approvals: ApprovalGate | None = None,
        idempotency: IdempotencyStore | None = None,
        evidence: EvidenceSink | None = None,
        tracer: Tracer | None = None,
        evaluator: AcceptanceEvaluator | None = None,
        clock: Callable[[], float] | None = None,
        scrubber: SecretScrubber | None = None,
    ) -> None:
        if not isinstance(registry, HarnessRegistry):
            raise ControlPlaneValidationError("registry must be a HarnessRegistry")
        profile_list: list[EndpointResourceProfile] = []
        for item in profiles:
            if isinstance(item, EndpointResourceProfile):
                profile_list.append(item)
            elif isinstance(item, Mapping):
                profile_list.append(EndpointResourceProfile.from_dict(item))
            else:
                raise ControlPlaneValidationError(
                    "profiles must be EndpointResourceProfile instances or mappings"
                )
        index: dict[str, EndpointResourceProfile] = {}
        for profile in profile_list:
            if profile.profile_id in index:
                raise ControlPlaneValidationError(
                    f"duplicate profile_id {profile.profile_id!r}"
                )
            index[profile.profile_id] = profile
        self._profiles = tuple(profile_list)
        self._profile_index = index
        self.registry = registry
        if harnesses is None:
            self.harnesses: dict[str, Harness] = {}
        elif isinstance(harnesses, Mapping):
            self.harnesses = {}
            for harness_id, implementation in harnesses.items():
                _require_text("harnesses key", harness_id)
                self.harnesses[harness_id] = implementation
        else:
            raise ControlPlaneValidationError("harnesses must be a mapping or None")
        if policy is None:
            self.policy = ControlPlanePolicy()
        elif isinstance(policy, ControlPlanePolicy):
            self.policy = policy
        elif isinstance(policy, Mapping):
            self.policy = ControlPlanePolicy(**dict(policy))
        else:
            raise ControlPlaneValidationError(
                "policy must be a ControlPlanePolicy, mapping, or None"
            )
        if clock is None:
            self._clock: Callable[[], float] = time.time
        elif callable(clock):
            self._clock = clock
        else:
            raise ControlPlaneValidationError("clock must be callable or None")

        def _now_seconds() -> float:
            value = self._clock()
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ControlPlaneValidationError("clock must return a finite unix timestamp")
            number = float(value)
            if not math.isfinite(number) or number <= 0.0:
                raise ControlPlaneValidationError("clock must return a positive finite timestamp")
            return number

        self._now_seconds = _now_seconds
        if scrubber is not None and not isinstance(scrubber, SecretScrubber):
            raise ControlPlaneValidationError("scrubber must be a SecretScrubber or None")
        self._scrubber = scrubber if scrubber is not None else SecretScrubber()
        self.budget_ledger = (
            budget_ledger if budget_ledger is not None else BudgetLedger(clock=self._clock)
        )
        self.leases = leases if leases is not None else ResourceLease(clock=self._clock)
        self.approvals = approvals if approvals is not None else ApprovalGate(clock=self._clock)
        self.idempotency = (
            idempotency if idempotency is not None else IdempotencyStore(clock=self._clock)
        )
        self.evidence = (
            evidence if evidence is not None else EvidenceSink(scrubber=self._scrubber)
        )
        if tracer is None:
            ns_clock = lambda: int(round(self._now_seconds() * 1_000_000_000))
            tracer = Tracer(scrubber=self._scrubber, clock=ns_clock)
        self.tracer = tracer
        self.evaluator = evaluator if evaluator is not None else AcceptanceEvaluator()
        self._submissions: dict[str, ControlPlaneSubmission] = {}
        self._submission_fingerprints: dict[str, str] = {}
        self._approval_ids: dict[tuple[str, str, int], str] = {}
        self._approval_owner: dict[str, tuple[str, str, int]] = {}
        self._attempt_outcomes: dict[tuple[str, str, int], AttemptOutcome] = {}
        self._subtask_outcomes: dict[tuple[str, str], SubtaskOutcome] = {}
        self._results: dict[str, ControlPlaneResult] = {}
        self._execution_seq = 0

    # -- simple accessors --------------------------------------------------

    @property
    def profiles(self) -> tuple[EndpointResourceProfile, ...]:
        return self._profiles

    @property
    def clock(self) -> Callable[[], float]:
        return self._clock

    def now(self) -> float:
        return self._now_seconds()

    # -- submission --------------------------------------------------------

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
        """Validate/compile/schedule a DAG and append decision/plan evidence.

        No approval, budget reservation, lease, idempotency or harness dispatch
        side effect happens here. Raises ControlPlaneSchedulingError after
        recording evidence when any subtask is rejected/deferred by the
        baseline scheduler.
        """
        _require_text("task_id", task_id)
        if plan_id is None:
            plan_id = f"plan:{task_id}"
        _require_text("plan_id", plan_id)
        _require_int("plan_version", plan_version, minimum=1)
        resolved_scheduler_policy = (
            self.policy.scheduler_policy if scheduler_policy is None else scheduler_policy
        )
        if resolved_scheduler_policy not in SUPPORTED_POLICIES:
            raise ControlPlaneValidationError(
                f"unsupported scheduler_policy {resolved_scheduler_policy!r}; "
                f"supported: {list(SUPPORTED_POLICIES)!r}"
            )
        if isinstance(subtasks, (str, bytes, Mapping)) or subtasks is None:
            raise ControlPlaneValidationError(
                "subtasks must be an iterable of SubtaskContract"
            )
        try:
            raw_subtasks = list(subtasks)
        except TypeError as exc:
            raise ControlPlaneValidationError(
                "subtasks must be an iterable of SubtaskContract"
            ) from exc
        if not raw_subtasks:
            raise ControlPlaneValidationError("at least one subtask is required")
        contracts: list[SubtaskContract] = []
        for item in raw_subtasks:
            if isinstance(item, SubtaskContract):
                contract = item
            elif isinstance(item, Mapping):
                contract = SubtaskContract.from_dict(item)
            else:
                raise ControlPlaneValidationError(
                    "subtasks entries must be SubtaskContract or mapping"
                )
            if contract.task_id != task_id:
                raise ControlPlaneValidationError(
                    f"subtask {contract.subtask_id!r} task_id {contract.task_id!r} "
                    f"does not match submission task_id {task_id!r}"
                )
            contracts.append(contract)
        graph = compile_subtask_dag(contracts)
        subtask_ids = list(graph.topological_order)

        raw_options: Mapping[str, Any] = {} if options is None else options
        if not isinstance(raw_options, Mapping):
            raise ControlPlaneValidationError("options must be a mapping or None")
        unknown_options = sorted(str(key) for key in set(raw_options) - set(subtask_ids))
        if unknown_options:
            raise ControlPlaneValidationError(
                f"options reference unknown subtask_id(s): {unknown_options!r}"
            )
        option_map: dict[str, SubtaskOptions] = {}
        for subtask_id in subtask_ids:
            raw_option = raw_options.get(subtask_id)
            if raw_option is None:
                option_map[subtask_id] = SubtaskOptions()
            elif isinstance(raw_option, SubtaskOptions):
                option_map[subtask_id] = raw_option
            elif isinstance(raw_option, Mapping):
                option_map[subtask_id] = SubtaskOptions.from_mapping(raw_option)
            else:
                raise ControlPlaneValidationError(
                    f"options[{subtask_id!r}] must be SubtaskOptions or mapping"
                )

        criteria_map: dict[str, tuple[AcceptanceCriterion, ...]] = {}
        for contract in graph.subtasks:
            criteria_map[contract.subtask_id] = _parse_subtask_criteria(contract)

        states_normalized = _normalize_endpoint_states(endpoint_states)
        tags_normalized = _normalize_tag_vocabulary(tag_vocabulary)
        requirements_map = {
            subtask_id: option_map[subtask_id].requirements
            if option_map[subtask_id].requirements is not None
            else SchedulingRequirements()
            for subtask_id in subtask_ids
        }
        request_fingerprint = compute_fingerprint(
            {
                "schema_version": CONTROL_PLANE_SCHEMA_VERSION,
                "task_id": task_id,
                "plan_id": plan_id,
                "plan_version": plan_version,
                "graph_digest": graph.graph_digest,
                "options": {
                    subtask_id: option_map[subtask_id].to_dict()
                    for subtask_id in subtask_ids
                },
                "criteria": {
                    subtask_id: [criterion.to_dict() for criterion in criteria_map[subtask_id]]
                    for subtask_id in subtask_ids
                },
                "scheduler_policy": resolved_scheduler_policy,
                "policy": self.policy.to_dict(),
                "endpoint_states": states_normalized,
                "tag_vocabulary": list(tags_normalized) if tags_normalized is not None else None,
            }
        )
        existing = self._submissions.get(plan_id)
        if existing is not None:
            if self._submission_fingerprints.get(plan_id) != request_fingerprint:
                raise ControlPlaneConflictError(
                    f"plan_id {plan_id!r} was already submitted with different input"
                )
            return existing
        existing_fp = self._submission_fingerprints.get(plan_id)
        if existing_fp is not None and existing_fp != request_fingerprint:
            raise ControlPlaneConflictError(
                f"plan_id {plan_id!r} was already used with different input"
            )

        now = self._now_seconds()
        descriptors = self.registry.descriptors()
        submit_span = self.tracer.start_span(
            "control_plane.submit",
            seed=f"submit:{plan_id}",
            attributes={"task_id": task_id, "plan_id": plan_id},
        )
        refs: list[EvidenceRef] = []
        schedule: ScheduleResult
        with submit_span:
            schedule = schedule_baseline(
                graph.subtasks,
                self._profiles,
                descriptors,
                now,
                policy=resolved_scheduler_policy,
                plan_id=plan_id,
                plan_version=plan_version,
                requirements=requirements_map,
                endpoint_states=states_normalized,
                tag_vocabulary=tags_normalized,
            )
            for decision in schedule.decisions:
                result = self.evidence.append_schedule_decision(
                    decision,
                    trace=submit_span,
                    metadata={
                        "plan_id": plan_id,
                        "graph_digest": schedule.graph_digest,
                    },
                )
                refs.append(EvidenceRef.from_append(result))
            result = self.evidence.append_plan_evidence(
                schedule.evidence,
                trace=submit_span,
                metadata={"plan_id": plan_id, "graph_digest": schedule.graph_digest},
            )
            refs.append(EvidenceRef.from_append(result))
            unscheduled = [
                record
                for record in schedule.records
                if record.decision.decision != "scheduled"
            ]
            if unscheduled:
                details = "; ".join(
                    _failure_detail(record.decision, record) for record in unscheduled
                )
                raise ControlPlaneSchedulingError(
                    f"plan {plan_id!r} cannot be dispatched; unscheduled subtask(s): "
                    f"{details}",
                    plan_id=plan_id,
                    schedule=schedule,
                    evidence=tuple(refs),
                )
            # Validate budget unit consistency, then open the per-task budget
            # ledger(s) now that scheduling succeeded. No ledger is opened unless
            # every budgeted subtask's scheduled profile matches its budget unit.
            currency_groups: dict[str, list[SubtaskContract]] = {}
            for contract in graph.subtasks:
                if contract.budget_limit_minor_units is None:
                    continue
                dispatch = schedule.dispatch_for(contract.subtask_id)
                profile = self._profile_index[dispatch.profile_id]
                _assert_budget_units_match(profile, contract)
                currency_groups.setdefault(contract.budget_currency, []).append(contract)
            ledger_units: dict[str, int] = {}
            for currency in sorted(currency_groups):
                group = currency_groups[currency]
                minor_units = {contract.budget_currency_minor_unit for contract in group}
                if len(minor_units) != 1:
                    raise ControlPlaneValidationError(
                        f"conflicting currency_minor_unit values for {currency!r}: "
                        f"{sorted(minor_units)!r}"
                    )
                ledger_units[currency] = next(iter(minor_units))
            for currency in sorted(currency_groups):
                group = currency_groups[currency]
                limit = sum(contract.budget_limit_minor_units for contract in group)
                self.budget_ledger.open_ledger(
                    f"ledger:{task_id}:{currency}",
                    task_id,
                    currency,
                    ledger_units[currency],
                    limit,
                    now_unix_s=now,
                )
                refs.append(self._append_budget_ledger(task_id, currency, submit_span))
        submission = ControlPlaneSubmission(
            plan_id=plan_id,
            task_id=task_id,
            graph=graph,
            schedule=schedule,
            options=MappingProxyType(option_map),
            criteria=MappingProxyType(criteria_map),
            policy=self.policy,
            trace_context=submit_span.context,
            evidence=tuple(refs),
            created_at_unix_s=now,
            plan_version=plan_version,
        )
        self._submissions[plan_id] = submission
        self._submission_fingerprints[plan_id] = request_fingerprint
        return submission

    # -- approvals ---------------------------------------------------------

    def request_approval(
        self,
        submission: ControlPlaneSubmission | str,
        subtask_id: str,
        *,
        requested_by: str,
        expires_at_unix_s: float | None = None,
        attempt_no: int = 1,
        reason: str = "approval requested",
    ) -> ApprovalRequest:
        """Request a pre-dispatch approval bound to the exact attempt envelope."""
        sub = self._resolve_submission(submission)
        contract = sub.subtask(subtask_id)
        option = sub.option(subtask_id)
        if option.approval_class == APPROVAL_CLASS_NONE:
            raise ControlPlaneValidationError(
                f"subtask {subtask_id!r} has approval_class 'none' and does not require approval"
            )
        _require_text("requested_by", requested_by)
        _require_int("attempt_no", attempt_no, minimum=1)
        dispatch = self._dispatch_for_attempt(sub, contract, attempt_no)
        now = self._now_seconds()
        expires = (
            float(expires_at_unix_s)
            if expires_at_unix_s is not None
            else now + sub.policy.approval_ttl_s
        )
        request = self.approvals.request(
            dispatch.envelope.task_id,
            _envelope_payload(dispatch.envelope),
            sub.policy.approval_policy_version,
            requested_by,
            expires,
            reason=reason,
            now_unix_s=now,
        )
        self._approval_ids[(sub.plan_id, subtask_id, attempt_no)] = request.approval_id
        self._approval_owner[request.approval_id] = (sub.plan_id, subtask_id, attempt_no)
        self._append_approval_events_for_submission(
            sub,
            request,
            parent=sub.trace_context,
            seed=f"approval:{request.approval_id}:request",
            attributes={
                "subtask_id": subtask_id,
                "attempt": attempt_no,
                "approval_class": option.approval_class,
            },
        )
        return request

    def request_approvals(
        self,
        submission: ControlPlaneSubmission | str,
        *,
        requested_by: str,
        expires_at_unix_s: float | None = None,
    ) -> tuple[ApprovalRequest, ...]:
        """Request first-attempt approvals for every subtask whose class != none."""
        sub = self._resolve_submission(submission)
        requests: list[ApprovalRequest] = []
        for contract in sub.graph.subtasks:
            option = sub.option(contract.subtask_id)
            if option.approval_class == APPROVAL_CLASS_NONE:
                continue
            requests.append(
                self.request_approval(
                    sub,
                    contract.subtask_id,
                    requested_by=requested_by,
                    expires_at_unix_s=expires_at_unix_s,
                    attempt_no=1,
                )
            )
        return tuple(requests)

    def approve(
        self, approval_id: str, actor_id: str, *, reason: str = "approved"
    ) -> ApprovalRequest:
        request = self.approvals.approve(approval_id, actor_id, reason=reason)
        self._trace_approval_decision(approval_id, request, "approve")
        return request

    def reject(
        self, approval_id: str, actor_id: str, *, reason: str = "rejected"
    ) -> ApprovalRequest:
        request = self.approvals.reject(approval_id, actor_id, reason=reason)
        self._trace_approval_decision(approval_id, request, "reject")
        return request

    # -- run ---------------------------------------------------------------

    def run(self, submission: ControlPlaneSubmission | str) -> ControlPlaneResult:
        """Execute the submission's DAG in topological order.

        Idempotent: a completed submission returns the cached result object with
        no further harness start, budget reserve or evidence append. Fatal
        governance/contract failures (approval missing/rejected/pending, budget
        overrun, idempotency conflict/duplicate dispatch, protocol mismatch)
        raise after unwinding any resources acquired for the current attempt;
        per-attempt failure outcomes are reported in the result.
        """
        sub = self._resolve_submission(submission)
        existing = self._results.get(sub.plan_id)
        if existing is not None:
            return existing
        run_span = self.tracer.start_span(
            "control_plane.run",
            parent=sub.trace_context,
            seed=f"run:{sub.plan_id}",
            attributes={"task_id": sub.task_id, "plan_id": sub.plan_id},
        )
        with run_span:
            outcomes = tuple(
                self._run_subtask(sub, contract, run_span)
                for contract in sub.graph.subtasks
            )
            status = (
                RUN_ACCEPTED
                if outcomes and all(outcome.accepted for outcome in outcomes)
                else RUN_FAILED
            )
        refs: list[EvidenceRef] = list(sub.evidence)
        for outcome in outcomes:
            refs.extend(outcome.evidence)
        result = ControlPlaneResult(
            plan_id=sub.plan_id,
            task_id=sub.task_id,
            status=status,
            outcomes=outcomes,
            evidence=_dedupe_refs(refs),
            trace_id=run_span.context.trace_id,
            span_id=run_span.context.span_id,
        )
        self._results[sub.plan_id] = result
        return result

    # -- internals ---------------------------------------------------------

    def _resolve_submission(
        self, submission: ControlPlaneSubmission | str
    ) -> ControlPlaneSubmission:
        if isinstance(submission, str):
            sub = self._submissions.get(submission)
            if sub is None:
                raise UnknownPlanError(f"unknown plan_id {submission!r}")
            return sub
        if not isinstance(submission, ControlPlaneSubmission):
            raise ControlPlaneValidationError(
                "submission must be a ControlPlaneSubmission or plan_id"
            )
        registered = self._submissions.get(submission.plan_id)
        if registered is not submission:
            raise ControlPlaneValidationError(
                f"submission {submission.plan_id!r} was not created by this control plane"
            )
        return submission

    def _dispatch_for_attempt(
        self, submission: ControlPlaneSubmission, contract: SubtaskContract, attempt_no: int
    ) -> DispatchPlan:
        _require_int("attempt_no", attempt_no, minimum=1)
        base = submission.schedule.dispatch_for(contract.subtask_id)
        if attempt_no == base.attempt_no:
            return base
        return build_dispatch_plan(
            contract,
            harness_id=base.harness_id,
            profile_id=base.profile_id,
            endpoint_id=base.endpoint_id,
            plan_id=submission.plan_id,
            decision_id=base.decision_id,
            attempt_no=attempt_no,
            graph_digest=submission.schedule.graph_digest,
            depends_on_attempt_task_ids=base.depends_on_attempt_task_ids,
        )

    def _workspace_ref(
        self, submission: ControlPlaneSubmission, contract: SubtaskContract, option: SubtaskOptions
    ) -> str:
        if option.workspace_ref is not None:
            return option.workspace_ref
        return f"{submission.policy.workspace_prefix}:{submission.task_id}:{contract.subtask_id}"

    def _effective_deadline(
        self, submission: ControlPlaneSubmission, contract: SubtaskContract, now: float
    ) -> float | None:
        deadlines: list[float] = []
        if contract.deadline_unix_s is not None:
            deadlines.append(float(contract.deadline_unix_s))
        if submission.policy.attempt_timeout_s is not None:
            deadlines.append(now + submission.policy.attempt_timeout_s)
        return min(deadlines) if deadlines else None

    def _resolve_harness(self, harness_id: str) -> Harness:
        registration = self.registry.resolve_registration(harness_id)
        if harness_id in self.harnesses:
            implementation = self.harnesses[harness_id]
        else:
            implementation = self.registry.resolve(harness_id)
        if not isinstance(implementation, Harness):
            raise ControlPlaneProtocolError(
                f"resolved implementation for harness {harness_id!r} does not satisfy "
                "the harness_contract.Harness protocol"
            )
        try:
            actual = implementation.describe()
        except Exception as exc:
            raise ControlPlaneProtocolError(
                f"harness {harness_id!r} describe() failed: {type(exc).__name__}: {exc}"
            ) from exc
        if not isinstance(actual, HarnessDescriptor):
            raise ControlPlaneProtocolError(
                f"harness {harness_id!r} describe() must return a HarnessDescriptor"
            )
        if actual.scheduler_view != registration.descriptor.scheduler_view:
            raise ControlPlaneProtocolError(
                f"harness {harness_id!r} descriptor scheduler view does not match the "
                "registered HarnessDescriptor; registry/harness drift is fail-closed"
            )
        return implementation

    def _append_budget_ledger(
        self, task_id: str, currency: str, trace: TraceContext | Span
    ) -> EvidenceRef:
        record = self.budget_ledger.get_ledger(task_id, currency)
        # One snapshot per ledger operation; the manager's event count makes the
        # dedupe key stable across idempotent retries and unique across changes.
        key = (
            "budget_ledger",
            task_id,
            record.ledger_id,
            "event",
            len(self.budget_ledger.events),
        )
        result = self.evidence.append_budget_ledger(record, trace=trace, dedupe_key=key)
        return EvidenceRef.from_append(result)

    def _append_lease(self, lease: Any, trace: TraceContext | Span) -> EvidenceRef:
        result = self.evidence.append_lease(lease, trace=trace)
        return EvidenceRef.from_append(result)

    def _append_evaluation(
        self,
        attempt_task_id: str,
        run_id: str,
        verdict: str,
        *,
        details: Mapping[str, Any],
        trace: TraceContext | Span,
        criteria: Iterable[Any] | None = None,
    ) -> EvidenceRef:
        result = self.evidence.append_evaluation(
            attempt_task_id,
            run_id=run_id,
            evaluator_version=self.evaluator.evaluator_version,
            verdict=verdict,
            criteria=criteria,
            details=details,
            trace=trace,
        )
        return EvidenceRef.from_append(result)

    def _append_approval_events_for_submission(
        self,
        submission: ControlPlaneSubmission,
        request: ApprovalRequest,
        *,
        parent: TraceContext | Span,
        seed: str,
        attributes: Mapping[str, Any] | None = None,
    ) -> tuple[EvidenceRef, ...]:
        span = self.tracer.start_span(
            "control_plane.approval", parent=parent, seed=seed, attributes=attributes
        )
        refs: list[EvidenceRef] = []
        with span:
            for event in request.events:
                result = self.evidence.append_approval_event(event, trace=span)
                refs.append(EvidenceRef.from_append(result))
        return tuple(refs)

    def _trace_approval_decision(
        self, approval_id: str, request: ApprovalRequest, action: str
    ) -> None:
        owner = self._approval_owner.get(approval_id)
        if owner is None:
            return
        plan_id, subtask_id, attempt_no = owner
        sub = self._submissions.get(plan_id)
        if sub is None:
            return
        latest_seq = request.latest_event.seq if request.latest_event is not None else "none"
        self._append_approval_events_for_submission(
            sub,
            request,
            parent=sub.trace_context,
            seed=f"approval:{approval_id}:{action}:{latest_seq}",
            attributes={
                "subtask_id": subtask_id,
                "attempt": attempt_no,
                "action": action,
            },
        )

    def _authorize_dispatch(
        self,
        submission: ControlPlaneSubmission,
        contract: SubtaskContract,
        option: SubtaskOptions,
        dispatch: DispatchPlan,
        attempt_no: int,
        span: Span,
        refs: list[EvidenceRef],
    ) -> ApprovalRequest | None:
        if option.approval_class == APPROVAL_CLASS_NONE:
            return None
        policy_version = submission.policy.approval_policy_version
        envelope = dispatch.envelope
        tracked_id = self._approval_ids.get(
            (submission.plan_id, contract.subtask_id, attempt_no)
        )
        try:
            request = self.approvals.authorize(
                envelope.task_id,
                _envelope_payload(envelope),
                policy_version,
                approval_id=tracked_id,
                now_unix_s=self._now_seconds(),
            )
        except ApprovalError:
            if tracked_id is not None:
                try:
                    req = self.approvals.get_request(
                        tracked_id, now_unix_s=self._now_seconds()
                    )
                except ApprovalError:
                    req = None
                if req is not None:
                    refs.extend(
                        self._append_approval_events_for_submission(
                            submission,
                            req,
                            parent=span,
                            seed=f"approval:{req.approval_id}",
                            attributes={
                                "subtask_id": contract.subtask_id,
                                "attempt": attempt_no,
                                "approval_class": option.approval_class,
                            },
                        )
                    )
            raise
        refs.extend(
            self._append_approval_events_for_submission(
                submission,
                request,
                parent=span,
                seed=f"approval:{request.approval_id}",
                attributes={
                    "subtask_id": contract.subtask_id,
                    "attempt": attempt_no,
                    "approval_class": option.approval_class,
                },
            )
        )
        return request

    def _ingest_events(
        self,
        harness: Harness,
        run_id: str,
        *,
        dispatch: DispatchPlan,
        attempt_no: int,
        lease: Any,
        trace: Span,
        refs: list[EvidenceRef],
    ) -> None:
        cursor = self.evidence.cursor(run_id)
        raw = list(harness.events(run_id))
        fresh: list[Any] = []
        for event in raw:
            seq = event.get("seq") if isinstance(event, Mapping) else getattr(event, "seq", None)
            if isinstance(seq, int) and not isinstance(seq, bool) and seq <= cursor.last_seq:
                # Cursor-based ingest: already-recorded sequence numbers are not
                # re-submitted; malformed/missing seq values fall through to the
                # sink's validation so gaps/regressions still fail closed.
                continue
            fresh.append(event)
        if not fresh:
            return
        results = self.evidence.ingest_events(
            fresh,
            trace=trace,
            task_id=dispatch.attempt_task_id,
            harness_id=dispatch.harness_id,
            idempotency_key=dispatch.idempotency_key,
            lease_id=lease.lease_id,
            fencing_token=lease.fencing_token,
            attempt=attempt_no,
        )
        for result in results:
            refs.append(EvidenceRef.from_append(result))

    @staticmethod
    def _extract_actual_cost(result: HarnessResult) -> int | None:
        if "cost_minor_units" not in result.output:
            return None
        value = result.output["cost_minor_units"]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return None
        return value

    def _settle_budget(
        self,
        contract: SubtaskContract,
        reservation_id: str | None,
        actual_minor_units: int | None,
        attempt_task_id: str,
        trace: Span,
        refs: list[EvidenceRef],
    ) -> tuple[str, int, bool]:
        if reservation_id is None:
            return ("none", 0, False)
        currency = contract.budget_currency
        settlement_key = f"{reservation_id}:settle"
        overrun = False
        if actual_minor_units is None:
            receipt = self.budget_ledger.settle_fallback(
                reservation_id, settlement_key=settlement_key, now_unix_s=self._now_seconds()
            )
        else:
            try:
                receipt = self.budget_ledger.commit(
                    reservation_id,
                    actual_minor_units,
                    settlement_key=settlement_key,
                    now_unix_s=self._now_seconds(),
                )
            except OverBudgetError:
                receipt = self.budget_ledger.settle_fallback(
                    reservation_id,
                    settlement_key=settlement_key,
                    now_unix_s=self._now_seconds(),
                )
                overrun = True
        refs.append(self._append_budget_ledger(contract.task_id, currency, trace))
        return (receipt.kind, receipt.amount_minor_units, overrun)

    def _terminate_lease(
        self,
        lease_id: str,
        fencing_token: int,
        *,
        reason: str,
        cancel: bool,
    ) -> str:
        try:
            if cancel:
                receipt = self.leases.cancel(
                    lease_id,
                    fencing_token,
                    reason=reason,
                    now_unix_s=self._now_seconds(),
                )
            else:
                receipt = self.leases.release(
                    lease_id,
                    fencing_token,
                    reason=reason,
                    now_unix_s=self._now_seconds(),
                )
            return receipt.outcome
        except StaleFencingTokenError:
            return "fenced"
        except LeaseExpiredError:
            return "expired"
        except LeaseTerminatedError:
            return "terminated"
        except LeaseError:
            return "lease_error"

    def _abort_after_dispatch(
        self,
        contract: SubtaskContract,
        dispatch: DispatchPlan,
        attempt_no: int,
        lease: Any,
        reservation_id: str | None,
        span: Span,
        refs: list[EvidenceRef],
        *,
        harness: Harness | None,
        run_id: str | None,
        status: str,
        detail: str,
        error: str | None = None,
        cancel: bool = True,
        evaluation_details: Mapping[str, Any] | None = None,
    ) -> tuple[str, int, str]:
        """Fail-closed cleanup after dispatch: cancel, fallback-settle, fence lease, evaluate."""
        attempt_task_id = dispatch.attempt_task_id
        if cancel and harness is not None and run_id is not None:
            try:
                harness.cancel(run_id)
            except Exception:
                pass
        kind, amount, _ = self._settle_budget(
            contract, reservation_id, None, attempt_task_id, span, refs
        )
        lease_state = self._terminate_lease(
            lease.lease_id, lease.fencing_token, reason=status, cancel=True
        )
        eval_run_id = run_id if run_id is not None else f"unstarted:{attempt_task_id}"
        details: dict[str, Any] = {"status": status, "detail": detail}
        if error is not None:
            details["error"] = error
        if evaluation_details:
            details.update(evaluation_details)
        refs.append(
            self._append_evaluation(
                attempt_task_id, eval_run_id, status, details=details, trace=span
            )
        )
        return kind, amount, lease_state

    def _execute_attempt(
        self,
        submission: ControlPlaneSubmission,
        contract: SubtaskContract,
        option: SubtaskOptions,
        dispatch: DispatchPlan,
        attempt_no: int,
        span: Span,
    ) -> AttemptOutcome:
        refs: list[EvidenceRef] = []
        subtask_id = contract.subtask_id
        attempt_task_id = dispatch.attempt_task_id
        idem_key = dispatch.idempotency_key
        self._execution_seq += 1
        execution_seq = self._execution_seq

        def outcome(
            status: str,
            *,
            verdict: str | None = None,
            run_id: str | None = None,
            lease_id: str | None = None,
            fencing_token: int | None = None,
            reservation_id: str | None = None,
            settlement_kind: str | None = None,
            settlement_amount: int | None = None,
            error: str | None = None,
            detail: str = "",
        ) -> AttemptOutcome:
            return AttemptOutcome(
                subtask_id=subtask_id,
                attempt_no=attempt_no,
                task_id=attempt_task_id,
                idempotency_key=idem_key,
                status=status,
                verdict=verdict if verdict is not None else status,
                harness_id=dispatch.harness_id,
                profile_id=dispatch.profile_id,
                endpoint_id=dispatch.endpoint_id,
                run_id=run_id,
                lease_id=lease_id,
                fencing_token=fencing_token,
                budget_reservation_id=reservation_id,
                settlement_kind=settlement_kind,
                settlement_amount_minor_units=settlement_amount,
                error=error,
                detail=detail,
                evidence=tuple(refs),
                trace_id=span.context.trace_id,
                span_id=span.context.span_id,
            )

        now = self._now_seconds()
        deadline = self._effective_deadline(submission, contract, now)
        if deadline is not None and now >= deadline:
            refs.append(
                self._append_evaluation(
                    attempt_task_id,
                    f"unstarted:{attempt_task_id}",
                    OUTCOME_DEADLINE_EXCEEDED,
                    details={
                        "status": OUTCOME_DEADLINE_EXCEEDED,
                        "deadline_unix_s": deadline,
                        "reason": "deadline exceeded before dispatch",
                    },
                    trace=span,
                )
            )
            return outcome(
                OUTCOME_DEADLINE_EXCEEDED,
                detail="deadline exceeded before dispatch",
            )

        harness = self._resolve_harness(dispatch.harness_id)
        self._authorize_dispatch(
            submission, contract, option, dispatch, attempt_no, span, refs
        )

        record = self.idempotency.register(
            attempt_task_id,
            idem_key,
            _envelope_payload(dispatch.envelope),
            now_unix_s=self._now_seconds(),
        )
        if record.state == "dispatched":
            raise DuplicateDispatchError(
                f"duplicate dispatch rejected for attempt task {attempt_task_id!r} "
                f"key {idem_key!r}; side effect already dispatched"
            )

        reservation_id: str | None = None
        reservation_currency: str | None = None
        if contract.budget_limit_minor_units is not None:
            profile = self._profile_index[dispatch.profile_id]
            _assert_budget_units_match(profile, contract)
            amount = profile.cost_per_run_minor_units
            if amount > 0:
                reservation_currency = contract.budget_currency
                reservation_id = f"reserve:{attempt_task_id}:c{execution_seq}"
                self.budget_ledger.reserve(
                    reservation_id,
                    contract.task_id,
                    reservation_currency,
                    amount,
                    now_unix_s=self._now_seconds(),
                )
                refs.append(
                    self._append_budget_ledger(
                        contract.task_id, reservation_currency, span
                    )
                )

        workspace_ref = self._workspace_ref(submission, contract, option)
        try:
            lease = self.leases.acquire(
                workspace_ref,
                f"control-plane:{attempt_task_id}",
                contract.task_id,
                submission.policy.lease_ttl_s,
                now_unix_s=self._now_seconds(),
            )
        except ResourceClaimConflictError:
            if reservation_id is not None and reservation_currency is not None:
                self.budget_ledger.release(
                    reservation_id,
                    reason="lease_conflict",
                    now_unix_s=self._now_seconds(),
                )
                refs.append(
                    self._append_budget_ledger(
                        contract.task_id, reservation_currency, span
                    )
                )
            raise
        lease_id = lease.lease_id
        fencing_token = lease.fencing_token
        refs.append(self._append_lease(lease, span))
        dispatched = False
        lease_done = False
        budget_done = False
        try:
            if deadline is not None and self._now_seconds() >= deadline:
                settlement_kind = "none"
                settlement_amount = 0
                if reservation_id is not None and reservation_currency is not None:
                    self.budget_ledger.release(
                        reservation_id,
                        reason="deadline_before_dispatch",
                        now_unix_s=self._now_seconds(),
                    )
                    refs.append(
                        self._append_budget_ledger(
                            contract.task_id, reservation_currency, span
                        )
                    )
                    budget_done = True
                    settlement_kind = "released"
                self._terminate_lease(
                    lease_id,
                    fencing_token,
                    reason="deadline_before_dispatch",
                    cancel=True,
                )
                lease_done = True
                refs.append(
                    self._append_evaluation(
                        attempt_task_id,
                        f"unstarted:{attempt_task_id}",
                        OUTCOME_DEADLINE_EXCEEDED,
                        details={
                            "status": OUTCOME_DEADLINE_EXCEEDED,
                            "deadline_unix_s": deadline,
                            "reason": "deadline exceeded before dispatch",
                        },
                        trace=span,
                    )
                )
                return outcome(
                    OUTCOME_DEADLINE_EXCEEDED,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=settlement_kind,
                    settlement_amount=settlement_amount,
                    detail="deadline exceeded before dispatch",
                )

            self.idempotency.dispatch(
                attempt_task_id, idem_key, now_unix_s=self._now_seconds()
            )
            dispatched = True

            try:
                run_id = harness.start(dispatch.envelope)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=None,
                    run_id=None,
                    status=OUTCOME_HARNESS_ERROR,
                    detail="harness start raised",
                    error=error,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_HARNESS_ERROR,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=error,
                    detail="harness start raised",
                )
            if not isinstance(run_id, str) or not run_id.strip():
                error = f"harness start returned invalid run_id {run_id!r}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=None,
                    run_id=None,
                    status=OUTCOME_HARNESS_ERROR,
                    detail="harness start returned invalid run_id",
                    error=error,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_HARNESS_ERROR,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=error,
                    detail="harness start returned invalid run_id",
                )

            try:
                self._ingest_events(
                    harness,
                    run_id,
                    dispatch=dispatch,
                    attempt_no=attempt_no,
                    lease=lease,
                    trace=span,
                    refs=refs,
                )
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_HARNESS_ERROR,
                    detail="run event ingestion failed",
                    error=error,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_HARNESS_ERROR,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=error,
                    detail="run event ingestion failed",
                )

            if deadline is not None and self._now_seconds() >= deadline:
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_DEADLINE_EXCEEDED,
                    detail="deadline exceeded while run in flight; harness cancelled",
                    evaluation_details={"deadline_unix_s": deadline},
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_DEADLINE_EXCEEDED,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    detail="deadline exceeded while run in flight; harness cancelled",
                )

            try:
                self.leases.validate(
                    lease_id, fencing_token, now_unix_s=self._now_seconds()
                )
            except (StaleFencingTokenError, LeaseExpiredError, LeaseTerminatedError) as exc:
                reason = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_FENCED_STALE,
                    detail="lease fenced before result; stale completion rejected",
                    error=reason,
                    evaluation_details={"reason": reason},
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_FENCED_STALE,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=reason,
                    detail="lease fenced before result; stale completion rejected",
                )

            try:
                result = harness.result(run_id)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_HARNESS_ERROR,
                    detail="harness result raised",
                    error=error,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_HARNESS_ERROR,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=error,
                    detail="harness result raised",
                )

            try:
                self._ingest_events(
                    harness,
                    run_id,
                    dispatch=dispatch,
                    attempt_no=attempt_no,
                    lease=lease,
                    trace=span,
                    refs=refs,
                )
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_HARNESS_ERROR,
                    detail="run event ingestion failed after result",
                    error=error,
                    cancel=False,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_HARNESS_ERROR,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=error,
                    detail="run event ingestion failed after result",
                )

            if (
                not isinstance(result, HarnessResult)
                or result.task_id != attempt_task_id
                or result.run_id != run_id
            ):
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_FENCED_STALE,
                    detail="result does not match the dispatched attempt/run; rejected",
                    evaluation_details={
                        "reason": "result identity mismatch",
                    },
                    cancel=False,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_FENCED_STALE,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    detail="result does not match the dispatched attempt/run; rejected",
                )

            if deadline is not None and self._now_seconds() >= deadline:
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_DEADLINE_EXCEEDED,
                    detail="deadline exceeded before result acceptance; result fenced",
                    evaluation_details={"deadline_unix_s": deadline},
                    cancel=False,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_DEADLINE_EXCEEDED,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    detail="deadline exceeded before result acceptance; result fenced",
                )

            try:
                self.leases.validate(
                    lease_id, fencing_token, now_unix_s=self._now_seconds()
                )
            except (StaleFencingTokenError, LeaseExpiredError, LeaseTerminatedError) as exc:
                reason = f"{type(exc).__name__}: {exc}"
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=harness,
                    run_id=run_id,
                    status=OUTCOME_FENCED_STALE,
                    detail="lease fenced before result acceptance; stale result rejected",
                    error=reason,
                    evaluation_details={"reason": reason},
                    cancel=False,
                )
                lease_done = True
                budget_done = True
                return outcome(
                    OUTCOME_FENCED_STALE,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    error=reason,
                    detail="lease fenced before result acceptance; stale result rejected",
                )

            criteria = submission.criteria[subtask_id]
            verdict = self.evaluator.evaluate(result, criteria)

            lease_state = self._terminate_lease(
                lease_id, fencing_token, reason="completed", cancel=False
            )
            lease_done = True
            if lease_state != "released":
                kind, amount, _ = self._abort_after_dispatch(
                    contract,
                    dispatch,
                    attempt_no,
                    lease,
                    reservation_id,
                    span,
                    refs,
                    harness=None,
                    run_id=run_id,
                    status=OUTCOME_FENCED_STALE,
                    detail=f"lease lost before completion (release outcome {lease_state})",
                    evaluation_details={"lease_release_outcome": lease_state},
                    cancel=False,
                )
                budget_done = True
                return outcome(
                    OUTCOME_FENCED_STALE,
                    run_id=run_id,
                    lease_id=lease_id,
                    fencing_token=fencing_token,
                    reservation_id=reservation_id,
                    settlement_kind=kind,
                    settlement_amount=amount,
                    detail=f"lease lost before completion (release outcome {lease_state})",
                )

            actual_cost = self._extract_actual_cost(result)
            kind, amount, overrun = self._settle_budget(
                contract, reservation_id, actual_cost, attempt_task_id, span, refs
            )
            budget_done = True
            result_ref = self.evidence.append_harness_result(
                result,
                trace=span,
                harness_id=dispatch.harness_id,
                idempotency_key=idem_key,
                lease_id=lease_id,
                fencing_token=fencing_token,
                attempt=attempt_no,
            )
            refs.append(EvidenceRef.from_append(result_ref))
            status = OUTCOME_BUDGET_OVERRUN if overrun else verdict.verdict
            details = {
                "harness_status": verdict.harness_status,
                "accepted": verdict.accepted,
                "failed_criteria": list(verdict.failed_criteria),
                "missing_artifacts": list(verdict.missing_artifacts),
                "result_digest": verdict.result_digest,
                "criteria_digest": verdict.criteria_digest,
                "evidence_id": verdict.evidence_id,
                "settlement_kind": kind,
                "settlement_amount_minor_units": amount,
                "budget_overrun": overrun,
            }
            refs.append(
                self._append_evaluation(
                    attempt_task_id,
                    run_id,
                    status,
                    criteria=[item.to_dict() for item in verdict.criteria],
                    details=details,
                    trace=span,
                )
            )
            return outcome(
                status,
                verdict=verdict.verdict,
                run_id=run_id,
                lease_id=lease_id,
                fencing_token=fencing_token,
                reservation_id=reservation_id,
                settlement_kind=kind,
                settlement_amount=amount,
                detail=(
                    f"verdict={verdict.verdict} accepted={verdict.accepted} "
                    f"failed_criteria={list(verdict.failed_criteria)!r}"
                ),
            )
        except BaseException:
            if not lease_done:
                self._terminate_lease(
                    lease_id, fencing_token, reason="aborted", cancel=True
                )
            if reservation_id is not None and not budget_done:
                try:
                    if dispatched:
                        self._settle_budget(
                            contract, reservation_id, None, attempt_task_id, span, refs
                        )
                    else:
                        self.budget_ledger.release(
                            reservation_id,
                            reason="aborted_before_dispatch",
                            now_unix_s=self._now_seconds(),
                        )
                        if reservation_currency is not None:
                            refs.append(
                                self._append_budget_ledger(
                                    contract.task_id, reservation_currency, span
                                )
                            )
                except Exception:
                    pass
            raise

    def _run_subtask(
        self,
        submission: ControlPlaneSubmission,
        contract: SubtaskContract,
        run_span: Span,
    ) -> SubtaskOutcome:
        subtask_id = contract.subtask_id
        final_key = (submission.plan_id, subtask_id)
        cached = self._subtask_outcomes.get(final_key)
        if cached is not None:
            return cached
        option = submission.options[subtask_id]
        base = submission.schedule.dispatch_for(subtask_id)

        failed_dependencies: list[tuple[str, str]] = []
        for dependency in submission.graph.dependencies[subtask_id]:
            dep_outcome = self._subtask_outcomes.get((submission.plan_id, dependency))
            if dep_outcome is None or not dep_outcome.accepted:
                failed_dependencies.append(
                    (dependency, dep_outcome.status if dep_outcome is not None else "missing")
                )
        if failed_dependencies:
            rendered = ", ".join(
                f"{dep}={status}" for dep, status in failed_dependencies
            )
            outcome = SubtaskOutcome(
                subtask_id=subtask_id,
                status=OUTCOME_DEPENDENCY_FAILED,
                harness_id=base.harness_id,
                profile_id=base.profile_id,
                endpoint_id=base.endpoint_id,
                detail=f"dependency not accepted: {rendered}",
            )
            self._subtask_outcomes[final_key] = outcome
            return outcome

        retry_policy = (
            option.retry_policy
            if option.retry_policy is not None
            else submission.policy.default_retry_policy
        )
        attempts: list[AttemptOutcome] = []
        attempt_no = 1
        while True:
            attempt_key = (submission.plan_id, subtask_id, attempt_no)
            attempt = self._attempt_outcomes.get(attempt_key)
            if attempt is None:
                dispatch = self._dispatch_for_attempt(submission, contract, attempt_no)
                attempt_span = self.tracer.start_span(
                    "control_plane.attempt",
                    parent=run_span,
                    seed=f"attempt:{submission.plan_id}:{subtask_id}:a{attempt_no}",
                    attributes={
                        "task_id": submission.task_id,
                        "subtask_id": subtask_id,
                        "attempt": attempt_no,
                        "harness_id": dispatch.harness_id,
                    },
                )
                with attempt_span:
                    attempt = self._execute_attempt(
                        submission, contract, option, dispatch, attempt_no, attempt_span
                    )
                self._attempt_outcomes[attempt_key] = attempt
            attempts.append(attempt)
            if attempt.accepted:
                break
            if (
                attempt_no < retry_policy.max_attempts
                and attempt.status in retry_policy.retryable_classes
            ):
                attempt_no += 1
                continue
            break
        last = attempts[-1]
        evidence = tuple(ref for attempt in attempts for ref in attempt.evidence)
        outcome = SubtaskOutcome(
            subtask_id=subtask_id,
            status=last.status,
            harness_id=base.harness_id,
            profile_id=base.profile_id,
            endpoint_id=base.endpoint_id,
            attempts=tuple(attempts),
            error=last.error,
            detail=last.detail,
            evidence=evidence,
        )
        self._subtask_outcomes[final_key] = outcome
        return outcome


__all__ = [
    "APPROVAL_CLASS_NONE",
    "ATTEMPT_OUTCOMES",
    "AttemptOutcome",
    "CONTROL_PLANE_SCHEMA_VERSION",
    "ControlPlane",
    "ControlPlaneConflictError",
    "ControlPlaneError",
    "ControlPlanePolicy",
    "ControlPlaneProtocolError",
    "ControlPlaneResult",
    "ControlPlaneSchedulingError",
    "ControlPlaneSubmission",
    "ControlPlaneValidationError",
    "DEFAULT_APPROVAL_POLICY_VERSION",
    "EvidenceRef",
    "OUTCOME_ACCEPTANCE_FAILED",
    "OUTCOME_ACCEPTED",
    "OUTCOME_BUDGET_OVERRUN",
    "OUTCOME_CANCELLED",
    "OUTCOME_DEADLINE_EXCEEDED",
    "OUTCOME_DEPENDENCY_FAILED",
    "OUTCOME_FENCED_STALE",
    "OUTCOME_HARNESS_ERROR",
    "OUTCOME_HARNESS_FAILED",
    "RETRYABLE_OUTCOMES",
    "RUN_ACCEPTED",
    "RUN_FAILED",
    "RetryPolicy",
    "SUBTASK_OUTCOMES",
    "SubtaskOptions",
    "SubtaskOutcome",
    "UnknownPlanError",
]
