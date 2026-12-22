#!/usr/bin/env python3
"""Generate 4 banks (B,C,D,E) x 8 independent bugfix tasks for AIHub benchmark."""
import sys, textwrap
sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

D = textwrap.dedent
TASK_IDS = TASKS['bugfix']
BANKS = ['B', 'C', 'D', 'E']
SPECS = []

def spec(bank, idx, module, title, prompt, buggy, fixed, visible, hidden):
    SPECS.append(dict(bank=bank, idx=idx, task_id=TASK_IDS[idx], theme=THEMES[bank][idx],
                      module=module, title=title, prompt=prompt, buggy=buggy, fixed=fixed,
                      visible=visible, hidden=hidden))

# ==================== BANK B ====================

spec("B", 0, "stock_allocator", "Inventory reservation-aware stock allocation",
     prompt=D("""
The repository contains a buggy implementation of stock_allocator.py for an inventory team.
Fix it so it satisfies this contract:

- allocate(orders, on_hand, reserved=0) accepts orders as an iterable of (order_id, quantity) pairs and integer on_hand and reserved values.
- Raise ValueError if on_hand < 0, reserved < 0, or any order quantity < 0.
- Available stock is max(0, on_hand - reserved). Process orders in the given order, taking take = min(quantity, available) for each order, reducing available by take, and returning a list of (order_id, take, quantity - take) tuples in the same order as the input.
- Do not mutate the input orders.
- Edge cases: reserved may exceed on_hand (available becomes 0); zero quantities still appear in the result with take=0 and shortage=0.
"""),
     buggy=D("""
def allocate(orders, on_hand, reserved=0):
    available = on_hand
    result = []
    for order_id, quantity in orders:
        take = min(quantity, max(0, available))
        available -= take
        result.append((order_id, take, quantity - take))
    return result
"""),
     fixed=D("""
def allocate(orders, on_hand, reserved=0):
    if on_hand < 0 or reserved < 0:
        raise ValueError("on_hand and reserved must be nonnegative")
    available = max(0, on_hand - reserved)
    result = []
    for order_id, quantity in orders:
        if quantity < 0:
            raise ValueError("quantity must be nonnegative")
        take = min(quantity, available)
        available -= take
        result.append((order_id, take, quantity - take))
    return result
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stock_allocator import allocate

class TestStockAllocator(unittest.TestCase):
    def test_reserved_stock_is_respected(self):
        self.assertEqual(
            allocate([("A", 4), ("B", 5)], on_hand=10, reserved=3),
            [("A", 4, 0), ("B", 3, 2)],
        )
"""),
     hidden=D("""
import unittest
from stock_allocator import allocate

class TestStockAllocatorHidden(unittest.TestCase):
    def test_reserved_exceeds_on_hand(self):
        self.assertEqual(allocate([("X", 2)], 3, reserved=8), [("X", 0, 2)])

    def test_zero_and_partial_orders(self):
        self.assertEqual(
            allocate([("A", 0), ("B", 3), ("C", 2)], 3, reserved=0),
            [("A", 0, 0), ("B", 3, 0), ("C", 0, 2)],
        )

    def test_negative_inputs_raise(self):
        with self.assertRaises(ValueError):
            allocate([("A", 1)], -1, 0)
        with self.assertRaises(ValueError):
            allocate([("A", 1)], 5, -1)
        with self.assertRaises(ValueError):
            allocate([("A", -2)], 5, 0)
"""))

spec("B", 1, "clinic_schedule", "Clinic appointment slot generation",
     prompt=D("""
The repository contains a buggy implementation of clinic_schedule.py for a clinic scheduling desk.
Fix it so it satisfies this contract:

- available_slots(work_start, work_end, busy, duration, step=15) works in integer minutes representing half-open intervals [start, end).
- Raise ValueError if work_end <= work_start, duration <= 0, or step <= 0.
- Candidate start times are work_start + k*step for k >= 0 while candidate + duration <= work_end.
- busy is an iterable of half-open intervals (start, end); it may be unsorted or overlapping. A candidate [t, t+duration) is valid iff it does not overlap any busy interval. Half-open intervals that merely touch at an endpoint do NOT overlap.
- Return the sorted list of valid candidate start times.
"""),
     buggy=D("""
def available_slots(work_start, work_end, busy, duration, step=15):
    slots = []
    for t in range(work_start, work_end - duration, step):
        if any(t <= e and s <= t + duration for s, e in busy):
            continue
        slots.append(t)
    return slots
"""),
     fixed=D("""
def available_slots(work_start, work_end, busy, duration, step=15):
    if work_end <= work_start or duration <= 0 or step <= 0:
        raise ValueError("invalid scheduling parameters")
    slots = []
    t = work_start
    while t + duration <= work_end:
        ok = True
        for s, e in busy:
            if t < e and s < t + duration:
                ok = False
                break
        if ok:
            slots.append(t)
        t += step
    return slots
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from clinic_schedule import available_slots

class TestClinicSchedule(unittest.TestCase):
    def test_includes_last_possible_start(self):
        self.assertEqual(available_slots(0, 60, [], 30, 30), [0, 30])
"""),
     hidden=D("""
import unittest
from clinic_schedule import available_slots

class TestClinicScheduleHidden(unittest.TestCase):
    def test_touching_busy_interval_is_allowed(self):
        self.assertEqual(available_slots(0, 60, [(30, 45)], 30, 30), [0])

    def test_unsorted_overlapping_busy_intervals(self):
        self.assertEqual(available_slots(0, 50, [(20, 30), (10, 25)], 20, 10), [30])

    def test_validation(self):
        with self.assertRaises(ValueError):
            available_slots(10, 10, [], 5)
        with self.assertRaises(ValueError):
            available_slots(0, 30, [], 0)
        with self.assertRaises(ValueError):
            available_slots(0, 30, [], 10, 0)
"""))

spec("B", 2, "loan_fines", "Library overdue fine with closed days and grace",
     prompt=D("""
The repository contains a buggy implementation of loan_fines.py for a library circulation desk.
Fix it so it satisfies this contract:

- fine_for(due_date, return_date, daily_rate, grace_days=0, max_fine=None, closed_weekdays=()) uses datetime.date values.
- Raise ValueError if daily_rate < 0 or grace_days < 0.
- If return_date <= due_date, return 0.
- Walk each calendar day d from due_date + 1 day through return_date inclusive.
- Days whose weekday() is in closed_weekdays (Monday=0 .. Sunday=6) are skipped entirely: they are never charged and do NOT consume grace days.
- On each open day, if grace remaining > 0, consume one grace day; otherwise add daily_rate to the fine.
- If max_fine is not None, cap the returned fine at max_fine.
- Return an integer amount.
"""),
     buggy=D("""
def fine_for(due_date, return_date, daily_rate, grace_days=0, max_fine=None, closed_weekdays=()):
    days = (return_date - due_date).days
    chargeable = max(0, days - grace_days) * daily_rate
    if max_fine is not None and chargeable > max_fine:
        chargeable = max_fine
    return chargeable
"""),
     fixed=D("""
from datetime import timedelta

def fine_for(due_date, return_date, daily_rate, grace_days=0, max_fine=None, closed_weekdays=()):
    if daily_rate < 0 or grace_days < 0:
        raise ValueError("daily_rate and grace_days must be nonnegative")
    if return_date <= due_date:
        return 0
    closed = set(closed_weekdays)
    d = due_date + timedelta(days=1)
    grace_left = grace_days
    total = 0
    while d <= return_date:
        if d.weekday() not in closed:
            if grace_left > 0:
                grace_left -= 1
            else:
                total += daily_rate
        d += timedelta(days=1)
    if max_fine is not None:
        total = min(total, max_fine)
    return total
"""),
     visible=D("""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from loan_fines import fine_for

class TestLoanFines(unittest.TestCase):
    def test_closed_weekend_days_are_skipped(self):
        due = date(2025, 1, 6)
        returned = date(2025, 1, 13)
        self.assertEqual(fine_for(due, returned, 2, grace_days=1, closed_weekdays=(5, 6)), 8)
"""),
     hidden=D("""
import unittest
from datetime import date
from loan_fines import fine_for

class TestLoanFinesHidden(unittest.TestCase):
    def test_closed_days_also_not_charged(self):
        self.assertEqual(
            fine_for(date(2025, 1, 3), date(2025, 1, 8), 4, grace_days=1, closed_weekdays=(5, 6)),
            8,
        )

    def test_cap_applies(self):
        self.assertEqual(
            fine_for(date(2025, 1, 6), date(2025, 1, 9), 10, grace_days=1, max_fine=15),
            15,
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            fine_for(date(2025, 1, 1), date(2025, 1, 2), -1)
        with self.assertRaises(ValueError):
            fine_for(date(2025, 1, 1), date(2025, 1, 2), 1, grace_days=-1)
"""))

spec("B", 3, "transit_router", "Transit earliest arrival with unsorted trips",
     prompt=D("""
The repository contains a buggy implementation of transit_router.py for a city transit trip planner.
Fix it so it satisfies this contract:

- earliest_arrival(trips, start_time, origin, target) uses integer minutes.
- trips is an iterable of (from_stop, to_stop, depart, arrive); raise ValueError if any trip has arrive < depart.
- A traveler may board any trip whose depart >= the earliest time they can be at from_stop, and arrives at to_stop at the trip's arrive time. Trips may be given in any order.
- If origin == target, return start_time. Otherwise return the earliest possible arrival time at target as an int, or None if target is unreachable.
- Transfers are allowed with no waiting penalty beyond having to wait until the next trip's departure.
"""),
     buggy=D("""
def earliest_arrival(trips, start_time, origin, target):
    best = {origin: start_time}
    for frm, to, depart, arrive in trips:
        if frm in best and best[frm] < depart:
            if to not in best or arrive < best[to]:
                best[to] = arrive
    return best.get(target)
"""),
     fixed=D("""
def earliest_arrival(trips, start_time, origin, target):
    trips = list(trips)
    for frm, to, depart, arrive in trips:
        if arrive < depart:
            raise ValueError("trip arrives before departure")
    if origin == target:
        return start_time
    best = {origin: start_time}
    for frm, to, depart, arrive in sorted(trips, key=lambda t: (t[2], t[3])):
        if frm in best and best[frm] <= depart:
            if to not in best or arrive < best[to]:
                best[to] = arrive
    return best.get(target)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transit_router import earliest_arrival

class TestTransitRouter(unittest.TestCase):
    def test_exact_departure_boarding(self):
        trips = [("A", "B", 0, 5), ("B", "C", 5, 10)]
        self.assertEqual(earliest_arrival(trips, 0, "A", "C"), 10)
"""),
     hidden=D("""
import unittest
from transit_router import earliest_arrival

class TestTransitRouterHidden(unittest.TestCase):
    def test_unsorted_trips_multi_transfer(self):
        trips = [("B", "C", 5, 10), ("A", "B", 0, 5)]
        self.assertEqual(earliest_arrival(trips, 0, "A", "C"), 10)

    def test_origin_equals_target_and_unreachable(self):
        self.assertEqual(earliest_arrival([], 42, "A", "A"), 42)
        self.assertIsNone(earliest_arrival([("A", "B", 0, 5)], 0, "A", "C"))

    def test_invalid_trip_raises(self):
        with self.assertRaises(ValueError):
            earliest_arrival([("A", "B", 10, 5)], 0, "A", "B")
"""))

