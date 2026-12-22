import sys
sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

BANK_TASKS = {}


def add(bank, task_id, title, prompt, module, stub, ref, visible, hidden):
    BANK_TASKS.setdefault(bank, []).append({
        'task_id': task_id, 'title': title, 'prompt': prompt, 'module': module,
        'stub': stub, 'ref': ref, 'visible': visible, 'hidden': hidden,
    })


# --------------------------- BANK B ---------------------------
# feature-02 inventory: FEFO stock allocation
add('B', 'feature-02', 'FEFO Stock Lot Allocation',
r'''Implement `allocate_fefo(lots, quantity)` in `app/stock_alloc.py` for an inventory ledger.

Contract:
- `lots` is a sequence of dicts `{"lot_id": str, "expires": "YYYY-MM-DD", "qty": int}`.
  * `lot_id` must be a non-empty string and unique across `lots` (duplicate raises `ValueError`).
  * `expires` must be a valid ISO calendar date (`date.fromisoformat`), else `ValueError`.
  * `qty` must be a non-negative int (bool is not accepted), else `ValueError`.
- `quantity` must be a positive int (bool is not accepted), else `ValueError`.
- Sort lots by `(expires, lot_id)` ascending. Ignore lots with `qty == 0`.
- Consume from sorted lots until `quantity` is filled. Return a list of
  `{"lot_id": str, "qty": int}` entries in allocation order, containing only positive takes.
- If total available stock is less than `quantity`, raise `ValueError` (never return a partial result).
- Do not mutate the input lots or their dicts.''',
'stock_alloc',
r'''def allocate_fefo(lots, quantity):
    """Allocate stock from lots earliest-expiry-first."""
    raise NotImplementedError("allocate_fefo is not implemented")
''',
r'''from datetime import date


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def allocate_fefo(lots, quantity):
    if not _is_int(quantity) or quantity <= 0:
        raise ValueError("quantity must be a positive int")
    if not isinstance(lots, (list, tuple)):
        raise ValueError("lots must be a sequence")
    seen = set()
    cleaned = []
    for lot in lots:
        if not isinstance(lot, dict):
            raise ValueError("each lot must be a dict")
        lot_id = lot.get("lot_id")
        if not isinstance(lot_id, str) or not lot_id:
            raise ValueError("lot_id must be a non-empty string")
        if lot_id in seen:
            raise ValueError("duplicate lot_id: " + lot_id)
        seen.add(lot_id)
        qty = lot.get("qty")
        if not _is_int(qty) or qty < 0:
            raise ValueError("qty must be a non-negative int")
        expires = lot.get("expires")
        if not isinstance(expires, str):
            raise ValueError("expires must be an ISO date string")
        try:
            expires_date = date.fromisoformat(expires)
        except ValueError:
            raise ValueError("invalid expires date: " + expires)
        cleaned.append((expires_date, lot_id, qty))
    cleaned.sort(key=lambda row: (row[0], row[1]))
    remaining = quantity
    result = []
    for _, lot_id, qty in cleaned:
        if remaining == 0:
            break
        if qty == 0:
            continue
        take = min(qty, remaining)
        result.append({"lot_id": lot_id, "qty": take})
        remaining -= take
    if remaining > 0:
        raise ValueError("insufficient stock")
    return result
''',
r'''import unittest
from app.stock_alloc import allocate_fefo


class TestAllocateFefo(unittest.TestCase):
    def test_allocates_earliest_expiry_first(self):
        lots = [
            {"lot_id": "L2", "expires": "2026-03-01", "qty": 5},
            {"lot_id": "L1", "expires": "2026-01-15", "qty": 3},
        ]
        self.assertEqual(
            allocate_fefo(lots, 6),
            [{"lot_id": "L1", "qty": 3}, {"lot_id": "L2", "qty": 3}],
        )

    def test_skips_empty_lots_and_takes_partial(self):
        lots = [
            {"lot_id": "A", "expires": "2026-01-01", "qty": 0},
            {"lot_id": "B", "expires": "2026-01-02", "qty": 10},
        ]
        self.assertEqual(allocate_fefo(lots, 4), [{"lot_id": "B", "qty": 4}])

    def test_raises_when_insufficient(self):
        lots = [{"lot_id": "A", "expires": "2026-01-01", "qty": 2}]
        with self.assertRaises(ValueError):
            allocate_fefo(lots, 3)

    def test_rejects_non_positive_quantity(self):
        with self.assertRaises(ValueError):
            allocate_fefo([], 0)
''',
r'''from app.stock_alloc import allocate_fefo


class TestAllocateFefoHidden(unittest.TestCase):
    def test_ties_broken_by_lot_id(self):
        lots = [
            {"lot_id": "Z", "expires": "2026-05-01", "qty": 2},
            {"lot_id": "A", "expires": "2026-05-01", "qty": 2},
            {"lot_id": "M", "expires": "2026-05-01", "qty": 2},
        ]
        self.assertEqual(
            allocate_fefo(lots, 5),
            [{"lot_id": "A", "qty": 2}, {"lot_id": "M", "qty": 2}, {"lot_id": "Z", "qty": 1}],
        )

    def test_does_not_mutate_input(self):
        lots = [{"lot_id": "A", "expires": "2026-01-01", "qty": 5}]
        snapshot = [dict(x) for x in lots]
        allocate_fefo(lots, 3)
        self.assertEqual(lots, snapshot)

    def test_validation_edges(self):
        bad_cases = [
            ([{"lot_id": "A", "expires": "2026-01-01", "qty": 1},
              {"lot_id": "A", "expires": "2026-02-01", "qty": 1}], 1),
            ([{"lot_id": "A", "expires": "2026-02-30", "qty": 1}], 1),
            ([{"lot_id": "A", "expires": "2026-01-01", "qty": -1}], 1),
            ([{"lot_id": "A", "expires": "2026-01-01", "qty": True}], 1),
            ([], True),
            ([], 1.5),
        ]
        for lots, qty in bad_cases:
            with self.assertRaises(ValueError):
                allocate_fefo(lots, qty)

    def test_exact_fill_and_empty_stock(self):
        self.assertEqual(
            allocate_fefo([{"lot_id": "A", "expires": "2026-01-01", "qty": 2}], 2),
            [{"lot_id": "A", "qty": 2}],
        )
        with self.assertRaises(ValueError):
            allocate_fefo([], 1)
''')

# feature-03 clinic: priority triage queue
add('B', 'feature-03', 'Clinic Triage Priority Queue',
r'''Implement `TriageQueue` in `app/triage_queue.py` for a clinic intake desk.

Contract:
- `TriageQueue()` starts empty.
- `add(patient_id, acuity, arrived_at)`:
  * `patient_id` is a non-empty string, `acuity` is an int in 1..5 (1 is most urgent),
    `arrived_at` is a non-negative int (minutes since opening). Bool is not accepted for ints.
  * Invalid arguments or a `patient_id` already currently queued raise `ValueError`.
- `peek()` returns the next patient dict (copy) without removing it, or `None` if empty.
- `pop_next()` removes and returns the next patient dict; on an empty queue raise `IndexError`.
- `pending()` returns a list of all queued patient dicts in service order without modifying the queue.
- `len(queue)` returns the number of queued patients.
- Patient dicts have keys `patient_id`, `acuity`, `arrived_at`.
- Service order: lowest `acuity` number first, then earliest `arrived_at`, then lexicographically
  smallest `patient_id`.
- A patient removed by `pop_next()` may be added again later.''',
'triage_queue',
r'''class TriageQueue:
    def __init__(self):
        pass

    def add(self, patient_id, acuity, arrived_at):
        raise NotImplementedError("add is not implemented")

    def peek(self):
        raise NotImplementedError("peek is not implemented")

    def pop_next(self):
        raise NotImplementedError("pop_next is not implemented")

    def pending(self):
        raise NotImplementedError("pending is not implemented")

    def __len__(self):
        raise NotImplementedError("__len__ is not implemented")
''',
r'''class TriageQueue:
    def __init__(self):
        self._items = {}

    @staticmethod
    def _validate(patient_id, acuity, arrived_at):
        if not isinstance(patient_id, str) or not patient_id:
            raise ValueError("patient_id must be a non-empty string")
        if not isinstance(acuity, int) or isinstance(acuity, bool) or not 1 <= acuity <= 5:
            raise ValueError("acuity must be an int in 1..5")
        if not isinstance(arrived_at, int) or isinstance(arrived_at, bool) or arrived_at < 0:
            raise ValueError("arrived_at must be a non-negative int")

    def add(self, patient_id, acuity, arrived_at):
        self._validate(patient_id, acuity, arrived_at)
        if patient_id in self._items:
            raise ValueError("patient already queued: " + patient_id)
        self._items[patient_id] = {
            "patient_id": patient_id,
            "acuity": acuity,
            "arrived_at": arrived_at,
        }

    def _ordered(self):
        return sorted(
            (dict(item) for item in self._items.values()),
            key=lambda row: (row["acuity"], row["arrived_at"], row["patient_id"]),
        )

    def peek(self):
        ordered = self._ordered()
        return ordered[0] if ordered else None

    def pop_next(self):
        ordered = self._ordered()
        if not ordered:
            raise IndexError("queue is empty")
        item = ordered[0]
        del self._items[item["patient_id"]]
        return item

    def pending(self):
        return self._ordered()

    def __len__(self):
        return len(self._items)
''',
r'''import unittest
from app.triage_queue import TriageQueue


class TestTriageQueue(unittest.TestCase):
    def test_orders_by_acuity_then_arrival(self):
        q = TriageQueue()
        q.add("p1", 3, 5)
        q.add("p2", 1, 20)
        q.add("p3", 1, 10)
        self.assertEqual(q.peek()["patient_id"], "p3")
        self.assertEqual(q.pop_next()["patient_id"], "p3")
        self.assertEqual(q.pop_next()["patient_id"], "p2")
        self.assertEqual(q.pop_next()["patient_id"], "p1")
        self.assertEqual(len(q), 0)

    def test_pending_does_not_remove(self):
        q = TriageQueue()
        q.add("a", 2, 4)
        q.add("b", 2, 1)
        self.assertEqual([x["patient_id"] for x in q.pending()], ["b", "a"])
        self.assertEqual(len(q), 2)

    def test_duplicate_and_empty_errors(self):
        q = TriageQueue()
        q.add("a", 2, 1)
        with self.assertRaises(ValueError):
            q.add("a", 1, 0)
        with self.assertRaises(ValueError):
            q.add("", 1, 0)
        empty = TriageQueue()
        self.assertIsNone(empty.peek())
        with self.assertRaises(IndexError):
            empty.pop_next()
''',
r'''from app.triage_queue import TriageQueue


class TestTriageQueueHidden(unittest.TestCase):
    def test_full_tie_break_and_readd_after_pop(self):
        q = TriageQueue()
        q.add("zed", 2, 10)
        q.add("amy", 2, 10)
        q.add("bob", 2, 10)
        q.add("urgent", 1, 99)
        self.assertEqual([x["patient_id"] for x in q.pending()], ["urgent", "amy", "bob", "zed"])
        first = q.pop_next()
        self.assertEqual(first, {"patient_id": "urgent", "acuity": 1, "arrived_at": 99})
        q.add("urgent", 5, 0)
        self.assertEqual([x["patient_id"] for x in q.pending()], ["amy", "bob", "zed", "urgent"])

    def test_returned_dict_is_copy(self):
        q = TriageQueue()
        q.add("a", 1, 0)
        item = q.peek()
        item["acuity"] = 5
        self.assertEqual(q.peek()["acuity"], 1)
        q.pop_next()
        q.add("a", 3, 2)
        self.assertEqual(q.peek()["acuity"], 3)

    def test_validation_ranges_and_bools(self):
        q = TriageQueue()
        for args in [("a", 0, 0), ("a", 6, 0), ("a", True, 0), ("a", 1, -1),
                     ("a", 1, False), (123, 1, 0)]:
            with self.assertRaises(ValueError):
                q.add(*args)
        self.assertEqual(len(q), 0)

    def test_peek_and_pop_on_empty(self):
        q = TriageQueue()
        self.assertIsNone(q.peek())
        self.assertEqual(q.pending(), [])
        with self.assertRaises(IndexError):
            q.pop_next()
''')

# feature-04 library: loan renewal rules
add('B', 'feature-04', 'Library Loan Renewal Rules',
r'''Implement `renew_loans(loans, as_of, max_renewals=2, loan_days=14)` in `app/circulation.py`.

Contract:
- `loans` is a sequence of dicts `{"loan_id": str, "due": "YYYY-MM-DD", "renewals": int, "holds": int}`.
- `as_of` is an ISO date string `"YYYY-MM-DD"`. `max_renewals` must be a non-negative int,
  `loan_days` must be a positive int (bool is not accepted), else `ValueError`.
- Validate every loan before returning: non-empty unique `loan_id`, valid ISO `due`, non-negative
  int `renewals` and `holds` (bool rejected); any invalid input raises `ValueError`.
- Do not mutate `loans` or its dicts.
- Return a dict mapping each `loan_id` to a result dict. Evaluate in this precedence order:
  1. `due < as_of` (overdue; due today is not overdue): `{"status": "blocked_overdue"}`
  2. `holds > 0`: `{"status": "blocked_hold"}`
  3. `renewals >= max_renewals`: `{"status": "blocked_limit"}`
  4. otherwise: `{"status": "renewed", "new_due": ISO date string due + loan_days,
     "new_renewals": renewals + 1}`''',
'circulation',
r'''def renew_loans(loans, as_of, max_renewals=2, loan_days=14):
    """Return renewal decisions for library loans."""
    raise NotImplementedError("renew_loans is not implemented")
''',
r'''from datetime import date, timedelta


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(field + " must be an ISO date string")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid " + field + ": " + value)


def renew_loans(loans, as_of, max_renewals=2, loan_days=14):
    today = _parse_date(as_of, "as_of")
    if not _is_int(max_renewals) or max_renewals < 0:
        raise ValueError("max_renewals must be a non-negative int")
    if not _is_int(loan_days) or loan_days <= 0:
        raise ValueError("loan_days must be a positive int")
    if not isinstance(loans, (list, tuple)):
        raise ValueError("loans must be a sequence")
    seen = set()
    cleaned = []
    for loan in loans:
        if not isinstance(loan, dict):
            raise ValueError("each loan must be a dict")
        loan_id = loan.get("loan_id")
        if not isinstance(loan_id, str) or not loan_id:
            raise ValueError("loan_id must be a non-empty string")
        if loan_id in seen:
            raise ValueError("duplicate loan_id: " + loan_id)
        seen.add(loan_id)
        due = _parse_date(loan.get("due"), "due")
        renewals = loan.get("renewals")
        holds = loan.get("holds")
        if not _is_int(renewals) or renewals < 0:
            raise ValueError("renewals must be a non-negative int")
        if not _is_int(holds) or holds < 0:
            raise ValueError("holds must be a non-negative int")
        cleaned.append((loan_id, due, renewals, holds))
    results = {}
    for loan_id, due, renewals, holds in cleaned:
        if due < today:
            results[loan_id] = {"status": "blocked_overdue"}
        elif holds > 0:
            results[loan_id] = {"status": "blocked_hold"}
        elif renewals >= max_renewals:
            results[loan_id] = {"status": "blocked_limit"}
        else:
            results[loan_id] = {
                "status": "renewed",
                "new_due": (due + timedelta(days=loan_days)).isoformat(),
                "new_renewals": renewals + 1,
            }
    return results
''',
r'''import unittest
from app.circulation import renew_loans


class TestRenewLoans(unittest.TestCase):
    def test_basic_statuses(self):
        loans = [
            {"loan_id": "a", "due": "2026-02-10", "renewals": 0, "holds": 0},
            {"loan_id": "b", "due": "2026-02-01", "renewals": 0, "holds": 0},
            {"loan_id": "c", "due": "2026-02-10", "renewals": 0, "holds": 1},
            {"loan_id": "d", "due": "2026-02-10", "renewals": 2, "holds": 0},
        ]
        out = renew_loans(loans, "2026-02-05")
        self.assertEqual(out["a"], {"status": "renewed", "new_due": "2026-02-24", "new_renewals": 1})
        self.assertEqual(out["b"], {"status": "blocked_overdue"})
        self.assertEqual(out["c"], {"status": "blocked_hold"})
        self.assertEqual(out["d"], {"status": "blocked_limit"})

    def test_custom_parameters(self):
        loans = [{"loan_id": "a", "due": "2026-03-01", "renewals": 0, "holds": 0}]
        out = renew_loans(loans, "2026-03-01", max_renewals=1, loan_days=7)
        self.assertEqual(out["a"], {"status": "renewed", "new_due": "2026-03-08", "new_renewals": 1})

    def test_duplicate_ids_rejected(self):
        loans = [
            {"loan_id": "a", "due": "2026-03-01", "renewals": 0, "holds": 0},
            {"loan_id": "a", "due": "2026-03-02", "renewals": 0, "holds": 0},
        ]
        with self.assertRaises(ValueError):
            renew_loans(loans, "2026-02-01")
''',
r'''from app.circulation import renew_loans


class TestRenewLoansHidden(unittest.TestCase):
    def test_due_today_is_not_overdue_and_precedence(self):
        loans = [
            {"loan_id": "today", "due": "2026-04-10", "renewals": 0, "holds": 0},
            {"loan_id": "prec", "due": "2026-04-01", "renewals": 9, "holds": 9},
        ]
        out = renew_loans(loans, "2026-04-10")
        self.assertEqual(out["today"]["status"], "renewed")
        self.assertEqual(out["prec"], {"status": "blocked_overdue"})

    def test_hold_beats_limit(self):
        loans = [{"loan_id": "x", "due": "2026-05-01", "renewals": 5, "holds": 1}]
        self.assertEqual(renew_loans(loans, "2026-04-01")["x"], {"status": "blocked_hold"})

    def test_non_mutation_and_leap_year(self):
        loans = [{"loan_id": "x", "due": "2028-02-20", "renewals": 0, "holds": 0}]
        snapshot = [dict(x) for x in loans]
        out = renew_loans(loans, "2028-02-01", loan_days=14)
        self.assertEqual(out["x"]["new_due"], "2028-03-05")
        self.assertEqual(loans, snapshot)

    def test_validation(self):
        good = [{"loan_id": "x", "due": "2026-01-01", "renewals": 0, "holds": 0}]
        for args, kwargs in [
            ((good, "not-a-date"), {}),
            ((good, "2026-01-01"), {"max_renewals": -1}),
            ((good, "2026-01-01"), {"loan_days": 0}),
            ((good, "2026-01-01"), {"loan_days": True}),
            (([{"loan_id": "x", "due": "bad", "renewals": 0, "holds": 0}], "2026-01-01"), {}),
            (([{"loan_id": "x", "due": "2026-01-01", "renewals": True, "holds": 0}], "2026-01-01"), {}),
            (([{"loan_id": "", "due": "2026-01-01", "renewals": 0, "holds": 0}], "2026-01-01"), {}),
        ]:
            with self.assertRaises(ValueError):
                renew_loans(*args, **kwargs)
''')

# feature-05 transit: next departures lookup
add('B', 'feature-05', 'Transit Departure Board Lookup',
r'''Implement `next_departures(trips, stop, after, limit=3)` in `app/departures.py`.

Contract:
- `trips` is a sequence of dicts `{"route": str, "stop": str, "time": "HH:MM"}`.
- `stop` is a non-empty string; `after` is strict 24-hour `"HH:MM"` (5 chars, `00:00`..`23:59`);
  `limit` is a positive int (bool rejected).
- Validate all trips: `route` and `stop` non-empty strings, `time` strict `"HH:MM"` (`00:00`..`23:59`).
  Any invalid input raises `ValueError`.
- Return up to `limit` dicts `{"route": str, "time": str}` for trips whose `stop` equals `stop`
  and whose `time` is greater than or equal to `after` (string comparison works for HH:MM).
  Sort matches by `(time, route)` ascending and keep duplicate routes/times as separate entries.
- Return `[]` if no trips match. Do not mutate input trips.''',
'departures',
r'''def next_departures(trips, stop, after, limit=3):
    """Return upcoming departures for a stop."""
    raise NotImplementedError("next_departures is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_time(value, field):
    if not isinstance(value, str) or len(value) != 5 or value[2] != ":":
        raise ValueError("invalid " + field)
    hh, mm = value[:2], value[3:]
    if not (hh.isdigit() and mm.isdigit()):
        raise ValueError("invalid " + field)
    hour, minute = int(hh), int(mm)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("invalid " + field)
    return value


def next_departures(trips, stop, after, limit=3):
    if not isinstance(stop, str) or not stop:
        raise ValueError("stop must be a non-empty string")
    _validate_time(after, "after")
    if not _is_int(limit) or limit <= 0:
        raise ValueError("limit must be a positive int")
    if not isinstance(trips, (list, tuple)):
        raise ValueError("trips must be a sequence")
    matches = []
    for trip in trips:
        if not isinstance(trip, dict):
            raise ValueError("each trip must be a dict")
        route = trip.get("route")
        trip_stop = trip.get("stop")
        time = trip.get("time")
        if not isinstance(route, str) or not route:
            raise ValueError("route must be a non-empty string")
        if not isinstance(trip_stop, str) or not trip_stop:
            raise ValueError("stop must be a non-empty string")
        _validate_time(time, "time")
        if trip_stop == stop and time >= after:
            matches.append({"route": route, "time": time})
    matches.sort(key=lambda row: (row["time"], row["route"]))
    return matches[:limit]
''',
r'''import unittest
from app.departures import next_departures


class TestNextDepartures(unittest.TestCase):
    def test_filters_stop_and_sorts(self):
        trips = [
            {"route": "10", "stop": "Central", "time": "08:30"},
            {"route": "5", "stop": "Central", "time": "08:10"},
            {"route": "7", "stop": "North", "time": "08:05"},
            {"route": "2", "stop": "Central", "time": "09:00"},
        ]
        self.assertEqual(
            next_departures(trips, "Central", "08:20"),
            [{"route": "10", "time": "08:30"}, {"route": "2", "time": "09:00"}],
        )

    def test_limit_and_no_matches(self):
        trips = [{"route": "A", "stop": "S", "time": "10:00"},
                 {"route": "B", "stop": "S", "time": "10:05"}]
        self.assertEqual(next_departures(trips, "S", "10:00", limit=1), [{"route": "A", "time": "10:00"}])
        self.assertEqual(next_departures(trips, "S", "11:00"), [])

    def test_invalid_time_rejected(self):
        with self.assertRaises(ValueError):
            next_departures([], "S", "8:00")
''',
r'''from app.departures import next_departures


class TestNextDeparturesHidden(unittest.TestCase):
    def test_inclusive_after_and_route_tie(self):
        trips = [
            {"route": "B", "stop": "S", "time": "12:00"},
            {"route": "A", "stop": "S", "time": "12:00"},
            {"route": "A", "stop": "S", "time": "12:00"},
        ]
        self.assertEqual(
            next_departures(trips, "S", "12:00", limit=5),
            [{"route": "A", "time": "12:00"}, {"route": "A", "time": "12:00"},
             {"route": "B", "time": "12:00"}],
        )

    def test_validation_edges(self):
        bad = [
            ([{"route": "A", "stop": "S", "time": "24:00"}], "S", "10:00", 1),
            ([{"route": "A", "stop": "S", "time": "10:60"}], "S", "10:00", 1),
            ([{"route": "", "stop": "S", "time": "10:00"}], "S", "10:00", 1),
            ([], "", "10:00", 1),
            ([], "S", "10:00", 0),
            ([], "S", "10:00", True),
        ]
        for trips, stop, after, limit in bad:
            with self.assertRaises(ValueError):
                next_departures(trips, stop, after, limit)

    def test_non_mutation_and_boundary_hours(self):
        trips = [{"route": "A", "stop": "S", "time": "00:00"}]
        snapshot = [dict(x) for x in trips]
        self.assertEqual(next_departures(trips, "S", "00:00"), [{"route": "A", "time": "00:00"}])
        self.assertEqual(trips, snapshot)
        self.assertEqual(next_departures(trips, "S", "00:01"), [])
''')

