"""AIHub harness-of-harnesses contract (v1, stdlib-only).

The scheduler/control plane selects logical harnesses using HarnessDescriptor and
task contracts only. Concrete harness implementations (DSH, OpenHands, etc.) are
kept behind the Harness Protocol and may be replaced without changing the
scheduler. This module deliberately contains no provider SDK imports and does not
implement the AIHub multi-level scheduler or runtime.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Literal, Mapping, Protocol, runtime_checkable

HARNESS_CONTRACT_VERSION = "aihub.harness.v1"


class ContractViolation(ValueError):
    """Raised when a descriptor/task/result or replacement violates the contract."""


def _require_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ContractViolation(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class HarnessDescriptor:
    """Stable scheduler-facing view of a harness implementation."""

    harness_id: str
    backend: str
    contract_version: str
    task_kinds: tuple[str, ...]
    input_schema: str
    output_schema: str
    capability_tags: tuple[str, ...] = ()
    implementation_digest: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        _require_text("harness_id", self.harness_id)
        _require_text("backend", self.backend)
        _require_text("contract_version", self.contract_version)
        if self.contract_version != HARNESS_CONTRACT_VERSION:
            raise ContractViolation(
                f"unsupported contract_version: {self.contract_version!r}; "
                f"expected {HARNESS_CONTRACT_VERSION!r}"
            )
        if not self.task_kinds or not all(isinstance(k, str) and k.strip() for k in self.task_kinds):
            raise ContractViolation("task_kinds must be a non-empty tuple of strings")
        if len(set(self.task_kinds)) != len(self.task_kinds):
            raise ContractViolation("task_kinds must not contain duplicates")
        if not all(isinstance(t, str) and t.strip() for t in self.capability_tags):
            raise ContractViolation("capability_tags must be strings")
        if len(set(self.capability_tags)) != len(self.capability_tags):
            raise ContractViolation("capability_tags must not contain duplicates")
        _require_text("input_schema", self.input_schema)
        _require_text("output_schema", self.output_schema)
        if not isinstance(self.implementation_digest, str):
            raise ContractViolation("implementation_digest must be a string")
        if not isinstance(self.notes, str):
            raise ContractViolation("notes must be a string")

    @property
    def scheduler_view(self) -> tuple[str, tuple[str, ...], tuple[str, ...], str, str]:
        """Fields the scheduler may use; implementation_digest is audit-only."""
        return (self.harness_id, self.task_kinds, self.capability_tags, self.input_schema, self.output_schema)


@dataclass(frozen=True)
class TaskEnvelope:
    """A small task passed from the AIHub control plane to one harness."""

    task_id: str
    task_kind: str
    contract_version: str
    input: Mapping[str, Any]
    idempotency_key: str
    deadline_unix_s: float | None = None
    budget_usd: float | None = None

    def __post_init__(self) -> None:
        _require_text("task_id", self.task_id)
        _require_text("task_kind", self.task_kind)
        _require_text("idempotency_key", self.idempotency_key)
        if self.contract_version != HARNESS_CONTRACT_VERSION:
            raise ContractViolation(
                f"unsupported contract_version: {self.contract_version!r}; "
                f"expected {HARNESS_CONTRACT_VERSION!r}"
            )
        if not isinstance(self.input, Mapping):
            raise ContractViolation("input must be a mapping")
        if self.deadline_unix_s is not None and self.deadline_unix_s <= 0:
            raise ContractViolation("deadline_unix_s must be positive when present")
        if self.budget_usd is not None and self.budget_usd < 0:
            raise ContractViolation("budget_usd must be non-negative when present")


@dataclass(frozen=True)
class RunEvent:
    """Normalized harness lifecycle event; sequence is monotonic per run."""

    run_id: str
    seq: int
    kind: Literal["started", "progress", "approval_required", "artifact", "completed", "failed", "cancelled"]
    payload: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_text("run_id", self.run_id)
        if self.kind not in ("started", "progress", "approval_required", "artifact", "completed", "failed", "cancelled"):
            raise ContractViolation("unsupported event kind")
        if not isinstance(self.seq, int) or self.seq < 0:
            raise ContractViolation("seq must be a non-negative integer")
        if not isinstance(self.payload, Mapping):
            raise ContractViolation("payload must be a mapping")


@dataclass(frozen=True)
class HarnessResult:
    """Final normalized result returned by a harness execution."""

    task_id: str
    run_id: str
    status: Literal["succeeded", "failed", "cancelled"]
    output: Mapping[str, Any] = field(default_factory=dict)
    artifacts: tuple[str, ...] = ()
    error: str | None = None

    def __post_init__(self) -> None:
        _require_text("task_id", self.task_id)
        _require_text("run_id", self.run_id)
        if self.status not in ("succeeded", "failed", "cancelled"):
            raise ContractViolation("status must be succeeded, failed, or cancelled")
        if not isinstance(self.output, Mapping):
            raise ContractViolation("output must be a mapping")
        if not all(isinstance(a, str) and a for a in self.artifacts):
            raise ContractViolation("artifacts must be non-empty strings")
        if self.error is not None and not isinstance(self.error, str):
            raise ContractViolation("error must be a string when present")


@runtime_checkable
class Harness(Protocol):
    """Required adapter surface; concrete harnesses may not leak provider types.

    Idempotency: start() must return the same run_id for repeated calls with the
    same task_id/idempotency_key. events() must be ordered by seq. result() is
    terminal and must not change once returned.
    """

    def describe(self) -> HarnessDescriptor: ...

    def start(self, task: TaskEnvelope) -> str: ...

    def events(self, run_id: str) -> Iterable[RunEvent]: ...

    def result(self, run_id: str) -> HarnessResult: ...

    def cancel(self, run_id: str) -> None: ...


def assert_replacement_compatible(old: HarnessDescriptor, new: HarnessDescriptor) -> bool:
    """Check that new can replace old without changing scheduler assumptions."""
    if old.harness_id != new.harness_id:
        raise ContractViolation("replacement must keep harness_id stable")
    if old.contract_version != new.contract_version:
        raise ContractViolation("replacement must keep contract_version stable")
    if old.input_schema != new.input_schema or old.output_schema != new.output_schema:
        raise ContractViolation("replacement must keep input_schema and output_schema stable")
    missing_kinds = set(old.task_kinds) - set(new.task_kinds)
    if missing_kinds:
        raise ContractViolation(f"replacement drops task_kinds: {sorted(missing_kinds)}")
    missing_tags = set(old.capability_tags) - set(new.capability_tags)
    if missing_tags:
        raise ContractViolation(f"replacement drops capability_tags: {sorted(missing_tags)}")
    return True


def compatible_harnesses(descriptors: Iterable[HarnessDescriptor], task_kind: str) -> tuple[str, ...]:
    """Scheduler-facing query: descriptor-only, no implementation imports."""
    _require_text("task_kind", task_kind)
    found = sorted({d.harness_id for d in descriptors if task_kind in d.task_kinds})
    return tuple(found)

