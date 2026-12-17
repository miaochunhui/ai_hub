"""AIHub control-plane P1 scheduler (stdlib + harness_contract + P1 schemas only).

This module implements the deterministic baseline scheduler surface described by
the P1 control-plane integration note:

* ``compile_subtask_dag(subtasks)``: validate dependencies, detect cycles, return a
  deterministic topological order plus graph/input digests.
* ``capability_matching(...)`` / ``match_capabilities(...)``: match required
  capability tags against a descriptor's ``scheduler_view`` only (logical
  ``harness_id`` bound to endpoint resource profiles).
* ``hard_filter_endpoints(subtask, profiles, descriptors, now, ...)``: fail-closed
  hard filter over descriptor scheduler view + endpoint resource profile + caller
  supplied endpoint state / requirements; records explicit rejection reasons per
  candidate.
* ``schedule_baseline(...)``: deterministic baseline policies
  (``capability_greedy`` and ``round_robin``) with per-endpoint capacity limits and
  dependency ordering.  The baseline does not claim makespan optimality; it only
  records the deterministic heuristic it applied (``ESTIMATOR_VERSION``).
* ``ScheduleDecision`` records and ``PlanEvidence`` with candidate/rejection
  details, graph digest and input digest embedded in each deterministic JSON
  decision ``reason`` (the frozen ``ScheduleDecision``/``PlanEvidence`` schemas
  have no dedicated field for those details).
* TaskEnvelope-like ``DispatchPlan`` records with deterministic attempt task ids
  (``<subtask_id>:a<attempt_no>``) and idempotency keys.

Layering: only the Python standard library, :mod:`aihub_control_plane.schemas` and
the scheduler-facing types/functions from ``harness_contract`` are imported.  This
module never imports ``aihub_adapters``, ``openhands``, provider SDKs or spawns a
harness CLI.  ``backend``, ``implementation_digest`` and ``notes`` are audit-only:
they are covered by descriptor snapshot digests in evidence but are never hard
filter predicates.
"""
from __future__ import annotations

import heapq
import json
import math
import pathlib
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .schemas import (
    HARNESS_CONTRACT_VERSION,
    EndpointResourceProfile,
    PlanEvidence,
    ScheduleDecision,
    SubtaskContract,
    canonical_json,
    compute_fingerprint,
)

# harness_contract lives in the sibling ops/aihub-harness-contract directory.
# Only its scheduler-facing data types and replacement check are used.
_HARNESS_CONTRACT_ROOT = pathlib.Path(__file__).resolve().parents[2] / "aihub-harness-contract"
if str(_HARNESS_CONTRACT_ROOT) not in sys.path:
    sys.path.insert(0, str(_HARNESS_CONTRACT_ROOT))

from harness_contract import (  # noqa: E402  (path bootstrap above)
    ContractViolation,
    HARNESS_CONTRACT_VERSION as _CONTRACT_HARNESS_VERSION,
    HarnessDescriptor,
    TaskEnvelope,
    assert_replacement_compatible,
)

if _CONTRACT_HARNESS_VERSION != HARNESS_CONTRACT_VERSION:
    raise RuntimeError(
        "harness_contract HARNESS_CONTRACT_VERSION disagrees with control-plane schemas: "
        f"{_CONTRACT_HARNESS_VERSION!r} != {HARNESS_CONTRACT_VERSION!r}"
    )

SCHEDULER_SCHEMA_VERSION = "aihub.control_plane.scheduler.v1"
SCHEDULER_RESULT_SCHEMA_VERSION = "aihub.control_plane.schedule_result.v1"
DECISION_REASON_SCHEMA_VERSION = "aihub.scheduler.decision_reason.v1"
DAG_DIGEST_VERSION = "aihub.subtask_dag.v1"
INPUT_DIGEST_VERSION = "aihub.subtask_inputs.v1"
IDEMPOTENCY_KEY_VERSION = "aihub.idempotency.v1"
ESTIMATOR_VERSION = "aihub.scheduler.baseline_estimator.v1"

POLICY_CAPABILITY_GREEDY = "capability_greedy"
POLICY_ROUND_ROBIN = "round_robin"
POLICY_VERSIONS: dict[str, str] = {
    POLICY_CAPABILITY_GREEDY: "aihub.scheduler.capability_greedy.v1",
    POLICY_ROUND_ROBIN: "aihub.scheduler.round_robin.v1",
}
SUPPORTED_POLICIES = tuple(sorted(POLICY_VERSIONS))

# Machine-readable hard-filter rejection / decision reason codes.
REASON_CONTRACT_VERSION_MISMATCH = "contract_version_mismatch"
REASON_TASK_KIND_UNSUPPORTED = "task_kind_unsupported"
REASON_MISSING_TASK_KIND = "missing_task_kind"
REASON_UNKNOWN_CAPABILITY_TAG = "unknown_capability_tag"
REASON_MISSING_CAPABILITY_TAGS = "missing_capability_tags"
REASON_INPUT_SCHEMA_MISMATCH = "input_schema_mismatch"
REASON_OUTPUT_SCHEMA_MISMATCH = "output_schema_mismatch"
REASON_PROFILE_DISABLED = "profile_disabled"
REASON_PROFILE_UNHEALTHY = "profile_unhealthy"
REASON_ISOLATION_CLASS_MISMATCH = "isolation_class_mismatch"
REASON_RESOURCE_CONSTRAINT_UNMET = "resource_constraint_unmet"
REASON_UNKNOWN_RESOURCE_CONSTRAINT = "unknown_resource_constraint"
REASON_MAX_CONCURRENCY_EXHAUSTED = "max_concurrency_exhausted"
REASON_MISSING_BUDGET = "missing_budget"
REASON_NON_POSITIVE_BUDGET = "non_positive_budget"
REASON_BUDGET_CURRENCY_MISMATCH = "budget_currency_mismatch"
REASON_BUDGET_CURRENCY_UNSUPPORTED = "budget_currency_unsupported"
REASON_BUDGET_MINOR_UNIT_MISMATCH = "budget_minor_unit_mismatch"
REASON_DEADLINE_EXPIRED = "deadline_expired"
REASON_DEADLINE_INFEASIBLE = "deadline_infeasible"
REASON_MISSING_DEADLINE = "missing_deadline"
REASON_MISSING_ACCEPTANCE_CRITERIA = "missing_acceptance_criteria"
REASON_MISSING_VERIFIER = "missing_verifier"
REASON_HARNESS_DESCRIPTOR_MISSING = "harness_descriptor_missing"
REASON_REPLACEMENT_INCOMPATIBLE = "replacement_incompatible"
REASON_DEPENDENCY_UNRESOLVED = "dependency_unresolved"
REASON_NO_CANDIDATES = "no_candidates"
REASON_NO_ELIGIBLE_ENDPOINT = "no_eligible_endpoint"

CAPACITY_REJECTION_CODES = frozenset({REASON_MAX_CONCURRENCY_EXHAUSTED})

SUPPORTED_RESOURCE_CONSTRAINTS = (
    "isolation_class",
    "network_egress",
    "workspace_locality",
    "required_profile_tags",
)
RESOURCE_CONSTRAINT_FIELDS = (
    "required_capability_tags",
    "input_schema",
    "output_schema",
    "isolation_class",
    "resource_constraints",
    "require_budget_cap",
    "require_deadline",
    "min_duration_s",
)


class SchedulerError(ValueError):
    """Base class for scheduler validation/contract errors."""


class DAGCompileError(SchedulerError):
    """Raised when the subtask DAG cannot be compiled."""


class DuplicateSubtaskError(DAGCompileError):
    def __init__(self, duplicate_ids: Iterable[str]) -> None:
        self.duplicate_ids = tuple(sorted(str(item) for item in duplicate_ids))
        super().__init__(
            "duplicate subtask_id(s) in DAG: " + ", ".join(repr(i) for i in self.duplicate_ids)
        )


class UnknownDependencyError(DAGCompileError):
    def __init__(self, missing_by_subtask: Mapping[str, Iterable[str]]) -> None:
        self.missing_dependencies = {
            str(key): tuple(sorted(str(dep) for dep in deps))
            for key, deps in missing_by_subtask.items()
        }
        rendered = "; ".join(
            f"{key!r} -> {list(deps)!r}"
            for key, deps in sorted(self.missing_dependencies.items())
        )
        super().__init__(f"unknown dependency reference(s): {rendered}")


class CyclicDAGError(DAGCompileError):
    def __init__(self, cycle: Iterable[str]) -> None:
        self.cycle = tuple(cycle)
        super().__init__("dependency cycle detected: " + " -> ".join(self.cycle))


class SchedulingContractError(SchedulerError):
    """Raised for malformed scheduler inputs/requirements (caller contract error)."""


def _require_nonempty_text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SchedulingContractError(f"{name} must be a non-empty string")
    return value


