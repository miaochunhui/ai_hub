"""AIHub control-plane P1 ExecutionEngine SPI + offline in-memory reference engine.

This module defines the provider-neutral durable execution engine interface used by
the control plane and a deterministic in-memory reference implementation for unit
tests. It is stdlib-only and imports no provider/harness SDKs. The durable Temporal
adapter lives in ``temporal_engine.py`` and imports only the chosen engine SDK
(``temporalio``) lazily/conditionally.

Identity model: one *submission* is keyed by ``(workflow_id, attempt_id)`` and also
carries a deterministic ``idempotency_key``. A retry mints a NEW attempt id (and a
new deterministic idempotency key) so a side effect can never be replayed under the
old key. ``submission_fingerprint`` is the canonical fingerprint of the full
WorkflowSpec; duplicate submissions with the same key+fingerprint are idempotent,
same key with a different fingerprint is a hard conflict (fail closed).
"""
from __future__ import annotations

import abc
import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .schemas import SchemaValidationError, _json_clone, canonical_json, compute_fingerprint

EXECUTION_ENGINE_SPI_VERSION = "aihub.execution_engine.v1"

EXECUTION_STATUSES = (
    "pending",
    "waiting_approval",
    "running",
    "completed",
    "failed",
    "canceled",
    "timed_out",
)
TERMINAL_STATUSES = ("completed", "failed", "canceled", "timed_out")
APPROVAL_DECISIONS = ("approved", "rejected")
TIMER_STATES = ("pending", "fired", "canceled", "failed")

FINGERPRINT_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
RETRY_SUFFIX_RE = re.compile(r"^(?P<root>.+)\.r(?P<index>[1-9][0-9]*)$")


class EngineError(Exception):
    """Base class for every execution-engine error."""


class EngineValidationError(EngineError, ValueError):
    """Raised when a spec/decision/timer argument is invalid."""


class EngineConflictError(EngineError):
    """Raised when an idempotency key or approval key is reused with different meaning."""


class EngineNotFoundError(EngineError):
    """Raised when an execution/timer is unknown to the engine."""


class EngineTimeoutError(EngineError):
    """Raised when an await/timer wait exceeds its timeout without becoming terminal."""


class EngineStateError(EngineError):
    """Raised when an operation is invalid for the current execution state."""


class EngineUnavailableError(EngineError):
    """Raised when the durable engine SDK/server cannot be reached."""


