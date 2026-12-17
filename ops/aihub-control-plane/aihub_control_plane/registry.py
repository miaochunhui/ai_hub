"""AIHub control-plane P1 harness registry (stdlib-only).

Maintains the scheduler-facing logical harness catalog by harness_id:

* register(descriptor, implementation_ref) records an immutable descriptor
  snapshot and an opaque implementation reference; the registry never imports
  or calls the implementation;
* update(...) swaps the descriptor/implementation only after
  harness_contract.assert_replacement_compatible(old, new) accepts the change
  (no dropped task_kinds/capability_tags, same schemas and contract_version);
* disable/enable/remove are explicit lifecycle transitions; resolve() fails
  closed for unknown, disabled and removed harnesses;
* each registration carries a deterministic SHA-256 digest over the full
  descriptor snapshot (backend, implementation_digest and notes included, so
  backend swaps are visible in evidence) plus a scheduler-view digest that
  excludes audit-only fields.

This module imports only the standard library, harness_contract and
aihub_control_plane.schemas; it never imports provider SDKs or adapters and
never instantiates an implementation.
"""
from __future__ import annotations

import sys
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

try:
    from harness_contract import (
        ContractViolation,
        HarnessDescriptor,
        assert_replacement_compatible,
    )
except ModuleNotFoundError:  # pragma: no cover - exercised when run outside repo layout
    _CONTRACT_DIR = Path(__file__).resolve().parents[2] / "aihub-harness-contract"
    if str(_CONTRACT_DIR) not in sys.path:
        sys.path.insert(0, str(_CONTRACT_DIR))
    from harness_contract import (  # noqa: E402
        ContractViolation,
        HarnessDescriptor,
        assert_replacement_compatible,
    )

from .schemas import compute_fingerprint

REGISTRY_SNAPSHOT_VERSION = "aihub.harness_registry.v1"

STATE_ENABLED = "enabled"
STATE_DISABLED = "disabled"
STATE_REMOVED = "removed"
REGISTRATION_STATES = (STATE_ENABLED, STATE_DISABLED, STATE_REMOVED)

_UNSET = object()


class RegistryError(ValueError):
    """Base class for harness-registry errors."""


class HarnessNotFoundError(RegistryError):
    """Raised when harness_id has never been registered."""


class HarnessUnavailableError(RegistryError):
    """Raised when a registered harness cannot currently be resolved."""


class HarnessDisabledError(HarnessUnavailableError):
    """Raised when resolution targets a disabled harness."""


class HarnessRemovedError(HarnessUnavailableError):
    """Raised when resolution/updates target a removed (tombstoned) harness."""


class HarnessAlreadyRegisteredError(RegistryError):
    """Raised when register() is called for an existing harness_id."""


class HarnessReplacementError(RegistryError, ContractViolation):
    """Raised when an update would break scheduler-facing compatibility."""


def _require_harness_id(harness_id: object) -> str:
    if not isinstance(harness_id, str) or not harness_id.strip():
        raise RegistryError("harness_id must be a non-empty string")
    return harness_id


def _validate_implementation_ref(implementation_ref: Any) -> Any:
    if implementation_ref is None:
        raise RegistryError("implementation_ref must not be None")
    if isinstance(implementation_ref, str) and not implementation_ref.strip():
        raise RegistryError("implementation_ref string must not be blank")
    return implementation_ref


def coerce_descriptor(
    value: HarnessDescriptor | Mapping[str, Any],
) -> HarnessDescriptor:
    """Return a validated HarnessDescriptor from a descriptor or wire mapping."""
    if isinstance(value, HarnessDescriptor):
        return value
    if not isinstance(value, Mapping):
        raise RegistryError("descriptor must be a HarnessDescriptor or mapping")
    field_names = {item.name for item in fields(HarnessDescriptor)}
    unknown = sorted(set(value) - field_names)
    if unknown:
        rendered = ", ".join(repr(key) for key in unknown)
        raise ContractViolation(f"HarnessDescriptor: unknown field(s): {rendered}")
    required = (
        "harness_id",
        "backend",
        "contract_version",
        "task_kinds",
        "input_schema",
        "output_schema",
    )
    missing = [name for name in required if name not in value]
    if missing:
        rendered = ", ".join(repr(key) for key in missing)
        raise ContractViolation(
            f"HarnessDescriptor: missing required field(s): {rendered}"
        )
    data = dict(value)
    for name in ("task_kinds", "capability_tags"):
        if name in data:
            item = data[name]
            if isinstance(item, (str, bytes)) or not isinstance(item, (list, tuple)):
                raise ContractViolation(f"{name} must be a list or tuple of strings")
            data[name] = tuple(item)
    return HarnessDescriptor(**data)


