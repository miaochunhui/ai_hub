"""AIHub control-plane durable state store (stdlib-only).

SQLite-backed, crash-safe persistence for the P1 control-plane state:

* append-only, deduplicated records for schedule decisions, plan evidence,
  run events/results (with fail-closed per-run cursors), approval events and
  resource lease records;
* persisted manager snapshots for ``BudgetLedger``, ``ResourceLease``,
  ``ApprovalGate``, ``IdempotencyStore`` and ``EvidenceSink``, plus
  restore helpers that rebuild the governance managers from a snapshot;
* monotonically advancing, durable fencing tokens per resource;
* durable dispatch idempotency records (register/dispatch CAS);
* durable trace context/span records.

Every write runs in a SQLite transaction with ``synchronous=FULL`` and an
explicit ``BEGIN IMMEDIATE``; a failed multi-step operation rolls back
atomically.  Reads verify the stored JSON and its SHA-256 fingerprint and fail
closed with ``StateStoreCorruptionError`` instead of skipping or repairing
corrupt rows.  Only the Python standard library and the sibling
``.schemas``/``.governance``/``.evidence`` modules are imported.
"""
from __future__ import annotations

import copy
import json
import math
import pathlib
import re
import sqlite3
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from .evidence import (
    HARNESS_RESULT_STATUSES,
    RUN_EVENT_KINDS,
    TraceContext,
    TraceContextError,
)
from .governance import (
    ApprovalGate,
    ApprovalRequest,
    BudgetLedger as BudgetLedgerManager,
    DispatchRecord,
    DuplicateDispatchError,
    IdempotencyConflictError,
    IdempotencyStore,
    LeaseReleaseReceipt,
    ReservationRecord,
    ResourceLease as ResourceLeaseManager,
    SettlementReceipt,
    StaleFencingTokenError,
    UnknownDispatchError,
)
from .schemas import (
    ApprovalEvent,
    BudgetLedger as BudgetLedgerRecord,
    PlanEvidence,
    ResourceLease as ResourceLeaseRecord,
    ScheduleDecision,
    SchemaError,
    canonical_json,
    compute_fingerprint,
)

STATE_STORE_SCHEMA_VERSION = "aihub.control_plane.state_store.v1"
SNAPSHOT_COMPONENTS = (
    "budget_ledger",
    "resource_lease",
    "approval_gate",
    "idempotency_store",
    "evidence_sink",
)
RECORD_NAMESPACES = (
    "schedule_decision",
    "plan_evidence",
    "run_event",
    "harness_result",
    "approval_event",
    "resource_lease",
)

_MISSING = object()
_TRACE_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_SPAN_ID_RE = re.compile(r"^[0-9a-f]{16}$")

_REQUIRED_TABLES = frozenset(
    {
        "meta",
        "records",
        "snapshots",
        "fencing_tokens",
        "cursors",
        "traces",
        "dispatch_records",
    }
)

_SCHEMA_STATEMENTS = (
    """
    CREATE TABLE meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE records (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        namespace TEXT NOT NULL,
        dedupe_key TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        fingerprint TEXT NOT NULL,
        trace_id TEXT,
        created_at_unix_s REAL NOT NULL,
        UNIQUE (namespace, dedupe_key)
    )
    """,
    "CREATE INDEX idx_records_namespace_seq ON records (namespace, seq)",
    """
    CREATE TABLE snapshots (
        component TEXT NOT NULL,
        snapshot_key TEXT NOT NULL,
        revision INTEGER NOT NULL,
        body_json TEXT NOT NULL,
        fingerprint TEXT NOT NULL,
        updated_at_unix_s REAL NOT NULL,
        PRIMARY KEY (component, snapshot_key)
    )
    """,
    """
    CREATE TABLE fencing_tokens (
        resource_ref TEXT PRIMARY KEY,
        token INTEGER NOT NULL CHECK (token >= 0),
        holder_id TEXT,
        lease_id TEXT,
        updated_at_unix_s REAL NOT NULL
    )
    """,
    """
    CREATE TABLE cursors (
        run_id TEXT PRIMARY KEY,
        last_seq INTEGER NOT NULL CHECK (last_seq >= -1)
    )
    """,
    """
    CREATE TABLE traces (
        trace_id TEXT NOT NULL,
        span_id TEXT NOT NULL,
        context_json TEXT NOT NULL,
        fingerprint TEXT NOT NULL,
        created_at_unix_s REAL NOT NULL,
        updated_at_unix_s REAL NOT NULL,
        PRIMARY KEY (trace_id, span_id)
    )
    """,
    """
    CREATE TABLE dispatch_records (
        idempotency_key TEXT PRIMARY KEY,
        task_id TEXT NOT NULL UNIQUE,
        request_fingerprint TEXT NOT NULL,
        state TEXT NOT NULL CHECK (state IN ('pending', 'dispatched')),
        created_at_unix_s REAL NOT NULL,
        updated_at_unix_s REAL NOT NULL,
        dispatched_at_unix_s REAL
    )
    """,
)

_RECORD_COLUMNS = (
    "seq, namespace, dedupe_key, payload_json, fingerprint, trace_id, created_at_unix_s"
)
_SNAPSHOT_COLUMNS = (
    "component, snapshot_key, revision, body_json, fingerprint, updated_at_unix_s"
)
_FENCING_COLUMNS = "resource_ref, token, holder_id, lease_id, updated_at_unix_s"
_TRACE_COLUMNS = (
    "trace_id, span_id, context_json, fingerprint, created_at_unix_s, updated_at_unix_s"
)
_DISPATCH_COLUMNS = (
    "task_id, idempotency_key, request_fingerprint, state, created_at_unix_s, "
    "updated_at_unix_s, dispatched_at_unix_s"
)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class StateStoreError(Exception):
    """Base class for durable state store failures."""


class StateStoreValidationError(StateStoreError, ValueError):
    """Invalid caller input or a malformed snapshot passed to a helper."""


class StateStoreConflictError(StateStoreError):
    """A dedupe key was reused with different content, or an invariant failed."""


class StateStoreCorruptionError(StateStoreError):
    """Persisted bytes are malformed, fail fingerprint verification or are not a store."""


class StateStoreNotFoundError(StateStoreError):
    """A requested snapshot does not exist."""


class StateStoreClosedError(StateStoreError):
    """The store has been closed."""


class StateStoreCursorError(StateStoreConflictError):
    """Base class for run-event cursor violations."""


class RunEventGapError(StateStoreCursorError):
    """A run event leaves a gap after the durable cursor."""


class RunEventNonMonotonicError(StateStoreCursorError):
    """A run event is not strictly after the durable cursor."""


# ---------------------------------------------------------------------------
# Value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StoredRecord:
    """One durable, deduplicated record decoded and fingerprint-verified."""

    namespace: str
    dedupe_key: str
    seq: int
    payload: dict[str, Any]
    fingerprint: str
    trace_id: str | None
    created_at_unix_s: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "namespace": self.namespace,
            "dedupe_key": self.dedupe_key,
            "seq": self.seq,
            "payload": copy.deepcopy(self.payload),
            "fingerprint": self.fingerprint,
            "trace_id": self.trace_id,
            "created_at_unix_s": self.created_at_unix_s,
        }


@dataclass(frozen=True)
class RecordResult:
    """Outcome of an idempotent append; ``appended=False`` means an exact replay."""

    record: StoredRecord
    appended: bool

    @property
    def duplicate(self) -> bool:
        return not self.appended


@dataclass(frozen=True)
class SnapshotState:
    """A durable manager snapshot with revision and verified fingerprint."""

    component: str
    key: str
    revision: int
    snapshot: dict[str, Any]
    fingerprint: str
    updated_at_unix_s: float


@dataclass(frozen=True)
class SnapshotResult:
    """Outcome of an idempotent snapshot upsert."""

    state: SnapshotState
    updated: bool

    @property
    def duplicate(self) -> bool:
        return not self.updated

    @property
    def revision(self) -> int:
        return self.state.revision

    @property
    def snapshot(self) -> dict[str, Any]:
        return self.state.snapshot


@dataclass(frozen=True)
class RunCursor:
    """Durable per-run event cursor; ``last_seq == -1`` means no events."""

    run_id: str
    last_seq: int = -1

    @property
    def next_seq(self) -> int:
        return self.last_seq + 1

    @property
    def has_events(self) -> bool:
        return self.last_seq >= 0


@dataclass(frozen=True)
class TraceWriteResult:
    """Outcome of saving one trace context/span."""

    context: TraceContext
    created: bool


@dataclass(frozen=True)
class DispatchWriteResult:
    """Outcome of registering a dispatch record."""

    record: DispatchRecord
    created: bool