def _require_int(name: str, value: Any, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise SchedulingContractError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise SchedulingContractError(f"{name} must be >= {minimum}")
    return value


def _require_finite_number(
    name: str,
    value: Any,
    *,
    minimum: float | None = None,
    exclusive_minimum: float | None = None,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SchedulingContractError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise SchedulingContractError(f"{name} must be finite")
    if minimum is not None and number < minimum:
        raise SchedulingContractError(f"{name} must be >= {minimum}")
    if exclusive_minimum is not None and number <= exclusive_minimum:
        raise SchedulingContractError(f"{name} must be > {exclusive_minimum}")
    return number


def _clone_json(value: Any) -> Any:
    return json.loads(canonical_json(value))


def _normalize_text_sequence(name: str, value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, (str, bytes, Mapping)):
        raise SchedulingContractError(f"{name} must be a sequence of strings")
    try:
        items = tuple(value)
    except TypeError:
        raise SchedulingContractError(f"{name} must be a sequence of strings") from None
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise SchedulingContractError(f"{name} must contain non-empty strings")
    return tuple(sorted(set(items)))


@dataclass(frozen=True)
class EndpointState:
    """Scheduler-visible runtime state of an endpoint/profile (not in the frozen profile).

    ``enabled``/``healthy`` are hard-filter predicates; ``active_runs`` consumes
    ``profile.max_concurrency`` capacity; ``attributes`` may advertise resource
    facts such as ``isolation_class``/``network_egress``/``workspace_locality``.
    """

    enabled: bool = True
    healthy: bool = True
    active_runs: int = 0
    attributes: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("enabled", "healthy"):
            if not isinstance(getattr(self, name), bool):
                raise SchedulingContractError(f"EndpointState.{name} must be a bool")
        _require_int("EndpointState.active_runs", self.active_runs, minimum=0)
        if not isinstance(self.attributes, Mapping):
            raise SchedulingContractError("EndpointState.attributes must be a mapping")
        normalized: dict[str, str] = {}
        for key, value in self.attributes.items():
            if not isinstance(key, str) or not key.strip():
                raise SchedulingContractError("EndpointState.attributes keys must be non-empty strings")
            if not isinstance(value, str) or not value.strip():
                raise SchedulingContractError("EndpointState.attributes values must be non-empty strings")
            normalized[key] = value
        object.__setattr__(self, "attributes", normalized)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "EndpointState":
        if not isinstance(data, Mapping):
            raise SchedulingContractError("EndpointState.from_mapping requires a mapping")
        allowed = {"enabled", "healthy", "active_runs", "attributes"}
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise SchedulingContractError(f"EndpointState: unknown field(s): {unknown!r}")
        return cls(**{key: data[key] for key in data})

    def to_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "healthy": self.healthy,
            "active_runs": self.active_runs,
            "attributes": dict(self.attributes),
        }


def _coerce_endpoint_state(value: Any) -> EndpointState:
    if isinstance(value, EndpointState):
        return value
    if isinstance(value, Mapping):
        return EndpointState.from_mapping(value)
    raise SchedulingContractError("endpoint state must be an EndpointState or mapping")


@dataclass(frozen=True)
class SchedulingRequirements:
    """Extra fail-closed requirements applied to subtask placement.

    The frozen :class:`SubtaskContract` schema has no capability/isolation/schema
    requirement fields; callers pass them here (or attach same-named attributes to
    a planner-specific subtask-like object).  Unknown resource constraint keys are
    kept and rejected fail-closed per candidate.
    """

    required_capability_tags: tuple[str, ...] = ()
    input_schema: str | None = None
    output_schema: str | None = None
    isolation_class: str | None = None
    resource_constraints: Mapping[str, Any] = field(default_factory=dict)
    require_budget_cap: bool = False
    require_deadline: bool = False
    min_duration_s: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "required_capability_tags",
            _normalize_text_sequence("required_capability_tags", self.required_capability_tags),
        )
        for name in ("input_schema", "output_schema", "isolation_class"):
            value = getattr(self, name)
            if value is not None:
                _require_nonempty_text(name, value)
        if not isinstance(self.resource_constraints, Mapping):
            raise SchedulingContractError("resource_constraints must be a mapping")
        constraints: dict[str, Any] = {}
        for key, value in self.resource_constraints.items():
            if not isinstance(key, str) or not key.strip():
                raise SchedulingContractError("resource_constraints keys must be non-empty strings")
            if key == "required_profile_tags":
                constraints[key] = _normalize_text_sequence(
                    "resource_constraints.required_profile_tags", value
                )
            elif key in ("isolation_class", "network_egress", "workspace_locality"):
                _require_nonempty_text(f"resource_constraints.{key}", value)
                constraints[key] = value
            else:
                try:
                    constraints[key] = _clone_json(value)
                except (TypeError, ValueError):
                    raise SchedulingContractError(
                        f"resource_constraints.{key} must be JSON-serializable"
                    ) from None
        object.__setattr__(self, "resource_constraints", constraints)
        if not isinstance(self.require_budget_cap, bool):
            raise SchedulingContractError("require_budget_cap must be a bool")
        if not isinstance(self.require_deadline, bool):
            raise SchedulingContractError("require_deadline must be a bool")
        object.__setattr__(
            self,
            "min_duration_s",
            _require_finite_number("min_duration_s", self.min_duration_s, minimum=0.0),
        )

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "SchedulingRequirements":
        if not isinstance(data, Mapping):
            raise SchedulingContractError("SchedulingRequirements.from_mapping requires a mapping")
        unknown = sorted(set(data) - set(RESOURCE_CONSTRAINT_FIELDS))
        if unknown:
            raise SchedulingContractError(
                f"SchedulingRequirements: unknown field(s): {unknown!r}"
            )
        return cls(**{key: data[key] for key in data})

    def to_dict(self) -> dict[str, Any]:
        constraints = {}
        for key in sorted(self.resource_constraints):
            value = self.resource_constraints[key]
            if isinstance(value, tuple):
                value = list(value)
            constraints[key] = value
        return {
            "required_capability_tags": list(self.required_capability_tags),
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "isolation_class": self.isolation_class,
            "resource_constraints": constraints,
            "require_budget_cap": self.require_budget_cap,
            "require_deadline": self.require_deadline,
            "min_duration_s": self.min_duration_s,
        }


def _coerce_requirements(value: Any) -> SchedulingRequirements:
    if value is None:
        return SchedulingRequirements()
    if isinstance(value, SchedulingRequirements):
        return value
    if isinstance(value, Mapping):
        return SchedulingRequirements.from_mapping(value)
    raise SchedulingContractError(
        "requirements must be None, SchedulingRequirements, or a mapping"
    )


def _requirements_from_subtask(subtask: Any) -> SchedulingRequirements:
    """Read optional planner-extended requirement attributes from a subtask object."""
    kwargs: dict[str, Any] = {}
    for name in (
        "required_capability_tags",
        "input_schema",
        "output_schema",
        "resource_constraints",
        "min_duration_s",
        "require_budget_cap",
        "require_deadline",
    ):
        if hasattr(subtask, name):
            value = getattr(subtask, name)
            if value is not None:
                kwargs[name] = value
    isolation: Any = None
    seen_isolation = False
    for name in ("isolation_class", "required_isolation_class"):
        if hasattr(subtask, name):
            value = getattr(subtask, name)
            if value is not None:
                if seen_isolation and isolation != value:
                    raise SchedulingContractError(
                        f"conflicting isolation requirements on subtask: {isolation!r} vs {value!r}"
                    )
                isolation = value
                seen_isolation = True
    if seen_isolation:
        kwargs["isolation_class"] = isolation
    return SchedulingRequirements(**kwargs) if kwargs else SchedulingRequirements()


def _merge_requirements(
    explicit: SchedulingRequirements, attr: SchedulingRequirements
) -> SchedulingRequirements:
    def merge_text(name: str, left: str | None, right: str | None) -> str | None:
        if left is not None and right is not None and left != right:
            raise SchedulingContractError(
                f"conflicting {name}: requirements={left!r} vs subtask={right!r}"
            )
        return left if left is not None else right

    constraints: dict[str, Any] = dict(explicit.resource_constraints)
    for key, value in attr.resource_constraints.items():
        if key in constraints and constraints[key] != value:
            raise SchedulingContractError(f"conflicting resource constraint {key!r}")
        constraints[key] = value
    return SchedulingRequirements(
        required_capability_tags=tuple(
            sorted(
                set(explicit.required_capability_tags)
                | set(attr.required_capability_tags)
            )
        ),
        input_schema=merge_text("input_schema", explicit.input_schema, attr.input_schema),
        output_schema=merge_text("output_schema", explicit.output_schema, attr.output_schema),
        isolation_class=merge_text("isolation_class", explicit.isolation_class, attr.isolation_class),
        resource_constraints=constraints,
        require_budget_cap=explicit.require_budget_cap or attr.require_budget_cap,
        require_deadline=explicit.require_deadline or attr.require_deadline,
        min_duration_s=max(explicit.min_duration_s, attr.min_duration_s),
    )


def _effective_requirements(subtask: Any, explicit: Any) -> SchedulingRequirements:
    return _merge_requirements(_coerce_requirements(explicit), _requirements_from_subtask(subtask))


@dataclass(frozen=True)
class RejectionReason:
    """One explicit per-candidate hard-filter rejection reason."""

    code: str
    message: str

    def __post_init__(self) -> None:
        _require_nonempty_text("RejectionReason.code", self.code)
        _require_nonempty_text("RejectionReason.message", self.message)

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class CapabilityMatch:
    """Capability matching result for one descriptor (scheduler view only)."""

    harness_id: str
    required_capability_tags: tuple[str, ...] = ()
    matched_capability_tags: tuple[str, ...] = ()
    missing_capability_tags: tuple[str, ...] = ()
    unknown_capability_tags: tuple[str, ...] = ()

    @property
    def compatible(self) -> bool:
        return not self.missing_capability_tags and not self.unknown_capability_tags

    def to_dict(self) -> dict[str, Any]:
        return {
            "harness_id": self.harness_id,
            "required_capability_tags": list(self.required_capability_tags),
            "matched_capability_tags": list(self.matched_capability_tags),
            "missing_capability_tags": list(self.missing_capability_tags),
            "unknown_capability_tags": list(self.unknown_capability_tags),
            "compatible": self.compatible,
        }


@dataclass(frozen=True)
class _SchedulerView:
    harness_id: str
    task_kinds: tuple[str, ...]
    capability_tags: tuple[str, ...]
    input_schema: str
    output_schema: str


def _scheduler_view(descriptor: Any) -> _SchedulerView:
    """Extract the descriptor fields the scheduler is allowed to select on."""
    view = getattr(descriptor, "scheduler_view", None)
    if view is not None:
        try:
            harness_id, task_kinds, capability_tags, input_schema, output_schema = view
        except (TypeError, ValueError):
            raise SchedulingContractError(
                "descriptor.scheduler_view must be a 5-tuple of scheduler fields"
            ) from None
    else:
        harness_id = getattr(descriptor, "harness_id", None)
        task_kinds = getattr(descriptor, "task_kinds", None)
        capability_tags = getattr(descriptor, "capability_tags", ())
        input_schema = getattr(descriptor, "input_schema", None)
        output_schema = getattr(descriptor, "output_schema", None)
    _require_nonempty_text("descriptor.harness_id", harness_id)
    _require_nonempty_text("descriptor.input_schema", input_schema)
    _require_nonempty_text("descriptor.output_schema", output_schema)
    if not isinstance(task_kinds, (list, tuple)) or not task_kinds:
        raise SchedulingContractError("descriptor.task_kinds must be a non-empty sequence")
    if not isinstance(capability_tags, (list, tuple)):
        raise SchedulingContractError("descriptor.capability_tags must be a sequence")
    for item in tuple(task_kinds) + tuple(capability_tags):
        if not isinstance(item, str) or not item.strip():
            raise SchedulingContractError("descriptor task_kinds/capability_tags must be strings")
    return _SchedulerView(
        harness_id=harness_id,
        task_kinds=tuple(task_kinds),
        capability_tags=tuple(capability_tags),
        input_schema=input_schema,
        output_schema=output_schema,
    )


def descriptor_snapshot_digest(descriptor: Any) -> str:
    """Audit digest over the full descriptor (including backend/implementation_digest)."""
    return compute_fingerprint(
        {
            "harness_id": getattr(descriptor, "harness_id", ""),
            "backend": getattr(descriptor, "backend", ""),
            "contract_version": getattr(descriptor, "contract_version", ""),
            "task_kinds": list(getattr(descriptor, "task_kinds", ())),
            "input_schema": getattr(descriptor, "input_schema", ""),
            "output_schema": getattr(descriptor, "output_schema", ""),
            "capability_tags": list(getattr(descriptor, "capability_tags", ())),
            "implementation_digest": getattr(descriptor, "implementation_digest", ""),
            "notes": getattr(descriptor, "notes", ""),
        }
    )


def _profile_fingerprint(profile: Any) -> str:
    pointer = getattr(profile, "fingerprint", None)
    if isinstance(pointer, str) and pointer:
        return pointer
    to_dict = getattr(profile, "to_dict", None)
    if callable(to_dict):
        return compute_fingerprint(to_dict())
    raise SchedulingContractError("profile must expose a fingerprint or to_dict()")


def _validate_descriptor(descriptor: Any) -> None:
    if not isinstance(getattr(descriptor, "harness_id", None), str) or not descriptor.harness_id.strip():
        raise SchedulingContractError("descriptor must have a non-empty harness_id")
    contract_version = getattr(descriptor, "contract_version", None)
    if not isinstance(contract_version, str):
        raise SchedulingContractError("descriptor must have a string contract_version")
    _scheduler_view(descriptor)