def descriptor_snapshot(descriptor: HarnessDescriptor) -> dict[str, Any]:
    """Return the full JSON-serializable descriptor snapshot (audit fields kept)."""
    if not isinstance(descriptor, HarnessDescriptor):
        raise RegistryError("descriptor must be a HarnessDescriptor")
    return {
        "harness_id": descriptor.harness_id,
        "backend": descriptor.backend,
        "contract_version": descriptor.contract_version,
        "task_kinds": list(descriptor.task_kinds),
        "input_schema": descriptor.input_schema,
        "output_schema": descriptor.output_schema,
        "capability_tags": list(descriptor.capability_tags),
        "implementation_digest": descriptor.implementation_digest,
        "notes": descriptor.notes,
    }


def descriptor_digest(descriptor: HarnessDescriptor) -> str:
    """Return the deterministic SHA-256 digest of the full descriptor snapshot."""
    return compute_fingerprint(descriptor_snapshot(descriptor))


def scheduler_view_digest(descriptor: HarnessDescriptor) -> str:
    """Return the digest of scheduler-visible descriptor fields only.

    backend, implementation_digest and notes are audit-only and therefore do
    not affect this digest; a backend-only swap changes descriptor_digest but
    keeps scheduler_view_digest stable.
    """
    if not isinstance(descriptor, HarnessDescriptor):
        raise RegistryError("descriptor must be a HarnessDescriptor")
    return compute_fingerprint(
        {
            "harness_id": descriptor.harness_id,
            "contract_version": descriptor.contract_version,
            "task_kinds": list(descriptor.task_kinds),
            "capability_tags": list(descriptor.capability_tags),
            "input_schema": descriptor.input_schema,
            "output_schema": descriptor.output_schema,
        }
    )


compute_descriptor_digest = descriptor_digest
compute_scheduler_view_digest = scheduler_view_digest