def _require_text(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EngineValidationError(f"{name} must be a non-empty string")
    return value


def _require_number(name: str, value: object, *, exclusive_minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EngineValidationError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise EngineValidationError(f"{name} must be finite")
    if number <= exclusive_minimum:
        raise EngineValidationError(f"{name} must be > {exclusive_minimum}")
    return number


def _require_timestamp(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EngineValidationError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise EngineValidationError(f"{name} must be finite")
    if number < 0.0:
        raise EngineValidationError(f"{name} must be >= 0")
    return number


def _require_bool(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise EngineValidationError(f"{name} must be a bool")
    return value


def _json_object(name: str, value: object) -> dict[str, Any]:
    try:
        cloned = _json_clone(name, value)
    except SchemaValidationError as exc:
        raise EngineValidationError(str(exc)) from exc
    if not isinstance(cloned, dict):
        raise EngineValidationError(f"{name} must be a mapping/JSON object")
    return cloned


def _require_fingerprint(name: str, value: object) -> str:
    if not isinstance(value, str) or FINGERPRINT_RE.fullmatch(value) is None:
        raise EngineValidationError(f"{name} must be a sha256:<64 lowercase hex> fingerprint")
    return value


def compute_approval_digest(workflow_id: str, attempt_id: str, input_obj: Mapping[str, Any]) -> str:
    """Canonical action fingerprint an ApprovalDecision must bind to for this attempt."""
    _require_text("workflow_id", workflow_id)
    _require_text("attempt_id", attempt_id)
    payload = {
        "kind": "aihub.approval_action.v1",
        "workflow_id": workflow_id,
        "attempt_id": attempt_id,
        "input": _json_object("input", input_obj),
    }
    return compute_fingerprint(payload)


@dataclass(frozen=True)
class RetryPolicy:
    """Activity/task retry policy carried inside one workflow attempt."""

    max_attempts: int = 1
    initial_interval_s: float = 1.0
    backoff_coefficient: float = 1.0
    max_interval_s: float = 60.0
    non_retryable_error_types: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.max_attempts, bool) or not isinstance(self.max_attempts, int):
            raise EngineValidationError("max_attempts must be an integer")
        if self.max_attempts < 1:
            raise EngineValidationError("max_attempts must be >= 1")
        object.__setattr__(
            self, "initial_interval_s", _require_number("initial_interval_s", self.initial_interval_s)
        )
        object.__setattr__(
            self,
            "backoff_coefficient",
            _require_number("backoff_coefficient", self.backoff_coefficient, exclusive_minimum=0.0),
        )
        if self.backoff_coefficient < 1.0:
            raise EngineValidationError("backoff_coefficient must be >= 1.0")
        object.__setattr__(
            self, "max_interval_s", _require_number("max_interval_s", self.max_interval_s)
        )
        if self.max_interval_s < self.initial_interval_s:
            raise EngineValidationError("max_interval_s must be >= initial_interval_s")
        if isinstance(self.non_retryable_error_types, (str, bytes)) or not isinstance(
            self.non_retryable_error_types, (list, tuple)
        ):
            raise EngineValidationError("non_retryable_error_types must be a list or tuple of strings")
        types = tuple(self.non_retryable_error_types)
        for item in types:
            _require_text("non_retryable_error_types", item)
        if len(set(types)) != len(types):
            raise EngineValidationError("non_retryable_error_types must not contain duplicates")
        object.__setattr__(self, "non_retryable_error_types", types)

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_attempts": self.max_attempts,
            "initial_interval_s": self.initial_interval_s,
            "backoff_coefficient": self.backoff_coefficient,
            "max_interval_s": self.max_interval_s,
            "non_retryable_error_types": list(self.non_retryable_error_types),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RetryPolicy":
        if not isinstance(data, Mapping):
            raise EngineValidationError("RetryPolicy requires a mapping")
        unknown = set(data) - {
            "max_attempts",
            "initial_interval_s",
            "backoff_coefficient",
            "max_interval_s",
            "non_retryable_error_types",
        }
        if unknown:
            raise EngineValidationError(f"RetryPolicy has unknown field(s): {sorted(unknown)}")
        return cls(
            max_attempts=data.get("max_attempts", 1),
            initial_interval_s=data.get("initial_interval_s", 1.0),
            backoff_coefficient=data.get("backoff_coefficient", 1.0),
            max_interval_s=data.get("max_interval_s", 60.0),
            non_retryable_error_types=tuple(data.get("non_retryable_error_types", ())),
        )


@dataclass(frozen=True)
class WorkflowSpec:
    """One idempotent workflow submission (logical workflow + attempt)."""

    SCHEMA_VERSION = EXECUTION_ENGINE_SPI_VERSION

    workflow_id: str
    attempt_id: str
    input: Mapping[str, Any]
    idempotency_key: str
    workflow_type: str = "aihub.execution.v1"
    task_queue: str = "aihub-control-plane"
    timer_seconds: float | None = None
    approval_required: bool = False
    approval_key: str | None = None
    approval_digest: str | None = None
    deadline_seconds: float | None = None
    retry_policy: RetryPolicy | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    schema_version: str = EXECUTION_ENGINE_SPI_VERSION

    def __post_init__(self) -> None:
        _require_text("workflow_id", self.workflow_id)
        _require_text("attempt_id", self.attempt_id)
        _require_text("idempotency_key", self.idempotency_key)
        _require_text("workflow_type", self.workflow_type)
        _require_text("task_queue", self.task_queue)
        object.__setattr__(self, "input", _json_object("input", self.input))
        object.__setattr__(self, "metadata", _json_object("metadata", self.metadata))
        if self.timer_seconds is not None:
            object.__setattr__(
                self, "timer_seconds", _require_number("timer_seconds", self.timer_seconds)
            )
        if self.deadline_seconds is not None:
            object.__setattr__(
                self, "deadline_seconds", _require_number("deadline_seconds", self.deadline_seconds)
            )
        _require_bool("approval_required", self.approval_required)
        if self.approval_required:
            _require_text("approval_key", self.approval_key)
            _require_fingerprint("approval_digest", self.approval_digest)
        else:
            if self.approval_key is not None:
                raise EngineValidationError(
                    "approval_key must be None when approval_required is False"
                )
            if self.approval_digest is not None:
                raise EngineValidationError(
                    "approval_digest must be None when approval_required is False"
                )
        if self.retry_policy is not None and not isinstance(self.retry_policy, RetryPolicy):
            if isinstance(self.retry_policy, Mapping):
                object.__setattr__(self, "retry_policy", RetryPolicy.from_dict(self.retry_policy))
            else:
                raise EngineValidationError("retry_policy must be a RetryPolicy or mapping")
        if self.schema_version != self.SCHEMA_VERSION:
            raise EngineValidationError(
                f"unsupported schema_version {self.schema_version!r}; expected {self.SCHEMA_VERSION!r}"
            )

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "attempt_id": self.attempt_id,
            "input": _json_clone("input", self.input),
            "idempotency_key": self.idempotency_key,
            "workflow_type": self.workflow_type,
            "task_queue": self.task_queue,
            "timer_seconds": self.timer_seconds,
            "approval_required": self.approval_required,
            "approval_key": self.approval_key,
            "approval_digest": self.approval_digest,
            "deadline_seconds": self.deadline_seconds,
            "retry_policy": self.retry_policy.to_dict() if self.retry_policy else None,
            "metadata": _json_clone("metadata", self.metadata),
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorkflowSpec":
        if not isinstance(data, Mapping):
            raise EngineValidationError("WorkflowSpec requires a mapping")
        required = ("workflow_id", "attempt_id", "input", "idempotency_key")
        for key in required:
            if key not in data:
                raise EngineValidationError(f"WorkflowSpec: missing required field {key!r}")
        known = {item for item in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        unknown = set(data) - known
        if unknown:
            raise EngineValidationError(f"WorkflowSpec has unknown field(s): {sorted(unknown)}")
        return cls(
            workflow_id=data["workflow_id"],
            attempt_id=data["attempt_id"],
            input=data["input"],
            idempotency_key=data["idempotency_key"],
            workflow_type=data.get("workflow_type", "aihub.execution.v1"),
            task_queue=data.get("task_queue", "aihub-control-plane"),
            timer_seconds=data.get("timer_seconds"),
            approval_required=data.get("approval_required", False),
            approval_key=data.get("approval_key"),
            approval_digest=data.get("approval_digest"),
            deadline_seconds=data.get("deadline_seconds"),
            retry_policy=data.get("retry_policy"),
            metadata=data.get("metadata", {}),
            schema_version=data.get("schema_version", EXECUTION_ENGINE_SPI_VERSION),
        )


@dataclass(frozen=True)
class ExecutionRecord:
    """Immutable snapshot of one engine execution."""

    SCHEMA_VERSION = EXECUTION_ENGINE_SPI_VERSION

    workflow_id: str
    attempt_id: str
    execution_id: str
    status: str
    phase: str | None = None
    submission_fingerprint: str | None = None
    submitted_at_unix_s: float | None = None
    updated_at_unix_s: float | None = None
    result: Mapping[str, Any] | None = None
    error: str | None = None
    approval_decision: str | None = None
    timer_fired: bool = False
    cancellation_requested: bool = False
    schema_version: str = EXECUTION_ENGINE_SPI_VERSION

    def __post_init__(self) -> None:
        _require_text("workflow_id", self.workflow_id)
        _require_text("attempt_id", self.attempt_id)
        _require_text("execution_id", self.execution_id)
        if self.status not in EXECUTION_STATUSES:
            raise EngineValidationError(
                f"status must be one of {EXECUTION_STATUSES}; got {self.status!r}"
            )
        if self.phase is not None and not isinstance(self.phase, str):
            raise EngineValidationError("phase must be a string or None")
        if self.submission_fingerprint is not None:
            _require_fingerprint("submission_fingerprint", self.submission_fingerprint)
        for name in ("submitted_at_unix_s", "updated_at_unix_s"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_timestamp(name, value))
        if self.result is not None:
            object.__setattr__(self, "result", _json_object("result", self.result))
        if self.error is not None and not isinstance(self.error, str):
            raise EngineValidationError("error must be a string or None")
        if self.approval_decision is not None and self.approval_decision not in APPROVAL_DECISIONS:
            raise EngineValidationError(
                f"approval_decision must be None or one of {APPROVAL_DECISIONS}"
            )
        _require_bool("timer_fired", self.timer_fired)
        _require_bool("cancellation_requested", self.cancellation_requested)
        if self.schema_version != self.SCHEMA_VERSION:
            raise EngineValidationError(
                f"unsupported schema_version {self.schema_version!r}; expected {self.SCHEMA_VERSION!r}"
            )

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "attempt_id": self.attempt_id,
            "execution_id": self.execution_id,
            "status": self.status,
            "phase": self.phase,
            "submission_fingerprint": self.submission_fingerprint,
            "submitted_at_unix_s": self.submitted_at_unix_s,
            "updated_at_unix_s": self.updated_at_unix_s,
            "result": _json_clone("result", self.result) if self.result is not None else None,
            "error": self.error,
            "approval_decision": self.approval_decision,
            "timer_fired": self.timer_fired,
            "cancellation_requested": self.cancellation_requested,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ExecutionRecord":
        if not isinstance(data, Mapping):
            raise EngineValidationError("ExecutionRecord requires a mapping")
        required = ("workflow_id", "attempt_id", "execution_id", "status")
        for key in required:
            if key not in data:
                raise EngineValidationError(f"ExecutionRecord: missing required field {key!r}")
        known = {item for item in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        unknown = set(data) - known
        if unknown:
            raise EngineValidationError(f"ExecutionRecord has unknown field(s): {sorted(unknown)}")
        return cls(
            workflow_id=data["workflow_id"],
            attempt_id=data["attempt_id"],
            execution_id=data["execution_id"],
            status=data["status"],
            phase=data.get("phase"),
            submission_fingerprint=data.get("submission_fingerprint"),
            submitted_at_unix_s=data.get("submitted_at_unix_s"),
            updated_at_unix_s=data.get("updated_at_unix_s"),
            result=data.get("result"),
            error=data.get("error"),
            approval_decision=data.get("approval_decision"),
            timer_fired=data.get("timer_fired", False),
            cancellation_requested=data.get("cancellation_requested", False),
            schema_version=data.get("schema_version", EXECUTION_ENGINE_SPI_VERSION),
        )


@dataclass(frozen=True)
class ApprovalDecision:
    """Single-shot approval decision bound to an approval key and action digest."""

    approval_key: str
    decision: str
    actor_id: str
    action_fingerprint: str
    reason: str = ""
    decided_at_unix_s: float | None = None

    def __post_init__(self) -> None:
        _require_text("approval_key", self.approval_key)
        if self.decision not in APPROVAL_DECISIONS:
            raise EngineValidationError(
                f"decision must be one of {APPROVAL_DECISIONS}; got {self.decision!r}"
            )
        _require_text("actor_id", self.actor_id)
        _require_fingerprint("action_fingerprint", self.action_fingerprint)
        if not isinstance(self.reason, str):
            raise EngineValidationError("reason must be a string")
        if self.decided_at_unix_s is not None:
            object.__setattr__(
                self, "decided_at_unix_s", _require_timestamp("decided_at_unix_s", self.decided_at_unix_s)
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_key": self.approval_key,
            "decision": self.decision,
            "actor_id": self.actor_id,
            "action_fingerprint": self.action_fingerprint,
            "reason": self.reason,
            "decided_at_unix_s": self.decided_at_unix_s,
        }


@dataclass(frozen=True)
class TimerRecord:
    """Snapshot of a durable timer."""

    SCHEMA_VERSION = EXECUTION_ENGINE_SPI_VERSION

    timer_id: str
    duration_s: float
    state: str
    created_at_unix_s: float
    due_at_unix_s: float
    fired_at_unix_s: float | None = None
    error: str | None = None
    schema_version: str = EXECUTION_ENGINE_SPI_VERSION

    def __post_init__(self) -> None:
        _require_text("timer_id", self.timer_id)
        object.__setattr__(self, "duration_s", _require_number("duration_s", self.duration_s))
        if self.state not in TIMER_STATES:
            raise EngineValidationError(f"state must be one of {TIMER_STATES}")
        for name in ("created_at_unix_s", "due_at_unix_s"):
            object.__setattr__(self, name, _require_timestamp(name, getattr(self, name)))
        if self.due_at_unix_s < self.created_at_unix_s:
            raise EngineValidationError("due_at_unix_s must be >= created_at_unix_s")
        if self.fired_at_unix_s is not None:
            object.__setattr__(
                self, "fired_at_unix_s", _require_timestamp("fired_at_unix_s", self.fired_at_unix_s)
            )
        if self.error is not None and not isinstance(self.error, str):
            raise EngineValidationError("error must be a string or None")
        if self.schema_version != self.SCHEMA_VERSION:
            raise EngineValidationError(
                f"unsupported schema_version {self.schema_version!r}; expected {self.SCHEMA_VERSION!r}"
            )

    @property
    def is_terminal(self) -> bool:
        return self.state != "pending"

    def to_dict(self) -> dict[str, Any]:
        return {
            "timer_id": self.timer_id,
            "duration_s": self.duration_s,
            "state": self.state,
            "created_at_unix_s": self.created_at_unix_s,
            "due_at_unix_s": self.due_at_unix_s,
            "fired_at_unix_s": self.fired_at_unix_s,
            "error": self.error,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TimerRecord":
        if not isinstance(data, Mapping):
            raise EngineValidationError("TimerRecord requires a mapping")
        return cls(
            timer_id=data["timer_id"],
            duration_s=data["duration_s"],
            state=data["state"],
            created_at_unix_s=data["created_at_unix_s"],
            due_at_unix_s=data["due_at_unix_s"],
            fired_at_unix_s=data.get("fired_at_unix_s"),
            error=data.get("error"),
            schema_version=data.get("schema_version", EXECUTION_ENGINE_SPI_VERSION),
        )


@dataclass(frozen=True)
class SubmissionResult:
    """Result of an idempotent submit/start/resume/retry call."""

    record: ExecutionRecord
    deduplicated: bool = False


@dataclass(frozen=True)
class CancelResult:
    """Result of an idempotent cancellation request."""

    workflow_id: str
    attempt_id: str
    accepted: bool
    already_terminal: bool
    record: ExecutionRecord


@dataclass(frozen=True)
class RecoveryReport:
    """Non-terminal executions reconciled from durable engine state on restart."""

    recovered: tuple[ExecutionRecord, ...] = ()
    terminal: tuple[ExecutionRecord, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class EngineCapabilities:
    """Static capability declaration for an ExecutionEngine implementation."""

    engine_name: str
    durable: bool
    supports_approval_signals: bool = True
    supports_timers: bool = True
    supports_cancel: bool = True
    supports_retry: bool = True
    supports_resume: bool = True
    supports_recovery: bool = True
    notes: str = ""


def next_attempt_id(previous_attempt_id: str) -> str:
    """Deterministic next attempt id: ``a1`` -> ``a1.r1`` -> ``a1.r2``."""
    previous = _require_text("previous_attempt_id", previous_attempt_id)
    match = RETRY_SUFFIX_RE.match(previous)
    if match is None:
        return f"{previous}.r1"
    return f"{match.group('root')}.r{int(match.group('index')) + 1}"


def attempt_index(attempt_id: str) -> int:
    """1-based attempt index derived from the deterministic attempt id."""
    attempt = _require_text("attempt_id", attempt_id)
    match = RETRY_SUFFIX_RE.match(attempt)
    if match is None:
        return 1
    return int(match.group("index")) + 1


def derive_retry_spec(previous: WorkflowSpec, *, new_attempt_id: str, reason: str = "") -> WorkflowSpec:
    """Build the next attempt spec with a NEW attempt id and NEW idempotency key."""
    if not isinstance(previous, WorkflowSpec):
        raise EngineValidationError("previous must be a WorkflowSpec")
    new_attempt = _require_text("new_attempt_id", new_attempt_id)
    if new_attempt == previous.attempt_id:
        raise EngineValidationError("new_attempt_id must differ from previous.attempt_id")
    new_key = compute_fingerprint(
        {
            "kind": "aihub.engine.retry.v1",
            "workflow_id": previous.workflow_id,
            "previous_attempt_id": previous.attempt_id,
            "attempt_id": new_attempt,
            "previous_idempotency_key": previous.idempotency_key,
        }
    )
    metadata = _json_clone("metadata", previous.metadata)
    metadata["retry_of"] = previous.attempt_id
    if reason:
        metadata["retry_reason"] = reason
    return WorkflowSpec(
        workflow_id=previous.workflow_id,
        attempt_id=new_attempt,
        input=_json_clone("input", previous.input),
        idempotency_key=new_key,
        workflow_type=previous.workflow_type,
        task_queue=previous.task_queue,
        timer_seconds=previous.timer_seconds,
        approval_required=previous.approval_required,
        approval_key=previous.approval_key,
        approval_digest=previous.approval_digest,
        deadline_seconds=previous.deadline_seconds,
        retry_policy=previous.retry_policy,
        metadata=metadata,
    )


class ExecutionEngine(abc.ABC):
    """Provider-neutral durable execution engine interface (P1 SPI)."""

    @property
    @abc.abstractmethod
    def capabilities(self) -> EngineCapabilities:
        """Static capability declaration."""

    @abc.abstractmethod
    def submit_workflow(self, spec: WorkflowSpec) -> SubmissionResult:
        """Idempotently submit/start ``spec`` keyed by (workflow_id, attempt_id)."""

    def start_workflow(self, spec: WorkflowSpec) -> SubmissionResult:
        """Alias for submit_workflow (start is part of the durable submission)."""
        return self.submit_workflow(spec)

    @abc.abstractmethod
    def query(self, workflow_id: str, attempt_id: str) -> ExecutionRecord:
        """Return the current execution snapshot without blocking."""

    @abc.abstractmethod
    def await_result(
        self, workflow_id: str, attempt_id: str, timeout_s: float | None = None
    ) -> ExecutionRecord:
        """Wait for (or read) the terminal ExecutionRecord; raise EngineTimeoutError."""

    @abc.abstractmethod
    def signal_approval(
        self, workflow_id: str, attempt_id: str, decision: ApprovalDecision
    ) -> ExecutionRecord:
        """Deliver an approval decision; duplicate same decision is a no-op."""

    @abc.abstractmethod
    def cancel(self, workflow_id: str, attempt_id: str, reason: str = "") -> CancelResult:
        """Request idempotent cancellation."""

    @abc.abstractmethod
    def start_timer(self, timer_id: str, duration_s: float) -> TimerRecord:
        """Idempotently start a durable timer keyed by timer_id."""

    @abc.abstractmethod
    def await_timer(self, timer_id: str, timeout_s: float | None = None) -> TimerRecord:
        """Wait for (or read) a timer; raise EngineTimeoutError on timeout."""

    @abc.abstractmethod
    def retry(
        self,
        workflow_id: str,
        previous_attempt_id: str,
        *,
        reason: str = "",
        max_attempts: int | None = None,
        spec: WorkflowSpec | None = None,
    ) -> SubmissionResult:
        """Mint a new attempt for a failed/timed-out previous attempt."""

    @abc.abstractmethod
    def resume(self, workflow_id: str, attempt_id: str) -> SubmissionResult:
        """Reattach to an existing durable execution without re-dispatching it."""

    @abc.abstractmethod
    def recover(self, *, prefix: str | None = None) -> RecoveryReport:
        """List/reconcile non-terminal durable executions after a restart."""

    def close(self) -> None:
        """Release resources (no-op by default)."""

    def __enter__(self) -> "ExecutionEngine":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()


class InMemoryExecutionEngine(ExecutionEngine):
    """Deterministic offline reference engine backed by manual clock steps.

    Workflow progress is driven explicitly by the test: ``advance(seconds)`` fires
spec timers/deadlines, ``signal_approval`` transitions approval waits, and
``complete_workflow``/``fail_workflow`` supply terminal outcomes. State can be
snapshotted with ``export_state`` and restored with ``from_state`` to exercise
crash/restart recovery deterministically.
    """

    def __init__(self, clock: Callable[[], float] | None = None, *, now: float = 0.0) -> None:
        self._now = float(clock()) if clock is not None else float(now)
        if not math.isfinite(self._now) or self._now < 0.0:
            raise EngineValidationError("initial clock must be a finite number >= 0")
        self._exec_seq = 0
        self._order: list[tuple[str, str]] = []
        self._specs: dict[tuple[str, str], WorkflowSpec] = {}
        self._records: dict[tuple[str, str], ExecutionRecord] = {}
        self._timers: dict[str, TimerRecord] = {}
        self._deadlines: dict[tuple[str, str], float] = {}
        self._workflow_timers: dict[tuple[str, str], float] = {}

    # -- internal helpers -------------------------------------------------
    @property
    def capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_name="in-memory-reference",
            durable=False,
            notes=("deterministic offline reference state machine; state is only as durable "
                   "as export_state/from_state snapshots, not cross-process"),
        )

    def now(self) -> float:
        return self._now

    def _key(self, workflow_id: str, attempt_id: str) -> tuple[str, str]:
        _require_text("workflow_id", workflow_id)
        _require_text("attempt_id", attempt_id)
        return (workflow_id, attempt_id)

    def _require_key(self, workflow_id: str, attempt_id: str) -> tuple[str, str]:
        key = self._key(workflow_id, attempt_id)
        if key not in self._records:
            raise EngineNotFoundError(
                f"unknown execution workflow_id={workflow_id!r} attempt_id={attempt_id!r}"
            )
        return key

    def _refresh_timers(self) -> None:
        updated: dict[str, TimerRecord] = {}
        for timer_id, timer in self._timers.items():
            if timer.state == "pending" and self._now >= timer.due_at_unix_s:
                timer = replace(timer, state="fired", fired_at_unix_s=timer.due_at_unix_s)
            updated[timer_id] = timer
        self._timers = updated

    def _refresh_record(self, key: tuple[str, str]) -> ExecutionRecord:
        record = self._records[key]
        if record.is_terminal:
            return record
        spec = self._specs[key]
        now = self._now
        deadline_at = self._deadlines.get(key)
        if deadline_at is not None and now >= deadline_at:
            record = replace(
                record,
                status="timed_out",
                phase="timed_out",
                error="deadline_exceeded",
                updated_at_unix_s=now,
            )
            self._records[key] = record
            return record
        if (
            record.status == "running"
            and spec.timer_seconds is not None
            and not record.timer_fired
        ):
            due_at = self._workflow_timers.get(key)
            if due_at is not None and now >= due_at:
                record = replace(
                    record,
                    phase="executing",
                    timer_fired=True,
                    updated_at_unix_s=now,
                )
                self._records[key] = record
        return record

    def _refresh_all(self) -> None:
        self._refresh_timers()
        for key in self._order:
            self._refresh_record(key)

    def advance(self, seconds: float) -> float:
        """Advance the deterministic clock, firing due timers/deadlines."""
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
            raise EngineValidationError("seconds must be a finite number")
        delta = float(seconds)
        if not math.isfinite(delta) or delta < 0.0:
            raise EngineValidationError("seconds must be finite and >= 0")
        self._now += delta
        self._refresh_all()
        return self._now

    # -- SPI -----------------------------------------------------------------
    def submit_workflow(self, spec: WorkflowSpec) -> SubmissionResult:
        if not isinstance(spec, WorkflowSpec):
            raise EngineValidationError("spec must be a WorkflowSpec")
        key = self._key(spec.workflow_id, spec.attempt_id)
        fingerprint = spec.fingerprint
        for existing_key, existing_spec in self._specs.items():
            if existing_spec.idempotency_key == spec.idempotency_key:
                if existing_key != key or existing_spec.fingerprint != fingerprint:
                    raise EngineConflictError(
                        "idempotency_key already bound to a different submission: "
                        f"{spec.idempotency_key!r} (existing workflow_id={existing_key[0]!r} "
                        f"attempt_id={existing_key[1]!r})"
                    )
        if key in self._records:
            existing_spec = self._specs[key]
            if existing_spec.fingerprint != fingerprint:
                raise EngineConflictError(
                    f"submission key {(spec.workflow_id, spec.attempt_id)!r} already exists "
                    "with a different spec/fingerprint"
                )
            record = self._refresh_record(key)
            return SubmissionResult(record=record, deduplicated=True)
        now = self._now
        self._exec_seq += 1
        execution_id = f"mem-{self._exec_seq}"
        if spec.deadline_seconds is not None:
            self._deadlines[key] = now + spec.deadline_seconds
        if spec.approval_required:
            status = "waiting_approval"
            phase = "awaiting_approval"
            timer_fired = False
        elif spec.timer_seconds is not None:
            status = "running"
            phase = "timer"
            timer_fired = False
            self._workflow_timers[key] = now + spec.timer_seconds
        else:
            status = "running"
            phase = "executing"
            timer_fired = False
        record = ExecutionRecord(
            workflow_id=spec.workflow_id,
            attempt_id=spec.attempt_id,
            execution_id=execution_id,
            status=status,
            phase=phase,
            submission_fingerprint=fingerprint,
            submitted_at_unix_s=now,
            updated_at_unix_s=now,
            timer_fired=timer_fired,
        )
        self._order.append(key)
        self._specs[key] = spec
        self._records[key] = record
        return SubmissionResult(record=record, deduplicated=False)

    def query(self, workflow_id: str, attempt_id: str) -> ExecutionRecord:
        key = self._require_key(workflow_id, attempt_id)
        return self._refresh_record(key)

    def await_result(
        self, workflow_id: str, attempt_id: str, timeout_s: float | None = None
    ) -> ExecutionRecord:
        if timeout_s is not None:
            _require_number("timeout_s", timeout_s)
        record = self.query(workflow_id, attempt_id)
        if record.is_terminal:
            return record
        raise EngineTimeoutError(
            f"execution workflow_id={workflow_id!r} attempt_id={attempt_id!r} is not terminal "
            f"(status={record.status}); drive the in-memory engine with advance/complete_workflow"
        )

    def signal_approval(
        self, workflow_id: str, attempt_id: str, decision: ApprovalDecision
    ) -> ExecutionRecord:
        if not isinstance(decision, ApprovalDecision):
            raise EngineValidationError("decision must be an ApprovalDecision")
        key = self._require_key(workflow_id, attempt_id)
        spec = self._specs[key]
        record = self._refresh_record(key)
        if not spec.approval_required:
            raise EngineValidationError("workflow spec does not require approval")
        if decision.approval_key != spec.approval_key:
            raise EngineValidationError(
                f"approval_key mismatch: expected {spec.approval_key!r}, got {decision.approval_key!r}"
            )
        if decision.action_fingerprint != spec.approval_digest:
            raise EngineValidationError(
                "action_fingerprint does not match the spec approval_digest"
            )
        existing_decision = record.approval_decision
        if existing_decision is not None:
            if existing_decision == decision.decision:
                return record
            raise EngineConflictError(
                f"conflicting approval decision: already {existing_decision!r}, "
                f"got {decision.decision!r}"
            )
        if record.is_terminal:
            raise EngineStateError(
                f"cannot signal approval for terminal execution (status={record.status})"
            )
        now = self._now
        if decision.decision == "rejected":
            record = replace(
                record,
                status="failed",
                phase="failed",
                error="approval_rejected",
                approval_decision="rejected",
                updated_at_unix_s=now,
            )
            self._records[key] = record
            return record
        if record.status == "waiting_approval":
            if spec.timer_seconds is not None:
                self._workflow_timers[key] = now + spec.timer_seconds
                record = replace(
                    record,
                    status="running",
                    phase="timer",
                    approval_decision="approved",
                    updated_at_unix_s=now,
                )
            else:
                record = replace(
                    record,
                    status="running",
                    phase="executing",
                    approval_decision="approved",
                    updated_at_unix_s=now,
                )
        else:
            record = replace(record, approval_decision="approved", updated_at_unix_s=now)
        self._records[key] = record
        self._refresh_record(key)
        return self._records[key]

    def complete_workflow(
        self, workflow_id: str, attempt_id: str, result: Mapping[str, Any]
    ) -> ExecutionRecord:
        """Test driver hook: mark an executing workflow completed with a JSON result."""
        key = self._require_key(workflow_id, attempt_id)
        spec = self._specs[key]
        record = self._refresh_record(key)
        if record.is_terminal:
            raise EngineStateError(f"workflow already terminal (status={record.status})")
        if record.status == "waiting_approval":
            raise EngineStateError("workflow is waiting for approval")
        if spec.timer_seconds is not None and not record.timer_fired:
            raise EngineStateError("workflow timer has not fired yet")
        if record.status != "running":
            raise EngineStateError(f"workflow is not running (status={record.status})")
        now = self._now
        record = replace(
            record,
            status="completed",
            phase="completed",
            result=_json_object("result", result),
            updated_at_unix_s=now,
        )
        self._records[key] = record
        return record

    def fail_workflow(self, workflow_id: str, attempt_id: str, error: str) -> ExecutionRecord:
        """Test driver hook: mark a non-terminal workflow failed."""
        _require_text("error", error)
        key = self._require_key(workflow_id, attempt_id)
        record = self._refresh_record(key)
        if record.is_terminal:
            raise EngineStateError(f"workflow already terminal (status={record.status})")
        record = replace(
            record,
            status="failed",
            phase="failed",
            error=error,
            updated_at_unix_s=self._now,
        )
        self._records[key] = record
        return record

    def cancel(self, workflow_id: str, attempt_id: str, reason: str = "") -> CancelResult:
        key = self._require_key(workflow_id, attempt_id)
        record = self._refresh_record(key)
        if record.is_terminal:
            return CancelResult(
                workflow_id=workflow_id,
                attempt_id=attempt_id,
                accepted=False,
                already_terminal=True,
                record=record,
            )
        if not isinstance(reason, str):
            raise EngineValidationError("reason must be a string")
        error = f"canceled: {reason}" if reason else "canceled"
        record = replace(
            record,
            status="canceled",
            phase="canceled",
            error=error,
            cancellation_requested=True,
            updated_at_unix_s=self._now,
        )
        self._records[key] = record
        return CancelResult(
            workflow_id=workflow_id,
            attempt_id=attempt_id,
            accepted=True,
            already_terminal=False,
            record=record,
        )

    def start_timer(self, timer_id: str, duration_s: float) -> TimerRecord:
        _require_text("timer_id", timer_id)
        duration = _require_number("duration_s", duration_s)
        existing = self._timers.get(timer_id)
        if existing is not None:
            if existing.duration_s != duration:
                raise EngineConflictError(
                    f"timer_id {timer_id!r} already exists with duration_s={existing.duration_s}"
                )
            return existing
        now = self._now
        timer = TimerRecord(
            timer_id=timer_id,
            duration_s=duration,
            state="pending",
            created_at_unix_s=now,
            due_at_unix_s=now + duration,
        )
        self._timers[timer_id] = timer
        return timer

    def await_timer(self, timer_id: str, timeout_s: float | None = None) -> TimerRecord:
        if timeout_s is not None:
            _require_number("timeout_s", timeout_s)
        _require_text("timer_id", timer_id)
        if timer_id not in self._timers:
            raise EngineNotFoundError(f"unknown timer_id {timer_id!r}")
        self._refresh_timers()
        timer = self._timers[timer_id]
        if timer.state == "fired":
            return timer
        raise EngineTimeoutError(
            f"timer {timer_id!r} not fired yet (state={timer.state}); advance the in-memory clock"
        )

    def retry(
        self,
        workflow_id: str,
        previous_attempt_id: str,
        *,
        reason: str = "",
        max_attempts: int | None = None,
        spec: WorkflowSpec | None = None,
    ) -> SubmissionResult:
        if not isinstance(reason, str):
            raise EngineValidationError("reason must be a string")
        if max_attempts is not None:
            if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
                raise EngineValidationError("max_attempts must be an integer >= 1")
        prev_key = self._require_key(workflow_id, previous_attempt_id)
        prev_record = self._refresh_record(prev_key)
        if not prev_record.is_terminal:
            raise EngineStateError(
                f"cannot retry non-terminal execution (status={prev_record.status})"
            )
        if prev_record.status not in ("failed", "timed_out"):
            raise EngineStateError(
                f"retry is only allowed after failed/timed_out; status={prev_record.status}"
            )
        prev_spec = self._specs[prev_key]
        if spec is not None:
            if not isinstance(spec, WorkflowSpec):
                raise EngineValidationError("spec must be a WorkflowSpec")
            if spec.workflow_id != workflow_id:
                raise EngineValidationError("explicit retry spec must match workflow_id")
            if spec.attempt_id == previous_attempt_id:
                raise EngineValidationError("explicit retry spec must use a new attempt_id")
            candidate_attempt_id = spec.attempt_id
            candidate_spec = spec
        else:
            candidate_attempt_id = next_attempt_id(previous_attempt_id)
            candidate_spec = derive_retry_spec(
                prev_spec, new_attempt_id=candidate_attempt_id, reason=reason
            )
        if max_attempts is not None and attempt_index(candidate_attempt_id) > max_attempts:
            raise EngineStateError(
                f"retry limit exceeded: attempt {candidate_attempt_id!r} index "
                f"{attempt_index(candidate_attempt_id)} > max_attempts={max_attempts}"
            )
        return self.submit_workflow(candidate_spec)

    def resume(self, workflow_id: str, attempt_id: str) -> SubmissionResult:
        key = self._require_key(workflow_id, attempt_id)
        return SubmissionResult(record=self._refresh_record(key), deduplicated=True)

    def recover(self, *, prefix: str | None = None) -> RecoveryReport:
        self._refresh_all()
        recovered: list[ExecutionRecord] = []
        terminal: list[ExecutionRecord] = []
        for key in self._order:
            if prefix is not None and not key[0].startswith(prefix):
                continue
            record = self._records[key]
            if record.is_terminal:
                terminal.append(record)
            else:
                recovered.append(record)
        return RecoveryReport(recovered=tuple(recovered), terminal=tuple(terminal))

    def list_executions(self) -> tuple[ExecutionRecord, ...]:
        self._refresh_all()
        return tuple(self._records[key] for key in self._order)

    # -- deterministic snapshot/restore (simulated crash/restart) ---------
    def export_state(self) -> dict[str, Any]:
        self._refresh_all()
        return {
            "schema_version": EXECUTION_ENGINE_SPI_VERSION,
            "engine": "in-memory-reference",
            "now": self._now,
            "execution_seq": self._exec_seq,
            "order": [[wf, attempt] for wf, attempt in self._order],
            "specs": [self._specs[key].to_dict() for key in self._order],
            "records": [self._records[key].to_dict() for key in self._order],
            "timers": [timer.to_dict() for timer in self._timers.values()],
            "deadlines": [
                {"workflow_id": key[0], "attempt_id": key[1], "deadline_at_unix_s": at}
                for key, at in self._deadlines.items()
            ],
            "workflow_timers": [
                {"workflow_id": key[0], "attempt_id": key[1], "due_at_unix_s": at}
                for key, at in self._workflow_timers.items()
            ],
        }

    def export_state_json(self) -> str:
        return canonical_json(self.export_state())

    @classmethod
    def from_state(cls, state: Mapping[str, Any]) -> "InMemoryExecutionEngine":
        if not isinstance(state, Mapping):
            raise EngineValidationError("state must be a mapping")
        if state.get("schema_version") != EXECUTION_ENGINE_SPI_VERSION:
            raise EngineValidationError("unsupported engine state schema_version")
        if state.get("engine") != "in-memory-reference":
            raise EngineValidationError("state is not an in-memory-reference snapshot")
        engine = cls()
        engine._now = float(state.get("now", 0.0))
        engine._exec_seq = int(state.get("execution_seq", 0))
        order = state.get("order", [])
        specs = state.get("specs", [])
        records = state.get("records", [])
        if not (len(order) == len(specs) == len(records)):
            raise EngineValidationError("state order/specs/records length mismatch")
        for idx, entry in enumerate(order):
            wf, attempt = entry[0], entry[1]
            key = (wf, attempt)
            spec = WorkflowSpec.from_dict(specs[idx])
            record = ExecutionRecord.from_dict(records[idx])
            if (spec.workflow_id, spec.attempt_id) != key:
                raise EngineValidationError("state spec key mismatch")
            if (record.workflow_id, record.attempt_id) != key:
                raise EngineValidationError("state record key mismatch")
            engine._order.append(key)
            engine._specs[key] = spec
            engine._records[key] = record
        for item in state.get("timers", []):
            timer = TimerRecord.from_dict(item)
            engine._timers[timer.timer_id] = timer
        for item in state.get("deadlines", []):
            engine._deadlines[(item["workflow_id"], item["attempt_id"])] = float(
                item["deadline_at_unix_s"]
            )
        for item in state.get("workflow_timers", []):
            engine._workflow_timers[(item["workflow_id"], item["attempt_id"])] = float(
                item["due_at_unix_s"]
            )
        return engine


__all__ = [
    "APPROVAL_DECISIONS",
    "EXECUTION_ENGINE_SPI_VERSION",
    "EXECUTION_STATUSES",
    "TERMINAL_STATUSES",
    "TIMER_STATES",
    "ApprovalDecision",
    "CancelResult",
    "EngineCapabilities",
    "EngineConflictError",
    "EngineError",
    "EngineNotFoundError",
    "EngineStateError",
    "EngineTimeoutError",
    "EngineUnavailableError",
    "EngineValidationError",
    "ExecutionEngine",
    "ExecutionRecord",
    "InMemoryExecutionEngine",
    "RecoveryReport",
    "RetryPolicy",
    "SubmissionResult",
    "TimerRecord",
    "WorkflowSpec",
    "attempt_index",
    "compute_approval_digest",
    "derive_retry_spec",
    "next_attempt_id",
]