def build_descriptor_index(descriptors: Any) -> dict[str, Any]:
    """Index descriptors by logical harness_id, independent of input order."""
    index: dict[str, Any] = {}
    if descriptors is None:
        return index
    if isinstance(descriptors, Mapping):
        for key, descriptor in descriptors.items():
            if not isinstance(key, str) or not key.strip():
                raise SchedulingContractError("descriptor mapping keys must be non-empty strings")
            _validate_descriptor(descriptor)
            if descriptor.harness_id != key:
                raise SchedulingContractError(
                    f"descriptor mapping key {key!r} != descriptor.harness_id {descriptor.harness_id!r}"
                )
            index[key] = descriptor
    elif isinstance(descriptors, (str, bytes)):
        raise SchedulingContractError("descriptors must be a mapping or sequence")
    else:
        try:
            items = list(descriptors)
        except TypeError:
            raise SchedulingContractError("descriptors must be a mapping or sequence") from None
        for descriptor in items:
            _validate_descriptor(descriptor)
            harness_id = descriptor.harness_id
            existing = index.get(harness_id)
            if existing is not None:
                if descriptor_snapshot_digest(existing) != descriptor_snapshot_digest(descriptor):
                    raise SchedulingContractError(
                        f"conflicting descriptors for logical harness_id {harness_id!r}"
                    )
                continue
            index[harness_id] = descriptor
    return {key: index[key] for key in sorted(index)}


def _validate_profile(profile: Any) -> None:
    for name in ("profile_id", "endpoint_id", "harness_id", "currency", "harness_contract_version"):
        _require_nonempty_text(f"profile.{name}", getattr(profile, name, None))
    _require_int("profile.max_concurrency", getattr(profile, "max_concurrency", None), minimum=1)
    _require_int(
        "profile.cost_per_run_minor_units",
        getattr(profile, "cost_per_run_minor_units", 0),
        minimum=0,
    )
    currency_minor_unit = getattr(profile, "currency_minor_unit", None)
    _require_int("profile.currency_minor_unit", currency_minor_unit, minimum=0)
    if currency_minor_unit > 6:
        raise SchedulingContractError("profile.currency_minor_unit must be <= 6")
    tags = getattr(profile, "capability_tags", ())
    if isinstance(tags, (str, bytes, Mapping)):
        raise SchedulingContractError("profile.capability_tags must be a sequence of strings")
    for tag in tuple(tags):
        if not isinstance(tag, str) or not tag.strip():
            raise SchedulingContractError("profile.capability_tags must contain non-empty strings")
    _profile_fingerprint(profile)


def build_profile_index(profiles: Any) -> dict[str, Any]:
    """Index profiles by profile_id; endpoint_id must be unique across profiles."""
    index: dict[str, Any] = {}
    if profiles is None:
        return index
    if isinstance(profiles, Mapping):
        for key, profile in profiles.items():
            if not isinstance(key, str) or not key.strip():
                raise SchedulingContractError("profile mapping keys must be non-empty strings")
            _validate_profile(profile)
            if profile.profile_id != key:
                raise SchedulingContractError(
                    f"profile mapping key {key!r} != profile.profile_id {profile.profile_id!r}"
                )
            if key in index:
                raise SchedulingContractError(f"duplicate profile_id {key!r}")
            index[key] = profile
    elif isinstance(profiles, (str, bytes)):
        raise SchedulingContractError("profiles must be a mapping or sequence")
    else:
        try:
            items = list(profiles)
        except TypeError:
            raise SchedulingContractError("profiles must be a mapping or sequence") from None
        for profile in items:
            _validate_profile(profile)
            profile_id = profile.profile_id
            if profile_id in index:
                raise SchedulingContractError(f"duplicate profile_id {profile_id!r}")
            index[profile_id] = profile
    seen_endpoints: dict[str, str] = {}
    for profile_id in sorted(index):
        endpoint_id = index[profile_id].endpoint_id
        if endpoint_id in seen_endpoints:
            raise SchedulingContractError(
                f"duplicate endpoint_id {endpoint_id!r} across profile_id(s) "
                f"{seen_endpoints[endpoint_id]!r} and {profile_id!r}"
            )
        seen_endpoints[endpoint_id] = profile_id
    return {key: index[key] for key in sorted(index)}


def _sorted_profiles(profile_index: Mapping[str, Any]) -> tuple[Any, ...]:
    return tuple(
        sorted(
            profile_index.values(),
            key=lambda profile: (profile.harness_id, profile.profile_id, profile.endpoint_id),
        )
    )


def descriptor_set_digest(descriptors: Any) -> str:
    index = build_descriptor_index(descriptors)
    return compute_fingerprint(
        {
            "digest_version": "aihub.descriptor_snapshot_set.v1",
            "descriptors": [
                {
                    "harness_id": harness_id,
                    "snapshot_digest": descriptor_snapshot_digest(index[harness_id]),
                }
                for harness_id in sorted(index)
            ],
        }
    )


def profile_set_digest(profiles: Any) -> str:
    index = build_profile_index(profiles)
    return compute_fingerprint(
        {
            "digest_version": "aihub.endpoint_profile_set.v1",
            "profiles": [
                {"profile_id": profile_id, "fingerprint": _profile_fingerprint(index[profile_id])}
                for profile_id in sorted(index)
            ],
        }
    )


def match_capabilities(
    descriptor: Any,
    required_capability_tags: Iterable[str] = (),
    *,
    tag_vocabulary: Iterable[str] | None = None,
) -> CapabilityMatch:
    """Match required tags against descriptor.scheduler_view only.

    When ``tag_vocabulary`` is supplied, required tags outside the vocabulary are
    reported as ``unknown_capability_tags`` (fail-closed) even if the descriptor
    happens to carry them.
    """
    view = _scheduler_view(descriptor)
    required = _normalize_text_sequence("required_capability_tags", required_capability_tags)
    vocabulary: frozenset[str] | None = None
    if tag_vocabulary is not None:
        vocabulary = frozenset(_normalize_text_sequence("tag_vocabulary", tag_vocabulary))
    unknown = tuple(
        tag for tag in required if vocabulary is not None and tag not in vocabulary
    )
    descriptor_tags = frozenset(view.capability_tags)
    unknown_set = set(unknown)
    matched = tuple(
        tag for tag in required if tag in descriptor_tags and tag not in unknown_set
    )
    missing = tuple(tag for tag in required if tag not in descriptor_tags)
    return CapabilityMatch(
        harness_id=view.harness_id,
        required_capability_tags=required,
        matched_capability_tags=matched,
        missing_capability_tags=missing,
        unknown_capability_tags=unknown,
    )


def capability_matching(
    descriptors: Any,
    required_capability_tags: Iterable[str] = (),
    *,
    tag_vocabulary: Iterable[str] | None = None,
    task_kind: str | None = None,
) -> tuple[CapabilityMatch, ...]:
    """Match every descriptor bound to a logical harness_id (scheduler view only)."""
    if task_kind is not None:
        _require_nonempty_text("task_kind", task_kind)
    index = build_descriptor_index(descriptors)
    results: list[CapabilityMatch] = []
    for harness_id in sorted(index):
        descriptor = index[harness_id]
        if task_kind is not None and task_kind not in _scheduler_view(descriptor).task_kinds:
            continue
        results.append(
            match_capabilities(
                descriptor,
                required_capability_tags,
                tag_vocabulary=tag_vocabulary,
            )
        )
    return tuple(results)


def verify_replacement_compatibility(
    old_descriptors: Any,
    new_descriptors: Any,
    *,
    profiles: Any = None,
) -> dict[str, bool]:
    """Check replacements through ``harness_contract.assert_replacement_compatible``.

    Returns ``{harness_id: True}`` for every compatible replacement.  Incompatible
    replacements raise :class:`harness_contract.ContractViolation` (or scheduler
    contract error for malformed snapshots).  When ``profiles`` is supplied, only
    harness_ids referenced by those profiles are checked, and a profile-bound
    harness that disappears from the new descriptor snapshot is rejected (removed
    harnesses fail closed).
    """
    old_index = build_descriptor_index(old_descriptors)
    new_index = build_descriptor_index(new_descriptors)
    restrict: set[str] | None = None
    if profiles is not None:
        profile_index = build_profile_index(profiles)
        restrict = {profile.harness_id for profile in profile_index.values()}
    checked: dict[str, bool] = {}
    for harness_id in sorted(set(old_index) & set(new_index)):
        if restrict is not None and harness_id not in restrict:
            continue
        assert_replacement_compatible(old_index[harness_id], new_index[harness_id])
        checked[harness_id] = True
    if restrict is not None:
        removed = sorted((restrict & set(old_index)) - set(new_index))
        if removed:
            raise ContractViolation(
                f"replacement snapshot removed profile-bound harness_id(s): {removed!r}"
            )
    return checked


@dataclass(frozen=True)
class CandidateFilterResult:
    """Hard-filter evaluation of one (profile, descriptor) candidate for a subtask."""

    subtask_id: str
    harness_id: str
    profile_id: str
    endpoint_id: str
    eligible: bool
    rejections: tuple[RejectionReason, ...] = ()
    matched_capability_tags: tuple[str, ...] = ()
    descriptor_snapshot_digest: str = ""
    profile_fingerprint: str = ""
    active_runs: int = 0
    max_concurrency: int = 0

    def __post_init__(self) -> None:
        if self.eligible and self.rejections:
            raise SchedulingContractError("eligible candidate must not carry rejection reasons")
        if not self.eligible and not self.rejections:
            raise SchedulingContractError("ineligible candidate must carry a rejection reason")

    @property
    def candidate_key(self) -> str:
        return f"{self.harness_id}|{self.profile_id}|{self.endpoint_id}"

    @property
    def rejection_codes(self) -> tuple[str, ...]:
        return tuple(reason.code for reason in self.rejections)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_key": self.candidate_key,
            "subtask_id": self.subtask_id,
            "harness_id": self.harness_id,
            "profile_id": self.profile_id,
            "endpoint_id": self.endpoint_id,
            "eligible": self.eligible,
            "rejections": [reason.to_dict() for reason in self.rejections],
            "rejection_codes": list(self.rejection_codes),
            "matched_capability_tags": list(self.matched_capability_tags),
            "descriptor_snapshot_digest": self.descriptor_snapshot_digest,
            "profile_fingerprint": self.profile_fingerprint,
            "active_runs": self.active_runs,
            "max_concurrency": self.max_concurrency,
        }


@dataclass(frozen=True)
class HardFilterResult:
    """All candidate outcomes of one hard-filter pass."""

    subtask_id: str
    candidates: tuple[CandidateFilterResult, ...] = ()
    requirements: SchedulingRequirements = field(default_factory=SchedulingRequirements)

    @property
    def eligible(self) -> tuple[CandidateFilterResult, ...]:
        return tuple(candidate for candidate in self.candidates if candidate.eligible)

    @property
    def rejected(self) -> tuple[CandidateFilterResult, ...]:
        return tuple(candidate for candidate in self.candidates if not candidate.eligible)

    @property
    def rejection_codes(self) -> dict[str, tuple[str, ...]]:
        return {
            candidate.candidate_key: candidate.rejection_codes
            for candidate in self.rejected
        }

    def rejection_codes_for_endpoint(self, endpoint_id: str) -> tuple[str, ...]:
        for candidate in self.candidates:
            if candidate.endpoint_id == endpoint_id:
                return candidate.rejection_codes
        raise SchedulingContractError(f"unknown endpoint_id {endpoint_id!r} in filter result")

    def to_dict(self) -> dict[str, Any]:
        return {
            "subtask_id": self.subtask_id,
            "requirements": self.requirements.to_dict(),
            "eligible_keys": [candidate.candidate_key for candidate in self.eligible],
            "rejection_codes": {
                key: list(codes) for key, codes in self.rejection_codes.items()
            },
            "candidates": [candidate.to_dict() for candidate in self.candidates],
        }