# feature-06 energy: time-of-use bill
add('B', 'feature-06', 'Time-of-Use Energy Bill Calculator',
r'''Implement `compute_bill(events, peak_hours, peak_rate_cents, offpeak_rate_cents, standing_cents=0)`
in `app/tou_bill.py`.

Contract:
- `events` is a sequence of dicts `{"hour": int, "kwh": int}` with `hour` in 0..23 and `kwh` a
  non-negative int. Bool is rejected for all int fields.
- `peak_hours` is an iterable (list/tuple/set) of int hours in 0..23; duplicate hours are allowed.
- `peak_rate_cents`, `offpeak_rate_cents`, and `standing_cents` are non-negative ints.
- Any invalid input raises `ValueError`.
- Return total bill as an int number of cents:
  `standing_cents + sum(kwh * rate)` where each event uses `peak_rate_cents` if its hour is in
  `peak_hours`, otherwise `offpeak_rate_cents`.
- Multiple events for the same hour simply add up. An empty `events` sequence returns
  `standing_cents`. Do not mutate inputs.''',
'tou_bill',
r'''def compute_bill(events, peak_hours, peak_rate_cents, offpeak_rate_cents, standing_cents=0):
    """Compute a time-of-use electricity bill in cents."""
    raise NotImplementedError("compute_bill is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def compute_bill(events, peak_hours, peak_rate_cents, offpeak_rate_cents, standing_cents=0):
    for name, value in [
        ("peak_rate_cents", peak_rate_cents),
        ("offpeak_rate_cents", offpeak_rate_cents),
        ("standing_cents", standing_cents),
    ]:
        if not _is_int(value) or value < 0:
            raise ValueError(name + " must be a non-negative int")
    if isinstance(peak_hours, str) or not isinstance(peak_hours, (list, tuple, set, frozenset)):
        raise ValueError("peak_hours must be an iterable of hours")
    peaks = set()
    for hour in peak_hours:
        if not _is_int(hour) or not 0 <= hour <= 23:
            raise ValueError("peak_hours values must be ints in 0..23")
        peaks.add(hour)
    if not isinstance(events, (list, tuple)):
        raise ValueError("events must be a sequence")
    total = standing_cents
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("each event must be a dict")
        hour = event.get("hour")
        kwh = event.get("kwh")
        if not _is_int(hour) or not 0 <= hour <= 23:
            raise ValueError("hour must be an int in 0..23")
        if not _is_int(kwh) or kwh < 0:
            raise ValueError("kwh must be a non-negative int")
        rate = peak_rate_cents if hour in peaks else offpeak_rate_cents
        total += kwh * rate
    return total
''',
r'''import unittest
from app.tou_bill import compute_bill


class TestTouBill(unittest.TestCase):
    def test_peak_and_offpeak_with_standing_charge(self):
        events = [{"hour": 18, "kwh": 4}, {"hour": 3, "kwh": 6}, {"hour": 19, "kwh": 1}]
        self.assertEqual(
            compute_bill(events, {17, 18, 19}, 30, 12, standing_cents=150),
            150 + 4 * 30 + 6 * 12 + 1 * 30,
        )

    def test_empty_events_returns_standing(self):
        self.assertEqual(compute_bill([], {12}, 20, 10, standing_cents=99), 99)

    def test_invalid_hour_rejected(self):
        with self.assertRaises(ValueError):
            compute_bill([{"hour": 24, "kwh": 1}], {1}, 10, 5)
''',
r'''from app.tou_bill import compute_bill


class TestTouBillHidden(unittest.TestCase):
    def test_same_hour_accumulates_and_boundaries(self):
        events = [{"hour": 0, "kwh": 2}, {"hour": 0, "kwh": 3}, {"hour": 23, "kwh": 1}]
        self.assertEqual(compute_bill(events, [0, 0, 23], 50, 10), 5 * 50 + 1 * 50)

    def test_zero_kwh_and_no_peaks(self):
        events = [{"hour": 5, "kwh": 0}, {"hour": 6, "kwh": 3}]
        self.assertEqual(compute_bill(events, [], 100, 7, standing_cents=2), 23)

    def test_non_mutation(self):
        events = [{"hour": 1, "kwh": 2}]
        peaks = [1]
        snapshot = ([dict(x) for x in events], list(peaks))
        compute_bill(events, peaks, 10, 5)
        self.assertEqual((events, peaks), snapshot)

    def test_validation_bools_and_negatives(self):
        cases = [
            ([{"hour": True, "kwh": 1}], set(), 1, 1, 0),
            ([{"hour": 1, "kwh": -1}], set(), 1, 1, 0),
            ([{"hour": 1, "kwh": 1}], {24}, 1, 1, 0),
            ([{"hour": 1, "kwh": 1}], {1}, -1, 1, 0),
            ([{"hour": 1, "kwh": 1}], {1}, 1, 1, True),
        ]
        for args in cases:
            with self.assertRaises(ValueError):
                compute_bill(*args)
''')

# feature-07 factory: recursive BOM explosion
add('B', 'feature-07', 'Factory Bill of Materials Explosion',
r'''Implement `explode_bom(order_qty, parts, root="assembly")` in `app/bom.py`.

Contract:
- `parts` maps a parent item name (str) to a list of `(component, qty_per)` pairs.
  * Each `parent` is a non-empty string; each entry must be a 2-element list/tuple.
  * `component` is a non-empty string; `qty_per` is a positive int (bool rejected).
  * Invalid structure/values raise `ValueError`.
- `order_qty` is a positive int; `root` is a non-empty string (bool rejected for qty).
- Any component that is not a key in `parts` is a leaf. If `root` is not a key in `parts`, return
  `{root: order_qty}`.
- Recursively multiply quantities: for a parent required `mult` times, each child is required
  `mult * qty_per` times. Repeated components under the same or different parents add together.
- If the dependency graph reachable from `root` contains a cycle (including self-reference),
  raise `ValueError`.
- Return a dict mapping leaf component name -> total required integer quantity. Do not mutate inputs.''',
'bom',
r'''def explode_bom(order_qty, parts, root="assembly"):
    """Expand an order through a bill of materials to leaf quantities."""
    raise NotImplementedError("explode_bom is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def explode_bom(order_qty, parts, root="assembly"):
    if not _is_int(order_qty) or order_qty <= 0:
        raise ValueError("order_qty must be a positive int")
    if not isinstance(root, str) or not root:
        raise ValueError("root must be a non-empty string")
    if not isinstance(parts, dict):
        raise ValueError("parts must be a dict")
    normalized = {}
    for parent, children in parts.items():
        if not isinstance(parent, str) or not parent:
            raise ValueError("parent names must be non-empty strings")
        if not isinstance(children, (list, tuple)):
            raise ValueError("children must be a list of pairs")
        entries = []
        for entry in children:
            if not isinstance(entry, (list, tuple)) or len(entry) != 2:
                raise ValueError("each child entry must be a (component, qty_per) pair")
            component, qty_per = entry
            if not isinstance(component, str) or not component:
                raise ValueError("component must be a non-empty string")
            if not _is_int(qty_per) or qty_per <= 0:
                raise ValueError("qty_per must be a positive int")
            entries.append((component, qty_per))
        normalized[parent] = entries
    if root not in normalized:
        return {root: order_qty}
    totals = {}
    visiting = set()

    def visit(node, multiplier):
        if node in visiting:
            raise ValueError("cycle detected at " + node)
        if node not in normalized:
            totals[node] = totals.get(node, 0) + multiplier
            return
        visiting.add(node)
        for child, qty_per in normalized[node]:
            visit(child, multiplier * qty_per)
        visiting.remove(node)

    visit(root, order_qty)
    return totals
''',
r'''import unittest
from app.bom import explode_bom


class TestExplodeBom(unittest.TestCase):
    def test_two_level_bom_and_shared_leaf(self):
        parts = {
            "bike": [("wheel", 2), ("frame", 1)],
            "wheel": [("spoke", 8), ("hub", 1)],
            "frame": [("bolt", 4)],
        }
        self.assertEqual(
            explode_bom(3, parts, root="bike"),
            {"spoke": 48, "hub": 6, "bolt": 12},
        )

    def test_root_leaf(self):
        self.assertEqual(explode_bom(5, {}, root="raw-screw"), {"raw-screw": 5})

    def test_invalid_quantity_rejected(self):
        with self.assertRaises(ValueError):
            explode_bom(0, {})
''',
r'''from app.bom import explode_bom


class TestExplodeBomHidden(unittest.TestCase):
    def test_cycle_detection_including_self_loop(self):
        cyclic = {"a": [("b", 1)], "b": [("a", 1)]}
        with self.assertRaises(ValueError):
            explode_bom(1, cyclic, root="a")
        self_loop = {"a": [("a", 2)]}
        with self.assertRaises(ValueError):
            explode_bom(1, self_loop, root="a")

    def test_shared_subassembly_and_duplicate_entries(self):
        parts = {
            "top": [("sub", 1), ("sub", 2), ("leaf", 1)],
            "sub": [("leaf", 2)],
        }
        self.assertEqual(explode_bom(2, parts, root="top"), {"leaf": 14})

    def test_unreachable_cycle_is_ignored(self):
        parts = {"top": [("leaf", 3)], "x": [("y", 1)], "y": [("x", 1)]}
        self.assertEqual(explode_bom(4, parts, root="top"), {"leaf": 12})

    def test_validation_and_non_mutation(self):
        parts = {"top": [("leaf", 2)]}
        snapshot = {"top": list(parts["top"])}
        explode_bom(3, parts, root="top")
        self.assertEqual(parts, snapshot)
        for bad_parts, qty, root in [
            ({"top": [("leaf", 0)]}, 1, "assembly"),
            ({"top": [("leaf", True)]}, 1, "assembly"),
            ({"": [("leaf", 1)]}, 1, "assembly"),
            ({"top": [("leaf", 1, 2)]}, 1, "assembly"),
            ({}, 1, ""),
            ({}, -2, "assembly"),
        ]:
            with self.assertRaises(ValueError):
                explode_bom(qty, bad_parts, root=root)
''')

# feature-08 school: weighted gradebook with drop-lowest
add('B', 'feature-08', 'School Weighted Gradebook with Drop-Lowest',
r'''Implement `compute_finals(records, weights, drop_lowest=0)` in `app/grading.py`.

Contract:
- `weights` is a dict `{category: weight}`: category names non-empty strings, weights positive ints
  (bool rejected), and the weights must sum to exactly 100, else `ValueError`.
- `records` is a sequence of dicts `{"student": str, "category": str, "score": number}`.
  * `student` non-empty string; `category` must be a key in `weights`; `score` must be a finite
    int/float (bool rejected) between 0 and 100 inclusive. Violations raise `ValueError`.
- `drop_lowest` is a non-negative int (bool rejected).
- For each student and each category, collect that student's scores. Apply drop-lowest to that
  category's score list by removing the lowest `min(drop_lowest, len(scores) - 1)` scores when
  `scores` is non-empty (always keep at least one score). Average the remaining scores.
  A category with no scores for that student contributes an average of 0.
- Final grade = sum(category_average * weight / 100), rounded to 2 decimal places using
  ROUND_HALF_UP (Decimal), returned as a float. Return `{student: float}` for every student
  appearing in `records` (empty records returns `{}`).
- Do not mutate inputs.''',
'grading',
r'''def compute_finals(records, weights, drop_lowest=0):
    """Compute weighted final grades with optional drop-lowest per category."""
    raise NotImplementedError("compute_finals is not implemented")
''',
r'''import math
from decimal import Decimal, ROUND_HALF_UP


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def compute_finals(records, weights, drop_lowest=0):
    if not isinstance(weights, dict) or not weights:
        raise ValueError("weights must be a non-empty dict")
    weight_sum = 0
    for category, weight in weights.items():
        if not isinstance(category, str) or not category:
            raise ValueError("category names must be non-empty strings")
        if not _is_int(weight) or weight <= 0:
            raise ValueError("weights must be positive ints")
        weight_sum += weight
    if weight_sum != 100:
        raise ValueError("weights must sum to 100")
    if not _is_int(drop_lowest) or drop_lowest < 0:
        raise ValueError("drop_lowest must be a non-negative int")
    if not isinstance(records, (list, tuple)):
        raise ValueError("records must be a sequence")
    table = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each record must be a dict")
        student = record.get("student")
        category = record.get("category")
        score = record.get("score")
        if not isinstance(student, str) or not student:
            raise ValueError("student must be a non-empty string")
        if not isinstance(category, str) or category not in weights:
            raise ValueError("unknown category: " + str(category))
        if not _is_number(score) or not 0 <= score <= 100:
            raise ValueError("score must be a finite number in 0..100")
        table.setdefault(student, {}).setdefault(category, []).append(Decimal(str(score)))
    finals = {}
    for student, categories in table.items():
        total = Decimal("0")
        for category, weight in weights.items():
            scores = sorted(categories.get(category, []))
            if not scores:
                average = Decimal("0")
            else:
                drop = min(drop_lowest, len(scores) - 1)
                kept = scores[drop:]
                average = sum(kept) / Decimal(len(kept))
            total += average * Decimal(weight)
        total /= Decimal(100)
        rounded = total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        finals[student] = float(rounded)
    return finals
''',
r'''import unittest
from app.grading import compute_finals


class TestComputeFinals(unittest.TestCase):
    def test_weighted_average(self):
        weights = {"homework": 40, "exam": 60}
        records = [
            {"student": "ana", "category": "homework", "score": 90},
            {"student": "ana", "category": "exam", "score": 80},
            {"student": "ben", "category": "homework", "score": 50},
        ]
        out = compute_finals(records, weights)
        self.assertEqual(out["ana"], 84.0)
        self.assertEqual(out["ben"], 20.0)

    def test_drop_lowest(self):
        weights = {"quiz": 100}
        records = [
            {"student": "ana", "category": "quiz", "score": 100},
            {"student": "ana", "category": "quiz", "score": 50},
            {"student": "ana", "category": "quiz", "score": 80},
        ]
        self.assertEqual(compute_finals(records, weights, drop_lowest=1), {"ana": 90.0})

    def test_bad_weight_sum(self):
        with self.assertRaises(ValueError):
            compute_finals([], {"a": 50})
''',
r'''from app.grading import compute_finals


class TestComputeFinalsHidden(unittest.TestCase):
    def test_drop_lowest_never_drops_all_scores(self):
        records = [
            {"student": "a", "category": "q", "score": 60},
            {"student": "b", "category": "q", "score": 10},
            {"student": "b", "category": "q", "score": 90},
        ]
        out = compute_finals(records, {"q": 100}, drop_lowest=5)
        self.assertEqual(out, {"a": 60.0, "b": 90.0})

    def test_half_up_rounding(self):
        records = [{"student": "a", "category": "x", "score": 74.995}]
        self.assertEqual(compute_finals(records, {"x": 100})["a"], 75.0)

    def test_unknown_category_and_validation(self):
        good = [{"student": "a", "category": "x", "score": 50}]
        with self.assertRaises(ValueError):
            compute_finals([{"student": "a", "category": "y", "score": 50}], {"x": 100})
        bad_cases = [
            (good, {"x": 90}),
            (good, {"x": True}),
            ([{"student": "a", "category": "x", "score": 101}], {"x": 100}),
            ([{"student": "a", "category": "x", "score": True}], {"x": 100}),
            ([{"student": "", "category": "x", "score": 50}], {"x": 100}),
        ]
        for records, weights in bad_cases:
            with self.assertRaises(ValueError):
                compute_finals(records, weights)
        with self.assertRaises(ValueError):
            compute_finals(good, {"x": 100}, drop_lowest=-1)

    def test_empty_and_non_mutation(self):
        self.assertEqual(compute_finals([], {"x": 100}), {})
        records = [{"student": "a", "category": "x", "score": 50},
                   {"student": "a", "category": "x", "score": 70}]
        snapshot = [dict(r) for r in records]
        weights = {"x": 100}
        compute_finals(records, weights, drop_lowest=1)
        self.assertEqual(records, snapshot)
        self.assertEqual(weights, {"x": 100})
''')

# task2-feature-csvstats banking: CSV column profiling
add('B', 'task2-feature-csvstats', 'Banking CSV Column Profiler',
r'''Implement `profile_csv(text)` in `app/csvstats.py` for transaction/ledger CSV exports.

Contract:
- Parse `text` as CSV with a header row and standard comma separation (use the csv module).
  * Empty/whitespace-only text raises `ValueError`.
  * Header cells are stripped; empty or duplicate header names raise `ValueError`.
  * Data rows whose cells are all empty/whitespace are skipped and not counted.
  * Any data row with a field count different from the header raises `ValueError`.
- Strip every data cell. A cell is "missing" if it is exactly one of `""`, `"NA"`, `"null"`
  (case-sensitive after stripping).
- Return a dict mapping each column name to:
  `{"count": total_data_rows, "missing": missing_count, "unique": number_of_distinct_nonmissing_values, "numeric": bool, "min": float|None, "max": float|None, "mean": float|None}`.
  * `unique` counts distinct stripped non-missing cell strings.
  * A column is numeric iff it has at least one non-missing value and every non-missing value parses
    as a finite float (`nan`/`inf` are not numeric).
  * For numeric columns, `min`, `max`, and `mean` are floats (mean unrounded standard float);
    otherwise all three are `None`.
  * With zero data rows, `count` and `missing` are 0, `unique` is 0, `numeric` is False, and
    min/max/mean are `None`.
- Do not modify external state; return a fresh dict.''',
'csvstats',
r'''def profile_csv(text):
    """Profile columns of a CSV document."""
    raise NotImplementedError("profile_csv is not implemented")
''',
r'''import csv
import io
import math


MISSING = ("", "NA", "null")


def _parse_rows(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty CSV text")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("empty CSV text")
    header = [cell.strip() for cell in rows[0]]
    if not header or any(not name for name in header):
        raise ValueError("header contains empty column name")
    if len(set(header)) != len(header):
        raise ValueError("duplicate header column")
    data = []
    for row in rows[1:]:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError("malformed row width")
        data.append([cell.strip() for cell in row])
    return header, data


def profile_csv(text):
    header, data = _parse_rows(text)
    result = {}
    for index, name in enumerate(header):
        values = [row[index] for row in data]
        nonmissing = [value for value in values if value not in MISSING]
        missing = len(values) - len(nonmissing)
        unique = len(set(nonmissing))
        numeric = bool(nonmissing)
        numbers = []
        if numeric:
            for value in nonmissing:
                try:
                    number = float(value)
                except ValueError:
                    numeric = False
                    break
                if not math.isfinite(number):
                    numeric = False
                    break
                numbers.append(number)
        if numeric:
            result[name] = {
                "count": len(data),
                "missing": missing,
                "unique": unique,
                "numeric": True,
                "min": min(numbers),
                "max": max(numbers),
                "mean": sum(numbers) / len(numbers),
            }
        else:
            result[name] = {
                "count": len(data),
                "missing": missing,
                "unique": unique,
                "numeric": False,
                "min": None,
                "max": None,
                "mean": None,
            }
    return result
''',
r'''import unittest
from app.csvstats import profile_csv


class TestProfileCsv(unittest.TestCase):
    def test_profiles_numeric_and_text_columns(self):
        text = "name,balance,note\nalice,10.5,ok\nbob,NA,\ncarol,4.5,null\n"
        out = profile_csv(text)
        self.assertEqual(out["name"]["count"], 3)
        self.assertEqual(out["name"]["unique"], 3)
        self.assertFalse(out["name"]["numeric"])
        self.assertIsNone(out["name"]["mean"])
        self.assertEqual(out["balance"]["missing"], 1)
        self.assertTrue(out["balance"]["numeric"])
        self.assertEqual(out["balance"]["min"], 4.5)
        self.assertEqual(out["balance"]["max"], 10.5)
        self.assertAlmostEqual(out["balance"]["mean"], 7.5)
        self.assertEqual(out["note"]["unique"], 1)

    def test_empty_data_rows(self):
        out = profile_csv("a,b\n")
        self.assertEqual(out["a"], {
            "count": 0, "missing": 0, "unique": 0, "numeric": False,
            "min": None, "max": None, "mean": None,
        })

    def test_malformed_row_rejected(self):
        with self.assertRaises(ValueError):
            profile_csv("a,b\n1,2,3\n")
''',
r'''from app.csvstats import profile_csv


class TestProfileCsvHidden(unittest.TestCase):
    def test_missing_tokens_are_stripped_and_case_sensitive(self):
        text = """v
 10 
NA
null
"""
        out = profile_csv(text)
        col = out["v"]
        self.assertEqual(col["count"], 3)
        self.assertEqual(col["missing"], 2)
        self.assertEqual(col["unique"], 1)
        self.assertTrue(col["numeric"])
        self.assertEqual(col["min"], 10.0)
        self.assertEqual(col["max"], 10.0)
        out2 = profile_csv("""v
 10 
na
NULL
""")
        col2 = out2["v"]
        self.assertEqual(col2["count"], 3)
        self.assertEqual(col2["missing"], 0)
        self.assertEqual(col2["unique"], 3)
        self.assertFalse(col2["numeric"])

    def test_nonfinite_is_not_numeric_and_all_missing(self):
        out = profile_csv("a,b\n1,NA\n2,null\n")
        self.assertTrue(out["a"]["numeric"])
        self.assertFalse(out["b"]["numeric"])
        self.assertEqual(out["b"]["missing"], 2)
        out2 = profile_csv("a\ninf\n2\n")
        self.assertFalse(out2["a"]["numeric"])
        self.assertIsNone(out2["a"]["min"])

    def test_header_errors_and_empty_text(self):
        for text in ["", "   \n", "a,a\n1,2\n", "a,,b\n1,2,3\n", ",b\n1,2\n"]:
            with self.assertRaises(ValueError):
                profile_csv(text)

    def test_negative_scientific_and_unique_strings(self):
        text = "x,y\n1e2,001\n-5,1\n2.5,1\n"
        out = profile_csv(text)
        self.assertEqual(out["x"]["min"], -5.0)
        self.assertEqual(out["x"]["max"], 100.0)
        self.assertEqual(out["y"]["unique"], 2)
        self.assertTrue(out["y"]["numeric"])
        self.assertEqual(out["y"]["min"], 1.0)
        self.assertEqual(out["y"]["max"], 1.0)
''')