@dataclass(frozen=True)
class FencingState:
    """Persisted fencing token and last known holder for one resource."""

    resource_ref: str
    token: int
    holder_id: str | None
    lease_id: str | None
    updated_at_unix_s: float


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _require_text(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StateStoreValidationError(f"{name} must be a non-empty string")
    return value


def _require_optional_text(name: str, value: object) -> str | None:
    if value is None:
        return None
    return _require_text(name, value)


def _require_int(name: str, value: object, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise StateStoreValidationError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise StateStoreValidationError(f"{name} must be >= {minimum}")
    return value


def _require_time(name: str, value: object) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or float(value) < 0.0
    ):
        raise StateStoreValidationError(f"{name} must be a finite non-negative number")
    return float(value)


def _require_trace_id(name: str, value: object) -> str:
    if not isinstance(value, str) or _TRACE_ID_RE.fullmatch(value) is None:
        raise StateStoreValidationError(f"{name} must be 32 lowercase hex characters")
    return value


def _require_optional_trace_id(name: str, value: object) -> str | None:
    if value is None:
        return None
    return _require_trace_id(name, value)


def _require_span_id(name: str, value: object) -> str:
    if not isinstance(value, str) or _SPAN_ID_RE.fullmatch(value) is None:
        raise StateStoreValidationError(f"{name} must be 16 lowercase hex characters")
    return value


def _require_mapping(name: str, value: object) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise StateStoreValidationError(f"{name} must be a mapping")
    return value


def _encode_dedupe_key(key: object) -> str:
    if isinstance(key, str) and key.strip():
        return "s:" + key
    if isinstance(key, (tuple, list)) and key:
        parts: list[str | int] = []
        for part in key:
            if isinstance(part, bool) or not isinstance(part, (str, int)):
                raise StateStoreValidationError(
                    "dedupe key parts must be strings or integers"
                )
            if isinstance(part, str):
                if not part.strip():
                    raise StateStoreValidationError(
                        "dedupe key string parts must be non-empty"
                    )
                parts.append(part)
            else:
                parts.append(part)
        try:
            return "t:" + canonical_json(parts)
        except SchemaError as exc:
            raise StateStoreValidationError(f"invalid dedupe key: {exc}") from exc
    raise StateStoreValidationError(
        "dedupe key must be a non-empty string or a non-empty tuple/list of strings/ints"
    )


def _prepare_payload(payload: object) -> tuple[dict[str, Any], str, str]:
    if not isinstance(payload, Mapping):
        raise StateStoreValidationError("payload must be a JSON object mapping")
    try:
        payload_json = canonical_json(dict(payload))
        normalized = json.loads(payload_json)
    except (SchemaError, TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"payload must be JSON-serializable: {exc}"
        ) from exc
    if not isinstance(normalized, dict):
        raise StateStoreValidationError("payload must be a JSON object mapping")
    try:
        fingerprint = compute_fingerprint(normalized)
    except SchemaError as exc:
        raise StateStoreValidationError(
            f"payload must be JSON-serializable: {exc}"
        ) from exc
    return normalized, payload_json, fingerprint


def _prepare_snapshot(snapshot: object) -> tuple[dict[str, Any], str, str]:
    if not isinstance(snapshot, Mapping):
        raise StateStoreValidationError("snapshot must be a JSON object mapping")
    try:
        body_json = canonical_json(dict(snapshot))
        normalized = json.loads(body_json)
    except (SchemaError, TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"snapshot must be JSON-serializable: {exc}"
        ) from exc
    if not isinstance(normalized, dict):
        raise StateStoreValidationError("snapshot must be a JSON object mapping")
    try:
        if "fingerprint" in normalized:
            embedded = normalized["fingerprint"]
            if not isinstance(embedded, str):
                raise StateStoreValidationError(
                    "snapshot fingerprint must be a string"
                )
            expected = compute_fingerprint(
                {key: value for key, value in normalized.items() if key != "fingerprint"}
            )
            if embedded != expected:
                raise StateStoreValidationError(
                    "snapshot fingerprint does not match its body; refusing to persist"
                )
            fingerprint = expected
        else:
            fingerprint = compute_fingerprint(normalized)
    except SchemaError as exc:
        raise StateStoreValidationError(
            f"snapshot must be JSON-serializable: {exc}"
        ) from exc
    return normalized, body_json, fingerprint


def _snapshot_source(state: object) -> Mapping[str, Any]:
    if isinstance(state, Mapping):
        return state
    snapshot_method = getattr(state, "snapshot", None)
    if callable(snapshot_method):
        produced = snapshot_method()
        if isinstance(produced, Mapping):
            return produced
        raise StateStoreValidationError("snapshot() must return a mapping")
    raise StateStoreValidationError(
        "snapshot state must be a mapping or expose a snapshot() method"
    )


def _validate_component(component: object) -> str:
    text = _require_text("component", component)
    if text not in SNAPSHOT_COMPONENTS:
        raise StateStoreValidationError(
            f"component must be one of {SNAPSHOT_COMPONENTS}; got {text!r}"
        )
    return text


def _coerce_schedule_decision(value: object) -> ScheduleDecision:
    if isinstance(value, ScheduleDecision):
        return value
    if isinstance(value, Mapping):
        try:
            return ScheduleDecision.from_dict(value)
        except (SchemaError, TypeError, ValueError) as exc:
            raise StateStoreValidationError(
                f"invalid ScheduleDecision: {exc}"
            ) from exc
    raise StateStoreValidationError(
        "schedule decision must be a ScheduleDecision or mapping"
    )


def _coerce_plan_evidence(value: object) -> PlanEvidence:
    if isinstance(value, PlanEvidence):
        return value
    if isinstance(value, Mapping):
        try:
            return PlanEvidence.from_dict(value)
        except (SchemaError, TypeError, ValueError) as exc:
            raise StateStoreValidationError(
                f"invalid PlanEvidence: {exc}"
            ) from exc
    raise StateStoreValidationError("plan evidence must be a PlanEvidence or mapping")


def _coerce_resource_lease(value: object) -> ResourceLeaseRecord:
    if isinstance(value, ResourceLeaseRecord):
        return value
    if isinstance(value, Mapping):
        try:
            return ResourceLeaseRecord.from_dict(value)
        except (SchemaError, TypeError, ValueError) as exc:
            raise StateStoreValidationError(
                f"invalid ResourceLease: {exc}"
            ) from exc
    raise StateStoreValidationError("lease must be a ResourceLease or mapping")


def _coerce_approval_event(value: object) -> ApprovalEvent:
    if isinstance(value, ApprovalEvent):
        return value
    if isinstance(value, Mapping):
        try:
            return ApprovalEvent.from_dict(value)
        except (SchemaError, TypeError, ValueError) as exc:
            raise StateStoreValidationError(
                f"invalid ApprovalEvent: {exc}"
            ) from exc
    raise StateStoreValidationError("approval event must be an ApprovalEvent or mapping")


def _normalize_run_event(event: object) -> dict[str, Any]:
    if isinstance(event, Mapping):
        allowed = {"run_id", "seq", "kind", "payload"}
        unknown = sorted(str(key) for key in event if key not in allowed)
        if unknown:
            raise StateStoreValidationError(
                f"run event mapping has unknown field(s): {unknown}"
            )
        run_id = event.get("run_id", _MISSING)
        seq = event.get("seq", _MISSING)
        kind = event.get("kind", _MISSING)
        payload = event.get("payload", {})
    elif isinstance(event, (str, bytes, int, float, bool)) or event is None:
        raise StateStoreValidationError("run event must be an object or mapping")
    else:
        run_id = getattr(event, "run_id", _MISSING)
        seq = getattr(event, "seq", _MISSING)
        kind = getattr(event, "kind", _MISSING)
        payload = getattr(event, "payload", {})
    for field_name, value in (("run_id", run_id), ("seq", seq), ("kind", kind)):
        if value is _MISSING:
            raise StateStoreValidationError(
                f"run event is missing required field {field_name!r}"
            )
    run_id = _require_text("run_id", run_id)
    seq = _require_int("seq", seq, minimum=0)
    if kind not in RUN_EVENT_KINDS:
        raise StateStoreValidationError(
            f"run event kind must be one of {RUN_EVENT_KINDS}; got {kind!r}"
        )
    if not isinstance(payload, Mapping):
        raise StateStoreValidationError("run event payload must be a mapping")
    return {"run_id": run_id, "seq": seq, "kind": kind, "payload": dict(payload)}


def _normalize_harness_result(result: object) -> dict[str, Any]:
    if isinstance(result, Mapping):
        allowed = {"task_id", "run_id", "status", "output", "artifacts", "error"}
        unknown = sorted(str(key) for key in result if key not in allowed)
        if unknown:
            raise StateStoreValidationError(
                f"harness result mapping has unknown field(s): {unknown}"
            )
        task_id = result.get("task_id", _MISSING)
        run_id = result.get("run_id", _MISSING)
        status = result.get("status", _MISSING)
        output = result.get("output", {})
        artifacts = result.get("artifacts", ())
        error = result.get("error")
    elif isinstance(result, (str, bytes, int, float, bool)) or result is None:
        raise StateStoreValidationError("harness result must be an object or mapping")
    else:
        task_id = getattr(result, "task_id", _MISSING)
        run_id = getattr(result, "run_id", _MISSING)
        status = getattr(result, "status", _MISSING)
        output = getattr(result, "output", {})
        artifacts = getattr(result, "artifacts", ())
        error = getattr(result, "error", None)
    for field_name, value in (
        ("task_id", task_id),
        ("run_id", run_id),
        ("status", status),
    ):
        if value is _MISSING:
            raise StateStoreValidationError(
                f"harness result is missing required field {field_name!r}"
            )
    task_id = _require_text("task_id", task_id)
    run_id = _require_text("run_id", run_id)
    if status not in HARNESS_RESULT_STATUSES:
        raise StateStoreValidationError(
            f"harness result status must be one of {HARNESS_RESULT_STATUSES}; got {status!r}"
        )
    if not isinstance(output, Mapping):
        raise StateStoreValidationError("harness result output must be a mapping")
    if isinstance(artifacts, (str, bytes)) or not isinstance(artifacts, (list, tuple)):
        raise StateStoreValidationError(
            "harness result artifacts must be a list or tuple of strings"
        )
    artifact_list: list[str] = []
    for artifact in artifacts:
        artifact_list.append(_require_text("artifact", artifact))
    if error is not None and not isinstance(error, str):
        raise StateStoreValidationError(
            "harness result error must be a string or None"
        )
    return {
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "output": dict(output),
        "artifacts": artifact_list,
        "error": error,
    }


def _validate_snapshot_body(
    component: str, snapshot: object, required_keys: tuple[str, ...]
) -> dict[str, Any]:
    if not isinstance(snapshot, Mapping):
        raise StateStoreValidationError(f"{component} snapshot must be a mapping")
    missing = [key for key in required_keys if key not in snapshot]
    if missing:
        raise StateStoreValidationError(
            f"{component} snapshot is missing required key(s): {missing}"
        )
    data = copy.deepcopy(dict(snapshot))
    if "fingerprint" in data:
        embedded = data["fingerprint"]
        if not isinstance(embedded, str):
            raise StateStoreValidationError(
                f"{component} snapshot fingerprint must be a string"
            )
        try:
            expected = compute_fingerprint(
                {key: value for key, value in data.items() if key != "fingerprint"}
            )
        except SchemaError as exc:
            raise StateStoreValidationError(
                f"{component} snapshot is not JSON-serializable: {exc}"
            ) from exc
        if embedded != expected:
            raise StateStoreValidationError(
                f"{component} snapshot fingerprint mismatch; refusing to restore"
            )
    return data


def _snapshot_list(name: str, value: object) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        raise StateStoreValidationError(f"snapshot {name} must be a list")
    items: list[Mapping[str, Any]] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise StateStoreValidationError(
                f"snapshot {name} entries must be mappings"
            )
        items.append(item)
    return items


def _snapshot_mapping(name: str, value: object) -> dict[str, Mapping[str, Any]]:
    if not isinstance(value, Mapping):
        raise StateStoreValidationError(f"snapshot {name} must be a mapping")
    result: dict[str, Mapping[str, Any]] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not key:
            raise StateStoreValidationError(
                f"snapshot {name} keys must be non-empty strings"
            )
        if not isinstance(item, Mapping):
            raise StateStoreValidationError(
                f"snapshot {name} entries must be mappings"
            )
        result[key] = item
    return result


# ---------------------------------------------------------------------------
# Governance manager restore helpers
# ---------------------------------------------------------------------------


def restore_budget_ledger(
    snapshot: object, *, clock: Callable[[], float] | None = None
) -> BudgetLedgerManager:
    """Rebuild a ``governance.BudgetLedger`` from a verified snapshot."""
    body = _validate_snapshot_body(
        "budget_ledger",
        snapshot,
        ("ledgers", "reservations", "settlements", "events"),
    )
    manager = BudgetLedgerManager(clock=clock)
    ledgers = _snapshot_list("ledgers", body["ledgers"])
    reservations = _snapshot_list("reservations", body["reservations"])
    settlements = _snapshot_list("settlements", body["settlements"])
    events = _snapshot_list("events", body["events"])
    try:
        for item in ledgers:
            record = BudgetLedgerRecord.from_dict(item)
            key = (record.task_id, record.currency)
            if key in manager._ledgers:
                raise StateStoreValidationError(
                    f"duplicate budget ledger for task {record.task_id!r}/{record.currency!r}"
                )
            manager._ledgers[key] = record
            manager._ledger_ids[record.ledger_id] = key
        for item in reservations:
            record = ReservationRecord(**dict(item))
            if record.reservation_id in manager._reservations:
                raise StateStoreValidationError(
                    f"duplicate reservation {record.reservation_id!r}"
                )
            manager._reservations[record.reservation_id] = record
        for item in settlements:
            record = SettlementReceipt(**dict(item))
            manager._settlements[record.settlement_key] = record
    except StateStoreValidationError:
        raise
    except (SchemaError, TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"invalid budget_ledger snapshot: {exc}"
        ) from exc
    manager._settlement_by_reservation = {
        record.reservation_id: record.settlement_key
        for record in manager._reservations.values()
        if record.settlement_key is not None
    }
    manager._events = [dict(item) for item in events]
    return manager


def restore_resource_lease(
    snapshot: object,
    *,
    clock: Callable[[], float] | None = None,
    fencing_tokens: Mapping[str, int] | None = None,
) -> ResourceLeaseManager:
    """Rebuild a ``governance.ResourceLease`` manager from a snapshot.

    ``fencing_tokens`` lets the caller merge tokens from the durable fencing
    table so a restored manager never regresses below a persisted token.
    """
    body = _validate_snapshot_body(
        "resource_lease",
        snapshot,
        ("leases", "states", "current", "fencing_tokens", "receipts", "events"),
    )
    manager = ResourceLeaseManager(clock=clock)
    leases_raw = _snapshot_mapping("leases", body["leases"])
    receipts_raw = _snapshot_mapping("receipts", body["receipts"])
    states_raw = _require_mapping("states", body["states"])
    current_raw = _require_mapping("current", body["current"])
    tokens_raw = _require_mapping("fencing_tokens", body["fencing_tokens"])
    events = _snapshot_list("events", body["events"])
    try:
        for lease_id, item in leases_raw.items():
            record = ResourceLeaseRecord.from_dict(item)
            if record.lease_id != lease_id:
                raise StateStoreValidationError(
                    f"lease snapshot key {lease_id!r} does not match lease_id "
                    f"{record.lease_id!r}"
                )
            manager._leases[lease_id] = record
        for lease_id, state in states_raw.items():
            lease_key = _require_text("lease_id", lease_id)
            if lease_key not in manager._leases:
                raise StateStoreValidationError(
                    f"lease state references unknown lease {lease_key!r}"
                )
            manager._states[lease_key] = _require_text("lease state", state)
        for resource_ref, lease_id in current_raw.items():
            resource_key = _require_text("resource_ref", resource_ref)
            lease_key = _require_text("lease_id", lease_id)
            if lease_key not in manager._leases:
                raise StateStoreValidationError(
                    f"current lease references unknown lease {lease_key!r}"
                )
            manager._current[resource_key] = lease_key
        tokens: dict[str, int] = {}
        for resource_ref, token in tokens_raw.items():
            ref = _require_text("resource_ref", resource_ref)
            tokens[ref] = _require_int("fencing_token", token, minimum=0)
        if fencing_tokens is not None:
            for resource_ref, token in fencing_tokens.items():
                ref = _require_text("resource_ref", resource_ref)
                value = _require_int("fencing_token", token, minimum=0)
                tokens[ref] = max(tokens.get(ref, 0), value)
        manager._last_token = tokens
        for lease_id, item in receipts_raw.items():
            receipt = LeaseReleaseReceipt(**dict(item))
            manager._receipts[lease_id] = receipt
    except StateStoreValidationError:
        raise
    except (SchemaError, TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"invalid resource_lease snapshot: {exc}"
        ) from exc
    manager._events = [dict(item) for item in events]
    return manager


def restore_approval_gate(
    snapshot: object, *, clock: Callable[[], float] | None = None
) -> ApprovalGate:
    """Rebuild a ``governance.ApprovalGate`` from a verified snapshot."""
    body = _validate_snapshot_body(
        "approval_gate", snapshot, ("requests", "events")
    )
    manager = ApprovalGate(clock=clock)
    requests = _snapshot_list("requests", body["requests"])
    audit_events = _snapshot_list("events", body["events"])
    try:
        for item in requests:
            raw_events = _snapshot_list("events", item.get("events", []))
            events = tuple(ApprovalEvent.from_dict(event) for event in raw_events)
            request = ApprovalRequest(
                approval_id=item["approval_id"],
                task_id=item["task_id"],
                task_digest=item["task_digest"],
                policy_version=item["policy_version"],
                action_fingerprint=item["action_fingerprint"],
                requested_by=item["requested_by"],
                expires_at_unix_s=item["expires_at_unix_s"],
                created_at_unix_s=item["created_at_unix_s"],
                state=item["state"],
                events=events,
                decided_by=item.get("decided_by"),
                decision_reason=item.get("decision_reason"),
            )
            if request.approval_id in manager._requests:
                raise StateStoreValidationError(
                    f"duplicate approval request {request.approval_id!r}"
                )
            manager._requests[request.approval_id] = request
            manager._by_key[
                (request.task_id, request.task_digest, request.policy_version)
            ] = request.approval_id
        for item in audit_events:
            manager._audit_events.append(ApprovalEvent.from_dict(item))
    except StateStoreValidationError:
        raise
    except (SchemaError, KeyError, TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"invalid approval_gate snapshot: {exc}"
        ) from exc
    return manager


def restore_idempotency_store(
    snapshot: object, *, clock: Callable[[], float] | None = None
) -> IdempotencyStore:
    """Rebuild a ``governance.IdempotencyStore`` from a verified snapshot."""
    body = _validate_snapshot_body(
        "idempotency_store", snapshot, ("records", "events")
    )
    manager = IdempotencyStore(clock=clock)
    records = _snapshot_list("records", body["records"])
    events = _snapshot_list("events", body["events"])
    try:
        for item in records:
            record = DispatchRecord(**dict(item))
            if record.idempotency_key in manager._by_key:
                raise StateStoreValidationError(
                    f"duplicate dispatch record {record.idempotency_key!r}"
                )
            manager._by_key[record.idempotency_key] = record
            manager._key_by_task[record.task_id] = record.idempotency_key
    except StateStoreValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise StateStoreValidationError(
            f"invalid idempotency_store snapshot: {exc}"
        ) from exc
    manager._events = [dict(item) for item in events]
    return manager


# ---------------------------------------------------------------------------
# Durable state store
# ---------------------------------------------------------------------------


class StateStore:
    """SQLite-backed durable control-plane state store.

    The store is safe to reopen from a new process/instance.  Writes are
    serialized in-process by an RLock and across connections by SQLite
    transactions (``BEGIN IMMEDIATE``) with ``synchronous=FULL``.
    """

    def __init__(
        self,
        path: str | pathlib.Path,
        *,
        clock: Callable[[], float] | None = None,
        busy_timeout_ms: int = 5000,
    ) -> None:
        if isinstance(path, pathlib.Path):
            candidate = path
        elif isinstance(path, str) and path.strip() and path != ":memory:":
            candidate = pathlib.Path(path)
        else:
            raise StateStoreValidationError(
                "path must be a non-empty filesystem path (not :memory:)"
            )
        if candidate.exists() and not candidate.is_file():
            raise StateStoreValidationError(
                f"state store path is not a regular file: {candidate}"
            )
        try:
            candidate.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StateStoreError(
                f"cannot create state store directory {candidate.parent}: {exc}"
            ) from exc
        self._path = candidate
        self._lock = threading.RLock()
        self._clock = clock if clock is not None else time.time
        self._tx_depth = 0
        self._closed = False
        self._conn: sqlite3.Connection | None = None
        timeout_s = _require_int("busy_timeout_ms", busy_timeout_ms, minimum=0) / 1000.0
        try:
            connection = sqlite3.connect(
                str(candidate), timeout=timeout_s, isolation_level=None
            )
        except sqlite3.Error as exc:
            raise StateStoreError(
                f"cannot open state store {candidate}: {exc}"
            ) from exc
        self._conn = connection
        try:
            self._execute("PRAGMA journal_mode=DELETE")
            self._execute("PRAGMA synchronous=FULL")
            self._execute("PRAGMA foreign_keys=ON")
            self._execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            self._init_schema()
            check = self._fetchone("PRAGMA quick_check")
            if check is None or check[0] != "ok":
                raise StateStoreCorruptionError(
                    f"state store {candidate} failed integrity check: {check!r}"
                )
        except BaseException:
            try:
                connection.close()
            except sqlite3.Error:
                pass
            self._conn = None
            self._closed = True
            raise

    # -- lifecycle ---------------------------------------------------------

    @property
    def path(self) -> pathlib.Path:
        return self._path

    @property
    def closed(self) -> bool:
        return self._closed

    def close(self) -> None:
        with self._lock:
            if self._conn is None:
                self._closed = True
                return
            if self._tx_depth > 0:
                try:
                    self._execute("ROLLBACK")
                except StateStoreError:
                    pass
                self._tx_depth = 0
            try:
                self._conn.close()
            except sqlite3.Error as exc:
                raise StateStoreError(f"cannot close state store: {exc}") from exc
            finally:
                self._conn = None
                self._closed = True

    def __enter__(self) -> "StateStore":
        self._require_open()
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()

    def _require_open(self) -> sqlite3.Connection:
        if self._conn is None or self._closed:
            raise StateStoreClosedError("state store is closed")
        return self._conn

    @staticmethod
    def _map_db_error(exc: sqlite3.Error) -> StateStoreError:
        message = str(exc)
        lowered = message.lower()
        if isinstance(exc, sqlite3.IntegrityError):
            return StateStoreConflictError(f"state store integrity error: {message}")
        if isinstance(exc, sqlite3.OperationalError) and (
            "locked" in lowered or "busy" in lowered
        ):
            return StateStoreError(f"state store database busy: {message}")
        if isinstance(exc, sqlite3.DatabaseError) and "readonly" not in lowered:
            return StateStoreCorruptionError(f"state store database error: {message}")
        return StateStoreError(f"state store SQLite error: {message}")

    def _execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        connection = self._require_open()
        try:
            return connection.execute(sql, params)
        except sqlite3.Error as exc:
            raise self._map_db_error(exc) from exc

    def _fetchone(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        cursor = self._execute(sql, params)
        try:
            return cursor.fetchone()
        except sqlite3.Error as exc:
            raise self._map_db_error(exc) from exc

    def _fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[Any]:
        cursor = self._execute(sql, params)
        try:
            return cursor.fetchall()
        except sqlite3.Error as exc:
            raise self._map_db_error(exc) from exc

    def _init_schema(self) -> None:
        rows = self._fetchall(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%'"
        )
        tables = {row[0] for row in rows}
        if not tables:
            with self.transaction():
                for statement in _SCHEMA_STATEMENTS:
                    self._execute(statement)
                self._execute(
                    "INSERT INTO meta (key, value) VALUES ('schema_version', ?)",
                    (STATE_STORE_SCHEMA_VERSION,),
                )
            return
        if "meta" not in tables:
            raise StateStoreCorruptionError(
                "existing SQLite database is not an AIHub state store (missing meta table)"
            )
        row = self._fetchone("SELECT value FROM meta WHERE key = 'schema_version'")
        if row is None:
            raise StateStoreCorruptionError(
                "existing AIHub state store is missing its schema_version"
            )
        if row[0] != STATE_STORE_SCHEMA_VERSION:
            raise StateStoreCorruptionError(
                f"unsupported state store schema version {row[0]!r}; "
                f"expected {STATE_STORE_SCHEMA_VERSION!r}"
            )
        missing = sorted(_REQUIRED_TABLES - tables)
        if missing:
            raise StateStoreCorruptionError(
                f"state store is missing required table(s): {missing}"
            )

    @contextmanager
    def transaction(self) -> Iterator["StateStore"]:
        """Atomic unit of work; nested calls join the outermost transaction."""
        with self._lock:
            self._require_open()
            if self._tx_depth > 0:
                self._tx_depth += 1
                try:
                    yield self
                finally:
                    self._tx_depth -= 1
                return
            self._execute("BEGIN IMMEDIATE")
            self._tx_depth = 1
            try:
                yield self
            except BaseException:
                self._tx_depth = 0
                try:
                    self._execute("ROLLBACK")
                except StateStoreError:
                    pass
                raise
            else:
                self._tx_depth = 0
                try:
                    self._execute("COMMIT")
                except BaseException:
                    try:
                        self._execute("ROLLBACK")
                    except StateStoreError:
                        pass
                    raise

    def _now(self, now_unix_s: float | None) -> float:
        raw = self._clock() if now_unix_s is None else now_unix_s
        return _require_time("now_unix_s", raw)

    # -- records: decode / query primitives --------------------------------

    @staticmethod
    def _decode_record_row(row: Any) -> StoredRecord:
        (
            seq,
            namespace,
            dedupe_key,
            payload_json,
            fingerprint,
            trace_id,
            created_at_unix_s,
        ) = row
        try:
            payload = json.loads(payload_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise StateStoreCorruptionError(
                f"record {namespace!r}/{dedupe_key!r} has corrupt payload JSON: {exc}"
            ) from exc
        if not isinstance(payload, dict):
            raise StateStoreCorruptionError(
                f"record {namespace!r}/{dedupe_key!r} payload is not a JSON object"
            )
        try:
            actual = compute_fingerprint(payload)
        except SchemaError as exc:
            raise StateStoreCorruptionError(
                f"record {namespace!r}/{dedupe_key!r} payload is invalid: {exc}"
            ) from exc
        if actual != fingerprint:
            raise StateStoreCorruptionError(
                f"record {namespace!r}/{dedupe_key!r} fingerprint mismatch"
            )
        return StoredRecord(
            namespace=namespace,
            dedupe_key=dedupe_key,
            seq=int(seq),
            payload=payload,
            fingerprint=fingerprint,
            trace_id=trace_id,
            created_at_unix_s=float(created_at_unix_s),
        )

    def _get_record_locked(
        self, namespace: str, encoded_key: str
    ) -> StoredRecord | None:
        row = self._fetchone(
            f"SELECT {_RECORD_COLUMNS} FROM records WHERE namespace = ? AND dedupe_key = ?",
            (namespace, encoded_key),
        )
        if row is None:
            return None
        return self._decode_record_row(row)

    def _insert_record_locked(
        self,
        namespace: str,
        encoded_key: str,
        payload_json: str,
        fingerprint: str,
        trace_id: str | None,
        now: float,
    ) -> StoredRecord:
        cursor = self._execute(
            "INSERT INTO records "
            "(namespace, dedupe_key, payload_json, fingerprint, trace_id, created_at_unix_s) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (namespace, encoded_key, payload_json, fingerprint, trace_id, now),
        )
        row = self._fetchone(
            f"SELECT {_RECORD_COLUMNS} FROM records WHERE seq = ?",
            (cursor.lastrowid,),
        )
        if row is None:
            raise StateStoreCorruptionError("inserted record disappeared")
        return self._decode_record_row(row)

    def append_record(
        self,
        namespace: object,
        dedupe_key: object,
        payload: object,
        *,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        """Idempotently append a JSON record deduplicated by (namespace, key)."""
        ns = _require_text("namespace", namespace)
        encoded_key = _encode_dedupe_key(dedupe_key)
        _, payload_json, fingerprint = _prepare_payload(payload)
        trace = _require_optional_trace_id("trace_id", trace_id)
        now = self._now(now_unix_s)
        with self.transaction():
            existing = self._get_record_locked(ns, encoded_key)
            if existing is not None:
                if existing.fingerprint != fingerprint:
                    raise StateStoreConflictError(
                        f"record {ns!r}/{dedupe_key!r} already exists with different content"
                    )
                return RecordResult(record=existing, appended=False)
            record = self._insert_record_locked(
                ns, encoded_key, payload_json, fingerprint, trace, now
            )
            return RecordResult(record=record, appended=True)

    def get_record(self, namespace: object, dedupe_key: object) -> StoredRecord | None:
        ns = _require_text("namespace", namespace)
        encoded_key = _encode_dedupe_key(dedupe_key)
        with self._lock:
            return self._get_record_locked(ns, encoded_key)

    def list_records(
        self,
        namespace: object | None = None,
        *,
        after_seq: int | None = None,
        limit: int | None = None,
    ) -> tuple[StoredRecord, ...]:
        ns = None if namespace is None else _require_text("namespace", namespace)
        after = (
            None
            if after_seq is None
            else _require_int("after_seq", after_seq, minimum=0)
        )
        max_rows = None if limit is None else _require_int("limit", limit, minimum=1)
        clauses: list[str] = []
        params: list[Any] = []
        if ns is not None:
            clauses.append("namespace = ?")
            params.append(ns)
        if after is not None:
            clauses.append("seq > ?")
            params.append(after)
        sql = f"SELECT {_RECORD_COLUMNS} FROM records"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY seq ASC"
        if max_rows is not None:
            sql += " LIMIT ?"
            params.append(max_rows)
        with self._lock:
            rows = self._fetchall(sql, tuple(params))
            return tuple(self._decode_record_row(row) for row in rows)

    def record_count(self, namespace: object | None = None) -> int:
        with self._lock:
            if namespace is None:
                row = self._fetchone("SELECT COUNT(*) FROM records")
            else:
                row = self._fetchone(
                    "SELECT COUNT(*) FROM records WHERE namespace = ?",
                    (_require_text("namespace", namespace),),
                )
            return int(row[0]) if row is not None else 0

    # -- typed record appenders --------------------------------------------

    def append_schedule_decision(
        self,
        decision: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        obj = _coerce_schedule_decision(decision)
        key: object = (
            ("schedule_decision", obj.decision_id, obj.policy_version, obj.estimator_version)
            if dedupe_key is None
            else dedupe_key
        )
        return self.append_record(
            "schedule_decision",
            key,
            obj.to_dict(),
            trace_id=trace_id,
            now_unix_s=now_unix_s,
        )

    def append_plan_evidence(
        self,
        evidence: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        obj = _coerce_plan_evidence(evidence)
        key: object = (
            (
                "plan_evidence",
                obj.evidence_id,
                obj.plan_id,
                obj.plan_version,
                obj.replan_round,
                obj.policy_version,
                obj.estimator_version,
            )
            if dedupe_key is None
            else dedupe_key
        )
        return self.append_record(
            "plan_evidence",
            key,
            obj.to_dict(),
            trace_id=trace_id,
            now_unix_s=now_unix_s,
        )

    def append_approval_event(
        self,
        event: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        obj = _coerce_approval_event(event)
        key: object = (
            ("approval_event", obj.approval_id, obj.seq)
            if dedupe_key is None
            else dedupe_key
        )
        return self.append_record(
            "approval_event",
            key,
            obj.to_dict(),
            trace_id=trace_id,
            now_unix_s=now_unix_s,
        )

    def append_resource_lease(
        self,
        lease: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        """Append a lease record and advance its resource fencing token.

        A duplicate exact record is a no-op; a new record whose fencing token
        is not strictly greater than the durable token raises
        ``StaleFencingTokenError`` without writing anything.
        """
        obj = _coerce_resource_lease(lease)
        namespace = "resource_lease"
        key: object = (
            ("resource_lease", obj.lease_id) if dedupe_key is None else dedupe_key
        )
        encoded_key = _encode_dedupe_key(key)
        _, payload_json, fingerprint = _prepare_payload(obj.to_dict())
        trace = _require_optional_trace_id("trace_id", trace_id)
        now = self._now(now_unix_s)
        with self.transaction():
            existing = self._get_record_locked(namespace, encoded_key)
            if existing is not None:
                if existing.fingerprint != fingerprint:
                    raise StateStoreConflictError(
                        f"record {namespace!r}/{key!r} already exists with different content"
                    )
                return RecordResult(record=existing, appended=False)
            current = self._fencing_token_locked(obj.resource_id)
            if obj.fencing_token <= current:
                raise StaleFencingTokenError(
                    f"lease {obj.lease_id!r} reuses stale fencing_token "
                    f"{obj.fencing_token} for resource {obj.resource_id!r} "
                    f"(current {current})"
                )
            self._write_fencing_locked(
                obj.resource_id,
                obj.fencing_token,
                holder_id=obj.holder_id,
                lease_id=obj.lease_id,
                now=now,
            )
            record = self._insert_record_locked(
                namespace, encoded_key, payload_json, fingerprint, trace, now
            )
            return RecordResult(record=record, appended=True)

    def append_run_event(
        self,
        event: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        """Append a run event with fail-closed monotonic per-run cursor handling."""
        normalized = _normalize_run_event(event)
        namespace = "run_event"
        run_id = normalized["run_id"]
        seq = normalized["seq"]
        key: object = (
            ("run_event", run_id, seq) if dedupe_key is None else dedupe_key
        )
        encoded_key = _encode_dedupe_key(key)
        _, payload_json, fingerprint = _prepare_payload(normalized)
        trace = _require_optional_trace_id("trace_id", trace_id)
        now = self._now(now_unix_s)
        with self.transaction():
            existing = self._get_record_locked(namespace, encoded_key)
            if existing is not None:
                if existing.fingerprint != fingerprint:
                    raise StateStoreConflictError(
                        f"run_event for run {run_id!r} seq {seq} already exists "
                        "with different content"
                    )
                return RecordResult(record=existing, appended=False)
            row = self._fetchone(
                "SELECT last_seq FROM cursors WHERE run_id = ?", (run_id,)
            )
            last_seq = int(row[0]) if row is not None else -1
            if seq > last_seq + 1:
                raise RunEventGapError(
                    f"run {run_id!r}: event seq {seq} leaves a gap after last_seq {last_seq}"
                )
            if seq <= last_seq:
                raise RunEventNonMonotonicError(
                    f"run {run_id!r}: event seq {seq} is not monotonic after last_seq {last_seq}"
                )
            record = self._insert_record_locked(
                namespace, encoded_key, payload_json, fingerprint, trace, now
            )
            self._execute(
                "INSERT INTO cursors (run_id, last_seq) VALUES (?, ?) "
                "ON CONFLICT (run_id) DO UPDATE SET last_seq = excluded.last_seq",
                (run_id, seq),
            )
            return RecordResult(record=record, appended=True)

    def append_harness_result(
        self,
        result: object,
        *,
        dedupe_key: object = None,
        trace_id: object = None,
        now_unix_s: float | None = None,
    ) -> RecordResult:
        normalized = _normalize_harness_result(result)
        key: object = (
            ("harness_result", normalized["task_id"], normalized["run_id"])
            if dedupe_key is None
            else dedupe_key
        )
        return self.append_record(
            "harness_result",
            key,
            normalized,
            trace_id=trace_id,
            now_unix_s=now_unix_s,
        )

    # -- run cursors -------------------------------------------------------

    def cursor(self, run_id: object) -> RunCursor:
        run = _require_text("run_id", run_id)
        with self._lock:
            row = self._fetchone(
                "SELECT last_seq FROM cursors WHERE run_id = ?", (run,)
            )
            return RunCursor(run_id=run, last_seq=int(row[0]) if row is not None else -1)

    def last_seq(self, run_id: object) -> int | None:
        run = _require_text("run_id", run_id)
        with self._lock:
            row = self._fetchone(
                "SELECT last_seq FROM cursors WHERE run_id = ?", (run,)
            )
            return int(row[0]) if row is not None else None

    def run_events(
        self, run_id: object, *, after_seq: int = -1
    ) -> tuple[dict[str, Any], ...]:
        run = _require_text("run_id", run_id)
        after = _require_int("after_seq", after_seq, minimum=-1)
        with self._lock:
            rows = self._fetchall(
                f"SELECT {_RECORD_COLUMNS} FROM records "
                "WHERE namespace = 'run_event' ORDER BY seq ASC"
            )
            found: list[dict[str, Any]] = []
            for row in rows:
                record = self._decode_record_row(row)
                if (
                    record.payload.get("run_id") == run
                    and record.payload.get("seq", -1) > after
                ):
                    found.append(copy.deepcopy(record.payload))
            return tuple(found)

    # -- snapshots ---------------------------------------------------------

    @staticmethod
    def _decode_snapshot_row(row: Any) -> SnapshotState:
        (
            component,
            snapshot_key,
            revision,
            body_json,
            fingerprint,
            updated_at_unix_s,
        ) = row
        try:
            body = json.loads(body_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise StateStoreCorruptionError(
                f"snapshot {component!r}/{snapshot_key!r} has corrupt JSON: {exc}"
            ) from exc
        if not isinstance(body, dict):
            raise StateStoreCorruptionError(
                f"snapshot {component!r}/{snapshot_key!r} body is not a JSON object"
            )
        try:
            if "fingerprint" in body:
                embedded = body["fingerprint"]
                if not isinstance(embedded, str):
                    raise StateStoreCorruptionError(
                        f"snapshot {component!r}/{snapshot_key!r} has a non-string fingerprint"
                    )
                actual = compute_fingerprint(
                    {key: value for key, value in body.items() if key != "fingerprint"}
                )
                if actual != embedded or actual != fingerprint:
                    raise StateStoreCorruptionError(
                        f"snapshot {component!r}/{snapshot_key!r} fingerprint mismatch"
                    )
            else:
                actual = compute_fingerprint(body)
                if actual != fingerprint:
                    raise StateStoreCorruptionError(
                        f"snapshot {component!r}/{snapshot_key!r} fingerprint mismatch"
                    )
        except SchemaError as exc:
            raise StateStoreCorruptionError(
                f"snapshot {component!r}/{snapshot_key!r} body is invalid: {exc}"
            ) from exc
        return SnapshotState(
            component=component,
            key=snapshot_key,
            revision=int(revision),
            snapshot=body,
            fingerprint=fingerprint,
            updated_at_unix_s=float(updated_at_unix_s),
        )

    def save_snapshot(
        self,
        component: object,
        state: object,
        *,
        key: object = "default",
        now_unix_s: float | None = None,
    ) -> SnapshotResult:
        """Idempotently persist a manager snapshot (dict or snapshot()-capable).

        The snapshot's governance fingerprint (when present) is verified before
        writing.  Saving identical content again is a no-op; changed content
        increments the durable revision.
        """
        comp = _validate_component(component)
        snapshot_key = _require_text("key", key)
        source = _snapshot_source(state)
        normalized, body_json, fingerprint = _prepare_snapshot(source)
        now = self._now(now_unix_s)
        with self.transaction():
            if comp == "resource_lease":
                self._sync_lease_snapshot_fencing_locked(normalized, now)
            row = self._fetchone(
                f"SELECT {_SNAPSHOT_COLUMNS} FROM snapshots "
                "WHERE component = ? AND snapshot_key = ?",
                (comp, snapshot_key),
            )
            if row is not None:
                existing = self._decode_snapshot_row(row)
                if existing.fingerprint == fingerprint:
                    return SnapshotResult(state=existing, updated=False)
                revision = existing.revision + 1
                self._execute(
                    "UPDATE snapshots SET revision = ?, body_json = ?, fingerprint = ?, "
                    "updated_at_unix_s = ? WHERE component = ? AND snapshot_key = ?",
                    (revision, body_json, fingerprint, now, comp, snapshot_key),
                )
            else:
                self._execute(
                    "INSERT INTO snapshots "
                    "(component, snapshot_key, revision, body_json, fingerprint, updated_at_unix_s) "
                    "VALUES (?, ?, 1, ?, ?, ?)",
                    (comp, snapshot_key, body_json, fingerprint, now),
                )
            row = self._fetchone(
                f"SELECT {_SNAPSHOT_COLUMNS} FROM snapshots "
                "WHERE component = ? AND snapshot_key = ?",
                (comp, snapshot_key),
            )
            if row is None:
                raise StateStoreCorruptionError("inserted snapshot disappeared")
            return SnapshotResult(state=self._decode_snapshot_row(row), updated=True)

    def snapshot_state(
        self, component: object, *, key: object = "default"
    ) -> SnapshotState | None:
        comp = _validate_component(component)
        snapshot_key = _require_text("key", key)
        with self._lock:
            row = self._fetchone(
                f"SELECT {_SNAPSHOT_COLUMNS} FROM snapshots "
                "WHERE component = ? AND snapshot_key = ?",
                (comp, snapshot_key),
            )
            return None if row is None else self._decode_snapshot_row(row)

    def load_snapshot(
        self, component: object, *, key: object = "default"
    ) -> dict[str, Any]:
        state = self.snapshot_state(component, key=key)
        if state is None:
            comp = _validate_component(component)
            snapshot_key = _require_text("key", key)
            raise StateStoreNotFoundError(
                f"no snapshot for component {comp!r} key {snapshot_key!r}"
            )
        return state.snapshot

    def list_snapshots(
        self, component: object | None = None
    ) -> tuple[SnapshotState, ...]:
        params: list[Any] = []
        sql = f"SELECT {_SNAPSHOT_COLUMNS} FROM snapshots"
        if component is not None:
            sql += " WHERE component = ?"
            params.append(_validate_component(component))
        sql += " ORDER BY component ASC, snapshot_key ASC"
        with self._lock:
            rows = self._fetchall(sql, tuple(params))
            return tuple(self._decode_snapshot_row(row) for row in rows)

    def _sync_lease_snapshot_fencing_locked(
        self, snapshot: Mapping[str, Any], now: float
    ) -> None:
        tokens = snapshot.get("fencing_tokens")
        if tokens is None:
            return
        if not isinstance(tokens, Mapping):
            raise StateStoreValidationError(
                "resource_lease snapshot fencing_tokens must be a mapping"
            )
        leases = snapshot.get("leases")
        for raw_ref, raw_token in tokens.items():
            ref = _require_text("resource_ref", raw_ref)
            token = _require_int("fencing_token", raw_token, minimum=1)
            current = self._fencing_token_locked(ref)
            if token < current:
                raise StaleFencingTokenError(
                    f"resource_lease snapshot reuses stale fencing_token {token} "
                    f"for resource {ref!r} (current {current})"
                )
            if token > current:
                holder_id: str | None = None
                lease_id: str | None = None
                if isinstance(leases, Mapping):
                    for candidate_id, raw_lease in leases.items():
                        if not isinstance(raw_lease, Mapping):
                            continue
                        if (
                            raw_lease.get("resource_id") == ref
                            and raw_lease.get("fencing_token") == token
                        ):
                            lease_id = raw_lease.get("lease_id", candidate_id)
                            if not isinstance(lease_id, str) or not lease_id.strip():
                                lease_id = str(candidate_id)
                            candidate_holder = raw_lease.get("holder_id")
                            holder_id = (
                                candidate_holder
                                if isinstance(candidate_holder, str) and candidate_holder.strip()
                                else None
                            )
                            break
                self._write_fencing_locked(
                    ref, token, holder_id=holder_id, lease_id=lease_id, now=now
                )

    # -- fencing tokens ----------------------------------------------------

    def _fencing_token_locked(self, resource_ref: str) -> int:
        row = self._fetchone(
            "SELECT token FROM fencing_tokens WHERE resource_ref = ?",
            (resource_ref,),
        )
        return int(row[0]) if row is not None else 0

    def _fencing_state_locked(self, resource_ref: str) -> FencingState | None:
        row = self._fetchone(
            f"SELECT {_FENCING_COLUMNS} FROM fencing_tokens WHERE resource_ref = ?",
            (resource_ref,),
        )
        if row is None:
            return None
        return FencingState(
            resource_ref=row[0],
            token=int(row[1]),
            holder_id=row[2],
            lease_id=row[3],
            updated_at_unix_s=float(row[4]),
        )

    def _write_fencing_locked(
        self,
        resource_ref: str,
        token: int,
        *,
        holder_id: str | None,
        lease_id: str | None,
        now: float,
    ) -> None:
        self._execute(
            "INSERT INTO fencing_tokens "
            "(resource_ref, token, holder_id, lease_id, updated_at_unix_s) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (resource_ref) DO UPDATE SET "
            "token = excluded.token, "
            "holder_id = COALESCE(excluded.holder_id, fencing_tokens.holder_id), "
            "lease_id = COALESCE(excluded.lease_id, fencing_tokens.lease_id), "
            "updated_at_unix_s = excluded.updated_at_unix_s",
            (resource_ref, token, holder_id, lease_id, now),
        )

    def fencing_token(self, resource_ref: object) -> int:
        ref = _require_text("resource_ref", resource_ref)
        with self._lock:
            return self._fencing_token_locked(ref)

    def last_fencing_token(self, resource_ref: object) -> int | None:
        ref = _require_text("resource_ref", resource_ref)
        with self._lock:
            state = self._fencing_state_locked(ref)
            return None if state is None else state.token

    def fencing_state(self, resource_ref: object) -> FencingState | None:
        ref = _require_text("resource_ref", resource_ref)
        with self._lock:
            return self._fencing_state_locked(ref)

    def fencing_states(self) -> tuple[FencingState, ...]:
        with self._lock:
            rows = self._fetchall(
                f"SELECT {_FENCING_COLUMNS} FROM fencing_tokens ORDER BY resource_ref ASC"
            )
            return tuple(
                FencingState(
                    resource_ref=row[0],
                    token=int(row[1]),
                    holder_id=row[2],
                    lease_id=row[3],
                    updated_at_unix_s=float(row[4]),
                )
                for row in rows
            )

    def allocate_fencing_token(
        self,
        resource_ref: object,
        *,
        holder_id: object = None,
        lease_id: object = None,
        now_unix_s: float | None = None,
    ) -> int:
        """Atomically increment and persist the resource's fencing token."""
        ref = _require_text("resource_ref", resource_ref)
        holder = _require_optional_text("holder_id", holder_id)
        lease = _require_optional_text("lease_id", lease_id)
        now = self._now(now_unix_s)
        with self.transaction():
            token = self._fencing_token_locked(ref) + 1
            self._write_fencing_locked(
                ref, token, holder_id=holder, lease_id=lease, now=now
            )
            return token

    def advance_fencing_token(
        self,
        resource_ref: object,
        token: object,
        *,
        holder_id: object = None,
        lease_id: object = None,
        now_unix_s: float | None = None,
    ) -> int:
        """Persist a strictly greater fencing token; reject stale/equal tokens."""
        ref = _require_text("resource_ref", resource_ref)
        value = _require_int("token", token, minimum=1)
        holder = _require_optional_text("holder_id", holder_id)
        lease = _require_optional_text("lease_id", lease_id)
        now = self._now(now_unix_s)
        with self.transaction():
            current = self._fencing_token_locked(ref)
            if value <= current:
                raise StaleFencingTokenError(
                    f"stale fencing_token {value} for resource {ref!r} "
                    f"(current {current})"
                )
            self._write_fencing_locked(
                ref, value, holder_id=holder, lease_id=lease, now=now
            )
            return value

    # -- dispatch idempotency records --------------------------------------

    @staticmethod
    def _decode_dispatch_row(row: Any) -> DispatchRecord:
        (
            task_id,
            idempotency_key,
            request_fingerprint,
            state,
            created_at_unix_s,
            updated_at_unix_s,
            dispatched_at_unix_s,
        ) = row
        return DispatchRecord(
            task_id=task_id,
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            state=state,
            created_at_unix_s=float(created_at_unix_s),
            updated_at_unix_s=float(updated_at_unix_s),
            dispatched_at_unix_s=(
                None
                if dispatched_at_unix_s is None
                else float(dispatched_at_unix_s)
            ),
        )

    def _dispatch_row_locked(self, column: str, value: str) -> DispatchRecord | None:
        if column not in ("idempotency_key", "task_id"):
            raise StateStoreError("invalid dispatch lookup column")
        row = self._fetchone(
            f"SELECT {_DISPATCH_COLUMNS} FROM dispatch_records WHERE {column} = ?",
            (value,),
        )
        return None if row is None else self._decode_dispatch_row(row)

    @staticmethod
    def _payload_fingerprint(payload: object) -> str:
        try:
            return compute_fingerprint(payload)
        except (SchemaError, TypeError, ValueError) as exc:
            raise StateStoreValidationError(
                f"dispatch payload must be JSON-serializable: {exc}"
            ) from exc

    def register_dispatch(
        self,
        task_id: object,
        idempotency_key: object,
        payload: object,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchWriteResult:
        """Register a pending dispatch, idempotent on key/task/payload."""
        task = _require_text("task_id", task_id)
        key = _require_text("idempotency_key", idempotency_key)
        fingerprint = self._payload_fingerprint(payload)
        now = self._now(now_unix_s)
        with self.transaction():
            existing = self._dispatch_row_locked("idempotency_key", key)
            if existing is not None:
                if existing.task_id != task:
                    raise IdempotencyConflictError(
                        f"idempotency_key {key!r} already bound to task "
                        f"{existing.task_id!r}, not {task!r}"
                    )
                if existing.request_fingerprint != fingerprint:
                    raise IdempotencyConflictError(
                        f"idempotency_key {key!r} already bound to a different payload"
                    )
                return DispatchWriteResult(record=existing, created=False)
            bound = self._dispatch_row_locked("task_id", task)
            if bound is not None:
                raise IdempotencyConflictError(
                    f"task_id {task!r} already bound to idempotency key "
                    f"{bound.idempotency_key!r}; a retry must mint a new task_id and key"
                )
            self._execute(
                "INSERT INTO dispatch_records "
                "(idempotency_key, task_id, request_fingerprint, state, "
                "created_at_unix_s, updated_at_unix_s, dispatched_at_unix_s) "
                "VALUES (?, ?, ?, 'pending', ?, ?, NULL)",
                (key, task, fingerprint, now, now),
            )
            record = self._dispatch_row_locked("idempotency_key", key)
            if record is None:
                raise StateStoreCorruptionError("inserted dispatch record disappeared")
            return DispatchWriteResult(record=record, created=True)

    prepare_dispatch = register_dispatch

    def dispatch(
        self,
        task_id: object,
        idempotency_key: object,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        """CAS pending -> dispatched; a duplicate dispatch is rejected."""
        task = _require_text("task_id", task_id)
        key = _require_text("idempotency_key", idempotency_key)
        now = self._now(now_unix_s)
        with self.transaction():
            record = self._dispatch_row_locked("idempotency_key", key)
            if record is None:
                raise UnknownDispatchError(f"unknown dispatch key {key!r}")
            if record.task_id != task:
                raise IdempotencyConflictError(
                    f"idempotency_key {key!r} is bound to task "
                    f"{record.task_id!r}, not {task!r}"
                )
            if record.state == "dispatched":
                raise DuplicateDispatchError(
                    f"duplicate dispatch rejected for task {task!r} key {key!r}; "
                    f"already dispatched at {record.dispatched_at_unix_s}"
                )
            if record.state != "pending":
                raise StateStoreConflictError(
                    f"cannot dispatch record in state {record.state!r}"
                )
            cursor = self._execute(
                "UPDATE dispatch_records SET state = 'dispatched', "
                "updated_at_unix_s = ?, dispatched_at_unix_s = ? "
                "WHERE idempotency_key = ? AND state = 'pending'",
                (now, now, key),
            )
            if cursor.rowcount != 1:
                raise StateStoreConflictError(
                    f"dispatch CAS for key {key!r} did not update exactly one row"
                )
            updated = self._dispatch_row_locked("idempotency_key", key)
            if updated is None:
                raise StateStoreCorruptionError("updated dispatch record disappeared")
            return updated

    mark_dispatched = dispatch

    def dispatch_new(
        self,
        task_id: object,
        idempotency_key: object,
        payload: object,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        task = _require_text("task_id", task_id)
        key = _require_text("idempotency_key", idempotency_key)
        now = self._now(now_unix_s)
        with self.transaction():
            self.register_dispatch(task, key, payload, now_unix_s=now)
            return self.dispatch(task, key, now_unix_s=now)

    def lookup_dispatch(self, idempotency_key: object) -> DispatchRecord | None:
        key = _require_text("idempotency_key", idempotency_key)
        with self._lock:
            return self._dispatch_row_locked("idempotency_key", key)

    def get_dispatch(
        self, task_id: object, idempotency_key: object
    ) -> DispatchRecord:
        task = _require_text("task_id", task_id)
        key = _require_text("idempotency_key", idempotency_key)
        with self._lock:
            record = self._dispatch_row_locked("idempotency_key", key)
            if record is None:
                raise UnknownDispatchError(f"unknown dispatch key {key!r}")
            if record.task_id != task:
                raise IdempotencyConflictError(
                    f"idempotency_key {key!r} is bound to task "
                    f"{record.task_id!r}, not {task!r}"
                )
            return record

    def is_dispatched(
        self, idempotency_key: object, *, task_id: object = None
    ) -> bool:
        key = _require_text("idempotency_key", idempotency_key)
        task = None if task_id is None else _require_text("task_id", task_id)
        with self._lock:
            record = self._dispatch_row_locked("idempotency_key", key)
            if record is None or record.state != "dispatched":
                return False
            if task is not None and record.task_id != task:
                return False
            return True

    def dispatch_records(self) -> tuple[DispatchRecord, ...]:
        with self._lock:
            rows = self._fetchall(
                f"SELECT {_DISPATCH_COLUMNS} FROM dispatch_records "
                "ORDER BY created_at_unix_s ASC, idempotency_key ASC"
            )
            return tuple(self._decode_dispatch_row(row) for row in rows)

    # -- trace ids ---------------------------------------------------------

    @staticmethod
    def _decode_trace_row(row: Any) -> TraceContext:
        trace_id, span_id, context_json, fingerprint, _, _ = row
        try:
            data = json.loads(context_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} has corrupt JSON: {exc}"
            ) from exc
        if not isinstance(data, Mapping):
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} context is not a JSON object"
            )
        try:
            actual = compute_fingerprint(data)
        except SchemaError as exc:
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} context is invalid: {exc}"
            ) from exc
        if actual != fingerprint:
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} fingerprint mismatch"
            )
        try:
            context = TraceContext.from_dict(data)
        except (TraceContextError, TypeError, ValueError) as exc:
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} context is invalid: {exc}"
            ) from exc
        if context.trace_id != trace_id or context.span_id != span_id:
            raise StateStoreCorruptionError(
                f"trace {trace_id!r}/{span_id!r} columns do not match its context"
            )
        return context

    def save_trace(
        self,
        trace: object,
        *,
        now_unix_s: float | None = None,
    ) -> TraceWriteResult:
        """Idempotently persist a TraceContext (or mapping) keyed by span."""
        if isinstance(trace, TraceContext):
            context = trace
        elif isinstance(trace, Mapping):
            try:
                context = TraceContext.from_dict(trace)
            except (TraceContextError, TypeError, ValueError) as exc:
                raise StateStoreValidationError(
                    f"invalid trace context: {exc}"
                ) from exc
        else:
            raise StateStoreValidationError(
                "trace must be a TraceContext or mapping"
            )
        payload = context.to_dict()
        try:
            context_json = canonical_json(payload)
        except SchemaError as exc:
            raise StateStoreValidationError(f"invalid trace context: {exc}") from exc
        fingerprint = compute_fingerprint(payload)
        now = self._now(now_unix_s)
        with self.transaction():
            row = self._fetchone(
                f"SELECT {_TRACE_COLUMNS} FROM traces "
                "WHERE trace_id = ? AND span_id = ?",
                (context.trace_id, context.span_id),
            )
            if row is not None:
                existing = self._decode_trace_row(row)
                existing_fp = compute_fingerprint(existing.to_dict())
                if existing_fp != fingerprint:
                    raise StateStoreConflictError(
                        f"trace span {context.trace_id!r}/{context.span_id!r} "
                        "already exists with different content"
                    )
                return TraceWriteResult(context=existing, created=False)
            self._execute(
                "INSERT INTO traces "
                "(trace_id, span_id, context_json, fingerprint, "
                "created_at_unix_s, updated_at_unix_s) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    context.trace_id,
                    context.span_id,
                    context_json,
                    fingerprint,
                    now,
                    now,
                ),
            )
            return TraceWriteResult(context=context, created=True)

    def get_trace(self, trace_id: object, span_id: object) -> TraceContext | None:
        trace = _require_trace_id("trace_id", trace_id)
        span = _require_span_id("span_id", span_id)
        with self._lock:
            row = self._fetchone(
                f"SELECT {_TRACE_COLUMNS} FROM traces "
                "WHERE trace_id = ? AND span_id = ?",
                (trace, span),
            )
            return None if row is None else self._decode_trace_row(row)

    def list_trace_spans(self, trace_id: object) -> tuple[TraceContext, ...]:
        trace = _require_trace_id("trace_id", trace_id)
        with self._lock:
            rows = self._fetchall(
                f"SELECT {_TRACE_COLUMNS} FROM traces WHERE trace_id = ? "
                "ORDER BY created_at_unix_s ASC, span_id ASC",
                (trace,),
            )
            return tuple(self._decode_trace_row(row) for row in rows)

    def trace_ids(self) -> tuple[str, ...]:
        with self._lock:
            rows = self._fetchall(
                "SELECT DISTINCT trace_id FROM traces ORDER BY trace_id ASC"
            )
            return tuple(str(row[0]) for row in rows)

    # -- snapshot convenience restores -------------------------------------

    def restore_budget_ledger(
        self,
        *,
        key: object = "default",
        clock: Callable[[], float] | None = None,
    ) -> BudgetLedgerManager:
        return restore_budget_ledger(
            self.load_snapshot("budget_ledger", key=key), clock=clock
        )

    def restore_resource_lease(
        self,
        *,
        key: object = "default",
        clock: Callable[[], float] | None = None,
    ) -> ResourceLeaseManager:
        snapshot = self.load_snapshot("resource_lease", key=key)
        persisted_tokens = {
            state.resource_ref: state.token for state in self.fencing_states()
        }
        return restore_resource_lease(
            snapshot, clock=clock, fencing_tokens=persisted_tokens
        )

    def restore_approval_gate(
        self,
        *,
        key: object = "default",
        clock: Callable[[], float] | None = None,
    ) -> ApprovalGate:
        return restore_approval_gate(
            self.load_snapshot("approval_gate", key=key), clock=clock
        )

    def restore_idempotency_store(
        self,
        *,
        key: object = "default",
        clock: Callable[[], float] | None = None,
    ) -> IdempotencyStore:
        return restore_idempotency_store(
            self.load_snapshot("idempotency_store", key=key), clock=clock
        )


__all__ = [
    "FencingState",
    "RecordResult",
    "RunCursor",
    "RunEventGapError",
    "RunEventNonMonotonicError",
    "SNAPSHOT_COMPONENTS",
    "RECORD_NAMESPACES",
    "STATE_STORE_SCHEMA_VERSION",
    "SnapshotResult",
    "SnapshotState",
    "StateStore",
    "StateStoreClosedError",
    "StateStoreConflictError",
    "StateStoreCorruptionError",
    "StateStoreCursorError",
    "StateStoreError",
    "StateStoreNotFoundError",
    "StateStoreValidationError",
    "StoredRecord",
    "TraceWriteResult",
    "DispatchWriteResult",
    "restore_approval_gate",
    "restore_budget_ledger",
    "restore_idempotency_store",
    "restore_resource_lease",
]