def _valid_acceptance_criteria(criteria: Any) -> bool:
    if isinstance(criteria, (str, bytes, Mapping)) or criteria is None:
        return False
    try:
        items = tuple(criteria)
    except TypeError:
        return False
    if not items:
        return False
    return all(isinstance(item, str) and item.strip() for item in items)


def _valid_verifier(verifier: Any) -> bool:
    verifier_id = getattr(verifier, "verifier_id", None)
    verifier_version = getattr(verifier, "verifier_version", None)
    return (
        isinstance(verifier_id, str)
        and bool(verifier_id.strip())
        and isinstance(verifier_version, str)
        and bool(verifier_version.strip())
    )


def _base_state_for(profile: Any, endpoint_states: Any) -> EndpointState:
    if endpoint_states is not None:
        if not isinstance(endpoint_states, Mapping):
            raise SchedulingContractError("endpoint_states must be a mapping")
        if profile.profile_id in endpoint_states:
            return _coerce_endpoint_state(endpoint_states[profile.profile_id])
        if profile.endpoint_id in endpoint_states:
            return _coerce_endpoint_state(endpoint_states[profile.endpoint_id])
    return EndpointState(
        enabled=getattr(profile, "enabled", True),
        healthy=getattr(profile, "healthy", True),
        active_runs=getattr(profile, "active_runs", 0),
        attributes=getattr(profile, "attributes", None) or {},
    )


def _profile_attributes(profile: Any, state: EndpointState) -> dict[str, str]:
    """Resolve resource attributes from profile tags/attributes then runtime state."""
    attrs: dict[str, str] = {}
    tags = getattr(profile, "capability_tags", ()) or ()
    for tag in tuple(tags):
        if isinstance(tag, str) and ":" in tag:
            key, value = tag.split(":", 1)
            key = key.strip()
            value = value.strip()
            if key and value:
                attrs[key] = value
                if key == "isolation":
                    attrs["isolation_class"] = value
    profile_isolation = getattr(profile, "isolation_class", None)
    if isinstance(profile_isolation, str) and profile_isolation.strip():
        attrs["isolation_class"] = profile_isolation.strip()
    for key, value in state.attributes.items():
        attrs[key] = value
        if key == "isolation":
            attrs["isolation_class"] = value
    return attrs


def _declared_budget_cap_usd(subtask: Any) -> float | None:
    value = getattr(subtask, "budget_cap_usd", None)
    if value is None:
        return None
    return _require_finite_number("subtask.budget_cap_usd", value)


def budget_cap_usd(subtask: Any) -> float | None:
    """Return the TaskEnvelope.budget_usd cap for a subtask, or None if unbudgeted."""
    declared = _declared_budget_cap_usd(subtask)
    if declared is not None:
        if declared < 0:
            raise SchedulingContractError("subtask.budget_cap_usd must be non-negative")
        return declared
    minor_units = getattr(subtask, "budget_limit_minor_units", None)
    if minor_units is None:
        return None
    _require_int("subtask.budget_limit_minor_units", minor_units, minimum=0)
    currency = getattr(subtask, "budget_currency", None)
    if currency != "USD":
        raise SchedulingContractError(
            f"subtask.budget_currency {currency!r} cannot be represented as TaskEnvelope.budget_usd (USD only)"
        )
    minor_unit = getattr(subtask, "budget_currency_minor_unit", None)
    _require_int("subtask.budget_currency_minor_unit", minor_unit, minimum=0)
    if minor_unit > 6:
        raise SchedulingContractError("subtask.budget_currency_minor_unit must be <= 6")
    return minor_units / (10 ** minor_unit)


def hard_filter_endpoints(
    subtask: Any,
    profiles: Any,
    descriptors: Any,
    now: float,
    *,
    requirements: Any = None,
    endpoint_states: Any = None,
    tag_vocabulary: Iterable[str] | None = None,
    previous_descriptors: Any = None,
) -> HardFilterResult:
    """Apply fail-closed hard filters to every profile-bound endpoint candidate.

    Predicates use only descriptor ``scheduler_view`` fields, descriptor
    ``contract_version``, endpoint profile metadata, caller endpoint state and
    subtask contract fields/requirements.  ``backend``/``implementation_digest``
    are never predicates; they only change descriptor snapshot digests in evidence.
    Every candidate receives explicit machine-readable rejection reasons.
    """
    now_value = _require_finite_number("now", now, exclusive_minimum=0.0)
    subtask_id = _require_nonempty_text("subtask.subtask_id", getattr(subtask, "subtask_id", None))
    _require_nonempty_text("subtask.task_id", getattr(subtask, "task_id", None))
    effective = _effective_requirements(subtask, requirements)
    vocabulary_value = (
        tag_vocabulary
        if tag_vocabulary is not None
        else getattr(subtask, "tag_vocabulary", None)
    )
    vocabulary = (
        None
        if vocabulary_value is None
        else frozenset(_normalize_text_sequence("tag_vocabulary", vocabulary_value))
    )
    descriptor_index = build_descriptor_index(descriptors)
    profile_index = build_profile_index(profiles)
    profile_list = _sorted_profiles(profile_index)

    global_reasons: list[RejectionReason] = []
    subtask_version = getattr(subtask, "harness_contract_version", None)
    if subtask_version != HARNESS_CONTRACT_VERSION:
        global_reasons.append(
            RejectionReason(
                REASON_CONTRACT_VERSION_MISMATCH,
                f"subtask harness_contract_version {subtask_version!r} != {HARNESS_CONTRACT_VERSION!r}",
            )
        )
    task_kind = getattr(subtask, "task_kind", None)
    if not isinstance(task_kind, str) or not task_kind.strip():
        global_reasons.append(
            RejectionReason(REASON_MISSING_TASK_KIND, "subtask task_kind is missing/empty")
        )
        task_kind = None
    if not _valid_acceptance_criteria(getattr(subtask, "acceptance_criteria", None)):
        global_reasons.append(
            RejectionReason(
                REASON_MISSING_ACCEPTANCE_CRITERIA,
                "subtask must declare non-empty machine-checkable acceptance_criteria",
            )
        )
    verifier = getattr(subtask, "verifier", None)
    if verifier is None or not _valid_verifier(verifier):
        global_reasons.append(
            RejectionReason(
                REASON_MISSING_VERIFIER,
                "subtask must declare verifier metadata with verifier_id/verifier_version",
            )
        )
    deadline = getattr(subtask, "deadline_unix_s", None)
    if deadline is not None:
        deadline = _require_finite_number(
            "subtask.deadline_unix_s", deadline, exclusive_minimum=0.0
        )

    budget_minor = getattr(subtask, "budget_limit_minor_units", None)
    budget_currency = getattr(subtask, "budget_currency", None)
    budget_minor_unit = getattr(subtask, "budget_currency_minor_unit", None)
    if budget_minor is not None:
        _require_int("subtask.budget_limit_minor_units", budget_minor, minimum=0)
        _require_nonempty_text("subtask.budget_currency", budget_currency)
        _require_int("subtask.budget_currency_minor_unit", budget_minor_unit, minimum=0)
        if budget_minor_unit > 6:
            raise SchedulingContractError("subtask.budget_currency_minor_unit must be <= 6")
    declared_budget = _declared_budget_cap_usd(subtask)
    budget_required = effective.require_budget_cap or declared_budget is not None

    replacement_errors: dict[str, str] = {}
    if previous_descriptors is not None:
        previous_index = build_descriptor_index(previous_descriptors)
        for profile in profile_list:
            harness_id = profile.harness_id
            if harness_id not in previous_index:
                continue
            current = descriptor_index.get(harness_id)
            if current is None:
                replacement_errors[harness_id] = (
                    f"replacement removed descriptor for harness_id {harness_id!r}"
                )
                continue
            try:
                assert_replacement_compatible(previous_index[harness_id], current)
            except ContractViolation as exc:
                replacement_errors[harness_id] = str(exc)

    candidates: list[CandidateFilterResult] = []
    for profile in profile_list:
        reasons = list(global_reasons)
        state = _base_state_for(profile, endpoint_states)
        harness_id = profile.harness_id
        descriptor = descriptor_index.get(harness_id)
        matched_tags: tuple[str, ...] = ()
        if descriptor is None:
            descriptor_digest = ""
            reasons.append(
                RejectionReason(
                    REASON_HARNESS_DESCRIPTOR_MISSING,
                    f"no HarnessDescriptor for logical harness_id {harness_id!r}",
                )
            )
        else:
            descriptor_digest = descriptor_snapshot_digest(descriptor)
            view = _scheduler_view(descriptor)
            descriptor_version = getattr(descriptor, "contract_version", None)
            if descriptor_version != HARNESS_CONTRACT_VERSION:
                reasons.append(
                    RejectionReason(
                        REASON_CONTRACT_VERSION_MISMATCH,
                        f"descriptor contract_version {descriptor_version!r} != {HARNESS_CONTRACT_VERSION!r}",
                    )
                )
            if task_kind is not None and task_kind not in view.task_kinds:
                reasons.append(
                    RejectionReason(
                        REASON_TASK_KIND_UNSUPPORTED,
                        f"task_kind {task_kind!r} not in descriptor.task_kinds {list(view.task_kinds)!r}",
                    )
                )
            capability = match_capabilities(
                descriptor,
                effective.required_capability_tags,
                tag_vocabulary=vocabulary,
            )
            matched_tags = capability.matched_capability_tags
            if capability.unknown_capability_tags:
                reasons.append(
                    RejectionReason(
                        REASON_UNKNOWN_CAPABILITY_TAG,
                        "required capability tag(s) not in supplied vocabulary: "
                        f"{list(capability.unknown_capability_tags)!r}",
                    )
                )
            if capability.missing_capability_tags:
                reasons.append(
                    RejectionReason(
                        REASON_MISSING_CAPABILITY_TAGS,
                        "descriptor lacks required capability tag(s): "
                        f"{list(capability.missing_capability_tags)!r}",
                    )
                )
            if effective.input_schema is not None and view.input_schema != effective.input_schema:
                reasons.append(
                    RejectionReason(
                        REASON_INPUT_SCHEMA_MISMATCH,
                        f"descriptor.input_schema {view.input_schema!r} != required {effective.input_schema!r}",
                    )
                )
            if effective.output_schema is not None and view.output_schema != effective.output_schema:
                reasons.append(
                    RejectionReason(
                        REASON_OUTPUT_SCHEMA_MISMATCH,
                        f"descriptor.output_schema {view.output_schema!r} != required {effective.output_schema!r}",
                    )
                )
        if harness_id in replacement_errors:
            reasons.append(
                RejectionReason(REASON_REPLACEMENT_INCOMPATIBLE, replacement_errors[harness_id])
            )

        profile_version = getattr(profile, "harness_contract_version", None)
        if profile_version != HARNESS_CONTRACT_VERSION:
            reasons.append(
                RejectionReason(
                    REASON_CONTRACT_VERSION_MISMATCH,
                    f"profile harness_contract_version {profile_version!r} != {HARNESS_CONTRACT_VERSION!r}",
                )
            )
        if not state.enabled:
            reasons.append(
                RejectionReason(
                    REASON_PROFILE_DISABLED,
                    f"endpoint {profile.endpoint_id!r} (profile {profile.profile_id!r}) is disabled",
                )
            )
        if not state.healthy:
            reasons.append(
                RejectionReason(
                    REASON_PROFILE_UNHEALTHY,
                    f"endpoint {profile.endpoint_id!r} (profile {profile.profile_id!r}) is unhealthy",
                )
            )
        max_concurrency = profile.max_concurrency
        if state.active_runs >= max_concurrency:
            reasons.append(
                RejectionReason(
                    REASON_MAX_CONCURRENCY_EXHAUSTED,
                    f"active_runs={state.active_runs} >= max_concurrency={max_concurrency}",
                )
            )
        attributes = _profile_attributes(profile, state)
        if effective.isolation_class is not None:
            actual = attributes.get("isolation_class")
            if actual != effective.isolation_class:
                reasons.append(
                    RejectionReason(
                        REASON_ISOLATION_CLASS_MISMATCH,
                        f"profile isolation_class {actual!r} != required {effective.isolation_class!r}",
                    )
                )
        for key in sorted(effective.resource_constraints):
            wanted = effective.resource_constraints[key]
            if key == "isolation_class":
                actual = attributes.get("isolation_class")
                if actual != wanted:
                    reasons.append(
                        RejectionReason(
                            REASON_ISOLATION_CLASS_MISMATCH,
                            f"profile isolation_class {actual!r} != required {wanted!r}",
                        )
                    )
            elif key == "required_profile_tags":
                profile_tags = set(getattr(profile, "capability_tags", ()) or ())
                missing_tags = sorted(set(wanted) - profile_tags)
                if missing_tags:
                    reasons.append(
                        RejectionReason(
                            REASON_RESOURCE_CONSTRAINT_UNMET,
                            f"profile lacks required_profile_tags {missing_tags!r}",
                        )
                    )
            elif key in ("network_egress", "workspace_locality"):
                actual = attributes.get(key)
                if actual != wanted:
                    reasons.append(
                        RejectionReason(
                            REASON_RESOURCE_CONSTRAINT_UNMET,
                            f"profile {key} {actual!r} != required {wanted!r}",
                        )
                    )
            else:
                reasons.append(
                    RejectionReason(
                        REASON_UNKNOWN_RESOURCE_CONSTRAINT,
                        f"unsupported resource constraint {key!r} cannot be verified (fail-closed)",
                    )
                )

        profile_currency = getattr(profile, "currency", None)
        profile_minor_unit = getattr(profile, "currency_minor_unit", None)
        if budget_minor is not None:
            if budget_currency != "USD":
                reasons.append(
                    RejectionReason(
                        REASON_BUDGET_CURRENCY_UNSUPPORTED,
                        f"subtask budget_currency {budget_currency!r} cannot be represented as TaskEnvelope.budget_usd (requires USD)",
                    )
                )
            elif profile_currency != "USD":
                reasons.append(
                    RejectionReason(
                        REASON_BUDGET_CURRENCY_MISMATCH,
                        f"profile currency {profile_currency!r} != subtask budget currency {budget_currency!r}",
                    )
                )
            elif profile_minor_unit != budget_minor_unit:
                reasons.append(
                    RejectionReason(
                        REASON_BUDGET_MINOR_UNIT_MISMATCH,
                        f"profile currency_minor_unit {profile_minor_unit!r} != subtask "
                        f"budget_currency_minor_unit {budget_minor_unit!r} for currency "
                        f"{budget_currency!r}; refusing 1:1 cost reservation across minor units",
                    )
                )
        elif declared_budget is not None and profile_currency != "USD":
            reasons.append(
                RejectionReason(
                    REASON_BUDGET_CURRENCY_MISMATCH,
                    f"profile currency {profile_currency!r} != required budget currency 'USD'",
                )
            )
        if budget_required:
            if declared_budget is None and budget_minor is None:
                reasons.append(
                    RejectionReason(
                        REASON_MISSING_BUDGET,
                        "budget cap is required but subtask declares no budget_limit_minor_units/budget_cap_usd",
                    )
                )
            else:
                cap_usd: float | None
                if declared_budget is not None:
                    cap_usd = declared_budget
                elif budget_currency == "USD" and budget_minor_unit is not None:
                    cap_usd = budget_minor / (10 ** budget_minor_unit)
                else:
                    cap_usd = None
                if cap_usd is not None and cap_usd <= 0:
                    reasons.append(
                        RejectionReason(
                            REASON_NON_POSITIVE_BUDGET,
                            f"budget cap must be > 0 USD, got {cap_usd!r}",
                        )
                    )

        if deadline is None:
            if effective.require_deadline:
                reasons.append(
                    RejectionReason(
                        REASON_MISSING_DEADLINE,
                        "deadline is required but subtask.deadline_unix_s is None",
                    )
                )
        else:
            slack = deadline - now_value
            if slack <= 0:
                reasons.append(
                    RejectionReason(
                        REASON_DEADLINE_EXPIRED,
                        f"deadline_unix_s={deadline} is not after now={now_value}",
                    )
                )
            elif effective.min_duration_s > 0 and slack < effective.min_duration_s:
                reasons.append(
                    RejectionReason(
                        REASON_DEADLINE_INFEASIBLE,
                        f"remaining {slack}s < min_duration_s {effective.min_duration_s}s",
                    )
                )

        eligible = not reasons
        candidates.append(
            CandidateFilterResult(
                subtask_id=subtask_id,
                harness_id=harness_id,
                profile_id=profile.profile_id,
                endpoint_id=profile.endpoint_id,
                eligible=eligible,
                rejections=tuple(reasons),
                matched_capability_tags=matched_tags,
                descriptor_snapshot_digest=descriptor_digest,
                profile_fingerprint=_profile_fingerprint(profile),
                active_runs=state.active_runs,
                max_concurrency=max_concurrency,
            )
        )
    candidates.sort(key=lambda item: (item.harness_id, item.profile_id, item.endpoint_id))
    return HardFilterResult(
        subtask_id=subtask_id,
        candidates=tuple(candidates),
        requirements=effective,
    )