# --------------------------- BANK C ---------------------------
# feature-02 logistics: first-fit-decreasing truck packing
add('C', 'feature-02', 'Logistics Truck Consolidation Packing',
r'''Implement `pack_trucks(shipments, capacity)` in `app/truck_pack.py`.

Contract:
- `shipments` is a sequence of dicts `{"id": str, "weight": int}`; `capacity` is a positive int
  (bool rejected for ints). Validate non-empty unique string ids and positive int weights.
  A shipment with `weight > capacity` raises `ValueError`.
- Sort shipments by `weight` descending, then `id` ascending.
- Pack using first-fit decreasing: place each shipment in the first existing truck (in truck creation
  order) whose current load + weight <= capacity; if none fits, open a new truck.
- Return a list of trucks (creation order), each `{"load": int, "shipments": [id, ...]}` where the
  shipment ids appear in placement order and `load` is the sum of their weights. Empty input -> `[]`.
- Do not mutate inputs.''',
'truck_pack',
r'''def pack_trucks(shipments, capacity):
    """Pack shipments into trucks using first-fit decreasing."""
    raise NotImplementedError("pack_trucks is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def pack_trucks(shipments, capacity):
    if not _is_int(capacity) or capacity <= 0:
        raise ValueError("capacity must be a positive int")
    if not isinstance(shipments, (list, tuple)):
        raise ValueError("shipments must be a sequence")
    seen = set()
    cleaned = []
    for shipment in shipments:
        if not isinstance(shipment, dict):
            raise ValueError("each shipment must be a dict")
        sid = shipment.get("id")
        weight = shipment.get("weight")
        if not isinstance(sid, str) or not sid:
            raise ValueError("shipment id must be a non-empty string")
        if sid in seen:
            raise ValueError("duplicate shipment id: " + sid)
        seen.add(sid)
        if not _is_int(weight) or weight <= 0:
            raise ValueError("weight must be a positive int")
        if weight > capacity:
            raise ValueError("shipment exceeds capacity")
        cleaned.append((sid, weight))
    cleaned.sort(key=lambda row: (-row[1], row[0]))
    trucks = []
    for sid, weight in cleaned:
        for truck in trucks:
            if truck["load"] + weight <= capacity:
                truck["shipments"].append(sid)
                truck["load"] += weight
                break
        else:
            trucks.append({"load": weight, "shipments": [sid]})
    return trucks
''',
r'''import unittest
from app.truck_pack import pack_trucks


class TestPackTrucks(unittest.TestCase):
    def test_first_fit_decreasing(self):
        shipments = [
            {"id": "a", "weight": 4},
            {"id": "b", "weight": 6},
            {"id": "c", "weight": 5},
            {"id": "d", "weight": 5},
        ]
        self.assertEqual(
            pack_trucks(shipments, 10),
            [
                {"load": 10, "shipments": ["b", "a"]},
                {"load": 10, "shipments": ["c", "d"]},
            ],
        )

    def test_empty_and_single(self):
        self.assertEqual(pack_trucks([], 5), [])
        self.assertEqual(
            pack_trucks([{"id": "x", "weight": 5}], 5),
            [{"load": 5, "shipments": ["x"]}],
        )

    def test_oversized_rejected(self):
        with self.assertRaises(ValueError):
            pack_trucks([{"id": "x", "weight": 11}], 10)
''',
r'''from app.truck_pack import pack_trucks


class TestPackTrucksHidden(unittest.TestCase):
    def test_tie_break_and_first_fit_not_next_fit(self):
        shipments = [
            {"id": "d", "weight": 4},
            {"id": "b", "weight": 6},
            {"id": "a", "weight": 4},
            {"id": "c", "weight": 4},
        ]
        out = pack_trucks(shipments, 10)
        self.assertEqual(out, [
            {"load": 10, "shipments": ["b", "a"]},
            {"load": 8, "shipments": ["c", "d"]},
        ])

    def test_non_contiguous_first_fit(self):
        shipments = [
            {"id": "a", "weight": 6},
            {"id": "b", "weight": 6},
            {"id": "c", "weight": 4},
            {"id": "d", "weight": 4},
        ]
        self.assertEqual(pack_trucks(shipments, 10), [
            {"load": 10, "shipments": ["a", "c"]},
            {"load": 10, "shipments": ["b", "d"]},
        ])

    def test_validation_and_non_mutation(self):
        shipments = [{"id": "a", "weight": 3}]
        snapshot = [dict(x) for x in shipments]
        pack_trucks(shipments, 5)
        self.assertEqual(shipments, snapshot)
        bad = [
            ([{"id": "a", "weight": 0}], 5),
            ([{"id": "a", "weight": True}], 5),
            ([{"id": "a", "weight": 2}, {"id": "a", "weight": 2}], 5),
            ([{"id": "", "weight": 2}], 5),
            ([], 0),
            ([], True),
        ]
        for args in bad:
            with self.assertRaises(ValueError):
                pack_trucks(*args)
''')

# feature-03 hospital: bed board with waiting list promotion
add('C', 'feature-03', 'Hospital Bed Board and Waitlist',
r'''Implement `BedBoard` in `app/bed_board.py` for ward bed management.

Contract:
- `BedBoard(capacities)` where `capacities` is a dict `{ward: capacity}`: ward names non-empty
  strings, capacities non-negative ints (bool rejected), else `ValueError`. Copy the capacities.
- `admit(patient_id, ward, priority=0)`:
  * `patient_id` non-empty string, `ward` must exist, `priority` int (bool rejected).
    Invalid or a patient already admitted/waiting raises `ValueError`.
  * If the ward has a free bed (admitted count < capacity), admit immediately and return
    `{"status": "admitted", "ward": ward}`.
  * Otherwise add to that ward's waiting list and return `{"status": "waitlisted", "ward": ward}`.
- `discharge(patient_id)`: only currently admitted patients may be discharged (else `ValueError`).
  Free the bed. If the ward has waiting patients, immediately promote the one with highest
  `priority`, breaking ties by earliest wait order (FIFO). Return
  `{"status": "discharged", "patient_id": patient_id, "promoted": {"patient_id": str, "ward": ward} or None}`.
- `waiting(ward)` returns the ward's waiting patient ids in service order (priority descending,
  then wait order ascending) without modifying state; unknown ward raises `ValueError`.
- `occupancy()` returns a fresh dict `{ward: admitted_count}` for all wards.
- All containment/order behavior must stay consistent across operations.''',
'bed_board',
r'''class BedBoard:
    def __init__(self, capacities):
        raise NotImplementedError("__init__ is not implemented")

    def admit(self, patient_id, ward, priority=0):
        raise NotImplementedError("admit is not implemented")

    def discharge(self, patient_id):
        raise NotImplementedError("discharge is not implemented")

    def waiting(self, ward):
        raise NotImplementedError("waiting is not implemented")

    def occupancy(self):
        raise NotImplementedError("occupancy is not implemented")
''',
r'''class BedBoard:
    def __init__(self, capacities):
        if not isinstance(capacities, dict):
            raise ValueError("capacities must be a dict")
        self._caps = {}
        for ward, cap in capacities.items():
            if not isinstance(ward, str) or not ward:
                raise ValueError("ward must be a non-empty string")
            if not isinstance(cap, int) or isinstance(cap, bool) or cap < 0:
                raise ValueError("capacity must be a non-negative int")
            self._caps[ward] = cap
        self._admitted = {}
        self._waiting = {ward: [] for ward in self._caps}
        self._active = set()
        self._seq = 0

    def _ward_count(self, ward):
        return sum(1 for w in self._admitted.values() if w == ward)

    def admit(self, patient_id, ward, priority=0):
        if not isinstance(patient_id, str) or not patient_id:
            raise ValueError("patient_id must be a non-empty string")
        if not isinstance(ward, str) or ward not in self._caps:
            raise ValueError("unknown ward")
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise ValueError("priority must be an int")
        if patient_id in self._active:
            raise ValueError("patient already active")
        self._active.add(patient_id)
        if self._ward_count(ward) < self._caps[ward]:
            self._admitted[patient_id] = ward
            return {"status": "admitted", "ward": ward}
        self._seq += 1
        self._waiting[ward].append({
            "patient_id": patient_id, "priority": priority, "seq": self._seq,
        })
        return {"status": "waitlisted", "ward": ward}

    def discharge(self, patient_id):
        if patient_id not in self._admitted:
            raise ValueError("patient is not admitted")
        ward = self._admitted.pop(patient_id)
        self._active.discard(patient_id)
        promoted = None
        waitlist = self._waiting[ward]
        if waitlist:
            ordered = sorted(waitlist, key=lambda row: (-row["priority"], row["seq"]))
            chosen = ordered[0]
            waitlist.remove(chosen)
            promoted_id = chosen["patient_id"]
            self._admitted[promoted_id] = ward
            promoted = {"patient_id": promoted_id, "ward": ward}
        return {"status": "discharged", "patient_id": patient_id, "promoted": promoted}

    def waiting(self, ward):
        if not isinstance(ward, str) or ward not in self._caps:
            raise ValueError("unknown ward")
        ordered = sorted(self._waiting[ward], key=lambda row: (-row["priority"], row["seq"]))
        return [row["patient_id"] for row in ordered]

    def occupancy(self):
        return {ward: self._ward_count(ward) for ward in self._caps}
''',
r'''import unittest
from app.bed_board import BedBoard


class TestBedBoard(unittest.TestCase):
    def test_admit_wait_and_promote(self):
        board = BedBoard({"A": 1})
        self.assertEqual(board.admit("p1", "A"), {"status": "admitted", "ward": "A"})
        self.assertEqual(board.admit("p2", "A", priority=1), {"status": "waitlisted", "ward": "A"})
        self.assertEqual(board.admit("p3", "A", priority=5), {"status": "waitlisted", "ward": "A"})
        self.assertEqual(board.waiting("A"), ["p3", "p2"])
        result = board.discharge("p1")
        self.assertEqual(result["promoted"], {"patient_id": "p3", "ward": "A"})
        self.assertEqual(board.occupancy(), {"A": 1})
        self.assertEqual(board.waiting("A"), ["p2"])

    def test_zero_capacity_ward(self):
        board = BedBoard({"Z": 0})
        self.assertEqual(board.admit("p", "Z"), {"status": "waitlisted", "ward": "Z"})
        self.assertEqual(board.waiting("Z"), ["p"])

    def test_discharge_unknown_rejected(self):
        board = BedBoard({"A": 1})
        with self.assertRaises(ValueError):
            board.discharge("nobody")
''',
r'''from app.bed_board import BedBoard


class TestBedBoardHidden(unittest.TestCase):
    def test_fifo_tie_and_no_promotion_when_empty(self):
        board = BedBoard({"A": 1, "B": 1})
        board.admit("x", "A")
        board.admit("late", "A", priority=2)
        board.admit("early", "A", priority=2)
        res = board.discharge("x")
        self.assertEqual(res["promoted"], {"patient_id": "late", "ward": "A"})
        res2 = board.discharge("late")
        self.assertEqual(res2["promoted"], {"patient_id": "early", "ward": "A"})
        res3 = board.discharge("early")
        self.assertIsNone(res3["promoted"])
        self.assertEqual(board.occupancy(), {"A": 0, "B": 0})

    def test_duplicate_patient_across_states(self):
        board = BedBoard({"A": 1})
        board.admit("p1", "A")
        board.admit("p2", "A")
        for ward in ["A"]:
            with self.assertRaises(ValueError):
                board.admit("p1", ward)
            with self.assertRaises(ValueError):
                board.admit("p2", ward)
        board.discharge("p1")
        self.assertEqual(board.admit("p1", "A"), {"status": "waitlisted", "ward": "A"})

    def test_waiting_is_non_mutating_and_validation(self):
        board = BedBoard({"A": 1})
        board.admit("p1", "A")
        board.admit("p2", "A", priority=3)
        before = board.waiting("A")
        self.assertEqual(board.waiting("A"), before)
        self.assertEqual(board.occupancy(), {"A": 1})
        with self.assertRaises(ValueError):
            board.admit("p3", "Nope")
        with self.assertRaises(ValueError):
            board.admit("p3", "A", priority=True)
        with self.assertRaises(ValueError):
            board.waiting("Nope")
        for caps in [[], {"": 1}, {"A": -1}, {"A": True}]:
            with self.assertRaises(ValueError):
                BedBoard(caps)
''')

# feature-04 museum: all-token catalog search
add('C', 'feature-04', 'Museum Catalog Search and Ranking',
r'''Implement `search_catalog(records, query)` in `app/catalog_search.py`.

Contract:
- Each record is a dict with `id` (non-empty str), `title` (str), `artist` (str), `tags` (list/tuple
  of str), and `year` (int, bool rejected). Ids must be unique. Invalid records raise `ValueError`.
- `query` must be a string. Split on whitespace, casefold each token, and use the set of unique
  non-empty tokens; if there are no tokens raise `ValueError`.
- Searchable fields for a record are: `id`, `title`, `artist`, and each string in `tags` (each tag
  is a separate field). Matching is case-insensitive substring: every query token must appear as a
  substring of at least one searchable field (tokens may match different fields).
- Score each matching record as the number of searchable fields that contain at least one query
  token as a substring (a field is counted once even if it matches several tokens).
- Return matching record ids sorted by score descending, then `year` descending, then `id`
  ascending. Return `[]` if nothing matches or records is empty.
- Do not mutate inputs.''',
'catalog_search',
r'''def search_catalog(records, query):
    """Search catalog records by tokens and return ranked ids."""
    raise NotImplementedError("search_catalog is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def search_catalog(records, query):
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    tokens = {token.casefold() for token in query.split() if token}
    if not tokens:
        raise ValueError("query must contain at least one token")
    if not isinstance(records, (list, tuple)):
        raise ValueError("records must be a sequence")
    seen = set()
    cleaned = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each record must be a dict")
        rid = record.get("id")
        title = record.get("title")
        artist = record.get("artist")
        tags = record.get("tags")
        year = record.get("year")
        if not isinstance(rid, str) or not rid:
            raise ValueError("id must be a non-empty string")
        if rid in seen:
            raise ValueError("duplicate id: " + rid)
        seen.add(rid)
        if not isinstance(title, str) or not isinstance(artist, str):
            raise ValueError("title and artist must be strings")
        if not isinstance(tags, (list, tuple)) or any(not isinstance(tag, str) for tag in tags):
            raise ValueError("tags must be a list of strings")
        if not _is_int(year):
            raise ValueError("year must be an int")
        fields = [rid, title, artist] + list(tags)
        cleaned.append((rid, year, fields))
    matches = []
    for rid, year, fields in cleaned:
        folded = [field.casefold() for field in fields]
        if not all(any(token in field for field in folded) for token in tokens):
            continue
        score = sum(1 for field in folded if any(token in field for token in tokens))
        matches.append((rid, score, year))
    matches.sort(key=lambda row: (-row[1], -row[2], row[0]))
    return [row[0] for row in matches]
''',
r'''import unittest
from app.catalog_search import search_catalog


class TestCatalogSearch(unittest.TestCase):
    def test_substring_multi_token_and_casefold(self):
        records = [
            {"id": "m1", "title": "Blue Vase", "artist": "Ada Stone", "tags": ["ceramic"], "year": 1900},
            {"id": "m2", "title": "Red Bowl", "artist": "Ada Stone", "tags": ["glass"], "year": 1950},
        ]
        self.assertEqual(search_catalog(records, "ADA bowl"), ["m2"])
        self.assertEqual(search_catalog(records, "stone"), ["m2", "m1"])

    def test_empty_query_rejected(self):
        with self.assertRaises(ValueError):
            search_catalog([], "   ")

    def test_no_matches(self):
        records = [{"id": "a", "title": "T", "artist": "A", "tags": [], "year": 2000}]
        self.assertEqual(search_catalog(records, "zzz"), [])
''',
r'''from app.catalog_search import search_catalog


class TestCatalogSearchHidden(unittest.TestCase):
    def test_score_counts_fields_matching_any_token(self):
        records = [
            {"id": "r1", "title": "gold ring", "artist": "ann", "tags": ["gold", "ring"], "year": 1990},
            {"id": "r2", "title": "gold cup", "artist": "bo", "tags": [], "year": 2020},
            {"id": "r3", "title": "cup", "artist": "goldie", "tags": ["gold"], "year": 2020},
        ]
        self.assertEqual(search_catalog(records, "gold cup"), ["r3", "r2"])
        self.assertEqual(search_catalog(records, "gold"), ["r3", "r1", "r2"])

    def test_duplicate_tokens_ignored_and_id_is_searchable(self):
        records = [
            {"id": "xyz", "title": "plain", "artist": "b", "tags": [], "year": 1},
        ]
        self.assertEqual(search_catalog(records, "PLAIN plain"), ["xyz"])
        self.assertEqual(search_catalog(records, "xy"), ["xyz"])

    def test_validation_and_non_mutation(self):
        good = [{"id": "a", "title": "t", "artist": "x", "tags": ["y"], "year": 2}]
        snapshot = [dict(rec, tags=list(rec["tags"])) for rec in good]
        search_catalog(good, "t")
        self.assertEqual(good, snapshot)
        bad_records = [
            [{"id": "", "title": "t", "artist": "x", "tags": [], "year": 2}],
            [{"id": "a", "title": 1, "artist": "x", "tags": [], "year": 2}],
            [{"id": "a", "title": "t", "artist": "x", "tags": [1], "year": 2}],
            [{"id": "a", "title": "t", "artist": "x", "tags": [], "year": True}],
            [good[0], dict(good[0])],
        ]
        for records in bad_records:
            with self.assertRaises(ValueError):
                search_catalog(records, "t")
''')

# feature-05 railway: delay propagation
add('C', 'feature-05', 'Railway Connection Delay Propagation',
r'''Implement `propagate_delays(legs, initial_delay, min_turnaround=5)` in `app/delay_prop.py`.

Contract:
- `legs` is a sequence of dicts `{"depart": int, "arrive": int}` for consecutive train legs, using
  integer minutes. Each leg must have ints (bool rejected) with `arrive > depart`, else `ValueError`.
- `initial_delay` is a non-negative int; `min_turnaround` is a non-negative int (bool rejected).
- Travel time on each leg is fixed, so an actual departure delay equals that leg's arrival delay.
- First leg departs with delay `initial_delay`.
- For each subsequent leg: the earliest possible departure is
  `previous_scheduled_arrive + previous_arrival_delay + min_turnaround`. Its departure delay is
  `max(0, earliest_possible_departure - scheduled_depart)`.
- Return a list of dicts (in leg order) `{"depart_delay": int, "arrive_delay": int}` where both
  values in each dict equal that leg's departure delay. Empty `legs` returns `[]`.
- Do not mutate inputs.''',
'delay_prop',
r'''def propagate_delays(legs, initial_delay, min_turnaround=5):
    """Propagate an initial delay through consecutive train legs."""
    raise NotImplementedError("propagate_delays is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def propagate_delays(legs, initial_delay, min_turnaround=5):
    if not _is_int(initial_delay) or initial_delay < 0:
        raise ValueError("initial_delay must be a non-negative int")
    if not _is_int(min_turnaround) or min_turnaround < 0:
        raise ValueError("min_turnaround must be a non-negative int")
    if not isinstance(legs, (list, tuple)):
        raise ValueError("legs must be a sequence")
    cleaned = []
    for leg in legs:
        if not isinstance(leg, dict):
            raise ValueError("each leg must be a dict")
        depart = leg.get("depart")
        arrive = leg.get("arrive")
        if not _is_int(depart) or not _is_int(arrive) or arrive <= depart:
            raise ValueError("leg times must be ints with arrive > depart")
        cleaned.append((depart, arrive))
    result = []
    prev_arrive = None
    prev_delay = 0
    for index, (depart, arrive) in enumerate(cleaned):
        if index == 0:
            delay = initial_delay
        else:
            earliest = prev_arrive + prev_delay + min_turnaround
            delay = max(0, earliest - depart)
        result.append({"depart_delay": delay, "arrive_delay": delay})
        prev_arrive = arrive
        prev_delay = delay
    return result
''',
r'''import unittest
from app.delay_prop import propagate_delays


class TestDelayProp(unittest.TestCase):
    def test_delay_propagates_and_absorbs(self):
        legs = [
            {"depart": 100, "arrive": 150},
            {"depart": 155, "arrive": 200},
            {"depart": 230, "arrive": 300},
        ]
        self.assertEqual(propagate_delays(legs, 10, min_turnaround=5), [
            {"depart_delay": 10, "arrive_delay": 10},
            {"depart_delay": 10, "arrive_delay": 10},
            {"depart_delay": 0, "arrive_delay": 0},
        ])

    def test_zero_initial_delay(self):
        legs = [{"depart": 0, "arrive": 10}]
        self.assertEqual(propagate_delays(legs, 0), [{"depart_delay": 0, "arrive_delay": 0}])

    def test_bad_leg_rejected(self):
        with self.assertRaises(ValueError):
            propagate_delays([{"depart": 10, "arrive": 10}], 0)
''',
r'''from app.delay_prop import propagate_delays


class TestDelayPropHidden(unittest.TestCase):
    def test_tight_turnaround_amplifies_and_min_zero(self):
        legs = [
            {"depart": 0, "arrive": 100},
            {"depart": 120, "arrive": 150},
            {"depart": 151, "arrive": 200},
        ]
        out = propagate_delays(legs, 15, min_turnaround=8)
        self.assertEqual(out, [
            {"depart_delay": 15, "arrive_delay": 15},
            {"depart_delay": 3, "arrive_delay": 3},
            {"depart_delay": 10, "arrive_delay": 10},
        ])

    def test_zero_turnaround_and_empty(self):
        self.assertEqual(propagate_delays([], 5), [])
        legs = [{"depart": 0, "arrive": 10}, {"depart": 10, "arrive": 20}]
        self.assertEqual(propagate_delays(legs, 4, 0), [
            {"depart_delay": 4, "arrive_delay": 4},
            {"depart_delay": 4, "arrive_delay": 4},
        ])

    def test_non_mutation_and_validation(self):
        legs = [{"depart": 0, "arrive": 10}]
        snapshot = [dict(x) for x in legs]
        propagate_delays(legs, 2)
        self.assertEqual(legs, snapshot)
        for args in [
            ([], -1), ([], True), ([], 0, -1), ([], 0, True),
            ([{"depart": 10, "arrive": 5}], 0),
            ([{"depart": True, "arrive": 5}], 0),
        ]:
            with self.assertRaises(ValueError):
                propagate_delays(*args)
''')

