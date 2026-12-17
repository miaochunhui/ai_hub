"""AIHub control-plane P1 governance primitives (stdlib-only).

Stateful, thread-safe managers over the frozen P1 schema records from
``schemas.py``:

    BudgetLedger    per-task/per-currency reservations, explicit settlement,
                    charges and append-only ledger journal entries.
    ResourceLease   exclusive resource claims with strictly monotonic fencing
                    tokens, expiry checks and idempotent terminal operations.
    ApprovalGate    pre-dispatch approvals bound to the exact canonical task
                    digest and policy version, with single-shot decisions.
    IdempotencyStore  one meaning per idempotency key and CAS
                    pending -> dispatched dispatch records.

Every manager keeps an append-only event/ledger journal and exposes a
JSON-serializable ``snapshot()`` with a deterministic fingerprint computed via
``compute_fingerprint``.  Fail-closed semantics: unknown, negative, stale,
over-budget, expired or duplicate-conflicting operations raise typed errors and
never silently default to zero.
"""
from __future__ import annotations

import copy
import math
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from .schemas import (
    ApprovalEvent as ApprovalEventRecord,
    BudgetLedger as BudgetLedgerRecord,
    ResourceLease as ResourceLeaseRecord,
    assert_fencing_token_monotonic,
    compute_fingerprint,
)

FINGERPRINT_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
APPROVAL_BINDING_KIND = "aihub.approval_binding.v1"


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class GovernanceError(ValueError):
    """Base class for governance operational errors."""


class BudgetError(GovernanceError):
    """Base class for budget ledger errors."""


class BudgetValidationError(BudgetError):
    """Raised when a budget amount/key/task argument is invalid."""


class UnknownLedgerError(BudgetError):
    """Raised when no ledger exists for the task/currency pair."""


class UnknownReservationError(BudgetError):
    """Raised when a reservation_id is not known to the ledger."""


class OverBudgetError(BudgetError):
    """Raised when a reserve/charge/commit would exceed the ledger limit."""


class BudgetConflictError(BudgetError):
    """Raised for duplicate-conflicting reservations, keys or ledger opens."""


class InvalidBudgetOperationError(BudgetError):
    """Raised for an operation that is not valid in the current state."""


class LeaseError(GovernanceError):
    """Base class for resource lease errors."""


class LeaseValidationError(LeaseError):
    """Raised when a lease argument (ttl/token/id) is invalid."""


class UnknownLeaseError(LeaseError):
    """Raised when a lease_id is not known."""


class ResourceClaimConflictError(LeaseError):
    """Raised when a resource is already exclusively claimed."""


class StaleFencingTokenError(LeaseError):
    """Raised when a fencing token is not the current token for the resource."""


class LeaseExpiredError(LeaseError):
    """Raised when a lease has expired at the supplied clock time."""


class LeaseTerminatedError(LeaseError):
    """Raised when an operation needs an active lease but it already terminated."""


class ApprovalError(GovernanceError):
    """Base class for approval gate errors."""


class ApprovalRequiredError(ApprovalError):
    """Raised when no approval exists for the task/digest/policy key."""


class UnknownApprovalError(ApprovalRequiredError):
    """Raised when an approval_id is not known."""


class ApprovalPendingError(ApprovalError):
    """Raised when authorization is requested while the approval is pending."""


class ApprovalRejectedError(ApprovalError):
    """Raised when authorization is requested for a rejected/denied approval."""


class ApprovalRevokedError(ApprovalRejectedError):
    """Raised when authorization is requested for a revoked approval."""


class ApprovalExpiredError(ApprovalError):
    """Raised when authorization/decision happens on an expired approval."""


class ApprovalConflictError(ApprovalError):
    """Raised for duplicate, replayed or conflicting approval requests/decisions."""


class ApprovalBindingError(ApprovalError):
    """Raised when approval binding (task/digest/policy) does not match."""


class ApprovalDigestMismatchError(ApprovalBindingError):
    """Raised when the canonical task digest does not match the approval."""


class ApprovalPolicyMismatchError(ApprovalBindingError):
    """Raised when the policy version does not match the approval."""


class ApprovalSelfApprovalError(ApprovalConflictError):
    """Raised when the requester attempts to approve their own request."""


class IdempotencyError(GovernanceError):
    """Base class for idempotency/dispatch errors."""


class IdempotencyConflictError(IdempotencyError):
    """Raised when a key/task is reused with a different meaning."""


class UnknownDispatchError(IdempotencyError):
    """Raised when no dispatch record exists for a task/key pair."""


class DuplicateDispatchError(IdempotencyError):
    """Raised when a duplicate dispatch side effect is attempted."""


class InvalidDispatchStateError(IdempotencyError):
    """Raised when a dispatch transition is invalid for the current state."""


# ---------------------------------------------------------------------------
# Shared validation helpers
# ---------------------------------------------------------------------------


def _require_text(name: str, value: object, error: type[GovernanceError] = GovernanceError) -> str:
    if not isinstance(value, str) or not value.strip():
        raise error(f"{name} must be a non-empty string")
    return value