@dataclass(frozen=True)
class CompiledDAG:
    """Validated subtask DAG with deterministic topological order and digests."""

    subtasks: tuple[Any, ...]
    topological_order: tuple[str, ...]
    dependencies: Mapping[str, tuple[str, ...]]
    dependents: Mapping[str, tuple[str, ...]]
    graph_digest: str
    input_digest: str
    subtask_digests: Mapping[str, str]
    input_digests: Mapping[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "topological_order": list(self.topological_order),
            "dependencies": {
                subtask_id: list(self.dependencies[subtask_id])
                for subtask_id in self.topological_order
            },
            "dependents": {
                subtask_id: list(self.dependents[subtask_id])
                for subtask_id in self.topological_order
            },
            "graph_digest": self.graph_digest,
            "input_digest": self.input_digest,
            "subtask_digests": dict(self.subtask_digests),
            "input_digests": dict(self.input_digests),
        }


def _to_jsonable(value: Any) -> Any:
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict) and not isinstance(value, Mapping):
        return _to_jsonable(to_dict())
    if isinstance(value, Mapping):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


def _subtask_to_dict(subtask: Any) -> dict[str, Any]:
    to_dict = getattr(subtask, "to_dict", None)
    if callable(to_dict):
        data = to_dict()
        if isinstance(data, Mapping):
            cached = dict(data)
            try:
                return _clone_json(cached)
            except (TypeError, ValueError):
                return _to_jsonable(cached)
    return {
        "task_id": getattr(subtask, "task_id", ""),
        "subtask_id": getattr(subtask, "subtask_id", ""),
        "task_kind": getattr(subtask, "task_kind", ""),
        "harness_contract_version": getattr(subtask, "harness_contract_version", ""),
        "input": _to_jsonable(getattr(subtask, "input", {})),
        "acceptance_criteria": _to_jsonable(getattr(subtask, "acceptance_criteria", ())),
        "verifier": _to_jsonable(getattr(subtask, "verifier", None)),
        "dependencies": _to_jsonable(getattr(subtask, "dependencies", ())),
        "deadline_unix_s": getattr(subtask, "deadline_unix_s", None),
        "budget_limit_minor_units": getattr(subtask, "budget_limit_minor_units", None),
        "budget_currency": getattr(subtask, "budget_currency", None),
        "budget_currency_minor_unit": getattr(subtask, "budget_currency_minor_unit", None),
    }


def _canonical_subtask_payload(subtask: Any) -> dict[str, Any]:
    payload = dict(_subtask_to_dict(subtask))
    dependencies = payload.get("dependencies", ())
    if isinstance(dependencies, (list, tuple)):
        payload["dependencies"] = sorted(dependencies)
    return payload


def _canonical_subtask_digest(subtask: Any) -> str:
    return compute_fingerprint(_canonical_subtask_payload(subtask))


def _find_cycle(remaining: list[str], dependents: Mapping[str, Iterable[str]]) -> tuple[str, ...]:
    remaining_set = set(remaining)
    state: dict[str, int] = {subtask_id: 0 for subtask_id in remaining}
    stack: list[str] = []

    def visit(node: str) -> tuple[str, ...] | None:
        state[node] = 1
        stack.append(node)
        for nxt in sorted(dependents.get(node, ())):
            if nxt not in remaining_set:
                continue
            if state[nxt] == 0:
                found = visit(nxt)
                if found is not None:
                    return found
            elif state[nxt] == 1:
                start = stack.index(nxt)
                return tuple(stack[start:]) + (nxt,)
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(remaining):
        if state[node] == 0:
            found = visit(node)
            if found is not None:
                return found
    return tuple(sorted(remaining))