# feature-06 solar: net metering monthly settlement
add('C', 'feature-06', 'Solar Net Metering Credit Rollover',
r'''Implement `settle_net_metering(imports, exports, rate_cents, standing_cents=0)` in `app/net_metering.py`.

Contract:
- `imports` and `exports` are sequences of non-negative int monthly kWh values (bool rejected),
  of equal length (mismatch raises `ValueError`).
- `rate_cents` and `standing_cents` are non-negative ints (bool rejected).
- Process months in order, tracking `rollover` credit cents starting at 0:
  1. `charge = imports[i] * rate_cents + standing_cents`
  2. `available_credit = rollover + exports[i] * rate_cents`
  3. `credit_applied = min(available_credit, charge)`
  4. `net_due = charge - credit_applied`
  5. `rollover = available_credit - credit_applied`
- Return a list of dicts per month with keys `charge`, `credit_applied`, `net_due`, `rollover`
  (all int cents). Empty lists return `[]`. Unused export credit rolls forward indefinitely and is
  never paid out as cash.
- Do not mutate inputs.''',
'net_metering',
r'''def settle_net_metering(imports, exports, rate_cents, standing_cents=0):
    """Settle monthly solar net-metering credits with rollover."""
    raise NotImplementedError("settle_net_metering is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def settle_net_metering(imports, exports, rate_cents, standing_cents=0):
    if not _is_int(rate_cents) or rate_cents < 0:
        raise ValueError("rate_cents must be a non-negative int")
    if not _is_int(standing_cents) or standing_cents < 0:
        raise ValueError("standing_cents must be a non-negative int")
    if not isinstance(imports, (list, tuple)) or not isinstance(exports, (list, tuple)):
        raise ValueError("imports and exports must be sequences")
    if len(imports) != len(exports):
        raise ValueError("imports and exports must have equal length")
    for value in list(imports) + list(exports):
        if not _is_int(value) or value < 0:
            raise ValueError("energy values must be non-negative ints")
    rollover = 0
    result = []
    for imported, exported in zip(imports, exports):
        charge = imported * rate_cents + standing_cents
        available = rollover + exported * rate_cents
        applied = min(available, charge)
        net_due = charge - applied
        rollover = available - applied
        result.append({
            "charge": charge,
            "credit_applied": applied,
            "net_due": net_due,
            "rollover": rollover,
        })
    return result
''',
r'''import unittest
from app.net_metering import settle_net_metering


class TestNetMetering(unittest.TestCase):
    def test_credit_rolls_forward(self):
        out = settle_net_metering([100, 200], [150, 50], rate_cents=10, standing_cents=100)
        self.assertEqual(out[0], {"charge": 1100, "credit_applied": 1100, "net_due": 0, "rollover": 400})
        self.assertEqual(out[1], {"charge": 2100, "credit_applied": 900, "net_due": 1200, "rollover": 0})

    def test_empty_lists(self):
        self.assertEqual(settle_net_metering([], [], 20), [])

    def test_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            settle_net_metering([1], [1, 2], 10)
''',
r'''from app.net_metering import settle_net_metering


class TestNetMeteringHidden(unittest.TestCase):
    def test_zero_rate_and_built_up_rollover(self):
        out = settle_net_metering([0, 0, 10], [5, 5, 0], 0, standing_cents=7)
        self.assertEqual([row["net_due"] for row in out], [7, 7, 7])
        out2 = settle_net_metering([0, 100], [20, 0], 5, standing_cents=0)
        self.assertEqual(out2[0]["rollover"], 100)
        self.assertEqual(out2[1]["net_due"], 400)
        self.assertEqual(out2[1]["rollover"], 0)

    def test_non_mutation(self):
        imports = [1, 2]
        exports = [0, 1]
        snapshot = (list(imports), list(exports))
        settle_net_metering(imports, exports, 10)
        self.assertEqual((imports, exports), snapshot)

    def test_validation(self):
        cases = [
            ([-1], [0], 10, 0), ([1], [0], -1, 0), ([1], [0], 10, True),
            ([True], [0], 10, 0), ([1], [False], 10, 0), ([1, 2], [0], 10, 0),
        ]
        for args in cases:
            with self.assertRaises(ValueError):
                settle_net_metering(*args)
''')

# feature-07 warehouse: replenishment with case packs
add('C', 'feature-07', 'Warehouse Replenishment Plan with Case Packs',
r'''Implement `plan_replenishment(items)` in `app/replenishment.py`.

Contract:
- `items` is a sequence of dicts `{"sku": str, "on_hand": int, "picked": int, "min_qty": int, "pack_size": int}`.
  * `sku` non-empty unique string; `on_hand`, `picked`, `min_qty` are non-negative ints;
    `pack_size` is a positive int. Bool rejected for all ints.
  * Any invalid input raises `ValueError`.
- For each sku compute `projected = on_hand - picked`.
  * If `projected >= min_qty`: order 0.
  * Else `needed = min_qty - projected`; order the smallest multiple of `pack_size` that is
    `>= needed`, i.e. `ceil(needed / pack_size) * pack_size`.
- Return a dict mapping every input sku to its integer order quantity (including zeros).
  Empty items -> `{}`. Do not mutate inputs.''',
'replenishment',
r'''def plan_replenishment(items):
    """Plan replenishment order quantities rounded up to case packs."""
    raise NotImplementedError("plan_replenishment is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def plan_replenishment(items):
    if not isinstance(items, (list, tuple)):
        raise ValueError("items must be a sequence")
    seen = set()
    result = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each item must be a dict")
        sku = item.get("sku")
        if not isinstance(sku, str) or not sku:
            raise ValueError("sku must be a non-empty string")
        if sku in seen:
            raise ValueError("duplicate sku: " + sku)
        seen.add(sku)
        values = {}
        for field in ("on_hand", "picked", "min_qty"):
            value = item.get(field)
            if not _is_int(value) or value < 0:
                raise ValueError(field + " must be a non-negative int")
            values[field] = value
        pack_size = item.get("pack_size")
        if not _is_int(pack_size) or pack_size <= 0:
            raise ValueError("pack_size must be a positive int")
        projected = values["on_hand"] - values["picked"]
        if projected >= values["min_qty"]:
            order_qty = 0
        else:
            needed = values["min_qty"] - projected
            packs = (needed + pack_size - 1) // pack_size
            order_qty = packs * pack_size
        result[sku] = order_qty
    return result
''',
r'''import unittest
from app.replenishment import plan_replenishment


class TestReplenishment(unittest.TestCase):
    def test_orders_and_rounds_up_to_pack(self):
        items = [
            {"sku": "A", "on_hand": 20, "picked": 5, "min_qty": 10, "pack_size": 6},
            {"sku": "B", "on_hand": 10, "picked": 2, "min_qty": 10, "pack_size": 4},
        ]
        self.assertEqual(plan_replenishment(items), {"A": 0, "B": 4})

    def test_shortage_and_pack_multiple(self):
        items = [{"sku": "A", "on_hand": 3, "picked": 5, "min_qty": 10, "pack_size": 6}]
        self.assertEqual(plan_replenishment(items), {"A": 12})

    def test_zero_pack_rejected(self):
        with self.assertRaises(ValueError):
            plan_replenishment([{"sku": "A", "on_hand": 1, "picked": 0, "min_qty": 1, "pack_size": 0}])
''',
r'''from app.replenishment import plan_replenishment


class TestReplenishmentHidden(unittest.TestCase):
    def test_exact_threshold_and_exact_multiple(self):
        items = [
            {"sku": "eq", "on_hand": 10, "picked": 3, "min_qty": 7, "pack_size": 5},
            {"sku": "mul", "on_hand": 0, "picked": 0, "min_qty": 10, "pack_size": 5},
        ]
        self.assertEqual(plan_replenishment(items), {"eq": 0, "mul": 10})

    def test_empty_and_non_mutation(self):
        self.assertEqual(plan_replenishment([]), {})
        items = [{"sku": "A", "on_hand": 1, "picked": 0, "min_qty": 2, "pack_size": 3}]
        snapshot = [dict(x) for x in items]
        plan_replenishment(items)
        self.assertEqual(items, snapshot)

    def test_validation(self):
        base = {"sku": "A", "on_hand": 1, "picked": 0, "min_qty": 1, "pack_size": 1}
        bad = [
            [dict(base, sku="")],
            [base, dict(base)],
            [dict(base, on_hand=-1)],
            [dict(base, picked=True)],
            [dict(base, min_qty=-1)],
            [dict(base, pack_size=0)],
            [dict(base, pack_size=False)],
        ]
        for items in bad:
            with self.assertRaises(ValueError):
                plan_replenishment(items)
''')

# feature-08 campus: greedy room booking
add('C', 'feature-08', 'Campus Room Booking Allocation',
r'''Implement `book_rooms(requests, rooms)` in `app/room_booking.py`.

Contract:
- `rooms` is a sequence of dicts `{"room": str, "capacity": int}`: non-empty unique room names,
  positive int capacities (bool rejected).
- `requests` is a sequence of dicts `{"id": str, "start": int, "end": int, "size": int}`:
  non-empty unique ids, ints (bool rejected), `start < end`, positive `size`.
  Any invalid input raises `ValueError`.
- Process requests sorted by `(start, end, id)` ascending. A room is available for a request if
  its capacity >= `size` and none of its already-assigned intervals overlaps
  (`a_start < b_end and a_end > b_start`; touching endpoints do NOT overlap).
- Assign the available room with smallest capacity, breaking ties by room name ascending. If no
  room is available, assign `None`.
- Return a dict mapping every request id to the assigned room name or `None`.
- Do not mutate inputs.''',
'room_booking',
r'''def book_rooms(requests, rooms):
    """Assign rooms to requests greedily."""
    raise NotImplementedError("book_rooms is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def book_rooms(requests, rooms):
    if not isinstance(rooms, (list, tuple)):
        raise ValueError("rooms must be a sequence")
    room_list = []
    seen_rooms = set()
    for room in rooms:
        if not isinstance(room, dict):
            raise ValueError("each room must be a dict")
        name = room.get("room")
        capacity = room.get("capacity")
        if not isinstance(name, str) or not name:
            raise ValueError("room name must be a non-empty string")
        if name in seen_rooms:
            raise ValueError("duplicate room: " + name)
        seen_rooms.add(name)
        if not _is_int(capacity) or capacity <= 0:
            raise ValueError("capacity must be a positive int")
        room_list.append((name, capacity))
    room_list.sort(key=lambda row: (row[1], row[0]))
    if not isinstance(requests, (list, tuple)):
        raise ValueError("requests must be a sequence")
    cleaned = []
    seen_ids = set()
    for req in requests:
        if not isinstance(req, dict):
            raise ValueError("each request must be a dict")
        rid = req.get("id")
        start = req.get("start")
        end = req.get("end")
        size = req.get("size")
        if not isinstance(rid, str) or not rid:
            raise ValueError("request id must be a non-empty string")
        if rid in seen_ids:
            raise ValueError("duplicate request id: " + rid)
        seen_ids.add(rid)
        if not _is_int(start) or not _is_int(end) or start >= end:
            raise ValueError("start and end must be ints with start < end")
        if not _is_int(size) or size <= 0:
            raise ValueError("size must be a positive int")
        cleaned.append((start, end, rid, size))
    cleaned.sort(key=lambda row: (row[0], row[1], row[2]))
    bookings = {name: [] for name, _ in room_list}
    result = {}
    for start, end, rid, size in cleaned:
        chosen = None
        for name, capacity in room_list:
            if capacity < size:
                continue
            if any(start < b_end and end > b_start for b_start, b_end in bookings[name]):
                continue
            chosen = name
            break
        result[rid] = chosen
        if chosen is not None:
            bookings[chosen].append((start, end))
    return result
''',
r'''import unittest
from app.room_booking import book_rooms


class TestRoomBooking(unittest.TestCase):
    def test_smallest_room_and_conflict_reassignment(self):
        rooms = [{"room": "big", "capacity": 50}, {"room": "small", "capacity": 10}]
        requests = [
            {"id": "r1", "start": 0, "end": 10, "size": 5},
            {"id": "r2", "start": 5, "end": 15, "size": 5},
            {"id": "r3", "start": 5, "end": 15, "size": 30},
        ]
        self.assertEqual(book_rooms(requests, rooms), {"r1": "small", "r2": "big", "r3": None})

    def test_touching_intervals_allowed(self):
        rooms = [{"room": "a", "capacity": 5}]
        requests = [
            {"id": "r1", "start": 0, "end": 10, "size": 2},
            {"id": "r2", "start": 10, "end": 20, "size": 2},
        ]
        self.assertEqual(book_rooms(requests, rooms), {"r1": "a", "r2": "a"})

    def test_invalid_interval_rejected(self):
        with self.assertRaises(ValueError):
            book_rooms([{"id": "x", "start": 5, "end": 5, "size": 1}], [])
''',
r'''from app.room_booking import book_rooms


class TestRoomBookingHidden(unittest.TestCase):
    def test_processing_order_and_room_tie(self):
        rooms = [{"room": "b", "capacity": 10}, {"room": "a", "capacity": 10}]
        requests = [
            {"id": "late", "start": 5, "end": 10, "size": 2},
            {"id": "early", "start": 0, "end": 6, "size": 2},
        ]
        out = book_rooms(requests, rooms)
        self.assertEqual(out, {"early": "a", "late": "b"})

    def test_empty_inputs_and_no_rooms(self):
        self.assertEqual(book_rooms([], []), {})
        reqs = [{"id": "x", "start": 0, "end": 1, "size": 1}]
        self.assertEqual(book_rooms(reqs, []), {"x": None})

    def test_validation_and_non_mutation(self):
        rooms = [{"room": "a", "capacity": 5}]
        requests = [{"id": "x", "start": 0, "end": 1, "size": 1}]
        snaps = ([dict(r) for r in rooms], [dict(r) for r in requests])
        book_rooms(requests, rooms)
        self.assertEqual((rooms, requests), snaps)
        bad_calls = [
            (requests, [{"room": "", "capacity": 1}]),
            (requests, [{"room": "a", "capacity": 0}]),
            (requests, [{"room": "a", "capacity": 1}, {"room": "a", "capacity": 2}]),
            ([{"id": "x", "start": 1, "end": 0, "size": 1}], rooms),
            ([{"id": "x", "start": 0, "end": 1, "size": 0}], rooms),
            ([{"id": "x", "start": 0, "end": 1, "size": True}], rooms),
            ([{"id": "x", "start": 0, "end": 1, "size": 1},
              {"id": "x", "start": 2, "end": 3, "size": 1}], rooms),
        ]
        for bad_req, bad_rooms in bad_calls:
            with self.assertRaises(ValueError):
                book_rooms(bad_req, bad_rooms)
''')

# task2-feature-csvstats insurance: grouped aggregates
add('C', 'task2-feature-csvstats', 'Insurance Claims CSV Grouped Aggregates',
r'''Implement `aggregate_csv(text, group_by, metrics)` in `app/csvstats.py`.

Contract:
- Parse `text` as CSV with a header row and comma separator using the csv module.
  * Empty/whitespace-only text, empty/duplicate stripped header names, or any data row whose
    field count differs from the header raises `ValueError`.
  * Rows with all empty/whitespace cells are skipped. Strip every cell.
  * Cells exactly equal (after strip) to `""`, `"NA"`, or `"null"` are missing.
- `group_by` must be a column name in the header. `metrics` is a sequence of `(column, op)`
  2-element lists/tuples where `column` is a header name and `op` is one of
  `"sum"`, `"mean"`, `"min"`, `"max"`, `"count"`. Invalid arguments raise `ValueError`.
- Skip data rows whose `group_by` cell is missing.
- For each remaining group (the stripped group value string), return a dict keyed by
  `f"{column}:{op}"`:
  * `count` counts non-missing cells in that column (regardless of type).
  * `sum`, `mean`, `min`, `max` ignore missing cells and require every non-missing cell to parse
    as a finite Decimal number (else `ValueError`). If there are no non-missing numeric values,
    the result is `None`.
  * Numeric results are floats; `mean` is rounded to 2 decimals with ROUND_HALF_UP.
- Return `{group_value: {metric_key: value}}`. With no retained rows return `{}`.''',
'csvstats',
r'''def aggregate_csv(text, group_by, metrics):
    """Aggregate CSV rows by a group column and numeric metrics."""
    raise NotImplementedError("aggregate_csv is not implemented")
''',
r'''import csv
import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


MISSING = ("", "NA", "null")
OPS = ("sum", "mean", "min", "max", "count")


def _parse_rows(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty CSV text")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty CSV text")
    header = [cell.strip() for cell in rows[0]]
    if not header or any(not name for name in header) or len(set(header)) != len(header):
        raise ValueError("invalid header")
    data = []
    for row in rows[1:]:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError("malformed row width")
        data.append([cell.strip() for cell in row])
    return header, data


def _finite_decimal(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("non-numeric value: " + raw)
    if not value.is_finite():
        raise ValueError("non-finite value: " + raw)
    return value


def aggregate_csv(text, group_by, metrics):
    header, data = _parse_rows(text)
    if not isinstance(group_by, str) or group_by not in header:
        raise ValueError("unknown group_by column")
    if not isinstance(metrics, (list, tuple)):
        raise ValueError("metrics must be a sequence")
    parsed_metrics = []
    for metric in metrics:
        if not isinstance(metric, (list, tuple)) or len(metric) != 2:
            raise ValueError("each metric must be (column, op)")
        column, op = metric
        if not isinstance(column, str) or column not in header:
            raise ValueError("unknown metric column")
        if op not in OPS:
            raise ValueError("unknown metric op: " + str(op))
        parsed_metrics.append((column, op))
    index = {name: i for i, name in enumerate(header)}
    groups = {}
    for row in data:
        group = row[index[group_by]]
        if group in MISSING:
            continue
        groups.setdefault(group, []).append(row)
    result = {}
    for group, rows in groups.items():
        values_out = {}
        for column, op in parsed_metrics:
            cells = [row[index[column]] for row in rows]
            present = [cell for cell in cells if cell not in MISSING]
            key = f"{column}:{op}"
            if op == "count":
                values_out[key] = len(present)
                continue
            if not present:
                values_out[key] = None
                continue
            decimals = [_finite_decimal(cell) for cell in present]
            if op == "sum":
                values_out[key] = float(sum(decimals, Decimal("0")))
            elif op == "min":
                values_out[key] = float(min(decimals))
            elif op == "max":
                values_out[key] = float(max(decimals))
            else:
                total = sum(decimals, Decimal("0"))
                mean = (total / Decimal(len(decimals))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                values_out[key] = float(mean)
        result[group] = values_out
    return result
''',
r'''import unittest
from app.csvstats import aggregate_csv


class TestAggregateCsv(unittest.TestCase):
    def test_grouped_sum_count_and_mean(self):
        text = """region,claim,status,n
north,100,open,1
north,50,closed,2
south,25,open,3
north,NA,open,4
"""
        out = aggregate_csv(text, "region", [("claim", "sum"), ("claim", "count"), ("n", "mean")])
        self.assertEqual(out["north"]["claim:sum"], 150.0)
        self.assertEqual(out["north"]["claim:count"], 2)
        self.assertEqual(out["north"]["n:mean"], 2.33)
        self.assertEqual(out["south"]["n:mean"], 3.0)

    def test_missing_group_skipped(self):
        text = """g,v
A,1
,2
NA,3
"""
        out = aggregate_csv(text, "g", [("v", "sum")])
        self.assertEqual(out, {"A": {"v:sum": 1.0}})

    def test_unknown_column_rejected(self):
        with self.assertRaises(ValueError):
            aggregate_csv("a\n1\n", "a", [("b", "sum")])
''',
r'''from app.csvstats import aggregate_csv


class TestAggregateCsvHidden(unittest.TestCase):
    def test_all_missing_numeric_is_none_and_count_non_numeric(self):
        text = """g,v,s
A,NA,foo
A,null,bar
"""
        out = aggregate_csv(text, "g", [("v", "sum"), ("v", "max"), ("s", "count")])
        self.assertEqual(out["A"], {"v:sum": None, "v:max": None, "s:count": 2})

    def test_half_up_mean_and_negative_values(self):
        text = """g,v
A,1
A,1
A,2
A,-1
"""
        out = aggregate_csv(text, "g", [("v", "mean"), ("v", "min"), ("v", "max")])
        # sum=3, n=4 -> 0.75 exactly
        self.assertEqual(out["A"], {"v:mean": 0.75, "v:min": -1.0, "v:max": 2.0})
        text2 = """g,v
A,0.125
"""
        self.assertEqual(aggregate_csv(text2, "g", [("v", "mean")])["A"]["v:mean"], 0.13)

    def test_non_numeric_numeric_op_rejected(self):
        text = """g,v
A,1
A,oops
"""
        with self.assertRaises(ValueError):
            aggregate_csv(text, "g", [("v", "sum")])
        with self.assertRaises(ValueError):
            aggregate_csv(text, "g", [("v", "median")])

    def test_header_and_row_errors_and_empty(self):
        for text in ["", "   ", "g,g\n1,2\n", "g,v\nA,1,2\n"]:
            with self.assertRaises(ValueError):
                aggregate_csv(text, "g", [("v", "sum")])
        self.assertEqual(aggregate_csv("g,v\n\n  \n", "g", [("v", "sum")]), {})
        with self.assertRaises(ValueError):
            aggregate_csv("g,v\n1,2\n", "nope", [("v", "sum")])
''')