spec("B", 4, "battery_dispatch", "Battery state-of-charge simulation",
     prompt=D("""
The repository contains a buggy implementation of battery_dispatch.py for a grid energy storage controller.
Fix it so it satisfies this contract:

- simulate(capacity, initial, power_series, efficiency=1.0) models a battery step by step.
- Raise ValueError if capacity < 0, initial < 0, initial > capacity, or efficiency is not in the interval (0, 1].
- Return a list of state-of-charge floats, one per power value, in input order.
- For each step power p: if p >= 0, charge by p * efficiency and clamp the result to at most capacity; if p < 0, discharge by |p| (do NOT multiply discharge power by efficiency) and clamp the result to at least 0.0.
- Clamping happens after every step, not only at the end.
"""),
     buggy=D("""
def simulate(capacity, initial, power_series, efficiency=1.0):
    soc = float(initial)
    out = []
    for p in power_series:
        soc = soc + p * efficiency
        out.append(soc)
    return out
"""),
     fixed=D("""
def simulate(capacity, initial, power_series, efficiency=1.0):
    if capacity < 0 or initial < 0 or initial > capacity:
        raise ValueError("invalid battery state")
    if not (0 < efficiency <= 1):
        raise ValueError("efficiency must be in (0, 1]")
    soc = float(initial)
    out = []
    for p in power_series:
        if p >= 0:
            soc = min(float(capacity), soc + p * efficiency)
        else:
            soc = max(0.0, soc + p)
        out.append(soc)
    return out
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from battery_dispatch import simulate

class TestBatteryDispatch(unittest.TestCase):
    def test_charge_is_clamped_at_capacity(self):
        self.assertEqual(simulate(100, 50, [80], 1.0), [100.0])
"""),
     hidden=D("""
import unittest
from battery_dispatch import simulate

class TestBatteryDispatchHidden(unittest.TestCase):
    def test_discharge_floor_and_charge_efficiency(self):
        res = simulate(100, 50, [-80, 10], efficiency=0.5)
        self.assertAlmostEqual(res[0], 0.0)
        self.assertAlmostEqual(res[1], 5.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            simulate(10, 20, [])
        with self.assertRaises(ValueError):
            simulate(10, 5, [], efficiency=1.5)
        with self.assertRaises(ValueError):
            simulate(10, -1, [])
"""))

spec("B", 5, "priority_scheduler", "Factory priority job scheduling",
     prompt=D("""
The repository contains a buggy implementation of priority_scheduler.py for a factory job dispatcher.
Fix it so it satisfies this contract:

- schedule(jobs) accepts an iterable of dicts with keys: id (string), priority (int; higher value means more important), submitted (int; lower means submitted earlier), and optional cancelled (bool, default False).
- Exclude jobs with cancelled=True.
- Order remaining jobs by priority descending, then submitted ascending, then id ascending. Return the list of job ids in that order.
- Do not mutate the caller's job dicts or rely on the input order for tie-breaking.
"""),
     buggy=D("""
def schedule(jobs):
    active = [j for j in jobs]
    active.sort(key=lambda j: (-j["priority"],))
    return [j["id"] for j in active]
"""),
     fixed=D("""
def schedule(jobs):
    active = [j for j in jobs if not j.get("cancelled", False)]
    active.sort(key=lambda j: (-j["priority"], j["submitted"], j["id"]))
    return [j["id"] for j in active]
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from priority_scheduler import schedule

class TestPriorityScheduler(unittest.TestCase):
    def test_priority_and_cancelled_filter(self):
        jobs = [
            {"id": "j1", "priority": 1, "submitted": 1},
            {"id": "j2", "priority": 3, "submitted": 2},
            {"id": "j3", "priority": 2, "submitted": 3, "cancelled": True},
        ]
        self.assertEqual(schedule(jobs), ["j2", "j1"])
"""),
     hidden=D("""
import unittest
from priority_scheduler import schedule

class TestPrioritySchedulerHidden(unittest.TestCase):
    def test_tie_breaking_by_submitted_then_id(self):
        jobs = [
            {"id": "b", "priority": 2, "submitted": 5},
            {"id": "a", "priority": 2, "submitted": 5},
            {"id": "c", "priority": 2, "submitted": 1},
            {"id": "d", "priority": -1, "submitted": 0},
        ]
        self.assertEqual(schedule(jobs), ["c", "a", "b", "d"])

    def test_empty_and_all_cancelled(self):
        self.assertEqual(schedule([]), [])
        self.assertEqual(schedule([{"id": "x", "priority": 1, "submitted": 0, "cancelled": True}]), [])
"""))

spec("B", 6, "grade_weighting", "School weighted grade with dropped lowest",
     prompt=D("""
The repository contains a buggy implementation of grade_weighting.py for a school grading system.
Fix it so it satisfies this contract:

- weighted_percent(entries, drop_lowest=0) accepts entries as an iterable of (label, score, weight) tuples where score is an int 0..100 and weight is a positive int.
- Raise ValueError if drop_lowest < 0, any score is outside 0..100, or any weight <= 0.
- Drop the first drop_lowest entries when entries are ordered by (score ascending, original index ascending). If drop_lowest >= number of entries, no entries remain and the function returns 0.
- For the remaining entries compute sum(score*weight) / sum(weight) and return the nearest integer percentage, rounding exact .5 values UP (half-up), not truncating.
- Return an int.
"""),
     buggy=D("""
def weighted_percent(entries, drop_lowest=0):
    indexed = list(enumerate(entries))
    indexed.sort(key=lambda pair: (pair[1][1], pair[0]))
    kept = [pair[1] for pair in indexed[drop_lowest:]]
    total_weight = sum(weight for _, _, weight in entries)
    num = sum(score * weight for _, score, weight in kept)
    return int(num / total_weight)
"""),
     fixed=D("""
def weighted_percent(entries, drop_lowest=0):
    if drop_lowest < 0:
        raise ValueError("drop_lowest must be nonnegative")
    entries = list(entries)
    for label, score, weight in entries:
        if not (0 <= score <= 100):
            raise ValueError("score out of range")
        if weight <= 0:
            raise ValueError("weight must be positive")
    indexed = list(enumerate(entries))
    indexed.sort(key=lambda pair: (pair[1][1], pair[0]))
    kept = [pair[1] for pair in indexed[drop_lowest:]]
    if not kept:
        return 0
    num = sum(score * weight for _, score, weight in kept)
    den = sum(weight for _, _, weight in kept)
    return (2 * num + den) // (2 * den)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from grade_weighting import weighted_percent

class TestGradeWeighting(unittest.TestCase):
    def test_drop_lowest_uses_only_kept_weights(self):
        entries = [("q1", 80, 1), ("q2", 100, 1), ("exam", 90, 2)]
        self.assertEqual(weighted_percent(entries, drop_lowest=1), 93)
"""),
     hidden=D("""
import unittest
from grade_weighting import weighted_percent

class TestGradeWeightingHidden(unittest.TestCase):
    def test_half_up_rounding(self):
        self.assertEqual(weighted_percent([("a", 89, 1), ("b", 90, 1)]), 90)

    def test_drop_all_returns_zero(self):
        self.assertEqual(weighted_percent([("a", 50, 2)], drop_lowest=3), 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            weighted_percent([("a", 101, 1)])
        with self.assertRaises(ValueError):
            weighted_percent([("a", 50, 0)])
        with self.assertRaises(ValueError):
            weighted_percent([("a", 50, 1)], drop_lowest=-1)
"""))

spec("B", 7, "accrual_windows", "Banking accrual interval merging and coverage",
     prompt=D("""
The repository contains a buggy implementation of accrual_windows.py for a bank interest accrual system.
Fix it so it satisfies this contract:

- merge_intervals(intervals) takes half-open integer intervals (start, end). Drop intervals with end <= start. Merge intervals that overlap OR are adjacent (next start <= current end) and return a sorted list of merged (start, end) tuples.
- covered_length(intervals, start, end) returns the integer length of the intersection of the union of intervals with the half-open query window [start, end). Return 0 when end <= start. It must not double-count overlapping input intervals.
- Inputs may be unsorted and may contain duplicate or overlapping intervals.
"""),
     buggy=D("""
def merge_intervals(intervals):
    items = sorted(intervals)
    out = []
    for s, e in items:
        if not out or s >= out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def covered_length(intervals, start, end):
    total = 0
    for s, e in intervals:
        lo = max(s, start)
        hi = min(e, end)
        if hi > lo:
            total += hi - lo
    return total
"""),
     fixed=D("""
def merge_intervals(intervals):
    items = sorted((s, e) for s, e in intervals if e > s)
    out = []
    for s, e in items:
        if not out or s > out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def covered_length(intervals, start, end):
    if end <= start:
        return 0
    total = 0
    for s, e in merge_intervals(intervals):
        lo = max(s, start)
        hi = min(e, end)
        if hi > lo:
            total += hi - lo
    return total
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from accrual_windows import merge_intervals, covered_length

class TestAccrualWindows(unittest.TestCase):
    def test_adjacent_merge_and_covered_length(self):
        self.assertEqual(merge_intervals([(0, 5), (5, 10), (12, 15)]), [(0, 10), (12, 15)])
        self.assertEqual(covered_length([(0, 5), (3, 8)], 0, 10), 8)
"""),
     hidden=D("""
import unittest
from accrual_windows import merge_intervals, covered_length

class TestAccrualWindowsHidden(unittest.TestCase):
    def test_empty_and_reversed_intervals_dropped(self):
        self.assertEqual(merge_intervals([(0, 2), (5, 3), (4, 4), (2, 5)]), [(0, 5)])

    def test_covered_length_clips_and_deduplicates(self):
        self.assertEqual(covered_length([(0, 10), (2, 4)], 2, 9), 7)
        self.assertEqual(covered_length([(0, 5)], 5, 5), 0)
        self.assertEqual(covered_length([(0, 5)], 7, 9), 0)
"""))

# ==================== BANK C ====================

spec("C", 0, "parcel_manifest", "Logistics parcel manifest consolidation",
     prompt=D("""
The repository contains a buggy implementation of parcel_manifest.py for a logistics manifest team.
Fix it so it satisfies this contract:

- consolidate(text) parses a multi-line manifest string.
- For each line: strip surrounding whitespace; ignore blank lines and lines starting with '#'.
- Every other line must be exactly "SKU,COUNT": split on ',' into exactly 2 parts; SKU must be non-empty after stripping; COUNT must parse as an integer. Raise ValueError for malformed lines, empty SKU, or negative COUNT.
- Sum counts for duplicate SKUs. Return a list of (sku, total_count) tuples sorted by SKU ascending, omitting SKUs whose final count is 0.
- Do not mutate global state.
"""),
     buggy=D("""
def consolidate(text):
    totals = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        sku, cnt = line.split(",")
        totals[sku.strip()] = int(cnt)
    return sorted((sku, cnt) for sku, cnt in totals.items())
"""),
     fixed=D("""
def consolidate(text):
    totals = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(",")
        if len(parts) != 2:
            raise ValueError("invalid manifest line: " + raw)
        sku = parts[0].strip()
        if not sku:
            raise ValueError("empty sku")
        try:
            qty = int(parts[1].strip())
        except ValueError:
            raise ValueError("invalid count: " + raw)
        if qty < 0:
            raise ValueError("negative count")
        totals[sku] = totals.get(sku, 0) + qty
    return sorted((sku, qty) for sku, qty in totals.items() if qty > 0)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parcel_manifest import consolidate

class TestParcelManifest(unittest.TestCase):
    def test_duplicate_skus_are_summed(self):
        self.assertEqual(consolidate("A,2\\nB,1\\nA,3\\n"), [("A", 5), ("B", 1)])
"""),
     hidden=D("""
import unittest
from parcel_manifest import consolidate

class TestParcelManifestHidden(unittest.TestCase):
    def test_comments_blank_and_whitespace(self):
        text = "  # note\\n\\n A , 2 \\nA, 1\\nB, 0\\n"
        self.assertEqual(consolidate(text), [("A", 3)])

    def test_negative_and_malformed_raise(self):
        with self.assertRaises(ValueError):
            consolidate("A,-1\\n")
        with self.assertRaises(ValueError):
            consolidate("A,1,2\\n")
        with self.assertRaises(ValueError):
            consolidate("A,notanint\\n")
"""))