@dataclass(frozen=True)
class HarnessRegistration:
    """Immutable snapshot of one registered logical harness."""

    harness_id: str
    descriptor: HarnessDescriptor
    implementation_ref: Any = field(repr=False, compare=False)
    state: str = STATE_ENABLED
    revision: int = 1
    descriptor_digest: str = ""
    scheduler_view_digest: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.harness_id, str) or not self.harness_id.strip():
            raise RegistryError("harness_id must be a non-empty string")
        if not isinstance(self.descriptor, HarnessDescriptor):
            raise RegistryError("descriptor must be a HarnessDescriptor")
        if self.descriptor.harness_id != self.harness_id:
            raise RegistryError(
                "descriptor.harness_id must match the registration harness_id"
            )
        _validate_implementation_ref(self.implementation_ref)
        if self.state not in REGISTRATION_STATES:
            raise RegistryError(
                f"state must be one of {REGISTRATION_STATES}; got {self.state!r}"
            )
        if (
            isinstance(self.revision, bool)
            or not isinstance(self.revision, int)
            or self.revision < 1
        ):
            raise RegistryError("revision must be a positive integer")
        expected_digest = descriptor_digest(self.descriptor)
        expected_view = scheduler_view_digest(self.descriptor)
        if self.descriptor_digest and self.descriptor_digest != expected_digest:
            raise RegistryError(
                "descriptor_digest does not match the descriptor snapshot"
            )
        if self.scheduler_view_digest and self.scheduler_view_digest != expected_view:
            raise RegistryError(
                "scheduler_view_digest does not match the descriptor snapshot"
            )
        object.__setattr__(self, "descriptor_digest", expected_digest)
        object.__setattr__(self, "scheduler_view_digest", expected_view)

    @property
    def snapshot_digest(self) -> str:
        """Alias for the descriptor snapshot digest."""
        return self.descriptor_digest

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-serializable evidence (implementation_ref is not leaked)."""
        return {
            "schema_version": REGISTRY_SNAPSHOT_VERSION,
            "harness_id": self.harness_id,
            "state": self.state,
            "revision": self.revision,
            "descriptor": descriptor_snapshot(self.descriptor),
            "descriptor_digest": self.descriptor_digest,
            "scheduler_view_digest": self.scheduler_view_digest,
        }


class HarnessRegistry:
    """In-memory, thread-safe registry of logical harnesses and opaque refs.

    The registry stores implementation references but never imports, calls or
    instantiates them; resolving a reference for dispatch is the composition
    root's responsibility. Registrations are snapshots, so later mutations of
    external objects cannot change recorded digests.
    """

    def __init__(self) -> None:
        self._records: dict[str, HarnessRegistration] = {}
        self._history: dict[str, list[HarnessRegistration]] = {}
        self._lock = threading.RLock()

    # -- registration -----------------------------------------------------
    def register(
        self,
        descriptor: HarnessDescriptor | Mapping[str, Any],
        implementation_ref: Any,
    ) -> HarnessRegistration:
        """Register a new harness_id; duplicates must use update()."""
        desc = coerce_descriptor(descriptor)
        ref = _validate_implementation_ref(implementation_ref)
        _require_harness_id(desc.harness_id)
        with self._lock:
            existing = self._records.get(desc.harness_id)
            if existing is not None:
                if existing.state == STATE_REMOVED:
                    raise HarnessRemovedError(
                        f"harness {desc.harness_id!r} was removed; "
                        f"registration is closed"
                    )
                if existing.state == STATE_DISABLED:
                    raise HarnessAlreadyRegisteredError(
                        f"harness {desc.harness_id!r} is disabled; "
                        f"use update/enable instead of register"
                    )
                raise HarnessAlreadyRegisteredError(
                    f"harness {desc.harness_id!r} is already registered; "
                    f"use update for replacements"
                )
            registration = HarnessRegistration(
                harness_id=desc.harness_id,
                descriptor=desc,
                implementation_ref=ref,
                state=STATE_ENABLED,
                revision=1,
            )
            self._records[desc.harness_id] = registration
            self._history.setdefault(desc.harness_id, []).append(registration)
            return registration

    def update(
        self,
        harness_id: str,
        descriptor: HarnessDescriptor | Mapping[str, Any],
        implementation_ref: Any = _UNSET,
    ) -> HarnessRegistration:
        """Replace a harness snapshot after compatibility checks.

        A compatible replacement may add task_kinds/capability_tags or change
        backend/implementation_digest/notes, but must keep harness_id,
        contract_version, input_schema, output_schema and all previously
        advertised task_kinds/capability_tags. Disabled harnesses stay disabled
        after update; removed harnesses reject updates.
        """
        _require_harness_id(harness_id)
        try:
            desc = coerce_descriptor(descriptor)
        except ContractViolation as exc:
            raise HarnessReplacementError(str(exc)) from exc
        with self._lock:
            existing = self._require_record(harness_id)
            if existing.state == STATE_REMOVED:
                raise HarnessRemovedError(
                    f"harness {harness_id!r} was removed; update is closed"
                )
            if desc.harness_id != harness_id:
                raise HarnessReplacementError(
                    "replacement must keep harness_id stable"
                )
            try:
                assert_replacement_compatible(existing.descriptor, desc)
            except ContractViolation as exc:
                raise HarnessReplacementError(str(exc)) from exc
            ref = (
                existing.implementation_ref
                if implementation_ref is _UNSET
                else _validate_implementation_ref(implementation_ref)
            )
            registration = HarnessRegistration(
                harness_id=harness_id,
                descriptor=desc,
                implementation_ref=ref,
                state=existing.state,
                revision=existing.revision + 1,
            )
            self._records[harness_id] = registration
            self._history.setdefault(harness_id, []).append(registration)
            return registration

    # -- lifecycle --------------------------------------------------------
    def disable(self, harness_id: str) -> HarnessRegistration:
        """Disable a harness (idempotent); resolution fails closed afterwards."""
        return self._transition(harness_id, STATE_DISABLED)

    def enable(self, harness_id: str) -> HarnessRegistration:
        """Re-enable a disabled harness (idempotent for enabled harnesses)."""
        return self._transition(harness_id, STATE_ENABLED)

    def remove(self, harness_id: str) -> HarnessRegistration:
        """Tombstone a harness (idempotent); removed harnesses never resolve."""
        return self._transition(harness_id, STATE_REMOVED)

    def _transition(self, harness_id: str, target: str) -> HarnessRegistration:
        _require_harness_id(harness_id)
        with self._lock:
            existing = self._require_record(harness_id)
            if existing.state == target:
                return existing
            if existing.state == STATE_REMOVED:
                raise HarnessRemovedError(
                    f"harness {harness_id!r} was removed; no further transitions"
                )
            registration = HarnessRegistration(
                harness_id=harness_id,
                descriptor=existing.descriptor,
                implementation_ref=existing.implementation_ref,
                state=target,
                revision=existing.revision + 1,
            )
            self._records[harness_id] = registration
            self._history.setdefault(harness_id, []).append(registration)
            return registration

    # -- resolution / lookup ---------------------------------------------
    def get(self, harness_id: str) -> HarnessRegistration:
        """Return the current registration snapshot (including disabled/removed)."""
        _require_harness_id(harness_id)
        with self._lock:
            return self._require_record(harness_id)

    get_registration = get

    def resolve_registration(self, harness_id: str) -> HarnessRegistration:
        """Return an available (enabled) registration or fail closed."""
        _require_harness_id(harness_id)
        with self._lock:
            record = self._require_record(harness_id)
            self._ensure_available(record)
            return record

    def resolve(self, harness_id: str) -> Any:
        """Return the opaque implementation reference for an enabled harness.

        Unknown, disabled and removed harnesses fail closed with distinct
        RegistryError subclasses; no implementation is ever imported or called.
        """
        return self.resolve_registration(harness_id).implementation_ref

    def descriptor(self, harness_id: str) -> HarnessDescriptor:
        """Return the current descriptor snapshot (inspection helper)."""
        return self.get(harness_id).descriptor

    def state(self, harness_id: str) -> str:
        """Return the current lifecycle state (enabled/disabled/removed)."""
        return self.get(harness_id).state

    def snapshot_digest(self, harness_id: str) -> str:
        """Return the full descriptor snapshot digest for a harness."""
        return self.get(harness_id).descriptor_digest

    def scheduler_view_digest(self, harness_id: str) -> str:
        """Return the scheduler-view digest for a harness."""
        return self.get(harness_id).scheduler_view_digest

    def _require_record(self, harness_id: str) -> HarnessRegistration:
        record = self._records.get(harness_id)
        if record is None:
            raise HarnessNotFoundError(f"harness {harness_id!r} is not registered")
        return record

    @staticmethod
    def _ensure_available(record: HarnessRegistration) -> None:
        if record.state == STATE_REMOVED:
            raise HarnessRemovedError(f"harness {record.harness_id!r} has been removed")
        if record.state == STATE_DISABLED:
            raise HarnessDisabledError(f"harness {record.harness_id!r} is disabled")

    # -- evidence / enumeration ------------------------------------------
    def descriptors(
        self,
        *,
        include_disabled: bool = False,
        include_removed: bool = False,
    ) -> tuple[HarnessDescriptor, ...]:
        """Return descriptor snapshots sorted by harness_id (enabled by default)."""
        with self._lock:
            result: list[HarnessDescriptor] = []
            for harness_id in sorted(self._records):
                record = self._records[harness_id]
                if record.state == STATE_ENABLED:
                    result.append(record.descriptor)
                elif record.state == STATE_DISABLED and include_disabled:
                    result.append(record.descriptor)
                elif record.state == STATE_REMOVED and include_removed:
                    result.append(record.descriptor)
            return tuple(result)

    def registrations(
        self,
        *,
        include_disabled: bool = True,
        include_removed: bool = True,
    ) -> tuple[HarnessRegistration, ...]:
        """Return current registration snapshots sorted by harness_id."""
        with self._lock:
            result: list[HarnessRegistration] = []
            for harness_id in sorted(self._records):
                record = self._records[harness_id]
                if record.state == STATE_DISABLED and not include_disabled:
                    continue
                if record.state == STATE_REMOVED and not include_removed:
                    continue
                result.append(record)
            return tuple(result)

    list_registrations = registrations

    def history(self, harness_id: str) -> tuple[HarnessRegistration, ...]:
        """Return all snapshots for harness_id in registration order."""
        _require_harness_id(harness_id)
        with self._lock:
            self._require_record(harness_id)
            return tuple(self._history.get(harness_id, ()))

    def snapshot(self) -> dict[str, Any]:
        """Return a deterministic JSON-serializable registry evidence snapshot."""
        with self._lock:
            records = [
                self._records[harness_id].to_dict()
                for harness_id in sorted(self._records)
            ]
        payload = {
            "schema_version": REGISTRY_SNAPSHOT_VERSION,
            "registrations": records,
        }
        return {**payload, "snapshot_digest": compute_fingerprint(payload)}

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)

    def __contains__(self, harness_id: object) -> bool:
        with self._lock:
            return harness_id in self._records


__all__ = [
    "REGISTRATION_STATES",
    "REGISTRY_SNAPSHOT_VERSION",
    "STATE_DISABLED",
    "STATE_ENABLED",
    "STATE_REMOVED",
    "HarnessAlreadyRegisteredError",
    "HarnessDisabledError",
    "HarnessNotFoundError",
    "HarnessRegistration",
    "HarnessRegistry",
    "HarnessRemovedError",
    "HarnessReplacementError",
    "HarnessUnavailableError",
    "RegistryError",
    "coerce_descriptor",
    "compute_descriptor_digest",
    "compute_scheduler_view_digest",
    "descriptor_digest",
    "descriptor_snapshot",
    "scheduler_view_digest",
]