# --------------------------- BANK D ---------------------------
# feature-02 retail: returns processing with restock fee
add('D', 'feature-02', 'Retail Return Refund Processing',
r'''Implement `process_return(order_items, return_items, restock_fee_bps=0)` in `app/returns.py`.

Contract:
- `order_items` is a sequence of dicts `{"sku": str, "qty": int, "price_cents": int}`:
  non-empty unique sku, positive int qty, non-negative int price_cents (bool rejected).
- `return_items` is a sequence of dicts `{"sku": str, "qty": int, "reason": str}`:
  non-empty unique sku, positive int qty, reason in `{"unopened", "opened", "damaged"}`.
  Every returned sku must exist in `order_items` and its return qty must be <= ordered qty.
  `restock_fee_bps` is an int in 0..10000 (bool rejected). Invalid input raises `ValueError`.
- Refund for each return is `qty * price_cents`. Restock fee applies only to `opened` items:
  `fee = round_half_up(opened_refund_cents * restock_fee_bps / 10000)` in integer cents
  (add 5000 then floor-divide by 10000).
- `restockable_qty` is the total returned qty whose reason is not `damaged`.
- Return a dict `{"refund_cents": int, "restock_fee_cents": int, "net_refund_cents": int,
  "restockable_qty": int}` where `net_refund_cents = refund_cents - restock_fee_cents`.
  Empty returns produce all zeros. Do not mutate inputs.''',
'returns',
r'''def process_return(order_items, return_items, restock_fee_bps=0):
    """Compute refund, restock fee, and restockable quantity for a retail return."""
    raise NotImplementedError("process_return is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def process_return(order_items, return_items, restock_fee_bps=0):
    if not _is_int(restock_fee_bps) or not 0 <= restock_fee_bps <= 10000:
        raise ValueError("restock_fee_bps must be an int in 0..10000")
    if not isinstance(order_items, (list, tuple)):
        raise ValueError("order_items must be a sequence")
    orders = {}
    for item in order_items:
        if not isinstance(item, dict):
            raise ValueError("each order item must be a dict")
        sku = item.get("sku")
        qty = item.get("qty")
        price = item.get("price_cents")
        if not isinstance(sku, str) or not sku or sku in orders:
            raise ValueError("invalid or duplicate sku")
        if not _is_int(qty) or qty <= 0:
            raise ValueError("qty must be a positive int")
        if not _is_int(price) or price < 0:
            raise ValueError("price_cents must be a non-negative int")
        orders[sku] = (qty, price)
    if not isinstance(return_items, (list, tuple)):
        raise ValueError("return_items must be a sequence")
    seen_returns = set()
    refund = 0
    opened_refund = 0
    restockable = 0
    for item in return_items:
        if not isinstance(item, dict):
            raise ValueError("each return item must be a dict")
        sku = item.get("sku")
        qty = item.get("qty")
        reason = item.get("reason")
        if not isinstance(sku, str) or not sku or sku in seen_returns:
            raise ValueError("invalid or duplicate return sku")
        seen_returns.add(sku)
        if not _is_int(qty) or qty <= 0:
            raise ValueError("return qty must be a positive int")
        if reason not in ("unopened", "opened", "damaged"):
            raise ValueError("invalid return reason")
        if sku not in orders:
            raise ValueError("unknown sku: " + sku)
        ordered_qty, price = orders[sku]
        if qty > ordered_qty:
            raise ValueError("return qty exceeds ordered qty")
        amount = qty * price
        refund += amount
        if reason == "opened":
            opened_refund += amount
        if reason != "damaged":
            restockable += qty
    fee = (opened_refund * restock_fee_bps + 5000) // 10000
    return {
        "refund_cents": refund,
        "restock_fee_cents": fee,
        "net_refund_cents": refund - fee,
        "restockable_qty": restockable,
    }
''',
r'''import unittest
from app.returns import process_return


class TestReturns(unittest.TestCase):
    def test_refund_fee_and_restockable(self):
        orders = [{"sku": "A", "qty": 2, "price_cents": 1000}, {"sku": "B", "qty": 1, "price_cents": 500}]
        returns = [
            {"sku": "A", "qty": 1, "reason": "opened"},
            {"sku": "B", "qty": 1, "reason": "damaged"},
        ]
        self.assertEqual(process_return(orders, returns, 1000), {
            "refund_cents": 1500, "restock_fee_cents": 100,
            "net_refund_cents": 1400, "restockable_qty": 1,
        })

    def test_empty_returns(self):
        self.assertEqual(process_return([], []), {
            "refund_cents": 0, "restock_fee_cents": 0,
            "net_refund_cents": 0, "restockable_qty": 0,
        })

    def test_return_too_many_rejected(self):
        orders = [{"sku": "A", "qty": 1, "price_cents": 100}]
        with self.assertRaises(ValueError):
            process_return(orders, [{"sku": "A", "qty": 2, "reason": "opened"}])
''',
r'''from app.returns import process_return


class TestReturnsHidden(unittest.TestCase):
    def test_half_up_fee_rounding(self):
        orders = [{"sku": "A", "qty": 1, "price_cents": 1}]
        returns = [{"sku": "A", "qty": 1, "reason": "opened"}]
        # 1 * 5000 / 10000 = 0.5 -> 1
        self.assertEqual(process_return(orders, returns, 5000)["restock_fee_cents"], 1)
        self.assertEqual(process_return(orders, returns, 4999)["restock_fee_cents"], 0)

    def test_zero_fee_and_multiple_qty(self):
        orders = [{"sku": "A", "qty": 3, "price_cents": 333}]
        returns = [{"sku": "A", "qty": 2, "reason": "unopened"}]
        out = process_return(orders, returns, 2500)
        self.assertEqual(out, {"refund_cents": 666, "restock_fee_cents": 0,
                               "net_refund_cents": 666, "restockable_qty": 2})

    def test_validation_and_non_mutation(self):
        orders = [{"sku": "A", "qty": 2, "price_cents": 100}]
        returns = [{"sku": "A", "qty": 1, "reason": "opened"}]
        snap = ([dict(x) for x in orders], [dict(x) for x in returns])
        process_return(orders, returns, 1000)
        self.assertEqual((orders, returns), snap)
        bad = [
            (orders, [{"sku": "Z", "qty": 1, "reason": "opened"}], 0),
            (orders, [{"sku": "A", "qty": 1, "reason": "lost"}], 0),
            (orders, [{"sku": "A", "qty": 1, "reason": "opened"},
                      {"sku": "A", "qty": 1, "reason": "opened"}], 0),
            (orders, returns, 10001),
            (orders, returns, True),
            (orders, [{"sku": "A", "qty": True, "reason": "opened"}], 0),
            ([{"sku": "A", "qty": 0, "price_cents": 1}], [], 0),
        ]
        for o, r, bps in bad:
            with self.assertRaises(ValueError):
                process_return(o, r, bps)
''')

# feature-03 pharmacy: prescription interaction alerts
add('D', 'feature-03', 'Pharmacy Prescription Interaction Alerts',
r'''Implement `check_prescriptions(prescriptions, rules)` in `app/interactions.py`.

Contract:
- `prescriptions` is a sequence of dicts `{"patient": str, "drug": str}` with non-empty strings.
  A duplicate `(patient, drug)` pair raises `ValueError`; a patient may have several drugs.
- `rules` is a sequence of dicts `{"a": str, "b": str, "severity": str}`:
  non-empty drug strings with `a != b`, severity in `{"minor", "major"}`. Rules are unordered
  pairs: duplicate rules for the same `{a, b}` pair (including `(a, b)` plus `(b, a)`) raise
  `ValueError`. Invalid input raises `ValueError`.
- For each patient, emit one alert for every rule whose two drugs are both prescribed to that
  patient: `{"patient": patient, "drugs": sorted_pair_list, "severity": severity}` where
  `sorted_pair_list` is `[min(a, b), max(a, b)]` lexicographically sorted as a list of 2 strings.
- Return alerts sorted by `(patient, drugs[0], drugs[1])` ascending. No alerts -> `[]`.
- Do not mutate inputs.''',
'interactions',
r'''def check_prescriptions(prescriptions, rules):
    """Return interaction alerts for a list of prescriptions and rules."""
    raise NotImplementedError("check_prescriptions is not implemented")
''',
r'''def check_prescriptions(prescriptions, rules):
    if not isinstance(prescriptions, (list, tuple)) or not isinstance(rules, (list, tuple)):
        raise ValueError("prescriptions and rules must be sequences")
    by_patient = {}
    seen_pairs = set()
    for item in prescriptions:
        if not isinstance(item, dict):
            raise ValueError("each prescription must be a dict")
        patient = item.get("patient")
        drug = item.get("drug")
        if not isinstance(patient, str) or not patient:
            raise ValueError("patient must be a non-empty string")
        if not isinstance(drug, str) or not drug:
            raise ValueError("drug must be a non-empty string")
        key = (patient, drug)
        if key in seen_pairs:
            raise ValueError("duplicate prescription")
        seen_pairs.add(key)
        by_patient.setdefault(patient, set()).add(drug)
    parsed_rules = []
    seen_rule_pairs = set()
    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError("each rule must be a dict")
        a = rule.get("a")
        b = rule.get("b")
        severity = rule.get("severity")
        if not isinstance(a, str) or not a or not isinstance(b, str) or not b:
            raise ValueError("rule drugs must be non-empty strings")
        if a == b:
            raise ValueError("rule drugs must differ")
        if severity not in ("minor", "major"):
            raise ValueError("invalid severity")
        pair = tuple(sorted((a, b)))
        if pair in seen_rule_pairs:
            raise ValueError("duplicate rule pair")
        seen_rule_pairs.add(pair)
        parsed_rules.append((pair, severity))
    alerts = []
    for patient, drugs in by_patient.items():
        for pair, severity in parsed_rules:
            if pair[0] in drugs and pair[1] in drugs:
                alerts.append({"patient": patient, "drugs": [pair[0], pair[1]], "severity": severity})
    alerts.sort(key=lambda row: (row["patient"], row["drugs"][0], row["drugs"][1]))
    return alerts
''',
r'''import unittest
from app.interactions import check_prescriptions


class TestInteractions(unittest.TestCase):
    def test_alerts_and_sorted_pair(self):
        prescriptions = [
            {"patient": "p1", "drug": "Warfarin"},
            {"patient": "p1", "drug": "Aspirin"},
        ]
        rules = [{"a": "Warfarin", "b": "Aspirin", "severity": "major"}]
        self.assertEqual(check_prescriptions(prescriptions, rules), [
            {"patient": "p1", "drugs": ["Aspirin", "Warfarin"], "severity": "major"},
        ])

    def test_no_interaction(self):
        prescriptions = [{"patient": "p1", "drug": "A"}]
        rules = [{"a": "A", "b": "B", "severity": "minor"}]
        self.assertEqual(check_prescriptions(prescriptions, rules), [])

    def test_duplicate_prescription_rejected(self):
        with self.assertRaises(ValueError):
            check_prescriptions([{"patient": "p", "drug": "A"}, {"patient": "p", "drug": "A"}], [])
''',
r'''from app.interactions import check_prescriptions


class TestInteractionsHidden(unittest.TestCase):
    def test_reverse_rule_and_three_drug_patient(self):
        prescriptions = [
            {"patient": "z", "drug": "C"}, {"patient": "z", "drug": "A"}, {"patient": "z", "drug": "B"},
            {"patient": "a", "drug": "B"}, {"patient": "a", "drug": "A"},
        ]
        rules = [
            {"a": "C", "b": "A", "severity": "minor"},
            {"a": "B", "b": "A", "severity": "major"},
        ]
        self.assertEqual(check_prescriptions(prescriptions, rules), [
            {"patient": "a", "drugs": ["A", "B"], "severity": "major"},
            {"patient": "z", "drugs": ["A", "B"], "severity": "major"},
            {"patient": "z", "drugs": ["A", "C"], "severity": "minor"},
        ])

    def test_rule_validation(self):
        prescriptions = [{"patient": "p", "drug": "A"}, {"patient": "p", "drug": "B"}]
        bad_rules = [
            [{"a": "A", "b": "A", "severity": "major"}],
            [{"a": "A", "b": "B", "severity": "severe"}],
            [{"a": "A", "b": "B", "severity": "major"},
             {"a": "B", "b": "A", "severity": "minor"}],
            [{"a": "", "b": "B", "severity": "major"}],
        ]
        for rules in bad_rules:
            with self.assertRaises(ValueError):
                check_prescriptions(prescriptions, rules)

    def test_non_mutation_and_empty(self):
        prescriptions = [{"patient": "p", "drug": "A"}, {"patient": "p", "drug": "B"}]
        rules = [{"a": "A", "b": "B", "severity": "minor"}]
        snap = ([dict(x) for x in prescriptions], [dict(x) for x in rules])
        check_prescriptions(prescriptions, rules)
        self.assertEqual((prescriptions, rules), snap)
        self.assertEqual(check_prescriptions([], rules), [])
''')

# feature-04 archive: retention and legal holds
add('D', 'feature-04', 'Archive Retention and Legal Hold Disposition',
r'''Implement `plan_disposition(records, policy, as_of)` in `app/retention.py`.

Contract:
- `policy` is a dict `{series: retention_years}`: non-empty series names, positive int years
  (bool rejected). `records` is a sequence of dicts
  `{"id": str, "series": str, "created": "YYYY-MM-DD", "legal_hold": bool (optional)}`.
  * Unique non-empty ids; series must exist in `policy`; `created` and `as_of` valid ISO dates.
  * If present, `legal_hold` must be a bool; default False.
  * Invalid input raises `ValueError`.
- `destroy_after` is `created` plus `retention_years` calendar years. If the resulting year has no
  Feb 29, clamp Feb 29 to Feb 28 (use date.replace year semantics).
- Status precedence: `legal_hold is True` -> `"hold"`; else if `as_of >= destroy_after` ->
  `"destroy"`; else `"keep"`.
- Return `{id: {"destroy_after": ISO_date_string, "status": status}}` for all records.
- Do not mutate inputs.''',
'retention',
r'''def plan_disposition(records, policy, as_of):
    """Plan archive disposition for records under retention policy."""
    raise NotImplementedError("plan_disposition is not implemented")
''',
r'''from datetime import date


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(field + " must be an ISO date string")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid " + field + ": " + value)


def _add_years(day, years):
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def plan_disposition(records, policy, as_of):
    if not isinstance(policy, dict):
        raise ValueError("policy must be a dict")
    parsed_policy = {}
    for series, years in policy.items():
        if not isinstance(series, str) or not series:
            raise ValueError("series name must be a non-empty string")
        if not _is_int(years) or years <= 0:
            raise ValueError("retention years must be positive ints")
        parsed_policy[series] = years
    today = _parse_date(as_of, "as_of")
    if not isinstance(records, (list, tuple)):
        raise ValueError("records must be a sequence")
    seen = set()
    cleaned = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each record must be a dict")
        rid = record.get("id")
        series = record.get("series")
        created = _parse_date(record.get("created"), "created")
        legal_hold = record.get("legal_hold", False)
        if not isinstance(rid, str) or not rid or rid in seen:
            raise ValueError("invalid or duplicate record id")
        seen.add(rid)
        if not isinstance(series, str) or series not in parsed_policy:
            raise ValueError("unknown series")
        if not isinstance(legal_hold, bool):
            raise ValueError("legal_hold must be a bool")
        cleaned.append((rid, series, created, legal_hold))
    result = {}
    for rid, series, created, legal_hold in cleaned:
        destroy_after = _add_years(created, parsed_policy[series])
        if legal_hold:
            status = "hold"
        elif today >= destroy_after:
            status = "destroy"
        else:
            status = "keep"
        result[rid] = {"destroy_after": destroy_after.isoformat(), "status": status}
    return result
''',
r'''import unittest
from app.retention import plan_disposition


class TestRetention(unittest.TestCase):
    def test_keep_destroy_and_hold(self):
        policy = {"invoice": 5}
        records = [
            {"id": "r1", "series": "invoice", "created": "2020-01-01"},
            {"id": "r2", "series": "invoice", "created": "2023-01-01"},
            {"id": "r3", "series": "invoice", "created": "2018-01-01", "legal_hold": True},
        ]
        out = plan_disposition(records, policy, "2026-01-01")
        self.assertEqual(out["r1"], {"destroy_after": "2025-01-01", "status": "destroy"})
        self.assertEqual(out["r2"], {"destroy_after": "2028-01-01", "status": "keep"})
        self.assertEqual(out["r3"], {"destroy_after": "2023-01-01", "status": "hold"})

    def test_unknown_series_rejected(self):
        with self.assertRaises(ValueError):
            plan_disposition([{"id": "r", "series": "x", "created": "2020-01-01"}], {}, "2026-01-01")

    def test_bad_policy_rejected(self):
        with self.assertRaises(ValueError):
            plan_disposition([], {"s": 0}, "2026-01-01")
''',
r'''from app.retention import plan_disposition


class TestRetentionHidden(unittest.TestCase):
    def test_boundary_destroy_and_leap_day_clamp(self):
        policy = {"a": 2}
        records = [
            {"id": "b", "series": "a", "created": "2024-01-01"},
            {"id": "leap", "series": "a", "created": "2024-02-29"},
        ]
        out = plan_disposition(records, policy, "2026-01-01")
        self.assertEqual(out["b"]["status"], "destroy")
        self.assertEqual(out["leap"]["destroy_after"], "2026-02-28")
        self.assertEqual(out["leap"]["status"], "keep")

    def test_hold_overrides_destroy(self):
        out = plan_disposition(
            [{"id": "x", "series": "s", "created": "2000-01-01", "legal_hold": True}],
            {"s": 1}, "2030-01-01")
        self.assertEqual(out["x"]["status"], "hold")

    def test_validation_and_non_mutation(self):
        policy = {"s": 3}
        records = [{"id": "x", "series": "s", "created": "2020-05-05"}]
        snap = ([dict(r) for r in records], dict(policy))
        plan_disposition(records, policy, "2021-01-01")
        self.assertEqual((records, policy), snap)
        bad_calls = [
            ([], {"s": True}, "2021-01-01"),
            ([], {"s": -1}, "2021-01-01"),
            ([{"id": "x", "series": "s", "created": "bad"}], {"s": 1}, "2021-01-01"),
            ([{"id": "x", "series": "s", "created": "2020-01-01", "legal_hold": 1}], {"s": 1}, "2021-01-01"),
            ([{"id": "x", "series": "s", "created": "2020-01-01"},
              {"id": "x", "series": "s", "created": "2020-01-02"}], {"s": 1}, "2021-01-01"),
            ([], {}, "bad-date"),
        ]
        for recs, pol, as_of in bad_calls:
            with self.assertRaises(ValueError):
                plan_disposition(recs, pol, as_of)
''')

# feature-05 shipping: tracking event summary
add('D', 'feature-05', 'Shipping Tracking Event Summarization',
r'''Implement `summarize_tracking(events)` in `app/tracking.py`.

Contract:
- `events` is a non-empty sequence of dicts `{"timestamp": str, "status": str, "location": str}`;
  all three must be non-empty strings, and `timestamp` must parse with `datetime.fromisoformat`.
  Only naive timestamps (no timezone offset, `tzinfo is None`) are accepted. Invalid input or
  empty `events` raises `ValueError`.
- Drop exact duplicate events (same parsed datetime, status, and location).
- Sort remaining events chronologically; for equal timestamps preserve original input order
  (stable). Output canonical timestamps via `datetime.isoformat()`.
- Return a dict:
  * `"first"`: `{"status": ..., "timestamp": canonical_iso}` for the earliest event
  * `"last"`: same shape for the latest event
  * `"statuses"`: list of status strings in chronological order
  * `"duration_seconds"`: int `(last_dt - first_dt).total_seconds()` (0 if one event)
- Do not mutate input events.''',
'tracking',
r'''def summarize_tracking(events):
    """Summarize a shipment tracking event stream."""
    raise NotImplementedError("summarize_tracking is not implemented")
''',
r'''from datetime import datetime


def summarize_tracking(events):
    if not isinstance(events, (list, tuple)) or not events:
        raise ValueError("events must be a non-empty sequence")
    parsed = []
    seen = set()
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("each event must be a dict")
        timestamp = event.get("timestamp")
        status = event.get("status")
        location = event.get("location")
        if not isinstance(timestamp, str) or not timestamp:
            raise ValueError("timestamp must be a non-empty string")
        if not isinstance(status, str) or not status or not isinstance(location, str) or not location:
            raise ValueError("status and location must be non-empty strings")
        try:
            dt = datetime.fromisoformat(timestamp)
        except ValueError:
            raise ValueError("invalid timestamp: " + timestamp)
        if dt.tzinfo is not None:
            raise ValueError("timezone-aware timestamps are not accepted")
        key = (dt, status, location)
        if key in seen:
            continue
        seen.add(key)
        parsed.append((dt, index, status, location))
    parsed.sort(key=lambda row: (row[0], row[1]))
    statuses = [row[2] for row in parsed]
    first_dt, _, first_status, _ = parsed[0]
    last_dt, _, last_status, _ = parsed[-1]
    return {
        "first": {"status": first_status, "timestamp": first_dt.isoformat()},
        "last": {"status": last_status, "timestamp": last_dt.isoformat()},
        "statuses": statuses,
        "duration_seconds": int((last_dt - first_dt).total_seconds()),
    }
''',
r'''import unittest
from app.tracking import summarize_tracking


class TestTracking(unittest.TestCase):
    def test_sorts_events_and_summarizes(self):
        events = [
            {"timestamp": "2026-01-01T12:00:00", "status": "delivered", "location": "door"},
            {"timestamp": "2026-01-01T08:00:00", "status": "picked", "location": "depot"},
            {"timestamp": "2026-01-01T10:00:00", "status": "in_transit", "location": "hub"},
        ]
        out = summarize_tracking(events)
        self.assertEqual(out["first"], {"status": "picked", "timestamp": "2026-01-01T08:00:00"})
        self.assertEqual(out["last"]["status"], "delivered")
        self.assertEqual(out["statuses"], ["picked", "in_transit", "delivered"])
        self.assertEqual(out["duration_seconds"], 4 * 3600)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            summarize_tracking([])

    def test_bad_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            summarize_tracking([{"timestamp": "nope", "status": "x", "location": "y"}])
''',
r'''from app.tracking import summarize_tracking


class TestTrackingHidden(unittest.TestCase):
    def test_exact_duplicates_removed_and_equal_time_stable(self):
        events = [
            {"timestamp": "2026-02-01T00:00:00", "status": "a", "location": "x"},
            {"timestamp": "2026-02-01T00:00:00", "status": "b", "location": "x"},
            {"timestamp": "2026-02-01T00:00:00", "status": "a", "location": "x"},
        ]
        out = summarize_tracking(events)
        self.assertEqual(out["statuses"], ["a", "b"])
        self.assertEqual(out["duration_seconds"], 0)
        self.assertEqual(out["first"]["status"], "a")
        self.assertEqual(out["last"]["status"], "b")

    def test_timezone_rejected_and_non_mutation(self):
        with self.assertRaises(ValueError):
            summarize_tracking([{"timestamp": "2026-01-01T00:00:00+02:00", "status": "a", "location": "x"}])
        events = [{"timestamp": "2026-01-01T00:00:00", "status": "a", "location": "x"}]
        snapshot = [dict(e) for e in events]
        summarize_tracking(events)
        self.assertEqual(events, snapshot)

    def test_validation(self):
        bad = [
            [{"timestamp": "2026-01-01T00:00:00", "status": "", "location": "x"}],
            [{"timestamp": "2026-01-01T00:00:00", "status": "a", "location": ""}],
            [{"timestamp": "", "status": "a", "location": "x"}],
        ]
        for events in bad:
            with self.assertRaises(ValueError):
                summarize_tracking(events)
''')