spec("C", 1, "vital_alerts", "Hospital vital-sign sustained alert runs",
     prompt=D("""
The repository contains a buggy implementation of vital_alerts.py for a hospital monitoring ward.
Fix it so it satisfies this contract:

- alert_indices(values, low=60, high=100, sustain=2) scans a sequence of numeric vital readings.
- Raise ValueError if sustain < 1 or low > high.
- A reading is abnormal iff v < low or v > high (values equal to low or high are NORMAL).
- Find maximal consecutive runs of abnormal readings. For every run whose length is at least sustain, include ALL of its indices. Return the sorted list of included indices.
- If no run qualifies, return [] (empty input returns []).
"""),
     buggy=D("""
def alert_indices(values, low=60, high=100, sustain=2):
    out = []
    run = 0
    for i, v in enumerate(values):
        if v <= low or v >= high:
            run += 1
            if run >= sustain:
                out.append(i)
        else:
            run = 0
    return out
"""),
     fixed=D("""
def alert_indices(values, low=60, high=100, sustain=2):
    if sustain < 1:
        raise ValueError("sustain must be at least 1")
    if low > high:
        raise ValueError("low must not exceed high")
    out = []
    run = []
    for i, v in enumerate(values):
        if v < low or v > high:
            run.append(i)
        else:
            if len(run) >= sustain:
                out.extend(run)
            run = []
    if len(run) >= sustain:
        out.extend(run)
    return out
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vital_alerts import alert_indices

class TestVitalAlerts(unittest.TestCase):
    def test_whole_qualifying_run_is_reported(self):
        self.assertEqual(alert_indices([110, 120, 70], 60, 100, 2), [0, 1])
"""),
     hidden=D("""
import unittest
from vital_alerts import alert_indices

class TestVitalAlertsHidden(unittest.TestCase):
    def test_threshold_equality_is_normal(self):
        self.assertEqual(alert_indices([60, 100, 59, 101], 60, 100, 1), [2, 3])

    def test_multiple_runs_and_validation(self):
        self.assertEqual(
            alert_indices([50, 55, 70, 120, 130, 140, 70], 60, 100, 2),
            [0, 1, 3, 4, 5],
        )
        with self.assertRaises(ValueError):
            alert_indices([120], 60, 100, 0)
        with self.assertRaises(ValueError):
            alert_indices([120], 100, 60, 2)
"""))

spec("C", 2, "artifact_search", "Museum catalog token search and ranking",
     prompt=D("""
The repository contains a buggy implementation of artifact_search.py for a museum collection catalog.
Fix it so it satisfies this contract:

- search_catalog(items, query) accepts items as a list of dicts with keys id (str), title (str), and optional tags (list of str).
- Tokenize any string into lowercase alphanumeric tokens using runs matching [a-z0-9]+ after lowercasing. Query tokens are a set of tokens from query.
- An item matches iff EVERY query token appears in the union of the item's title tokens and all tag tokens. An empty query token set matches every item.
- Rank matching items by number of distinct query tokens present in the item's TITLE descending, then by id ascending. Return the list of matching ids.
- Matching and ranking are case-insensitive.
"""),
     buggy=D("""
def search_catalog(items, query):
    tokens = query.split()
    results = []
    for item in items:
        text = item["title"] + " " + " ".join(item.get("tags", []))
        hits = sum(1 for t in tokens if t in text)
        if hits > 0:
            results.append((item["id"], hits))
    results.sort(key=lambda x: x[1], reverse=True)
    return [rid for rid, _ in results]
"""),
     fixed=D("""
import re

def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def search_catalog(items, query):
    q = _tokens(query)
    results = []
    for item in items:
        title_tokens = _tokens(item["title"])
        tag_tokens = set()
        for tag in item.get("tags", []):
            tag_tokens |= _tokens(tag)
        if q <= (title_tokens | tag_tokens):
            title_hits = len(q & title_tokens)
            results.append((-title_hits, item["id"]))
    results.sort()
    return [rid for _, rid in results]
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from artifact_search import search_catalog

class TestArtifactSearch(unittest.TestCase):
    def test_all_query_tokens_are_required(self):
        items = [
            {"id": "m1", "title": "iron vase", "tags": ["antique"]},
            {"id": "m2", "title": "iron coin", "tags": ["roman"]},
        ]
        self.assertEqual(search_catalog(items, "iron vase"), ["m1"])
"""),
     hidden=D("""
import unittest
from artifact_search import search_catalog

class TestArtifactSearchHidden(unittest.TestCase):
    def test_case_insensitive_multi_token_and_ranking(self):
        items = [
            {"id": "x", "title": "Silver Lamp", "tags": ["vintage"]},
            {"id": "y", "title": "Silver Cup", "tags": ["lamp"]},
        ]
        self.assertEqual(search_catalog(items, "LAMP silver"), ["x", "y"])

    def test_title_hits_determine_order_before_id(self):
        items = [
            {"id": "b", "title": "ring", "tags": ["gold"]},
            {"id": "a", "title": "gold ring", "tags": []},
        ]
        self.assertEqual(search_catalog(items, "gold ring"), ["a", "b"])

    def test_empty_query_returns_all_ids_sorted(self):
        items = [
            {"id": "z", "title": "Z", "tags": []},
            {"id": "a", "title": "A", "tags": []},
        ]
        self.assertEqual(search_catalog(items, ""), ["a", "z"])
"""))

spec("C", 3, "fare_tiers", "Railway tiered fare and class surcharge",
     prompt=D("""
The repository contains a buggy implementation of fare_tiers.py for a railway ticketing system.
Fix it so it satisfies this contract:

- fare_cents(distance_km, class_code="standard") returns an integer fare in cents.
- Raise ValueError if distance_km < 0 or class_code is not one of "standard", "first", "sleeper".
- Base fare: 250 cents for distance_km <= 10; otherwise 250 + (min(distance_km, 50) - 10) * 15 + max(0, distance_km - 50) * 10.
- Class: "standard" returns base; "sleeper" returns base * 2; "first" returns base * 3 / 2 rounded to the nearest cent with exact .5 rounded UP (half-up).
- All distances are integer kilometers.
"""),
     buggy=D("""
def fare_cents(distance_km, class_code="standard"):
    if distance_km <= 10:
        base = 250
    elif distance_km <= 50:
        base = 250 + (distance_km - 10) * 15
    else:
        base = 250 + 50 * 15 + (distance_km - 50) * 10
    if class_code == "standard":
        return base
    if class_code == "first":
        return base + base // 2
    if class_code == "sleeper":
        return base * 2
    raise ValueError("unknown class")
"""),
     fixed=D("""
def fare_cents(distance_km, class_code="standard"):
    if distance_km < 0:
        raise ValueError("distance must be nonnegative")
    if distance_km <= 10:
        base = 250
    else:
        base = 250 + (min(distance_km, 50) - 10) * 15 + max(0, distance_km - 50) * 10
    if class_code == "standard":
        return base
    if class_code == "first":
        return (3 * base + 1) // 2
    if class_code == "sleeper":
        return base * 2
    raise ValueError("unknown class")
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fare_tiers import fare_cents

class TestFareTiers(unittest.TestCase):
    def test_distance_above_50_tier(self):
        self.assertEqual(fare_cents(60, "standard"), 250 + 40 * 15 + 10 * 10)
"""),
     hidden=D("""
import unittest
from fare_tiers import fare_cents

class TestFareTiersHidden(unittest.TestCase):
    def test_first_class_half_up_rounding(self):
        # distance 11 -> base 265; 265*1.5 = 397.5 -> 398
        self.assertEqual(fare_cents(11, "first"), 398)

    def test_boundaries_and_sleeper(self):
        self.assertEqual(fare_cents(10, "standard"), 250)
        self.assertEqual(fare_cents(50, "standard"), 850)
        self.assertEqual(fare_cents(60, "sleeper"), 1900)

    def test_validation(self):
        with self.assertRaises(ValueError):
            fare_cents(-1)
        with self.assertRaises(ValueError):
            fare_cents(10, "vip")
"""))

spec("C", 4, "solar_rollup", "Solar telemetry rolling mean with missing values",
     prompt=D("""
The repository contains a buggy implementation of solar_rollup.py for a solar farm telemetry dashboard.
Fix it so it satisfies this contract:

- rolling_mean(values, window=3) returns a list of the same length as values.
- Raise ValueError if window <= 0.
- None values and negative values (sensor error sentinels) are MISSING and must be excluded from the average.
- For each index i, consider the slice values[max(0, i-window+1) : i+1] (up to window most recent entries). If it contains no valid non-negative numeric values, output None. Otherwise output the arithmetic mean of the valid values in that slice (divide by the count of valid values, NOT by window).
- Return floats for numeric means and None for all-missing windows.
"""),
     buggy=D("""
def rolling_mean(values, window=3):
    out = []
    for i in range(len(values)):
        sl = values[max(0, i - window + 1):i + 1]
        valid = [v for v in sl if v is not None]
        if not valid:
            out.append(None)
        else:
            out.append(sum(valid) / window)
    return out
"""),
     fixed=D("""
def rolling_mean(values, window=3):
    if window <= 0:
        raise ValueError("window must be positive")
    out = []
    for i in range(len(values)):
        sl = values[max(0, i - window + 1):i + 1]
        valid = [v for v in sl if v is not None and v >= 0]
        if not valid:
            out.append(None)
        else:
            out.append(sum(valid) / len(valid))
    return out
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solar_rollup import rolling_mean

class TestSolarRollup(unittest.TestCase):
    def test_partial_leading_window_divides_by_valid_count(self):
        self.assertEqual(rolling_mean([10, 20], 3), [10.0, 15.0])
"""),
     hidden=D("""
import unittest
from solar_rollup import rolling_mean

class TestSolarRollupHidden(unittest.TestCase):
    def test_negative_sentinel_and_none_are_missing(self):
        res = rolling_mean([5, -1, 15], 2)
        self.assertAlmostEqual(res[0], 5.0)
        self.assertAlmostEqual(res[1], 5.0)
        self.assertAlmostEqual(res[2], 15.0)
        self.assertEqual(rolling_mean([None, -5, None], 2), [None, None, None])

    def test_validation(self):
        with self.assertRaises(ValueError):
            rolling_mean([1, 2], 0)
        with self.assertRaises(ValueError):
            rolling_mean([1, 2], -1)
"""))