def compile_subtask_dag(subtasks: Iterable[SubtaskContract]) -> CompiledDAG:
    """Validate dependencies, detect cycles and build deterministic DAG digests.

    Topological order is lexicographic (Kahn with a min-heap over subtask_id), so it
    is independent of input ordering.  Graph digest canonicalizes dependency order.
    """
    if isinstance(subtasks, (str, bytes, Mapping)):
        raise DAGCompileError("subtasks must be an iterable of SubtaskContract")
    try:
        items = list(subtasks)
    except TypeError:
        raise DAGCompileError("subtasks must be an iterable of SubtaskContract") from None
    nodes: dict[str, Any] = {}
    raw_dependencies: dict[str, tuple[str, ...]] = {}
    for subtask in items:
        subtask_id = getattr(subtask, "subtask_id", None)
        if not isinstance(subtask_id, str) or not subtask_id.strip():
            raise DAGCompileError("every subtask must have a non-empty subtask_id")
        if subtask_id in nodes:
            raise DuplicateSubtaskError([subtask_id])
        task_id = getattr(subtask, "task_id", None)
        if not isinstance(task_id, str) or not task_id.strip():
            raise DAGCompileError(f"subtask {subtask_id!r} must have a non-empty task_id")
        dependencies_raw = getattr(subtask, "dependencies", ())
        if dependencies_raw is None:
            dependencies_raw = ()
        if isinstance(dependencies_raw, (str, bytes, Mapping)):
            raise DAGCompileError(f"subtask {subtask_id!r} dependencies must be a sequence")
        try:
            dependencies = tuple(dependencies_raw)
        except TypeError:
            raise DAGCompileError(
                f"subtask {subtask_id!r} dependencies must be a sequence"
            ) from None
        for dependency in dependencies:
            if not isinstance(dependency, str) or not dependency.strip():
                raise DAGCompileError(
                    f"subtask {subtask_id!r} has a non-string/empty dependency"
                )
        if len(set(dependencies)) != len(dependencies):
            raise DAGCompileError(f"subtask {subtask_id!r} has duplicate dependencies")
        nodes[subtask_id] = subtask
        raw_dependencies[subtask_id] = dependencies
    missing: dict[str, tuple[str, ...]] = {}
    for subtask_id, dependencies in raw_dependencies.items():
        unknown = sorted(set(dependencies) - set(nodes))
        if unknown:
            missing[subtask_id] = tuple(unknown)
    if missing:
        raise UnknownDependencyError(missing)
    dependents: dict[str, list[str]] = {subtask_id: [] for subtask_id in nodes}
    indegree = {subtask_id: len(raw_dependencies[subtask_id]) for subtask_id in nodes}
    for subtask_id in sorted(nodes):
        for dependency in raw_dependencies[subtask_id]:
            dependents[dependency].append(subtask_id)
    for subtask_id in dependents:
        dependents[subtask_id].sort()
    heap: list[str] = [subtask_id for subtask_id in nodes if indegree[subtask_id] == 0]
    heapq.heapify(heap)
    order: list[str] = []
    while heap:
        subtask_id = heapq.heappop(heap)
        order.append(subtask_id)
        for nxt in dependents[subtask_id]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(heap, nxt)
    if len(order) != len(nodes):
        remaining = sorted(set(nodes) - set(order))
        raise CyclicDAGError(_find_cycle(remaining, dependents))
    subtask_payloads: list[dict[str, Any]] = []
    subtask_digests: dict[str, str] = {}
    input_digests: dict[str, str] = {}
    for subtask_id in order:
        subtask = nodes[subtask_id]
        payload = _canonical_subtask_payload(subtask)
        subtask_payloads.append(payload)
        subtask_digests[subtask_id] = compute_fingerprint(payload)
        input_digests[subtask_id] = compute_fingerprint(getattr(subtask, "input", {}))
    graph_digest = compute_fingerprint(
        {
            "digest_version": DAG_DIGEST_VERSION,
            "topological_order": list(order),
            "subtasks": subtask_payloads,
        }
    )
    input_digest = compute_fingerprint(
        {
            "digest_version": INPUT_DIGEST_VERSION,
            "subtask_inputs": [
                {"subtask_id": subtask_id, "input_digest": input_digests[subtask_id]}
                for subtask_id in sorted(input_digests)
            ],
        }
    )
    return CompiledDAG(
        subtasks=tuple(nodes[subtask_id] for subtask_id in order),
        topological_order=tuple(order),
        dependencies={subtask_id: raw_dependencies[subtask_id] for subtask_id in order},
        dependents={subtask_id: tuple(dependents[subtask_id]) for subtask_id in order},
        graph_digest=graph_digest,
        input_digest=input_digest,
        subtask_digests={subtask_id: subtask_digests[subtask_id] for subtask_id in order},
        input_digests={subtask_id: input_digests[subtask_id] for subtask_id in order},
    )


def make_attempt_task_id(subtask_id: str, attempt_no: int = 1) -> str:
    """Deterministic TaskEnvelope.task_id for one subtask attempt."""
    _require_nonempty_text("subtask_id", subtask_id)
    _require_int("attempt_no", attempt_no, minimum=1)
    return f"{subtask_id}:a{attempt_no}"


def make_idempotency_key(
    subtask: Any,
    attempt_no: int = 1,
    *,
    task_graph_id: str | None = None,
) -> str:
    """Deterministic idempotency key over graph/task/subtask/attempt/input digest."""
    _require_int("attempt_no", attempt_no, minimum=1)
    task_id = _require_nonempty_text("subtask.task_id", getattr(subtask, "task_id", None))
    subtask_id = _require_nonempty_text("subtask.subtask_id", getattr(subtask, "subtask_id", None))
    if task_graph_id is not None:
        _require_nonempty_text("task_graph_id", task_graph_id)
    version = getattr(subtask, "harness_contract_version", None)
    if version != HARNESS_CONTRACT_VERSION:
        raise SchedulingContractError(
            f"subtask harness_contract_version {version!r} != {HARNESS_CONTRACT_VERSION!r}"
        )
    input_value = getattr(subtask, "input", None)
    if not isinstance(input_value, Mapping):
        raise SchedulingContractError("subtask.input must be a mapping")
    payload = {
        "idempotency_version": IDEMPOTENCY_KEY_VERSION,
        "task_graph_id": task_graph_id if task_graph_id is not None else task_id,
        "task_id": task_id,
        "subtask_id": subtask_id,
        "attempt_no": attempt_no,
        "input_digest": compute_fingerprint(input_value),
        "contract_version": HARNESS_CONTRACT_VERSION,
    }
    return compute_fingerprint(payload)


def build_task_envelope(
    subtask: Any,
    *,
    attempt_no: int = 1,
    task_graph_id: str | None = None,
) -> TaskEnvelope:
    """Build the harness-contract TaskEnvelope for one deterministic attempt."""
    _require_int("attempt_no", attempt_no, minimum=1)
    task_id = _require_nonempty_text("subtask.task_id", getattr(subtask, "task_id", None))
    subtask_id = _require_nonempty_text("subtask.subtask_id", getattr(subtask, "subtask_id", None))
    task_kind = _require_nonempty_text("subtask.task_kind", getattr(subtask, "task_kind", None))
    version = getattr(subtask, "harness_contract_version", None)
    if version != HARNESS_CONTRACT_VERSION:
        raise SchedulingContractError(
            f"subtask harness_contract_version {version!r} != {HARNESS_CONTRACT_VERSION!r}"
        )
    input_value = getattr(subtask, "input", None)
    if not isinstance(input_value, Mapping):
        raise SchedulingContractError("subtask.input must be a mapping")
    deadline = getattr(subtask, "deadline_unix_s", None)
    if deadline is not None:
        deadline = _require_finite_number(
            "subtask.deadline_unix_s", deadline, exclusive_minimum=0.0
        )
    return TaskEnvelope(
        task_id=make_attempt_task_id(subtask.subtask_id, attempt_no),
        task_kind=task_kind,
        contract_version=HARNESS_CONTRACT_VERSION,
        input=_clone_json(input_value),
        idempotency_key=make_idempotency_key(
            subtask, attempt_no=attempt_no, task_graph_id=task_graph_id
        ),
        deadline_unix_s=deadline,
        budget_usd=budget_cap_usd(subtask),
    )


def _envelope_to_dict(envelope: TaskEnvelope) -> dict[str, Any]:
    return {
        "task_id": envelope.task_id,
        "task_kind": envelope.task_kind,
        "contract_version": envelope.contract_version,
        "input": _clone_json(envelope.input),
        "idempotency_key": envelope.idempotency_key,
        "deadline_unix_s": envelope.deadline_unix_s,
        "budget_usd": envelope.budget_usd,
    }


@dataclass(frozen=True)
class DispatchPlan:
    """TaskEnvelope-like dispatch plan for one scheduled attempt."""

    plan_id: str
    decision_id: str | None
    task_id: str
    subtask_id: str
    attempt_no: int
    attempt_task_id: str
    idempotency_key: str
    harness_id: str
    profile_id: str
    endpoint_id: str
    depends_on: tuple[str, ...]
    depends_on_attempt_task_ids: tuple[str, ...]
    input_digest: str
    subtask_digest: str
    graph_digest: str
    envelope: TaskEnvelope

    @property
    def deadline_unix_s(self) -> float | None:
        return self.envelope.deadline_unix_s

    @property
    def budget_usd(self) -> float | None:
        return self.envelope.budget_usd

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "decision_id": self.decision_id,
            "task_id": self.task_id,
            "subtask_id": self.subtask_id,
            "attempt_no": self.attempt_no,
            "attempt_task_id": self.attempt_task_id,
            "idempotency_key": self.idempotency_key,
            "harness_id": self.harness_id,
            "profile_id": self.profile_id,
            "endpoint_id": self.endpoint_id,
            "depends_on": list(self.depends_on),
            "depends_on_attempt_task_ids": list(self.depends_on_attempt_task_ids),
            "input_digest": self.input_digest,
            "subtask_digest": self.subtask_digest,
            "graph_digest": self.graph_digest,
            "envelope": _envelope_to_dict(self.envelope),
        }


def build_dispatch_plan(
    subtask: Any,
    *,
    harness_id: str,
    profile_id: str,
    endpoint_id: str,
    plan_id: str = "plan-0",
    decision_id: str | None = None,
    attempt_no: int = 1,
    graph_digest: str = "",
    depends_on_attempt_task_ids: Iterable[str] = (),
) -> DispatchPlan:
    """Build a deterministic dispatch plan (TaskEnvelope + attempt metadata)."""
    _require_nonempty_text("harness_id", harness_id)
    _require_nonempty_text("profile_id", profile_id)
    _require_nonempty_text("endpoint_id", endpoint_id)
    _require_nonempty_text("plan_id", plan_id)
    if decision_id is not None:
        _require_nonempty_text("decision_id", decision_id)
    if not isinstance(graph_digest, str):
        raise SchedulingContractError("graph_digest must be a string")
    _require_int("attempt_no", attempt_no, minimum=1)
    if isinstance(depends_on_attempt_task_ids, (str, bytes, Mapping)):
        raise SchedulingContractError(
            "depends_on_attempt_task_ids must be a sequence of attempt task ids"
        )
    try:
        depends_on = tuple(depends_on_attempt_task_ids)
    except TypeError:
        raise SchedulingContractError(
            "depends_on_attempt_task_ids must be a sequence of attempt task ids"
        ) from None
    for item in depends_on:
        _require_nonempty_text("depends_on_attempt_task_ids item", item)
    task_id = _require_nonempty_text("subtask.task_id", getattr(subtask, "task_id", None))
    subtask_id = _require_nonempty_text("subtask.subtask_id", getattr(subtask, "subtask_id", None))
    dependencies = getattr(subtask, "dependencies", ()) or ()
    if isinstance(dependencies, (str, bytes, Mapping)):
        raise SchedulingContractError("subtask.dependencies must be a sequence")
    dependencies = tuple(dependencies)
    envelope = build_task_envelope(subtask, attempt_no=attempt_no)
    input_value = getattr(subtask, "input", None)
    if not isinstance(input_value, Mapping):
        raise SchedulingContractError("subtask.input must be a mapping")
    return DispatchPlan(
        plan_id=plan_id,
        decision_id=decision_id,
        task_id=task_id,
        subtask_id=subtask_id,
        attempt_no=attempt_no,
        attempt_task_id=envelope.task_id,
        idempotency_key=envelope.idempotency_key,
        harness_id=harness_id,
        profile_id=profile_id,
        endpoint_id=endpoint_id,
        depends_on=dependencies,
        depends_on_attempt_task_ids=depends_on,
        input_digest=compute_fingerprint(input_value),
        subtask_digest=_canonical_subtask_digest(subtask),
        graph_digest=graph_digest,
        envelope=envelope,
    )