# feature-06 utility: outage interval merge and stats
add('D', 'feature-06', 'Utility Outage Interval Merge and Statistics',
r'''Implement `summarize_outages(intervals)` in `app/outages.py`.

Contract:
- `intervals` is a sequence of 2-element lists/tuples `(start, end)` with ints (bool rejected)
  and `start < end`, else `ValueError`.
- Sort intervals by `(start, end)` and merge overlapping or touching intervals:
  merge when `next_start <= current_end`. Output merged intervals as `[start, end]` lists.
- Return a dict:
  * `"merged"`: list of merged `[start, end]` lists sorted ascending
  * `"count"`: number of merged intervals
  * `"total_minutes"`: sum of `end - start` over merged intervals
  * `"longest_minutes"`: maximum merged interval length, or 0 if empty
- Empty input returns `{"merged": [], "count": 0, "total_minutes": 0, "longest_minutes": 0}`.
- Do not mutate inputs.''',
'outages',
r'''def summarize_outages(intervals):
    """Merge outage intervals and return summary statistics."""
    raise NotImplementedError("summarize_outages is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def summarize_outages(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError("intervals must be a sequence")
    cleaned = []
    for interval in intervals:
        if not isinstance(interval, (list, tuple)) or len(interval) != 2:
            raise ValueError("each interval must be a 2-element sequence")
        start, end = interval
        if not _is_int(start) or not _is_int(end) or start >= end:
            raise ValueError("interval bounds must be ints with start < end")
        cleaned.append((start, end))
    cleaned.sort(key=lambda row: (row[0], row[1]))
    merged = []
    for start, end in cleaned:
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    total = sum(end - start for start, end in merged)
    longest = max((end - start for start, end in merged), default=0)
    return {
        "merged": [list(row) for row in merged],
        "count": len(merged),
        "total_minutes": total,
        "longest_minutes": longest,
    }
''',
r'''import unittest
from app.outages import summarize_outages


class TestOutages(unittest.TestCase):
    def test_merges_overlap_and_touch(self):
        out = summarize_outages([(10, 20), (20, 30), (5, 12), (100, 110)])
        self.assertEqual(out, {
            "merged": [[5, 30], [100, 110]],
            "count": 2, "total_minutes": 25 + 10, "longest_minutes": 25,
        })

    def test_empty(self):
        self.assertEqual(summarize_outages([]), {
            "merged": [], "count": 0, "total_minutes": 0, "longest_minutes": 0,
        })

    def test_invalid_reversed(self):
        with self.assertRaises(ValueError):
            summarize_outages([(5, 5)])
''',
r'''from app.outages import summarize_outages


class TestOutagesHidden(unittest.TestCase):
    def test_nested_and_unsorted(self):
        out = summarize_outages([(0, 100), (20, 30), (10, 40), (-5, -1)])
        self.assertEqual(out["merged"], [[-5, -1], [0, 100]])
        self.assertEqual(out["count"], 2)
        self.assertEqual(out["total_minutes"], 4 + 100)
        self.assertEqual(out["longest_minutes"], 100)

    def test_duplicates_and_non_mutation(self):
        intervals = [[1, 3], [1, 3]]
        snapshot = [list(x) for x in intervals]
        out = summarize_outages(intervals)
        self.assertEqual(out["merged"], [[1, 3]])
        self.assertEqual(intervals, snapshot)

    def test_validation(self):
        for intervals in [
            [(0, 1, 2)], [(0, True)], [(True, 3)], [(-1, -2)], [(1, 0)], [("1", 2)],
        ]:
            with self.assertRaises(ValueError):
                summarize_outages(intervals)
''')

# feature-07 assembly: defect Pareto analysis
add('D', 'feature-07', 'Assembly Defect Pareto Analysis',
r'''Implement `defect_pareto(defects, top_n=None)` in `app/pareto.py`.

Contract:
- `defects` is a sequence of dicts `{"code": str, "count": int}`: non-empty code string,
  positive int count (bool rejected), else `ValueError`.
- Aggregate counts by code (duplicate codes add). If no defects, return `[]` after validating
  `top_n`.
- `top_n` is either `None` or a positive int (bool rejected), else `ValueError`.
- Sort aggregated rows by count descending, then code ascending.
- For each row in sorted order compute:
  * `percent` = `count * 100 / total` rounded half-up to 2 decimal places
  * `cumulative_percent` = cumulative count through this row * 100 / total rounded half-up
    to 2 decimal places (use Decimal ROUND_HALF_UP); return percentages as floats.
- Return list of dicts `{"code": str, "count": int, "percent": float, "cumulative_percent": float}`,
  truncated to the first `top_n` entries if `top_n` is provided. Percentages still use the total
  over all defects, even when truncated.
- Do not mutate inputs.''',
'pareto',
r'''def defect_pareto(defects, top_n=None):
    """Return a sorted Pareto analysis of defect counts."""
    raise NotImplementedError("defect_pareto is not implemented")
''',
r'''from decimal import Decimal, ROUND_HALF_UP


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _pct(value, total):
    return float((Decimal(value) * Decimal(100) / Decimal(total)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP))


def defect_pareto(defects, top_n=None):
    if top_n is not None and (not _is_int(top_n) or top_n <= 0):
        raise ValueError("top_n must be a positive int or None")
    if not isinstance(defects, (list, tuple)):
        raise ValueError("defects must be a sequence")
    totals = {}
    for item in defects:
        if not isinstance(item, dict):
            raise ValueError("each defect must be a dict")
        code = item.get("code")
        count = item.get("count")
        if not isinstance(code, str) or not code:
            raise ValueError("code must be a non-empty string")
        if not _is_int(count) or count <= 0:
            raise ValueError("count must be a positive int")
        totals[code] = totals.get(code, 0) + count
    if not totals:
        return []
    total = sum(totals.values())
    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0]))
    result = []
    cumulative = 0
    for code, count in rows:
        cumulative += count
        result.append({
            "code": code,
            "count": count,
            "percent": _pct(count, total),
            "cumulative_percent": _pct(cumulative, total),
        })
    if top_n is not None:
        result = result[:top_n]
    return result
''',
r'''import unittest
from app.pareto import defect_pareto


class TestPareto(unittest.TestCase):
    def test_aggregates_sorts_and_cumulative(self):
        defects = [
            {"code": "B", "count": 2}, {"code": "A", "count": 1}, {"code": "B", "count": 1},
        ]
        out = defect_pareto(defects)
        self.assertEqual([row["code"] for row in out], ["B", "A"])
        self.assertEqual(out[0]["count"], 3)
        self.assertEqual(out[0]["percent"], 75.0)
        self.assertEqual(out[1]["cumulative_percent"], 100.0)

    def test_empty(self):
        self.assertEqual(defect_pareto([]), [])

    def test_invalid_count(self):
        with self.assertRaises(ValueError):
            defect_pareto([{"code": "A", "count": 0}])
''',
r'''from app.pareto import defect_pareto


class TestParetoHidden(unittest.TestCase):
    def test_rounding_ties_and_top_n_denominator(self):
        defects = [{"code": "X", "count": 1}, {"code": "Y", "count": 1}, {"code": "Z", "count": 1}]
        out = defect_pareto(defects, top_n=2)
        self.assertEqual(out, [
            {"code": "X", "count": 1, "percent": 33.33, "cumulative_percent": 33.33},
            {"code": "Y", "count": 1, "percent": 33.33, "cumulative_percent": 66.67},
        ])

    def test_half_up_and_non_mutation(self):
        defects = [{"code": "A", "count": 1}, {"code": "B", "count": 399}]
        snapshot = [dict(x) for x in defects]
        out = defect_pareto(defects)
        self.assertEqual(out[0]["code"], "B")
        self.assertEqual(out[0]["percent"], 99.75)
        self.assertEqual(out[1]["percent"], 0.25)
        self.assertEqual(defects, snapshot)

    def test_validation(self):
        good = [{"code": "A", "count": 1}]
        for args, kwargs in [
            (([{"code": "", "count": 1}],), {}),
            (([{"code": "A", "count": -1}],), {}),
            (([{"code": "A", "count": True}],), {}),
            ((good,), {"top_n": 0}),
            ((good,), {"top_n": True}),
            (([],), {"top_n": -2}),
        ]:
            with self.assertRaises(ValueError):
                defect_pareto(*args, **kwargs)
''')

# feature-08 academy: mastery report per student/skill
add('D', 'feature-08', 'Academy Student Skill Mastery Report',
r'''Implement `skill_report(attempts, threshold=80)` in `app/mastery.py`.

Contract:
- `attempts` is a sequence of dicts
  `{"student": str, "skill": str, "score": number, "seq": int}`:
  * student and skill non-empty strings; `seq` positive int (bool rejected);
  * `score` finite int/float in 0..100 (bool rejected);
  * duplicate `(student, skill, seq)` combinations raise `ValueError`.
- `threshold` is a finite int/float in 0..100 (bool rejected), else `ValueError`.
- For each `(student, skill)` pair: latest attempt is the record with greatest `seq`. Build
  `{"status": "mastered" if latest_score >= threshold else "not_yet",
  "latest_score": float(latest_score), "attempts": number_of_records,
  "best_score": float(max_score)}`.
- Return `{student: {skill: summary_dict}}` including every student/skill seen. Empty attempts
  returns `{}`. Do not mutate inputs.''',
'mastery',
r'''def skill_report(attempts, threshold=80):
    """Summarize latest and best mastery per student and skill."""
    raise NotImplementedError("skill_report is not implemented")
''',
r'''import math


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def skill_report(attempts, threshold=80):
    if not _is_number(threshold) or not 0 <= threshold <= 100:
        raise ValueError("threshold must be a finite number in 0..100")
    if not isinstance(attempts, (list, tuple)):
        raise ValueError("attempts must be a sequence")
    grouped = {}
    seen = set()
    for attempt in attempts:
        if not isinstance(attempt, dict):
            raise ValueError("each attempt must be a dict")
        student = attempt.get("student")
        skill = attempt.get("skill")
        score = attempt.get("score")
        seq = attempt.get("seq")
        if not isinstance(student, str) or not student:
            raise ValueError("student must be a non-empty string")
        if not isinstance(skill, str) or not skill:
            raise ValueError("skill must be a non-empty string")
        if not _is_number(score) or not 0 <= score <= 100:
            raise ValueError("score must be a finite number in 0..100")
        if not _is_int(seq) or seq <= 0:
            raise ValueError("seq must be a positive int")
        key = (student, skill, seq)
        if key in seen:
            raise ValueError("duplicate attempt seq")
        seen.add(key)
        grouped.setdefault(student, {}).setdefault(skill, []).append((seq, score))
    result = {}
    for student, skills in grouped.items():
        result[student] = {}
        for skill, records in skills.items():
            latest = max(records, key=lambda row: row[0])
            latest_score = float(latest[1])
            best_score = float(max(row[1] for row in records))
            result[student][skill] = {
                "status": "mastered" if latest_score >= threshold else "not_yet",
                "latest_score": latest_score,
                "attempts": len(records),
                "best_score": best_score,
            }
    return result
''',
r'''import unittest
from app.mastery import skill_report


class TestMastery(unittest.TestCase):
    def test_latest_attempt_determines_status(self):
        attempts = [
            {"student": "ana", "skill": "algebra", "score": 90, "seq": 1},
            {"student": "ana", "skill": "algebra", "score": 70, "seq": 2},
            {"student": "ben", "skill": "algebra", "score": 80, "seq": 1},
        ]
        out = skill_report(attempts, threshold=80)
        self.assertEqual(out["ana"]["algebra"], {
            "status": "not_yet", "latest_score": 70.0, "attempts": 2, "best_score": 90.0,
        })
        self.assertEqual(out["ben"]["algebra"]["status"], "mastered")

    def test_empty(self):
        self.assertEqual(skill_report([]), {})

    def test_bad_threshold(self):
        with self.assertRaises(ValueError):
            skill_report([], threshold=101)
''',
r'''from app.mastery import skill_report


class TestMasteryHidden(unittest.TestCase):
    def test_unsorted_seq_boundary_and_multiple_skills(self):
        attempts = [
            {"student": "s", "skill": "x", "score": 50, "seq": 10},
            {"student": "s", "skill": "x", "score": 80, "seq": 2},
            {"student": "s", "skill": "y", "score": 79.5, "seq": 1},
        ]
        out = skill_report(attempts, threshold=80)
        self.assertEqual(out["s"]["x"], {"status": "not_yet", "latest_score": 50.0, "attempts": 2, "best_score": 80.0})
        self.assertEqual(out["s"]["y"]["status"], "not_yet")

    def test_duplicate_seq_and_validation(self):
        base = {"student": "s", "skill": "x", "score": 80, "seq": 1}
        with self.assertRaises(ValueError):
            skill_report([base, dict(base)])
        bad_attempts = [
            [dict(base, score=101)], [dict(base, score=-1)], [dict(base, score=True)],
            [dict(base, seq=0)], [dict(base, seq=True)], [dict(base, student="")],
        ]
        for attempts in bad_attempts:
            with self.assertRaises(ValueError):
                skill_report(attempts)
        for bad_th in [-1, 100.1, True, float("nan")]:
            with self.assertRaises(ValueError):
                skill_report([], threshold=bad_th)

    def test_non_mutation_and_same_seq_different_skill(self):
        attempts = [
            {"student": "s", "skill": "a", "score": 80, "seq": 1},
            {"student": "s", "skill": "b", "score": 81, "seq": 1},
        ]
        snapshot = [dict(x) for x in attempts]
        out = skill_report(attempts)
        self.assertEqual(out["s"]["a"]["status"], "mastered")
        self.assertEqual(out["s"]["b"]["status"], "mastered")
        self.assertEqual(attempts, snapshot)
''')

# task2-feature-csvstats treasury: nearest-rank percentiles
add('D', 'task2-feature-csvstats', 'Treasury CSV Column Percentile Stats',
r'''Implement `column_percentiles(text, value_columns, missing_tokens=("", "NA", "null"))`
in `app/csvstats.py`.

Contract:
- Parse `text` as comma-separated CSV with a header row using the csv module.
  * Empty/whitespace-only text, empty/duplicate stripped header names, or a data row whose
    field count differs from the header raise `ValueError`.
  * Skip rows whose cells are all empty/whitespace. Strip every cell.
- `value_columns` is a sequence of distinct header column names (unknown, duplicate, or
  non-string entries raise `ValueError`); an empty sequence returns `{}` after valid CSV checks.
- `missing_tokens` is an iterable of strings (never a bare string, else `ValueError`); a cell is
  missing when its stripped value is in that token set. Default tokens are `""`, `"NA"`, `"null"`.
- For each requested column:
  * `count` = number of non-missing cells; `missing` = number of missing cells.
  * Every non-missing cell must parse as a finite Decimal number, else `ValueError`.
  * If `count` is 0, `min`, `max`, `mean`, `p50`, `p90` are all `None`.
  * Otherwise `min` and `max` are floats; `mean` is rounded half-up to 2 decimals as a float;
    `p50` and `p90` use the nearest-rank method (sort ascending, rank = ceil(p/100 * n),
    1-based, value at rank-1) returned as floats.
- Return `{column: {"count": int, "missing": int, "min": float|None, "max": float|None,
  "mean": float|None, "p50": float|None, "p90": float|None}}`.''',
'csvstats',
r'''def column_percentiles(text, value_columns, missing_tokens=("", "NA", "null")):
    """Compute nearest-rank percentiles and summary stats for CSV columns."""
    raise NotImplementedError("column_percentiles is not implemented")
''',
r'''import csv
import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_rows(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty CSV text")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty CSV text")
    header = [cell.strip() for cell in rows[0]]
    if not header or any(not name for name in header) or len(set(header)) != len(header):
        raise ValueError("invalid header")
    data = []
    for row in rows[1:]:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError("malformed row width")
        data.append([cell.strip() for cell in row])
    return header, data


def _parse_decimal(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("non-numeric value: " + raw)
    if not value.is_finite():
        raise ValueError("non-finite value: " + raw)
    return value


def _nearest_rank(values, percent):
    n = len(values)
    rank = (percent * n + 99) // 100
    if rank < 1:
        rank = 1
    if rank > n:
        rank = n
    return values[rank - 1]


def column_percentiles(text, value_columns, missing_tokens=("", "NA", "null")):
    header, data = _parse_rows(text)
    if not isinstance(value_columns, (list, tuple)):
        raise ValueError("value_columns must be a sequence")
    if isinstance(missing_tokens, str):
        raise ValueError("missing_tokens must be an iterable of strings")
    try:
        tokens = set(missing_tokens)
    except TypeError:
        raise ValueError("missing_tokens must be an iterable of strings")
    if any(not isinstance(token, str) for token in tokens):
        raise ValueError("missing_tokens must contain only strings")
    seen_cols = set()
    for column in value_columns:
        if not isinstance(column, str) or column not in header:
            raise ValueError("unknown value column")
        if column in seen_cols:
            raise ValueError("duplicate value column")
        seen_cols.add(column)
    index = {name: i for i, name in enumerate(header)}
    result = {}
    for column in value_columns:
        cells = [row[index[column]] for row in data]
        present = [cell for cell in cells if cell not in tokens]
        missing = len(cells) - len(present)
        decimals = sorted(_parse_decimal(cell) for cell in present)
        count = len(decimals)
        if count == 0:
            result[column] = {
                "count": 0, "missing": missing, "min": None, "max": None,
                "mean": None, "p50": None, "p90": None,
            }
            continue
        total = sum(decimals, Decimal("0"))
        mean = (total / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        result[column] = {
            "count": count,
            "missing": missing,
            "min": float(decimals[0]),
            "max": float(decimals[-1]),
            "mean": float(mean),
            "p50": float(_nearest_rank(decimals, 50)),
            "p90": float(_nearest_rank(decimals, 90)),
        }
    return result
''',
r'''import unittest
from app.csvstats import column_percentiles


class TestColumnPercentiles(unittest.TestCase):
    def test_basic_stats_and_missing(self):
        text = "id,amount\na,10\nb,20\nc,NA\nd,30\n"
        out = column_percentiles(text, ["amount"])
        col = out["amount"]
        self.assertEqual(col["count"], 3)
        self.assertEqual(col["missing"], 1)
        self.assertEqual(col["min"], 10.0)
        self.assertEqual(col["max"], 30.0)
        self.assertEqual(col["mean"], 20.0)
        self.assertEqual(col["p50"], 20.0)
        self.assertEqual(col["p90"], 30.0)

    def test_all_missing(self):
        out = column_percentiles("""a
NA
null
""", ["a"])
        self.assertEqual(out["a"], {
            "count": 0, "missing": 2, "min": None, "max": None,
            "mean": None, "p50": None, "p90": None,
        })

    def test_empty_columns_returns_empty(self):
        self.assertEqual(column_percentiles("a,b\n1,2\n", []), {})
''',
r'''from app.csvstats import column_percentiles


class TestColumnPercentilesHidden(unittest.TestCase):
    def test_nearest_rank_even_count(self):
        text = "v\n1\n2\n3\n4\n"
        col = column_percentiles(text, ["v"])["v"]
        # p50: ceil(2)=2 -> value 2; p90: ceil(3.6)=4 -> value 4
        self.assertEqual(col["p50"], 2.0)
        self.assertEqual(col["p90"], 4.0)
        self.assertEqual(col["mean"], 2.5)

    def test_custom_missing_mean_half_up_and_negative(self):
        text = "v\n-1\nn/a\n0.125\n"
        col = column_percentiles(text, ["v"], missing_tokens=("n/a",))["v"]
        self.assertEqual(col["count"], 2)
        self.assertEqual(col["missing"], 1)
        self.assertEqual(col["mean"], -0.44)
        text2 = "v\n0.125\n"
        self.assertEqual(column_percentiles(text2, ["v"])["v"]["mean"], 0.13)

    def test_errors(self):
        with self.assertRaises(ValueError):
            column_percentiles("v\n1\noops\n", ["v"])
        with self.assertRaises(ValueError):
            column_percentiles("v,w\n1,2\n", ["v", "v"])
        with self.assertRaises(ValueError):
            column_percentiles("v\n1\n", ["x"])
        with self.assertRaises(ValueError):
            column_percentiles("v\n1\n", ["v"], missing_tokens="NA")
        for text in ["", "   ", "v,v\n1,2\n", "v\n1,2\n"]:
            with self.assertRaises(ValueError):
                column_percentiles(text, ["v"])
''')