spec("C", 5, "batch_picking", "Warehouse FEFO batch picking with expiry cutoff",
     prompt=D("""
The repository contains a buggy implementation of batch_picking.py for a warehouse FEFO picking system.
Fix it so it satisfies this contract:

- pick_batches(batches, quantity, today) accepts batches as an iterable of dicts with keys lot (str), qty (int), expiry (datetime.date).
- Raise ValueError if quantity < 0 or any batch qty < 0.
- Batches with expiry < today are expired and unusable; expiry == today IS usable.
- Consider usable batches sorted by (expiry ascending, lot ascending) and pick greedily up to quantity. Produce a list of (lot, taken) for batches with taken > 0.
- Return (picks, shortage) where shortage is the unfulfilled quantity remaining. If quantity == 0 return ([], 0). Do not mutate input dicts.
"""),
     buggy=D("""
def pick_batches(batches, quantity, today):
    ordered = sorted(batches, key=lambda b: b["expiry"], reverse=True)
    remaining = quantity
    picks = []
    for b in ordered:
        if b["expiry"] <= today:
            continue
        take = min(remaining, b["qty"])
        if take > 0:
            picks.append((b["lot"], take))
            remaining -= take
        if remaining == 0:
            break
    return picks, remaining
"""),
     fixed=D("""
def pick_batches(batches, quantity, today):
    if quantity < 0:
        raise ValueError("quantity must be nonnegative")
    items = list(batches)
    for b in items:
        if b["qty"] < 0:
            raise ValueError("batch qty must be nonnegative")
    ordered = sorted(
        (b for b in items if b["expiry"] >= today),
        key=lambda b: (b["expiry"], b["lot"]),
    )
    remaining = quantity
    picks = []
    for b in ordered:
        if remaining == 0:
            break
        take = min(remaining, b["qty"])
        if take > 0:
            picks.append((b["lot"], take))
            remaining -= take
    return picks, remaining
"""),
     visible=D("""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from batch_picking import pick_batches

class TestBatchPicking(unittest.TestCase):
    def test_earliest_expiry_is_picked_first(self):
        batches = [
            {"lot": "L2", "qty": 5, "expiry": date(2025, 2, 1)},
            {"lot": "L1", "qty": 5, "expiry": date(2025, 1, 15)},
        ]
        self.assertEqual(
            pick_batches(batches, 7, date(2025, 1, 1)),
            ([("L1", 5), ("L2", 2)], 0),
        )
"""),
     hidden=D("""
import unittest
from datetime import date
from batch_picking import pick_batches

class TestBatchPickingHidden(unittest.TestCase):
    def test_expiry_today_is_usable_and_expired_skipped(self):
        batches = [
            {"lot": "T", "qty": 4, "expiry": date(2025, 3, 1)},
            {"lot": "E", "qty": 4, "expiry": date(2025, 2, 28)},
        ]
        self.assertEqual(pick_batches(batches, 6, date(2025, 3, 1)), ([("T", 4)], 2))

    def test_lot_tiebreak_and_validation(self):
        batches = [
            {"lot": "B", "qty": 3, "expiry": date(2025, 4, 1)},
            {"lot": "A", "qty": 3, "expiry": date(2025, 4, 1)},
        ]
        self.assertEqual(pick_batches(batches, 5, date(2025, 1, 1)), ([("A", 3), ("B", 2)], 0))
        with self.assertRaises(ValueError):
            pick_batches(batches, -1, date(2025, 1, 1))
        with self.assertRaises(ValueError):
            pick_batches([{"lot": "X", "qty": -1, "expiry": date(2025, 4, 1)}], 1, date(2025, 1, 1))
"""))

spec("C", 6, "prereq_order", "Campus course prerequisite planner",
     prompt=D("""
The repository contains a buggy implementation of prereq_order.py for a campus degree planner.
Fix it so it satisfies this contract:

- plan_courses(courses, prereqs) takes an iterable of course code strings and an iterable of (course, prereq) pairs meaning prereq must be completed before course.
- Deduplicate course codes and duplicate prerequisite pairs.
- Raise ValueError if any referenced course or prereq is not in courses, or if the prerequisite graph contains a cycle.
- Return a topological ordering containing every course exactly once. Whenever multiple courses are available (all prerequisites satisfied), always choose the lexicographically smallest course code next (deterministic Kahn min-heap order).
"""),
     buggy=D("""
def plan_courses(courses, prereqs):
    course_list = list(courses)
    graph = {c: [] for c in course_list}
    indeg = {c: 0 for c in course_list}
    for course, prereq in prereqs:
        graph[prereq].append(course)
        indeg[course] += 1
    queue = [c for c in course_list if indeg[c] == 0]
    order = []
    i = 0
    while i < len(queue):
        cur = queue[i]
        i += 1
        order.append(cur)
        for nxt in graph[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    return order
"""),
     fixed=D("""
import heapq

def plan_courses(courses, prereqs):
    course_set = set(courses)
    graph = {c: [] for c in course_set}
    indeg = {c: 0 for c in course_set}
    seen_edges = set()
    for course, prereq in prereqs:
        if course not in course_set or prereq not in course_set:
            raise ValueError("unknown course in prerequisite")
        if (course, prereq) in seen_edges:
            continue
        seen_edges.add((course, prereq))
        graph[prereq].append(course)
        indeg[course] += 1
    heap = [c for c in course_set if indeg[c] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        cur = heapq.heappop(heap)
        order.append(cur)
        for nxt in graph[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                heapq.heappush(heap, nxt)
    if len(order) != len(course_set):
        raise ValueError("cycle detected")
    return order
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prereq_order import plan_courses

class TestPrereqOrder(unittest.TestCase):
    def test_lexicographically_smallest_available_first(self):
        self.assertEqual(plan_courses(["B", "A"], []), ["A", "B"])
"""),
     hidden=D("""
import unittest
from prereq_order import plan_courses

class TestPrereqOrderHidden(unittest.TestCase):
    def test_cycle_and_unknown_course_raise(self):
        with self.assertRaises(ValueError):
            plan_courses(["A", "B"], [("B", "A"), ("A", "B")])
        with self.assertRaises(ValueError):
            plan_courses(["A"], [("A", "X")])

    def test_duplicate_prereq_and_deterministic_order(self):
        self.assertEqual(plan_courses(["B", "A"], [("B", "A"), ("B", "A")]), ["A", "B"])
        self.assertEqual(
            plan_courses(["c", "b", "a"], [("c", "a"), ("c", "b")]),
            ["a", "b", "c"],
        )
"""))

spec("C", 7, "policy_intervals", "Insurance inclusive coverage periods and gaps",
     prompt=D("""
The repository contains a buggy implementation of policy_intervals.py for an insurance claims team.
Fix it so it satisfies this contract:

- Periods are INCLUSIVE integer day intervals (start, end), where both endpoints are covered days.
- merge_periods(periods): drop invalid periods with end < start. Merge periods that overlap or are consecutive (next start <= current end + 1). Return sorted merged (start, end) tuples.
- uncovered_days(periods, query_start, query_end): treat the query as inclusive [query_start, query_end]. If query_end < query_start return []. Otherwise return a sorted list of inclusive (start, end) intervals of days within the query not covered by the union of periods. Coverage outside the query is ignored/clipped.
- Inputs may be unsorted and contain overlapping periods.
"""),
     buggy=D("""
def merge_periods(periods):
    items = sorted(periods)
    out = []
    for s, e in items:
        if not out or s > out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def uncovered_days(periods, query_start, query_end):
    if query_end <= query_start:
        return []
    merged = merge_periods(periods)
    gaps = []
    cursor = query_start
    for s, e in merged:
        if e < query_start:
            continue
        if s > query_end:
            break
        if s > cursor:
            gaps.append((cursor, s - 1))
        cursor = max(cursor, e + 1)
        if cursor > query_end:
            break
    if cursor <= query_end:
        gaps.append((cursor, query_end))
    return gaps
"""),
     fixed=D("""
def merge_periods(periods):
    items = sorted((s, e) for s, e in periods if e >= s)
    out = []
    for s, e in items:
        if not out or s > out[-1][1] + 1:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def uncovered_days(periods, query_start, query_end):
    if query_end < query_start:
        return []
    merged = merge_periods(periods)
    gaps = []
    cursor = query_start
    for s, e in merged:
        if e < query_start:
            continue
        if s > query_end:
            break
        if s > cursor:
            gaps.append((cursor, s - 1))
        cursor = max(cursor, e + 1)
        if cursor > query_end:
            break
    if cursor <= query_end:
        gaps.append((cursor, query_end))
    return gaps
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from policy_intervals import merge_periods, uncovered_days

class TestPolicyIntervals(unittest.TestCase):
    def test_consecutive_periods_merge(self):
        self.assertEqual(merge_periods([(1, 3), (4, 5)]), [(1, 5)])
        self.assertEqual(uncovered_days([(1, 3), (4, 5)], 1, 7), [(6, 7)])
"""),
     hidden=D("""
import unittest
from policy_intervals import merge_periods, uncovered_days

class TestPolicyIntervalsHidden(unittest.TestCase):
    def test_invalid_periods_dropped(self):
        self.assertEqual(merge_periods([(5, 3), (2, 2), (1, 3), (3, 4)]), [(1, 4)])

    def test_single_day_query(self):
        self.assertEqual(uncovered_days([(1, 5)], 7, 7), [(7, 7)])
        self.assertEqual(uncovered_days([(1, 5)], 3, 3), [])

    def test_query_clipping(self):
        self.assertEqual(uncovered_days([(3, 6)], 0, 2), [(0, 2)])
        self.assertEqual(uncovered_days([(3, 6)], 4, 8), [(7, 8)])
"""))

# ==================== BANK D ====================

spec("D", 0, "discount_stack", "Retail stacked discounts with cent rounding",
     prompt=D("""
The repository contains a buggy implementation of discount_stack.py for a retail point-of-sale system.
Fix it so it satisfies this contract:

- apply_discounts(price_cents, discounts) starts from integer price_cents and applies discounts in the given order.
- Raise ValueError if price_cents < 0.
- Each discount is a (kind, value) tuple:
  * ("percent", p): raise ValueError if p < 0 or p > 100. Replace price with round_half_up(price * (100 - p) / 100), i.e. exact .5 cent rounds UP.
  * ("fixed", c): raise ValueError if c < 0. Replace price with max(0, price - c).
  * Any other kind raises ValueError.
- Return the final integer price in cents.
"""),
     buggy=D("""
def apply_discounts(price_cents, discounts):
    price = price_cents
    for kind, value in discounts:
        if kind == "percent":
            price = price * (100 - value) // 100
        elif kind == "fixed":
            price = price - value
        else:
            raise ValueError("unknown discount kind")
    return price
"""),
     fixed=D("""
def apply_discounts(price_cents, discounts):
    if price_cents < 0:
        raise ValueError("price must be nonnegative")
    price = price_cents
    for kind, value in discounts:
        if kind == "percent":
            if value < 0 or value > 100:
                raise ValueError("percent out of range")
            price = (price * (100 - value) + 50) // 100
        elif kind == "fixed":
            if value < 0:
                raise ValueError("fixed discount must be nonnegative")
            price = max(0, price - value)
        else:
            raise ValueError("unknown discount kind")
    return price
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from discount_stack import apply_discounts

class TestDiscountStack(unittest.TestCase):
    def test_fixed_discount_never_goes_negative(self):
        self.assertEqual(apply_discounts(1000, [("fixed", 1500)]), 0)
"""),
     hidden=D("""
import unittest
from discount_stack import apply_discounts

class TestDiscountStackHidden(unittest.TestCase):
    def test_percent_half_up(self):
        self.assertEqual(apply_discounts(99, [("percent", 50)]), 50)
        self.assertEqual(apply_discounts(1, [("percent", 50)]), 1)

    def test_order_and_clamping(self):
        self.assertEqual(
            apply_discounts(1000, [("percent", 10), ("fixed", 950), ("percent", 50)]),
            0,
        )
        self.assertEqual(
            apply_discounts(999, [("percent", 10), ("fixed", 100)]),
            799,
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            apply_discounts(-1, [])
        with self.assertRaises(ValueError):
            apply_discounts(100, [("percent", 101)])
        with self.assertRaises(ValueError):
            apply_discounts(100, [("fixed", -5)])
"""))

