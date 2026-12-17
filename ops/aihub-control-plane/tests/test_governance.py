"""Tests for AIHub control-plane P1 governance primitives (stdlib unittest only)."""
from __future__ import annotations

import json
import pathlib
import sys
import threading
import unittest
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane import (
    ApprovalEvent as ApprovalEventRecord,
    BudgetLedger as BudgetLedgerRecord,
    ResourceLease as ResourceLeaseRecord,
    canonical_json,
    compute_fingerprint,
)
from aihub_control_plane.governance import (
    ApprovalConflictError,
    ApprovalDigestMismatchError,
    ApprovalExpiredError,
    ApprovalGate,
    ApprovalPendingError,
    ApprovalPolicyMismatchError,
    ApprovalRejectedError,
    ApprovalRequest,
    ApprovalRequiredError,
    ApprovalSelfApprovalError,
    BudgetConflictError,
    BudgetError,
    BudgetLedger,
    BudgetValidationError,
    DispatchRecord,
    DuplicateDispatchError,
    IdempotencyConflictError,
    IdempotencyError,
    IdempotencyStore,
    InvalidBudgetOperationError,
    LeaseError,
    LeaseExpiredError,
    LeaseReleaseReceipt,
    LeaseValidationError,
    OverBudgetError,
    ReservationRecord,
    ResourceClaimConflictError,
    ResourceLease,
    SettlementReceipt,
    StaleFencingTokenError,
    UnknownDispatchError,
    UnknownLeaseError,
    UnknownLedgerError,
    UnknownReservationError,
    approval_binding_fingerprint,
    canonical_task_digest,
)


def _fingerprint_of_snapshot(snapshot: dict[str, Any]) -> str:
    body = {key: value for key, value in snapshot.items() if key != "fingerprint"}
    return compute_fingerprint(body)


def _budget(
    limit: int = 500,
    task_id: str = "task-1",
    currency: str = "USD",
    ledger_id: str = "ledger-1",
) -> BudgetLedger:
    manager = BudgetLedger()
    manager.open_ledger(ledger_id, task_id, currency, 2, limit, now_unix_s=1000.0)
    return manager


TASK_PAYLOAD: dict[str, Any] = {
    "task_id": "task-1",
    "command": "deploy",
    "params": {"env": "prod", "replicas": 3},
}
POLICY = "policy.v1"


def _request_approval(
    gate: ApprovalGate,
    *,
    task_id: str = "task-1",
    task: Any = None,
    policy_version: str = POLICY,
    requested_by: str = "requester",
    expires_at_unix_s: float = 2000.0,
    now_unix_s: float = 1000.0,
    **kwargs: Any,
) -> ApprovalRequest:
    return gate.request(
        task_id,
        TASK_PAYLOAD if task is None else task,
        policy_version,
        requested_by,
        expires_at_unix_s,
        now_unix_s=now_unix_s,
        **kwargs,
    )