# --------------------------- BANK E ---------------------------
# feature-02 warehouse: wave planning
add('E', 'feature-02', 'Warehouse Order Wave Planning',
r'''Implement `plan_waves(orders, max_units)` in `app/waves.py`.

Contract:
- `orders` is a sequence of dicts `{"id": str, "units": int}` with non-empty unique ids and
  positive int units (bool rejected); `max_units` is a positive int (bool rejected).
- An order with `units > max_units` cannot be split and raises `ValueError`. Invalid input raises
  `ValueError`.
- Preserve input order. Build waves greedily: add consecutive orders to the current wave while
  `current_units + units <= max_units`; otherwise close the current wave and start a new one.
  Do not reorder orders.
- Return a list of dicts `{"orders": [id, ...], "units": int}` in wave creation order. Empty
  input returns `[]`. Do not mutate inputs.''',
'waves',
r'''def plan_waves(orders, max_units):
    """Group warehouse orders into capacity-bounded waves in input order."""
    raise NotImplementedError("plan_waves is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def plan_waves(orders, max_units):
    if not _is_int(max_units) or max_units <= 0:
        raise ValueError("max_units must be a positive int")
    if not isinstance(orders, (list, tuple)):
        raise ValueError("orders must be a sequence")
    cleaned = []
    seen = set()
    for order in orders:
        if not isinstance(order, dict):
            raise ValueError("each order must be a dict")
        oid = order.get("id")
        units = order.get("units")
        if not isinstance(oid, str) or not oid:
            raise ValueError("order id must be a non-empty string")
        if oid in seen:
            raise ValueError("duplicate order id: " + oid)
        seen.add(oid)
        if not _is_int(units) or units <= 0:
            raise ValueError("units must be a positive int")
        if units > max_units:
            raise ValueError("order exceeds max_units")
        cleaned.append((oid, units))
    waves = []
    current_orders = []
    current_units = 0
    for oid, units in cleaned:
        if current_orders and current_units + units > max_units:
            waves.append({"orders": current_orders, "units": current_units})
            current_orders = []
            current_units = 0
        current_orders.append(oid)
        current_units += units
    if current_orders:
        waves.append({"orders": current_orders, "units": current_units})
    return waves
''',
r'''import unittest
from app.waves import plan_waves


class TestWaves(unittest.TestCase):
    def test_greedy_in_input_order(self):
        orders = [
            {"id": "a", "units": 4}, {"id": "b", "units": 5},
            {"id": "c", "units": 3}, {"id": "d", "units": 6},
        ]
        self.assertEqual(plan_waves(orders, 10), [
            {"orders": ["a", "b"], "units": 9},
            {"orders": ["c", "d"], "units": 9},
        ])

    def test_empty(self):
        self.assertEqual(plan_waves([], 5), [])

    def test_oversized_rejected(self):
        with self.assertRaises(ValueError):
            plan_waves([{"id": "a", "units": 6}], 5)
''',
r'''from app.waves import plan_waves


class TestWavesHidden(unittest.TestCase):
    def test_does_not_sort_like_ffd(self):
        orders = [
            {"id": "small", "units": 2}, {"id": "big", "units": 8},
            {"id": "tiny", "units": 1},
        ]
        self.assertEqual(plan_waves(orders, 8), [
            {"orders": ["small"], "units": 2},
            {"orders": ["big"], "units": 8},
            {"orders": ["tiny"], "units": 1},
        ])

    def test_exact_fill_and_non_mutation(self):
        orders = [{"id": "a", "units": 5}, {"id": "b", "units": 5}]
        snapshot = [dict(x) for x in orders]
        self.assertEqual(plan_waves(orders, 5), [
            {"orders": ["a"], "units": 5}, {"orders": ["b"], "units": 5},
        ])
        self.assertEqual(orders, snapshot)

    def test_validation(self):
        good = [{"id": "a", "units": 1}]
        bad = [
            (good, 0), (good, True), ([{"id": "", "units": 1}], 5),
            ([{"id": "a", "units": 0}], 5), ([{"id": "a", "units": True}], 5),
            ([good[0], dict(good[0])], 5), ([{"id": "a", "units": 9}], 5),
        ]
        for orders, max_units in bad:
            with self.assertRaises(ValueError):
                plan_waves(orders, max_units)
''')

# feature-03 laboratory: reagent consumption planner
add('E', 'feature-03', 'Laboratory Reagent Consumption Planner',
r'''Implement `plan_reagent_usage(runs, stock)` in `app/reagent_plan.py`.

Contract:
- `runs` is a sequence of dicts `{"run_id": str, "reagents": {reagent: amount}}`:
  unique non-empty run ids, `reagents` must be a dict with non-empty reagent names and positive
  int amounts (bool rejected).
- `stock` is a dict `{reagent: amount}` with non-empty names and non-negative int amounts (bool
  rejected). Invalid input raises `ValueError`.
- Process runs in input order against a working copy of stock:
  * If every required reagent has enough stock, consume all of them and record
    `{"status": "scheduled", "shortfall": {}}`.
  * Otherwise consume NOTHING for that run and record `{"status": "blocked", "shortfall": {reagent: missing_amount}}`
    for each reagent with insufficient stock (missing stock key counts as 0).
- Return `{"runs": {run_id: result_dict}, "remaining": {stock_key: remaining_amount}}`.
  `remaining` includes every original stock key (including zeros); reagents missing from stock
  are never created. Empty runs still returns all stock as remaining. Do not mutate inputs.''',
'reagent_plan',
r'''def plan_reagent_usage(runs, stock):
    """Plan sequential reagent consumption across lab runs."""
    raise NotImplementedError("plan_reagent_usage is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def plan_reagent_usage(runs, stock):
    if not isinstance(stock, dict):
        raise ValueError("stock must be a dict")
    remaining = {}
    for reagent, amount in stock.items():
        if not isinstance(reagent, str) or not reagent:
            raise ValueError("reagent names must be non-empty strings")
        if not _is_int(amount) or amount < 0:
            raise ValueError("stock amounts must be non-negative ints")
        remaining[reagent] = amount
    if not isinstance(runs, (list, tuple)):
        raise ValueError("runs must be a sequence")
    cleaned = []
    seen = set()
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("each run must be a dict")
        run_id = run.get("run_id")
        reagents = run.get("reagents")
        if not isinstance(run_id, str) or not run_id:
            raise ValueError("run_id must be a non-empty string")
        if run_id in seen:
            raise ValueError("duplicate run_id: " + run_id)
        seen.add(run_id)
        if not isinstance(reagents, dict):
            raise ValueError("reagents must be a dict")
        parsed = {}
        for reagent, amount in reagents.items():
            if not isinstance(reagent, str) or not reagent:
                raise ValueError("reagent names must be non-empty strings")
            if not _is_int(amount) or amount <= 0:
                raise ValueError("required amounts must be positive ints")
            parsed[reagent] = amount
        cleaned.append((run_id, parsed))
    results = {}
    for run_id, reagents in cleaned:
        shortfall = {}
        for reagent, need in reagents.items():
            have = remaining.get(reagent, 0)
            if have < need:
                shortfall[reagent] = need - have
        if shortfall:
            results[run_id] = {"status": "blocked", "shortfall": shortfall}
        else:
            for reagent, need in reagents.items():
                remaining[reagent] -= need
            results[run_id] = {"status": "scheduled", "shortfall": {}}
    return {"runs": results, "remaining": remaining}
''',
r'''import unittest
from app.reagent_plan import plan_reagent_usage


class TestReagentPlan(unittest.TestCase):
    def test_schedules_and_blocks_sequentially(self):
        runs = [
            {"run_id": "r1", "reagents": {"A": 3}},
            {"run_id": "r2", "reagents": {"A": 2}},
            {"run_id": "r3", "reagents": {"A": 1}},
        ]
        out = plan_reagent_usage(runs, {"A": 5})
        self.assertEqual(out["runs"]["r1"], {"status": "scheduled", "shortfall": {}})
        self.assertEqual(out["runs"]["r2"], {"status": "scheduled", "shortfall": {}})
        self.assertEqual(out["runs"]["r3"], {"status": "blocked", "shortfall": {"A": 1}})
        self.assertEqual(out["remaining"], {"A": 0})

    def test_empty_runs(self):
        self.assertEqual(plan_reagent_usage([], {"A": 2}), {"runs": {}, "remaining": {"A": 2}})

    def test_duplicate_run_rejected(self):
        with self.assertRaises(ValueError):
            plan_reagent_usage([
                {"run_id": "r", "reagents": {"A": 1}},
                {"run_id": "r", "reagents": {"B": 1}},
            ], {"A": 1})
''',
r'''from app.reagent_plan import plan_reagent_usage


class TestReagentPlanHidden(unittest.TestCase):
    def test_all_or_nothing_and_missing_stock(self):
        runs = [
            {"run_id": "r1", "reagents": {"A": 2, "B": 2}},
            {"run_id": "r2", "reagents": {"B": 1}},
            {"run_id": "r3", "reagents": {"C": 1}},
            {"run_id": "r4", "reagents": {"C": 1}},
        ]
        out = plan_reagent_usage(runs, {"A": 5, "B": 1})
        self.assertEqual(out["runs"]["r1"], {"status": "blocked", "shortfall": {"B": 1}})
        self.assertEqual(out["runs"]["r2"], {"status": "scheduled", "shortfall": {}})
        self.assertEqual(out["runs"]["r3"], {"status": "blocked", "shortfall": {"C": 1}})
        self.assertEqual(out["remaining"], {"A": 5, "B": 0})

    def test_non_mutation(self):
        runs = [{"run_id": "r", "reagents": {"A": 1}}]
        stock = {"A": 2}
        snap_runs = [{"run_id": "r", "reagents": dict(runs[0]["reagents"])}]
        plan_reagent_usage(runs, stock)
        self.assertEqual(runs, snap_runs)
        self.assertEqual(stock, {"A": 2})

    def test_validation(self):
        good_run = {"run_id": "r", "reagents": {"A": 1}}
        bad = [
            ([good_run], {"A": -1}), ([good_run], {"": 1}), ([good_run], {"A": True}),
            ([{"run_id": "", "reagents": {"A": 1}}], {"A": 1}),
            ([{"run_id": "r", "reagents": {"A": 0}}], {"A": 1}),
            ([{"run_id": "r", "reagents": {"A": True}}], {"A": 1}),
            ([{"run_id": "r", "reagents": []}], {"A": 1}),
        ]
        for runs, stock in bad:
            with self.assertRaises(ValueError):
                plan_reagent_usage(runs, stock)
''')

# feature-04 catalog: faceted counts with filters
add('E', 'feature-04', 'Catalog Facet Counts with Filters',
r'''Implement `facet_counts(items, fields, filters=None)` in `app/facets.py`.

Contract:
- `fields` is a sequence of unique non-empty field-name strings (bare string rejected).
- `filters` is `None` or a dict `{field: value}` with non-empty string keys and string values.
- `items` is a sequence of dicts (item records). For every field name in `fields` or `filters`,
  if it is present in an item its value must be a string; otherwise `ValueError`. Other keys are
  ignored. Invalid arguments raise `ValueError`.
- An item passes filters when for every filter key, the key is present in the item and its string
  value equals the filter value.
- For each requested facet field, count values across passing items where the field is present and
  its value is non-empty. Return `{field: {value: count}}` for every requested field (empty dict
  if no values/items). Empty `fields` returns `{}` after validation.
- Do not mutate inputs.''',
'facets',
r'''def facet_counts(items, fields, filters=None):
    """Compute facet value counts with optional exact-match filters."""
    raise NotImplementedError("facet_counts is not implemented")
''',
r'''def facet_counts(items, fields, filters=None):
    if isinstance(fields, str) or not isinstance(fields, (list, tuple)):
        raise ValueError("fields must be a sequence of field names")
    seen_fields = set()
    for field in fields:
        if not isinstance(field, str) or not field:
            raise ValueError("field names must be non-empty strings")
        if field in seen_fields:
            raise ValueError("duplicate field: " + field)
        seen_fields.add(field)
    if filters is None:
        filters = {}
    if not isinstance(filters, dict):
        raise ValueError("filters must be a dict or None")
    for key, value in filters.items():
        if not isinstance(key, str) or not key:
            raise ValueError("filter keys must be non-empty strings")
        if not isinstance(value, str):
            raise ValueError("filter values must be strings")
    if not isinstance(items, (list, tuple)):
        raise ValueError("items must be a sequence")
    relevant = list(seen_fields) + [key for key in filters if key not in seen_fields]
    records = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each item must be a dict")
        for key in relevant:
            if key in item and not isinstance(item[key], str):
                raise ValueError("field values must be strings")
        records.append(item)
    result = {field: {} for field in fields}
    for item in records:
        if any(key not in item or item[key] != value for key, value in filters.items()):
            continue
        for field in fields:
            value = item.get(field)
            if value:
                counts = result[field]
                counts[value] = counts.get(value, 0) + 1
    return result
''',
r'''import unittest
from app.facets import facet_counts


class TestFacets(unittest.TestCase):
    def test_filters_and_counts(self):
        items = [
            {"category": "a", "color": "red", "status": "active"},
            {"category": "a", "color": "blue", "status": "active"},
            {"category": "b", "color": "red", "status": "active"},
            {"category": "a", "color": "red", "status": "archived"},
        ]
        out = facet_counts(items, ["category", "color"], {"status": "active"})
        self.assertEqual(out, {"category": {"a": 2, "b": 1}, "color": {"red": 2, "blue": 1}})

    def test_no_items(self):
        self.assertEqual(facet_counts([], ["a"]), {"a": {}})

    def test_duplicate_field_rejected(self):
        with self.assertRaises(ValueError):
            facet_counts([], ["a", "a"])
''',
r'''from app.facets import facet_counts


class TestFacetsHidden(unittest.TestCase):
    def test_missing_and_empty_values_ignored(self):
        items = [
            {"a": "x", "b": ""},
            {"a": "", "b": "y"},
            {"b": "y"},
        ]
        self.assertEqual(facet_counts(items, ["a", "b"]), {"a": {"x": 1}, "b": {"y": 2}})

    def test_filter_on_non_facet_field_and_missing_filter_field(self):
        items = [
            {"kind": "x", "tag": "a", "meta": "m1"},
            {"kind": "x", "tag": "b"},
            {"kind": "y", "tag": "a", "meta": "m1"},
        ]
        out = facet_counts(items, ["tag"], {"meta": "m1"})
        self.assertEqual(out, {"tag": {"a": 2}})

    def test_empty_fields_and_validation(self):
        self.assertEqual(facet_counts([{"a": 1}], []), {})
        bad_calls = [
            ([], "a"),
            ([], [""]),
            ([], ["a", "a"]),
            ([{"a": 1}], ["a"]),
            ([{"a": "x"}], ["a"], {"": "v"}),
            ([{"a": "x"}], ["a"], {"a": 3}),
            ([{"a": "x"}, "notdict"], ["a"]),
        ]
        for items, fields, *rest in bad_calls:
            filters = rest[0] if rest else None
            with self.assertRaises(ValueError):
                facet_counts(items, fields, filters)

    def test_non_mutation(self):
        items = [{"a": "x"}, {"a": "y"}]
        snapshot = [dict(x) for x in items]
        facet_counts(items, ["a"])
        self.assertEqual(items, snapshot)
''')

# feature-05 courier: business-day promise dates
add('E', 'feature-05', 'Courier Delivery Promise Date Calculation',
r'''Implement `promise_date(order_date, lead_days, cutoff_hour=15, order_hour=10, holidays=())`
in `app/promise.py`.

Contract:
- `order_date` is an ISO date string `"YYYY-MM-DD"`; `lead_days` is a non-negative int (bool
  rejected); `cutoff_hour` and `order_hour` are ints in 0..23 (bool rejected).
- `holidays` is an iterable of ISO date strings (bare string rejected); every holiday must be a
  valid ISO date. Invalid input raises `ValueError`.
- Business days are Monday-Friday excluding holidays. Rule:
  1. `base = order_date` if `order_hour <= cutoff_hour`, else `order_date + 1 day`.
  2. `start` = first business day on or after `base`.
  3. Add `lead_days` business days to `start` (each addition moves to the next business day,
     skipping weekends and holidays).
- Return the resulting ISO date string. Do not mutate inputs.''',
'promise',
r'''def promise_date(order_date, lead_days, cutoff_hour=15, order_hour=10, holidays=()):
    """Compute a delivery promise date in business days."""
    raise NotImplementedError("promise_date is not implemented")
''',
r'''from datetime import date, timedelta


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(field + " must be an ISO date string")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid " + field + ": " + value)


def promise_date(order_date, lead_days, cutoff_hour=15, order_hour=10, holidays=()):
    start_date = _parse_date(order_date, "order_date")
    if not _is_int(lead_days) or lead_days < 0:
        raise ValueError("lead_days must be a non-negative int")
    if not _is_int(cutoff_hour) or not 0 <= cutoff_hour <= 23:
        raise ValueError("cutoff_hour must be an int in 0..23")
    if not _is_int(order_hour) or not 0 <= order_hour <= 23:
        raise ValueError("order_hour must be an int in 0..23")
    if isinstance(holidays, str) or not isinstance(holidays, (list, tuple, set, frozenset)):
        raise ValueError("holidays must be an iterable of dates")
    holiday_set = set()
    for item in holidays:
        holiday_set.add(_parse_date(item, "holiday"))

    def is_business(day):
        return day.weekday() < 5 and day not in holiday_set

    base = start_date if order_hour <= cutoff_hour else start_date + timedelta(days=1)
    current = base
    while not is_business(current):
        current += timedelta(days=1)
    for _ in range(lead_days):
        current += timedelta(days=1)
        while not is_business(current):
            current += timedelta(days=1)
    return current.isoformat()
''',
r'''import unittest
from app.promise import promise_date


class TestPromise(unittest.TestCase):
    def test_weekday_lead_time(self):
        # 2026-01-05 is Monday
        self.assertEqual(promise_date("2026-01-05", 2), "2026-01-07")

    def test_weekend_and_holiday_skip(self):
        # 2026-01-09 is Friday; lead 1 skips weekend and Monday holiday -> Tuesday
        self.assertEqual(promise_date("2026-01-09", 1, holidays=["2026-01-12"]), "2026-01-13")

    def test_after_cutoff_pushes_start(self):
        self.assertEqual(promise_date("2026-01-05", 0, cutoff_hour=15, order_hour=16), "2026-01-06")

    def test_bad_lead_rejected(self):
        with self.assertRaises(ValueError):
            promise_date("2026-01-05", -1)
''',
r'''from app.promise import promise_date


class TestPromiseHidden(unittest.TestCase):
    def test_cutoff_inclusive_and_after_cutoff_friday(self):
        self.assertEqual(promise_date("2026-01-05", 0, 15, 15), "2026-01-05")
        # Friday 2026-01-09 after cutoff -> base Saturday, start Monday 12th
        self.assertEqual(promise_date("2026-01-09", 0, 15, 16), "2026-01-12")
        self.assertEqual(promise_date("2026-01-09", 1, 15, 16), "2026-01-13")

    def test_order_on_holiday_and_chained_holidays(self):
        self.assertEqual(promise_date("2026-01-10", 1), "2026-01-13")
        self.assertEqual(promise_date("2026-01-05", 1, holidays=["2026-01-06", "2026-01-07"]), "2026-01-08")

    def test_validation_and_non_mutation(self):
        holidays = ["2026-01-06"]
        snapshot = list(holidays)
        promise_date("2026-01-05", 1, holidays=holidays)
        self.assertEqual(holidays, snapshot)
        bad_calls = [
            ("bad", 1), ("2026-01-05", True), ("2026-01-05", 0, 24), ("2026-01-05", 0, 15, -1),
            ("2026-01-05", 0, 15, True), ("2026-01-05", 0, 15, 10, "2026-01-06"),
            ("2026-01-05", 0, 15, 10, ["nope"]),
        ]
        for args in bad_calls:
            with self.assertRaises(ValueError):
                promise_date(*args)
''')

# feature-06 microgrid: battery dispatch simulation
add('E', 'feature-06', 'Microgrid Battery Dispatch Simulation',
r'''Implement `dispatch_battery(net_loads, capacity, initial_soc, max_charge, max_discharge)`
in `app/dispatch.py`.

Contract:
- `net_loads` is a sequence of ints (bool rejected): positive means grid deficit, negative means
  surplus. `capacity`, `max_charge`, `max_discharge` are positive ints; `initial_soc` is an int
  in `0..capacity` (all bool rejected). Invalid input raises `ValueError`.
- Simulate steps in order starting at `soc = initial_soc`:
  * Deficit `load > 0`: discharge `min(max_discharge, soc, load)`; grid import is `load - discharge`.
  * Surplus `load < 0`: charge `min(max_charge, capacity - soc, -load)`; grid export is
    `-load - charge`.
  * `load == 0`: no charge, discharge, import, or export.
  * Update `soc` after battery action. Charge does not increase import; discharge does not
    create export.
- Each step dict: `{"charge": int, "discharge": int, "grid_import": int, "grid_export": int, "soc": int}`.
- Return `{"steps": [...], "final_soc": int, "total_import": int, "total_export": int}`.
- Empty `net_loads` returns no steps, `final_soc == initial_soc`, and zero totals.
- Do not mutate inputs.''',
'dispatch',
r'''def dispatch_battery(net_loads, capacity, initial_soc, max_charge, max_discharge):
    """Simulate battery dispatch across net load intervals."""
    raise NotImplementedError("dispatch_battery is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def dispatch_battery(net_loads, capacity, initial_soc, max_charge, max_discharge):
    if not _is_int(capacity) or capacity <= 0:
        raise ValueError("capacity must be a positive int")
    if not _is_int(initial_soc) or not 0 <= initial_soc <= capacity:
        raise ValueError("initial_soc must be an int in 0..capacity")
    if not _is_int(max_charge) or max_charge <= 0:
        raise ValueError("max_charge must be a positive int")
    if not _is_int(max_discharge) or max_discharge <= 0:
        raise ValueError("max_discharge must be a positive int")
    if not isinstance(net_loads, (list, tuple)):
        raise ValueError("net_loads must be a sequence")
    cleaned = []
    for load in net_loads:
        if not _is_int(load):
            raise ValueError("net_loads values must be ints")
        cleaned.append(load)
    soc = initial_soc
    steps = []
    total_import = 0
    total_export = 0
    for load in cleaned:
        charge = discharge = grid_import = grid_export = 0
        if load > 0:
            discharge = min(max_discharge, soc, load)
            soc -= discharge
            grid_import = load - discharge
        elif load < 0:
            surplus = -load
            charge = min(max_charge, capacity - soc, surplus)
            soc += charge
            grid_export = surplus - charge
        steps.append({
            "charge": charge, "discharge": discharge,
            "grid_import": grid_import, "grid_export": grid_export,
            "soc": soc,
        })
        total_import += grid_import
        total_export += grid_export
    return {
        "steps": steps,
        "final_soc": soc,
        "total_import": total_import,
        "total_export": total_export,
    }
''',
r'''import unittest
from app.dispatch import dispatch_battery


class TestDispatch(unittest.TestCase):
    def test_discharge_charge_and_limits(self):
        out = dispatch_battery([5, -10, 4], 10, 6, 4, 3)
        self.assertEqual(out["steps"][0], {
            "charge": 0, "discharge": 3, "grid_import": 2, "grid_export": 0, "soc": 3,
        })
        self.assertEqual(out["steps"][1], {
            "charge": 4, "discharge": 0, "grid_import": 0, "grid_export": 6, "soc": 7,
        })
        self.assertEqual(out["steps"][2]["grid_import"], 1)
        self.assertEqual(out["final_soc"], 4)
        self.assertEqual(out["total_import"], 3)
        self.assertEqual(out["total_export"], 6)

    def test_empty(self):
        self.assertEqual(dispatch_battery([], 10, 5, 2, 2), {
            "steps": [], "final_soc": 5, "total_import": 0, "total_export": 0,
        })

    def test_bad_initial_soc(self):
        with self.assertRaises(ValueError):
            dispatch_battery([], 10, 11, 2, 2)
''',
r'''from app.dispatch import dispatch_battery


class TestDispatchHidden(unittest.TestCase):
    def test_zero_load_and_capacity_saturation(self):
        out = dispatch_battery([0, -20, 20], 10, 0, 7, 100)
        self.assertEqual(out["steps"][0], {
            "charge": 0, "discharge": 0, "grid_import": 0, "grid_export": 0, "soc": 0,
        })
        self.assertEqual(out["steps"][1]["charge"], 7)
        self.assertEqual(out["steps"][1]["soc"], 7)
        self.assertEqual(out["steps"][1]["grid_export"], 13)
        self.assertEqual(out["steps"][2]["discharge"], 7)
        self.assertEqual(out["steps"][2]["grid_import"], 13)

    def test_full_battery_no_charge(self):
        out = dispatch_battery([-5], 10, 10, 4, 4)
        self.assertEqual(out["steps"][0]["charge"], 0)
        self.assertEqual(out["steps"][0]["grid_export"], 5)

    def test_validation_and_non_mutation(self):
        loads = [1, -1]
        snapshot = list(loads)
        dispatch_battery(loads, 5, 2, 1, 1)
        self.assertEqual(loads, snapshot)
        bad = [
            ([], 0, 0, 1, 1), ([], 5, -1, 1, 1), ([], 5, 6, 1, 1),
            ([], 5, 0, 0, 1), ([], 5, 0, 1, 0), ([True], 5, 0, 1, 1),
            ([], 5, True, 1, 1), ([], 5, 0, True, 1), ([], 5, 0, 1, True),
        ]
        for args in bad:
            with self.assertRaises(ValueError):
                dispatch_battery(*args)
''')