spec("D", 1, "refill_dates", "Pharmacy refill date scheduling",
     prompt=D("""
The repository contains a buggy implementation of refill_dates.py for a pharmacy refill scheduler.
Fix it so it satisfies this contract:

- refill_dates(start, days_supply, count, early_days=0) uses datetime.date for start.
- Raise ValueError if days_supply < 1, count < 0, or early_days < 0.
- The interval between consecutive fills is step = max(1, days_supply - early_days) days.
- Return a list of exactly count date objects: [start, start+step, start+2*step, ...]. If count == 0 return [].
- Handle month lengths and leap years via calendar date arithmetic (no month shortcuts).
"""),
     buggy=D("""
from datetime import timedelta

def refill_dates(start, days_supply, count, early_days=0):
    dates = [start]
    for _ in range(1, count):
        dates.append(dates[-1] + timedelta(days=days_supply - early_days + 1))
    return dates
"""),
     fixed=D("""
from datetime import timedelta

def refill_dates(start, days_supply, count, early_days=0):
    if days_supply < 1 or count < 0 or early_days < 0:
        raise ValueError("invalid refill parameters")
    step = max(1, days_supply - early_days)
    return [start + timedelta(days=i * step) for i in range(count)]
"""),
     visible=D("""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from refill_dates import refill_dates

class TestRefillDates(unittest.TestCase):
    def test_basic_thirty_day_supply(self):
        self.assertEqual(
            refill_dates(date(2025, 1, 1), 30, 3),
            [date(2025, 1, 1), date(2025, 1, 31), date(2025, 3, 2)],
        )
"""),
     hidden=D("""
import unittest
from datetime import date
from refill_dates import refill_dates

class TestRefillDatesHidden(unittest.TestCase):
    def test_count_zero_and_early_floor(self):
        self.assertEqual(refill_dates(date(2025, 1, 1), 30, 0), [])
        self.assertEqual(
            refill_dates(date(2025, 1, 1), 7, 3, early_days=10),
            [date(2025, 1, 1), date(2025, 1, 2), date(2025, 1, 3)],
        )

    def test_leap_year_arithmetic(self):
        self.assertEqual(
            refill_dates(date(2024, 2, 28), 2, 3),
            [date(2024, 2, 28), date(2024, 3, 1), date(2024, 3, 3)],
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            refill_dates(date(2025, 1, 1), 0, 1)
        with self.assertRaises(ValueError):
            refill_dates(date(2025, 1, 1), 30, -1)
        with self.assertRaises(ValueError):
            refill_dates(date(2025, 1, 1), 30, 1, early_days=-1)
"""))

spec("D", 2, "isbn_check", "Archive ISBN-10 and ISBN-13 checksum validation",
     prompt=D("""
The repository contains a buggy implementation of isbn_check.py for an archive cataloging tool.
Fix it so it satisfies this contract:

- normalize_isbn(raw) removes all spaces and hyphens and uppercases the result.
- is_valid_isbn(raw) normalizes first, then:
  * Length 10: the first 9 characters must be digits and the last must be a digit or 'X'. The checksum sum_{i=0..9} (10 - i) * value must be divisible by 11, where value is 10 for 'X'.
  * Length 13: all characters must be digits. The checksum sum_{i=0..12} digit_i * (1 if i is even else 3) must be divisible by 10.
  * Any other length or invalid character returns False.
- Return a bool.
"""),
     buggy=D("""
def normalize_isbn(raw):
    return raw.replace(" ", "").upper()

def is_valid_isbn(raw):
    s = normalize_isbn(raw)
    if len(s) == 10 or len(s) == 13:
        return True
    return False
"""),
     fixed=D("""
def normalize_isbn(raw):
    return raw.replace(" ", "").replace("-", "").upper()

def is_valid_isbn(raw):
    s = normalize_isbn(raw)
    if len(s) == 10:
        if not s[:9].isdigit():
            return False
        if not (s[9].isdigit() or s[9] == "X"):
            return False
        total = 0
        for i, ch in enumerate(s):
            value = 10 if ch == "X" else int(ch)
            total += (10 - i) * value
        return total % 11 == 0
    if len(s) == 13:
        if not s.isdigit():
            return False
        total = sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(s))
        return total % 10 == 0
    return False
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from isbn_check import is_valid_isbn

class TestIsbnCheck(unittest.TestCase):
    def test_valid_hyphenated_isbn13(self):
        self.assertTrue(is_valid_isbn("978-0-306-40615-7"))
"""),
     hidden=D("""
import unittest
from isbn_check import normalize_isbn, is_valid_isbn

class TestIsbnCheckHidden(unittest.TestCase):
    def test_normalize_removes_hyphens_and_spaces(self):
        self.assertEqual(normalize_isbn(" 978-0-306 40615-7 "), "9780306406157")

    def test_valid_isbn10_with_x_and_valid_isbn13(self):
        self.assertTrue(is_valid_isbn("0-8044-2957-x"))
        self.assertTrue(is_valid_isbn("9780306406157"))

    def test_invalid_checksums_and_characters(self):
        self.assertFalse(is_valid_isbn("0-306-40615-3"))
        self.assertFalse(is_valid_isbn("0306406153"))
        self.assertFalse(is_valid_isbn("9780306406158"))
        self.assertFalse(is_valid_isbn("978030640615X"))
"""))

spec("D", 3, "dim_weight", "Shipping dimensional and billable weight",
     prompt=D("""
The repository contains a buggy implementation of dim_weight.py for a shipping carrier rating engine.
Fix it so it satisfies this contract:

- billable_weight_g(length_cm, width_cm, height_cm, actual_g, divisor=5000) returns integer grams.
- Raise ValueError if any dimension < 0, actual_g < 0, or divisor <= 0.
- volumetric_grams = ceil(length_cm * width_cm * height_cm * 1000 / divisor) using exact integer arithmetic (round up).
- billable = max(actual_g, volumetric_grams).
- Round billable UP to the nearest 500 grams: ((billable + 499) // 500) * 500. Zero stays zero.
"""),
     buggy=D("""
def billable_weight_g(length_cm, width_cm, height_cm, actual_g, divisor=5000):
    volume = length_cm * width_cm * height_cm
    dim_g = (volume * 1000) // divisor
    billable = max(actual_g, dim_g)
    return (billable // 500) * 500
"""),
     fixed=D("""
def billable_weight_g(length_cm, width_cm, height_cm, actual_g, divisor=5000):
    if length_cm < 0 or width_cm < 0 or height_cm < 0 or actual_g < 0 or divisor <= 0:
        raise ValueError("invalid weight parameters")
    volume = length_cm * width_cm * height_cm
    dim_g = (volume * 1000 + divisor - 1) // divisor
    billable = max(actual_g, dim_g)
    return ((billable + 499) // 500) * 500
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dim_weight import billable_weight_g

class TestDimWeight(unittest.TestCase):
    def test_billable_weight_rounds_up_to_500g(self):
        self.assertEqual(billable_weight_g(30, 20, 10, 1000, 5000), 1500)
"""),
     hidden=D("""
import unittest
from dim_weight import billable_weight_g

class TestDimWeightHidden(unittest.TestCase):
    def test_volumetric_ceil(self):
        # 11*11*11*1000/5000 = 266.2 -> 267 -> round up to 500
        self.assertEqual(billable_weight_g(11, 11, 11, 0, 5000), 500)

    def test_actual_weight_dominates_and_rounds_up(self):
        self.assertEqual(billable_weight_g(10, 10, 10, 1800, 5000), 2000)
        self.assertEqual(billable_weight_g(10, 10, 10, 0, 5000), 500)

    def test_validation(self):
        with self.assertRaises(ValueError):
            billable_weight_g(10, 10, 10, 100, 0)
        with self.assertRaises(ValueError):
            billable_weight_g(-1, 10, 10, 100)
"""))

spec("D", 4, "meter_usage", "Utility meter rollover and tiered billing",
     prompt=D("""
The repository contains a buggy implementation of meter_usage.py for a utility billing system.
Fix it so it satisfies this contract:

- meter_usage(previous, current, rollover=100000): raise ValueError if rollover <= 0 or readings are outside [0, rollover). If current >= previous return current - previous; otherwise the meter rolled over, so return current + rollover - previous.
- tiered_charge(units): raise ValueError if units < 0. Units are charged in integer cents as: first 100 units at 20 cents/unit; next 200 units (up to 300 total) at 15 cents/unit; units above 300 at 10 cents/unit. Return an int.
"""),
     buggy=D("""
def meter_usage(previous, current, rollover=100000):
    return current - previous

def tiered_charge(units):
    if units <= 100:
        return units * 20
    return 100 * 20 + (units - 100) * 10
"""),
     fixed=D("""
def meter_usage(previous, current, rollover=100000):
    if rollover <= 0 or previous < 0 or current < 0 or previous >= rollover or current >= rollover:
        raise ValueError("invalid meter readings")
    if current >= previous:
        return current - previous
    return current + rollover - previous

def tiered_charge(units):
    if units < 0:
        raise ValueError("units must be nonnegative")
    if units <= 100:
        return units * 20
    if units <= 300:
        return 100 * 20 + (units - 100) * 15
    return 100 * 20 + 200 * 15 + (units - 300) * 10
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from meter_usage import meter_usage, tiered_charge

class TestMeterUsage(unittest.TestCase):
    def test_meter_rollover(self):
        self.assertEqual(meter_usage(99500, 250, 100000), 750)
"""),
     hidden=D("""
import unittest
from meter_usage import meter_usage, tiered_charge

class TestMeterUsageHidden(unittest.TestCase):
    def test_tiered_charge_boundaries(self):
        self.assertEqual(tiered_charge(100), 2000)
        self.assertEqual(tiered_charge(300), 5000)
        self.assertEqual(tiered_charge(350), 5500)

    def test_meter_equal_and_validation(self):
        self.assertEqual(meter_usage(500, 500, 100000), 0)
        with self.assertRaises(ValueError):
            meter_usage(100000, 10, 100000)
        with self.assertRaises(ValueError):
            meter_usage(-1, 10, 100000)
        with self.assertRaises(ValueError):
            tiered_charge(-5)
"""))