def _require_int(
    name: str,
    value: object,
    *,
    minimum: int | None = None,
    error: type[GovernanceError] = GovernanceError,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise error(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise error(f"{name} must be >= {minimum}")
    return value


def _require_positive_amount(name: str, value: object, error: type[GovernanceError]) -> int:
    amount = _require_int(name, value, error=error)
    if amount <= 0:
        raise error(f"{name} must be a positive integer")
    return amount


def _require_time(name: str, value: object, error: type[GovernanceError] = GovernanceError) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise error(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise error(f"{name} must be a finite number > 0")
    return number


def _require_ttl(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise LeaseValidationError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise LeaseValidationError(f"{name} must be a finite number > 0")
    return number


def _require_fingerprint(name: str, value: object, error: type[GovernanceError]) -> str:
    if not isinstance(value, str) or FINGERPRINT_RE.fullmatch(value) is None:
        raise error(f"{name} must be a sha256:<64 lowercase hex> fingerprint")
    return value


def _clone_events(events: list[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    return tuple(copy.deepcopy(event) for event in events)


class _ClockMixin:
    _clock: Callable[[], float]

    def _now(self, now_unix_s: float | None) -> float:
        value = self._clock() if now_unix_s is None else now_unix_s
        return _require_time("now_unix_s", value)


# ---------------------------------------------------------------------------
# Budget ledger
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ReservationRecord:
    """A single budget reservation with explicit terminal settlement state."""

    reservation_id: str
    task_id: str
    currency: str
    amount_minor_units: int
    status: str
    created_at_unix_s: float
    updated_at_unix_s: float
    settled_minor_units: int | None = None
    settlement_key: str | None = None
    settlement_kind: str | None = None
    fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "reservation_id": self.reservation_id,
            "task_id": self.task_id,
            "currency": self.currency,
            "amount_minor_units": self.amount_minor_units,
            "status": self.status,
            "created_at_unix_s": self.created_at_unix_s,
            "updated_at_unix_s": self.updated_at_unix_s,
            "settled_minor_units": self.settled_minor_units,
            "settlement_key": self.settlement_key,
            "settlement_kind": self.settlement_kind,
            "fallback": self.fallback,
        }


@dataclass(frozen=True)
class SettlementReceipt:
    """Immutable settlement/charge receipt; replayed idempotently by key."""

    settlement_key: str
    kind: str
    task_id: str
    currency: str
    amount_minor_units: int
    reservation_id: str | None
    ledger_id: str
    settled_at_unix_s: float
    fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "settlement_key": self.settlement_key,
            "kind": self.kind,
            "task_id": self.task_id,
            "currency": self.currency,
            "amount_minor_units": self.amount_minor_units,
            "reservation_id": self.reservation_id,
            "ledger_id": self.ledger_id,
            "settled_at_unix_s": self.settled_at_unix_s,
            "fallback": self.fallback,
        }


class BudgetLedger(_ClockMixin):
    """Thread-safe per-task/per-currency budget reservation ledger.

    ``schemas.BudgetLedger`` records hold the authoritative limit/reserved/spent
    totals.  Operations are idempotent by reservation_id (reserve/release) or by
    settlement key (commit/fallback/charge); a repeated identical operation
    returns the original receipt while a conflicting reuse is rejected.
    """

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._lock = threading.RLock()
        self._clock = clock if clock is not None else time.time
        self._ledgers: dict[tuple[str, str], BudgetLedgerRecord] = {}
        self._ledger_ids: dict[str, tuple[str, str]] = {}
        self._reservations: dict[str, ReservationRecord] = {}
        self._settlements: dict[str, SettlementReceipt] = {}
        self._settlement_by_reservation: dict[str, str] = {}
        self._events: list[dict[str, Any]] = []

    def _append_event(self, event_type: str, at: float, **fields: Any) -> None:
        event = {
            "seq": len(self._events),
            "event_type": event_type,
            "at_unix_s": at,
        }
        event.update(fields)
        self._events.append(event)

    def open_ledger(
        self,
        ledger_id: str,
        task_id: str,
        currency: str,
        currency_minor_unit: int,
        limit_minor_units: int,
        *,
        now_unix_s: float | None = None,
    ) -> BudgetLedgerRecord:
        _require_text("ledger_id", ledger_id, BudgetValidationError)
        _require_text("task_id", task_id, BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            key = (task_id, currency)
            existing = self._ledgers.get(key)
            if existing is not None:
                if (
                    existing.ledger_id == ledger_id
                    and existing.currency_minor_unit == currency_minor_unit
                    and existing.limit_minor_units == limit_minor_units
                ):
                    return existing
                raise BudgetConflictError(
                    f"ledger for task {task_id!r}/{currency!r} already open with different parameters"
                )
            if ledger_id in self._ledger_ids:
                raise BudgetConflictError(f"ledger_id {ledger_id!r} already used")
            record = BudgetLedgerRecord(
                ledger_id=ledger_id,
                task_id=task_id,
                currency=currency,
                currency_minor_unit=currency_minor_unit,
                limit_minor_units=limit_minor_units,
                reserved_minor_units=0,
                spent_minor_units=0,
                updated_at_unix_s=now,
            )
            self._ledgers[key] = record
            self._ledger_ids[ledger_id] = key
            self._append_event(
                "ledger_opened",
                now,
                ledger_id=ledger_id,
                task_id=task_id,
                currency=currency,
                limit_minor_units=limit_minor_units,
            )
            return record

    def get_ledger(self, task_id: str, currency: str) -> BudgetLedgerRecord:
        with self._lock:
            record = self._ledgers.get((task_id, currency))
            if record is None:
                raise UnknownLedgerError(
                    f"no ledger for task {task_id!r} and currency {currency!r}"
                )
            return record

    def available(self, task_id: str, currency: str) -> int:
        return self.get_ledger(task_id, currency).available_minor_units

    def _update_ledger(
        self,
        ledger: BudgetLedgerRecord,
        *,
        reserved_minor_units: int,
        spent_minor_units: int,
        now: float,
    ) -> BudgetLedgerRecord:
        updated = BudgetLedgerRecord(
            ledger_id=ledger.ledger_id,
            task_id=ledger.task_id,
            currency=ledger.currency,
            currency_minor_unit=ledger.currency_minor_unit,
            limit_minor_units=ledger.limit_minor_units,
            reserved_minor_units=reserved_minor_units,
            spent_minor_units=spent_minor_units,
            updated_at_unix_s=now,
        )
        self._ledgers[(updated.task_id, updated.currency)] = updated
        return updated

    def reserve(
        self,
        reservation_id: str,
        task_id: str,
        currency: str,
        amount_minor_units: int,
        *,
        now_unix_s: float | None = None,
    ) -> ReservationRecord:
        _require_text("reservation_id", reservation_id, BudgetValidationError)
        _require_text("task_id", task_id, BudgetValidationError)
        amount = _require_positive_amount("amount_minor_units", amount_minor_units, BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            existing = self._reservations.get(reservation_id)
            if existing is not None:
                if (
                    existing.task_id == task_id
                    and existing.currency == currency
                    and existing.amount_minor_units == amount
                ):
                    return existing
                raise BudgetConflictError(
                    f"reservation_id {reservation_id!r} already bound to a conflicting reservation"
                )
            ledger = self._ledgers.get((task_id, currency))
            if ledger is None:
                raise UnknownLedgerError(
                    f"no ledger for task {task_id!r} and currency {currency!r}"
                )
            if amount > ledger.available_minor_units:
                raise OverBudgetError(
                    f"reservation {reservation_id!r} of {amount} exceeds available "
                    f"{ledger.available_minor_units} for task {task_id!r}/{currency!r}"
                )
            self._update_ledger(
                ledger,
                reserved_minor_units=ledger.reserved_minor_units + amount,
                spent_minor_units=ledger.spent_minor_units,
                now=now,
            )
            record = ReservationRecord(
                reservation_id=reservation_id,
                task_id=task_id,
                currency=currency,
                amount_minor_units=amount,
                status="reserved",
                created_at_unix_s=now,
                updated_at_unix_s=now,
            )
            self._reservations[reservation_id] = record
            self._append_event(
                "budget_reserved",
                now,
                reservation_id=reservation_id,
                task_id=task_id,
                currency=currency,
                amount_minor_units=amount,
            )
            return record

    def get_reservation(self, reservation_id: str) -> ReservationRecord:
        with self._lock:
            record = self._reservations.get(reservation_id)
            if record is None:
                raise UnknownReservationError(f"unknown reservation_id {reservation_id!r}")
            return record

    def _receipt_for(self, reservation_id: str) -> SettlementReceipt:
        key = self._settlement_by_reservation.get(reservation_id)
        if key is None or key not in self._settlements:
            raise BudgetConflictError(
                f"reservation {reservation_id!r} has no settlement receipt"
            )
        return self._settlements[key]

    def _claim_settlement_key(self, key: str, *, reservation_id: str | None, kind: str) -> None:
        existing = self._settlements.get(key)
        if existing is None:
            return
        if existing.reservation_id != reservation_id or existing.kind != kind:
            raise BudgetConflictError(
                f"settlement key {key!r} already used by a different operation"
            )

    def release(
        self,
        reservation_id: str,
        *,
        settlement_key: str | None = None,
        reason: str = "",
        now_unix_s: float | None = None,
    ) -> SettlementReceipt:
        _require_text("reservation_id", reservation_id, BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            record = self._reservations.get(reservation_id)
            if record is None:
                raise UnknownReservationError(f"unknown reservation_id {reservation_id!r}")
            if record.status == "released":
                return self._receipt_for(reservation_id)
            if record.status == "committed":
                raise BudgetConflictError(
                    f"reservation {reservation_id!r} is already settled and cannot be released"
                )
            key = settlement_key if settlement_key is not None else reservation_id
            _require_text("settlement_key", key, BudgetValidationError)
            self._claim_settlement_key(key, reservation_id=reservation_id, kind="release")
            ledger = self._ledgers[(record.task_id, record.currency)]
            self._update_ledger(
                ledger,
                reserved_minor_units=ledger.reserved_minor_units - record.amount_minor_units,
                spent_minor_units=ledger.spent_minor_units,
                now=now,
            )
            receipt = SettlementReceipt(
                settlement_key=key,
                kind="release",
                task_id=record.task_id,
                currency=record.currency,
                amount_minor_units=0,
                reservation_id=reservation_id,
                ledger_id=ledger.ledger_id,
                settled_at_unix_s=now,
                fallback=False,
            )
            self._settlements[key] = receipt
            self._settlement_by_reservation[reservation_id] = key
            self._reservations[reservation_id] = replace(
                record,
                status="released",
                updated_at_unix_s=now,
                settled_minor_units=0,
                settlement_key=key,
                settlement_kind="release",
                fallback=False,
            )
            self._append_event(
                "budget_released",
                now,
                reservation_id=reservation_id,
                settlement_key=key,
                task_id=record.task_id,
                currency=record.currency,
                released_minor_units=record.amount_minor_units,
                reason=reason,
            )
            return receipt

    def commit(
        self,
        reservation_id: str,
        actual_minor_units: int,
        *,
        settlement_key: str | None = None,
        now_unix_s: float | None = None,
    ) -> SettlementReceipt:
        _require_text("reservation_id", reservation_id, BudgetValidationError)
        actual = _require_int("actual_minor_units", actual_minor_units, minimum=0, error=BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            record = self._reservations.get(reservation_id)
            if record is None:
                raise UnknownReservationError(f"unknown reservation_id {reservation_id!r}")
            key = settlement_key if settlement_key is not None else reservation_id
            _require_text("settlement_key", key, BudgetValidationError)
            if record.status == "committed":
                existing = self._receipt_for(reservation_id)
                if (
                    existing.settlement_key == key
                    and existing.kind == "commit"
                    and existing.amount_minor_units == actual
                ):
                    return existing
                raise BudgetConflictError(
                    f"reservation {reservation_id!r} already settled as {existing.kind}; "
                    "conflicting settlement rejected"
                )
            if record.status == "released":
                raise BudgetConflictError(
                    f"reservation {reservation_id!r} was released; cannot commit"
                )
            self._claim_settlement_key(key, reservation_id=reservation_id, kind="commit")
            ledger = self._ledgers[(record.task_id, record.currency)]
            extra = actual - record.amount_minor_units
            if extra > ledger.available_minor_units:
                raise OverBudgetError(
                    f"commit of {actual} exceeds reservation {record.amount_minor_units} "
                    f"and available {ledger.available_minor_units} for task "
                    f"{record.task_id!r}/{record.currency!r}"
                )
            self._update_ledger(
                ledger,
                reserved_minor_units=ledger.reserved_minor_units - record.amount_minor_units,
                spent_minor_units=ledger.spent_minor_units + actual,
                now=now,
            )
            receipt = SettlementReceipt(
                settlement_key=key,
                kind="commit",
                task_id=record.task_id,
                currency=record.currency,
                amount_minor_units=actual,
                reservation_id=reservation_id,
                ledger_id=ledger.ledger_id,
                settled_at_unix_s=now,
                fallback=False,
            )
            self._settlements[key] = receipt
            self._settlement_by_reservation[reservation_id] = key
            self._reservations[reservation_id] = replace(
                record,
                status="committed",
                updated_at_unix_s=now,
                settled_minor_units=actual,
                settlement_key=key,
                settlement_kind="commit",
                fallback=False,
            )
            self._append_event(
                "budget_committed",
                now,
                reservation_id=reservation_id,
                settlement_key=key,
                task_id=record.task_id,
                currency=record.currency,
                reserved_minor_units=record.amount_minor_units,
                actual_minor_units=actual,
            )
            return receipt

    def settle_fallback(
        self,
        reservation_id: str,
        *,
        settlement_key: str | None = None,
        now_unix_s: float | None = None,
    ) -> SettlementReceipt:
        """Explicitly settle at the reserved maximum when actual cost is unknown.

        This never silently settles at zero: the reserved amount is charged and
        the receipt/reservation are marked ``fallback=True``.
        """
        _require_text("reservation_id", reservation_id, BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            record = self._reservations.get(reservation_id)
            if record is None:
                raise UnknownReservationError(f"unknown reservation_id {reservation_id!r}")
            key = settlement_key if settlement_key is not None else reservation_id
            _require_text("settlement_key", key, BudgetValidationError)
            if record.status == "committed":
                existing = self._receipt_for(reservation_id)
                if existing.kind == "fallback" and existing.settlement_key == key:
                    return existing
                raise BudgetConflictError(
                    f"reservation {reservation_id!r} already settled as {existing.kind}; "
                    "conflicting fallback settlement rejected"
                )
            if record.status == "released":
                raise BudgetConflictError(
                    f"reservation {reservation_id!r} was released; cannot settle"
                )
            self._claim_settlement_key(key, reservation_id=reservation_id, kind="fallback")
            ledger = self._ledgers[(record.task_id, record.currency)]
            amount = record.amount_minor_units
            self._update_ledger(
                ledger,
                reserved_minor_units=ledger.reserved_minor_units - amount,
                spent_minor_units=ledger.spent_minor_units + amount,
                now=now,
            )
            receipt = SettlementReceipt(
                settlement_key=key,
                kind="fallback",
                task_id=record.task_id,
                currency=record.currency,
                amount_minor_units=amount,
                reservation_id=reservation_id,
                ledger_id=ledger.ledger_id,
                settled_at_unix_s=now,
                fallback=True,
            )
            self._settlements[key] = receipt
            self._settlement_by_reservation[reservation_id] = key
            self._reservations[reservation_id] = replace(
                record,
                status="committed",
                updated_at_unix_s=now,
                settled_minor_units=amount,
                settlement_key=key,
                settlement_kind="fallback",
                fallback=True,
            )
            self._append_event(
                "budget_fallback_settled",
                now,
                reservation_id=reservation_id,
                settlement_key=key,
                task_id=record.task_id,
                currency=record.currency,
                amount_minor_units=amount,
            )
            return receipt

    def settle(
        self,
        reservation_id: str,
        actual_minor_units: int | None = None,
        *,
        settlement_key: str | None = None,
        fallback: bool = False,
        now_unix_s: float | None = None,
    ) -> SettlementReceipt:
        """Settle a reservation with an explicit actual amount or explicit fallback.

        Omitting ``actual_minor_units`` is only accepted with ``fallback=True`` so
        an unsettled reservation can never silently become a zero charge.
        """
        if not isinstance(fallback, bool):
            raise BudgetValidationError("fallback must be a bool")
        if actual_minor_units is None:
            if not fallback:
                raise InvalidBudgetOperationError(
                    "settle requires an explicit actual_minor_units or fallback=True; "
                    "refusing to silently settle at zero"
                )
            return self.settle_fallback(
                reservation_id, settlement_key=settlement_key, now_unix_s=now_unix_s
            )
        if fallback:
            raise BudgetValidationError(
                "fallback=True is only valid when actual_minor_units is omitted"
            )
        return self.commit(
            reservation_id,
            actual_minor_units,
            settlement_key=settlement_key,
            now_unix_s=now_unix_s,
        )

    def charge(
        self,
        settlement_key: str,
        task_id: str,
        currency: str,
        amount_minor_units: int,
        *,
        now_unix_s: float | None = None,
    ) -> SettlementReceipt:
        _require_text("settlement_key", settlement_key, BudgetValidationError)
        _require_text("task_id", task_id, BudgetValidationError)
        amount = _require_positive_amount("amount_minor_units", amount_minor_units, BudgetValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            existing = self._settlements.get(settlement_key)
            if existing is not None:
                if (
                    existing.kind == "charge"
                    and existing.task_id == task_id
                    and existing.currency == currency
                    and existing.amount_minor_units == amount
                ):
                    return existing
                raise BudgetConflictError(
                    f"settlement_key {settlement_key!r} already used by a conflicting operation"
                )
            ledger = self._ledgers.get((task_id, currency))
            if ledger is None:
                raise UnknownLedgerError(
                    f"no ledger for task {task_id!r} and currency {currency!r}"
                )
            if amount > ledger.available_minor_units:
                raise OverBudgetError(
                    f"charge {settlement_key!r} of {amount} exceeds available "
                    f"{ledger.available_minor_units} for task {task_id!r}/{currency!r}"
                )
            self._update_ledger(
                ledger,
                reserved_minor_units=ledger.reserved_minor_units,
                spent_minor_units=ledger.spent_minor_units + amount,
                now=now,
            )
            receipt = SettlementReceipt(
                settlement_key=settlement_key,
                kind="charge",
                task_id=task_id,
                currency=currency,
                amount_minor_units=amount,
                reservation_id=None,
                ledger_id=ledger.ledger_id,
                settled_at_unix_s=now,
                fallback=False,
            )
            self._settlements[settlement_key] = receipt
            self._append_event(
                "budget_charged",
                now,
                settlement_key=settlement_key,
                task_id=task_id,
                currency=currency,
                amount_minor_units=amount,
            )
            return receipt

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        with self._lock:
            return _clone_events(self._events)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            body = {
                "ledgers": [record.to_dict() for record in self._ledgers.values()],
                "reservations": [record.to_dict() for record in self._reservations.values()],
                "settlements": [record.to_dict() for record in self._settlements.values()],
                "events": [copy.deepcopy(event) for event in self._events],
            }
            body["fingerprint"] = compute_fingerprint(body)
            return body


# ---------------------------------------------------------------------------
# Resource leases
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LeaseReleaseReceipt:
    """Immutable terminal receipt for a released/cancelled/settled lease."""

    lease_id: str
    resource_ref: str
    task_id: str
    holder_id: str
    fencing_token: int
    outcome: str
    reason: str
    released_at_unix_s: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "resource_ref": self.resource_ref,
            "task_id": self.task_id,
            "holder_id": self.holder_id,
            "fencing_token": self.fencing_token,
            "outcome": self.outcome,
            "reason": self.reason,
            "released_at_unix_s": self.released_at_unix_s,
        }


class ResourceLease(_ClockMixin):
    """Thread-safe exclusive lease manager with monotonic fencing tokens.

    The schema ``ResourceLease`` record stores the lease; ``resource_id`` on the
    record is the manager's ``resource_ref``.  Every acquire or expire issues a
    strictly greater token per resource; renew/release/cancel/settle/validate
    reject any token older than the resource's latest token.
    """

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._lock = threading.RLock()
        self._clock = clock if clock is not None else time.time
        self._leases: dict[str, ResourceLeaseRecord] = {}
        self._states: dict[str, str] = {}
        self._current: dict[str, str] = {}
        self._last_token: dict[str, int] = {}
        self._receipts: dict[str, LeaseReleaseReceipt] = {}
        self._events: list[dict[str, Any]] = []

    def _append_event(self, event_type: str, at: float, **fields: Any) -> None:
        event = {
            "seq": len(self._events),
            "event_type": event_type,
            "at_unix_s": at,
        }
        event.update(fields)
        self._events.append(event)

    def _check_token(self, record: ResourceLeaseRecord, fencing_token: object) -> int:
        token = _require_int("fencing_token", fencing_token, minimum=1, error=LeaseValidationError)
        current = self._last_token.get(record.resource_id)
        if token != record.fencing_token or current != token:
            raise StaleFencingTokenError(
                f"stale fencing_token {token} for lease {record.lease_id!r} "
                f"(lease token {record.fencing_token}, current resource token {current})"
            )
        return token

    def _mark_expired(self, lease_id: str, now: float) -> ResourceLeaseRecord:
        record = self._leases[lease_id]
        if self._states.get(lease_id) == "active":
            self._states[lease_id] = "expired"
            if self._current.get(record.resource_id) == lease_id:
                del self._current[record.resource_id]
            self._append_event(
                "lease_expired",
                now,
                lease_id=lease_id,
                resource_ref=record.resource_id,
                fencing_token=record.fencing_token,
            )
        return record

    def acquire(
        self,
        resource_ref: str,
        holder_id: str,
        task_id: str,
        ttl_s: float,
        *,
        lease_id: str | None = None,
        now_unix_s: float | None = None,
    ) -> ResourceLeaseRecord:
        _require_text("resource_ref", resource_ref, LeaseValidationError)
        _require_text("holder_id", holder_id, LeaseValidationError)
        _require_text("task_id", task_id, LeaseValidationError)
        ttl = _require_ttl("ttl_s", ttl_s)
        if lease_id is not None:
            _require_text("lease_id", lease_id, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            if lease_id is not None:
                existing = self._leases.get(lease_id)
                if existing is not None:
                    if (
                        existing.resource_id == resource_ref
                        and existing.holder_id == holder_id
                        and existing.task_id == task_id
                    ):
                        state = self._states.get(lease_id)
                        if state == "active" and not existing.is_expired(now):
                            return existing
                        if state == "active":
                            self._mark_expired(lease_id, now)
                            raise LeaseExpiredError(
                                f"lease {lease_id!r} has expired at {now}"
                            )
                        if state == "expired":
                            raise LeaseExpiredError(
                                f"lease {lease_id!r} has expired at {now}"
                            )
                        raise LeaseTerminatedError(
                            f"lease {lease_id!r} already terminated as {state!r}"
                        )
                    raise LeaseError(
                        f"lease_id {lease_id!r} already exists for a different claim"
                    )
            current_id = self._current.get(resource_ref)
            if current_id is not None:
                current = self._leases[current_id]
                if current.is_expired(now):
                    self._mark_expired(current_id, now)
                else:
                    raise ResourceClaimConflictError(
                        f"resource {resource_ref!r} already leased by {current_id!r} "
                        f"(holder {current.holder_id!r}) until {current.expires_at_unix_s}"
                    )
            previous = self._last_token.get(resource_ref, 0)
            token = previous + 1
            if previous >= 1:
                assert_fencing_token_monotonic(previous, token)
            resolved_lease_id = (
                lease_id if lease_id is not None else f"lease-{resource_ref}-{token}"
            )
            if resolved_lease_id in self._leases:
                raise LeaseError(f"lease_id {resolved_lease_id!r} already exists")
            record = ResourceLeaseRecord(
                lease_id=resolved_lease_id,
                task_id=task_id,
                holder_id=holder_id,
                resource_id=resource_ref,
                fencing_token=token,
                acquired_at_unix_s=now,
                expires_at_unix_s=now + ttl,
            )
            self._leases[resolved_lease_id] = record
            self._states[resolved_lease_id] = "active"
            self._current[resource_ref] = resolved_lease_id
            self._last_token[resource_ref] = token
            self._append_event(
                "lease_acquired",
                now,
                lease_id=resolved_lease_id,
                resource_ref=resource_ref,
                holder_id=holder_id,
                task_id=task_id,
                fencing_token=token,
                expires_at_unix_s=record.expires_at_unix_s,
            )
            return record

    def _active_record(self, lease_id: str, fencing_token: object, now: float) -> ResourceLeaseRecord:
        record = self._leases.get(lease_id)
        if record is None:
            raise UnknownLeaseError(f"unknown lease_id {lease_id!r}")
        self._check_token(record, fencing_token)
        state = self._states.get(lease_id)
        if state == "expired":
            raise LeaseExpiredError(f"lease {lease_id!r} expired")
        if state != "active":
            raise LeaseTerminatedError(f"lease {lease_id!r} is {state!r}, not active")
        if self._current.get(record.resource_id) != lease_id:
            raise StaleFencingTokenError(
                f"lease {lease_id!r} is no longer the current lease for {record.resource_id!r}"
            )
        if record.is_expired(now):
            self._mark_expired(lease_id, now)
            raise LeaseExpiredError(
                f"lease {lease_id!r} expired at {record.expires_at_unix_s} (now={now})"
            )
        return record

    def validate(
        self,
        lease_id: str,
        fencing_token: int,
        *,
        now_unix_s: float | None = None,
    ) -> ResourceLeaseRecord:
        """Verify a holder may still act: current token, active and unexpired."""
        _require_text("lease_id", lease_id, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            return self._active_record(lease_id, fencing_token, now)

    def renew(
        self,
        lease_id: str,
        fencing_token: int,
        ttl_s: float,
        *,
        now_unix_s: float | None = None,
    ) -> ResourceLeaseRecord:
        _require_text("lease_id", lease_id, LeaseValidationError)
        ttl = _require_ttl("ttl_s", ttl_s)
        now = self._now(now_unix_s)
        with self._lock:
            record = self._active_record(lease_id, fencing_token, now)
            renewed = replace(record, expires_at_unix_s=now + ttl)
            self._leases[lease_id] = renewed
            self._append_event(
                "lease_renewed",
                now,
                lease_id=lease_id,
                resource_ref=renewed.resource_id,
                fencing_token=renewed.fencing_token,
                expires_at_unix_s=renewed.expires_at_unix_s,
            )
            return renewed

    def _terminate(
        self,
        lease_id: str,
        fencing_token: int,
        outcome: str,
        reason: str,
        now: float,
        *,
        require_unexpired: bool,
    ) -> LeaseReleaseReceipt:
        record = self._leases.get(lease_id)
        if record is None:
            raise UnknownLeaseError(f"unknown lease_id {lease_id!r}")
        self._check_token(record, fencing_token)
        state = self._states.get(lease_id)
        if state in ("released", "cancelled", "settled"):
            receipt = self._receipts.get(lease_id)
            if receipt is not None:
                return receipt
            raise LeaseTerminatedError(f"lease {lease_id!r} already {state}")
        if state == "expired":
            if outcome == "settled":
                raise LeaseExpiredError(f"lease {lease_id!r} has expired")
            receipt = self._receipts.get(lease_id)
            if receipt is not None:
                return receipt
            receipt = LeaseReleaseReceipt(
                lease_id=lease_id,
                resource_ref=record.resource_id,
                task_id=record.task_id,
                holder_id=record.holder_id,
                fencing_token=record.fencing_token,
                outcome=outcome,
                reason=reason,
                released_at_unix_s=now,
            )
            self._receipts[lease_id] = receipt
            return receipt
        if state != "active":
            raise LeaseTerminatedError(f"lease {lease_id!r} state {state!r} is invalid")
        if self._current.get(record.resource_id) != lease_id:
            raise StaleFencingTokenError(
                f"lease {lease_id!r} is no longer the current lease for {record.resource_id!r}"
            )
        if require_unexpired and record.is_expired(now):
            self._mark_expired(lease_id, now)
            raise LeaseExpiredError(
                f"lease {lease_id!r} expired at {record.expires_at_unix_s} (now={now})"
            )
        if self._current.get(record.resource_id) == lease_id:
            del self._current[record.resource_id]
        self._states[lease_id] = outcome
        receipt = LeaseReleaseReceipt(
            lease_id=lease_id,
            resource_ref=record.resource_id,
            task_id=record.task_id,
            holder_id=record.holder_id,
            fencing_token=record.fencing_token,
            outcome=outcome,
            reason=reason,
            released_at_unix_s=now,
        )
        self._receipts[lease_id] = receipt
        self._append_event(
            f"lease_{outcome}",
            now,
            lease_id=lease_id,
            resource_ref=record.resource_id,
            fencing_token=record.fencing_token,
            reason=reason,
        )
        return receipt

    def release(
        self,
        lease_id: str,
        fencing_token: int,
        *,
        reason: str = "released",
        now_unix_s: float | None = None,
    ) -> LeaseReleaseReceipt:
        _require_text("lease_id", lease_id, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            return self._terminate(
                lease_id,
                fencing_token,
                "released",
                reason,
                now,
                require_unexpired=False,
            )

    def cancel(
        self,
        lease_id: str,
        fencing_token: int,
        *,
        reason: str = "cancelled",
        now_unix_s: float | None = None,
    ) -> LeaseReleaseReceipt:
        _require_text("lease_id", lease_id, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            return self._terminate(
                lease_id,
                fencing_token,
                "cancelled",
                reason,
                now,
                require_unexpired=False,
            )

    def settle(
        self,
        lease_id: str,
        fencing_token: int,
        *,
        reason: str = "settled",
        now_unix_s: float | None = None,
    ) -> LeaseReleaseReceipt:
        _require_text("lease_id", lease_id, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            return self._terminate(
                lease_id,
                fencing_token,
                "settled",
                reason,
                now,
                require_unexpired=True,
            )

    def expire_leases(self, *, now_unix_s: float | None = None) -> tuple[ResourceLeaseRecord, ...]:
        now = self._now(now_unix_s)
        with self._lock:
            expired: list[ResourceLeaseRecord] = []
            for lease_id, record in list(self._leases.items()):
                if self._states.get(lease_id) == "active" and record.is_expired(now):
                    expired.append(self._mark_expired(lease_id, now))
            return tuple(expired)

    def current_lease(
        self,
        resource_ref: str,
        *,
        now_unix_s: float | None = None,
    ) -> ResourceLeaseRecord | None:
        _require_text("resource_ref", resource_ref, LeaseValidationError)
        now = self._now(now_unix_s)
        with self._lock:
            lease_id = self._current.get(resource_ref)
            if lease_id is None:
                return None
            record = self._leases[lease_id]
            if record.is_expired(now):
                self._mark_expired(lease_id, now)
                return None
            return record

    def get_lease(self, lease_id: str) -> ResourceLeaseRecord:
        with self._lock:
            record = self._leases.get(lease_id)
            if record is None:
                raise UnknownLeaseError(f"unknown lease_id {lease_id!r}")
            return record

    def lease_state(self, lease_id: str) -> str:
        with self._lock:
            if lease_id not in self._leases:
                raise UnknownLeaseError(f"unknown lease_id {lease_id!r}")
            return self._states[lease_id]

    def fencing_token(self, resource_ref: str) -> int:
        with self._lock:
            return self._last_token.get(resource_ref, 0)

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        with self._lock:
            return _clone_events(self._events)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            body = {
                "leases": {
                    lease_id: record.to_dict()
                    for lease_id, record in self._leases.items()
                },
                "states": dict(self._states),
                "current": dict(self._current),
                "fencing_tokens": dict(self._last_token),
                "receipts": {
                    lease_id: receipt.to_dict()
                    for lease_id, receipt in self._receipts.items()
                },
                "events": [copy.deepcopy(event) for event in self._events],
            }
            body["fingerprint"] = compute_fingerprint(body)
            return body


# ---------------------------------------------------------------------------
# Approvals
# ---------------------------------------------------------------------------


def canonical_task_digest(task_payload: Any) -> str:
    """Canonical SHA-256 digest of the exact task payload (JSON canonical)."""
    if hasattr(task_payload, "to_dict") and callable(task_payload.to_dict):
        task_payload = task_payload.to_dict()
    return compute_fingerprint(task_payload)


def approval_binding_fingerprint(
    task_id: str, task_digest: str, policy_version: str
) -> str:
    """Fingerprint binding an approval to task_id + task digest + policy version."""
    return compute_fingerprint(
        {
            "kind": APPROVAL_BINDING_KIND,
            "task_id": task_id,
            "task_digest": task_digest,
            "policy_version": policy_version,
        }
    )


@dataclass(frozen=True)
class ApprovalRequest:
    """Approval request state plus its append-only ApprovalEvent chain."""

    approval_id: str
    task_id: str
    task_digest: str
    policy_version: str
    action_fingerprint: str
    requested_by: str
    expires_at_unix_s: float
    created_at_unix_s: float
    state: str
    events: tuple[ApprovalEventRecord, ...] = ()
    decided_by: str | None = None
    decision_reason: str | None = None

    @property
    def rejected(self) -> bool:
        return self.state == "denied"

    @property
    def latest_event(self) -> ApprovalEventRecord | None:
        return self.events[-1] if self.events else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_id": self.approval_id,
            "task_id": self.task_id,
            "task_digest": self.task_digest,
            "policy_version": self.policy_version,
            "action_fingerprint": self.action_fingerprint,
            "requested_by": self.requested_by,
            "expires_at_unix_s": self.expires_at_unix_s,
            "created_at_unix_s": self.created_at_unix_s,
            "state": self.state,
            "decided_by": self.decided_by,
            "decision_reason": self.decision_reason,
            "events": [event.to_dict() for event in self.events],
        }

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(self.to_dict())


class ApprovalGate(_ClockMixin):
    """Thread-safe pre-dispatch approval gate keyed by task/digest/policy.

    Requests are keyed by ``(task_id, canonical_task_digest(task), policy_version)``
    and events are schema ``ApprovalEvent`` records chained by fingerprint.  A
    request is pending until exactly one single-shot approve/reject/expire/revoke
    decision; rejected (schema state ``denied``) and expired are terminal.
    """

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._lock = threading.RLock()
        self._cond = threading.Condition(self._lock)
        self._clock = clock if clock is not None else time.time
        self._requests: dict[str, ApprovalRequest] = {}
        self._by_key: dict[tuple[str, str, str], str] = {}
        self._audit_events: list[ApprovalEventRecord] = []

    @staticmethod
    def binding_fingerprint(task_id: str, task_digest: str, policy_version: str) -> str:
        return approval_binding_fingerprint(task_id, task_digest, policy_version)

    @staticmethod
    def _resolve_digest(task: Any, task_digest: str | None) -> str:
        computed: str | None = None
        if task is not None:
            computed = canonical_task_digest(task)
        if task_digest is None:
            if computed is None:
                raise ApprovalError("either task payload or task_digest is required")
            return computed
        _require_fingerprint("task_digest", task_digest, ApprovalError)
        if computed is not None and computed != task_digest:
            raise ApprovalDigestMismatchError(
                f"task payload digest {computed} does not match supplied task_digest {task_digest}"
            )
        return task_digest

    def _get_locked(self, approval_id: str) -> ApprovalRequest:
        request = self._requests.get(approval_id)
        if request is None:
            raise UnknownApprovalError(f"unknown approval_id {approval_id!r}")
        return request

    def _store_locked(self, request: ApprovalRequest) -> ApprovalRequest:
        self._requests[request.approval_id] = request
        self._cond.notify_all()
        return request

    def _append_locked(
        self,
        request: ApprovalRequest,
        *,
        state: str,
        actor_id: str,
        occurred_at: float,
        reason: str,
    ) -> ApprovalRequest:
        previous = request.events[-1] if request.events else None
        event = ApprovalEventRecord(
            approval_id=request.approval_id,
            task_id=request.task_id,
            seq=len(request.events),
            state=state,
            actor_id=actor_id,
            action_fingerprint=request.action_fingerprint,
            occurred_at_unix_s=occurred_at,
            reason=reason,
            previous_event_fingerprint=previous.fingerprint if previous is not None else None,
        )
        if previous is not None:
            event.follows(previous)
        elif state != "pending" or event.seq != 0:
            raise ApprovalError("approval event chain must start with a pending event at seq 0")
        self._audit_events.append(event)
        return replace(request, events=request.events + (event,))

    def _refresh_locked(self, request: ApprovalRequest, now: float) -> ApprovalRequest:
        if request.state in ("pending", "approved") and now >= request.expires_at_unix_s:
            expired = self._append_locked(
                request,
                state="expired",
                actor_id="system:expiry",
                occurred_at=now,
                reason="approval expired",
            )
            expired = replace(
                expired,
                state="expired",
                decided_by="system:expiry",
                decision_reason="approval expired",
            )
            return self._store_locked(expired)
        return request

    def request(
        self,
        task_id: str,
        task: Any,
        policy_version: str,
        requested_by: str,
        expires_at_unix_s: float,
        *,
        approval_id: str | None = None,
        task_digest: str | None = None,
        reason: str = "approval requested",
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        _require_text("task_id", task_id, ApprovalError)
        _require_text("policy_version", policy_version, ApprovalError)
        _require_text("requested_by", requested_by, ApprovalError)
        _require_text("reason", reason, ApprovalError)
        expires = _require_time("expires_at_unix_s", expires_at_unix_s, ApprovalError)
        now = self._now(now_unix_s)
        if expires <= now:
            raise ApprovalError("expires_at_unix_s must be in the future of now_unix_s")
        digest = self._resolve_digest(task, task_digest)
        binding = approval_binding_fingerprint(task_id, digest, policy_version)
        if approval_id is not None:
            _require_text("approval_id", approval_id, ApprovalError)
        resolved_id = (
            approval_id
            if approval_id is not None
            else f"approval-{task_id}-{binding[len('sha256:'):][:16]}"
        )
        with self._lock:
            key = (task_id, digest, policy_version)
            existing_id = self._by_key.get(key)
            if existing_id is not None:
                existing = self._requests[existing_id]
                if existing.state == "pending":
                    if (
                        existing.requested_by == requested_by
                        and existing.expires_at_unix_s == expires
                        and (approval_id is None or approval_id == existing.approval_id)
                    ):
                        return existing
                    raise ApprovalConflictError(
                        "conflicting duplicate approval request for the same task/digest/policy"
                    )
                raise ApprovalConflictError(
                    f"approval for this task/digest/policy already decided as {existing.state!r}; "
                    "replayed request rejected"
                )
            if resolved_id in self._requests:
                raise ApprovalConflictError(f"duplicate approval_id {resolved_id!r}")
            pending_event = ApprovalEventRecord(
                approval_id=resolved_id,
                task_id=task_id,
                seq=0,
                state="pending",
                actor_id=requested_by,
                action_fingerprint=binding,
                occurred_at_unix_s=now,
                reason=reason,
                previous_event_fingerprint=None,
            )
            self._audit_events.append(pending_event)
            record = ApprovalRequest(
                approval_id=resolved_id,
                task_id=task_id,
                task_digest=digest,
                policy_version=policy_version,
                action_fingerprint=binding,
                requested_by=requested_by,
                expires_at_unix_s=expires,
                created_at_unix_s=now,
                state="pending",
                events=(pending_event,),
            )
            self._by_key[key] = resolved_id
            return self._store_locked(record)

    def get_request(
        self, approval_id: str, *, now_unix_s: float | None = None
    ) -> ApprovalRequest:
        _require_text("approval_id", approval_id, ApprovalError)
        now = self._now(now_unix_s)
        with self._lock:
            request = self._get_locked(approval_id)
            return self._refresh_locked(request, now)

    def _check_binding(
        self,
        request: ApprovalRequest,
        task_digest: str | None,
        policy_version: str | None,
    ) -> None:
        if task_digest is not None:
            _require_fingerprint("task_digest", task_digest, ApprovalError)
            if task_digest != request.task_digest:
                raise ApprovalDigestMismatchError(
                    f"task digest mismatch for approval {request.approval_id!r}"
                )
        if policy_version is not None:
            _require_text("policy_version", policy_version, ApprovalError)
            if policy_version != request.policy_version:
                raise ApprovalPolicyMismatchError(
                    f"policy_version mismatch for approval {request.approval_id!r}: "
                    f"expected {request.policy_version!r}, got {policy_version!r}"
                )

    def approve(
        self,
        approval_id: str,
        actor_id: str,
        *,
        reason: str = "approved",
        task_digest: str | None = None,
        policy_version: str | None = None,
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        _require_text("approval_id", approval_id, ApprovalError)
        _require_text("actor_id", actor_id, ApprovalError)
        _require_text("reason", reason, ApprovalError)
        now = self._now(now_unix_s)
        with self._lock:
            request = self._refresh_locked(self._get_locked(approval_id), now)
            self._check_binding(request, task_digest, policy_version)
            if request.state == "expired":
                raise ApprovalExpiredError(f"approval {approval_id!r} has expired")
            if request.state != "pending":
                raise ApprovalConflictError(
                    f"approval {approval_id!r} already decided as {request.state!r}; "
                    "duplicate/replayed/conflicting approval rejected"
                )
            if actor_id == request.requested_by:
                raise ApprovalSelfApprovalError(
                    f"actor {actor_id!r} cannot approve their own approval request"
                )
            event = self._append_locked(
                request,
                state="approved",
                actor_id=actor_id,
                occurred_at=now,
                reason=reason,
            )
            approved = replace(
                event,
                state="approved",
                decided_by=actor_id,
                decision_reason=reason,
            )
            return self._store_locked(approved)

    def reject(
        self,
        approval_id: str,
        actor_id: str,
        *,
        reason: str = "rejected",
        task_digest: str | None = None,
        policy_version: str | None = None,
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        _require_text("approval_id", approval_id, ApprovalError)
        _require_text("actor_id", actor_id, ApprovalError)
        _require_text("reason", reason, ApprovalError)
        now = self._now(now_unix_s)
        with self._lock:
            request = self._refresh_locked(self._get_locked(approval_id), now)
            self._check_binding(request, task_digest, policy_version)
            if request.state == "expired":
                raise ApprovalExpiredError(f"approval {approval_id!r} has expired")
            if request.state != "pending":
                raise ApprovalConflictError(
                    f"approval {approval_id!r} already decided as {request.state!r}; "
                    "duplicate/replayed/conflicting rejection rejected"
                )
            event = self._append_locked(
                request,
                state="denied",
                actor_id=actor_id,
                occurred_at=now,
                reason=reason,
            )
            denied = replace(
                event,
                state="denied",
                decided_by=actor_id,
                decision_reason=reason,
            )
            return self._store_locked(denied)

    def deny(
        self,
        approval_id: str,
        actor_id: str,
        *,
        reason: str = "rejected",
        task_digest: str | None = None,
        policy_version: str | None = None,
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        return self.reject(
            approval_id,
            actor_id,
            reason=reason,
            task_digest=task_digest,
            policy_version=policy_version,
            now_unix_s=now_unix_s,
        )

    def expire(
        self,
        approval_id: str,
        *,
        actor_id: str = "system:expiry",
        reason: str = "approval expired",
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        _require_text("approval_id", approval_id, ApprovalError)
        _require_text("actor_id", actor_id, ApprovalError)
        _require_text("reason", reason, ApprovalError)
        now = self._now(now_unix_s)
        with self._lock:
            request = self._refresh_locked(self._get_locked(approval_id), now)
            if request.state == "expired":
                return request
            if request.state in ("denied", "revoked"):
                raise ApprovalConflictError(
                    f"approval {approval_id!r} is terminal ({request.state}); cannot expire"
                )
            event = self._append_locked(
                request,
                state="expired",
                actor_id=actor_id,
                occurred_at=now,
                reason=reason,
            )
            expired = replace(
                event,
                state="expired",
                decided_by=actor_id,
                decision_reason=reason,
            )
            return self._store_locked(expired)

    def revoke(
        self,
        approval_id: str,
        actor_id: str,
        *,
        reason: str = "revoked",
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        _require_text("approval_id", approval_id, ApprovalError)
        _require_text("actor_id", actor_id, ApprovalError)
        _require_text("reason", reason, ApprovalError)
        now = self._now(now_unix_s)
        with self._lock:
            request = self._refresh_locked(self._get_locked(approval_id), now)
            if request.state == "expired":
                raise ApprovalExpiredError(f"approval {approval_id!r} has expired")
            if request.state == "revoked":
                return request
            if request.state != "approved":
                raise ApprovalConflictError(
                    f"only an approved approval can be revoked; state is {request.state!r}"
                )
            event = self._append_locked(
                request,
                state="revoked",
                actor_id=actor_id,
                occurred_at=now,
                reason=reason,
            )
            revoked = replace(
                event,
                state="revoked",
                decided_by=actor_id,
                decision_reason=reason,
            )
            return self._store_locked(revoked)

    def authorize(
        self,
        task_id: str,
        task: Any,
        policy_version: str,
        *,
        approval_id: str | None = None,
        task_digest: str | None = None,
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        """Return the approved request or raise the specific denial reason."""
        _require_text("task_id", task_id, ApprovalError)
        _require_text("policy_version", policy_version, ApprovalError)
        digest = self._resolve_digest(task, task_digest)
        now = self._now(now_unix_s)
        with self._lock:
            if approval_id is not None:
                _require_text("approval_id", approval_id, ApprovalError)
                request = self._get_locked(approval_id)
                request = self._refresh_locked(request, now)
                if request.task_id != task_id:
                    raise ApprovalBindingError(
                        f"approval {approval_id!r} is bound to task {request.task_id!r}, "
                        f"not {task_id!r}"
                    )
                if request.task_digest != digest:
                    raise ApprovalDigestMismatchError(
                        f"task digest mismatch for approval {approval_id!r}"
                    )
                if request.policy_version != policy_version:
                    raise ApprovalPolicyMismatchError(
                        f"policy_version mismatch for approval {approval_id!r}"
                    )
            else:
                key = (task_id, digest, policy_version)
                existing_id = self._by_key.get(key)
                if existing_id is None:
                    raise ApprovalRequiredError(
                        "approval missing for task "
                        f"{task_id!r} digest {digest} policy {policy_version!r}"
                    )
                request = self._refresh_locked(self._requests[existing_id], now)
            if request.state == "pending":
                raise ApprovalPendingError(
                    f"approval {request.approval_id!r} is still pending"
                )
            if request.state == "denied":
                raise ApprovalRejectedError(
                    f"approval {request.approval_id!r} was rejected"
                )
            if request.state == "revoked":
                raise ApprovalRevokedError(
                    f"approval {request.approval_id!r} was revoked"
                )
            if request.state == "expired":
                raise ApprovalExpiredError(
                    f"approval {request.approval_id!r} has expired"
                )
            if request.state != "approved":
                raise ApprovalError(
                    f"approval {request.approval_id!r} has unknown state {request.state!r}"
                )
            expected = approval_binding_fingerprint(task_id, digest, policy_version)
            latest = request.latest_event
            if latest is None or latest.state != "approved" or not latest.authorizes(expected):
                raise ApprovalBindingError(
                    f"approval {request.approval_id!r} does not authorize this binding"
                )
            return request

    def require_approved(
        self,
        task_id: str,
        task: Any,
        policy_version: str,
        *,
        approval_id: str | None = None,
        task_digest: str | None = None,
        now_unix_s: float | None = None,
    ) -> ApprovalRequest:
        return self.authorize(
            task_id,
            task,
            policy_version,
            approval_id=approval_id,
            task_digest=task_digest,
            now_unix_s=now_unix_s,
        )

    def wait_for_decision(
        self, approval_id: str, timeout_s: float, *, now_unix_s: float | None = None
    ) -> ApprovalRequest:
        """Block until the approval leaves pending or timeout_s elapses."""
        _require_text("approval_id", approval_id, ApprovalError)
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)):
            raise ApprovalError("timeout_s must be a finite number")
        timeout = float(timeout_s)
        if not math.isfinite(timeout) or timeout <= 0.0:
            raise ApprovalError("timeout_s must be a finite number > 0")
        deadline = time.monotonic() + timeout
        with self._cond:
            while True:
                request = self._get_locked(approval_id)
                now = self._now(now_unix_s)
                request = self._refresh_locked(request, now)
                if request.state != "pending":
                    return request
                remaining = deadline - time.monotonic()
                if remaining <= 0.0:
                    return request
                self._cond.wait(remaining)

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        with self._lock:
            return tuple(event.to_dict() for event in self._audit_events)

    @property
    def audit_events(self) -> tuple[ApprovalEventRecord, ...]:
        with self._lock:
            return tuple(self._audit_events)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            body = {
                "requests": [request.to_dict() for request in self._requests.values()],
                "events": [event.to_dict() for event in self._audit_events],
            }
            body["fingerprint"] = compute_fingerprint(body)
            return body


# ---------------------------------------------------------------------------
# Idempotency / dispatch records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DispatchRecord:
    """One idempotency key meaning with a CAS pending -> dispatched state."""

    task_id: str
    idempotency_key: str
    request_fingerprint: str
    state: str
    created_at_unix_s: float
    updated_at_unix_s: float
    dispatched_at_unix_s: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "idempotency_key": self.idempotency_key,
            "request_fingerprint": self.request_fingerprint,
            "state": self.state,
            "created_at_unix_s": self.created_at_unix_s,
            "updated_at_unix_s": self.updated_at_unix_s,
            "dispatched_at_unix_s": self.dispatched_at_unix_s,
        }


class IdempotencyStore(_ClockMixin):
    """Thread-safe one-meaning-per-key store plus dispatch side-effect guard.

    A key is bound to exactly one task_id and one canonical request payload
    fingerprint.  Dispatch is a CAS from ``pending`` to ``dispatched``; a second
    dispatch for the same record raises ``DuplicateDispatchError``.  A retry
    attempt must mint both a new task_id and a new idempotency key.
    """

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._lock = threading.RLock()
        self._clock = clock if clock is not None else time.time
        self._by_key: dict[str, DispatchRecord] = {}
        self._key_by_task: dict[str, str] = {}
        self._events: list[dict[str, Any]] = []

    def _append_event(self, event_type: str, at: float, **fields: Any) -> None:
        event = {
            "seq": len(self._events),
            "event_type": event_type,
            "at_unix_s": at,
        }
        event.update(fields)
        self._events.append(event)

    def register(
        self,
        task_id: str,
        idempotency_key: str,
        payload: Any,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        _require_text("task_id", task_id, IdempotencyError)
        _require_text("idempotency_key", idempotency_key, IdempotencyError)
        fingerprint = compute_fingerprint(payload)
        now = self._now(now_unix_s)
        with self._lock:
            existing = self._by_key.get(idempotency_key)
            if existing is not None:
                if existing.task_id != task_id:
                    raise IdempotencyConflictError(
                        f"idempotency_key {idempotency_key!r} already bound to task "
                        f"{existing.task_id!r}, not {task_id!r}"
                    )
                if existing.request_fingerprint != fingerprint:
                    raise IdempotencyConflictError(
                        f"idempotency_key {idempotency_key!r} already bound to a different payload"
                    )
                return existing
            bound_key = self._key_by_task.get(task_id)
            if bound_key is not None and bound_key != idempotency_key:
                raise IdempotencyConflictError(
                    f"task_id {task_id!r} already bound to idempotency key {bound_key!r}; "
                    "a retry attempt must mint a new task_id and a new idempotency key"
                )
            record = DispatchRecord(
                task_id=task_id,
                idempotency_key=idempotency_key,
                request_fingerprint=fingerprint,
                state="pending",
                created_at_unix_s=now,
                updated_at_unix_s=now,
                dispatched_at_unix_s=None,
            )
            self._by_key[idempotency_key] = record
            self._key_by_task[task_id] = idempotency_key
            self._append_event(
                "dispatch_registered",
                now,
                task_id=task_id,
                idempotency_key=idempotency_key,
                request_fingerprint=fingerprint,
            )
            return record

    def register_dispatch(
        self,
        task_id: str,
        idempotency_key: str,
        payload: Any,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        return self.register(
            task_id, idempotency_key, payload, now_unix_s=now_unix_s
        )

    def prepare_dispatch(
        self,
        task_id: str,
        idempotency_key: str,
        payload: Any,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        return self.register(
            task_id, idempotency_key, payload, now_unix_s=now_unix_s
        )

    def dispatch(
        self,
        task_id: str,
        idempotency_key: str,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        """CAS pending -> dispatched; duplicate dispatch is rejected."""
        _require_text("task_id", task_id, IdempotencyError)
        _require_text("idempotency_key", idempotency_key, IdempotencyError)
        now = self._now(now_unix_s)
        with self._lock:
            record = self._by_key.get(idempotency_key)
            if record is None:
                raise UnknownDispatchError(
                    f"unknown dispatch key {idempotency_key!r}"
                )
            if record.task_id != task_id:
                raise IdempotencyConflictError(
                    f"idempotency_key {idempotency_key!r} is bound to task "
                    f"{record.task_id!r}, not {task_id!r}"
                )
            if record.state == "dispatched":
                raise DuplicateDispatchError(
                    f"duplicate dispatch rejected for task {task_id!r} key "
                    f"{idempotency_key!r}; already dispatched at {record.dispatched_at_unix_s}"
                )
            if record.state != "pending":
                raise InvalidDispatchStateError(
                    f"cannot dispatch record in state {record.state!r}"
                )
            dispatched = replace(
                record,
                state="dispatched",
                updated_at_unix_s=now,
                dispatched_at_unix_s=now,
            )
            self._by_key[idempotency_key] = dispatched
            self._append_event(
                "dispatch_committed",
                now,
                task_id=task_id,
                idempotency_key=idempotency_key,
                request_fingerprint=record.request_fingerprint,
            )
            return dispatched

    def mark_dispatched(
        self,
        task_id: str,
        idempotency_key: str,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        return self.dispatch(task_id, idempotency_key, now_unix_s=now_unix_s)

    def dispatch_new(
        self,
        task_id: str,
        idempotency_key: str,
        payload: Any,
        *,
        now_unix_s: float | None = None,
    ) -> DispatchRecord:
        now = self._now(now_unix_s)
        with self._lock:
            self.register(task_id, idempotency_key, payload, now_unix_s=now)
            return self.dispatch(task_id, idempotency_key, now_unix_s=now)

    def get_record(self, task_id: str, idempotency_key: str) -> DispatchRecord:
        _require_text("task_id", task_id, IdempotencyError)
        _require_text("idempotency_key", idempotency_key, IdempotencyError)
        with self._lock:
            record = self._by_key.get(idempotency_key)
            if record is None:
                raise UnknownDispatchError(f"unknown dispatch key {idempotency_key!r}")
            if record.task_id != task_id:
                raise IdempotencyConflictError(
                    f"idempotency_key {idempotency_key!r} is bound to task "
                    f"{record.task_id!r}, not {task_id!r}"
                )
            return record

    def lookup(self, idempotency_key: str) -> DispatchRecord | None:
        _require_text("idempotency_key", idempotency_key, IdempotencyError)
        with self._lock:
            return self._by_key.get(idempotency_key)

    def is_dispatched(self, idempotency_key: str, *, task_id: str | None = None) -> bool:
        with self._lock:
            record = self._by_key.get(idempotency_key)
            if record is None or record.state != "dispatched":
                return False
            if task_id is not None and record.task_id != task_id:
                return False
            return True

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        with self._lock:
            return _clone_events(self._events)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            body = {
                "records": [record.to_dict() for record in self._by_key.values()],
                "events": [copy.deepcopy(event) for event in self._events],
            }
            body["fingerprint"] = compute_fingerprint(body)
            return body


__all__ = [
    "APPROVAL_BINDING_KIND",
    "ApprovalBindingError",
    "ApprovalConflictError",
    "ApprovalDigestMismatchError",
    "ApprovalError",
    "ApprovalExpiredError",
    "ApprovalGate",
    "ApprovalPendingError",
    "ApprovalPolicyMismatchError",
    "ApprovalRejectedError",
    "ApprovalRequest",
    "ApprovalRequiredError",
    "ApprovalRevokedError",
    "ApprovalSelfApprovalError",
    "BudgetConflictError",
    "BudgetError",
    "BudgetLedger",
    "BudgetValidationError",
    "DispatchRecord",
    "DuplicateDispatchError",
    "GovernanceError",
    "IdempotencyConflictError",
    "IdempotencyError",
    "IdempotencyStore",
    "InvalidBudgetOperationError",
    "InvalidDispatchStateError",
    "LeaseError",
    "LeaseExpiredError",
    "LeaseReleaseReceipt",
    "LeaseTerminatedError",
    "LeaseValidationError",
    "OverBudgetError",
    "ReservationRecord",
    "ResourceClaimConflictError",
    "ResourceLease",
    "SettlementReceipt",
    "StaleFencingTokenError",
    "UnknownApprovalError",
    "UnknownDispatchError",
    "UnknownLeaseError",
    "UnknownLedgerError",
    "UnknownReservationError",
    "approval_binding_fingerprint",
    "canonical_task_digest",
]