# feature-07 production: OEE calculation
add('E', 'feature-07', 'Production Line OEE Calculation',
r'''Implement `compute_oee(runs, planned_minutes)` in `app/oee.py`.

Contract:
- `planned_minutes` is a positive int (bool rejected). `runs` is a non-empty sequence of dicts
  `{"run_id": str, "good_units": int, "defect_units": int, "ideal_cycle_seconds": int, "downtime_minutes": int}`:
  * unique non-empty run ids; non-negative ints for units and downtime; positive int
    `ideal_cycle_seconds`; good+defect must be > 0; all bool rejected.
  * Sum of downtime_minutes across runs must be <= planned_minutes, else `ValueError`.
- Compute using exact rational arithmetic before final rounding:
  * `availability = (planned_minutes - total_downtime) / planned_minutes`
  * `run_time_seconds = (planned_minutes - total_downtime) * 60`
  * `ideal_seconds = sum((good_units + defect_units) * ideal_cycle_seconds)`
  * `performance = 0` if `run_time_seconds == 0`, else `min(1, ideal_seconds / run_time_seconds)`
  * `quality = sum(good_units) / sum(good_units + defect_units)`
  * `oee = availability * performance * quality` (product of unrounded values)
- Return `{"availability": float, "performance": float, "quality": float, "oee": float}`
  with each value rounded to 4 decimal places using exact half-up rounding.
- Invalid input raises `ValueError`. Do not mutate inputs.''',
'oee',
r'''def compute_oee(runs, planned_minutes):
    """Compute availability, performance, quality, and OEE for production runs."""
    raise NotImplementedError("compute_oee is not implemented")
''',
r'''from fractions import Fraction


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _round4(value):
    scaled = value * 10000
    units = (scaled.numerator * 2 + scaled.denominator) // (2 * scaled.denominator)
    return units / 10000.0


def compute_oee(runs, planned_minutes):
    if not _is_int(planned_minutes) or planned_minutes <= 0:
        raise ValueError("planned_minutes must be a positive int")
    if not isinstance(runs, (list, tuple)) or not runs:
        raise ValueError("runs must be a non-empty sequence")
    seen = set()
    total_downtime = 0
    total_good = 0
    total_units = 0
    ideal_seconds = 0
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("each run must be a dict")
        run_id = run.get("run_id")
        good = run.get("good_units")
        defect = run.get("defect_units")
        cycle = run.get("ideal_cycle_seconds")
        downtime = run.get("downtime_minutes")
        if not isinstance(run_id, str) or not run_id:
            raise ValueError("run_id must be a non-empty string")
        if run_id in seen:
            raise ValueError("duplicate run_id: " + run_id)
        seen.add(run_id)
        for name, value in [("good_units", good), ("defect_units", defect), ("downtime_minutes", downtime)]:
            if not _is_int(value) or value < 0:
                raise ValueError(name + " must be a non-negative int")
        if not _is_int(cycle) or cycle <= 0:
            raise ValueError("ideal_cycle_seconds must be a positive int")
        if good + defect <= 0:
            raise ValueError("each run must produce at least one unit")
        total_downtime += downtime
        total_good += good
        total_units += good + defect
        ideal_seconds += (good + defect) * cycle
    if total_downtime > planned_minutes:
        raise ValueError("downtime exceeds planned minutes")
    available_minutes = planned_minutes - total_downtime
    availability = Fraction(available_minutes, planned_minutes)
    run_time_seconds = available_minutes * 60
    if run_time_seconds == 0:
        performance = Fraction(0)
    else:
        performance = min(Fraction(1), Fraction(ideal_seconds, run_time_seconds))
    quality = Fraction(total_good, total_units)
    oee = availability * performance * quality
    return {
        "availability": _round4(availability),
        "performance": _round4(performance),
        "quality": _round4(quality),
        "oee": _round4(oee),
    }
''',
r'''import unittest
from app.oee import compute_oee


class TestOee(unittest.TestCase):
    def test_basic_oee(self):
        runs = [{"run_id": "r1", "good_units": 90, "defect_units": 10,
                 "ideal_cycle_seconds": 54, "downtime_minutes": 10}]
        self.assertEqual(compute_oee(runs, 100), {
            "availability": 0.9, "performance": 1.0, "quality": 0.9, "oee": 0.81,
        })

    def test_empty_runs_rejected(self):
        with self.assertRaises(ValueError):
            compute_oee([], 100)

    def test_downtime_over_planned_rejected(self):
        runs = [{"run_id": "r", "good_units": 1, "defect_units": 0,
                 "ideal_cycle_seconds": 1, "downtime_minutes": 101}]
        with self.assertRaises(ValueError):
            compute_oee(runs, 100)
''',
r'''from app.oee import compute_oee


class TestOeeHidden(unittest.TestCase):
    def test_half_up_rounding(self):
        # availability = 1/32 = 0.03125 -> 0.0313 half-up
        runs = [{"run_id": "r", "good_units": 1, "defect_units": 0,
                 "ideal_cycle_seconds": 60, "downtime_minutes": 31}]
        out = compute_oee(runs, 32)
        self.assertEqual(out["availability"], 0.0313)
        self.assertEqual(out["performance"], 1.0)
        self.assertEqual(out["quality"], 1.0)
        self.assertEqual(out["oee"], 0.0313)

    def test_performance_clamped_to_one(self):
        runs = [{"run_id": "r", "good_units": 100, "defect_units": 0,
                 "ideal_cycle_seconds": 100, "downtime_minutes": 0}]
        out = compute_oee(runs, 10)
        self.assertEqual(out["performance"], 1.0)
        self.assertEqual(out["availability"], 1.0)

    def test_validation_and_non_mutation(self):
        run = {"run_id": "r", "good_units": 1, "defect_units": 0,
               "ideal_cycle_seconds": 60, "downtime_minutes": 0}
        runs = [run]
        snapshot = [dict(run)]
        compute_oee(runs, 1)
        self.assertEqual(runs, snapshot)
        bad_runs = [
            [dict(run, run_id="")], [run, dict(run)],
            [dict(run, good_units=-1)], [dict(run, good_units=True)],
            [dict(run, good_units=0, defect_units=0)],
            [dict(run, ideal_cycle_seconds=0)], [dict(run, downtime_minutes=-1)],
        ]
        for runs_bad in bad_runs:
            with self.assertRaises(ValueError):
                compute_oee(runs_bad, 10)
        for planned in [0, -5, True]:
            with self.assertRaises(ValueError):
                compute_oee([run], planned)
''')

# feature-08 university: degree requirement audit
add('E', 'feature-08', 'University Degree Requirement Audit',
r'''Implement `audit_degree(completed, requirements)` in `app/degree_audit.py`.

Contract:
- `completed` is a sequence of dicts `{"course": str, "credits": int, "grade": str}`:
  unique non-empty course codes, positive int credits (bool rejected), grade in
  `{"A", "B", "C", "D", "F", "W"}`. Invalid input raises `ValueError`.
- `requirements` is a sequence of dicts
  `{"name": str, "min_credits": int, "courses": [course, ...]}`:
  unique non-empty names, positive int min_credits (bool rejected), `courses` a list/tuple of
  non-empty strings. Invalid input raises `ValueError`.
- Passing grades are A, B, C, D; F and W earn no credit.
- `total_credits` = credits of all passing completed courses (even if not listed in requirements).
- For each requirement, sum credits of passing completed courses whose code is in its `courses`
  list (a course may count toward multiple requirements if listed in both). Summary:
  `{"credits": int, "remaining": max(0, min_credits - credits), "status": "complete" if credits >= min_credits else "incomplete"}`.
- Return `{"requirements": {name: summary}, "total_credits": int}`. Empty completed still
  evaluates requirements with 0 credits. Do not mutate inputs.''',
'degree_audit',
r'''def audit_degree(completed, requirements):
    """Audit completed courses against degree requirements."""
    raise NotImplementedError("audit_degree is not implemented")
''',
r'''def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def audit_degree(completed, requirements):
    if not isinstance(completed, (list, tuple)) or not isinstance(requirements, (list, tuple)):
        raise ValueError("completed and requirements must be sequences")
    seen_courses = set()
    passing = {}
    total_credits = 0
    for course in completed:
        if not isinstance(course, dict):
            raise ValueError("each completed course must be a dict")
        code = course.get("course")
        credits = course.get("credits")
        grade = course.get("grade")
        if not isinstance(code, str) or not code:
            raise ValueError("course code must be a non-empty string")
        if code in seen_courses:
            raise ValueError("duplicate course: " + code)
        seen_courses.add(code)
        if not _is_int(credits) or credits <= 0:
            raise ValueError("credits must be a positive int")
        if grade not in ("A", "B", "C", "D", "F", "W"):
            raise ValueError("invalid grade")
        if grade in ("A", "B", "C", "D"):
            passing[code] = credits
            total_credits += credits
    parsed_requirements = []
    seen_names = set()
    for requirement in requirements:
        if not isinstance(requirement, dict):
            raise ValueError("each requirement must be a dict")
        name = requirement.get("name")
        min_credits = requirement.get("min_credits")
        courses = requirement.get("courses")
        if not isinstance(name, str) or not name:
            raise ValueError("requirement name must be a non-empty string")
        if name in seen_names:
            raise ValueError("duplicate requirement: " + name)
        seen_names.add(name)
        if not _is_int(min_credits) or min_credits <= 0:
            raise ValueError("min_credits must be a positive int")
        if not isinstance(courses, (list, tuple)):
            raise ValueError("courses must be a sequence")
        allowed = set()
        for code in courses:
            if not isinstance(code, str) or not code:
                raise ValueError("requirement course codes must be non-empty strings")
            allowed.add(code)
        parsed_requirements.append((name, min_credits, allowed))
    summaries = {}
    for name, min_credits, allowed in parsed_requirements:
        earned = sum(credits for code, credits in passing.items() if code in allowed)
        summaries[name] = {
            "credits": earned,
            "remaining": max(0, min_credits - earned),
            "status": "complete" if earned >= min_credits else "incomplete",
        }
    return {"requirements": summaries, "total_credits": total_credits}
''',
r'''import unittest
from app.degree_audit import audit_degree


class TestDegreeAudit(unittest.TestCase):
    def test_complete_incomplete_and_total(self):
        completed = [
            {"course": "CS101", "credits": 4, "grade": "A"},
            {"course": "MA101", "credits": 3, "grade": "B"},
            {"course": "PE100", "credits": 2, "grade": "F"},
        ]
        requirements = [
            {"name": "core", "min_credits": 6, "courses": ["CS101", "MA101"]},
            {"name": "math", "min_credits": 4, "courses": ["MA101"]},
        ]
        out = audit_degree(completed, requirements)
        self.assertEqual(out["total_credits"], 7)
        self.assertEqual(out["requirements"]["core"], {"credits": 7, "remaining": 0, "status": "complete"})
        self.assertEqual(out["requirements"]["math"], {"credits": 3, "remaining": 1, "status": "incomplete"})

    def test_empty_completed(self):
        out = audit_degree([], [{"name": "core", "min_credits": 3, "courses": ["A"]}])
        self.assertEqual(out, {"requirements": {"core": {"credits": 0, "remaining": 3, "status": "incomplete"}}, "total_credits": 0})

    def test_duplicate_course_rejected(self):
        c = {"course": "A", "credits": 3, "grade": "A"}
        with self.assertRaises(ValueError):
            audit_degree([c, dict(c)], [])
''',
r'''from app.degree_audit import audit_degree


class TestDegreeAuditHidden(unittest.TestCase):
    def test_overlapping_requirements_and_nonpassing_grades(self):
        completed = [
            {"course": "A", "credits": 3, "grade": "C"},
            {"course": "B", "credits": 4, "grade": "W"},
            {"course": "C", "credits": 5, "grade": "D"},
        ]
        requirements = [
            {"name": "r1", "min_credits": 8, "courses": ["A", "C"]},
            {"name": "r2", "min_credits": 3, "courses": ["A", "B"]},
        ]
        out = audit_degree(completed, requirements)
        self.assertEqual(out["total_credits"], 8)
        self.assertEqual(out["requirements"]["r1"]["status"], "complete")
        self.assertEqual(out["requirements"]["r2"], {"credits": 3, "remaining": 0, "status": "complete"})

    def test_validation_and_non_mutation(self):
        completed = [{"course": "A", "credits": 3, "grade": "A"}]
        requirements = [{"name": "r", "min_credits": 3, "courses": ["A"]}]
        snap = ([dict(x) for x in completed], [dict(r, courses=list(r["courses"])) for r in requirements])
        audit_degree(completed, requirements)
        self.assertEqual((completed, requirements), snap)
        bad = [
            ([dict(completed[0], grade="E")], requirements),
            ([dict(completed[0], credits=0)], requirements),
            ([dict(completed[0], credits=True)], requirements),
            ([dict(completed[0], course="")], requirements),
            (completed, [dict(requirements[0], min_credits=0)]),
            (completed, [dict(requirements[0], courses=[""])]),
            (completed, [requirements[0], dict(requirements[0])]),
        ]
        for comp, req in bad:
            with self.assertRaises(ValueError):
                audit_degree(comp, req)
''')

# task2-feature-csvstats credit: histogram buckets
add('E', 'task2-feature-csvstats', 'Credit Portfolio CSV Bucket Statistics',
r'''Implement `bucket_csv(text, value_column, edges, missing_tokens=("", "NA", "null"))`
in `app/csvstats.py`.

Contract:
- Parse `text` as comma-separated CSV with a header row using the csv module.
  * Empty/whitespace-only text, empty/duplicate stripped header names, or a data row whose
    field count differs from the header raise `ValueError`.
  * Skip rows whose cells are all empty/whitespace. Strip every cell.
- `value_column` must be a header column name. `edges` is a sequence of finite int/float bucket
  boundaries (bool rejected) in strictly increasing order; it may be empty. Invalid arguments
  raise `ValueError`.
- `missing_tokens` is an iterable of strings (never a bare string, else `ValueError`); a cell is
  missing when its stripped value is in that token set. Default tokens are `""`, `"NA"`, `"null"`.
- Every non-missing value in `value_column` must parse as a finite Decimal number, else
  `ValueError`. For histogram bins with `n = len(edges)`:
  * `len(edges) == 0`: one bin containing every non-missing value.
  * Otherwise `n + 1` bins: index 0 is `value < edges[0]`; index `i` (1 <= i <= n-1) is
    `edges[i-1] <= value < edges[i]`; index `n` is `value >= edges[n-1]`.
- Return `{"count": int, "missing": int, "counts": [int, ...], "min": float|None,
  "max": float|None, "mean": float|None}` where `count` is non-missing count, `counts` matches
  bin order, and if count is 0 min/max/mean are None. `mean` uses exact Decimal sum divided by
  count rounded half-up to 2 decimals; returned stats are floats.
- Do not mutate input arguments.''',
'csvstats',
r'''def bucket_csv(text, value_column, edges, missing_tokens=("", "NA", "null")):
    """Compute bucket histogram and summary stats for a CSV numeric column."""
    raise NotImplementedError("bucket_csv is not implemented")
''',
r'''import csv
import io
import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_rows(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty CSV text")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty CSV text")
    header = [cell.strip() for cell in rows[0]]
    if not header or any(not name for name in header) or len(set(header)) != len(header):
        raise ValueError("invalid header")
    data = []
    for row in rows[1:]:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError("malformed row width")
        data.append([cell.strip() for cell in row])
    return header, data


def _parse_decimal(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("non-numeric value: " + raw)
    if not value.is_finite():
        raise ValueError("non-finite value: " + raw)
    return value


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def bucket_csv(text, value_column, edges, missing_tokens=("", "NA", "null")):
    header, data = _parse_rows(text)
    if not isinstance(value_column, str) or value_column not in header:
        raise ValueError("unknown value_column")
    if not isinstance(value_column, str):
        raise ValueError("value_column must be a string")
    if isinstance(missing_tokens, str):
        raise ValueError("missing_tokens must be an iterable of strings")
    try:
        tokens = set(missing_tokens)
    except TypeError:
        raise ValueError("missing_tokens must be an iterable of strings")
    if any(not isinstance(token, str) for token in tokens):
        raise ValueError("missing_tokens must contain only strings")
    if not isinstance(edges, (list, tuple)):
        raise ValueError("edges must be a sequence")
    edge_decimals = []
    for edge in edges:
        if not _is_number(edge):
            raise ValueError("edges must be finite numbers")
        edge_decimals.append(Decimal(str(edge)))
    for left, right in zip(edge_decimals, edge_decimals[1:]):
        if left >= right:
            raise ValueError("edges must be strictly increasing")
    index = {name: i for i, name in enumerate(header)}
    cells = [row[index[value_column]] for row in data]
    present = [cell for cell in cells if cell not in tokens]
    missing = len(cells) - len(present)
    values = [_parse_decimal(cell) for cell in present]
    count = len(values)
    if not edge_decimals:
        counts = [count]
    else:
        counts = [0] * (len(edge_decimals) + 1)
        for value in values:
            if value < edge_decimals[0]:
                idx = 0
            else:
                idx = len(edge_decimals)
                for i, edge in enumerate(edge_decimals):
                    if value < edge:
                        idx = i
                        break
            counts[idx] += 1
    if count == 0:
        return {
            "count": 0, "missing": missing, "counts": counts,
            "min": None, "max": None, "mean": None,
        }
    total = sum(values, Decimal("0"))
    mean = (total / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "count": count,
        "missing": missing,
        "counts": counts,
        "min": float(min(values)),
        "max": float(max(values)),
        "mean": float(mean),
    }
''',
r'''import unittest
from app.csvstats import bucket_csv


class TestBucketCsv(unittest.TestCase):
    def test_buckets_and_stats(self):
        text = "id,score\na,-5\nb,0\nc,99\nd,100\ne,250\nf,NA\n"
        out = bucket_csv(text, "score", [0, 100, 200])
        self.assertEqual(out["count"], 5)
        self.assertEqual(out["missing"], 1)
        self.assertEqual(out["counts"], [1, 2, 1, 1])
        self.assertEqual(out["min"], -5.0)
        self.assertEqual(out["max"], 250.0)
        self.assertEqual(out["mean"], 88.8)

    def test_empty_edges_single_bin(self):
        out = bucket_csv("v\n1\n2\n3\n", "v", [])
        self.assertEqual(out["counts"], [3])
        self.assertEqual(out["mean"], 2.0)

    def test_all_missing(self):
        out = bucket_csv("v\nNA\n", "v", [0, 1])
        self.assertEqual(out, {
            "count": 0, "missing": 1, "counts": [0, 0, 0],
            "min": None, "max": None, "mean": None,
        })
''',
r'''from app.csvstats import bucket_csv


class TestBucketCsvHidden(unittest.TestCase):
    def test_boundary_placement_negative_edges_and_mean_half_up(self):
        text = "v\n-10\n-1\n0\n10\n"
        out = bucket_csv(text, "v", [-10, 0, 10])
        self.assertEqual(out["counts"], [0, 2, 1, 1])
        self.assertEqual(out["mean"], -0.25)
        out2 = bucket_csv("v\n0.125\n", "v", [1])
        self.assertEqual(out2["mean"], 0.13)
        self.assertEqual(out2["counts"], [1, 0])

    def test_custom_missing_and_ignored_other_columns(self):
        text = "v,other\n2,not-a-number\nn/a,x\n"
        out = bucket_csv(text, "v", [0, 2], missing_tokens=("n/a",))
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["missing"], 1)
        self.assertEqual(out["counts"], [0, 0, 1])

    def test_errors(self):
        with self.assertRaises(ValueError):
            bucket_csv("v\n1\n", "v", [0, 0])
        with self.assertRaises(ValueError):
            bucket_csv("v\n1\n", "v", [True])
        with self.assertRaises(ValueError):
            bucket_csv("v\n1\n", "v", [1, 2], missing_tokens="NA")
        with self.assertRaises(ValueError):
            bucket_csv("v\n1\noops\n", "v", [1])
        with self.assertRaises(ValueError):
            bucket_csv("v\n1\n", "x", [1])
        with self.assertRaises(ValueError):
            bucket_csv("", "v", [1])
        with self.assertRaises(ValueError):
            bucket_csv("v\n1,2\n", "v", [1])
''')


def main():
    expected = sorted(TASKS['feature'])
    generated = 0
    for bank in ['B', 'C', 'D', 'E']:
        items = BANK_TASKS.get(bank, [])
        ids = sorted(item['task_id'] for item in items)
        if ids != expected:
            raise SystemExit(f'bank {bank} task ids mismatch: {ids} vs {expected}')
        for item in items:
            module = item['module']
            repo_files = {
                'app/__init__.py': '"""Feature fixture package."""\n',
                f'app/{module}.py': item['stub'].strip() + '\n',
                f'tests/test_{module}.py': item['visible'].strip() + '\n',
            }
            reference_changes = {f'app/{module}.py': item['ref'].strip() + '\n'}
            hidden_tests = {
                f'test_{module}_hidden.py': hidden_preamble() + item['hidden'].strip() + '\n',
            }
            emit(bank, 'feature', item['task_id'], item['title'], item['prompt'],
                 repo_files, reference_changes, hidden_tests)
            generated += 1
    print(f'generated {generated} feature tasks across 4 banks')


if __name__ == '__main__':
    main()