spec("D", 5, "line_balance", "Assembly line balance and overload analysis",
     prompt=D("""
The repository contains a buggy implementation of line_balance.py for a factory assembly line analyst.
Fix it so it satisfies this contract:

- analyze_line(stations, takt) takes a dict mapping station name (str) to a list of nonnegative integer task durations in seconds, and an integer takt time (> 0).
- Raise ValueError if stations is empty, takt <= 0, or any duration < 0.
- Station load is the sum of its task durations (0 for an empty list). cycle_time is the maximum station load (int).
- efficiency is round(total_work / (cycle_time * number_of_stations), 4) when cycle_time > 0, else 0.0. total_work is the sum of all durations across stations.
- overloaded is the sorted list of station names whose load is STRICTLY greater than takt (load == takt is not overloaded).
- Return a dict with keys "cycle_time", "efficiency", and "overloaded".
"""),
     buggy=D("""
def analyze_line(stations, takt):
    loads = {name: sum(durations) for name, durations in stations.items()}
    cycle_time = max(loads.values()) if loads else 0
    total_work = sum(loads.values())
    efficiency = round(total_work / (takt * len(loads)), 4) if takt else 0.0
    overloaded = sorted(name for name, load in loads.items() if load >= takt)
    return {"cycle_time": cycle_time, "efficiency": efficiency, "overloaded": overloaded}
"""),
     fixed=D("""
def analyze_line(stations, takt):
    if not stations:
        raise ValueError("at least one station is required")
    if takt <= 0:
        raise ValueError("takt must be positive")
    loads = {}
    for name, durations in stations.items():
        for d in durations:
            if d < 0:
                raise ValueError("durations must be nonnegative")
        loads[name] = sum(durations)
    cycle_time = max(loads.values())
    total_work = sum(loads.values())
    efficiency = round(total_work / (cycle_time * len(loads)), 4) if cycle_time > 0 else 0.0
    overloaded = sorted(name for name, load in loads.items() if load > takt)
    return {"cycle_time": cycle_time, "efficiency": efficiency, "overloaded": overloaded}
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from line_balance import analyze_line

class TestLineBalance(unittest.TestCase):
    def test_efficiency_uses_cycle_time(self):
        res = analyze_line({"cut": [40, 20], "finish": [30]}, 70)
        self.assertEqual(res["cycle_time"], 60)
        self.assertEqual(res["efficiency"], 0.75)
        self.assertEqual(res["overloaded"], [])
"""),
     hidden=D("""
import unittest
from line_balance import analyze_line

class TestLineBalanceHidden(unittest.TestCase):
    def test_load_equal_takt_is_not_overloaded(self):
        res = analyze_line({"a": [40, 30], "b": [20]}, 70)
        self.assertEqual(res["cycle_time"], 70)
        self.assertEqual(res["efficiency"], 0.6429)
        self.assertEqual(res["overloaded"], [])

    def test_overload_and_zero_cycle(self):
        res = analyze_line({"b": [80], "a": [20], "c": []}, 50)
        self.assertEqual(res["overloaded"], ["b"])
        self.assertEqual(res["cycle_time"], 80)
        self.assertEqual(analyze_line({"a": []}, 10)["efficiency"], 0.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            analyze_line({}, 10)
        with self.assertRaises(ValueError):
            analyze_line({"a": [1]}, 0)
        with self.assertRaises(ValueError):
            analyze_line({"a": [-1]}, 10)
"""))

spec("D", 6, "attendance", "Academy attendance policy summary",
     prompt=D("""
The repository contains a buggy implementation of attendance.py for an academy attendance office.
Fix it so it satisfies this contract:

- attendance_summary(records, max_absences=3) takes records as an iterable of (student, code) pairs.
- Raise ValueError if max_absences < 0 or any code is not one of "P", "A", "E", "L".
- For each student appearing in records (any code), compute absences = count("A") + count("L") // 2. "P" and "E" do not count. Every pair of "L" codes counts as one absence; an odd leftover "L" is ignored.
- status is "probation" if absences > max_absences (strictly greater), else "ok".
- Return a dict mapping student -> {"absences": int, "status": str}.
"""),
     buggy=D("""
def attendance_summary(records, max_absences=3):
    totals = {}
    for student, code in records:
        info = totals.setdefault(student, {"absences": 0, "status": "ok"})
        if code in ("A", "L"):
            info["absences"] += 1
    for info in totals.values():
        info["status"] = "probation" if info["absences"] >= max_absences else "ok"
    return totals
"""),
     fixed=D("""
def attendance_summary(records, max_absences=3):
    if max_absences < 0:
        raise ValueError("max_absences must be nonnegative")
    counts = {}
    for student, code in records:
        if code not in ("P", "A", "E", "L"):
            raise ValueError("unknown attendance code")
        counts.setdefault(student, {"A": 0, "L": 0})
        if code == "A":
            counts[student]["A"] += 1
        elif code == "L":
            counts[student]["L"] += 1
    result = {}
    for student, c in counts.items():
        absences = c["A"] + c["L"] // 2
        result[student] = {
            "absences": absences,
            "status": "probation" if absences > max_absences else "ok",
        }
    return result
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from attendance import attendance_summary

class TestAttendance(unittest.TestCase):
    def test_equal_to_limit_is_ok(self):
        records = [("s1", "A"), ("s1", "A"), ("s1", "A")]
        self.assertEqual(attendance_summary(records, 3), {"s1": {"absences": 3, "status": "ok"}})
"""),
     hidden=D("""
import unittest
from attendance import attendance_summary

class TestAttendanceHidden(unittest.TestCase):
    def test_late_pairing_and_excused(self):
        records = [("s2", "L"), ("s2", "L"), ("s2", "L")]
        self.assertEqual(attendance_summary(records, 1)["s2"], {"absences": 1, "status": "ok"})
        records = [("s3", "E"), ("s3", "E"), ("s4", "P")]
        res = attendance_summary(records, 0)
        self.assertEqual(res["s3"], {"absences": 0, "status": "ok"})
        self.assertEqual(res["s4"], {"absences": 0, "status": "ok"})

    def test_validation(self):
        with self.assertRaises(ValueError):
            attendance_summary([("s", "X")], 2)
        with self.assertRaises(ValueError):
            attendance_summary([], -1)
"""))

spec("D", 7, "settlement_windows", "Treasury settlement window intersection",
     prompt=D("""
The repository contains a buggy implementation of settlement_windows.py for a treasury settlement engine.
Fix it so it satisfies this contract:

- Intervals are half-open integer intervals (start, end); empty/reversed intervals with end <= start are ignored.
- Normalize each input list independently: sort, drop invalid intervals, and merge intervals that overlap OR are adjacent (next start <= current end).
- intersect_windows(a_intervals, b_intervals) returns the sorted disjoint half-open intervals covered by BOTH normalized sets, merging overlapping or adjacent results. Return [] if no overlap.
- Input lists may be unsorted, overlapping, or contain duplicate/invalid intervals.
"""),
     buggy=D("""
def intersect_windows(a_intervals, b_intervals):
    res = []
    for s1, e1 in a_intervals:
        for s2, e2 in b_intervals:
            lo = max(s1, s2)
            hi = min(e1, e2)
            if lo < hi:
                res.append((lo, hi))
    return sorted(res)
"""),
     fixed=D("""
def _merge(intervals):
    items = sorted((s, e) for s, e in intervals if e > s)
    out = []
    for s, e in items:
        if not out or s > out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def intersect_windows(a_intervals, b_intervals):
    a = _merge(a_intervals)
    b = _merge(b_intervals)
    res = []
    i = j = 0
    while i < len(a) and j < len(b):
        lo = max(a[i][0], b[j][0])
        hi = min(a[i][1], b[j][1])
        if lo < hi:
            if res and lo <= res[-1][1]:
                res[-1] = (res[-1][0], max(res[-1][1], hi))
            else:
                res.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return res
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from settlement_windows import intersect_windows

class TestSettlementWindows(unittest.TestCase):
    def test_overlapping_inputs_are_normalized(self):
        self.assertEqual(
            intersect_windows([(0, 5), (3, 8)], [(2, 6)]),
            [(2, 6)],
        )
"""),
     hidden=D("""
import unittest
from settlement_windows import intersect_windows

class TestSettlementWindowsHidden(unittest.TestCase):
    def test_adjacent_intervals_merge_before_intersection(self):
        self.assertEqual(intersect_windows([(0, 2), (2, 4)], [(1, 3)]), [(1, 3)])

    def test_unsorted_invalid_and_adjacent_output(self):
        self.assertEqual(
            intersect_windows([(8, 10), (4, 2), (10, 12), (6, 8)], [(5, 11)]),
            [(6, 11)],
        )
        self.assertEqual(intersect_windows([], [(0, 5)]), [])
        self.assertEqual(intersect_windows([(0, 5)], [(5, 10)]), [])
"""))

# ==================== BANK E ====================

spec("E", 0, "bin_codec", "Warehouse bin location encoder and decoder",
     prompt=D("""
The repository contains a buggy implementation of bin_codec.py for a warehouse location system.
Fix it so it satisfies this contract:

- encode_bin(aisle, shelf, bin) validates integer coordinates: 1 <= aisle <= 99, 1 <= shelf <= 99, 1 <= bin <= 999; otherwise raise ValueError.
- It returns the exact uppercase code formatted as A{aisle:02d}-S{shelf:02d}-B{bin:03d} (e.g. A03-S02-B011).
- decode_bin(code) requires a string exactly matching that format (two digits for aisle, two for shelf, three for bin, uppercase A/S/B, hyphens in place). Malformed strings or decoded coordinates outside valid ranges raise ValueError.
- decode_bin returns a tuple of three ints (aisle, shelf, bin).
"""),
     buggy=D("""
def encode_bin(aisle, shelf, bin):
    return f"A{aisle:02d}-S{shelf}-B{bin}"

def decode_bin(code):
    parts = code.split("-")
    if len(parts) != 3 or not parts[0].startswith("A") or not parts[1].startswith("S") or not parts[2].startswith("B"):
        raise ValueError("malformed bin code")
    return (int(parts[0][1:]), int(parts[1][1:]), int(parts[2][1:]))
"""),
     fixed=D("""
import re

_PATTERN = re.compile(r"^A(\\d{2})-S(\\d{2})-B(\\d{3})$")

def encode_bin(aisle, shelf, bin):
    if not (1 <= aisle <= 99 and 1 <= shelf <= 99 and 1 <= bin <= 999):
        raise ValueError("bin coordinate out of range")
    return f"A{aisle:02d}-S{shelf:02d}-B{bin:03d}"

def decode_bin(code):
    if not isinstance(code, str):
        raise ValueError("code must be a string")
    m = _PATTERN.match(code)
    if not m:
        raise ValueError("malformed bin code")
    aisle, shelf, bin_no = (int(g) for g in m.groups())
    if not (1 <= aisle <= 99 and 1 <= shelf <= 99 and 1 <= bin_no <= 999):
        raise ValueError("bin coordinate out of range")
    return (aisle, shelf, bin_no)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bin_codec import encode_bin

class TestBinCodec(unittest.TestCase):
    def test_encode_zero_padding(self):
        self.assertEqual(encode_bin(3, 2, 11), "A03-S02-B011")
"""),
     hidden=D("""
import unittest
from bin_codec import encode_bin, decode_bin

class TestBinCodecHidden(unittest.TestCase):
    def test_roundtrip_and_range_validation(self):
        self.assertEqual(decode_bin("A03-S02-B011"), (3, 2, 11))
        with self.assertRaises(ValueError):
            decode_bin("A00-S02-B011")
        with self.assertRaises(ValueError):
            decode_bin("A100-S02-B011")
        with self.assertRaises(ValueError):
            encode_bin(3, 100, 1)
        with self.assertRaises(ValueError):
            encode_bin(3, 2, 0)

    def test_malformed(self):
        with self.assertRaises(ValueError):
            decode_bin("a03-S02-B011")
        with self.assertRaises(ValueError):
            decode_bin("A3-S2-B11")
"""))

