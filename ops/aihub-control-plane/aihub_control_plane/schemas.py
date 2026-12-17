"""AIHub control-plane P1 schema layer (stdlib-only).

Frozen, JSON-serializable, validated dataclasses for the records the AIHub
control plane exchanges between planner, scheduler, execution engine and
approval/policy flows:

    EndpointResourceProfile, SubtaskContract, ScheduleDecision, PlanEvidence,
    ResourceLease, BudgetLedger, ApprovalEvent

Every schema carries ``schema_version`` and, where it binds an external or
replayable contract, the relevant harness/policy/estimator/verifier versions.
Each is immutable once constructed, validates required fields in
``__post_init__`` and in ``from_dict``, and exposes ``to_dict``/``from_dict``
plus a deterministic SHA-256 ``fingerprint`` over canonical JSON so a decision
or evidence record can be replayed and compared across processes. This package
contains no provider SDK imports and no runtime/scheduler implementation.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from typing import Any

HARNESS_CONTRACT_VERSION = "aihub.harness.v1"

ENDPOINT_RESOURCE_PROFILE_VERSION = "aihub.endpoint_resource_profile.v1"
SUBTASK_CONTRACT_VERSION = "aihub.subtask_contract.v1"
SCHEDULE_DECISION_VERSION = "aihub.schedule_decision.v1"
PLAN_EVIDENCE_VERSION = "aihub.plan_evidence.v1"
RESOURCE_LEASE_VERSION = "aihub.resource_lease.v1"
BUDGET_LEDGER_VERSION = "aihub.budget_ledger.v1"
APPROVAL_EVENT_VERSION = "aihub.approval_event.v1"

SCHEMA_VERSIONS: dict[str, str] = {
    "EndpointResourceProfile": ENDPOINT_RESOURCE_PROFILE_VERSION,
    "SubtaskContract": SUBTASK_CONTRACT_VERSION,
    "ScheduleDecision": SCHEDULE_DECISION_VERSION,
    "PlanEvidence": PLAN_EVIDENCE_VERSION,
    "ResourceLease": RESOURCE_LEASE_VERSION,
    "BudgetLedger": BUDGET_LEDGER_VERSION,
    "ApprovalEvent": APPROVAL_EVENT_VERSION,
}

VERIFIER_KINDS = ("command", "test_suite", "rubric", "human", "schema")
SCHEDULE_DECISION_OUTCOMES = ("scheduled", "deferred", "rejected")
APPROVAL_STATES = ("pending", "approved", "denied", "revoked", "expired")
APPROVAL_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "pending": ("approved", "denied", "expired"),
    "approved": ("revoked", "expired"),
    "denied": (),
    "revoked": (),
    "expired": (),
}

CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
FINGERPRINT_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class SchemaError(ValueError):
    """Base class for every control-plane schema error."""


class SchemaValidationError(SchemaError):
    """Raised when a schema field value or invariant is invalid."""


class MissingFieldError(SchemaValidationError):
    """Raised when a required field is absent from wire data."""


class UnknownFieldError(SchemaValidationError):
    """Raised when wire data contains a field unknown to the schema."""


class SchemaVersionError(SchemaValidationError):
    """Raised when schema/contract version does not match the expected one."""


class FingerprintMismatchError(SchemaValidationError):
    """Raised when a replay fingerprint does not match the record."""


class LeaseFencingError(SchemaValidationError):
    """Raised when lease fencing tokens are not strictly monotonic."""


class ApprovalAuditError(SchemaValidationError):
    """Raised when an approval event breaks the auditable event chain."""


def _require_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value.strip():
        raise SchemaValidationError(f"{name} must be a non-empty string")


def _require_bool(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise SchemaValidationError(f"{name} must be a bool")


def _require_int(
    name: str,
    value: object,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise SchemaValidationError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise SchemaValidationError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise SchemaValidationError(f"{name} must be <= {maximum}")


def _require_number(
    name: str,
    value: object,
    *,
    minimum: float | None = None,
    exclusive_minimum: float | None = None,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SchemaValidationError(f"{name} must be a finite number")
    try:
        number = float(value)
    except OverflowError:
        raise SchemaValidationError(f"{name} must be a finite number") from None
    if not math.isfinite(number):
        raise SchemaValidationError(f"{name} must be finite")
    if minimum is not None and number < minimum:
        raise SchemaValidationError(f"{name} must be >= {minimum}")
    if exclusive_minimum is not None and number <= exclusive_minimum:
        raise SchemaValidationError(f"{name} must be > {exclusive_minimum}")
    return number


def _require_currency(name: str, value: object) -> None:
    if not isinstance(value, str) or CURRENCY_PATTERN.fullmatch(value) is None:
        raise SchemaValidationError(
            f"{name} must be an uppercase three-letter currency code (for example 'USD')"
        )


def _require_minor_unit(name: str, value: object) -> None:
    _require_int(name, value, minimum=0, maximum=6)


def _require_fingerprint(name: str, value: object) -> None:
    if not isinstance(value, str) or FINGERPRINT_PATTERN.fullmatch(value) is None:
        raise SchemaValidationError(f"{name} must be a sha256:<64 lowercase hex> fingerprint")


def _require_optional_fingerprint(name: str, value: object) -> None:
    if value is not None:
        _require_fingerprint(name, value)


def _as_text_tuple(
    name: str,
    value: object,
    *,
    allow_empty: bool = True,
    unique: bool = True,
) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise SchemaValidationError(f"{name} must be a list or tuple of strings")
    items = tuple(value)
    for item in items:
        _require_text(name, item)
    if not allow_empty and not items:
        raise SchemaValidationError(f"{name} must not be empty")
    if unique and len(set(items)) != len(items):
        raise SchemaValidationError(f"{name} must not contain duplicates")
    return items


def _as_fingerprint_tuple(name: str, value: object) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise SchemaValidationError(f"{name} must be a list or tuple of fingerprints")
    items = tuple(value)
    for item in items:
        _require_fingerprint(name, item)
    if len(set(items)) != len(items):
        raise SchemaValidationError(f"{name} must not contain duplicates")
    return items


def _json_clone(name: str, value: Any, path: str = "") -> Any:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SchemaValidationError(f"{name}{path} must not contain non-finite numbers")
        return value
    if isinstance(value, (list, tuple)):
        return [_json_clone(name, item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        cloned: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise SchemaValidationError(f"{name}{path} mapping keys must be strings")
            cloned[key] = _json_clone(name, item, f"{path}.{key}")
        return cloned
    raise SchemaValidationError(
        f"{name}{path} must be JSON-serializable; got {type(value).__name__}"
    )


def _require_json_object(name: str, value: object) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise SchemaValidationError(f"{name} must be a mapping/JSON object")
    cloned = _json_clone(name, value)
    if not isinstance(cloned, dict):
        raise SchemaValidationError(f"{name} must be a mapping/JSON object")
    return cloned


def canonical_json(value: Any) -> str:
    """Return deterministic JSON: sorted keys, compact separators, no NaN/Infinity."""
    return json.dumps(
        _json_clone("value", value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def compute_fingerprint(payload: Any) -> str:
    """Return a SHA-256 fingerprint over canonical JSON (replayable across processes)."""
    digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def verify_fingerprint(record_or_payload: Any, expected_fingerprint: str) -> None:
    """Raise FingerprintMismatchError unless the record/payload matches the fingerprint."""
    _require_fingerprint("expected_fingerprint", expected_fingerprint)
    if not isinstance(record_or_payload, Mapping) and hasattr(record_or_payload, "fingerprint"):
        actual = record_or_payload.fingerprint
    else:
        actual = compute_fingerprint(record_or_payload)
    if actual != expected_fingerprint:
        raise FingerprintMismatchError(
            f"fingerprint mismatch: expected {expected_fingerprint}, got {actual}"
        )


def assert_fencing_token_monotonic(previous_token: int, new_token: int) -> None:
    """Reject stale/duplicate fencing tokens for the same resource."""
    _require_int("previous_token", previous_token, minimum=1)
    _require_int("new_token", new_token, minimum=1)
    if new_token <= previous_token:
        raise LeaseFencingError(
            f"fencing_token must increase monotonically: previous={previous_token}, new={new_token}"
        )


def _prepare_from_dict(cls: type, data: Mapping[str, Any], required: tuple[str, ...]) -> None:
    if not isinstance(data, Mapping):
        raise SchemaValidationError(f"{cls.__name__} requires a mapping")
    known = {item.name for item in fields(cls)}
    unknown = [key for key in data if key not in known]
    if unknown:
        rendered = ", ".join(sorted(repr(key) for key in unknown))
        raise UnknownFieldError(f"{cls.__name__}: unknown field(s): {rendered}")
    for key in required:
        if key not in data:
            raise MissingFieldError(f"{cls.__name__}: missing required field {key!r}")


def _check_wire_version(cls: type, data: Mapping[str, Any], expected: str) -> None:
    version = data.get("schema_version")
    if version != expected:
        raise SchemaVersionError(
            f"{cls.__name__}: unsupported schema_version {version!r}; expected {expected!r}"
        )


def _load_nested(cls: type, value: object, field_name: str) -> Any:
    if isinstance(value, cls):
        return value
    if isinstance(value, Mapping):
        return cls.from_dict(value)
    raise SchemaValidationError(f"{field_name} must be a {cls.__name__} or mapping")


@dataclass(frozen=True)
class VerifierMetadata:
    """Verifier identity and execution contract attached to a SubtaskContract."""

    verifier_id: str
    verifier_version: str
    kind: str
    entrypoint: str
    timeout_s: float
    deterministic: bool = True
    parameters: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_text("verifier_id", self.verifier_id)
        _require_text("verifier_version", self.verifier_version)
        if self.kind not in VERIFIER_KINDS:
            raise SchemaValidationError(f"kind must be one of {VERIFIER_KINDS}")
        _require_text("entrypoint", self.entrypoint)
        object.__setattr__(
            self,
            "timeout_s",
            _require_number("timeout_s", self.timeout_s, exclusive_minimum=0.0),
        )
        _require_bool("deterministic", self.deterministic)
        object.__setattr__(self, "parameters", _require_json_object("parameters", self.parameters))

    def to_dict(self) -> dict[str, Any]:
        return {
            "verifier_id": self.verifier_id,
            "verifier_version": self.verifier_version,
            "kind": self.kind,
            "entrypoint": self.entrypoint,
            "timeout_s": self.timeout_s,
            "deterministic": self.deterministic,
            "parameters": _json_clone("parameters", self.parameters),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "VerifierMetadata":
        required = ("verifier_id", "verifier_version", "kind", "entrypoint", "timeout_s")
        _prepare_from_dict(cls, data, required)
        return cls(
            verifier_id=data["verifier_id"],
            verifier_version=data["verifier_version"],
            kind=data["kind"],
            entrypoint=data["entrypoint"],
            timeout_s=data["timeout_s"],
            deterministic=data.get("deterministic", True),
            parameters=data.get("parameters", {}),
        )


@dataclass(frozen=True)
class EndpointResourceProfile:
    """Scheduler-visible resource/cost profile of one logical harness endpoint."""

    SCHEMA_VERSION = ENDPOINT_RESOURCE_PROFILE_VERSION

    profile_id: str
    endpoint_id: str
    harness_id: str
    backend: str
    max_concurrency: int
    currency: str
    currency_minor_unit: int
    cost_per_run_minor_units: int
    harness_contract_version: str
    capability_tags: tuple[str, ...] = ()
    latency_p50_s: float | None = None
    latency_p95_s: float | None = None
    notes: str = ""
    schema_version: str = ENDPOINT_RESOURCE_PROFILE_VERSION

    def __post_init__(self) -> None:
        _require_text("profile_id", self.profile_id)
        _require_text("endpoint_id", self.endpoint_id)
        _require_text("harness_id", self.harness_id)
        _require_text("backend", self.backend)
        if self.harness_contract_version != HARNESS_CONTRACT_VERSION:
            raise SchemaVersionError(
                f"unsupported harness_contract_version {self.harness_contract_version!r}; "
                f"expected {HARNESS_CONTRACT_VERSION!r}"
            )
        _require_int("max_concurrency", self.max_concurrency, minimum=1)
        _require_currency("currency", self.currency)
        _require_minor_unit("currency_minor_unit", self.currency_minor_unit)
        _require_int("cost_per_run_minor_units", self.cost_per_run_minor_units, minimum=0)
        object.__setattr__(
            self,
            "capability_tags",
            _as_text_tuple("capability_tags", self.capability_tags),
        )
        if self.latency_p50_s is not None:
            object.__setattr__(
                self,
                "latency_p50_s",
                _require_number("latency_p50_s", self.latency_p50_s, exclusive_minimum=0.0),
            )
        if self.latency_p95_s is not None:
            object.__setattr__(
                self,
                "latency_p95_s",
                _require_number("latency_p95_s", self.latency_p95_s, exclusive_minimum=0.0),
            )
        if (
            self.latency_p50_s is not None
            and self.latency_p95_s is not None
            and self.latency_p95_s < self.latency_p50_s
        ):
            raise SchemaValidationError(
                "latency_p95_s must be greater than or equal to latency_p50_s"
            )
        if not isinstance(self.notes, str):
            raise SchemaValidationError("notes must be a string")
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "endpoint_id": self.endpoint_id,
            "harness_id": self.harness_id,
            "backend": self.backend,
            "max_concurrency": self.max_concurrency,
            "currency": self.currency,
            "currency_minor_unit": self.currency_minor_unit,
            "cost_per_run_minor_units": self.cost_per_run_minor_units,
            "harness_contract_version": self.harness_contract_version,
            "capability_tags": list(self.capability_tags),
            "latency_p50_s": self.latency_p50_s,
            "latency_p95_s": self.latency_p95_s,
            "notes": self.notes,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EndpointResourceProfile":
        required = (
            "profile_id",
            "endpoint_id",
            "harness_id",
            "backend",
            "max_concurrency",
            "currency",
            "currency_minor_unit",
            "cost_per_run_minor_units",
            "harness_contract_version",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            profile_id=data["profile_id"],
            endpoint_id=data["endpoint_id"],
            harness_id=data["harness_id"],
            backend=data["backend"],
            max_concurrency=data["max_concurrency"],
            currency=data["currency"],
            currency_minor_unit=data["currency_minor_unit"],
            cost_per_run_minor_units=data["cost_per_run_minor_units"],
            harness_contract_version=data["harness_contract_version"],
            capability_tags=data.get("capability_tags", ()),
            latency_p50_s=data.get("latency_p50_s"),
            latency_p95_s=data.get("latency_p95_s"),
            notes=data.get("notes", ""),
            schema_version=data["schema_version"],
        )


@dataclass(frozen=True)
class SubtaskContract:
    """Executable subtask contract; acceptance criteria and verifier are mandatory."""

    SCHEMA_VERSION = SUBTASK_CONTRACT_VERSION

    task_id: str
    subtask_id: str
    task_kind: str
    harness_contract_version: str
    input: Mapping[str, Any]
    acceptance_criteria: tuple[str, ...]
    verifier: VerifierMetadata
    dependencies: tuple[str, ...] = ()
    deadline_unix_s: float | None = None
    budget_limit_minor_units: int | None = None
    budget_currency: str | None = None
    budget_currency_minor_unit: int | None = None
    schema_version: str = SUBTASK_CONTRACT_VERSION

    def __post_init__(self) -> None:
        _require_text("task_id", self.task_id)
        _require_text("subtask_id", self.subtask_id)
        _require_text("task_kind", self.task_kind)
        if self.harness_contract_version != HARNESS_CONTRACT_VERSION:
            raise SchemaVersionError(
                f"unsupported harness_contract_version {self.harness_contract_version!r}; "
                f"expected {HARNESS_CONTRACT_VERSION!r}"
            )
        object.__setattr__(self, "input", _require_json_object("input", self.input))
        object.__setattr__(
            self,
            "acceptance_criteria",
            _as_text_tuple(
                "acceptance_criteria",
                self.acceptance_criteria,
                allow_empty=False,
            ),
        )
        object.__setattr__(
            self,
            "verifier",
            _load_nested(VerifierMetadata, self.verifier, "SubtaskContract.verifier"),
        )
        dependencies = _as_text_tuple("dependencies", self.dependencies)
        if self.subtask_id in dependencies:
            raise SchemaValidationError("dependencies must not include the subtask itself")
        object.__setattr__(self, "dependencies", dependencies)
        if self.deadline_unix_s is not None:
            object.__setattr__(
                self,
                "deadline_unix_s",
                _require_number("deadline_unix_s", self.deadline_unix_s, exclusive_minimum=0.0),
            )
        if self.budget_limit_minor_units is not None:
            _require_int(
                "budget_limit_minor_units", self.budget_limit_minor_units, minimum=0
            )
            if self.budget_currency is None:
                raise SchemaValidationError(
                    "budget_currency is required when budget_limit_minor_units is set"
                )
            _require_currency("budget_currency", self.budget_currency)
            if self.budget_currency_minor_unit is None:
                raise SchemaValidationError(
                    "budget_currency_minor_unit is required when budget_limit_minor_units is set"
                )
            _require_minor_unit(
                "budget_currency_minor_unit", self.budget_currency_minor_unit
            )
        elif self.budget_currency is not None or self.budget_currency_minor_unit is not None:
            raise SchemaValidationError(
                "budget_currency/budget_currency_minor_unit must be None "
                "when budget_limit_minor_units is None"
            )
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "subtask_id": self.subtask_id,
            "task_kind": self.task_kind,
            "harness_contract_version": self.harness_contract_version,
            "input": _json_clone("input", self.input),
            "acceptance_criteria": list(self.acceptance_criteria),
            "verifier": self.verifier.to_dict(),
            "dependencies": list(self.dependencies),
            "deadline_unix_s": self.deadline_unix_s,
            "budget_limit_minor_units": self.budget_limit_minor_units,
            "budget_currency": self.budget_currency,
            "budget_currency_minor_unit": self.budget_currency_minor_unit,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SubtaskContract":
        required = (
            "task_id",
            "subtask_id",
            "task_kind",
            "harness_contract_version",
            "input",
            "acceptance_criteria",
            "verifier",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            task_id=data["task_id"],
            subtask_id=data["subtask_id"],
            task_kind=data["task_kind"],
            harness_contract_version=data["harness_contract_version"],
            input=data["input"],
            acceptance_criteria=data["acceptance_criteria"],
            verifier=_load_nested(VerifierMetadata, data["verifier"], "SubtaskContract.verifier"),
            dependencies=data.get("dependencies", ()),
            deadline_unix_s=data.get("deadline_unix_s"),
            budget_limit_minor_units=data.get("budget_limit_minor_units"),
            budget_currency=data.get("budget_currency"),
            budget_currency_minor_unit=data.get("budget_currency_minor_unit"),
            schema_version=data["schema_version"],
        )


@dataclass(frozen=True)
class ScheduleDecision:
    """One scheduler placement decision with policy/estimator versions and evidence link."""

    SCHEMA_VERSION = SCHEDULE_DECISION_VERSION

    decision_id: str
    plan_id: str
    task_id: str
    subtask_id: str
    decision: str
    reason: str
    decided_at_unix_s: float
    policy_version: str
    estimator_version: str
    selected_endpoint_id: str | None = None
    lease_id: str | None = None
    score: float | None = None
    plan_evidence_fingerprint: str | None = None
    replan_round: int = 0
    schema_version: str = SCHEDULE_DECISION_VERSION

    def __post_init__(self) -> None:
        _require_text("decision_id", self.decision_id)
        _require_text("plan_id", self.plan_id)
        _require_text("task_id", self.task_id)
        _require_text("subtask_id", self.subtask_id)
        if self.decision not in SCHEDULE_DECISION_OUTCOMES:
            raise SchemaValidationError(
                f"decision must be one of {SCHEDULE_DECISION_OUTCOMES}; got {self.decision!r}"
            )
        _require_text("reason", self.reason)
        object.__setattr__(
            self,
            "decided_at_unix_s",
            _require_number("decided_at_unix_s", self.decided_at_unix_s, exclusive_minimum=0.0),
        )
        _require_text("policy_version", self.policy_version)
        _require_text("estimator_version", self.estimator_version)
        if self.decision == "scheduled":
            if self.selected_endpoint_id is None:
                raise SchemaValidationError(
                    "selected_endpoint_id is required when decision is 'scheduled'"
                )
            _require_text("selected_endpoint_id", self.selected_endpoint_id)
        elif self.selected_endpoint_id is not None:
            _require_text("selected_endpoint_id", self.selected_endpoint_id)
        if self.lease_id is not None:
            _require_text("lease_id", self.lease_id)
        if self.score is not None:
            object.__setattr__(
                self,
                "score",
                _require_number("score", self.score),
            )
        _require_optional_fingerprint(
            "plan_evidence_fingerprint", self.plan_evidence_fingerprint
        )
        _require_int("replan_round", self.replan_round, minimum=0)
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "plan_id": self.plan_id,
            "task_id": self.task_id,
            "subtask_id": self.subtask_id,
            "decision": self.decision,
            "reason": self.reason,
            "decided_at_unix_s": self.decided_at_unix_s,
            "policy_version": self.policy_version,
            "estimator_version": self.estimator_version,
            "selected_endpoint_id": self.selected_endpoint_id,
            "lease_id": self.lease_id,
            "score": self.score,
            "plan_evidence_fingerprint": self.plan_evidence_fingerprint,
            "replan_round": self.replan_round,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ScheduleDecision":
        required = (
            "decision_id",
            "plan_id",
            "task_id",
            "subtask_id",
            "decision",
            "reason",
            "decided_at_unix_s",
            "policy_version",
            "estimator_version",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            decision_id=data["decision_id"],
            plan_id=data["plan_id"],
            task_id=data["task_id"],
            subtask_id=data["subtask_id"],
            decision=data["decision"],
            reason=data["reason"],
            decided_at_unix_s=data["decided_at_unix_s"],
            policy_version=data["policy_version"],
            estimator_version=data["estimator_version"],
            selected_endpoint_id=data.get("selected_endpoint_id"),
            lease_id=data.get("lease_id"),
            score=data.get("score"),
            plan_evidence_fingerprint=data.get("plan_evidence_fingerprint"),
            replan_round=data.get("replan_round", 0),
            schema_version=data["schema_version"],
        )


def _as_decision_tuple(name: str, value: object) -> tuple[ScheduleDecision, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise SchemaValidationError(f"{name} must be a list or tuple of ScheduleDecision")
    items: list[ScheduleDecision] = []
    for item in value:
        if isinstance(item, ScheduleDecision):
            items.append(item)
        elif isinstance(item, Mapping):
            items.append(ScheduleDecision.from_dict(item))
        else:
            raise SchemaValidationError(
                f"{name} entries must be ScheduleDecision or mapping; got {type(item).__name__}"
            )
    decision_ids = [item.decision_id for item in items]
    if len(set(decision_ids)) != len(decision_ids):
        raise SchemaValidationError(f"{name} must not contain duplicate decision_id values")
    return tuple(items)


@dataclass(frozen=True)
class PlanEvidence:
    """Replayable planner evidence: decisions, budget/lease/approval links and limits."""

    SCHEMA_VERSION = PLAN_EVIDENCE_VERSION

    evidence_id: str
    plan_id: str
    plan_version: int
    policy_version: str
    estimator_version: str
    created_at_unix_s: float
    decisions: tuple[ScheduleDecision, ...] = ()
    budget_ledger_fingerprint: str | None = None
    lease_fingerprints: tuple[str, ...] = ()
    approval_fingerprints: tuple[str, ...] = ()
    replan_round: int = 0
    replan_limit: int = 0
    exploration_enabled: bool = False
    schema_version: str = PLAN_EVIDENCE_VERSION

    def __post_init__(self) -> None:
        _require_text("evidence_id", self.evidence_id)
        _require_text("plan_id", self.plan_id)
        _require_int("plan_version", self.plan_version, minimum=1)
        _require_text("policy_version", self.policy_version)
        _require_text("estimator_version", self.estimator_version)
        object.__setattr__(
            self,
            "created_at_unix_s",
            _require_number("created_at_unix_s", self.created_at_unix_s, exclusive_minimum=0.0),
        )
        object.__setattr__(
            self, "decisions", _as_decision_tuple("decisions", self.decisions)
        )
        _require_optional_fingerprint(
            "budget_ledger_fingerprint", self.budget_ledger_fingerprint
        )
        object.__setattr__(
            self,
            "lease_fingerprints",
            _as_fingerprint_tuple("lease_fingerprints", self.lease_fingerprints),
        )
        object.__setattr__(
            self,
            "approval_fingerprints",
            _as_fingerprint_tuple("approval_fingerprints", self.approval_fingerprints),
        )
        _require_int("replan_round", self.replan_round, minimum=0)
        _require_int("replan_limit", self.replan_limit, minimum=0)
        if self.replan_round > self.replan_limit:
            raise SchemaValidationError(
                f"replan_round ({self.replan_round}) must not exceed replan_limit "
                f"({self.replan_limit})"
            )
        _require_bool("exploration_enabled", self.exploration_enabled)
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "plan_id": self.plan_id,
            "plan_version": self.plan_version,
            "policy_version": self.policy_version,
            "estimator_version": self.estimator_version,
            "created_at_unix_s": self.created_at_unix_s,
            "decisions": [item.to_dict() for item in self.decisions],
            "budget_ledger_fingerprint": self.budget_ledger_fingerprint,
            "lease_fingerprints": list(self.lease_fingerprints),
            "approval_fingerprints": list(self.approval_fingerprints),
            "replan_round": self.replan_round,
            "replan_limit": self.replan_limit,
            "exploration_enabled": self.exploration_enabled,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PlanEvidence":
        required = (
            "evidence_id",
            "plan_id",
            "plan_version",
            "policy_version",
            "estimator_version",
            "created_at_unix_s",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            evidence_id=data["evidence_id"],
            plan_id=data["plan_id"],
            plan_version=data["plan_version"],
            policy_version=data["policy_version"],
            estimator_version=data["estimator_version"],
            created_at_unix_s=data["created_at_unix_s"],
            decisions=data.get("decisions", ()),
            budget_ledger_fingerprint=data.get("budget_ledger_fingerprint"),
            lease_fingerprints=data.get("lease_fingerprints", ()),
            approval_fingerprints=data.get("approval_fingerprints", ()),
            replan_round=data.get("replan_round", 0),
            replan_limit=data.get("replan_limit", 0),
            exploration_enabled=data.get("exploration_enabled", False),
            schema_version=data["schema_version"],
        )


@dataclass(frozen=True)
class ResourceLease:
    """Resource lease with a positive, strictly monotonic fencing token and expiry."""

    SCHEMA_VERSION = RESOURCE_LEASE_VERSION

    lease_id: str
    task_id: str
    holder_id: str
    resource_id: str
    fencing_token: int
    acquired_at_unix_s: float
    expires_at_unix_s: float
    schema_version: str = RESOURCE_LEASE_VERSION

    def __post_init__(self) -> None:
        _require_text("lease_id", self.lease_id)
        _require_text("task_id", self.task_id)
        _require_text("holder_id", self.holder_id)
        _require_text("resource_id", self.resource_id)
        _require_int("fencing_token", self.fencing_token, minimum=1)
        object.__setattr__(
            self,
            "acquired_at_unix_s",
            _require_number("acquired_at_unix_s", self.acquired_at_unix_s, exclusive_minimum=0.0),
        )
        object.__setattr__(
            self,
            "expires_at_unix_s",
            _require_number("expires_at_unix_s", self.expires_at_unix_s, exclusive_minimum=0.0),
        )
        if self.expires_at_unix_s <= self.acquired_at_unix_s:
            raise SchemaValidationError(
                "expires_at_unix_s must be greater than acquired_at_unix_s"
            )
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def is_expired(self, now_unix_s: float) -> bool:
        now = _require_number("now_unix_s", now_unix_s, minimum=0.0)
        return now >= self.expires_at_unix_s

    def ensure_supersedes(self, previous: "ResourceLease") -> None:
        if not isinstance(previous, ResourceLease):
            raise SchemaValidationError("previous must be a ResourceLease")
        if previous.resource_id != self.resource_id:
            raise LeaseFencingError(
                "fencing tokens are only comparable for the same resource_id"
            )
        assert_fencing_token_monotonic(previous.fencing_token, self.fencing_token)

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "task_id": self.task_id,
            "holder_id": self.holder_id,
            "resource_id": self.resource_id,
            "fencing_token": self.fencing_token,
            "acquired_at_unix_s": self.acquired_at_unix_s,
            "expires_at_unix_s": self.expires_at_unix_s,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ResourceLease":
        required = (
            "lease_id",
            "task_id",
            "holder_id",
            "resource_id",
            "fencing_token",
            "acquired_at_unix_s",
            "expires_at_unix_s",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            lease_id=data["lease_id"],
            task_id=data["task_id"],
            holder_id=data["holder_id"],
            resource_id=data["resource_id"],
            fencing_token=data["fencing_token"],
            acquired_at_unix_s=data["acquired_at_unix_s"],
            expires_at_unix_s=data["expires_at_unix_s"],
            schema_version=data["schema_version"],
        )


@dataclass(frozen=True)
class BudgetLedger:
    """Task budget ledger in explicit minor units/currency with non-negative amounts."""

    SCHEMA_VERSION = BUDGET_LEDGER_VERSION

    ledger_id: str
    task_id: str
    currency: str
    currency_minor_unit: int
    limit_minor_units: int
    reserved_minor_units: int = 0
    spent_minor_units: int = 0
    updated_at_unix_s: float | None = None
    schema_version: str = BUDGET_LEDGER_VERSION

    def __post_init__(self) -> None:
        _require_text("ledger_id", self.ledger_id)
        _require_text("task_id", self.task_id)
        _require_currency("currency", self.currency)
        _require_minor_unit("currency_minor_unit", self.currency_minor_unit)
        _require_int("limit_minor_units", self.limit_minor_units, minimum=0)
        _require_int("reserved_minor_units", self.reserved_minor_units, minimum=0)
        _require_int("spent_minor_units", self.spent_minor_units, minimum=0)
        if self.reserved_minor_units + self.spent_minor_units > self.limit_minor_units:
            raise SchemaValidationError(
                "reserved_minor_units + spent_minor_units must not exceed limit_minor_units"
            )
        if self.updated_at_unix_s is not None:
            object.__setattr__(
                self,
                "updated_at_unix_s",
                _require_number(
                    "updated_at_unix_s", self.updated_at_unix_s, exclusive_minimum=0.0
                ),
            )
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    @property
    def available_minor_units(self) -> int:
        return (
            self.limit_minor_units - self.reserved_minor_units - self.spent_minor_units
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "ledger_id": self.ledger_id,
            "task_id": self.task_id,
            "currency": self.currency,
            "currency_minor_unit": self.currency_minor_unit,
            "limit_minor_units": self.limit_minor_units,
            "reserved_minor_units": self.reserved_minor_units,
            "spent_minor_units": self.spent_minor_units,
            "updated_at_unix_s": self.updated_at_unix_s,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BudgetLedger":
        required = (
            "ledger_id",
            "task_id",
            "currency",
            "currency_minor_unit",
            "limit_minor_units",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            ledger_id=data["ledger_id"],
            task_id=data["task_id"],
            currency=data["currency"],
            currency_minor_unit=data["currency_minor_unit"],
            limit_minor_units=data["limit_minor_units"],
            reserved_minor_units=data.get("reserved_minor_units", 0),
            spent_minor_units=data.get("spent_minor_units", 0),
            updated_at_unix_s=data.get("updated_at_unix_s"),
            schema_version=data["schema_version"],
        )


@dataclass(frozen=True)
class ApprovalEvent:
    """Immutable approval-state event; chains by fingerprint for audit/replay."""

    SCHEMA_VERSION = APPROVAL_EVENT_VERSION

    approval_id: str
    task_id: str
    seq: int
    state: str
    actor_id: str
    action_fingerprint: str
    occurred_at_unix_s: float
    reason: str
    previous_event_fingerprint: str | None = None
    schema_version: str = APPROVAL_EVENT_VERSION

    def __post_init__(self) -> None:
        _require_text("approval_id", self.approval_id)
        _require_text("task_id", self.task_id)
        _require_int("seq", self.seq, minimum=0)
        if self.state not in APPROVAL_STATES:
            raise SchemaValidationError(
                f"state must be one of {APPROVAL_STATES}; got {self.state!r}"
            )
        _require_text("actor_id", self.actor_id)
        _require_fingerprint("action_fingerprint", self.action_fingerprint)
        object.__setattr__(
            self,
            "occurred_at_unix_s",
            _require_number(
                "occurred_at_unix_s", self.occurred_at_unix_s, exclusive_minimum=0.0
            ),
        )
        _require_text("reason", self.reason)
        _require_optional_fingerprint(
            "previous_event_fingerprint", self.previous_event_fingerprint
        )
        if self.schema_version != self.SCHEMA_VERSION:
            raise SchemaVersionError(
                f"unsupported schema_version {self.schema_version!r}; "
                f"expected {self.SCHEMA_VERSION!r}"
            )

    def follows(self, previous: "ApprovalEvent") -> None:
        """Validate chain order, predecessor fingerprint and allowed state transition."""
        if not isinstance(previous, ApprovalEvent):
            raise SchemaValidationError("previous must be an ApprovalEvent")
        if previous.approval_id != self.approval_id:
            raise ApprovalAuditError("approval_id must match the predecessor event")
        if self.seq != previous.seq + 1:
            raise ApprovalAuditError(
                f"seq must increment by 1: previous={previous.seq}, new={self.seq}"
            )
        if self.previous_event_fingerprint != previous.fingerprint:
            raise ApprovalAuditError(
                "previous_event_fingerprint must equal the predecessor event fingerprint"
            )
        allowed = APPROVAL_TRANSITIONS.get(previous.state, ())
        if self.state not in allowed:
            raise ApprovalAuditError(
                f"invalid approval state transition: {previous.state!r} -> {self.state!r}"
            )

    def authorizes(self, action_fingerprint: str) -> bool:
        """True only for an approved event bound to this exact action fingerprint."""
        _require_fingerprint("action_fingerprint", action_fingerprint)
        return self.state == "approved" and self.action_fingerprint == action_fingerprint

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_id": self.approval_id,
            "task_id": self.task_id,
            "seq": self.seq,
            "state": self.state,
            "actor_id": self.actor_id,
            "action_fingerprint": self.action_fingerprint,
            "occurred_at_unix_s": self.occurred_at_unix_s,
            "reason": self.reason,
            "previous_event_fingerprint": self.previous_event_fingerprint,
            "schema_version": self.schema_version,
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ApprovalEvent":
        required = (
            "approval_id",
            "task_id",
            "seq",
            "state",
            "actor_id",
            "action_fingerprint",
            "occurred_at_unix_s",
            "reason",
            "schema_version",
        )
        _prepare_from_dict(cls, data, required)
        _check_wire_version(cls, data, cls.SCHEMA_VERSION)
        return cls(
            approval_id=data["approval_id"],
            task_id=data["task_id"],
            seq=data["seq"],
            state=data["state"],
            actor_id=data["actor_id"],
            action_fingerprint=data["action_fingerprint"],
            occurred_at_unix_s=data["occurred_at_unix_s"],
            reason=data["reason"],
            previous_event_fingerprint=data.get("previous_event_fingerprint"),
            schema_version=data["schema_version"],
        )


__all__ = [
    "APPROVAL_EVENT_VERSION",
    "APPROVAL_STATES",
    "APPROVAL_TRANSITIONS",
    "BUDGET_LEDGER_VERSION",
    "ENDPOINT_RESOURCE_PROFILE_VERSION",
    "HARNESS_CONTRACT_VERSION",
    "PLAN_EVIDENCE_VERSION",
    "RESOURCE_LEASE_VERSION",
    "SCHEMA_VERSIONS",
    "SCHEDULE_DECISION_OUTCOMES",
    "SCHEDULE_DECISION_VERSION",
    "SUBTASK_CONTRACT_VERSION",
    "VERIFIER_KINDS",
    "ApprovalAuditError",
    "ApprovalEvent",
    "BudgetLedger",
    "EndpointResourceProfile",
    "FingerprintMismatchError",
    "LeaseFencingError",
    "MissingFieldError",
    "PlanEvidence",
    "ResourceLease",
    "ScheduleDecision",
    "SchemaError",
    "SchemaValidationError",
    "SchemaVersionError",
    "SubtaskContract",
    "UnknownFieldError",
    "VerifierMetadata",
    "assert_fencing_token_monotonic",
    "canonical_json",
    "compute_fingerprint",
    "verify_fingerprint",
]