@dataclass(frozen=True)
class SubtaskScheduleRecord:
    """Per-subtask schedule record: decision, requirements, candidates, dispatch."""

    subtask_id: str
    decision: ScheduleDecision
    requirements: SchedulingRequirements
    candidates: tuple[CandidateFilterResult, ...] = ()
    dispatch: DispatchPlan | None = None
    wave: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "subtask_id": self.subtask_id,
            "decision_id": self.decision.decision_id,
            "outcome": self.decision.decision,
            "wave": self.wave,
            "requirements": self.requirements.to_dict(),
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "dispatch_task_id": self.dispatch.attempt_task_id if self.dispatch else None,
        }


@dataclass(frozen=True)
class ScheduleResult:
    """Result of one baseline scheduling pass with evidence and dispatch plans."""

    plan_id: str
    plan_version: int
    policy: str
    policy_version: str
    estimator_version: str
    now_unix_s: float
    graph: CompiledDAG
    graph_digest: str
    input_digest: str
    descriptor_snapshot_digest: str
    profile_snapshot_digest: str
    decisions: tuple[ScheduleDecision, ...]
    dispatches: tuple[DispatchPlan, ...]
    records: tuple[SubtaskScheduleRecord, ...]
    evidence: PlanEvidence

    @property
    def evidence_fingerprint(self) -> str:
        return self.evidence.fingerprint

    @property
    def dispatched_subtask_ids(self) -> tuple[str, ...]:
        return tuple(dispatch.subtask_id for dispatch in self.dispatches)

    def decision_for(self, subtask_id: str) -> ScheduleDecision:
        for decision in self.decisions:
            if decision.subtask_id == subtask_id:
                return decision
        raise KeyError(subtask_id)

    def dispatch_for(self, subtask_id: str) -> DispatchPlan:
        for dispatch in self.dispatches:
            if dispatch.subtask_id == subtask_id:
                return dispatch
        raise KeyError(subtask_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEDULER_RESULT_SCHEMA_VERSION,
            "plan_id": self.plan_id,
            "plan_version": self.plan_version,
            "policy": self.policy,
            "policy_version": self.policy_version,
            "estimator_version": self.estimator_version,
            "now_unix_s": self.now_unix_s,
            "graph_digest": self.graph_digest,
            "input_digest": self.input_digest,
            "descriptor_snapshot_digest": self.descriptor_snapshot_digest,
            "profile_snapshot_digest": self.profile_snapshot_digest,
            "topological_order": list(self.graph.topological_order),
            "subtask_digests": dict(self.graph.subtask_digests),
            "input_digests": dict(self.graph.input_digests),
            "evidence": self.evidence.to_dict(),
            "evidence_fingerprint": self.evidence.fingerprint,
            "decisions": [decision.to_dict() for decision in self.decisions],
            "dispatches": [dispatch.to_dict() for dispatch in self.dispatches],
            "records": [record.to_dict() for record in self.records],
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())


def _resolve_requirement_map(
    requirements: Any, subtask_ids: set[str]
) -> dict[str, SchedulingRequirements]:
    if requirements is None:
        default = SchedulingRequirements()
        return {subtask_id: default for subtask_id in subtask_ids}
    if isinstance(requirements, SchedulingRequirements):
        return {subtask_id: requirements for subtask_id in subtask_ids}
    if isinstance(requirements, Mapping):
        keys = set(requirements.keys())
        if not keys or keys <= set(RESOURCE_CONSTRAINT_FIELDS):
            single = SchedulingRequirements.from_mapping(dict(requirements))
            return {subtask_id: single for subtask_id in subtask_ids}
        if keys & set(RESOURCE_CONSTRAINT_FIELDS):
            raise SchedulingContractError(
                "requirements mapping mixes SchedulingRequirements fields with subtask ids"
            )
        unknown = sorted(str(key) for key in keys - subtask_ids)
        if unknown:
            raise SchedulingContractError(
                f"requirements reference unknown subtask_id(s): {unknown!r}"
            )
        return {
            subtask_id: _coerce_requirements(requirements.get(subtask_id))
            for subtask_id in subtask_ids
        }
    raise SchedulingContractError(
        "requirements must be None, SchedulingRequirements, or a mapping"
    )


def _decision_reason_payload(
    *,
    subtask: Any,
    outcome: str,
    summary: str,
    decision_codes: tuple[str, ...],
    policy: str,
    policy_version: str,
    estimator_version: str,
    graph_digest: str,
    input_digest: str,
    subtask_digest: str,
    subtask_input_digest: str,
    descriptor_snapshot_digest: str,
    profile_snapshot_digest: str,
    requirements: SchedulingRequirements,
    candidates: tuple[CandidateFilterResult, ...],
    selected: CandidateFilterResult | None,
    selected_score: float | None,
    unresolved_dependencies: tuple[str, ...],
    attempt: dict[str, Any] | None,
    wave: int = 0,
) -> dict[str, Any]:
    return {
        "schema_version": DECISION_REASON_SCHEMA_VERSION,
        "outcome": outcome,
        "summary": summary,
        "decision_codes": list(decision_codes),
        "task_id": getattr(subtask, "task_id", ""),
        "subtask_id": getattr(subtask, "subtask_id", ""),
        "policy": policy,
        "policy_version": policy_version,
        "estimator_version": estimator_version,
        "graph_digest": graph_digest,
        "input_digest": input_digest,
        "subtask_digest": subtask_digest,
        "subtask_input_digest": subtask_input_digest,
        "descriptor_snapshot_digest": descriptor_snapshot_digest,
        "profile_snapshot_digest": profile_snapshot_digest,
        "wave": wave,
        "requirements": requirements.to_dict(),
        "unresolved_dependencies": list(unresolved_dependencies),
        "candidate_set": [candidate.to_dict() for candidate in candidates],
        "selected": selected.to_dict() if selected is not None else None,
        "selected_score": selected_score,
        "attempt": attempt,
    }


def _greedy_candidate_key(
    candidate: CandidateFilterResult,
    profiles_by_id: Mapping[str, Any],
    descriptors_by_harness: Mapping[str, Any],
) -> tuple[Any, ...]:
    profile = profiles_by_id[candidate.profile_id]
    descriptor = descriptors_by_harness[candidate.harness_id]
    view = _scheduler_view(descriptor)
    latency_p50 = getattr(profile, "latency_p50_s", None)
    latency_rank = latency_p50 if latency_p50 is not None else math.inf
    return (
        -len(view.capability_tags),
        getattr(profile, "cost_per_run_minor_units", 0),
        latency_rank,
        candidate.endpoint_id,
        candidate.profile_id,
        candidate.harness_id,
    )


def _select_round_robin(
    eligible: tuple[CandidateFilterResult, ...],
    endpoint_order: tuple[str, ...],
    cursor: int,
) -> tuple[CandidateFilterResult | None, int]:
    by_endpoint = {candidate.endpoint_id: candidate for candidate in eligible}
    if not endpoint_order:
        return None, cursor
    count = len(endpoint_order)
    for offset in range(count):
        index = (cursor + offset) % count
        candidate = by_endpoint.get(endpoint_order[index])
        if candidate is not None:
            return candidate, (index + 1) % count
    return None, cursor