spec("E", 1, "sample_stats", "Laboratory quantile interpolation and trimmed mean",
     prompt=D("""
The repository contains a buggy implementation of sample_stats.py for a laboratory data analysis tool.
Fix it so it satisfies this contract:

- quantile(values, q): values must be nonempty and q must satisfy 0 <= q <= 1; otherwise raise ValueError. Sort the values ascending. Let pos = q * (n - 1), lo = floor(pos), hi = ceil(pos). If lo == hi return float(sorted[lo]); otherwise linearly interpolate: sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]). Return a float.
- trimmed_mean(values, trim_fraction): values must be nonempty and 0 <= trim_fraction < 0.5; otherwise raise ValueError. Sort ascending and remove k = floor(n * trim_fraction) values from EACH end (i.e. int(n * trim_fraction), not ceil). Return the arithmetic mean of the remaining values as a float.
- Do not mutate the caller's input sequence.
"""),
     buggy=D("""
def quantile(values, q):
    vals = sorted(values)
    if not vals:
        raise ValueError("values must be nonempty")
    idx = int(q * (len(vals) - 1))
    return float(vals[idx])

def trimmed_mean(values, trim_fraction):
    vals = sorted(values)
    if not vals:
        raise ValueError("values must be nonempty")
    k = int(len(vals) * trim_fraction + 0.999)
    trimmed = vals[k:len(vals) - k]
    if not trimmed:
        return 0.0
    return sum(trimmed) / len(trimmed)
"""),
     fixed=D("""
import math

def quantile(values, q):
    vals = sorted(values)
    if not vals:
        raise ValueError("values must be nonempty")
    if q < 0 or q > 1:
        raise ValueError("q must be in [0, 1]")
    pos = q * (len(vals) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(vals[lo])
    frac = pos - lo
    return vals[lo] + frac * (vals[hi] - vals[lo])

def trimmed_mean(values, trim_fraction):
    vals = sorted(values)
    if not vals:
        raise ValueError("values must be nonempty")
    if trim_fraction < 0 or trim_fraction >= 0.5:
        raise ValueError("trim_fraction must be in [0, 0.5)")
    k = int(len(vals) * trim_fraction)
    trimmed = vals[k:len(vals) - k] if k > 0 else vals
    if not trimmed:
        raise ValueError("no values remain after trimming")
    return sum(trimmed) / len(trimmed)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sample_stats import quantile, trimmed_mean

class TestSampleStats(unittest.TestCase):
    def test_median_interpolates_between_center_values(self):
        self.assertAlmostEqual(quantile([10, 20, 30, 40], 0.5), 25.0)
"""),
     hidden=D("""
import unittest
from sample_stats import quantile, trimmed_mean

class TestSampleStatsHidden(unittest.TestCase):
    def test_quantile_interpolation_and_endpoints(self):
        self.assertAlmostEqual(quantile([10, 20, 30, 40], 0.25), 17.5)
        self.assertAlmostEqual(quantile([5, 1, 3], 0.0), 1.0)
        self.assertAlmostEqual(quantile([5, 1, 3], 1.0), 5.0)

    def test_trimmed_mean_uses_floor(self):
        # sorted [1,2,4,5,100], floor(5*0.35)=1 -> remove 1 and 100 -> mean(2,4,5)
        self.assertAlmostEqual(trimmed_mean([1, 2, 100, 4, 5], 0.35), 11 / 3)

    def test_validation(self):
        with self.assertRaises(ValueError):
            quantile([], 0.5)
        with self.assertRaises(ValueError):
            quantile([1, 2, 3], 1.1)
        with self.assertRaises(ValueError):
            quantile([1, 2, 3], -0.1)
        with self.assertRaises(ValueError):
            trimmed_mean([1, 2, 3, 4], 0.5)
"""))

spec("E", 2, "natural_sort", "Catalog natural sorting of item codes",
     prompt=D("""
The repository contains a buggy implementation of natural_sort.py for a museum/catalog item code sorter.
Fix it so it satisfies this contract:

- natural_sort(codes) returns a new list of strings sorted ascending without mutating the input.
- Split each string into runs of digits and non-digits using re.split(r"(\\d+)", text), ignoring empty tokens.
- Build a natural key as a tuple of tokens: a digit run becomes (0, int(token)); a non-digit run becomes (1, token.casefold()).
- Sort by (natural_key(code), code) ascending, so equal natural keys are broken deterministically by the original string ascending.
- Numeric runs compare numerically ("item2" before "item10"), non-digit runs compare case-insensitively, and duplicate strings are preserved.
"""),
     buggy=D("""
import re

def natural_sort(codes):
    def key(text):
        return tuple(token.casefold() for token in re.split(r"(\\d+)", text) if token)
    return sorted(codes, key=key)
"""),
     fixed=D("""
import re

def _natural_key(text):
    parts = []
    for token in re.split(r"(\\d+)", text):
        if not token:
            continue
        if token.isdigit():
            parts.append((0, int(token)))
        else:
            parts.append((1, token.casefold()))
    return tuple(parts)

def natural_sort(codes):
    return sorted(codes, key=lambda s: (_natural_key(s), s))
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from natural_sort import natural_sort

class TestNaturalSort(unittest.TestCase):
    def test_numeric_chunks_compare_numerically(self):
        self.assertEqual(natural_sort(["item10", "item2", "item1"]), ["item1", "item2", "item10"])
"""),
     hidden=D("""
import unittest
from natural_sort import natural_sort

class TestNaturalSortHidden(unittest.TestCase):
    def test_tie_break_original_string_independent_of_input_order(self):
        self.assertEqual(natural_sort(["b1", "B1"]), ["B1", "b1"])
        self.assertEqual(natural_sort(["a02", "A2"]), ["A2", "a02"])

    def test_mixed_case_and_numbers(self):
        self.assertEqual(natural_sort(["x10", "X2", "x9"]), ["X2", "x9", "x10"])
        self.assertEqual(natural_sort([]), [])
"""))

spec("E", 3, "delivery_windows", "Courier service scheduling around break windows",
     prompt=D("""
The repository contains a buggy implementation of delivery_windows.py for a courier dispatch planner.
Fix it so it satisfies this contract:

- service_finish(start, travel_min, service_min, breaks) works in integer minutes and half-open intervals.
- Raise ValueError if travel_min < 0 or service_min <= 0.
- The courier arrives at start + travel_min and must perform a continuous service interval [s, s + service_min).
- breaks is an iterable of half-open unavailable intervals (break_start, break_end), possibly unsorted or overlapping. A service interval [s, s+service_min) overlaps a break iff s < break_end and break_start < s + service_min. If it overlaps any break, the service must start at or after that break's end and be re-checked against all breaks until no overlap remains.
- Return the integer finish time s + service_min. Touching endpoints do not count as overlap.
"""),
     buggy=D("""
def service_finish(start, travel_min, service_min, breaks):
    s = start + travel_min
    for bs, be in breaks:
        if bs <= s < be:
            s = be
    return s + service_min
"""),
     fixed=D("""
def service_finish(start, travel_min, service_min, breaks):
    if travel_min < 0 or service_min <= 0:
        raise ValueError("invalid travel or service duration")
    s = start + travel_min
    changed = True
    while changed:
        changed = False
        for bs, be in breaks:
            if bs < s + service_min and s < be:
                s = be
                changed = True
    return s + service_min
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from delivery_windows import service_finish

class TestDeliveryWindows(unittest.TestCase):
    def test_service_shifted_when_it_overlaps_break(self):
        self.assertEqual(service_finish(0, 10, 30, [(20, 40)]), 70)
"""),
     hidden=D("""
import unittest
from delivery_windows import service_finish

class TestDeliveryWindowsHidden(unittest.TestCase):
    def test_unsorted_chained_breaks_rechecked(self):
        self.assertEqual(service_finish(0, 0, 20, [(30, 50), (10, 40)]), 70)

    def test_touching_endpoint_is_not_overlap(self):
        self.assertEqual(service_finish(0, 0, 10, [(10, 20)]), 10)

    def test_validation(self):
        with self.assertRaises(ValueError):
            service_finish(0, -1, 10, [])
        with self.assertRaises(ValueError):
            service_finish(0, 0, 0, [])
"""))

spec("E", 4, "load_shedding", "Microgrid load shedding by priority",
     prompt=D("""
The repository contains a buggy implementation of load_shedding.py for a microgrid controller.
Fix it so it satisfies this contract:

- shed_load(loads, cap) takes loads as an iterable of (name, kw, priority) tuples with nonnegative integer kw and integer priority, and nonnegative integer cap.
- Raise ValueError if cap < 0 or any kw < 0.
- Compute total = sum of kw. If total <= cap return ([], total).
- Otherwise consider loads in order of LOWEST priority first (priority ascending), breaking ties by name ascending. Drop entire loads one by one, subtracting kw and appending name to shed list, and stop as soon as the remaining total is <= cap. (A load whose kw is 0 may be shed only if it is encountered before remaining <= cap.)
- Return (shed_names_in_shed_order, remaining_kw).
"""),
     buggy=D("""
def shed_load(loads, cap):
    items = list(loads)
    total = sum(kw for _, kw, _ in items)
    if total <= cap:
        return ([], total)
    remaining = total
    shed = []
    for name, kw, priority in sorted(items, key=lambda x: (-x[2], x[0])):
        if remaining < cap:
            break
        remaining -= kw
        shed.append(name)
    return (shed, remaining)
"""),
     fixed=D("""
def shed_load(loads, cap):
    if cap < 0:
        raise ValueError("cap must be nonnegative")
    items = list(loads)
    for name, kw, priority in items:
        if kw < 0:
            raise ValueError("kw must be nonnegative")
    total = sum(kw for _, kw, _ in items)
    if total <= cap:
        return ([], total)
    remaining = total
    shed = []
    for name, kw, priority in sorted(items, key=lambda x: (x[2], x[0])):
        if remaining <= cap:
            break
        remaining -= kw
        shed.append(name)
    return (shed, remaining)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from load_shedding import shed_load

class TestLoadShedding(unittest.TestCase):
    def test_lowest_priority_is_shed_first(self):
        loads = [("a", 50, 1), ("b", 50, 2)]
        self.assertEqual(shed_load(loads, 60), (["a"], 50))
"""),
     hidden=D("""
import unittest
from load_shedding import shed_load

class TestLoadSheddingHidden(unittest.TestCase):
    def test_stops_as_soon_as_remaining_reaches_cap(self):
        loads = [("a", 50, 1), ("b", 40, 2)]
        self.assertEqual(shed_load(loads, 50), (["a"], 40))

    def test_priority_tie_breaks_by_name(self):
        loads = [("y", 50, 1), ("x", 50, 1), ("z", 50, 2)]
        self.assertEqual(shed_load(loads, 100), (["x"], 100))
        self.assertEqual(shed_load([("a", 10, 1)], 10), ([], 10))

    def test_validation(self):
        with self.assertRaises(ValueError):
            shed_load([("a", 10, 1)], -1)
        with self.assertRaises(ValueError):
            shed_load([("a", -10, 1)], 5)
"""))