class BudgetLedgerTests(unittest.TestCase):
    def test_open_ledger_uses_schema_record_and_rejects_conflicts(self) -> None:
        manager = BudgetLedger()
        ledger = manager.open_ledger("ledger-1", "task-1", "USD", 2, 500, now_unix_s=1000.0)
        self.assertIsInstance(ledger, BudgetLedgerRecord)
        self.assertEqual(ledger.available_minor_units, 500)
        self.assertEqual(manager.available("task-1", "USD"), 500)
        again = manager.open_ledger("ledger-1", "task-1", "USD", 2, 500, now_unix_s=1001.0)
        self.assertEqual(again, ledger)
        with self.assertRaises(BudgetConflictError):
            manager.open_ledger("ledger-1", "task-1", "USD", 2, 600, now_unix_s=1002.0)
        with self.assertRaises(BudgetConflictError):
            manager.open_ledger("ledger-2", "task-1", "USD", 2, 500, now_unix_s=1002.0)
        with self.assertRaises(UnknownLedgerError):
            manager.get_ledger("task-1", "EUR")

    def test_reserve_and_commit_update_schema_record_and_journal(self) -> None:
        manager = _budget()
        reservation = manager.reserve("res-1", "task-1", "USD", 400, now_unix_s=1001.0)
        self.assertIsInstance(reservation, ReservationRecord)
        self.assertEqual(reservation.status, "reserved")
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (400, 0))
        self.assertEqual(ledger.available_minor_units, 100)
        receipt = manager.commit("res-1", 250, now_unix_s=1002.0)
        self.assertIsInstance(receipt, SettlementReceipt)
        self.assertEqual(receipt.kind, "commit")
        self.assertEqual(receipt.amount_minor_units, 250)
        self.assertFalse(receipt.fallback)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 250))
        self.assertEqual(ledger.available_minor_units, 250)
        settled = manager.get_reservation("res-1")
        self.assertEqual(settled.status, "committed")
        self.assertEqual(settled.settled_minor_units, 250)
        self.assertEqual(settled.settlement_kind, "commit")
        self.assertEqual(settled.settlement_key, "res-1")
        events = manager.events
        self.assertEqual(
            [event["event_type"] for event in events],
            ["ledger_opened", "budget_reserved", "budget_committed"],
        )
        self.assertEqual([event["seq"] for event in events], [0, 1, 2])
        snapshot = manager.snapshot()
        json.dumps(snapshot)
        canonical_json(snapshot)
        self.assertEqual(snapshot["fingerprint"], _fingerprint_of_snapshot(snapshot))

    def test_over_budget_reserve_rejected_without_mutation(self) -> None:
        manager = _budget(limit=500)
        with self.assertRaises(OverBudgetError):
            manager.reserve("res-1", "task-1", "USD", 501, now_unix_s=1001.0)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))
        self.assertNotIn("res-1", manager.snapshot()["reservations"])
        manager.reserve("res-1", "task-1", "USD", 500, now_unix_s=1001.0)
        with self.assertRaises(OverBudgetError):
            manager.reserve("res-2", "task-1", "USD", 1, now_unix_s=1002.0)
        self.assertEqual(manager.available("task-1", "USD"), 0)

    def test_commit_overrun_rejected_and_commit_above_reservation_allowed(self) -> None:
        manager = _budget(limit=500)
        manager.reserve("res-1", "task-1", "USD", 400, now_unix_s=1001.0)
        with self.assertRaises(OverBudgetError):
            manager.commit("res-1", 900, now_unix_s=1002.0)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (400, 0))
        self.assertEqual(manager.get_reservation("res-1").status, "reserved")
        # Actual 500 = reserved 400 + 100 of the remaining 100 available.
        receipt = manager.commit("res-1", 500, now_unix_s=1002.0)
        self.assertEqual(receipt.amount_minor_units, 500)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 500))
        self.assertEqual(ledger.available_minor_units, 0)

    def test_negative_zero_unknown_and_malformed_operations_rejected(self) -> None:
        manager = _budget()
        for bad in (-1, 0, True, 1.5, "10"):
            with self.assertRaises(BudgetValidationError):
                manager.reserve("res-bad", "task-1", "USD", bad, now_unix_s=1001.0)
        for bad in (-5, 0, False):
            with self.assertRaises(BudgetValidationError):
                manager.charge("charge-bad", "task-1", "USD", bad, now_unix_s=1001.0)
        with self.assertRaises(UnknownLedgerError):
            manager.reserve("res-x", "task-other", "USD", 10, now_unix_s=1001.0)
        with self.assertRaises(UnknownReservationError):
            manager.release("missing", now_unix_s=1001.0)
        with self.assertRaises(UnknownReservationError):
            manager.commit("missing", 10, now_unix_s=1001.0)
        with self.assertRaises(UnknownReservationError):
            manager.settle_fallback("missing", now_unix_s=1001.0)
        with self.assertRaises(UnknownLedgerError):
            manager.charge("charge-x", "task-other", "USD", 10, now_unix_s=1001.0)
        snapshot = manager.snapshot()
        self.assertEqual(snapshot["reservations"], [])
        self.assertEqual(snapshot["settlements"], [])
        self.assertEqual(len(snapshot["events"]), 1)

    def test_reserve_idempotent_and_conflicting_reuse_rejected(self) -> None:
        manager = _budget()
        first = manager.reserve("res-1", "task-1", "USD", 200, now_unix_s=1001.0)
        second = manager.reserve("res-1", "task-1", "USD", 200, now_unix_s=1002.0)
        self.assertEqual(first, second)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual(ledger.reserved_minor_units, 200)
        self.assertEqual(len(manager.events), 2)
        with self.assertRaises(BudgetConflictError):
            manager.reserve("res-1", "task-1", "USD", 201, now_unix_s=1003.0)
        manager.open_ledger("ledger-eur", "task-1", "EUR", 2, 300, now_unix_s=1000.0)
        with self.assertRaises(BudgetConflictError):
            manager.reserve("res-1", "task-1", "EUR", 200, now_unix_s=1003.0)
        self.assertEqual(manager.get_ledger("task-1", "EUR").reserved_minor_units, 0)

    def test_release_and_double_release_noop(self) -> None:
        manager = _budget()
        manager.reserve("res-1", "task-1", "USD", 300, now_unix_s=1001.0)
        receipt = manager.release("res-1", now_unix_s=1002.0)
        self.assertEqual(receipt.kind, "release")
        self.assertEqual(receipt.amount_minor_units, 0)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0))
        self.assertEqual(ledger.available_minor_units, 500)
        released = manager.get_reservation("res-1")
        self.assertEqual(released.status, "released")
        self.assertEqual(released.settlement_kind, "release")
        events_before = manager.events
        receipt_again = manager.release("res-1", now_unix_s=1003.0)
        self.assertEqual(receipt, receipt_again)
        self.assertEqual(manager.events, events_before)
        self.assertEqual(manager.get_ledger("task-1", "USD").reserved_minor_units, 0)
        manager.reserve("res-2", "task-1", "USD", 100, now_unix_s=1004.0)
        manager.commit("res-2", 50, now_unix_s=1005.0)
        with self.assertRaises(BudgetConflictError):
            manager.release("res-2", now_unix_s=1006.0)

    def test_duplicate_settlement_idempotent_and_conflicts(self) -> None:
        manager = _budget()
        manager.reserve("res-1", "task-1", "USD", 400, now_unix_s=1001.0)
        first = manager.commit("res-1", 300, settlement_key="settle-1", now_unix_s=1002.0)
        second = manager.commit("res-1", 300, settlement_key="settle-1", now_unix_s=1003.0)
        self.assertEqual(first, second)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 300))
        self.assertEqual(len(manager.events), 3)
        with self.assertRaises(BudgetConflictError):
            manager.commit("res-1", 300, settlement_key="settle-2", now_unix_s=1004.0)
        with self.assertRaises(BudgetConflictError):
            manager.commit("res-1", 301, settlement_key="settle-1", now_unix_s=1004.0)
        with self.assertRaises(BudgetConflictError):
            manager.release("res-1", now_unix_s=1004.0)
        manager.reserve("res-2", "task-1", "USD", 100, now_unix_s=1005.0)
        with self.assertRaises(BudgetConflictError):
            manager.commit("res-2", 100, settlement_key="settle-1", now_unix_s=1006.0)
        self.assertEqual(manager.get_ledger("task-1", "USD").spent_minor_units, 300)

    def test_explicit_fallback_never_silently_zero(self) -> None:
        manager = _budget()
        manager.reserve("res-1", "task-1", "USD", 400, now_unix_s=1001.0)
        with self.assertRaises(InvalidBudgetOperationError):
            manager.settle("res-1", now_unix_s=1002.0)
        with self.assertRaises(BudgetError):
            manager.settle("res-1", now_unix_s=1002.0)
        self.assertEqual(manager.get_reservation("res-1").status, "reserved")
        self.assertEqual(manager.get_ledger("task-1", "USD").reserved_minor_units, 400)
        with self.assertRaises(BudgetValidationError):
            manager.settle("res-1", 100, fallback=True, now_unix_s=1002.0)
        receipt = manager.settle_fallback("res-1", now_unix_s=1002.0)
        self.assertEqual(receipt.kind, "fallback")
        self.assertEqual(receipt.amount_minor_units, 400)
        self.assertTrue(receipt.fallback)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 400))
        fallback_again = manager.settle_fallback("res-1", now_unix_s=1003.0)
        self.assertEqual(receipt, fallback_again)
        self.assertEqual(manager.get_ledger("task-1", "USD").spent_minor_units, 400)
        with self.assertRaises(BudgetConflictError):
            manager.commit("res-1", 400, now_unix_s=1004.0)
        # Explicit zero actual is allowed when the caller states it.
        manager.reserve("res-zero", "task-1", "USD", 100, now_unix_s=1005.0)
        zero_receipt = manager.settle("res-zero", 0, now_unix_s=1006.0)
        self.assertEqual(zero_receipt.kind, "commit")
        self.assertEqual(zero_receipt.amount_minor_units, 0)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual((ledger.reserved_minor_units, ledger.spent_minor_units), (0, 400))

    def test_charge_idempotent_conflict_and_over_budget(self) -> None:
        manager = _budget(limit=300)
        first = manager.charge("charge-1", "task-1", "USD", 100, now_unix_s=1001.0)
        self.assertEqual(first.kind, "charge")
        self.assertIsNone(first.reservation_id)
        again = manager.charge("charge-1", "task-1", "USD", 100, now_unix_s=1002.0)
        self.assertEqual(first, again)
        self.assertEqual(manager.get_ledger("task-1", "USD").spent_minor_units, 100)
        with self.assertRaises(BudgetConflictError):
            manager.charge("charge-1", "task-1", "USD", 101, now_unix_s=1003.0)
        with self.assertRaises(OverBudgetError):
            manager.charge("charge-2", "task-1", "USD", 250, now_unix_s=1003.0)
        self.assertEqual(manager.get_ledger("task-1", "USD").spent_minor_units, 100)
        manager.reserve("res-1", "task-1", "USD", 100, now_unix_s=1004.0)
        manager.commit("res-1", 100, settlement_key="shared-key", now_unix_s=1005.0)
        with self.assertRaises(BudgetConflictError):
            manager.charge("shared-key", "task-1", "USD", 10, now_unix_s=1006.0)

    def test_per_currency_ledgers_are_independent(self) -> None:
        manager = BudgetLedger()
        manager.open_ledger("ledger-usd", "task-1", "USD", 2, 500, now_unix_s=1000.0)
        manager.open_ledger("ledger-eur", "task-1", "EUR", 2, 300, now_unix_s=1000.0)
        manager.reserve("res-usd", "task-1", "USD", 400, now_unix_s=1001.0)
        manager.reserve("res-eur", "task-1", "EUR", 300, now_unix_s=1001.0)
        self.assertEqual(manager.available("task-1", "USD"), 100)
        self.assertEqual(manager.available("task-1", "EUR"), 0)
        self.assertEqual(len(manager.snapshot()["ledgers"]), 2)
        with self.assertRaises(OverBudgetError):
            manager.reserve("res-eur-2", "task-1", "EUR", 1, now_unix_s=1002.0)

    def test_concurrent_reservations_never_overrun(self) -> None:
        manager = _budget(limit=500)
        barrier = threading.Barrier(10)
        successes: list[ReservationRecord] = []
        overruns: list[int] = []
        lock = threading.Lock()

        def worker(index: int) -> None:
            barrier.wait()
            try:
                record = manager.reserve(
                    f"res-{index}", "task-1", "USD", 100, now_unix_s=1000.0 + index
                )
                with lock:
                    successes.append(record)
            except OverBudgetError:
                with lock:
                    overruns.append(index)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10.0)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(successes), 5)
        self.assertEqual(len(overruns), 5)
        ledger = manager.get_ledger("task-1", "USD")
        self.assertEqual(ledger.reserved_minor_units, 500)
        self.assertEqual(ledger.available_minor_units, 0)

    def test_snapshot_json_events_append_only_and_isolated(self) -> None:
        manager = _budget()
        before = manager.snapshot()
        manager.reserve("res-1", "task-1", "USD", 200, now_unix_s=1001.0)
        manager.release("res-1", now_unix_s=1002.0)
        after = manager.snapshot()
        self.assertEqual(after["events"][: len(before["events"])], before["events"])
        self.assertEqual(after["fingerprint"], _fingerprint_of_snapshot(after))
        json.dumps(after)
        canonical_json(after)
        exported = manager.events
        exported[0]["event_type"] = "tampered"
        self.assertEqual(manager.events[0]["event_type"], "ledger_opened")
        self.assertEqual(len(before["events"]), 1)