def schedule_baseline(
    subtasks: Iterable[SubtaskContract],
    profiles: Any,
    descriptors: Any,
    now: float,
    *,
    policy: str = POLICY_CAPABILITY_GREEDY,
    plan_id: str = "plan-1",
    plan_version: int = 1,
    replan_round: int = 0,
    replan_limit: int = 0,
    requirements: Any = None,
    endpoint_states: Any = None,
    tag_vocabulary: Iterable[str] | None = None,
    previous_descriptors: Any = None,
    policy_version: str | None = None,
    estimator_version: str = ESTIMATOR_VERSION,
    exploration_enabled: bool = False,
    budget_ledger_fingerprint: str | None = None,
    lease_fingerprints: Iterable[str] = (),
    approval_fingerprints: Iterable[str] = (),
) -> ScheduleResult:
    """Run the deterministic baseline scheduling policy over a compiled DAG.

    Policies:
      ``capability_greedy`` -- highest descriptor capability-tag count, then lower
      profile cost, lower p50 latency, endpoint/profile/harness ids.  Heuristic
      only; no optimality is claimed.
      ``round_robin`` -- rotate deterministically over sorted endpoint_ids, skipping
      candidates rejected by the hard filter (including full capacity).

    Capacity: capacity is enforced per dependency wave (wave = longest dependency
    path depth).  An endpoint/profile receives at most ``max_concurrency`` minus
    externally active runs tasks in each wave; dependent tasks in later waves do
    not consume earlier-wave capacity.  This is a deterministic baseline model,
    not a makespan optimizer.  Tasks run in topological order; a task whose
    dependency was not scheduled is deferred (``dependency_unresolved``).
    Capacity exhaustion on otherwise eligible candidates yields ``deferred``;
    other empty eligible sets yield ``rejected``.
    """
    now_value = _require_finite_number("now", now, exclusive_minimum=0.0)
    if policy not in POLICY_VERSIONS:
        raise SchedulingContractError(
            f"unsupported policy {policy!r}; supported: {list(SUPPORTED_POLICIES)!r}"
        )
    resolved_policy_version = (
        policy_version if policy_version is not None else POLICY_VERSIONS[policy]
    )
    _require_nonempty_text("policy_version", resolved_policy_version)
    _require_nonempty_text("estimator_version", estimator_version)
    _require_nonempty_text("plan_id", plan_id)
    _require_int("plan_version", plan_version, minimum=1)
    _require_int("replan_round", replan_round, minimum=0)
    _require_int("replan_limit", replan_limit, minimum=0)
    if replan_round > replan_limit:
        raise SchedulingContractError("replan_round must not exceed replan_limit")
    if not isinstance(exploration_enabled, bool):
        raise SchedulingContractError("exploration_enabled must be a bool")
    if lease_fingerprints is None:
        lease_fingerprints = ()
    if approval_fingerprints is None:
        approval_fingerprints = ()
    if isinstance(lease_fingerprints, (str, bytes)) or isinstance(
        approval_fingerprints, (str, bytes)
    ):
        raise SchedulingContractError(
            "lease_fingerprints/approval_fingerprints must be sequences of fingerprints"
        )
    lease_fingerprints_tuple = tuple(lease_fingerprints)
    approval_fingerprints_tuple = tuple(approval_fingerprints)

    compiled = compile_subtask_dag(subtasks)
    profile_index = build_profile_index(profiles)
    profile_list = _sorted_profiles(profile_index)
    descriptor_index = build_descriptor_index(descriptors)
    requirement_map = _resolve_requirement_map(
        requirements, set(compiled.topological_order)
    )
    descriptor_snapshot_digest = descriptor_set_digest(descriptor_index)
    profile_snapshot_digest = profile_set_digest(profile_index)
    base_states = {
        profile.profile_id: _base_state_for(profile, endpoint_states)
        for profile in profile_list
    }
    assigned_counts: dict[tuple[int, str], int] = {}
    wave_by_subtask: dict[str, int] = {}
    for subtask_id in compiled.topological_order:
        dependencies = compiled.dependencies[subtask_id]
        wave_by_subtask[subtask_id] = (
            0 if not dependencies else 1 + max(wave_by_subtask[dep] for dep in dependencies)
        )
    endpoint_order = tuple(sorted({profile.endpoint_id for profile in profile_list}))
    rr_cursor = 0
    scheduled_ids: set[str] = set()
    dispatch_by_subtask: dict[str, DispatchPlan] = {}
    decisions: list[ScheduleDecision] = []
    dispatches: list[DispatchPlan] = []
    records: list[SubtaskScheduleRecord] = []
    graph_hex = compiled.graph_digest.split(":", 1)[-1]

    def current_endpoint_states(wave: int) -> dict[str, EndpointState]:
        states: dict[str, EndpointState] = {}
        for profile in profile_list:
            base = base_states[profile.profile_id]
            extra = assigned_counts.get((wave, profile.endpoint_id), 0)
            states[profile.profile_id] = replace(
                base, active_runs=base.active_runs + extra
            )
        return states

    for subtask in compiled.subtasks:
        subtask_id = subtask.subtask_id
        wave = wave_by_subtask[subtask_id]
        explicit_requirements = requirement_map.get(subtask_id, SchedulingRequirements())
        filter_result = hard_filter_endpoints(
            subtask,
            profile_index,
            descriptor_index,
            now_value,
            requirements=explicit_requirements,
            endpoint_states=current_endpoint_states(wave),
            tag_vocabulary=tag_vocabulary,
            previous_descriptors=previous_descriptors,
        )
        effective_requirements = filter_result.requirements
        candidates = filter_result.candidates
        decision_id = (
            f"decision:{plan_id}:{subtask_id}:r{replan_round}:{graph_hex[:12]}"
        )
        unresolved = tuple(
            dependency
            for dependency in getattr(subtask, "dependencies", ()) or ()
            if dependency not in scheduled_ids
        )
        selected: CandidateFilterResult | None = None
        selected_score: float | None = None
        dispatch: DispatchPlan | None = None
        decision_codes: tuple[str, ...] = ()
        outcome: str
        summary: str
        if unresolved:
            outcome = "deferred"
            decision_codes = (REASON_DEPENDENCY_UNRESOLVED,)
            summary = f"deferred: unresolved dependencies {list(unresolved)!r}"
        else:
            eligible = filter_result.eligible
            if eligible:
                if policy == POLICY_CAPABILITY_GREEDY:
                    selected = sorted(
                        eligible,
                        key=lambda candidate: _greedy_candidate_key(
                            candidate, profile_index, descriptor_index
                        ),
                    )[0]
                    selected_score = float(
                        len(_scheduler_view(descriptor_index[selected.harness_id]).capability_tags)
                    )
                else:
                    selected, rr_cursor = _select_round_robin(
                        eligible, endpoint_order, rr_cursor
                    )
                if selected is None:
                    raise SchedulingContractError(
                        "policy failed to select from non-empty eligible candidate set"
                    )
                outcome = "scheduled"
                summary = (
                    f"scheduled by {policy}: endpoint={selected.endpoint_id} "
                    f"harness={selected.harness_id} profile={selected.profile_id}"
                )
                depends_on_attempts = tuple(
                    dispatch_by_subtask[dependency].attempt_task_id
                    for dependency in getattr(subtask, "dependencies", ()) or ()
                )
                dispatch = build_dispatch_plan(
                    subtask,
                    harness_id=selected.harness_id,
                    profile_id=selected.profile_id,
                    endpoint_id=selected.endpoint_id,
                    plan_id=plan_id,
                    decision_id=decision_id,
                    attempt_no=1,
                    graph_digest=compiled.graph_digest,
                    depends_on_attempt_task_ids=depends_on_attempts,
                )
                capacity_key = (wave, selected.endpoint_id)
                assigned_counts[capacity_key] = assigned_counts.get(capacity_key, 0) + 1
                scheduled_ids.add(subtask_id)
                dispatch_by_subtask[subtask_id] = dispatch
                dispatches.append(dispatch)
            elif not candidates:
                outcome = "rejected"
                decision_codes = (REASON_NO_CANDIDATES,)
                summary = "rejected: no endpoint candidates (no profiles/descriptors)"
            elif any(
                candidate.rejections
                and all(reason.code in CAPACITY_REJECTION_CODES for reason in candidate.rejections)
                for candidate in candidates
            ):
                outcome = "deferred"
                decision_codes = tuple(
                    sorted(
                        {
                            reason.code
                            for candidate in candidates
                            for reason in candidate.rejections
                            if reason.code in CAPACITY_REJECTION_CODES
                        }
                    )
                )
                summary = (
                    "deferred: capacity exhausted on otherwise eligible endpoint candidate(s)"
                )
            else:
                outcome = "rejected"
                decision_codes = tuple(
                    sorted(
                        {
                            reason.code
                            for candidate in candidates
                            for reason in candidate.rejections
                        }
                    )
                )
                summary = (
                    "rejected: no eligible endpoint ("
                    + ", ".join(decision_codes)
                    + ")"
                )
        attempt = None
        if dispatch is not None:
            attempt = {
                "attempt_no": dispatch.attempt_no,
                "task_id": dispatch.attempt_task_id,
                "idempotency_key": dispatch.idempotency_key,
            }
        reason_payload = _decision_reason_payload(
            subtask=subtask,
            outcome=outcome,
            summary=summary,
            decision_codes=decision_codes,
            policy=policy,
            policy_version=resolved_policy_version,
            estimator_version=estimator_version,
            graph_digest=compiled.graph_digest,
            input_digest=compiled.input_digest,
            subtask_digest=compiled.subtask_digests[subtask_id],
            subtask_input_digest=compiled.input_digests[subtask_id],
            descriptor_snapshot_digest=descriptor_snapshot_digest,
            profile_snapshot_digest=profile_snapshot_digest,
            requirements=effective_requirements,
            candidates=candidates,
            selected=selected,
            selected_score=selected_score,
            unresolved_dependencies=unresolved,
            attempt=attempt,
            wave=wave,
        )
        decision = ScheduleDecision(
            decision_id=decision_id,
            plan_id=plan_id,
            task_id=getattr(subtask, "task_id"),
            subtask_id=subtask_id,
            decision=outcome,
            reason=canonical_json(reason_payload),
            decided_at_unix_s=now_value,
            policy_version=resolved_policy_version,
            estimator_version=estimator_version,
            selected_endpoint_id=selected.endpoint_id if selected is not None else None,
            lease_id=None,
            score=selected_score,
            plan_evidence_fingerprint=None,
            replan_round=replan_round,
        )
        decisions.append(decision)
        records.append(
            SubtaskScheduleRecord(
                subtask_id=subtask_id,
                decision=decision,
                requirements=effective_requirements,
                candidates=candidates,
                dispatch=dispatch,
                wave=wave,
            )
        )

    evidence = PlanEvidence(
        evidence_id=f"evidence:{plan_id}:v{plan_version}:r{replan_round}:{graph_hex[:16]}",
        plan_id=plan_id,
        plan_version=plan_version,
        policy_version=resolved_policy_version,
        estimator_version=estimator_version,
        created_at_unix_s=now_value,
        decisions=tuple(decisions),
        budget_ledger_fingerprint=budget_ledger_fingerprint,
        lease_fingerprints=lease_fingerprints_tuple,
        approval_fingerprints=approval_fingerprints_tuple,
        replan_round=replan_round,
        replan_limit=replan_limit,
        exploration_enabled=exploration_enabled,
    )
    return ScheduleResult(
        plan_id=plan_id,
        plan_version=plan_version,
        policy=policy,
        policy_version=resolved_policy_version,
        estimator_version=estimator_version,
        now_unix_s=now_value,
        graph=compiled,
        graph_digest=compiled.graph_digest,
        input_digest=compiled.input_digest,
        descriptor_snapshot_digest=descriptor_snapshot_digest,
        profile_snapshot_digest=profile_snapshot_digest,
        decisions=tuple(decisions),
        dispatches=tuple(dispatches),
        records=tuple(records),
        evidence=evidence,
    )


__all__ = [
    "CAPACITY_REJECTION_CODES",
    "CandidateFilterResult",
    "CapabilityMatch",
    "CompiledDAG",
    "CyclicDAGError",
    "DAGCompileError",
    "DECISION_REASON_SCHEMA_VERSION",
    "DAG_DIGEST_VERSION",
    "DispatchPlan",
    "DuplicateSubtaskError",
    "ESTIMATOR_VERSION",
    "EndpointState",
    "HardFilterResult",
    "IDEMPOTENCY_KEY_VERSION",
    "INPUT_DIGEST_VERSION",
    "POLICY_CAPABILITY_GREEDY",
    "POLICY_ROUND_ROBIN",
    "POLICY_VERSIONS",
    "REASON_BUDGET_CURRENCY_MISMATCH",
    "REASON_BUDGET_CURRENCY_UNSUPPORTED",
    "REASON_BUDGET_MINOR_UNIT_MISMATCH",
    "REASON_CONTRACT_VERSION_MISMATCH",
    "REASON_DEADLINE_EXPIRED",
    "REASON_DEADLINE_INFEASIBLE",
    "REASON_DEPENDENCY_UNRESOLVED",
    "REASON_HARNESS_DESCRIPTOR_MISSING",
    "REASON_INPUT_SCHEMA_MISMATCH",
    "REASON_ISOLATION_CLASS_MISMATCH",
    "REASON_MAX_CONCURRENCY_EXHAUSTED",
    "REASON_MISSING_ACCEPTANCE_CRITERIA",
    "REASON_MISSING_BUDGET",
    "REASON_MISSING_CAPABILITY_TAGS",
    "REASON_MISSING_DEADLINE",
    "REASON_MISSING_TASK_KIND",
    "REASON_MISSING_VERIFIER",
    "REASON_NO_CANDIDATES",
    "REASON_NO_ELIGIBLE_ENDPOINT",
    "REASON_NON_POSITIVE_BUDGET",
    "REASON_OUTPUT_SCHEMA_MISMATCH",
    "REASON_PROFILE_DISABLED",
    "REASON_PROFILE_UNHEALTHY",
    "REASON_REPLACEMENT_INCOMPATIBLE",
    "REASON_RESOURCE_CONSTRAINT_UNMET",
    "REASON_TASK_KIND_UNSUPPORTED",
    "REASON_UNKNOWN_CAPABILITY_TAG",
    "REASON_UNKNOWN_RESOURCE_CONSTRAINT",
    "RejectionReason",
    "SCHEDULER_RESULT_SCHEMA_VERSION",
    "SCHEDULER_SCHEMA_VERSION",
    "SUPPORTED_POLICIES",
    "SUPPORTED_RESOURCE_CONSTRAINTS",
    "ScheduleResult",
    "SchedulerError",
    "SchedulingContractError",
    "SchedulingRequirements",
    "SubtaskScheduleRecord",
    "UnknownDependencyError",
    "build_descriptor_index",
    "build_dispatch_plan",
    "build_profile_index",
    "build_task_envelope",
    "budget_cap_usd",
    "capability_matching",
    "compile_subtask_dag",
    "descriptor_set_digest",
    "descriptor_snapshot_digest",
    "hard_filter_endpoints",
    "make_attempt_task_id",
    "make_idempotency_key",
    "match_capabilities",
    "profile_set_digest",
    "schedule_baseline",
    "verify_replacement_compatibility",
]