spec("E", 5, "oee_calc", "Production OEE calculation with downtime merging",
     prompt=D("""
The repository contains a buggy implementation of oee_calc.py for a factory production analytics system.
Fix it so it satisfies this contract:

- compute_oee(planned_sec, downtime_events, ideal_cycle_sec, total_count, good_count) computes OEE metrics.
- Raise ValueError if planned_sec <= 0, ideal_cycle_sec <= 0, total_count < 0, good_count < 0, or good_count > total_count.
- downtime_events is an iterable of half-open (start, end) second intervals. Clip each interval to [0, planned_sec], drop invalid/empty intervals (end <= start after clipping), and merge overlapping or adjacent intervals. downtime = total length of merged intervals.
- run_sec = planned_sec - downtime. availability = run_sec / planned_sec.
- performance = (ideal_cycle_sec * total_count) / run_sec if run_sec > 0 else 0.0 (do not clamp above 1).
- quality = good_count / total_count if total_count > 0 else 0.0.
- oee = availability * performance * quality.
- Return dict with keys "availability", "performance", "quality", "oee", each rounded to 4 decimal places using Python round(x, 4).
"""),
     buggy=D("""
def compute_oee(planned_sec, downtime_events, ideal_cycle_sec, total_count, good_count):
    downtime = sum(max(0, min(e, planned_sec) - max(s, 0)) for s, e in downtime_events)
    run_sec = planned_sec - downtime
    availability = run_sec / planned_sec
    performance = (ideal_cycle_sec * total_count) / run_sec if run_sec > 0 else 0.0
    quality = good_count / total_count if total_count > 0 else 0.0
    oee = availability * performance * quality
    return {
        "availability": round(availability, 4),
        "performance": round(performance, 4),
        "quality": round(quality, 4),
        "oee": round(oee, 4),
    }
"""),
     fixed=D("""
def _merge_downtime(events, planned):
    items = []
    for s, e in events:
        s = max(0, s)
        e = min(planned, e)
        if e > s:
            items.append((s, e))
    items.sort()
    merged = []
    for s, e in items:
        if not merged or s > merged[-1][1]:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)
    return merged

def compute_oee(planned_sec, downtime_events, ideal_cycle_sec, total_count, good_count):
    if planned_sec <= 0 or ideal_cycle_sec <= 0 or total_count < 0 or good_count < 0 or good_count > total_count:
        raise ValueError("invalid OEE inputs")
    merged = _merge_downtime(downtime_events, planned_sec)
    downtime = sum(e - s for s, e in merged)
    run_sec = planned_sec - downtime
    availability = run_sec / planned_sec
    performance = (ideal_cycle_sec * total_count) / run_sec if run_sec > 0 else 0.0
    quality = good_count / total_count if total_count > 0 else 0.0
    oee = availability * performance * quality
    return {
        "availability": round(availability, 4),
        "performance": round(performance, 4),
        "quality": round(quality, 4),
        "oee": round(oee, 4),
    }
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from oee_calc import compute_oee

class TestOeeCalc(unittest.TestCase):
    def test_overlapping_downtime_is_not_double_counted(self):
        res = compute_oee(1000, [(0, 100), (50, 150)], 2, 100, 90)
        self.assertEqual(res["availability"], 0.85)
        self.assertEqual(res["quality"], 0.9)
        self.assertEqual(res["oee"], 0.18)
"""),
     hidden=D("""
import unittest
from oee_calc import compute_oee

class TestOeeCalcHidden(unittest.TestCase):
    def test_overlap_and_clipping_combined(self):
        res = compute_oee(1000, [(0, 400), (100, 250), (950, 1100)], 2, 100, 100)
        self.assertEqual(res["availability"], 0.55)
        self.assertEqual(res["performance"], round(200 / 550, 4))

    def test_zero_count_and_validation(self):
        res = compute_oee(100, [], 1, 0, 0)
        self.assertEqual(res["quality"], 0.0)
        self.assertEqual(res["oee"], 0.0)
        with self.assertRaises(ValueError):
            compute_oee(100, [], 1, 5, 6)
        with self.assertRaises(ValueError):
            compute_oee(0, [], 1, 1, 1)
        with self.assertRaises(ValueError):
            compute_oee(100, [], 0, 1, 1)
"""))

spec("E", 6, "degree_audit", "University degree requirement audit with equivalencies",
     prompt=D("""
The repository contains a buggy implementation of degree_audit.py for a university registrar.
Fix it so it satisfies this contract:

- missing_categories(completed, requirements, equivalents=None) takes completed course codes, a dict requirements mapping category name -> iterable of acceptable course codes, and an optional equivalents dict mapping a completed code to another code.
- Canonicalize each completed code by repeatedly applying equivalents (code = equivalents[code]) until no mapping applies or a cycle would repeat a code.
- A category is satisfied if ANY of its acceptable requirement codes is present in the set of canonicalized completed codes. (Requirement codes themselves are matched directly and are not rewritten.)
- An empty acceptable list is never satisfied. Return the sorted list of unsatisfied category names.
"""),
     buggy=D("""
def missing_categories(completed, requirements, equivalents=None):
    have = set(completed)
    missing = []
    for category, acceptable in requirements.items():
        if not all(code in have for code in acceptable):
            missing.append(category)
    return missing
"""),
     fixed=D("""
def _canonical(code, equivalents):
    seen = set()
    while code in equivalents and code not in seen:
        seen.add(code)
        code = equivalents[code]
    return code

def missing_categories(completed, requirements, equivalents=None):
    eq = equivalents or {}
    have = {_canonical(code, eq) for code in completed}
    missing = []
    for category, acceptable in requirements.items():
        if not any(code in have for code in acceptable):
            missing.append(category)
    return sorted(missing)
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from degree_audit import missing_categories

class TestDegreeAudit(unittest.TestCase):
    def test_any_acceptable_course_satisfies_category(self):
        self.assertEqual(
            missing_categories(
                ["M1", "A1"],
                {"math": ["M1", "M2"], "art": ["A1"]},
            ),
            [],
        )
"""),
     hidden=D("""
import unittest
from degree_audit import missing_categories

class TestDegreeAuditHidden(unittest.TestCase):
    def test_equivalency_chain_and_sorted_missing(self):
        self.assertEqual(
            missing_categories(
                ["OLD"],
                {"zeta": ["Z"], "core": ["NEW"], "alpha": ["A"]},
                equivalents={"OLD": "MID", "MID": "NEW"},
            ),
            ["alpha", "zeta"],
        )

    def test_empty_acceptable_list_never_satisfied(self):
        self.assertEqual(missing_categories(["X"], {"empty": []}), ["empty"])
        self.assertEqual(missing_categories(["X"], {"c": ["X"]}), [])
"""))

spec("E", 7, "delinquency_buckets", "Credit delinquency interval merging and bucketing",
     prompt=D("""
The repository contains a buggy implementation of delinquency_buckets.py for a credit risk monitoring system.
Fix it so it satisfies this contract:

- merge_intervals(intervals): half-open integer day intervals (start, end). Drop intervals with end <= start. Merge overlapping OR adjacent intervals (next start <= current end). Return sorted merged (start, end) tuples.
- bucket_counts(intervals, bucket_size=30): raise ValueError if bucket_size <= 0. Normalize intervals with merge_intervals first. Buckets are fixed half-open ranges [k*bucket_size, (k+1)*bucket_size) for integer k (bucket index floor(start / bucket_size)). For each bucket overlapping the merged coverage, count how many covered days fall in that bucket. Return a sorted list of (bucket_start, days) tuples for buckets with days > 0, where bucket_start = k * bucket_size. Return [] for no coverage.
- Overlapping input intervals must not double-count days.
"""),
     buggy=D("""
def merge_intervals(intervals):
    items = sorted(intervals)
    out = []
    for s, e in items:
        if not out or s >= out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def bucket_counts(intervals, bucket_size=30):
    totals = {}
    for s, e in intervals:
        if e <= s:
            continue
        b = s // bucket_size
        while s < e:
            end_b = (b + 1) * bucket_size
            take_end = min(e, end_b)
            totals[b] = totals.get(b, 0) + (take_end - s)
            s = take_end
            b += 1
    return [(b * bucket_size, totals[b]) for b in sorted(totals)]
"""),
     fixed=D("""
def merge_intervals(intervals):
    items = sorted((s, e) for s, e in intervals if e > s)
    out = []
    for s, e in items:
        if not out or s > out[-1][1]:
            out.append([s, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    return [tuple(x) for x in out]

def bucket_counts(intervals, bucket_size=30):
    if bucket_size <= 0:
        raise ValueError("bucket_size must be positive")
    totals = {}
    for s, e in merge_intervals(intervals):
        b = s // bucket_size
        while s < e:
            end_b = (b + 1) * bucket_size
            take_end = min(e, end_b)
            totals[b] = totals.get(b, 0) + (take_end - s)
            s = take_end
            b += 1
    return [(b * bucket_size, totals[b]) for b in sorted(totals)]
"""),
     visible=D("""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from delinquency_buckets import merge_intervals, bucket_counts

class TestDelinquencyBuckets(unittest.TestCase):
    def test_merge_adjacent_and_deduplicate_buckets(self):
        self.assertEqual(merge_intervals([(0, 10), (5, 15), (15, 20)]), [(0, 20)])
        self.assertEqual(
            bucket_counts([(0, 20), (10, 40)], 30),
            [(0, 30), (30, 10)],
        )
"""),
     hidden=D("""
import unittest
from delinquency_buckets import merge_intervals, bucket_counts

class TestDelinquencyBucketsHidden(unittest.TestCase):
    def test_invalid_intervals_dropped(self):
        self.assertEqual(merge_intervals([(4, 2), (7, 7), (1, 3)]), [(1, 3)])

    def test_bucket_boundaries_and_overlap(self):
        self.assertEqual(
            bucket_counts([(29, 31)], 30),
            [(0, 1), (30, 1)],
        )
        self.assertEqual(
            bucket_counts([(0, 40), (20, 50)], 30),
            [(0, 30), (30, 20)],
        )
        self.assertEqual(bucket_counts([], 30), [])

    def test_invalid_bucket_size(self):
        with self.assertRaises(ValueError):
            bucket_counts([(0, 1)], 0)
"""))

# === BANK_CHUNKS ===

def main():
    assert len(SPECS) == 32, f'expected 32 specs, got {len(SPECS)}'
    seen = set()
    entries = {b: [] for b in BANKS}
    for s in SPECS:
        key = (s['bank'], s['task_id'])
        assert key not in seen, f'duplicate {key}'
        seen.add(key)
        assert s['module'] not in {k[1] for k in []} or True
        repo_files = {
            f"{s['module']}.py": s['buggy'],
            f"tests/test_{s['module']}.py": s['visible'],
        }
        reference_changes = {f"{s['module']}.py": s['fixed']}
        hidden = {f"test_{s['module']}_hidden.py": hidden_preamble() + s['hidden']}
        entry = emit(s['bank'], 'bugfix', s['task_id'], s['title'], s['prompt'],
                     repo_files, reference_changes, hidden)
        entries[s['bank']].append(entry)
    # verify every bank has all task ids and unique modules
    modules = [s['module'] for s in SPECS]
    assert len(set(modules)) == 32, 'module names must be unique across all tasks'
    for b in BANKS:
        ids = sorted(e['task_id'] for e in entries[b])
        assert ids == sorted(TASK_IDS), (b, ids)
    print(f'Generated {len(SPECS)} bugfix tasks across banks {BANKS}')

if __name__ == '__main__':
    main()