class ResourceLeaseTests(unittest.TestCase):
    def test_acquire_renew_release_use_schema_record(self) -> None:
        manager = ResourceLease()
        lease = manager.acquire(
            "gpu:0", "worker-a", "task-1", 30, lease_id="lease-1", now_unix_s=1000.0
        )
        self.assertIsInstance(lease, ResourceLeaseRecord)
        self.assertEqual(lease.resource_id, "gpu:0")
        self.assertEqual(lease.fencing_token, 1)
        self.assertEqual(lease.acquired_at_unix_s, 1000.0)
        self.assertEqual(lease.expires_at_unix_s, 1030.0)
        self.assertEqual(manager.lease_state("lease-1"), "active")
        self.assertEqual(manager.current_lease("gpu:0", now_unix_s=1001.0), lease)
        renewed = manager.renew("lease-1", 1, 60, now_unix_s=1020.0)
        self.assertIsInstance(renewed, ResourceLeaseRecord)
        self.assertEqual(renewed.expires_at_unix_s, 1080.0)
        self.assertEqual(renewed.acquired_at_unix_s, 1000.0)
        self.assertEqual(renewed.fencing_token, 1)
        receipt = manager.release("lease-1", 1, now_unix_s=1025.0)
        self.assertIsInstance(receipt, LeaseReleaseReceipt)
        self.assertEqual(receipt.outcome, "released")
        self.assertEqual(manager.lease_state("lease-1"), "released")
        self.assertIsNone(manager.current_lease("gpu:0", now_unix_s=1026.0))
        self.assertEqual(manager.fencing_token("gpu:0"), 1)

    def test_double_claim_rejected_and_new_claim_gets_new_token(self) -> None:
        manager = ResourceLease()
        first = manager.acquire("gpu:0", "worker-a", "task-1", 30, now_unix_s=1000.0)
        with self.assertRaises(ResourceClaimConflictError):
            manager.acquire("gpu:0", "worker-b", "task-2", 30, now_unix_s=1001.0)
        with self.assertRaises(ResourceClaimConflictError):
            manager.acquire("gpu:0", "worker-a", "task-1", 30, now_unix_s=1001.0)
        manager.release(first.lease_id, 1, now_unix_s=1002.0)
        second = manager.acquire("gpu:0", "worker-b", "task-2", 30, now_unix_s=1003.0)
        self.assertNotEqual(first.lease_id, second.lease_id)
        self.assertEqual(second.fencing_token, 2)
        self.assertEqual(manager.current_lease("gpu:0", now_unix_s=1004.0), second)

    def test_stale_fencing_token_rejected_for_renew_settle_release_cancel(self) -> None:
        manager = ResourceLease()
        first = manager.acquire(
            "gpu:0", "worker-a", "task-1", 30, lease_id="lease-1", now_unix_s=1000.0
        )
        with self.assertRaises(StaleFencingTokenError):
            manager.renew("lease-1", 99, 30, now_unix_s=1001.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.release("lease-1", 99, now_unix_s=1001.0)
        with self.assertRaises(LeaseValidationError):
            manager.release("lease-1", 0, now_unix_s=1001.0)
        manager.release("lease-1", 1, now_unix_s=1002.0)
        second = manager.acquire(
            "gpu:0", "worker-b", "task-2", 30, lease_id="lease-2", now_unix_s=1003.0
        )
        self.assertEqual(second.fencing_token, 2)
        with self.assertRaises(StaleFencingTokenError):
            manager.renew(first.lease_id, 1, 30, now_unix_s=1004.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.release(first.lease_id, 1, now_unix_s=1004.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.cancel(first.lease_id, 1, now_unix_s=1004.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.settle(first.lease_id, 1, now_unix_s=1004.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.validate(first.lease_id, 1, now_unix_s=1004.0)
        with self.assertRaises(StaleFencingTokenError):
            manager.settle("lease-2", 1, now_unix_s=1004.0)
        self.assertEqual(manager.validate("lease-2", 2, now_unix_s=1004.0), second)

    def test_lease_expiry_blocks_old_holder_and_allows_new_acquire(self) -> None:
        manager = ResourceLease()
        first = manager.acquire("res", "holder-1", "task-1", 10, now_unix_s=1000.0)
        self.assertIsNotNone(manager.current_lease("res", now_unix_s=1005.0))
        with self.assertRaises(LeaseExpiredError):
            manager.validate(first.lease_id, 1, now_unix_s=1010.0)
        self.assertEqual(manager.lease_state(first.lease_id), "expired")
        self.assertIsNone(manager.current_lease("res", now_unix_s=1010.0))
        with self.assertRaises(LeaseExpiredError):
            manager.renew(first.lease_id, 1, 10, now_unix_s=1010.0)
        with self.assertRaises(LeaseExpiredError):
            manager.settle(first.lease_id, 1, now_unix_s=1010.0)
        second = manager.acquire("res", "holder-2", "task-2", 10, now_unix_s=1010.0)
        self.assertEqual(second.fencing_token, 2)
        with self.assertRaises(StaleFencingTokenError):
            manager.release(first.lease_id, 1, now_unix_s=1010.0)
        explicit = manager.acquire("res-2", "holder-1", "task-3", 5, lease_id="lease-exp", now_unix_s=2000.0)
        expired = manager.expire_leases(now_unix_s=2005.0)
        self.assertEqual(expired, (second, explicit))
        self.assertEqual(manager.lease_state("lease-exp"), "expired")
        self.assertIsNone(manager.current_lease("res-2", now_unix_s=2005.0))

    def test_idempotent_release_and_cancel(self) -> None:
        manager = ResourceLease()
        manager.acquire("res", "h", "t", 30, lease_id="lease-1", now_unix_s=1000.0)
        first = manager.release("lease-1", 1, now_unix_s=1001.0)
        events_before = manager.events
        second = manager.release("lease-1", 1, now_unix_s=1002.0)
        self.assertEqual(first, second)
        self.assertEqual(manager.events, events_before)
        manager.acquire("res", "h", "t", 30, lease_id="lease-2", now_unix_s=1010.0)
        cancelled = manager.cancel("lease-2", 2, reason="preempted", now_unix_s=1011.0)
        self.assertEqual(cancelled.outcome, "cancelled")
        self.assertEqual(cancelled.reason, "preempted")
        self.assertEqual(manager.lease_state("lease-2"), "cancelled")
        self.assertEqual(manager.cancel("lease-2", 2, now_unix_s=1012.0), cancelled)
        self.assertEqual(manager.release("lease-2", 2, now_unix_s=1013.0), cancelled)
        self.assertIsNone(manager.current_lease("res", now_unix_s=1013.0))

    def test_settle_terminates_lease_with_valid_unexpired_token(self) -> None:
        manager = ResourceLease()
        manager.acquire("res", "h", "t", 30, lease_id="lease-1", now_unix_s=1000.0)
        receipt = manager.settle("lease-1", 1, now_unix_s=1001.0)
        self.assertEqual(receipt.outcome, "settled")
        self.assertEqual(manager.lease_state("lease-1"), "settled")
        self.assertIsNone(manager.current_lease("res", now_unix_s=1002.0))
        self.assertEqual(manager.settle("lease-1", 1, now_unix_s=1002.0), receipt)
        with self.assertRaises(StaleFencingTokenError):
            manager.settle("lease-1", 2, now_unix_s=1003.0)

    def test_acquire_idempotent_same_lease_id_and_expired_retry(self) -> None:
        manager = ResourceLease()
        first = manager.acquire(
            "res", "h", "t", 30, lease_id="lease-1", now_unix_s=1000.0
        )
        events_before = manager.events
        second = manager.acquire(
            "res", "h", "t", 30, lease_id="lease-1", now_unix_s=1001.0
        )
        self.assertEqual(first, second)
        self.assertEqual(manager.events, events_before)
        self.assertEqual(manager.fencing_token("res"), 1)
        with self.assertRaises(LeaseError):
            manager.acquire("res", "other", "t", 30, lease_id="lease-1", now_unix_s=1001.0)
        with self.assertRaises(LeaseExpiredError):
            manager.acquire("res", "h", "t", 30, lease_id="lease-1", now_unix_s=1100.0)

    def test_acquire_validation_and_unknown_lease(self) -> None:
        manager = ResourceLease()
        with self.assertRaises(LeaseValidationError):
            manager.acquire("res", "h", "t", 0, now_unix_s=1000.0)
        with self.assertRaises(LeaseValidationError):
            manager.acquire("", "h", "t", 5, now_unix_s=1000.0)
        with self.assertRaises(LeaseValidationError):
            manager.acquire("res", "h", "t", -1, now_unix_s=1000.0)
        with self.assertRaises(UnknownLeaseError):
            manager.validate("missing", 1, now_unix_s=1000.0)
        with self.assertRaises(UnknownLeaseError):
            manager.release("missing", 1, now_unix_s=1000.0)
        self.assertEqual(manager.fencing_token("res"), 0)
        self.assertIsNone(manager.current_lease("res", now_unix_s=1000.0))

    def test_concurrent_acquire_exactly_one_winner(self) -> None:
        manager = ResourceLease()
        barrier = threading.Barrier(8)
        winners: list[ResourceLeaseRecord] = []
        conflicts: list[int] = []
        lock = threading.Lock()

        def worker(index: int) -> None:
            barrier.wait()
            try:
                lease = manager.acquire(
                    "gpu:0", f"holder-{index}", f"task-{index}", 30, now_unix_s=1000.0
                )
                with lock:
                    winners.append(lease)
            except ResourceClaimConflictError:
                with lock:
                    conflicts.append(index)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10.0)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(winners), 1)
        self.assertEqual(len(conflicts), 7)
        self.assertEqual(manager.fencing_token("gpu:0"), 1)

    def test_snapshot_json_events_append_only_and_isolated(self) -> None:
        manager = ResourceLease()
        before = manager.snapshot()
        lease = manager.acquire("res", "h", "t", 30, now_unix_s=1000.0)
        manager.renew(lease.lease_id, 1, 30, now_unix_s=1001.0)
        manager.release(lease.lease_id, 1, now_unix_s=1002.0)
        after = manager.snapshot()
        self.assertEqual(after["events"][: len(before["events"])], before["events"])
        self.assertEqual(after["fingerprint"], _fingerprint_of_snapshot(after))
        json.dumps(after)
        canonical_json(after)
        exported = manager.events
        exported[0]["event_type"] = "tampered"
        self.assertEqual(manager.events[0]["event_type"], "lease_acquired")
        self.assertEqual(manager.snapshot()["fingerprint"], after["fingerprint"])


class ApprovalGateTests(unittest.TestCase):
    def test_missing_pending_and_binding(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        digest = compute_fingerprint(payload)
        with self.assertRaises(ApprovalRequiredError):
            gate.authorize("task-1", payload, POLICY, now_unix_s=1000.0)
        request = _request_approval(gate)
        self.assertIsInstance(request, ApprovalRequest)
        self.assertEqual(request.state, "pending")
        self.assertEqual(request.task_digest, digest)
        self.assertEqual(request.task_digest, canonical_task_digest(payload))
        self.assertEqual(
            request.action_fingerprint,
            approval_binding_fingerprint("task-1", digest, POLICY),
        )
        self.assertEqual(
            request.action_fingerprint,
            ApprovalGate.binding_fingerprint("task-1", digest, POLICY),
        )
        self.assertEqual(len(request.events), 1)
        first_event = request.events[0]
        self.assertIsInstance(first_event, ApprovalEventRecord)
        self.assertEqual((first_event.seq, first_event.state), (0, "pending"))
        self.assertIsNone(first_event.previous_event_fingerprint)
        self.assertEqual(first_event.action_fingerprint, request.action_fingerprint)
        self.assertFalse(first_event.authorizes(request.action_fingerprint))
        with self.assertRaises(ApprovalPendingError):
            gate.authorize("task-1", payload, POLICY, now_unix_s=1001.0)
        with self.assertRaises(ApprovalPendingError):
            gate.require_approved(
                "task-1", payload, POLICY, approval_id=request.approval_id, now_unix_s=1001.0
            )
        snapshot = gate.snapshot()
        json.dumps(snapshot)
        canonical_json(snapshot)
        self.assertEqual(snapshot["fingerprint"], _fingerprint_of_snapshot(snapshot))

    def test_approve_authorizes_and_single_shot_decisions(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate)
        approved = gate.approve(
            request.approval_id, "approver", reason="looks good", now_unix_s=1010.0
        )
        self.assertEqual(approved.state, "approved")
        self.assertEqual(approved.decided_by, "approver")
        self.assertEqual(approved.decision_reason, "looks good")
        latest = approved.latest_event
        self.assertIsNotNone(latest)
        self.assertEqual((latest.seq, latest.state), (1, "approved"))
        self.assertEqual(latest.previous_event_fingerprint, request.events[0].fingerprint)
        latest.follows(request.events[0])
        authorized = gate.authorize("task-1", payload, POLICY, now_unix_s=1020.0)
        self.assertEqual(authorized.approval_id, request.approval_id)
        self.assertEqual(
            gate.require_approved(
                "task-1", payload, POLICY, approval_id=request.approval_id, now_unix_s=1020.0
            ),
            approved,
        )
        audit_before = gate.audit_events
        with self.assertRaises(ApprovalConflictError):
            gate.approve(request.approval_id, "approver", now_unix_s=1021.0)
        with self.assertRaises(ApprovalConflictError):
            gate.approve(request.approval_id, "approver-2", now_unix_s=1021.0)
        with self.assertRaises(ApprovalConflictError):
            gate.reject(request.approval_id, "approver-2", now_unix_s=1021.0)
        self.assertEqual(gate.audit_events, audit_before)

    def test_reject_is_terminal(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate)
        rejected = gate.reject(request.approval_id, "approver", reason="no", now_unix_s=1010.0)
        self.assertEqual(rejected.state, "denied")
        self.assertTrue(rejected.rejected)
        self.assertEqual(rejected.latest_event.state, "denied")
        with self.assertRaises(ApprovalRejectedError):
            gate.authorize("task-1", payload, POLICY, now_unix_s=1020.0)
        with self.assertRaises(ApprovalRejectedError):
            gate.authorize(
                "task-1", payload, POLICY, approval_id=request.approval_id, now_unix_s=1020.0
            )
        with self.assertRaises(ApprovalConflictError):
            gate.approve(request.approval_id, "approver", now_unix_s=1020.0)
        with self.assertRaises(ApprovalConflictError):
            gate.reject(request.approval_id, "approver", now_unix_s=1020.0)
        with self.assertRaises(ApprovalConflictError):
            gate.expire(request.approval_id, now_unix_s=1020.0)
        with self.assertRaises(ApprovalConflictError):
            _request_approval(gate, now_unix_s=1020.0)

    def test_expiry_lazy_and_explicit(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate, expires_at_unix_s=1500.0)
        expired = gate.get_request(request.approval_id, now_unix_s=1500.0)
        self.assertEqual(expired.state, "expired")
        self.assertEqual(expired.decided_by, "system:expiry")
        self.assertEqual(expired.latest_event.state, "expired")
        with self.assertRaises(ApprovalExpiredError):
            gate.authorize("task-1", payload, POLICY, now_unix_s=1500.0)
        with self.assertRaises(ApprovalExpiredError):
            gate.authorize(
                "task-1", payload, POLICY, approval_id=request.approval_id, now_unix_s=1500.0
            )
        with self.assertRaises(ApprovalExpiredError):
            gate.approve(request.approval_id, "approver", now_unix_s=1501.0)
        audit_before = gate.audit_events
        again = gate.expire(request.approval_id, now_unix_s=1502.0)
        self.assertEqual(again.state, "expired")
        self.assertEqual(gate.audit_events, audit_before)
        payload_two = {"task_id": "task-2", "command": "deploy"}
        second = _request_approval(
            gate, task_id="task-2", task=payload_two, expires_at_unix_s=1600.0
        )
        gate.approve(second.approval_id, "approver", now_unix_s=1100.0)
        with self.assertRaises(ApprovalExpiredError):
            gate.authorize("task-2", payload_two, POLICY, now_unix_s=1600.0)
        payload_three = {"x": 1}
        third = _request_approval(
            gate, task_id="task-3", task=payload_three, expires_at_unix_s=5000.0
        )
        gate.expire(third.approval_id, actor_id="ops", reason="cancelled", now_unix_s=1200.0)
        with self.assertRaises(ApprovalExpiredError):
            gate.authorize("task-3", payload_three, POLICY, now_unix_s=1201.0)

    def test_duplicate_request_replay_and_conflict_rejected(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate)
        same = _request_approval(gate, now_unix_s=1001.0)
        self.assertEqual(same.approval_id, request.approval_id)
        self.assertEqual(len(gate.snapshot()["requests"]), 1)
        with self.assertRaises(ApprovalConflictError):
            _request_approval(gate, requested_by="someone-else", now_unix_s=1001.0)
        with self.assertRaises(ApprovalConflictError):
            _request_approval(gate, expires_at_unix_s=2500.0, now_unix_s=1001.0)
        with self.assertRaises(ApprovalConflictError):
            _request_approval(gate, approval_id="other-id", now_unix_s=1001.0)
        gate.approve(request.approval_id, "approver", now_unix_s=1010.0)
        with self.assertRaises(ApprovalConflictError):
            _request_approval(gate, now_unix_s=1011.0)
        self.assertEqual(len(gate.snapshot()["requests"]), 1)

    def test_digest_and_policy_binding_mismatch(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate)
        other_digest = compute_fingerprint(
            {"task_id": "task-1", "command": "deploy", "params": {"env": "staging"}}
        )
        with self.assertRaises(ApprovalDigestMismatchError):
            gate.approve(
                request.approval_id, "approver", task_digest=other_digest, now_unix_s=1010.0
            )
        with self.assertRaises(ApprovalDigestMismatchError):
            gate.reject(
                request.approval_id, "approver", task_digest=other_digest, now_unix_s=1010.0
            )
        with self.assertRaises(ApprovalPolicyMismatchError):
            gate.approve(
                request.approval_id, "approver", policy_version="policy.v2", now_unix_s=1010.0
            )
        self.assertEqual(
            gate.get_request(request.approval_id, now_unix_s=1010.5).state, "pending"
        )
        with self.assertRaises(ApprovalDigestMismatchError):
            _request_approval(gate, task_digest=other_digest, now_unix_s=1001.0)
        gate.approve(request.approval_id, "approver", now_unix_s=1010.0)
        with self.assertRaises(ApprovalDigestMismatchError):
            gate.authorize(
                "task-1",
                payload,
                POLICY,
                approval_id=request.approval_id,
                task_digest=other_digest,
                now_unix_s=1020.0,
            )
        with self.assertRaises(ApprovalPolicyMismatchError):
            gate.authorize(
                "task-1",
                payload,
                "policy.v2",
                approval_id=request.approval_id,
                now_unix_s=1020.0,
            )
        changed = {
            "task_id": "task-1",
            "command": "deploy",
            "params": {"env": "prod", "replicas": 4},
        }
        with self.assertRaises(ApprovalRequiredError):
            gate.authorize("task-1", changed, POLICY, now_unix_s=1020.0)
        with self.assertRaises(ApprovalDigestMismatchError):
            gate.authorize(
                "task-1",
                changed,
                POLICY,
                approval_id=request.approval_id,
                now_unix_s=1020.0,
            )
        self.assertEqual(
            gate.authorize("task-1", payload, POLICY, now_unix_s=1020.0).state, "approved"
        )

    def test_self_approval_rejected(self) -> None:
        gate = ApprovalGate()
        request = _request_approval(gate)
        with self.assertRaises(ApprovalSelfApprovalError):
            gate.approve(request.approval_id, "requester", now_unix_s=1010.0)
        self.assertEqual(
            gate.get_request(request.approval_id, now_unix_s=1010.5).state, "pending"
        )
        approved = gate.approve(request.approval_id, "approver", now_unix_s=1011.0)
        self.assertEqual(approved.state, "approved")

    def test_revoke_and_pending_wait_state(self) -> None:
        gate = ApprovalGate()
        payload = TASK_PAYLOAD
        request = _request_approval(gate)
        still_pending = gate.wait_for_decision(
            request.approval_id, 0.05, now_unix_s=1001.0
        )
        self.assertEqual(still_pending.state, "pending")
        gate.approve(request.approval_id, "approver", now_unix_s=1010.0)
        decided = gate.wait_for_decision(
            request.approval_id, 0.05, now_unix_s=1011.0
        )
        self.assertEqual(decided.state, "approved")
        revoked = gate.revoke(
            request.approval_id, "ops", reason="policy rollback", now_unix_s=1012.0
        )
        self.assertEqual(revoked.state, "revoked")
        self.assertEqual(revoked.latest_event.state, "revoked")
        revoked.latest_event.follows(revoked.events[-2])
        with self.assertRaises(ApprovalRejectedError):
            gate.authorize("task-1", payload, POLICY, now_unix_s=1020.0)
        self.assertEqual(
            gate.revoke(request.approval_id, "ops", now_unix_s=1013.0), revoked
        )

    def test_event_chain_and_snapshot_append_only(self) -> None:
        gate = ApprovalGate()
        before = gate.snapshot()
        request = _request_approval(gate)
        gate.approve(request.approval_id, "approver", now_unix_s=1010.0)
        after = gate.snapshot()
        self.assertEqual(after["events"][: len(before["events"])], before["events"])
        self.assertEqual(len(after["events"]), 2)
        events = gate.audit_events
        self.assertEqual([event.seq for event in events], [0, 1])
        events[1].follows(events[0])
        self.assertEqual(
            events[1].previous_event_fingerprint, events[0].fingerprint
        )
        self.assertEqual(
            [event.to_dict() for event in events], after["events"]
        )
        self.assertEqual(after["fingerprint"], _fingerprint_of_snapshot(after))
        json.dumps(after)
        canonical_json(after)
        exported = gate.events
        exported[0]["state"] = "tampered"
        self.assertEqual(gate.events[0]["state"], "pending")


class IdempotencyStoreTests(unittest.TestCase):
    def test_register_dispatch_cas_and_duplicate_dispatch_denied(self) -> None:
        store = IdempotencyStore()
        payload = {"task": "deploy", "args": [1, 2]}
        record = store.register("task-1", "key-1", payload, now_unix_s=100.0)
        self.assertIsInstance(record, DispatchRecord)
        self.assertEqual(record.state, "pending")
        self.assertEqual(record.request_fingerprint, compute_fingerprint(payload))
        self.assertIsNone(record.dispatched_at_unix_s)
        self.assertEqual(store.lookup("key-1"), record)
        self.assertFalse(store.is_dispatched("key-1"))
        again = store.register_dispatch("task-1", "key-1", payload, now_unix_s=101.0)
        self.assertEqual(again, record)
        dispatched = store.dispatch("task-1", "key-1", now_unix_s=110.0)
        self.assertEqual(dispatched.state, "dispatched")
        self.assertEqual(dispatched.dispatched_at_unix_s, 110.0)
        self.assertEqual(dispatched.updated_at_unix_s, 110.0)
        self.assertTrue(store.is_dispatched("key-1"))
        self.assertTrue(store.is_dispatched("key-1", task_id="task-1"))
        self.assertFalse(store.is_dispatched("key-1", task_id="task-2"))
        self.assertEqual(store.get_record("task-1", "key-1"), dispatched)
        events_before = store.events
        with self.assertRaises(DuplicateDispatchError):
            store.dispatch("task-1", "key-1", now_unix_s=111.0)
        with self.assertRaises(DuplicateDispatchError):
            store.mark_dispatched("task-1", "key-1", now_unix_s=111.0)
        with self.assertRaises(DuplicateDispatchError):
            store.dispatch_new("task-1", "key-1", payload, now_unix_s=111.0)
        self.assertEqual(store.events, events_before)
        self.assertEqual(store.snapshot()["records"][0]["dispatched_at_unix_s"], 110.0)
        self.assertEqual(len(store.snapshot()["records"]), 1)

    def test_one_meaning_per_key_conflict(self) -> None:
        store = IdempotencyStore()
        record = store.register("task-1", "key-1", {"a": 1}, now_unix_s=100.0)
        with self.assertRaises(IdempotencyConflictError):
            store.register("task-1", "key-1", {"a": 2}, now_unix_s=101.0)
        with self.assertRaises(IdempotencyConflictError):
            store.register("task-2", "key-1", {"a": 1}, now_unix_s=101.0)
        self.assertEqual(
            store.register("task-1", "key-1", {"a": 1}, now_unix_s=102.0), record
        )
        self.assertEqual(store.lookup("key-1"), record)

    def test_retry_attempt_must_mint_new_task_id_and_key(self) -> None:
        store = IdempotencyStore()
        store.dispatch_new("task-1", "key-1", {"a": 1}, now_unix_s=100.0)
        with self.assertRaises(IdempotencyConflictError):
            store.register("task-1", "key-2", {"a": 1}, now_unix_s=110.0)
        with self.assertRaises(IdempotencyConflictError):
            store.register("task-2", "key-1", {"a": 1}, now_unix_s=110.0)
        retry = store.dispatch_new("task-2", "key-2", {"a": 1}, now_unix_s=120.0)
        self.assertEqual((retry.task_id, retry.idempotency_key), ("task-2", "key-2"))
        self.assertEqual(retry.state, "dispatched")
        with self.assertRaises(DuplicateDispatchError):
            store.dispatch_new("task-2", "key-2", {"a": 1}, now_unix_s=130.0)
        with self.assertRaises(DuplicateDispatchError):
            store.dispatch("task-1", "key-1", now_unix_s=130.0)
        self.assertEqual(len(store.snapshot()["records"]), 2)

    def test_unknown_and_mismatched_keys_rejected(self) -> None:
        store = IdempotencyStore()
        with self.assertRaises(UnknownDispatchError):
            store.dispatch("task-1", "missing", now_unix_s=100.0)
        with self.assertRaises(UnknownDispatchError):
            store.get_record("task-1", "missing")
        self.assertIsNone(store.lookup("missing"))
        store.register("task-1", "key-1", {"a": 1}, now_unix_s=100.0)
        with self.assertRaises(IdempotencyConflictError):
            store.dispatch("task-2", "key-1", now_unix_s=101.0)
        with self.assertRaises(IdempotencyConflictError):
            store.get_record("task-2", "key-1")
        with self.assertRaises(IdempotencyError):
            store.register("", "key-2", {}, now_unix_s=102.0)
        with self.assertRaises(IdempotencyError):
            store.register("task-2", "", {}, now_unix_s=102.0)
        self.assertEqual(store.lookup("key-1").state, "pending")

    def test_concurrent_dispatch_exactly_one_side_effect(self) -> None:
        store = IdempotencyStore()
        store.register("task-1", "key-1", {"a": 1}, now_unix_s=100.0)
        barrier = threading.Barrier(8)
        dispatched: list[DispatchRecord] = []
        duplicates: list[int] = []
        lock = threading.Lock()

        def worker(index: int) -> None:
            barrier.wait()
            try:
                record = store.dispatch("task-1", "key-1", now_unix_s=110.0 + index)
                with lock:
                    dispatched.append(record)
            except DuplicateDispatchError:
                with lock:
                    duplicates.append(index)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10.0)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(dispatched), 1)
        self.assertEqual(len(duplicates), 7)
        self.assertEqual(store.lookup("key-1").state, "dispatched")
        self.assertEqual(
            store.lookup("key-1").dispatched_at_unix_s,
            dispatched[0].dispatched_at_unix_s,
        )

    def test_snapshot_json_events_append_only_and_isolated(self) -> None:
        store = IdempotencyStore()
        before = store.snapshot()
        store.register("task-1", "key-1", {"a": 1}, now_unix_s=100.0)
        store.dispatch("task-1", "key-1", now_unix_s=110.0)
        after = store.snapshot()
        self.assertEqual(after["events"][: len(before["events"])], before["events"])
        self.assertEqual(
            [event["event_type"] for event in after["events"]],
            ["dispatch_registered", "dispatch_committed"],
        )
        self.assertEqual(after["fingerprint"], _fingerprint_of_snapshot(after))
        json.dumps(after)
        canonical_json(after)
        exported = store.events
        exported[0]["event_type"] = "tampered"
        self.assertEqual(store.events[0]["event_type"], "dispatch_registered")
        self.assertEqual(store.snapshot(), after)


if __name__ == "__main__":
    unittest.main()