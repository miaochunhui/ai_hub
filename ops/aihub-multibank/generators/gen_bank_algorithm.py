import sys
from pathlib import Path

sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

ROOT = Path('/hf3fs-jd/data/tmp/aihub-30m-banks-20261222')
entries = []


def add(bank, task_id, theme, title, pkg, mod, prompt, fixture, reference,
        visible_tests, hidden_tests):
    repo_files = {
        f'{pkg}/__init__.py': '# Themed package for this task.\n',
        f'{pkg}/{mod}.py': fixture,
        f'tests/test_{mod}_visible.py': visible_tests,
    }
    ref_changes = {f'{pkg}/{mod}.py': reference}
    hidden = {
        f'test_{mod}_hidden.py': hidden_preamble() + '\n' + hidden_tests,
    }
    full_title = f'{title} [{theme}]'
    entry = emit(bank, 'algorithm', task_id, full_title, prompt, repo_files,
                 ref_changes, hidden)
    entries.append(entry)


# ============================== BANK B ==============================

add(
    'B', 'algorithm-02', 'inventory',
    'Rolling stock window extremes',
    'inventory', 'stock_window',
    r'''
An inventory analytics team needs rolling min/max stock levels across fixed-size
windows of daily counts. Implement `rolling_extremes(values, window)` in
`inventory/stock_window.py`.

Contract:
- `values` is any iterable of comparable numeric values (typically ints); do not
  mutate the caller's input.
- `window` must be an `int` (booleans are not accepted) with `window > 0`;
  otherwise raise `ValueError`.
- Return a list of `(min_value, max_value)` tuples, one per complete contiguous
  window of length `window`, in left-to-right order.
- If `window > len(values)` (including when `values` is empty), return `[]`.
- Duplicated values, negative values, and single-element windows must work.
- The function should run efficiently, e.g. O(n) with monotonic deques rather
  than sorting every window.

The current implementation misses windows and does not validate `window`.
''',
    r'''def rolling_extremes(values, window):
    vals = list(values)
    out = []
    for i in range(len(vals) - window):
        chunk = vals[i:i + window]
        out.append((min(chunk), max(chunk)))
    return out
''',
    r'''from collections import deque

def rolling_extremes(values, window):
    if not isinstance(window, int) or isinstance(window, bool) or window <= 0:
        raise ValueError("window must be a positive integer")
    vals = list(values)
    if window > len(vals):
        return []
    min_q = deque()
    max_q = deque()
    result = []
    for i, v in enumerate(vals):
        while min_q and min_q[-1][1] >= v:
            min_q.pop()
        min_q.append((i, v))
        while max_q and max_q[-1][1] <= v:
            max_q.pop()
        max_q.append((i, v))
        left = i - window + 1
        while min_q[0][0] < left:
            min_q.popleft()
        while max_q[0][0] < left:
            max_q.popleft()
        if left >= 0:
            result.append((min_q[0][1], max_q[0][1]))
    return result
''',
    r'''import unittest
from inventory.stock_window import rolling_extremes


class TestRollingExtremesVisible(unittest.TestCase):
    def test_basic_windows(self):
        self.assertEqual(
            rolling_extremes([3, 1, 4, 1, 5, 9], 3),
            [(1, 4), (1, 4), (1, 5), (1, 9)],
        )

    def test_window_one(self):
        self.assertEqual(
            rolling_extremes([2, -1, 0], 1),
            [(2, 2), (-1, -1), (0, 0)],
        )

    def test_invalid_window(self):
        for w in (0, -2):
            with self.assertRaises(ValueError):
                rolling_extremes([1, 2, 3], w)
        with self.assertRaises(ValueError):
            rolling_extremes([], 0)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from inventory.stock_window import rolling_extremes


class TestRollingExtremesHidden(unittest.TestCase):
    def test_window_equal_to_length(self):
        self.assertEqual(rolling_extremes([4, -2, 7], 3), [(-2, 7)])

    def test_window_larger_than_values(self):
        self.assertEqual(rolling_extremes([1, 2], 5), [])
        self.assertEqual(rolling_extremes([], 2), [])

    def test_duplicates_and_negative_values(self):
        self.assertEqual(
            rolling_extremes([-5, -5, -1, -1, -9], 3),
            [(-5, -1), (-5, -1), (-9, -1)],
        )

    def test_invalid_window_types_and_values(self):
        for w in (True, 1.5, "2"):
            with self.assertRaises(ValueError):
                rolling_extremes([1, 2], w)

    def test_property_against_bruteforce(self):
        values = [7, 3, 3, 9, 1, 8, 2, 2, 6, 0, -4, 5]
        for window in range(1, len(values) + 2):
            expected = []
            for i in range(0, len(values) - window + 1):
                chunk = values[i:i + window]
                expected.append((min(chunk), max(chunk)))
            self.assertEqual(rolling_extremes(values, window), expected)

    def test_does_not_mutate_input(self):
        data = [3, 1, 2]
        snapshot = list(data)
        rolling_extremes(data, 2)
        self.assertEqual(data, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-03', 'clinic',
    'Clinic appointment slot finder',
    'clinic', 'slots',
    r'''
A clinic scheduler must list every integer start minute at which an appointment
of a fixed duration fits in working hours without overlapping busy blocks.
Implement `available_slots(busy, open_min, close_min, duration)` in
`clinic/slots.py`.

Contract:
- `open_min`, `close_min`, `duration` are integers; `duration > 0` or raise
  `ValueError`; `open_min > close_min` or raise `ValueError`.
- `busy` is an iterable of `(start, end)` integer pairs describing half-open
  intervals `[start, end)`. Every busy pair must have integer bounds and
  `start < end`, otherwise raise `ValueError`. Busy intervals may be unsorted,
  overlapping, touching, or extend outside working hours; clip them to
  `[open_min, close_min)` before checking. Intervals wholly outside are ignored.
- Return a sorted list of integer start times `t` such that:
  `open_min <= t`, `t + duration <= close_min`, and the half-open interval
  `[t, t + duration)` does not overlap any busy interval. Touching a busy
  endpoint (e.g. appointment ending exactly when busy starts) is allowed.
- If `open_min == close_min`, return `[]`; if `duration` exceeds the working
  span, return `[]`.
- Do not mutate `busy`.

The current implementation only checks whether the start minute falls inside a
busy interval, ignoring overlap at the end of the appointment and validation.
''',
    r'''def available_slots(busy, open_min, close_min, duration):
    blocks = list(busy)
    out = []
    for t in range(open_min, close_min - duration + 1):
        if not any(s <= t < e for s, e in blocks):
            out.append(t)
    return out
''',
    r'''def available_slots(busy, open_min, close_min, duration):
    if not isinstance(duration, int) or isinstance(duration, bool) or duration <= 0:
        raise ValueError("duration must be a positive integer")
    for value in (open_min, close_min):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("working hours must be integers")
    if open_min > close_min:
        raise ValueError("open_min must not exceed close_min")
    clipped = []
    for interval in busy:
        if not isinstance(interval, (tuple, list)) or len(interval) != 2:
            raise ValueError("busy interval must be a (start, end) pair")
        s, e = interval
        if (not isinstance(s, int) or isinstance(s, bool) or
                not isinstance(e, int) or isinstance(e, bool)):
            raise ValueError("busy interval bounds must be integers")
        if s >= e:
            raise ValueError("busy interval must have start < end")
        cs, ce = max(s, open_min), min(e, close_min)
        if cs < ce:
            clipped.append((cs, ce))
    clipped.sort()
    merged = []
    for s, e in clipped:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    out = []
    for t in range(open_min, close_min - duration + 1):
        end = t + duration
        if all(t >= e or end <= s for s, e in merged):
            out.append(t)
    return out
''',
    r'''import unittest
from clinic.slots import available_slots


class TestClinicSlotsVisible(unittest.TestCase):
    def test_basic_busy_block(self):
        self.assertEqual(available_slots([(1, 3)], 0, 5, 2), [3])

    def test_end_overlap_and_touching(self):
        # [1,3) overlaps busy [2,4) at the tail even though 1 is not inside it.
        self.assertEqual(
            available_slots([(2, 4), (4, 6)], 0, 10, 2),
            [0, 6, 7, 8],
        )

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            available_slots([], 0, 10, 0)
        with self.assertRaises(ValueError):
            available_slots([(3, 3)], 0, 10, 2)
        with self.assertRaises(ValueError):
            available_slots([], 8, 4, 2)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from clinic.slots import available_slots


class TestClinicSlotsHidden(unittest.TestCase):
    def test_busy_clipped_and_unsorted(self):
        busy = [(-5, 2), (8, 12), (5, 6), (3, 5)]
        # clipped/merged busy: [0,2), [3,6), [8,10)
        # duration 2, open 0 close 10 -> valid starts 6, 7? [7,9) overlaps 8; 6:[6,8) ok; 2:[2,4) overlaps 3
        self.assertEqual(available_slots(busy, 0, 10, 2), [6])

    def test_open_equals_close_and_long_duration(self):
        self.assertEqual(available_slots([], 5, 5, 1), [])
        self.assertEqual(available_slots([], 0, 3, 4), [])
        self.assertEqual(available_slots([], 0, 4, 4), [0])

    def test_no_busy_and_full_day(self):
        self.assertEqual(available_slots([], 0, 4, 2), [0, 1, 2])

    def test_invalid_busy_and_type_validation(self):
        with self.assertRaises(ValueError):
            available_slots([(4, 2)], 0, 10, 1)
        with self.assertRaises(ValueError):
            available_slots([(1,)], 0, 10, 1)
        with self.assertRaises(ValueError):
            available_slots([], 0, 10, True)
        with self.assertRaises(ValueError):
            available_slots([], "0", 10, 1)

    def test_property_against_bruteforce(self):
        busy = [(2, 4), (4, 5), (7, 9), (-2, 1)]
        for duration in range(1, 5):
            expected = []
            for t in range(0, 11 - duration):
                end = t + duration
                if all(t >= e or end <= s for s, e in busy):
                    expected.append(t)
            self.assertEqual(available_slots(busy, 0, 10, duration), expected)

    def test_input_not_mutated(self):
        busy = [(2, 4), (1, 3)]
        snapshot = list(busy)
        available_slots(busy, 0, 6, 1)
        self.assertEqual(busy, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-04', 'library',
    'Library room booking optimizer',
    'library', 'bookings',
    r'''
A library has study-room booking requests, each with a value. Implement
`best_booking_plan(bookings)` in `library/bookings.py` to choose a
non-overlapping subset maximizing total value.

Contract:
- `bookings` is an iterable of `(booking_id, start, end, value)` tuples.
  - `booking_id` must be a non-empty `str` and unique; duplicates raise
    `ValueError`.
  - `start`, `end`, `value` must be integers (not bool); require `start < end`
    and `value >= 0`, otherwise raise `ValueError`.
- Intervals are half-open `[start, end)`; two bookings are compatible when one
  ends at or before the other starts (touching endpoints are compatible).
- Return `(total_value, chosen_ids)` where `chosen_ids` is a sorted list of
  booking ids.
- Optimize in this exact order: (1) maximize total value, (2) minimize number
  of chosen bookings, (3) choose the lexicographically smallest sorted tuple of
  ids. The empty plan is allowed and has value 0, count 0, empty tuple.
- Do not mutate `bookings`.

The current implementation is an unweighted earliest-finish greedy that ignores
booking values and the tie-break rules.
''',
    r'''def best_booking_plan(bookings):
    items = sorted(bookings, key=lambda b: b[2])
    chosen = []
    total = 0
    last_end = None
    for bid, start, end, value in items:
        if last_end is None or start >= last_end:
            chosen.append(bid)
            total += value
            last_end = end
    return total, sorted(chosen)
''',
    r'''import bisect


def best_booking_plan(bookings):
    items = []
    seen = set()
    for booking in bookings:
        if not isinstance(booking, (tuple, list)) or len(booking) != 4:
            raise ValueError("booking must be (id, start, end, value)")
        bid, start, end, value = booking
        if not isinstance(bid, str) or not bid:
            raise ValueError("booking id must be a non-empty string")
        if bid in seen:
            raise ValueError("duplicate booking id: " + bid)
        seen.add(bid)
        for x in (start, end, value):
            if not isinstance(x, int) or isinstance(x, bool):
                raise ValueError("start, end and value must be integers")
        if start >= end:
            raise ValueError("booking must have start < end")
        if value < 0:
            raise ValueError("booking value must be non-negative")
        items.append((bid, start, end, value))

    items.sort(key=lambda b: (b[2], b[1], b[0]))
    ends = [b[2] for b in items]

    def better(a, b):
        # plan = (value, count, ids_tuple)
        if a[0] != b[0]:
            return a[0] > b[0]
        if a[1] != b[1]:
            return a[1] < b[1]
        return a[2] < b[2]

    dp = [(0, 0, ())]
    for i, (bid, start, end, value) in enumerate(items):
        j = bisect.bisect_right(ends, start, 0, i)
        prev = dp[j]
        take = (prev[0] + value, prev[1] + 1,
                tuple(sorted(prev[2] + (bid,))))
        skip = dp[-1]
        dp.append(take if better(take, skip) else skip)
    value, count, ids = dp[-1]
    return value, list(ids)
''',
    r'''import unittest
from library.bookings import best_booking_plan


class TestBookingsVisible(unittest.TestCase):
    def test_weighted_beats_unweighted_greedy(self):
        bookings = [
            ("A", 0, 4, 15),
            ("B", 0, 2, 5),
            ("C", 2, 4, 5),
        ]
        self.assertEqual(best_booking_plan(bookings), (15, ["A"]))

    def test_touching_and_unsorted(self):
        bookings = [
            ("late", 3, 5, 4),
            ("early", 0, 2, 3),
            ("middle", 2, 3, 5),
        ]
        self.assertEqual(best_booking_plan(bookings), (12, ["early", "late", "middle"]))

    def test_empty_and_invalid(self):
        self.assertEqual(best_booking_plan([]), (0, []))
        with self.assertRaises(ValueError):
            best_booking_plan([("A", 2, 2, 1)])
        with self.assertRaises(ValueError):
            best_booking_plan([("A", 0, 1, 1), ("A", 2, 3, 1)])
        with self.assertRaises(ValueError):
            best_booking_plan([("A", 0, 1, -1)])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import itertools
import unittest
from library.bookings import best_booking_plan


class TestBookingsHidden(unittest.TestCase):
    def test_tie_prefers_fewer_bookings(self):
        bookings = [
            ("A", 0, 4, 10),
            ("B", 0, 2, 5),
            ("C", 2, 4, 5),
        ]
        self.assertEqual(best_booking_plan(bookings), (10, ["A"]))

    def test_tie_prefers_lexicographic_ids(self):
        bookings = [
            ("z", 0, 2, 7),
            ("a", 0, 2, 7),
        ]
        self.assertEqual(best_booking_plan(bookings), (7, ["a"]))

    def test_zero_value_does_not_select(self):
        bookings = [("a", 0, 1, 0), ("b", 1, 2, 0)]
        self.assertEqual(best_booking_plan(bookings), (0, []))

    def test_chain_with_gaps_and_breaks(self):
        bookings = [
            ("a", 0, 2, 4),
            ("b", 2, 4, 5),
            ("c", 3, 6, 20),
            ("d", 6, 7, 3),
            ("e", 6, 8, 4),
            ("f", 8, 9, 3),
        ]
        self.assertEqual(best_booking_plan(bookings), (31, ["a", "c", "e", "f"]))

    def test_invalid_types(self):
        with self.assertRaises(ValueError):
            best_booking_plan([("A", 0.5, 2, 3)])
        with self.assertRaises(ValueError):
            best_booking_plan([("", 0, 2, 3)])
        with self.assertRaises(ValueError):
            best_booking_plan([("A", 0, 2, True)])

    def test_property_against_subset_bruteforce(self):
        bookings = [
            ("a", 0, 3, 4),
            ("b", 1, 4, 6),
            ("c", 3, 5, 5),
            ("d", 4, 6, 5),
            ("e", 5, 7, 4),
        ]
        best = (0, 0, ())
        for r in range(len(bookings) + 1):
            for combo in itertools.combinations(bookings, r):
                ordered = sorted(combo, key=lambda x: (x[1], x[2]))
                if any(ordered[i][2] > ordered[i + 1][1] for i in range(len(ordered) - 1)):
                    continue
                val = sum(x[3] for x in combo)
                ids = tuple(sorted(x[0] for x in combo))
                key = (-val, len(ids), ids)
                if key < (-best[0], best[1], best[2]):
                    best = (val, len(ids), ids)
        self.assertEqual(best_booking_plan(bookings), (best[0], list(best[2])))


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-05', 'transit',
    'Transit shortest path with lexicographic tie-break',
    'transit', 'routing',
    r'''
A transit journey planner needs the shortest travel time between two stations
and a deterministic route when several shortest routes exist. Implement
`shortest_path(graph, start, goal)` in `transit/routing.py`.

Contract:
- `graph` maps string node names to iterables of `(neighbor, weight)` pairs.
  Node names must be strings and weights must be positive integers (not bool);
  raise `ValueError` for invalid weights/nodes. Multiple edges are allowed.
  Do not mutate `graph`.
- `start` and `goal` are strings; non-string values raise `ValueError`.
- Return `(distance, path)`.
  - If `start == goal`, return `(0, [start])` even if the node is absent from
    `graph`.
  - If `goal` is unreachable from `start`, return `(None, [])`.
  - Otherwise `distance` is the minimum total weight and `path` is a list of
    node names from `start` to `goal`.
- Among all minimum-weight paths, return the lexicographically smallest node
  sequence (normal Python list/tuple comparison of strings). Weights are
  positive, so cycles never help.
- Self-loops are allowed but harmless; isolated/unknown nodes should not crash.

The current Dijkstra implementation never updates a parent when an equal-cost
route is found, so it can return a lexicographically larger path.
''',
    r'''import heapq


def shortest_path(graph, start, goal):
    if start == goal:
        return 0, [start]
    dist = {start: 0}
    prev = {}
    heap = [(0, start)]
    seen = set()
    while heap:
        d, node = heapq.heappop(heap)
        if node in seen:
            continue
        seen.add(node)
        if node == goal:
            break
        for nxt, w in graph.get(node, []):
            nd = d + w
            if nd < dist.get(nxt, float("inf")):
                dist[nxt] = nd
                prev[nxt] = node
                heapq.heappush(heap, (nd, nxt))
    if goal not in dist:
        return None, []
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    path.reverse()
    return dist[goal], path
''',
    r'''import heapq
from collections import defaultdict


def shortest_path(graph, start, goal):
    if not isinstance(start, str) or not isinstance(goal, str):
        raise ValueError("start and goal must be strings")
    adj = defaultdict(list)
    nodes = set()
    for u, edges in graph.items():
        if not isinstance(u, str):
            raise ValueError("node names must be strings")
        nodes.add(u)
        for edge in edges:
            if not isinstance(edge, (tuple, list)) or len(edge) != 2:
                raise ValueError("edge must be (neighbor, weight)")
            v, w = edge
            if not isinstance(v, str):
                raise ValueError("neighbor must be a string")
            if not isinstance(w, int) or isinstance(w, bool) or w <= 0:
                raise ValueError("edge weights must be positive integers")
            adj[u].append((v, w))
            nodes.add(v)
    if start == goal:
        return 0, [start]
    if start not in nodes or goal not in nodes:
        return None, []
    rev = defaultdict(list)
    for u, edges in adj.items():
        for v, w in edges:
            rev[v].append((u, w))
    dist = {goal: 0}
    heap = [(0, goal)]
    while heap:
        d, node = heapq.heappop(heap)
        if d != dist.get(node):
            continue
        for prev, w in rev.get(node, []):
            nd = d + w
            if nd < dist.get(prev, float("inf")):
                dist[prev] = nd
                heapq.heappush(heap, (nd, prev))
    if start not in dist:
        return None, []
    path = [start]
    cur = start
    while cur != goal:
        candidates = [v for v, w in adj.get(cur, [])
                      if v in dist and w + dist[v] == dist[cur]]
        nxt = min(candidates)
        path.append(nxt)
        cur = nxt
    return dist[start], path
''',
    r'''import unittest
from transit.routing import shortest_path


class TestRoutingVisible(unittest.TestCase):
    def test_weighted_shortest_path(self):
        graph = {
            "A": [("B", 1), ("C", 5)],
            "B": [("C", 1)],
            "C": [],
        }
        self.assertEqual(shortest_path(graph, "A", "C"), (2, ["A", "B", "C"]))

    def test_equal_cost_lexicographic_tie(self):
        graph = {
            "S": [("b", 1), ("a", 2)],
            "b": [("G", 2)],
            "a": [("G", 1)],
            "G": [],
        }
        self.assertEqual(shortest_path(graph, "S", "G"), (3, ["S", "a", "G"]))

    def test_unreachable_start_goal_and_validation(self):
        graph = {"A": [("B", 2)], "B": []}
        self.assertEqual(shortest_path(graph, "A", "Z"), (None, []))
        self.assertEqual(shortest_path(graph, "X", "X"), (0, ["X"]))
        with self.assertRaises(ValueError):
            shortest_path({"A": [("B", 0)]}, "A", "B")
        with self.assertRaises(ValueError):
            shortest_path({"A": [("B", 1)]}, 1, "B")


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from transit.routing import shortest_path


class TestRoutingHidden(unittest.TestCase):
    def test_deeper_lexicographic_tie(self):
        graph = {
            "S": [("b", 1), ("a", 1)],
            "a": [("z", 1), ("m", 1)],
            "b": [("m", 1)],
            "m": [("G", 1)],
            "z": [("G", 1)],
            "G": [],
        }
        # S-a-m-G = 3, S-a-z-G = 3, S-b-m-G = 3; lex smallest is S,a,m,G
        self.assertEqual(shortest_path(graph, "S", "G"), (3, ["S", "a", "m", "G"]))

    def test_cycles_and_parallel_edges(self):
        graph = {
            "A": [("B", 5), ("B", 2), ("A", 1)],
            "B": [("C", 2), ("A", 1)],
            "C": [("B", 2)],
        }
        self.assertEqual(shortest_path(graph, "A", "C"), (4, ["A", "B", "C"]))

    def test_disconnected_components(self):
        graph = {"A": [("B", 1)], "B": [], "C": [("D", 1)], "D": []}
        self.assertEqual(shortest_path(graph, "A", "D"), (None, []))
        self.assertEqual(shortest_path(graph, "C", "D"), (1, ["C", "D"]))

    def test_start_equals_goal_absent(self):
        self.assertEqual(shortest_path({}, "Q", "Q"), (0, ["Q"]))
        self.assertEqual(shortest_path({}, "Q", "R"), (None, []))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            shortest_path({"A": [("B", -1)]}, "A", "B")
        with self.assertRaises(ValueError):
            shortest_path({"A": [("B", True)]}, "A", "B")
        with self.assertRaises(ValueError):
            shortest_path({1: [("B", 1)]}, "A", "B")

    def test_property_distance_and_path_consistency(self):
        graph = {
            "A": [("B", 2), ("C", 2)],
            "B": [("D", 1), ("E", 3)],
            "C": [("D", 3)],
            "D": [("F", 2)],
            "E": [("F", 1)],
            "F": [],
        }
        dist, path = shortest_path(graph, "A", "F")
        self.assertEqual(dist, 5)
        self.assertEqual(path[0], "A")
        self.assertEqual(path[-1], "F")
        total = 0
        for u, v in zip(path, path[1:]):
            weights = [w for nxt, w in graph[u] if nxt == v]
            self.assertTrue(weights)
            total += min(weights)
        self.assertEqual(total, dist)
        # A-C-D-F = 7; A-B-E-F = 6; A-B-D-F = 5
        self.assertEqual(path, ["A", "B", "D", "F"])

    def test_input_not_mutated(self):
        graph = {"A": [("B", 1)], "B": []}
        snapshot = {"A": [("B", 1)], "B": []}
        shortest_path(graph, "A", "B")
        self.assertEqual(graph, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-06', 'energy',
    'Energy grid minimum spanning forest',
    'energy', 'grid',
    r'''
An energy cooperative models substations as integer nodes `0..n-1` and
transmission links as weighted undirected edges. Implement
`minimum_spanning_forest(n, edges)` in `energy/grid.py`.

Contract:
- `n` must be a non-negative `int` (not bool), else raise `ValueError`.
- `edges` is an iterable of `(u, v, weight)` tuples; `u` and `v` must be
  integers in `0 <= u, v < n`, and `weight` must be an int; otherwise raise
  `ValueError`.
- Treat edges as undirected. Self-loops must be ignored. Parallel edges and
  negative weights are allowed. For each chosen edge return canonical
  orientation `(min(u, v), max(u, v), weight)`.
- If the graph is disconnected, return a minimum spanning forest (one minimum
  spanning tree per connected component), including isolated nodes. Do not add
  edges connecting separate components.
- Return `(total_weight, selected_edges, components)`:
  - `total_weight` is the sum of weights of selected edges (0 if none).
  - `selected_edges` is sorted by `(weight, u, v)` after canonicalization.
  - `components` is the number of connected components of the original graph
    (`0` when `n == 0`).
- Among equal total weight forests, choose the lexicographically smallest sorted
  list of canonical edges by running Kruskal with candidates sorted by
  `(weight, u, v)` (self-loops skipped).
- Do not mutate `edges` as a list if given as a list.

The current Kruskal implementation sorts only by weight, so equal-weight edge
ties depend on input order, and it lacks input validation.
''',
    r'''def minimum_spanning_forest(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    selected = []
    total = 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if u == v:
            continue
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            a, b = (u, v) if u < v else (v, u)
            selected.append((a, b, w))
            total += w
    components = len({find(i) for i in range(n)})
    return total, selected, components
''',
    r'''def minimum_spanning_forest(n, edges):
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    parsed = []
    for edge in edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 3:
            raise ValueError("edge must be (u, v, weight)")
        u, v, w = edge
        if (not isinstance(u, int) or isinstance(u, bool) or
                not isinstance(v, int) or isinstance(v, bool)):
            raise ValueError("edge endpoints must be integers")
        if not isinstance(w, int) or isinstance(w, bool):
            raise ValueError("edge weight must be an integer")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("edge endpoint out of range")
        if u == v:
            continue
        a, b = (u, v) if u < v else (v, u)
        parsed.append((w, a, b))
    parsed.sort()
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    selected = []
    total = 0
    for w, a, b in parsed:
        if union(a, b):
            selected.append((a, b, w))
            total += w
    components = len({find(i) for i in range(n)})
    selected.sort(key=lambda e: (e[2], e[0], e[1]))
    return total, selected, components
''',
    r'''import unittest
from energy.grid import minimum_spanning_forest


class TestGridVisible(unittest.TestCase):
    def test_small_connected_graph(self):
        edges = [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 3, 5)]
        self.assertEqual(
            minimum_spanning_forest(4, edges),
            (4, [(0, 2, 1), (1, 3, 1), (1, 2, 2)], 1),
        )

    def test_equal_weight_lexicographic_tie(self):
        edges = [(1, 2, 1), (0, 2, 1), (0, 1, 1)]
        total, selected, comps = minimum_spanning_forest(3, edges)
        self.assertEqual(total, 2)
        self.assertEqual(selected, [(0, 1, 1), (0, 2, 1)])
        self.assertEqual(comps, 1)

    def test_validation_and_empty(self):
        self.assertEqual(minimum_spanning_forest(0, []), (0, [], 0))
        with self.assertRaises(ValueError):
            minimum_spanning_forest(2, [(0, 2, 1)])
        with self.assertRaises(ValueError):
            minimum_spanning_forest(-1, [])
        with self.assertRaises(ValueError):
            minimum_spanning_forest(2, [(0, 1, "x")])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from energy.grid import minimum_spanning_forest


class TestGridHidden(unittest.TestCase):
    def test_disconnected_forest_and_isolated_nodes(self):
        edges = [(0, 1, 3), (0, 2, 1), (3, 4, 2), (5, 5, 0)]
        self.assertEqual(
            minimum_spanning_forest(6, edges),
            (6, [(0, 2, 1), (3, 4, 2), (0, 1, 3)], 3),
        )

    def test_self_loops_and_parallel_edges(self):
        edges = [(0, 0, -100), (0, 1, 5), (1, 0, 2), (1, 2, 4), (0, 2, 4)]
        total, selected, comps = minimum_spanning_forest(3, edges)
        self.assertEqual(total, 6)
        self.assertEqual(selected, [(0, 1, 2), (0, 2, 4)])
        self.assertEqual(comps, 1)

    def test_negative_weights(self):
        edges = [(0, 1, -2), (1, 2, -3), (0, 2, -4)]
        self.assertEqual(
            minimum_spanning_forest(3, edges),
            (-7, [(0, 2, -4), (1, 2, -3)], 1),
        )

    def test_no_edges(self):
        self.assertEqual(minimum_spanning_forest(3, []), (0, [], 3))

    def test_does_not_mutate_input(self):
        edges = [(1, 2, 1), (0, 1, 1)]
        snapshot = list(edges)
        minimum_spanning_forest(3, edges)
        self.assertEqual(edges, snapshot)

    def test_invalid_types_and_shapes(self):
        for bad in [
            (2, [(0, 1, True)]),
            (2, [(0, 1)]),
            (2, [(0, 1.0, 2)]),
            (-1, []),
            (True, []),
        ]:
            with self.assertRaises(ValueError):
                minimum_spanning_forest(*bad)

    def test_forest_properties(self):
        n = 7
        edges = [(0, 1, 2), (2, 3, 2), (1, 2, 1), (4, 5, 5), (5, 6, 5), (4, 6, 4)]
        total, selected, comps = minimum_spanning_forest(n, edges)
        self.assertEqual(comps, 2)
        self.assertEqual(len(selected), n - comps)
        self.assertEqual(total, sum(e[2] for e in selected))
        self.assertEqual(selected[-1], (4, 5, 5))


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-07', 'factory',
    'Factory task dependency planner',
    'factory', 'planner',
    r'''
A factory planner needs a deterministic build order for assembly tasks with
prerequisite dependencies. Implement `plan_order(tasks)` in
`factory/planner.py`.

Contract:
- `tasks` is a mapping from task name (`str`) to an iterable of prerequisite
  task names. Task names must be non-empty strings; prerequisites must exist in
  `tasks`, otherwise raise `ValueError`. Repeated prerequisites in one task's
  list count once.
- Return a list of all task names such that every prerequisite appears before
  its dependent.
- Among all valid orders, return the lexicographically smallest list (compare
  task name strings; a min-heap Kahn algorithm produces this).
- Raise `ValueError` if the dependency graph contains any cycle (including a
  self-dependency) or any unknown prerequisite.
- `tasks == {}` returns `[]`.
- Do not mutate the input mapping or its dependency lists.

The current implementation uses insertion-order FIFO queueing, does not produce
a lexicographically smallest order, and silently returns partial results for
cycles.
''',
    r'''from collections import deque


def plan_order(tasks):
    q = deque(name for name in tasks if not set(tasks[name]))
    children = {name: [] for name in tasks}
    indeg = {name: len(set(tasks[name])) for name in tasks}
    for name, deps in tasks.items():
        for dep in set(deps):
            children[dep].append(name)
    order = []
    while q:
        name = q.popleft()
        order.append(name)
        for child in children[name]:
            indeg[child] -= 1
            if indeg[child] == 0:
                q.append(child)
    return order
''',
    r'''import heapq


def plan_order(tasks):
    graph = {}
    for name in tasks:
        if not isinstance(name, str) or not name:
            raise ValueError("task names must be non-empty strings")
        graph[name] = None
    children = {name: [] for name in graph}
    indeg = {name: 0 for name in graph}
    for name, deps in tasks.items():
        seen = set()
        for dep in deps:
            if not isinstance(dep, str) or dep not in graph:
                raise ValueError("unknown prerequisite: " + str(dep))
            if dep not in seen:
                seen.add(dep)
                children[dep].append(name)
                indeg[name] += 1
    heap = [name for name in graph if indeg[name] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        name = heapq.heappop(heap)
        order.append(name)
        for child in children[name]:
            indeg[child] -= 1
            if indeg[child] == 0:
                heapq.heappush(heap, child)
    if len(order) != len(graph):
        raise ValueError("dependency cycle detected")
    return order
''',
    r'''import unittest
from factory.planner import plan_order


class TestPlannerVisible(unittest.TestCase):
    def test_basic_chain(self):
        tasks = {"paint": ["sand"], "sand": ["order"], "order": []}
        self.assertEqual(plan_order(tasks), ["order", "sand", "paint"])

    def test_lexicographically_smallest_tie(self):
        tasks = {"z": [], "a": [], "m": ["a"]}
        self.assertEqual(plan_order(tasks), ["a", "m", "z"])

    def test_cycle_and_unknown_dependency(self):
        with self.assertRaises(ValueError):
            plan_order({"a": ["b"], "b": ["a"]})
        with self.assertRaises(ValueError):
            plan_order({"a": ["missing"]})
        with self.assertRaises(ValueError):
            plan_order({"a": ["a"]})
        self.assertEqual(plan_order({}), [])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from factory.planner import plan_order


class TestPlannerHidden(unittest.TestCase):
    def test_diamond_and_independent_tasks(self):
        tasks = {
            "inspect": ["paint", "install"],
            "paint": ["wire"],
            "install": ["wire"],
            "wire": [],
            "cleanup": [],
        }
        self.assertEqual(
            plan_order(tasks),
            ["cleanup", "wire", "install", "paint", "inspect"],
        )

    def test_duplicate_prerequisites_count_once(self):
        tasks = {"b": ["a", "a"], "a": []}
        self.assertEqual(plan_order(tasks), ["a", "b"])

    def test_long_cycle_and_self_cycle(self):
        with self.assertRaises(ValueError):
            plan_order({"a": ["c"], "b": ["a"], "c": ["b"]})
        with self.assertRaises(ValueError):
            plan_order({"a": [], "b": ["b"]})

    def test_unknown_dependency_with_valid_tasks(self):
        with self.assertRaises(ValueError):
            plan_order({"a": [], "b": ["a", "ghost"]})

    def test_dependencies_precede_dependents_property(self):
        tasks = {
            "t7": ["t2", "t5"],
            "t1": [],
            "t3": ["t1"],
            "t2": ["t1"],
            "t6": ["t3"],
            "t5": ["t2"],
            "t4": [],
        }
        order = plan_order(tasks)
        self.assertEqual(sorted(order), sorted(tasks))
        pos = {name: i for i, name in enumerate(order)}
        for task, deps in tasks.items():
            for dep in deps:
                self.assertLess(pos[dep], pos[task])
        self.assertEqual(order[:3], ["t1", "t2", "t3"])

    def test_input_not_mutated(self):
        tasks = {"b": ["a"], "a": []}
        snapshot = {k: list(v) for k, v in tasks.items()}
        plan_order(tasks)
        self.assertEqual(tasks, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'algorithm-08', 'school',
    'School course selection knapsack',
    'school', 'enrollment',
    r'''
A school advisor must pick courses under a credit limit. Implement
`select_courses(courses, capacity)` in `school/enrollment.py`.

Contract:
- `courses` is an iterable of `(course_id, credits, value)` tuples:
  `course_id` must be a unique non-empty string, `credits` a positive int
  (not bool), `value` a non-negative int (not bool). Invalid entries or
  duplicate ids raise `ValueError`.
- `capacity` must be a non-negative int (not bool), else raise `ValueError`.
- Choose a subset of courses whose total credits do not exceed `capacity` and
  which maximizes total value.
- Tie-break exactly: maximize total value; then minimize total credits; then
  choose the lexicographically smallest sorted tuple of course ids.
- Return `(total_value, total_credits, chosen_ids_sorted)`.
- If no course improves on the empty selection (including capacity 0 or only
  zero-value courses), return `(0, 0, [])`.
- Each course can be chosen at most once. Do not mutate `courses`.

The current implementation uses a greedy value/credit ratio that is not optimal.
''',
    r'''def select_courses(courses, capacity):
    items = sorted(courses, key=lambda c: (-c[2] / c[1], -c[2], c[0]))
    used = 0
    value = 0
    ids = []
    for cid, credits, val in items:
        if used + credits <= capacity:
            used += credits
            value += val
            ids.append(cid)
    return value, used, sorted(ids)
''',
    r'''def select_courses(courses, capacity):
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    items = []
    seen = set()
    for course in courses:
        if not isinstance(course, (tuple, list)) or len(course) != 3:
            raise ValueError("course must be (id, credits, value)")
        cid, credits, value = course
        if not isinstance(cid, str) or not cid:
            raise ValueError("course id must be a non-empty string")
        if cid in seen:
            raise ValueError("duplicate course id: " + cid)
        seen.add(cid)
        if not isinstance(credits, int) or isinstance(credits, bool) or credits <= 0:
            raise ValueError("credits must be a positive integer")
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("value must be a non-negative integer")
        items.append((cid, credits, value))

    def better(a, b):
        # plan = (total_value, total_credits, ids_tuple)
        if a[0] != b[0]:
            return a[0] > b[0]
        if a[1] != b[1]:
            return a[1] < b[1]
        return a[2] < b[2]

    dp = [None] * (capacity + 1)
    dp[0] = (0, 0, ())
    for cid, credits, value in items:
        for w in range(capacity, credits - 1, -1):
            prev = dp[w - credits]
            if prev is None:
                continue
            cand = (prev[0] + value, prev[1] + credits,
                    tuple(sorted(prev[2] + (cid,))))
            if dp[w] is None or better(cand, dp[w]):
                dp[w] = cand
    best = (0, 0, ())
    for plan in dp:
        if plan is not None and better(plan, best):
            best = plan
    return best[0], best[1], list(best[2])
''',
    r'''import unittest
from school.enrollment import select_courses


class TestEnrollmentVisible(unittest.TestCase):
    def test_greedy_is_not_optimal(self):
        courses = [("A", 8, 100), ("B", 5, 60), ("C", 5, 60)]
        self.assertEqual(select_courses(courses, 10), (120, 10, ["B", "C"]))

    def test_basic_selection(self):
        courses = [("math", 4, 10), ("art", 3, 6), ("lab", 3, 6)]
        self.assertEqual(select_courses(courses, 7), (16, 7, ["art", "math"]))

    def test_validation_and_empty(self):
        self.assertEqual(select_courses([], 5), (0, 0, []))
        with self.assertRaises(ValueError):
            select_courses([("A", 0, 5)], 5)
        with self.assertRaises(ValueError):
            select_courses([("A", 1, 5), ("A", 2, 6)], 5)
        with self.assertRaises(ValueError):
            select_courses([], -1)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import itertools
import unittest
from school.enrollment import select_courses


class TestEnrollmentHidden(unittest.TestCase):
    def test_tie_prefers_min_credits(self):
        courses = [("A", 5, 10), ("B", 3, 10)]
        self.assertEqual(select_courses(courses, 5), (10, 3, ["B"]))

    def test_tie_prefers_lexicographic_ids(self):
        courses = [("z", 2, 10), ("a", 2, 10), ("m", 2, 10)]
        self.assertEqual(select_courses(courses, 2), (10, 2, ["a"]))

    def test_zero_value_and_zero_capacity(self):
        courses = [("A", 1, 0), ("B", 1, 5)]
        self.assertEqual(select_courses(courses, 1), (5, 1, ["B"]))
        self.assertEqual(select_courses([("A", 1, 0)], 1), (0, 0, []))
        self.assertEqual(select_courses([("A", 1, 5)], 0), (0, 0, []))

    def test_exact_capacity_pack(self):
        courses = [("A", 3, 5), ("B", 4, 6), ("C", 2, 3)]
        self.assertEqual(select_courses(courses, 7), (11, 7, ["A", "B"]))

    def test_invalid_inputs(self):
        for bad_capacity in (-1, True, 2.5):
            with self.assertRaises(ValueError):
                select_courses([], bad_capacity)
        with self.assertRaises(ValueError):
            select_courses([("A", 1, -2)], 3)
        with self.assertRaises(ValueError):
            select_courses([("", 1, 2)], 3)
        with self.assertRaises(ValueError):
            select_courses([("A", True, 2)], 3)

    def test_property_against_subset_bruteforce(self):
        courses = [
            ("a", 2, 3),
            ("b", 3, 4),
            ("c", 4, 5),
            ("d", 5, 8),
        ]
        capacity = 7
        best = (0, 0, ())
        for r in range(len(courses) + 1):
            for combo in itertools.combinations(courses, r):
                credits = sum(c[1] for c in combo)
                if credits > capacity:
                    continue
                val = sum(c[2] for c in combo)
                ids = tuple(sorted(c[0] for c in combo))
                key = (-val, credits, ids)
                best_key = (-best[0], best[1], best[2])
                if key < best_key:
                    best = (val, credits, ids)
        self.assertEqual(select_courses(courses, capacity),
                         (best[0], best[1], list(best[2])))

    def test_input_not_mutated(self):
        courses = [("B", 5, 60), ("A", 8, 100)]
        snapshot = list(courses)
        select_courses(courses, 10)
        self.assertEqual(courses, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'B', 'dedupe-events', 'banking',
    'Banking versioned event deduplication with tombstones',
    'banking', 'event_dedupe',
    r'''
A banking event ledger receives multiple versions of account events. Implement
`dedupe_events(events)` in `banking/event_dedupe.py`.

Contract:
- `events` is an iterable of dicts. Each dict must contain:
  - `event_id`: non-empty `str`
  - `version`: int (not bool)
  - `timestamp`: int (not bool)
  - `status`: exactly `"active"` or `"deleted"`
  Missing required keys or invalid values raise `ValueError`. Extra keys such
  as `payload` are allowed and preserved on the returned event dicts.
- Group events by `event_id`. For each group choose the winning event by:
  highest `version`; tie -> latest `timestamp`; tie -> last occurrence in the
  input order.
- If the winner's status is `"deleted"`, omit the event_id entirely (a
  tombstone suppresses older active events). If an older deleted record loses
  to a newer active record, the active record is kept.
- Return a list of shallow copies of the winning event dicts (same content,
  independent top-level dicts) sorted by `event_id` ascending. Do not mutate
  the input events or the input list.
- Empty input returns `[]`.

The current implementation keeps the first event per id, ignores versions and
tombstones, preserves input order, and does not validate records.
''',
    r'''def dedupe_events(events):
    seen = set()
    out = []
    for event in events:
        eid = event["event_id"]
        if eid not in seen:
            seen.add(eid)
            out.append(event)
    return out
''',
    r'''def dedupe_events(events):
    required = ("event_id", "version", "timestamp", "status")
    winners = {}
    for idx, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("event must be a dict")
        for key in required:
            if key not in event:
                raise ValueError("missing event key: " + key)
        eid = event["event_id"]
        if not isinstance(eid, str) or not eid:
            raise ValueError("event_id must be a non-empty string")
        version = event["version"]
        timestamp = event["timestamp"]
        status = event["status"]
        if not isinstance(version, int) or isinstance(version, bool):
            raise ValueError("version must be an integer")
        if not isinstance(timestamp, int) or isinstance(timestamp, bool):
            raise ValueError("timestamp must be an integer")
        if status not in ("active", "deleted"):
            raise ValueError("status must be active or deleted")
        rank = (version, timestamp, idx)
        if eid not in winners or rank > winners[eid][0]:
            winners[eid] = (rank, event)
    result = []
    for eid in sorted(winners):
        event = winners[eid][1]
        if event["status"] != "deleted":
            result.append(dict(event))
    return result
''',
    r'''import unittest
from banking.event_dedupe import dedupe_events


class TestEventDedupeVisible(unittest.TestCase):
    def test_highest_version_and_sorted_output(self):
        events = [
            {"event_id": "b", "version": 1, "timestamp": 10,
             "status": "active", "amount": 5},
            {"event_id": "a", "version": 1, "timestamp": 5,
             "status": "active", "amount": 1},
            {"event_id": "a", "version": 2, "timestamp": 7,
             "status": "active", "amount": 2},
        ]
        result = dedupe_events(events)
        self.assertEqual([e["event_id"] for e in result], ["a", "b"])
        self.assertEqual(result[0]["version"], 2)
        self.assertEqual(result[0]["amount"], 2)

    def test_tombstone_omits_event(self):
        events = [
            {"event_id": "x", "version": 1, "timestamp": 10,
             "status": "active"},
            {"event_id": "x", "version": 2, "timestamp": 11,
             "status": "deleted"},
            {"event_id": "y", "version": 1, "timestamp": 9,
             "status": "active"},
        ]
        result = dedupe_events(events)
        self.assertEqual([e["event_id"] for e in result], ["y"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            dedupe_events([{"event_id": "a", "version": 1, "timestamp": 1}])
        with self.assertRaises(ValueError):
            dedupe_events([{"event_id": "a", "version": 1, "timestamp": 1,
                            "status": "pending"}])
        self.assertEqual(dedupe_events([]), [])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from banking.event_dedupe import dedupe_events


class TestEventDedupeHidden(unittest.TestCase):
    def test_version_tie_uses_latest_timestamp(self):
        events = [
            {"event_id": "acct", "version": 3, "timestamp": 50,
             "status": "active", "v": "old"},
            {"event_id": "acct", "version": 3, "timestamp": 80,
             "status": "active", "v": "new"},
        ]
        result = dedupe_events(events)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["v"], "new")

    def test_version_timestamp_tie_uses_last_occurrence(self):
        events = [
            {"event_id": "acct", "version": 2, "timestamp": 10,
             "status": "active", "v": 1},
            {"event_id": "acct", "version": 2, "timestamp": 10,
             "status": "active", "v": 2},
        ]
        result = dedupe_events(events)
        self.assertEqual(result[0]["v"], 2)

    def test_older_tombstone_does_not_hide_newer_active(self):
        events = [
            {"event_id": "k", "version": 1, "timestamp": 20,
             "status": "deleted"},
            {"event_id": "k", "version": 2, "timestamp": 10,
             "status": "active"},
        ]
        result = dedupe_events(events)
        self.assertEqual([(e["event_id"], e["status"]) for e in result],
                         [("k", "active")])

    def test_newer_tombstone_with_same_version_suppresses(self):
        events = [
            {"event_id": "k", "version": 4, "timestamp": 10,
             "status": "active"},
            {"event_id": "k", "version": 4, "timestamp": 12,
             "status": "deleted"},
        ]
        self.assertEqual(dedupe_events(events), [])

    def test_invalid_records(self):
        base = {"event_id": "a", "version": 1, "timestamp": 1,
                "status": "active"}
        for mutation in [
            {"event_id": ""},
            {"version": True},
            {"timestamp": "1"},
            {"status": "unknown"},
        ]:
            event = dict(base)
            event.update(mutation)
            with self.assertRaises(ValueError):
                dedupe_events([event])
        with self.assertRaises(ValueError):
            dedupe_events(["not a dict"])

    def test_input_not_mutated(self):
        events = [
            {"event_id": "a", "version": 1, "timestamp": 1,
             "status": "active", "payload": {"x": 1}},
        ]
        snapshot = [dict(e) for e in events]
        result = dedupe_events(events)
        self.assertEqual(events, snapshot)
        result[0]["extra"] = 1
        self.assertNotIn("extra", events[0])


if __name__ == '__main__':
    unittest.main()
''',
)

# ============================== BANK C ==============================

add(
    'C', 'algorithm-02', 'logistics',
    'Logistics first-fit decreasing pallet packing',
    'logistics', 'packing',
    r'''
A logistics depot packs orders into fixed-capacity pallets using First-Fit
Decreasing (FFD). Implement `pack_shipments(shipments, capacity)` in
`logistics/packing.py`.

Contract:
- `shipments` is an iterable of `(order_id, weight)` tuples. `order_id` must be
  a unique non-empty string; `weight` must be a positive int (not bool) and
  `weight <= capacity`. Duplicate ids, invalid values, or `capacity` not a
  positive int (not bool) raise `ValueError`.
- Sort orders by `(-weight, order_id)` (heaviest first, ties by order_id).
- For each order in that order, place it in the first existing bin (lowest bin
  index, in creation order) whose current load + weight <= capacity; if none
  fits, open a new bin at the end. This is First-Fit Decreasing, not Next-Fit.
- Return the list of bins; each bin is a list of order ids in the order they
  were placed into that bin. Empty input returns `[]`.
- The sum of weights in any bin must not exceed `capacity`, and every order
  must appear exactly once.
- Do not mutate `shipments`.

The current implementation uses next-fit (only checking the most recent bin)
and lacks validation.
''',
    r'''def pack_shipments(shipments, capacity):
    items = sorted(shipments, key=lambda x: (-x[1], x[0]))
    bins = []
    loads = []
    for oid, weight in items:
        if not bins or loads[-1] + weight > capacity:
            bins.append([oid])
            loads.append(weight)
        else:
            bins[-1].append(oid)
            loads[-1] += weight
    return bins
''',
    r'''def pack_shipments(shipments, capacity):
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity <= 0:
        raise ValueError("capacity must be a positive integer")
    items = []
    seen = set()
    for shipment in shipments:
        if not isinstance(shipment, (tuple, list)) or len(shipment) != 2:
            raise ValueError("shipment must be (order_id, weight)")
        oid, weight = shipment
        if not isinstance(oid, str) or not oid:
            raise ValueError("order_id must be a non-empty string")
        if oid in seen:
            raise ValueError("duplicate order id: " + oid)
        seen.add(oid)
        if not isinstance(weight, int) or isinstance(weight, bool) or weight <= 0:
            raise ValueError("weight must be a positive integer")
        if weight > capacity:
            raise ValueError("weight exceeds capacity")
        items.append((oid, weight))
    items.sort(key=lambda x: (-x[1], x[0]))
    bins = []
    loads = []
    for oid, weight in items:
        placed = False
        for i in range(len(bins)):
            if loads[i] + weight <= capacity:
                bins[i].append(oid)
                loads[i] += weight
                placed = True
                break
        if not placed:
            bins.append([oid])
            loads.append(weight)
    return bins
''',
    r'''import unittest
from logistics.packing import pack_shipments


class TestPackingVisible(unittest.TestCase):
    def test_first_fit_differs_from_next_fit(self):
        shipments = [("A", 6), ("B", 5), ("C", 4), ("D", 1)]
        self.assertEqual(
            pack_shipments(shipments, 10),
            [["A", "C"], ["B", "D"]],
        )

    def test_empty_and_exact_fit(self):
        self.assertEqual(pack_shipments([], 5), [])
        self.assertEqual(
            pack_shipments([("x", 5), ("y", 5)], 5),
            [["x"], ["y"]],
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            pack_shipments([("A", 11)], 10)
        with self.assertRaises(ValueError):
            pack_shipments([("A", 4), ("A", 4)], 10)
        with self.assertRaises(ValueError):
            pack_shipments([("A", 0)], 10)
        with self.assertRaises(ValueError):
            pack_shipments([("A", 1)], 0)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from logistics.packing import pack_shipments


class TestPackingHidden(unittest.TestCase):
    def test_tie_sort_and_shared_bin(self):
        shipments = [("c", 3), ("b", 4), ("a", 4)]
        # sorted: a(4), b(4), c(3); a+b=8 fits bin0; c goes bin1
        self.assertEqual(
            pack_shipments(shipments, 10),
            [["a", "b"], ["c"]],
        )

    def test_reuses_earlier_bin(self):
        shipments = [("a", 6), ("b", 4), ("c", 5), ("d", 3), ("e", 1)]
        # sorted: a6, c5, b4, d3, e1
        # bin0: a6; c5 -> bin1; b4 -> bin0 (10); d3 -> bin1 (8); e1 -> bin1 (9)
        self.assertEqual(
            pack_shipments(shipments, 10),
            [["a", "b"], ["c", "d", "e"]],
        )

    def test_properties_all_orders_once_and_capacity(self):
        shipments = [("p1", 7), ("p2", 2), ("p3", 5), ("p4", 3), ("p5", 6), ("p6", 1)]
        capacity = 8
        bins = pack_shipments(shipments, capacity)
        weights = dict(shipments)
        seen_ids = [oid for b in bins for oid in b]
        self.assertEqual(sorted(seen_ids), sorted(weights))
        for b in bins:
            self.assertLessEqual(sum(weights[o] for o in b), capacity)
        self.assertEqual(bins, [["p1", "p6"], ["p5", "p2"], ["p3", "p4"]])

    def test_invalid_records(self):
        for bad in [
            ("no-id",),
            (7, 3),
            ("A", 2.5),
        ]:
            with self.assertRaises(ValueError):
                pack_shipments([bad], 10)
        with self.assertRaises(ValueError):
            pack_shipments([("A", True)], 10)
        with self.assertRaises(ValueError):
            pack_shipments([("A", 2)], -3)

    def test_input_not_mutated(self):
        shipments = [("b", 4), ("a", 4)]
        snapshot = list(shipments)
        pack_shipments(shipments, 5)
        self.assertEqual(shipments, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-03', 'hospital',
    'Hospital operating room concurrency and assignment',
    'hospital', 'rooms',
    r'''
A hospital scheduling module needs both the peak room demand and a deterministic
lowest-index room assignment. Implement two functions in `hospital/rooms.py`:
`min_rooms(appointments)` and `assign_rooms(appointments)`.

Contract:
- `appointments` is an iterable of `(start, end)` integer pairs (not bool)
  with `start < end`, describing half-open intervals `[start, end)`. Invalid
  pairs raise `ValueError`.
- `min_rooms(appointments)` returns the minimum number of rooms needed, i.e.
  the maximum number of intervals overlapping at any instant. Empty input
  returns `0`. Touching intervals like `(0, 1)` and `(1, 2)` do NOT overlap.
- `assign_rooms(appointments)` returns a list of rooms, each a list of
  `(start, end)` tuples in assignment order:
  - Sort appointments by `(start, end)`.
  - For each appointment, assign it to the smallest room index whose last
    assigned interval ends at or before the new `start`; if no room is free,
    create a new room at the end of the list.
  - Empty input returns `[]`.
- The number of rooms returned by `assign_rooms` must equal `min_rooms`.
- Do not mutate `appointments`.

The current implementation treats touching intervals as overlapping and lacks
validation.
''',
    r'''def min_rooms(appointments):
    events = []
    for start, end in appointments:
        events.append((start, 1))
        events.append((end, -1))
    events.sort(key=lambda x: (x[0], -x[1]))
    cur = 0
    peak = 0
    for _, delta in events:
        cur += delta
        if cur > peak:
            peak = cur
    return peak


def assign_rooms(appointments):
    ordered = sorted(appointments, key=lambda x: x[0])
    rooms = []
    ends = []
    for start, end in ordered:
        placed = False
        for i in range(len(ends)):
            if ends[i] < start:
                rooms[i].append((start, end))
                ends[i] = end
                placed = True
                break
        if not placed:
            rooms.append([(start, end)])
            ends.append(end)
    return rooms
''',
    r'''def _parse(appointments):
    parsed = []
    for item in appointments:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError("appointment must be a (start, end) pair")
        start, end = item
        if (not isinstance(start, int) or isinstance(start, bool) or
                not isinstance(end, int) or isinstance(end, bool)):
            raise ValueError("appointment bounds must be integers")
        if start >= end:
            raise ValueError("appointment must have start < end")
        parsed.append((start, end))
    return parsed


def min_rooms(appointments):
    parsed = _parse(appointments)
    events = []
    for start, end in parsed:
        events.append((start, 1))
        events.append((end, -1))
    events.sort(key=lambda x: (x[0], x[1]))
    cur = 0
    peak = 0
    for _, delta in events:
        cur += delta
        if cur > peak:
            peak = cur
    return peak


def assign_rooms(appointments):
    parsed = _parse(appointments)
    parsed.sort(key=lambda x: (x[0], x[1]))
    rooms = []
    ends = []
    for start, end in parsed:
        chosen = None
        for i in range(len(ends)):
            if ends[i] <= start:
                chosen = i
                break
        if chosen is None:
            rooms.append([(start, end)])
            ends.append(end)
        else:
            rooms[chosen].append((start, end))
            ends[chosen] = end
    return rooms
''',
    r'''import unittest
from hospital.rooms import assign_rooms, min_rooms


class TestRoomsVisible(unittest.TestCase):
    def test_touching_intervals_do_not_overlap(self):
        appointments = [(0, 1), (1, 2), (2, 3)]
        self.assertEqual(min_rooms(appointments), 1)
        self.assertEqual(assign_rooms(appointments),
                         [[(0, 1), (1, 2), (2, 3)]])

    def test_overlap_peak_and_assignment(self):
        appointments = [(2, 3), (0, 5), (1, 2)]
        self.assertEqual(min_rooms(appointments), 2)
        self.assertEqual(
            assign_rooms(appointments),
            [[(0, 5)], [(1, 2), (2, 3)]],
        )

    def test_empty_and_validation(self):
        self.assertEqual(min_rooms([]), 0)
        self.assertEqual(assign_rooms([]), [])
        with self.assertRaises(ValueError):
            min_rooms([(3, 3)])
        with self.assertRaises(ValueError):
            assign_rooms([(0, 2), (4, 1)])
        with self.assertRaises(ValueError):
            min_rooms([(0, True)])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from hospital.rooms import assign_rooms, min_rooms


class TestRoomsHidden(unittest.TestCase):
    def test_sweep_with_simultaneous_end_start(self):
        appointments = [(0, 4), (4, 8), (2, 4), (4, 5)]
        self.assertEqual(min_rooms(appointments), 2)
        rooms = assign_rooms(appointments)
        self.assertEqual(len(rooms), 2)
        self.assertEqual(
            rooms,
            [[(0, 4), (4, 5)], [(2, 4), (4, 8)]],
        )

    def test_same_start_sorted_by_end(self):
        appointments = [(0, 10), (0, 2), (1, 3)]
        self.assertEqual(min_rooms(appointments), 3)
        self.assertEqual(
            assign_rooms(appointments),
            [[(0, 2)], [(0, 10)], [(1, 3)]],
        )

    def test_lowest_index_room_reused(self):
        appointments = [(3, 4), (0, 2), (2, 5)]
        self.assertEqual(
            assign_rooms(appointments),
            [[(0, 2), (2, 5)], [(3, 4)]],
        )

    def test_properties_rooms_match_peak_and_are_disjoint(self):
        appointments = [(5, 8), (0, 3), (1, 6), (7, 9), (2, 4), (8, 10)]
        peak = min_rooms(appointments)
        rooms = assign_rooms(appointments)
        self.assertEqual(len(rooms), peak)
        flat = sorted(iv for room in rooms for iv in room)
        self.assertEqual(flat, sorted(appointments))
        for room in rooms:
            for (s1, e1), (s2, e2) in zip(room, room[1:]):
                self.assertLessEqual(e1, s2)

    def test_invalid_shapes(self):
        for bad in [[(1,)], [(0, 1, 2)], [("a", "b")], [(0, 2.0)]]:
            with self.assertRaises(ValueError):
                min_rooms(bad)
            with self.assertRaises(ValueError):
                assign_rooms(bad)

    def test_input_not_mutated(self):
        appointments = [(2, 4), (0, 1)]
        snapshot = list(appointments)
        min_rooms(appointments)
        assign_rooms(appointments)
        self.assertEqual(appointments, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-04', 'museum',
    'Museum artifact run-length encoding',
    'museum', 'runlength',
    r'''
A museum catalog stores runs of repeated artifact classifications. Implement
`run_length_encode(items)` and `run_length_decode(runs)` in
`museum/runlength.py`.

Contract:
- `run_length_encode(items)` takes any iterable of equality-comparable items and
  returns a list of `(item, count)` tuples where consecutive equal items are
  merged into one run. Empty input returns `[]`. Single item gives
  `[(item, 1)]`. Do not mutate or consume the caller's list semantics beyond
  iteration (lists remain unchanged).
- `run_length_decode(runs)` takes an iterable of `(item, count)` pairs. Each
  pair must have exactly two elements and `count` must be an `int` (not bool)
  with `count >= 1`; otherwise raise `ValueError`. Return the expanded list of
  items in order. Empty runs returns `[]`.
- `run_length_decode(run_length_encode(items))` must equal `list(items)` for any
  list of items.

The current encoder drops the final item and the decoder does not validate
counts.
''',
    r'''def run_length_encode(items):
    vals = list(items)
    out = []
    for i in range(len(vals) - 1):
        if out and out[-1][0] == vals[i]:
            out[-1] = (vals[i], out[-1][1] + 1)
        else:
            out.append((vals[i], 1))
    return out


def run_length_decode(runs):
    out = []
    for item, count in runs:
        out.extend([item] * count)
    return out
''',
    r'''def run_length_encode(items):
    out = []
    for item in items:
        if out and out[-1][0] == item:
            out[-1] = (item, out[-1][1] + 1)
        else:
            out.append((item, 1))
    return out


def run_length_decode(runs):
    out = []
    for run in runs:
        if not isinstance(run, (tuple, list)) or len(run) != 2:
            raise ValueError("run must be an (item, count) pair")
        item, count = run
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("run count must be a positive integer")
        out.extend([item] * count)
    return out
''',
    r'''import unittest
from museum.runlength import run_length_decode, run_length_encode


class TestRunLengthVisible(unittest.TestCase):
    def test_encode_basic_runs(self):
        self.assertEqual(
            run_length_encode(["a", "a", "b", "a"]),
            [("a", 2), ("b", 1), ("a", 1)],
        )

    def test_decode_and_roundtrip(self):
        runs = [("x", 3), ("y", 1)]
        self.assertEqual(run_length_decode(runs), ["x", "x", "x", "y"])
        data = [1, 1, 2, 2, 2, 1]
        self.assertEqual(run_length_decode(run_length_encode(data)), data)

    def test_decode_validation(self):
        for bad in [[("a", 0)], [("a", -1)], [("a", True)], [("a",)], [("a", 1.5)]]:
            with self.assertRaises(ValueError):
                run_length_decode(bad)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from museum.runlength import run_length_decode, run_length_encode


class TestRunLengthHidden(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(run_length_encode([]), [])
        self.assertEqual(run_length_encode(["only"]), [("only", 1)])
        self.assertEqual(run_length_decode([]), [])
        self.assertEqual(run_length_decode([("z", 1)]), ["z"])

    def test_multi_char_unicode_and_ints(self):
        data = ["ab", "ab", "🙂", 3, 3, 3, "", ""]
        encoded = run_length_encode(data)
        self.assertEqual(
            encoded,
            [("ab", 2), ("🙂", 1), (3, 3), ("", 2)],
        )
        self.assertEqual(run_length_decode(encoded), data)

    def test_all_alternating(self):
        data = [1, 2, 1, 2, 1]
        self.assertEqual(
            run_length_encode(data),
            [(1, 1), (2, 1), (1, 1), (2, 1), (1, 1)],
        )

    def test_roundtrip_property(self):
        datasets = [
            [5],
            [5, 5, 5, 5],
            [0, 1, 1, 0, 0, 2, 2, 2, 0],
            ["a", "b", "c"],
            [[1], [1], [2]],
        ]
        for data in datasets:
            self.assertEqual(run_length_decode(run_length_encode(data)), data)

    def test_invalid_runs(self):
        for bad in [[("a", False)], [("a", "2")], [("a", 2, 3)]]:
            with self.assertRaises(ValueError):
                run_length_decode(bad)

    def test_input_not_mutated(self):
        data = ["a", "a", "b"]
        snapshot = list(data)
        encoded = run_length_encode(data)
        self.assertEqual(data, snapshot)
        runs = [("a", 2)]
        runs_snapshot = list(runs)
        run_length_decode(runs)
        self.assertEqual(runs, runs_snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-05', 'railway',
    'Railway serial pattern overlapping search',
    'railway', 'pattern',
    r'''
A railway inspection system searches carriage serial strings for a diagnostic
pattern and must report overlapping matches. Implement `find_all(text, pattern)`
in `railway/pattern.py`.

Contract:
- `text` must be a `str`, `pattern` must be a non-empty `str`; otherwise raise
  `ValueError` (including empty pattern).
- Return a list of all 0-based start indices where `pattern` occurs in `text`,
  including overlapping occurrences, in ascending order. Matching is
  case-sensitive and works on arbitrary Unicode strings.
- If `text` is empty or shorter than `pattern`, return `[]`.
- Use an efficient linear-time search such as KMP; do not mutate inputs.

The current implementation uses `str.find` and advances past the whole match,
so it misses overlapping occurrences and does not validate inputs.
''',
    r'''def find_all(text, pattern):
    if not pattern:
        return []
    result = []
    start = 0
    while True:
        idx = text.find(pattern, start)
        if idx == -1:
            break
        result.append(idx)
        start = idx + len(pattern)
    return result
''',
    r'''def find_all(text, pattern):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if not isinstance(pattern, str) or not pattern:
        raise ValueError("pattern must be a non-empty string")
    pi = [0] * len(pattern)
    j = 0
    for i in range(1, len(pattern)):
        while j > 0 and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    result = []
    j = 0
    for i, ch in enumerate(text):
        while j > 0 and ch != pattern[j]:
            j = pi[j - 1]
        if ch == pattern[j]:
            j += 1
        if j == len(pattern):
            result.append(i - len(pattern) + 1)
            j = pi[j - 1]
    return result
''',
    r'''import unittest
from railway.pattern import find_all


class TestPatternVisible(unittest.TestCase):
    def test_overlapping_matches(self):
        self.assertEqual(find_all("ababa", "aba"), [0, 2])
        self.assertEqual(find_all("aaaa", "aa"), [0, 1, 2])

    def test_no_match_and_exact(self):
        self.assertEqual(find_all("abc", "abcd"), [])
        self.assertEqual(find_all("abcabc", "abc"), [0, 3])
        self.assertEqual(find_all("", "a"), [])

    def test_validation(self):
        with self.assertRaises(ValueError):
            find_all("abc", "")
        with self.assertRaises(ValueError):
            find_all("abc", 1)
        with self.assertRaises(ValueError):
            find_all(None, "a")


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from railway.pattern import find_all


class TestPatternHidden(unittest.TestCase):
    def test_repeated_overlap_heavy(self):
        self.assertEqual(find_all("aaaaa", "aa"), [0, 1, 2, 3])
        self.assertEqual(find_all("abababab", "abab"), [0, 2, 4])

    def test_unicode_strings(self):
        self.assertEqual(find_all("🙂🙂a🙂🙂", "🙂🙂"), [0, 3])
        self.assertEqual(find_all("xαβγx", "αβ"), [1])

    def test_single_char_and_long_pattern(self):
        self.assertEqual(find_all("banana", "a"), [1, 3, 5])
        self.assertEqual(find_all("a" * 100, "a" * 51), list(range(50)))

    def test_property_against_bruteforce(self):
        text = "aabaaababa"
        for pattern in ["a", "aa", "aab", "aba", "ba", "aaba", "z"]:
            expected = [i for i in range(len(text) - len(pattern) + 1)
                        if text[i:i + len(pattern)] == pattern]
            self.assertEqual(find_all(text, pattern), expected)

    def test_input_not_mutated(self):
        text = "ababa"
        pattern = "aba"
        find_all(text, pattern)
        self.assertEqual(text, "ababa")
        self.assertEqual(pattern, "aba")


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-06', 'solar',
    'Solar generation best window with minimum length',
    'solar', 'generation',
    r'''
A solar operations team analyzes daily generation deltas and needs the best
contiguous window of at least a minimum number of days. Implement
`best_generation_window(readings, min_length)` in `solar/generation.py`.

Contract:
- `readings` is an iterable of numeric values (typically ints); convert/iterate
  without mutating the caller's list.
- `min_length` must be an `int` (not bool) with `min_length >= 1`; otherwise
  raise `ValueError`.
- Consider every contiguous non-empty subarray `[start, end)` with
  `end - start >= min_length`, and maximize its sum.
- Tie-break exactly: (1) maximize sum, (2) smallest `start`, (3) smallest
  `end` (shortest window for the same start).
- Return `(best_sum, start, end)` with `end` exclusive.
- If no valid window exists (`len(readings) < min_length`, including empty
  input), return `(None, None, None)`.

The current implementation is plain Kadane ignoring `min_length` and lacks
validation.
''',
    r'''def best_generation_window(readings, min_length):
    vals = list(readings)
    if not vals:
        return 0, 0, 0
    best = cur = vals[0]
    cur_start = best_start = 0
    best_end = 1
    for i in range(1, len(vals)):
        if cur + vals[i] < vals[i]:
            cur = vals[i]
            cur_start = i
        else:
            cur += vals[i]
        if cur > best:
            best = cur
            best_start = cur_start
            best_end = i + 1
    return best, best_start, best_end
''',
    r'''def best_generation_window(readings, min_length):
    if not isinstance(min_length, int) or isinstance(min_length, bool) or min_length <= 0:
        raise ValueError("min_length must be a positive integer")
    vals = list(readings)
    n = len(vals)
    if n < min_length:
        return None, None, None
    prefix = [0]
    for value in vals:
        prefix.append(prefix[-1] + value)
    best_sum = None
    best_start = None
    best_end = None
    for start in range(n):
        if start + min_length > n:
            break
        for end in range(start + min_length, n + 1):
            total = prefix[end] - prefix[start]
            if (best_sum is None or total > best_sum or
                    (total == best_sum and
                     (start < best_start or
                      (start == best_start and end < best_end)))):
                best_sum = total
                best_start = start
                best_end = end
    return best_sum, best_start, best_end
''',
    r'''import unittest
from solar.generation import best_generation_window


class TestGenerationVisible(unittest.TestCase):
    def test_min_length_is_enforced(self):
        self.assertEqual(
            best_generation_window([5, -100, 5], 2),
            (-90, 0, 3),
        )

    def test_all_negative_values(self):
        self.assertEqual(
            best_generation_window([-3, -1, -2], 2),
            (-3, 1, 3),
        )

    def test_tie_breaking_and_validation(self):
        self.assertEqual(
            best_generation_window([1, 2, -10, 1, 2], 2),
            (3, 0, 2),
        )
        self.assertEqual(best_generation_window([], 1), (None, None, None))
        self.assertEqual(best_generation_window([1, 2], 3), (None, None, None))
        for bad in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                best_generation_window([1, 2, 3], bad)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from solar.generation import best_generation_window


class TestGenerationHidden(unittest.TestCase):
    def test_min_length_equals_series_length(self):
        self.assertEqual(best_generation_window([4, -1, 2], 3), (5, 0, 3))
        self.assertEqual(best_generation_window([-5], 1), (-5, 0, 1))

    def test_tie_shortest_end_same_start(self):
        self.assertEqual(
            best_generation_window([1, 2, -3, 1, 2], 2),
            (3, 0, 2),
        )

    def test_tie_smallest_start(self):
        self.assertEqual(
            best_generation_window([5, 5, -100, 5, 5], 2),
            (10, 0, 2),
        )

    def test_property_against_bruteforce(self):
        series = [3, -5, 2, 2, -1, 4, -9, 1, 1]
        for min_len in range(1, len(series) + 2):
            best = None
            for s in range(len(series)):
                for e in range(s + min_len, len(series) + 1):
                    total = sum(series[s:e])
                    if (best is None or total > best[0] or
                            (total == best[0] and
                             (s < best[1] or (s == best[1] and e < best[2])))):
                        best = (total, s, e)
            expected = best if best is not None else (None, None, None)
            self.assertEqual(best_generation_window(series, min_len), expected)

    def test_invalid_types(self):
        with self.assertRaises(ValueError):
            best_generation_window([1], "1")
        with self.assertRaises(ValueError):
            best_generation_window([1], False)

    def test_input_not_mutated(self):
        data = [1, -2, 3]
        snapshot = list(data)
        best_generation_window(data, 2)
        self.assertEqual(data, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-07', 'warehouse',
    'Warehouse SKU trie completion',
    'warehouse', 'trie',
    r'''
A warehouse catalog supports SKU prefix lookup. Implement a `SkuTrie` class in
`warehouse/trie.py` with these methods:

- `__init__()` creates an empty trie.
- `insert(word)`: `word` must be a non-empty string, else raise `ValueError`.
  Inserting a duplicate word is idempotent (no duplicates in results).
- `contains(word)`: `word` must be a string, else raise `ValueError`; returns
  `True` iff the exact word was inserted and not removed. The empty string is
  not an inserted word and returns `False`.
- `starts_with(prefix)`: `prefix` must be a string, else raise `ValueError`;
  returns `True` iff at least one currently stored word starts with `prefix`.
  An empty prefix returns `True` iff the trie has at least one word.
- `complete(prefix, limit=None)`: `prefix` must be a string else `ValueError`.
  Returns all stored words starting with `prefix` in ascending lexicographic
  order. If `limit` is not `None`, it must be an int (not bool) `>= 1`, else
  raise `ValueError`, and at most `limit` words are returned.
- `remove(word)`: `word` must be a non-empty string else `ValueError`. Removes
  the word if present (pruning dead branches) and returns `True`; returns
  `False` if it was not present.

The current implementation stores a flat list, returns insertion order instead
of sorted order, and does not validate arguments.
''',
    r'''class SkuTrie:
    def __init__(self):
        self._words = []

    def insert(self, word):
        if word not in self._words:
            self._words.append(word)

    def contains(self, word):
        return word in self._words

    def starts_with(self, prefix):
        return any(word.startswith(prefix) for word in self._words)

    def complete(self, prefix, limit=None):
        result = [word for word in self._words if word.startswith(prefix)]
        if limit is not None:
            result = result[:limit]
        return result

    def remove(self, word):
        if word in self._words:
            self._words.remove(word)
            return True
        return False
''',
    r'''_END = object()


class SkuTrie:
    def __init__(self):
        self._root = {}

    def insert(self, word):
        if not isinstance(word, str) or not word:
            raise ValueError("word must be a non-empty string")
        node = self._root
        for ch in word:
            node = node.setdefault(ch, {})
        node[_END] = True

    def contains(self, word):
        if not isinstance(word, str):
            raise ValueError("word must be a string")
        node = self._root
        for ch in word:
            if ch not in node:
                return False
            node = node[ch]
        return _END in node

    def starts_with(self, prefix):
        if not isinstance(prefix, str):
            raise ValueError("prefix must be a string")
        if not prefix:
            return bool(self._root)
        node = self._root
        for ch in prefix:
            if ch not in node:
                return False
            node = node[ch]
        return True

    def complete(self, prefix, limit=None):
        if not isinstance(prefix, str):
            raise ValueError("prefix must be a string")
        if limit is not None:
            if (not isinstance(limit, int) or isinstance(limit, bool) or
                    limit < 1):
                raise ValueError("limit must be a positive integer or None")
        node = self._root
        for ch in prefix:
            if ch not in node:
                return []
            node = node[ch]
        result = []

        def dfs(current, acc):
            if limit is not None and len(result) >= limit:
                return
            if _END in current:
                result.append(acc)
                if limit is not None and len(result) >= limit:
                    return
            for ch in sorted(k for k in current if k is not _END):
                dfs(current[ch], acc + ch)
                if limit is not None and len(result) >= limit:
                    return

        dfs(node, prefix)
        return result

    def remove(self, word):
        if not isinstance(word, str) or not word:
            raise ValueError("word must be a non-empty string")

        def prune(node, idx):
            if idx == len(word):
                if _END not in node:
                    return False, False
                del node[_END]
                return True, len(node) == 0
            ch = word[idx]
            if ch not in node:
                return False, False
            removed, child_empty = prune(node[ch], idx + 1)
            if child_empty:
                del node[ch]
            return removed, removed and len(node) == 0

        removed, _ = prune(self._root, 0)
        return removed
''',
    r'''import unittest
from warehouse.trie import SkuTrie


class TestTrieVisible(unittest.TestCase):
    def test_complete_is_sorted(self):
        trie = SkuTrie()
        for word in ["cart", "car", "cat", "dog"]:
            trie.insert(word)
        self.assertEqual(trie.complete("ca"), ["car", "cart", "cat"])
        self.assertEqual(trie.complete("ca", 2), ["car", "cart"])

    def test_contains_starts_with_and_remove(self):
        trie = SkuTrie()
        trie.insert("car")
        self.assertTrue(trie.contains("car"))
        self.assertFalse(trie.contains("ca"))
        self.assertTrue(trie.starts_with("ca"))
        self.assertTrue(trie.starts_with(""))
        self.assertEqual(trie.complete(""), ["car"])
        self.assertTrue(trie.remove("car"))
        self.assertFalse(trie.remove("car"))
        self.assertFalse(trie.starts_with(""))

    def test_validation(self):
        trie = SkuTrie()
        with self.assertRaises(ValueError):
            trie.insert("")
        with self.assertRaises(ValueError):
            trie.complete("a", 0)
        with self.assertRaises(ValueError):
            trie.complete("a", True)
        with self.assertRaises(ValueError):
            trie.complete(5)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from warehouse.trie import SkuTrie


class TestTrieHidden(unittest.TestCase):
    def test_prefix_word_and_descendants(self):
        trie = SkuTrie()
        for word in ["ab", "abc", "abd", "a", "b"]:
            trie.insert(word)
        self.assertEqual(trie.complete("ab"), ["ab", "abc", "abd"])
        self.assertEqual(trie.complete(""), ["a", "ab", "abc", "abd", "b"])
        self.assertEqual(trie.complete("ab", 2), ["ab", "abc"])
        self.assertEqual(trie.complete("zzz"), [])

    def test_remove_prunes_and_preserves_shared_prefix(self):
        trie = SkuTrie()
        trie.insert("car")
        trie.insert("cart")
        self.assertTrue(trie.remove("car"))
        self.assertFalse(trie.contains("car"))
        self.assertTrue(trie.contains("cart"))
        self.assertEqual(trie.complete("car"), ["cart"])
        self.assertTrue(trie.starts_with("ca"))
        self.assertFalse(trie.remove("car"))
        self.assertTrue(trie.remove("cart"))
        self.assertFalse(trie.starts_with("ca"))
        self.assertEqual(trie.complete(""), [])
        self.assertFalse(trie.starts_with(""))

    def test_duplicate_insert_idempotent(self):
        trie = SkuTrie()
        trie.insert("sku")
        trie.insert("sku")
        self.assertEqual(trie.complete("s"), ["sku"])
        self.assertTrue(trie.remove("sku"))
        self.assertFalse(trie.remove("sku"))

    def test_unicode_lexicographic(self):
        words = ["z", "é", "e", "α", "a"]
        trie = SkuTrie()
        for w in words:
            trie.insert(w)
        self.assertEqual(trie.complete(""), sorted(words))

    def test_invalid_arguments(self):
        trie = SkuTrie()
        trie.insert("x")
        with self.assertRaises(ValueError):
            trie.insert(3)
        with self.assertRaises(ValueError):
            trie.insert("")
        with self.assertRaises(ValueError):
            trie.contains(None)
        with self.assertRaises(ValueError):
            trie.starts_with(1)
        with self.assertRaises(ValueError):
            trie.complete("x", -1)
        with self.assertRaises(ValueError):
            trie.complete("x", 1.5)
        with self.assertRaises(ValueError):
            trie.remove("")
        with self.assertRaises(ValueError):
            trie.remove(7)

    def test_empty_trie(self):
        trie = SkuTrie()
        self.assertEqual(trie.complete(""), [])
        self.assertFalse(trie.contains(""))
        self.assertFalse(trie.starts_with(""))
        self.assertFalse(trie.remove("x"))


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'algorithm-08', 'campus',
    'Campus catalog edit distance and closest codes',
    'campus', 'codes',
    r'''
A campus course-catalog service needs Levenshtein edit distance and fuzzy code
lookup. Implement `edit_distance(a, b)` and
`closest_codes(query, codes, max_distance=None)` in `campus/codes.py`.

Contract for `edit_distance(a, b)`:
- `a` and `b` must be strings; otherwise raise `ValueError`.
- Return the standard Levenshtein distance using unit-cost insertion, deletion,
  and substitution. Transposition is NOT a single edit (e.g. `"ab"` vs `"ba"`
  has distance 2). Unicode characters count as single characters.

Contract for `closest_codes(query, codes, max_distance=None)`:
- `query` must be a string, else raise `ValueError`.
- `codes` is an iterable of strings; a non-string code raises `ValueError`.
  Duplicate codes are collapsed to a single result entry.
- `max_distance` must be `None` or an int (not bool) `>= 0`; negative or other
  types raise `ValueError`.
- Compute Levenshtein distance from `query` to each unique code. Keep codes
  whose distance is `<= max_distance` when a limit is given (inclusive); when
  `None`, keep all unique codes.
- Return a list of `(code, distance)` tuples sorted by `(distance, code)`
  ascending.

The current `edit_distance` omits substitution and `closest_codes` returns
unsorted, non-deduplicated results without validation.
''',
    r'''def edit_distance(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        for j in range(n + 1):
            if i == 0:
                dp[i][j] = j
            elif j == 0:
                dp[i][j] = i
            elif a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1])
    return dp[m][n]


def closest_codes(query, codes, max_distance=None):
    result = []
    for code in codes:
        distance = edit_distance(query, code)
        if max_distance is None or distance <= max_distance:
            result.append((code, distance))
    return result
''',
    r'''def edit_distance(a, b):
    if not isinstance(a, str) or not isinstance(b, str):
        raise ValueError("edit_distance inputs must be strings")
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def closest_codes(query, codes, max_distance=None):
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    if max_distance is not None:
        if (not isinstance(max_distance, int) or isinstance(max_distance, bool) or
                max_distance < 0):
            raise ValueError("max_distance must be a non-negative integer or None")
    unique = set()
    for code in codes:
        if not isinstance(code, str):
            raise ValueError("codes must be strings")
        unique.add(code)
    result = []
    for code in unique:
        distance = edit_distance(query, code)
        if max_distance is None or distance <= max_distance:
            result.append((code, distance))
    result.sort(key=lambda item: (item[1], item[0]))
    return result
''',
    r'''import unittest
from campus.codes import closest_codes, edit_distance


class TestCodesVisible(unittest.TestCase):
    def test_levenshtein_substitution(self):
        self.assertEqual(edit_distance("abc", "axc"), 1)
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance("", "abc"), 3)

    def test_closest_codes_filter_and_sort(self):
        codes = ["cut", "cat", "cart", "dog"]
        self.assertEqual(
            closest_codes("cat", codes, 1),
            [("cat", 0), ("cart", 1), ("cut", 1)],
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            closest_codes("cat", ["cat"], -1)
        with self.assertRaises(ValueError):
            closest_codes("cat", ["cat"], True)
        with self.assertRaises(ValueError):
            closest_codes("cat", [1])
        with self.assertRaises(ValueError):
            edit_distance("a", 1)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from campus.codes import closest_codes, edit_distance


class TestCodesHidden(unittest.TestCase):
    def test_transposition_is_two_edits(self):
        self.assertEqual(edit_distance("ab", "ba"), 2)
        self.assertEqual(edit_distance("form", "from"), 2)

    def test_empty_and_unicode(self):
        self.assertEqual(edit_distance("", ""), 0)
        self.assertEqual(edit_distance("αβγ", "αγ"), 1)
        self.assertEqual(edit_distance("🙂a", "🙂b"), 1)

    def test_symmetry_property(self):
        pairs = [("kitten", "sitting"), ("", "x"), ("abc", "yabd"),
                 ("same", "same"), ("é", "e")]
        for a, b in pairs:
            self.assertEqual(edit_distance(a, b), edit_distance(b, a))

    def test_closest_codes_dedupes_and_no_limit(self):
        codes = ["b", "a", "aa", "a"]
        self.assertEqual(
            closest_codes("a", codes),
            [("a", 0), ("aa", 1), ("b", 1)],
        )
        self.assertEqual(
            closest_codes("a", codes, 0),
            [("a", 0)],
        )

    def test_closest_codes_validation_and_empty(self):
        self.assertEqual(closest_codes("x", []), [])
        with self.assertRaises(ValueError):
            closest_codes(1, ["a"])
        with self.assertRaises(ValueError):
            closest_codes("a", ["a"], 1.5)
        with self.assertRaises(ValueError):
            edit_distance(None, "a")

    def test_codes_input_not_mutated(self):
        codes = ["b", "a"]
        snapshot = list(codes)
        closest_codes("a", codes)
        self.assertEqual(codes, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'C', 'dedupe-events', 'insurance',
    'Insurance claim event window deduplication',
    'insurance', 'claim_dedupe',
    r'''
An insurance claims stream receives duplicate near-simultaneous claim events
from several sources. Implement `dedupe_claims(events, window)` in
`insurance/claim_dedupe.py`.

Contract:
- `events` is an iterable of dicts with required keys:
  - `claim_id`: non-empty `str`
  - `timestamp`: int (not bool)
  - `priority`: int (not bool)
  - `source`: non-empty `str`
  Missing keys or invalid types/values raise `ValueError`. Extra keys are
  preserved on returned event copies.
- `window` must be an int (not bool) `>= 0`, else raise `ValueError`.
- Group events by `claim_id`. Within each group, sort by
  `(timestamp, original_input_index)` ascending. Form clusters of consecutive
  events: start a new cluster when the current event's timestamp minus the
  previous event's timestamp in the current cluster is strictly greater than
  `window`; otherwise append to the current cluster. Thus gaps `<= window`
  chain events into one cluster even if the cluster's total span exceeds
  `window`.
- Choose one winner per cluster:
  1. highest `priority`
  2. earliest `timestamp`
  3. lexicographically smallest `source`
  4. earliest original input order
- Return a list of shallow copies of the winning event dicts sorted by
  `(claim_id, timestamp, source)` ascending. Empty input returns `[]`.
- Do not mutate the input events or input list.

The current implementation only collapses identical `(claim_id, timestamp)`
pairs, keeps the first seen, ignores `window`, and lacks validation.
''',
    r'''def dedupe_claims(events, window):
    seen = set()
    out = []
    for event in events:
        key = (event["claim_id"], event["timestamp"])
        if key not in seen:
            seen.add(key)
            out.append(event)
    out.sort(key=lambda e: e["claim_id"])
    return out
''',
    r'''def dedupe_claims(events, window):
    if not isinstance(window, int) or isinstance(window, bool) or window < 0:
        raise ValueError("window must be a non-negative integer")
    parsed = []
    for idx, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("event must be a dict")
        for key in ("claim_id", "timestamp", "priority", "source"):
            if key not in event:
                raise ValueError("missing event key: " + key)
        cid = event["claim_id"]
        ts = event["timestamp"]
        prio = event["priority"]
        source = event["source"]
        if not isinstance(cid, str) or not cid:
            raise ValueError("claim_id must be a non-empty string")
        if not isinstance(ts, int) or isinstance(ts, bool):
            raise ValueError("timestamp must be an integer")
        if not isinstance(prio, int) or isinstance(prio, bool):
            raise ValueError("priority must be an integer")
        if not isinstance(source, str) or not source:
            raise ValueError("source must be a non-empty string")
        parsed.append((idx, event))

    groups = {}
    for idx, event in parsed:
        groups.setdefault(event["claim_id"], []).append((idx, event))

    winners = []
    for cid, items in groups.items():
        items.sort(key=lambda pair: (pair[1]["timestamp"], pair[0]))
        clusters = []
        for idx, event in items:
            if (not clusters or
                    event["timestamp"] - clusters[-1][-1][1]["timestamp"] > window):
                clusters.append([(idx, event)])
            else:
                clusters[-1].append((idx, event))
        for cluster in clusters:
            winner = min(
                cluster,
                key=lambda pair: (
                    -pair[1]["priority"],
                    pair[1]["timestamp"],
                    pair[1]["source"],
                    pair[0],
                ),
            )
            winners.append(winner[1])

    winners.sort(key=lambda e: (e["claim_id"], e["timestamp"], e["source"]))
    return [dict(event) for event in winners]
''',
    r'''import unittest
from insurance.claim_dedupe import dedupe_claims


class TestClaimDedupeVisible(unittest.TestCase):
    def test_window_clusters(self):
        events = [
            {"claim_id": "C1", "timestamp": 0, "priority": 1,
             "source": "a", "v": "first"},
            {"claim_id": "C1", "timestamp": 5, "priority": 3,
             "source": "b", "v": "mid"},
            {"claim_id": "C1", "timestamp": 20, "priority": 2,
             "source": "c", "v": "last"},
        ]
        result = dedupe_claims(events, 10)
        self.assertEqual([e["v"] for e in result], ["mid", "last"])
        self.assertEqual([e["timestamp"] for e in result], [5, 20])

    def test_priority_tie_uses_source_lexicographic(self):
        events = [
            {"claim_id": "C2", "timestamp": 10, "priority": 5,
             "source": "z", "v": "z"},
            {"claim_id": "C2", "timestamp": 10, "priority": 5,
             "source": "a", "v": "a"},
        ]
        result = dedupe_claims(events, 0)
        self.assertEqual([e["v"] for e in result], ["a"])

    def test_validation_and_empty(self):
        self.assertEqual(dedupe_claims([], 5), [])
        with self.assertRaises(ValueError):
            dedupe_claims([], -1)
        with self.assertRaises(ValueError):
            dedupe_claims([{"claim_id": "C", "timestamp": 1, "priority": 1}], 1)
        with self.assertRaises(ValueError):
            dedupe_claims([{"claim_id": "C", "timestamp": True,
                            "priority": 1, "source": "a"}], 1)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from insurance.claim_dedupe import dedupe_claims


class TestClaimDedupeHidden(unittest.TestCase):
    def test_chained_cluster_gaps(self):
        events = [
            {"claim_id": "C", "timestamp": 0, "priority": 1,
             "source": "a", "v": 0},
            {"claim_id": "C", "timestamp": 9, "priority": 5,
             "source": "b", "v": 1},
            {"claim_id": "C", "timestamp": 18, "priority": 2,
             "source": "c", "v": 2},
        ]
        result = dedupe_claims(events, 10)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["v"], 1)

    def test_window_boundary_inclusive(self):
        joined = [
            {"claim_id": "J", "timestamp": 0, "priority": 1,
             "source": "a", "v": 0},
            {"claim_id": "J", "timestamp": 10, "priority": 2,
             "source": "b", "v": 1},
        ]
        self.assertEqual(len(dedupe_claims(joined, 10)), 1)
        split = [
            {"claim_id": "S", "timestamp": 0, "priority": 1,
             "source": "a", "v": 0},
            {"claim_id": "S", "timestamp": 11, "priority": 2,
             "source": "b", "v": 1},
        ]
        result = dedupe_claims(split, 10)
        self.assertEqual([e["v"] for e in result], [0, 1])

    def test_priority_beats_earlier_timestamp(self):
        events = [
            {"claim_id": "P", "timestamp": 1, "priority": 1,
             "source": "a", "v": 0},
            {"claim_id": "P", "timestamp": 2, "priority": 9,
             "source": "z", "v": 1},
        ]
        result = dedupe_claims(events, 5)
        self.assertEqual([e["v"] for e in result], [1])

    def test_output_sorted_across_claims(self):
        events = [
            {"claim_id": "b", "timestamp": 5, "priority": 1,
             "source": "a", "v": "b5"},
            {"claim_id": "a", "timestamp": 10, "priority": 1,
             "source": "a", "v": "a10"},
            {"claim_id": "a", "timestamp": 2, "priority": 1,
             "source": "a", "v": "a2"},
        ]
        result = dedupe_claims(events, 1)
        self.assertEqual([e["v"] for e in result], ["a2", "a10", "b5"])

    def test_tie_source_and_input_order(self):
        events = [
            {"claim_id": "T", "timestamp": 5, "priority": 3,
             "source": "same", "v": "first"},
            {"claim_id": "T", "timestamp": 5, "priority": 3,
             "source": "same", "v": "second"},
        ]
        result = dedupe_claims(events, 0)
        self.assertEqual([e["v"] for e in result], ["first"])

    def test_validation_details(self):
        base = {"claim_id": "C", "timestamp": 1, "priority": 1, "source": "a"}
        for bad in [
            {"claim_id": ""},
            {"timestamp": 1.5},
            {"priority": True},
            {"source": ""},
        ]:
            event = dict(base)
            event.update(bad)
            with self.assertRaises(ValueError):
                dedupe_claims([event], 1)
        with self.assertRaises(ValueError):
            dedupe_claims([], True)

    def test_input_not_mutated_and_copy(self):
        events = [
            {"claim_id": "C", "timestamp": 1, "priority": 1,
             "source": "a", "payload": [1]},
        ]
        snapshot = [dict(e) for e in events]
        result = dedupe_claims(events, 2)
        self.assertEqual(events, snapshot)
        result[0]["new_key"] = 1
        self.assertNotIn("new_key", events[0])


if __name__ == '__main__':
    unittest.main()
''',
)

# ============================== BANK D ==============================

add(
    'D', 'algorithm-02', 'retail',
    'Retail price next-greater and stock spans',
    'retail', 'pricing',
    r'''
A retail pricing team needs two monotonic-stack analytics over daily prices.
Implement `next_greater_index(prices)` and `stock_spans(prices)` in
`retail/pricing.py`.

Contract:
- `prices` is an iterable of ints; do not mutate it.
- `next_greater_index(prices)` returns a list `res` of the same length where
  `res[i]` is the smallest index `j > i` with `prices[j] > prices[i]`
  (strictly greater), or `-1` if no such j exists.
- `stock_spans(prices)` returns a list `spans` of the same length where
  `spans[i]` is the maximum count of consecutive days ending at index `i`
  (inclusive) such that every price from `i - spans[i] + 1` through `i` is
  `<= prices[i]`. Equivalently, it stops just after the nearest earlier price
  strictly greater than `prices[i]`; equal prices do NOT break the span.
- Empty input returns `[]` for both functions; single element returns `[-1]`
  and `[1]`.
- Both functions should run in O(n) time using monotonic stacks.

The current implementation uses O(n^2) scans with wrong strictness: equal
prices trigger a "next greater" match and break stock spans.
''',
    r'''def next_greater_index(prices):
    vals = list(prices)
    n = len(vals)
    result = [-1] * n
    for i in range(n):
        for j in range(i + 1, n):
            if vals[j] >= vals[i]:
                result[i] = j
                break
    return result


def stock_spans(prices):
    vals = list(prices)
    n = len(vals)
    spans = [1] * n
    for i in range(n):
        j = i - 1
        while j >= 0 and vals[j] < vals[i]:
            j -= 1
        spans[i] = i - j
    return spans
''',
    r'''def next_greater_index(prices):
    vals = list(prices)
    n = len(vals)
    result = [-1] * n
    stack = []
    for i, value in enumerate(vals):
        while stack and vals[stack[-1]] < value:
            result[stack.pop()] = i
        stack.append(i)
    return result


def stock_spans(prices):
    vals = list(prices)
    n = len(vals)
    spans = [1] * n
    stack = []
    for i, value in enumerate(vals):
        while stack and vals[stack[-1]] <= value:
            stack.pop()
        spans[i] = i - stack[-1] if stack else i + 1
        stack.append(i)
    return spans
''',
    r'''import unittest
from retail.pricing import next_greater_index, stock_spans


class TestPricingVisible(unittest.TestCase):
    def test_strict_next_greater(self):
        self.assertEqual(next_greater_index([2, 2, 3]), [2, 2, -1])
        self.assertEqual(next_greater_index([2, 1, 3, 2, 4]),
                         [2, 2, 4, 4, -1])

    def test_equal_prices_do_not_break_span(self):
        self.assertEqual(stock_spans([5, 5]), [1, 2])
        self.assertEqual(stock_spans([100, 80, 60, 70, 60, 75, 85]),
                         [1, 1, 1, 2, 1, 4, 6])

    def test_empty_single_and_no_greater(self):
        self.assertEqual(next_greater_index([]), [])
        self.assertEqual(stock_spans([]), [])
        self.assertEqual(next_greater_index([9]), [-1])
        self.assertEqual(stock_spans([9]), [1])
        self.assertEqual(next_greater_index([5, 4, 3]), [-1, -1, -1])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from retail.pricing import next_greater_index, stock_spans


class TestPricingHidden(unittest.TestCase):
    def test_increasing_and_decreasing_series(self):
        self.assertEqual(next_greater_index([1, 2, 3, 4]), [1, 2, 3, -1])
        self.assertEqual(stock_spans([1, 2, 3, 4]), [1, 2, 3, 4])
        self.assertEqual(stock_spans([4, 3, 2, 1]), [1, 1, 1, 1])

    def test_duplicates_with_negative_values(self):
        prices = [-2, -2, -1, -1, -3, -1]
        self.assertEqual(next_greater_index(prices), [2, 2, -1, -1, 5, -1])
        self.assertEqual(stock_spans(prices), [1, 2, 3, 4, 1, 6])

    def test_no_greater_all_equal(self):
        prices = [7, 7, 7, 7]
        self.assertEqual(next_greater_index(prices), [-1, -1, -1, -1])
        self.assertEqual(stock_spans(prices), [1, 2, 3, 4])

    def test_property_against_bruteforce(self):
        prices = [4, 2, 4, 1, 3, 3, 9, 0, 2]
        n = len(prices)
        expected_next = []
        for i in range(n):
            nxt = -1
            for j in range(i + 1, n):
                if prices[j] > prices[i]:
                    nxt = j
                    break
            expected_next.append(nxt)
        expected_spans = []
        for i in range(n):
            span = 1
            j = i - 1
            while j >= 0 and prices[j] <= prices[i]:
                span += 1
                j -= 1
            expected_spans.append(span)
        self.assertEqual(next_greater_index(prices), expected_next)
        self.assertEqual(stock_spans(prices), expected_spans)

    def test_input_not_mutated(self):
        prices = [3, 1, 2]
        snapshot = list(prices)
        next_greater_index(prices)
        stock_spans(prices)
        self.assertEqual(prices, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-03', 'pharmacy',
    'Pharmacy first-expiry-first-out dispensing',
    'pharmacy', 'dispense',
    r'''
A pharmacy dispensary must allocate stock batches using First-Expiry-First-Out
(FEFO). Implement `dispense(batches, required, today)` in
`pharmacy/dispense.py`.

Contract:
- `batches` is an iterable of `(batch_id, expires_day, quantity)` tuples:
  - `batch_id` must be a unique non-empty string
  - `expires_day` must be an int (not bool)
  - `quantity` must be a positive int (not bool)
  Invalid entries or duplicate ids raise `ValueError`.
- `required` must be an int (not bool) `>= 0`, else raise `ValueError`.
- `today` must be an int (not bool), else raise `ValueError`.
- A batch is usable iff `expires_day >= today` (expiring today is still
  usable; `expires_day < today` is expired and skipped).
- Allocate in ascending `(expires_day, batch_id)` order, taking
  `min(quantity, remaining_need)` from each usable batch until `required` is
  met. Return `(allocations, shortfall)`:
  - `allocations` is a list of `(batch_id, taken_quantity)` in allocation
    order (only entries with taken > 0).
  - `shortfall` is `required` minus total taken (0 when fully fulfilled).
- `required == 0` returns `([], 0)`.
- Do not mutate `batches`.

The current implementation sorts by batch id, ignores expiry dates, and lacks
validation.
''',
    r'''def dispense(batches, required, today):
    allocations = []
    remaining = required
    for batch_id, expires_day, quantity in sorted(batches, key=lambda b: b[0]):
        if remaining <= 0:
            break
        take = min(quantity, remaining)
        allocations.append((batch_id, take))
        remaining -= take
    return allocations, remaining
''',
    r'''def dispense(batches, required, today):
    if not isinstance(required, int) or isinstance(required, bool) or required < 0:
        raise ValueError("required must be a non-negative integer")
    if not isinstance(today, int) or isinstance(today, bool):
        raise ValueError("today must be an integer")
    parsed = []
    seen = set()
    for batch in batches:
        if not isinstance(batch, (tuple, list)) or len(batch) != 3:
            raise ValueError("batch must be (batch_id, expires_day, quantity)")
        batch_id, expires_day, quantity = batch
        if not isinstance(batch_id, str) or not batch_id:
            raise ValueError("batch_id must be a non-empty string")
        if batch_id in seen:
            raise ValueError("duplicate batch id: " + batch_id)
        seen.add(batch_id)
        if not isinstance(expires_day, int) or isinstance(expires_day, bool):
            raise ValueError("expires_day must be an integer")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        parsed.append((batch_id, expires_day, quantity))
    usable = sorted((b for b in parsed if b[1] >= today),
                    key=lambda b: (b[1], b[0]))
    remaining = required
    allocations = []
    for batch_id, expires_day, quantity in usable:
        if remaining == 0:
            break
        take = min(quantity, remaining)
        if take > 0:
            allocations.append((batch_id, take))
            remaining -= take
    return allocations, remaining
''',
    r'''import unittest
from pharmacy.dispense import dispense


class TestDispenseVisible(unittest.TestCase):
    def test_fefo_order_beats_batch_id_order(self):
        batches = [("A", 10, 5), ("B", 5, 3), ("C", 1, 10)]
        self.assertEqual(
            dispense(batches, 4, 5),
            ([("B", 3), ("A", 1)], 0),
        )

    def test_expiry_boundary(self):
        batches = [("A", 4, 5), ("B", 5, 2)]
        self.assertEqual(dispense(batches, 3, 5), ([("B", 2)], 1))

    def test_validation(self):
        with self.assertRaises(ValueError):
            dispense([("A", 10, 5)], -1, 0)
        with self.assertRaises(ValueError):
            dispense([("A", 10, 5), ("A", 12, 1)], 1, 0)
        with self.assertRaises(ValueError):
            dispense([("A", 10, 0)], 1, 0)
        with self.assertRaises(ValueError):
            dispense([], 1, True)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from pharmacy.dispense import dispense


class TestDispenseHidden(unittest.TestCase):
    def test_expiry_tie_uses_batch_id(self):
        batches = [("b", 10, 2), ("a", 10, 3)]
        self.assertEqual(
            dispense(batches, 4, 0),
            ([("a", 3), ("b", 1)], 0),
        )

    def test_all_expired(self):
        batches = [("a", -1, 5), ("b", 3, 2)]
        self.assertEqual(dispense(batches, 6, 4), ([], 6))

    def test_required_zero(self):
        batches = [("a", 10, 5)]
        self.assertEqual(dispense(batches, 0, 0), ([], 0))

    def test_partial_and_exact_fulfillment(self):
        batches = [("c", 20, 4), ("a", 10, 2), ("b", 15, 3)]
        self.assertEqual(
            dispense(batches, 6, 10),
            ([("a", 2), ("b", 3), ("c", 1)], 0),
        )
        self.assertEqual(
            dispense(batches, 12, 10),
            ([("a", 2), ("b", 3), ("c", 4)], 3),
        )

    def test_validation_details(self):
        base = ("A", 10, 2)
        for bad in [("", 10, 2), ("A", 10, True), ("A", True, 2), (7, 10, 2)]:
            with self.assertRaises(ValueError):
                dispense([bad], 1, 0)
        with self.assertRaises(ValueError):
            dispense([base], True, 0)
        with self.assertRaises(ValueError):
            dispense([base, ("B", 1)], 1, 0)

    def test_input_not_mutated(self):
        batches = [("b", 10, 2), ("a", 5, 3)]
        snapshot = list(batches)
        dispense(batches, 2, 0)
        self.assertEqual(batches, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-04', 'archive',
    'Archive Huffman prefix coding',
    'archive', 'huffman',
    r'''
A digital archive builds prefix-free Huffman codes for symbol frequencies.
Implement `build_huffman_codes(frequencies)` in `archive/huffman.py`.

Contract:
- `frequencies` is a mapping from symbol (`str`) to positive int frequency
  (not bool). If the mapping is empty, return `{}`. A non-mapping or any
  non-string symbol or non-positive/non-int frequency raises `ValueError`.
- Build a binary Huffman tree deterministically:
  - Repeatedly choose the two active nodes with smallest
    `(total_weight, min_symbol)`, where `min_symbol` is the lexicographically
    smallest symbol leaf in that node's subtree. These two keys are unique
    because active subtrees contain disjoint symbols.
  - Make the smaller node the left child (bit `'0'`) and the larger the right
    child (bit `'1'`).
- Return a dict mapping each symbol to its binary code string of `'0'`/`'1'`.
- If there is only one symbol, return `{symbol: "0"}` (one-bit code).
- Do not mutate `frequencies`.
- Codes must be prefix-free for multiple symbols.

The current implementation breaks equal-weight ties by dict insertion order,
assigns arbitrary left/right ordering, returns an empty code for a single
symbol, and lacks validation.
''',
    r'''import heapq


def build_huffman_codes(frequencies):
    if not frequencies:
        return {}
    heap = []
    counter = 0
    for sym, freq in frequencies.items():
        heap.append((freq, counter, {"symbol": sym, "left": None, "right": None}))
        counter += 1
    if len(heap) == 1:
        return {heap[0][2]["symbol"]: ""}
    heapq.heapify(heap)
    while len(heap) > 1:
        w1, _, n1 = heapq.heappop(heap)
        w2, _, n2 = heapq.heappop(heap)
        parent = {"symbol": None, "left": n1, "right": n2}
        heapq.heappush(heap, (w1 + w2, counter, parent))
        counter += 1
    root = heap[0][2]
    codes = {}

    def walk(node, prefix):
        if node["symbol"] is not None:
            codes[node["symbol"]] = prefix
            return
        walk(node["left"], prefix + "0")
        walk(node["right"], prefix + "1")

    walk(root, "")
    return codes
''',
    r'''import heapq


def build_huffman_codes(frequencies):
    if not isinstance(frequencies, dict):
        raise ValueError("frequencies must be a mapping")
    if not frequencies:
        return {}
    items = []
    for sym, freq in frequencies.items():
        if not isinstance(sym, str):
            raise ValueError("symbols must be strings")
        if not isinstance(freq, int) or isinstance(freq, bool) or freq <= 0:
            raise ValueError("frequencies must be positive integers")
        items.append((sym, freq))
    if len(items) == 1:
        return {items[0][0]: "0"}
    counter = 0
    heap = []
    for sym, freq in items:
        node = {"symbol": sym, "left": None, "right": None}
        heapq.heappush(heap, (freq, sym, counter, node))
        counter += 1
    while len(heap) > 1:
        w1, m1, _, n1 = heapq.heappop(heap)
        w2, m2, _, n2 = heapq.heappop(heap)
        parent = {"symbol": None, "left": n1, "right": n2}
        min_sym = m1 if m1 < m2 else m2
        heapq.heappush(heap, (w1 + w2, min_sym, counter, parent))
        counter += 1
    root = heap[0][3]
    codes = {}

    def walk(node, prefix):
        if node["symbol"] is not None:
            codes[node["symbol"]] = prefix
            return
        walk(node["left"], prefix + "0")
        walk(node["right"], prefix + "1")

    walk(root, "")
    return codes
''',
    r'''import unittest
from archive.huffman import build_huffman_codes


class TestHuffmanVisible(unittest.TestCase):
    def test_deterministic_tie_break(self):
        freqs = {"b": 1, "a": 1, "c": 2}
        self.assertEqual(
            build_huffman_codes(freqs),
            {"a": "00", "b": "01", "c": "1"},
        )

    def test_single_and_empty(self):
        self.assertEqual(build_huffman_codes({"x": 5}), {"x": "0"})
        self.assertEqual(build_huffman_codes({}), {})

    def test_validation(self):
        with self.assertRaises(ValueError):
            build_huffman_codes({"a": 0})
        with self.assertRaises(ValueError):
            build_huffman_codes({"a": -2})
        with self.assertRaises(ValueError):
            build_huffman_codes({"a": True})
        with self.assertRaises(ValueError):
            build_huffman_codes({1: 5})


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from archive.huffman import build_huffman_codes


class TestHuffmanHidden(unittest.TestCase):
    def test_four_equal_weights(self):
        freqs = {"d": 1, "c": 1, "b": 1, "a": 1}
        self.assertEqual(
            build_huffman_codes(freqs),
            {"a": "00", "b": "01", "c": "10", "d": "11"},
        )

    def test_tie_between_leaf_and_internal_node(self):
        freqs = {"z": 2, "a": 2, "m": 2}
        self.assertEqual(
            build_huffman_codes(freqs),
            {"z": "0", "a": "10", "m": "11"},
        )

    def test_prefix_free_property(self):
        freqs = {"a": 3, "b": 1, "c": 2, "d": 4, "e": 1}
        codes = build_huffman_codes(freqs)
        self.assertEqual(set(codes), set(freqs))
        values = list(codes.values())
        for i, c1 in enumerate(values):
            for j, c2 in enumerate(values):
                if i != j:
                    self.assertFalse(c1.startswith(c2))
                    self.assertTrue(set(c1) <= {"0", "1"})
                    self.assertTrue(c1)
        weighted = sum(freqs[s] * len(codes[s]) for s in freqs)
        self.assertEqual(weighted, 24)

    def test_single_symbol_unicode_key(self):
        self.assertEqual(build_huffman_codes({"é": 1}), {"é": "0"})

    def test_invalid_frequencies(self):
        for bad in [[("a", 1)], "abc", {"a": 1.5}]:
            with self.assertRaises(ValueError):
                build_huffman_codes(bad)
        with self.assertRaises(ValueError):
            build_huffman_codes({"a": "3"})

    def test_input_not_mutated(self):
        freqs = {"b": 1, "a": 1, "c": 2}
        snapshot = dict(freqs)
        build_huffman_codes(freqs)
        self.assertEqual(freqs, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-05', 'shipping',
    'Shipping consistent hash ring',
    'shipping', 'ring',
    r'''
A shipping router distributes shipment keys across courier nodes with
consistent hashing. Implement class `HashRing` in `shipping/ring.py`.

Contract:
- `HashRing(nodes=(), replicas=3)`:
  - `nodes` is an iterable of non-empty strings; duplicate node names are
    ignored.
  - `replicas` must be an int (not bool) `>= 1`, else raise `ValueError`.
  - For each node `n` and each `i` in `range(replicas)`, create a virtual
    placement token `f"{n}#{i}"`. Its ring position is:
    `int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:8], 16)`.
  - Ring entries are sorted by `(position, node, i)`.
- `get_node(key)`:
  - `key` must be a non-empty string, else raise `ValueError`.
  - If there are no nodes, return `None`.
  - Compute the key position with the same formula
    `int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)`.
  - Return the node of the first ring entry whose position is `>= key_pos`,
    wrapping to the first entry if none exists. (If positions tie, the sorted
    `(position, node, i)` order determines the first entry.)
- `add_node(node)`: validate non-empty string; idempotent if already present;
  rebuild the ring.
- `remove_node(node)`: validate non-empty string; remove the node and rebuild
  the ring, returning `True` if it was present and `False` otherwise.
- `nodes()`: return a sorted list of current node names.
- Do not mutate the `nodes` iterable passed to the constructor.

The current implementation ignores virtual nodes, uses modulo hashing, and
lacks validation.
''',
    r'''import hashlib


class HashRing:
    def __init__(self, nodes=(), replicas=3):
        self.nodes_list = sorted(set(nodes))
        self.replicas = replicas

    def add_node(self, node):
        if node not in self.nodes_list:
            self.nodes_list.append(node)
            self.nodes_list.sort()

    def remove_node(self, node):
        if node in self.nodes_list:
            self.nodes_list.remove(node)
            return True
        return False

    def nodes(self):
        return list(self.nodes_list)

    def get_node(self, key):
        if not self.nodes_list:
            return None
        value = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)
        return self.nodes_list[value % len(self.nodes_list)]
''',
    r'''import bisect
import hashlib


class HashRing:
    def __init__(self, nodes=(), replicas=3):
        if (not isinstance(replicas, int) or isinstance(replicas, bool) or
                replicas < 1):
            raise ValueError("replicas must be a positive integer")
        self._replicas = replicas
        self._nodes = set()
        for node in nodes:
            self._validate_node(node)
            self._nodes.add(node)
        self._ring = []
        self._positions = []
        self._rebuild()

    @staticmethod
    def _validate_node(node):
        if not isinstance(node, str) or not node:
            raise ValueError("node must be a non-empty string")

    @staticmethod
    def _position(token):
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        return int(digest[:8], 16)

    def _rebuild(self):
        entries = []
        for node in self._nodes:
            for i in range(self._replicas):
                entries.append((self._position(f"{node}#{i}"), node, i))
        entries.sort()
        self._ring = entries
        self._positions = [entry[0] for entry in entries]

    def add_node(self, node):
        self._validate_node(node)
        if node not in self._nodes:
            self._nodes.add(node)
            self._rebuild()

    def remove_node(self, node):
        self._validate_node(node)
        if node in self._nodes:
            self._nodes.remove(node)
            self._rebuild()
            return True
        return False

    def nodes(self):
        return sorted(self._nodes)

    def get_node(self, key):
        if not isinstance(key, str) or not key:
            raise ValueError("key must be a non-empty string")
        if not self._ring:
            return None
        pos = self._position(key)
        idx = bisect.bisect_left(self._positions, pos)
        if idx == len(self._ring):
            idx = 0
        return self._ring[idx][1]
''',
    r'''import bisect
import hashlib
import unittest
from shipping.ring import HashRing


def expected_node(nodes, key, replicas):
    def pos(token):
        return int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:8], 16)
    entries = sorted(
        (pos(f"{n}#{i}"), n, i)
        for n in set(nodes)
        for i in range(replicas)
    )
    if not entries:
        return None
    positions = [e[0] for e in entries]
    idx = bisect.bisect_left(positions, pos(key))
    if idx == len(entries):
        idx = 0
    return entries[idx][1]


class TestRingVisible(unittest.TestCase):
    def test_exact_contract_mapping(self):
        nodes = ["alpha", "beta", "gamma"]
        ring = HashRing(nodes, replicas=5)
        self.assertEqual(ring.nodes(), ["alpha", "beta", "gamma"])
        for key in ["k1", "k2", "invoice-9", "shipment-42"]:
            self.assertEqual(ring.get_node(key),
                             expected_node(nodes, key, 5))

    def test_empty_ring_and_validation(self):
        ring = HashRing([], replicas=2)
        self.assertIsNone(ring.get_node("anything"))
        with self.assertRaises(ValueError):
            HashRing(["a"], replicas=0)
        with self.assertRaises(ValueError):
            HashRing(["a"], replicas=True)
        with self.assertRaises(ValueError):
            HashRing([""], replicas=2)
        with self.assertRaises(ValueError):
            ring.get_node("")
        with self.assertRaises(ValueError):
            ring.add_node("")

    def test_add_remove_and_duplicates(self):
        nodes = ["b", "a", "a"]
        ring = HashRing(nodes, replicas=3)
        self.assertEqual(nodes, ["b", "a", "a"])
        self.assertEqual(ring.nodes(), ["a", "b"])
        ring.add_node("c")
        self.assertEqual(ring.nodes(), ["a", "b", "c"])
        ring.add_node("c")
        self.assertEqual(ring.nodes(), ["a", "b", "c"])
        self.assertTrue(ring.remove_node("b"))
        self.assertFalse(ring.remove_node("b"))
        self.assertEqual(ring.nodes(), ["a", "c"])
        self.assertEqual(ring.get_node("k1"),
                         expected_node(["a", "c"], "k1", 3))


if __name__ == '__main__':
    unittest.main()
''',
    r'''import bisect
import hashlib
import unittest
from shipping.ring import HashRing


def expected_node(nodes, key, replicas):
    def pos(token):
        return int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:8], 16)
    entries = sorted(
        (pos(f"{n}#{i}"), n, i)
        for n in set(nodes)
        for i in range(replicas)
    )
    if not entries:
        return None
    positions = [e[0] for e in entries]
    idx = bisect.bisect_left(positions, pos(key))
    if idx == len(entries):
        idx = 0
    return entries[idx][1]


class TestRingHidden(unittest.TestCase):
    def test_exact_mapping_with_single_replica(self):
        nodes = ["x", "y", "z"]
        ring = HashRing(nodes, replicas=1)
        for key in ["a", "b", "c", "long-key-123"]:
            self.assertEqual(ring.get_node(key), expected_node(nodes, key, 1))

    def test_add_node_only_moves_keys_to_new_node(self):
        nodes = ["n1", "n2", "n3"]
        ring = HashRing(nodes, replicas=8)
        keys = [f"key-{i}" for i in range(80)]
        before = {k: ring.get_node(k) for k in keys}
        ring.add_node("n4")
        for key in keys:
            after = ring.get_node(key)
            self.assertIn(after, ["n1", "n2", "n3", "n4"])
            if after != before[key]:
                self.assertEqual(after, "n4")
            self.assertEqual(after, expected_node(nodes + ["n4"], key, 8))

    def test_remove_node_only_moves_keys_from_removed_node(self):
        nodes = ["n1", "n2", "n3"]
        ring = HashRing(nodes, replicas=6)
        keys = [f"pkg-{i}" for i in range(60)]
        before = {k: ring.get_node(k) for k in keys}
        self.assertTrue(ring.remove_node("n2"))
        for key in keys:
            after = ring.get_node(key)
            if before[key] != "n2":
                self.assertEqual(after, before[key])
            self.assertEqual(after, expected_node(["n1", "n3"], key, 6))

    def test_remove_last_node_returns_none(self):
        ring = HashRing(["only"], replicas=2)
        self.assertEqual(ring.get_node("k"), "only")
        self.assertTrue(ring.remove_node("only"))
        self.assertIsNone(ring.get_node("k"))
        self.assertEqual(ring.nodes(), [])

    def test_nodes_list_copy_not_aliased(self):
        ring = HashRing(["b", "a"])
        out = ring.nodes()
        out.append("z")
        self.assertEqual(ring.nodes(), ["a", "b"])

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            HashRing(["a"], replicas=-2)
        with self.assertRaises(ValueError):
            HashRing([1])
        ring = HashRing(["a"])
        with self.assertRaises(ValueError):
            ring.remove_node("")
        with self.assertRaises(ValueError):
            ring.get_node(5)
        with self.assertRaises(ValueError):
            ring.add_node(None)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-06', 'utility',
    'Utility meter range-sum tree',
    'utility', 'meter',
    r'''
A utility metering library needs point updates and half-open range sums over a
list of integer meter deltas. Implement class `MeterTree` in
`utility/meter.py`.

Contract:
- `MeterTree(values=())` initializes from an iterable of ints (not bool).
  Non-int values raise `ValueError`. Store a private copy so mutating the
  caller's list or tree does not alias.
- `total()` returns the sum of all current values (0 for empty tree).
- `get(index)` returns the current value at `index`; invalid index raises
  `IndexError`.
- `point_add(index, delta)` adds integer `delta` (not bool) to position
  `index`; invalid index raises `IndexError`, non-int delta raises
  `ValueError`. Returns `None`.
- `prefix_sum(end)` returns sum of values in `[0, end)`; `end` must satisfy
  `0 <= end <= n`, else raise `IndexError`.
- `range_sum(left, right)` returns sum over half-open `[left, right)`; require
  integers with `0 <= left <= right <= n`, else raise `IndexError`. An empty
  range returns 0.
- Implement with a Fenwick tree (or another O(log n) approach) so many point
  updates and range queries are fast.
- Negative initial values and negative deltas are allowed.

The current implementation computes `range_sum` inclusively (including the
right endpoint) and performs no bounds/type validation.
''',
    r'''class MeterTree:
    def __init__(self, values=()):
        self.values = list(values)

    def total(self):
        return sum(self.values)

    def get(self, index):
        return self.values[index]

    def point_add(self, index, delta):
        self.values[index] += delta

    def prefix_sum(self, end):
        return sum(self.values[:end])

    def range_sum(self, left, right):
        return sum(self.values[left:right + 1])
''',
    r'''class MeterTree:
    def __init__(self, values=()):
        vals = list(values)
        for value in vals:
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError("values must be integers")
        self._values = vals
        self._n = len(vals)
        self._bit = [0] * (self._n + 1)
        for i, value in enumerate(vals, 1):
            self._bit[i] += value
            j = i + (i & -i)
            if j <= self._n:
                self._bit[j] += self._bit[i]

    def _check_index(self, index):
        if (not isinstance(index, int) or isinstance(index, bool) or
                index < 0 or index >= self._n):
            raise IndexError("index out of range")

    def _check_bound(self, end):
        if (not isinstance(end, int) or isinstance(end, bool) or
                end < 0 or end > self._n):
            raise IndexError("prefix end out of range")

    def total(self):
        return self.prefix_sum(self._n)

    def get(self, index):
        self._check_index(index)
        return self._values[index]

    def point_add(self, index, delta):
        self._check_index(index)
        if not isinstance(delta, int) or isinstance(delta, bool):
            raise ValueError("delta must be an integer")
        self._values[index] += delta
        i = index + 1
        while i <= self._n:
            self._bit[i] += delta
            i += i & -i

    def prefix_sum(self, end):
        self._check_bound(end)
        result = 0
        i = end
        while i > 0:
            result += self._bit[i]
            i -= i & -i
        return result

    def range_sum(self, left, right):
        if (not isinstance(left, int) or isinstance(left, bool) or
                not isinstance(right, int) or isinstance(right, bool)):
            raise IndexError("range bounds must be integers")
        if left < 0 or right > self._n or left > right:
            raise IndexError("invalid range bounds")
        return self.prefix_sum(right) - self.prefix_sum(left)
''',
    r'''import unittest
from utility.meter import MeterTree


class TestMeterVisible(unittest.TestCase):
    def test_half_open_range_sum(self):
        tree = MeterTree([2, -1, 5, 3])
        self.assertEqual(tree.range_sum(1, 3), 4)
        self.assertEqual(tree.prefix_sum(3), 6)
        self.assertEqual(tree.total(), 9)
        self.assertEqual(tree.range_sum(2, 2), 0)

    def test_point_add_and_get(self):
        tree = MeterTree([2, -1, 5, 3])
        tree.point_add(2, -4)
        self.assertEqual(tree.get(2), 1)
        self.assertEqual(tree.total(), 5)
        self.assertEqual(tree.range_sum(0, 4), 5)
        self.assertEqual(tree.range_sum(1, 2), -1)

    def test_validation(self):
        tree = MeterTree([1, 2, 3])
        for call in [
            lambda: tree.get(3),
            lambda: tree.point_add(-1, 1),
            lambda: tree.range_sum(0, 4),
            lambda: tree.range_sum(3, 2),
            lambda: tree.prefix_sum(-1),
        ]:
            with self.assertRaises(IndexError):
                call()
        with self.assertRaises(ValueError):
            tree.point_add(0, True)
        with self.assertRaises(ValueError):
            MeterTree([1, "2"])
        with self.assertRaises(ValueError):
            MeterTree([True])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from utility.meter import MeterTree


class TestMeterHidden(unittest.TestCase):
    def test_empty_tree(self):
        tree = MeterTree()
        self.assertEqual(tree.total(), 0)
        self.assertEqual(tree.range_sum(0, 0), 0)
        self.assertEqual(tree.prefix_sum(0), 0)
        with self.assertRaises(IndexError):
            tree.get(0)
        with self.assertRaises(IndexError):
            tree.point_add(0, 1)
        with self.assertRaises(IndexError):
            tree.prefix_sum(1)

    def test_negative_updates_and_empty_ranges(self):
        tree = MeterTree([0])
        tree.point_add(0, -5)
        self.assertEqual(tree.get(0), -5)
        self.assertEqual(tree.total(), -5)
        self.assertEqual(tree.range_sum(0, 0), 0)
        self.assertEqual(tree.range_sum(1, 1), 0)
        self.assertEqual(tree.prefix_sum(0), 0)
        self.assertEqual(tree.prefix_sum(1), -5)

    def test_property_against_plain_list_after_updates(self):
        initial = [3, -2, 0, 5]
        tree = MeterTree(initial)
        ref = list(initial)
        for index, delta in [(0, 4), (3, -7), (1, 10), (2, 2), (3, 1)]:
            tree.point_add(index, delta)
            ref[index] += delta
            self.assertEqual(tree.total(), sum(ref))
            for left in range(len(ref) + 1):
                for right in range(left, len(ref) + 1):
                    self.assertEqual(tree.range_sum(left, right),
                                     sum(ref[left:right]))
                    self.assertEqual(tree.prefix_sum(right),
                                     sum(ref[:right]))
            for i, value in enumerate(ref):
                self.assertEqual(tree.get(i), value)

    def test_constructor_copies_input(self):
        data = [1, 2]
        tree = MeterTree(data)
        tree.point_add(0, 10)
        self.assertEqual(data, [1, 2])
        self.assertEqual(tree.get(0), 11)

    def test_invalid_types(self):
        with self.assertRaises(ValueError):
            MeterTree([1, 2.5])
        tree = MeterTree([1])
        with self.assertRaises(ValueError):
            tree.point_add(0, 1.5)
        with self.assertRaises(IndexError):
            tree.range_sum(-1, 0)
        with self.assertRaises(IndexError):
            tree.get(True)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-07', 'assembly',
    'Assembly bracket validation with error index',
    'assembly', 'balance',
    r'''
An assembly-line syntax checker validates bracket nesting and reports the
offending character index. Implement `check_brackets(text, pairs=None)` in
`assembly/balance.py`.

Contract:
- Default bracket pairs are `{"(": ")", "[": "]", "{": "}"}`.
- If `pairs` is provided, it must be a dict mapping single-character strings to
  single-character strings; otherwise raise `ValueError`. Validate that:
  - every key and value is a one-character `str`,
  - all closing characters are unique,
  - no character appears as both an opening and a closing character.
  A non-dict `pairs` raises `ValueError`. An empty mapping is allowed.
- `text` must be a string else raise `ValueError`.
- Scan `text` left to right; ignore characters that are neither opens nor
  closes in the mapping.
  - On an opening character, push `(char, index)`.
  - On a closing character, if the stack is empty or the top opening
    character's mapped closer is not this character, return `(False, index)`
    for the closing character.
  - Otherwise pop the stack.
- After scanning, if the stack is non-empty, return
  `(False, index_of_top_most_unmatched_open)` (the most recently opened
  remaining bracket).
- Return `(True, None)` if fully balanced.

The current implementation ignores bracket types, returns `None` instead of
the offending index, and lacks validation.
''',
    r'''DEFAULT_PAIRS = {"(": ")", "[": "]", "{": "}"}


def check_brackets(text, pairs=None):
    mapping = DEFAULT_PAIRS if pairs is None else pairs
    stack = []
    for ch in text:
        if ch in mapping:
            stack.append(ch)
        elif ch in mapping.values():
            if not stack:
                return False, None
            stack.pop()
    return len(stack) == 0, None
''',
    r'''DEFAULT_PAIRS = {"(": ")", "[": "]", "{": "}"}


def _resolve_pairs(pairs):
    if pairs is None:
        mapping = dict(DEFAULT_PAIRS)
    else:
        if not isinstance(pairs, dict):
            raise ValueError("pairs must be a dict")
        mapping = dict(pairs)
    opens = set()
    closes = set()
    for op, cl in mapping.items():
        if (not isinstance(op, str) or not isinstance(cl, str) or
                len(op) != 1 or len(cl) != 1):
            raise ValueError("bracket pairs must map single characters")
        opens.add(op)
        closes.add(cl)
    if len(closes) != len(mapping):
        raise ValueError("closing brackets must be unique")
    if opens & closes:
        raise ValueError("a character cannot be both opening and closing")
    return mapping


def check_brackets(text, pairs=None):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    mapping = _resolve_pairs(pairs)
    opens = set(mapping)
    closers = {close: op for op, close in mapping.items()}
    stack = []
    for index, ch in enumerate(text):
        if ch in opens:
            stack.append((ch, index))
        elif ch in closers:
            if not stack or stack[-1][0] != closers[ch]:
                return False, index
            stack.pop()
    if stack:
        return False, stack[-1][1]
    return True, None
''',
    r'''import unittest
from assembly.balance import check_brackets


class TestBalanceVisible(unittest.TestCase):
    def test_mismatched_type_reports_closer_index(self):
        self.assertEqual(check_brackets("(]"), (False, 1))
        self.assertEqual(check_brackets(")"), (False, 0))

    def test_unclosed_reports_top_open_index(self):
        self.assertEqual(check_brackets("(["), (False, 1))
        self.assertEqual(check_brackets("abc(def"), (False, 3))

    def test_valid_and_ignored_characters(self):
        self.assertEqual(check_brackets("a(b[c]{d})e"), (True, None))
        self.assertEqual(check_brackets(""), (True, None))
        self.assertEqual(check_brackets("no brackets"), (True, None))

    def test_validation(self):
        with self.assertRaises(ValueError):
            check_brackets("()", {")": "]", ">": "]"})
        with self.assertRaises(ValueError):
            check_brackets("()", {"(": "("})
        with self.assertRaises(ValueError):
            check_brackets("()", {"((": ")"})
        with self.assertRaises(ValueError):
            check_brackets(5, None)
        with self.assertRaises(ValueError):
            check_brackets("()", [("(", ")")])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from assembly.balance import check_brackets


class TestBalanceHidden(unittest.TestCase):
    def test_crossed_nesting_index(self):
        self.assertEqual(check_brackets("([)]"), (False, 2))
        self.assertEqual(check_brackets("{[()]}}"), (False, 6))

    def test_deep_unclosed_top_index(self):
        self.assertEqual(check_brackets("({["), (False, 2))
        self.assertEqual(check_brackets("x((y)z"), (False, 1))

    def test_custom_pairs_only(self):
        custom = {"<": ">", "[": "]"}
        self.assertEqual(check_brackets("<[x]>", custom), (True, None))
        self.assertEqual(check_brackets("(x)", custom), (True, None))
        self.assertEqual(check_brackets("<[x>", custom), (False, 3))

    def test_empty_mapping_ignores_all(self):
        self.assertEqual(check_brackets("([)]", {}), (True, None))

    def test_unicode_single_char_pairs(self):
        pairs = {"«": "»"}
        self.assertEqual(check_brackets("a«b»c", pairs), (True, None))
        self.assertEqual(check_brackets("«x", pairs), (False, 0))

    def test_pair_validation_details(self):
        for bad in [
            {"(": 1},
            {1: ")"},
            {"()": ")"},
            {"(": "))"},
            {"(": ")", "[": ")"},
            {"(": ")", ")": "("},
            "()",
        ]:
            with self.assertRaises(ValueError):
                check_brackets("()", bad)

    def test_complex_valid_nesting(self):
        text = "pre{[a(b)c][d]{e}}post"
        self.assertEqual(check_brackets(text), (True, None))


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'algorithm-08', 'academy',
    'Academy version comparison and sorting',
    'academy', 'versions',
    r'''
An academy software registry needs numeric version comparison. Implement
`compare_versions(a, b)` and `sort_versions(versions)` in
`academy/versions.py`.

Contract:
- Versions are strings of dot-separated non-negative decimal integer
  components, e.g. `"1.2.10"`. Each component must be ASCII digits only
  (`0`-`9`) and non-empty; leading zeros are allowed and interpreted
  numerically. At least one component is required. Trailing components omitted
  on one side are treated as 0, so `"1.2"` equals `"1.2.0"`.
- Invalid versions (non-string, empty, leading/trailing dot, empty segment,
  signs, spaces, non-ASCII/non-digit characters) raise `ValueError`.
- `compare_versions(a, b)` validates both and returns `-1` if `a < b`, `0` if
  equal, and `1` if `a > b`.
- `sort_versions(versions)` validates every version and returns a new list
  sorted ascending by numeric version. Sorting must be stable: equal versions
  keep their original relative order. Do not mutate the input iterable/list;
  empty input returns `[]`.

The current implementation compares component strings lexicographically (so
`"1.10"` sorts before `"1.2"`, and `"1.2"` does not equal `"1.2.0"`), and it
does not validate inputs.
''',
    r'''from functools import cmp_to_key


def compare_versions(a, b):
    pa = tuple(a.split("."))
    pb = tuple(b.split("."))
    if pa < pb:
        return -1
    if pa > pb:
        return 1
    return 0


def sort_versions(versions):
    return sorted(versions, key=cmp_to_key(compare_versions))
''',
    r'''from functools import cmp_to_key


def _parse(version):
    if not isinstance(version, str) or not version:
        raise ValueError("version must be a non-empty string")
    parts = version.split(".")
    numbers = []
    for part in parts:
        if not part or any(ch < "0" or ch > "9" for ch in part):
            raise ValueError("invalid version component")
        numbers.append(int(part))
    return numbers


def compare_versions(a, b):
    pa = _parse(a)
    pb = _parse(b)
    length = max(len(pa), len(pb))
    for i in range(length):
        va = pa[i] if i < len(pa) else 0
        vb = pb[i] if i < len(pb) else 0
        if va < vb:
            return -1
        if va > vb:
            return 1
    return 0


def sort_versions(versions):
    items = list(versions)
    for version in items:
        _parse(version)
    return sorted(items, key=cmp_to_key(compare_versions))
''',
    r'''import unittest
from academy.versions import compare_versions, sort_versions


class TestVersionsVisible(unittest.TestCase):
    def test_numeric_not_lexicographic(self):
        self.assertEqual(compare_versions("1.10", "1.2"), 1)
        self.assertEqual(compare_versions("2.0", "10.0"), -1)
        self.assertEqual(compare_versions("1.2.10", "1.2.9"), 1)

    def test_trailing_zero_equality_and_sort(self):
        self.assertEqual(compare_versions("1.2", "1.2.0"), 0)
        self.assertEqual(
            sort_versions(["1.10", "1.2", "1.2.0", "1.9"]),
            ["1.2", "1.2.0", "1.9", "1.10"],
        )

    def test_validation(self):
        for bad in ["", "1..2", "1.-2", ".1", "1.", "1.a", " 1.2", None]:
            with self.assertRaises(ValueError):
                compare_versions(bad, "1.0")
        with self.assertRaises(ValueError):
            sort_versions(["1.0", "bad"])
        self.assertEqual(sort_versions([]), [])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from academy.versions import compare_versions, sort_versions


class TestVersionsHidden(unittest.TestCase):
    def test_leading_zeros_normalized(self):
        self.assertEqual(compare_versions("01.002", "1.2"), 0)
        self.assertEqual(compare_versions("1.02.0", "1.2"), 0)
        self.assertEqual(compare_versions("000", "0.0"), 0)

    def test_large_components(self):
        a = "99999999999999999999.0"
        b = "99999999999999999998.9"
        self.assertEqual(compare_versions(a, b), 1)
        self.assertEqual(compare_versions(b, a), -1)

    def test_antisymmetry_and_transitivity(self):
        versions = ["1.2", "1.10", "1.2.0", "2", "0.9.9", "1.2.1"]
        for a in versions:
            self.assertEqual(compare_versions(a, a), 0)
            for b in versions:
                self.assertEqual(compare_versions(a, b),
                                 -compare_versions(b, a))
        for a in versions:
            for b in versions:
                for c in versions:
                    ab = compare_versions(a, b)
                    bc = compare_versions(b, c)
                    ac = compare_versions(a, c)
                    if ab <= 0 and bc <= 0:
                        self.assertLessEqual(ac, 0)

    def test_sorting_stability_and_no_mutation(self):
        versions = ["1.0", "1", "1.0.0", "0.9", "1.0.1"]
        snapshot = list(versions)
        result = sort_versions(versions)
        self.assertEqual(versions, snapshot)
        self.assertEqual(result,
                         ["0.9", "1.0", "1", "1.0.0", "1.0.1"])
        self.assertIsNot(result, versions)

    def test_invalid_versions(self):
        for bad in ["", ".", "1.", ".1", "1..2", "1.+2", "1.-2",
                    "1. 2", "1.2 ", "١.٢", 12]:
            with self.assertRaises(ValueError):
                compare_versions(bad, "1")
        with self.assertRaises(ValueError):
            sort_versions(["1", "1.2.x"])

    def test_single_component_versions(self):
        self.assertEqual(compare_versions("7", "7.0"), 0)
        self.assertEqual(sort_versions(["10", "2", "1"]), ["1", "2", "10"])


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'D', 'dedupe-events', 'treasury',
    'Treasury event content-fingerprint deduplication',
    'treasury', 'txn_dedupe',
    r'''
A treasury ingestion pipeline deduplicates transaction events by content
fingerprint rather than by id. Implement
`dedupe_transactions(events, source_rank)` in `treasury/txn_dedupe.py`.

Contract:
- `events` is an iterable of dicts with required keys:
  - `id`: non-empty `str`
  - `occurred_at`: int (not bool)
  - `kind`: non-empty `str`
  - `source`: non-empty `str`
  - `payload`: any JSON-serializable value
  Missing keys or invalid values raise `ValueError` (non-JSON payload such as a
  set also raises `ValueError`).
- `source_rank` must be a dict mapping `str` sources to int priorities (not
  bool), else raise `ValueError`. A source absent from the mapping has rank 0.
- Two events are duplicates iff they have the same `occurred_at`, same `kind`,
  and the same canonical payload JSON:
  `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
  Their `id` and `source` may differ; nested dict key order does not matter, but
  list order does.
- For each duplicate group keep one winner chosen by:
  1. highest `source_rank.get(source, 0)`
  2. lexicographically smallest `id`
  3. earliest input occurrence
- Return a list of shallow copies of winning event dicts sorted by
  `(occurred_at, id, kind)` ascending. Empty input returns `[]`.
- Do not mutate input events or the input list.

The current implementation deduplicates only by `id`, keeps the first seen,
preserves input order, and does not validate records.
''',
    r'''def dedupe_transactions(events, source_rank):
    seen = {}
    for event in events:
        event_id = event["id"]
        if event_id not in seen:
            seen[event_id] = event
    return list(seen.values())
''',
    r'''import json


def _canonical(payload):
    try:
        return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("payload must be JSON-serializable") from exc


def dedupe_transactions(events, source_rank):
    if not isinstance(source_rank, dict):
        raise ValueError("source_rank must be a dict")
    for source, rank in source_rank.items():
        if not isinstance(source, str) or not source:
            raise ValueError("source_rank keys must be non-empty strings")
        if not isinstance(rank, int) or isinstance(rank, bool):
            raise ValueError("source_rank values must be integers")
    parsed = []
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("event must be a dict")
        for key in ("id", "occurred_at", "kind", "source", "payload"):
            if key not in event:
                raise ValueError("missing event key: " + key)
        event_id = event["id"]
        occurred_at = event["occurred_at"]
        kind = event["kind"]
        source = event["source"]
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("id must be a non-empty string")
        if not isinstance(occurred_at, int) or isinstance(occurred_at, bool):
            raise ValueError("occurred_at must be an integer")
        if not isinstance(kind, str) or not kind:
            raise ValueError("kind must be a non-empty string")
        if not isinstance(source, str) or not source:
            raise ValueError("source must be a non-empty string")
        fingerprint = _canonical(event["payload"])
        parsed.append((index, event, fingerprint))
    groups = {}
    for index, event, fingerprint in parsed:
        key = (event["occurred_at"], event["kind"], fingerprint)
        groups.setdefault(key, []).append((index, event))
    winners = []
    for items in groups.values():
        winner = min(
            items,
            key=lambda pair: (
                -source_rank.get(pair[1]["source"], 0),
                pair[1]["id"],
                pair[0],
            ),
        )
        winners.append(winner[1])
    winners.sort(key=lambda e: (e["occurred_at"], e["id"], e["kind"]))
    return [dict(event) for event in winners]
''',
    r'''import unittest
from treasury.txn_dedupe import dedupe_transactions


class TestTxnDedupeVisible(unittest.TestCase):
    def test_content_duplicates_with_different_ids(self):
        events = [
            {"id": "t1", "occurred_at": 100, "kind": "wire",
             "source": "feed", "payload": {"amount": 50, "currency": "USD"}},
            {"id": "t2", "occurred_at": 100, "kind": "wire",
             "source": "ledger", "payload": {"currency": "USD", "amount": 50}},
        ]
        result = dedupe_transactions(events, {"ledger": 2, "feed": 1})
        self.assertEqual([e["id"] for e in result], ["t2"])

    def test_output_sorted_and_distinct_groups_kept(self):
        events = [
            {"id": "b", "occurred_at": 20, "kind": "fee",
             "source": "feed", "payload": {"x": 1}},
            {"id": "a", "occurred_at": 10, "kind": "fee",
             "source": "feed", "payload": {"x": 2}},
        ]
        result = dedupe_transactions(events, {})
        self.assertEqual([e["id"] for e in result], ["a", "b"])

    def test_validation_and_empty(self):
        self.assertEqual(dedupe_transactions([], {}), [])
        with self.assertRaises(ValueError):
            dedupe_transactions([{"id": "x"}], {})
        with self.assertRaises(ValueError):
            dedupe_transactions([
                {"id": "x", "occurred_at": 1, "kind": "k",
                 "source": "s", "payload": {1, 2}}
            ], {})
        with self.assertRaises(ValueError):
            dedupe_transactions([], {"s": True})


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from treasury.txn_dedupe import dedupe_transactions


class TestTxnDedupeHidden(unittest.TestCase):
    def test_priority_then_lex_id_then_input_order(self):
        base = {"occurred_at": 5, "kind": "wire", "payload": {"a": 1}}
        events = [
            dict(base, id="a", source="low", memo="first"),
            dict(base, id="z", source="high", memo="second"),
        ]
        result = dedupe_transactions(events, {"low": 1, "high": 5})
        self.assertEqual([(e["id"], e["memo"]) for e in result], [("z", "second")])

        tied = [
            dict(base, id="z", source="same", memo="z"),
            dict(base, id="a", source="same", memo="a"),
        ]
        result = dedupe_transactions(tied, {"same": 3})
        self.assertEqual([(e["id"], e["memo"]) for e in result], [("a", "a")])

        same_id = [
            dict(base, id="same", source="same", memo="first"),
            dict(base, id="same", source="same", memo="second"),
        ]
        result = dedupe_transactions(same_id, {"same": 3})
        self.assertEqual([e["memo"] for e in result], ["first"])

    def test_canonical_nested_payloads(self):
        events = [
            {"id": "a", "occurred_at": 1, "kind": "k", "source": "s",
             "payload": {"b": {"y": 1, "x": 2}, "a": [1, 2]}},
            {"id": "b", "occurred_at": 1, "kind": "k", "source": "t",
             "payload": {"a": [1, 2], "b": {"x": 2, "y": 1}}},
        ]
        result = dedupe_transactions(events, {})
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "a")

    def test_list_order_matters(self):
        events = [
            {"id": "a", "occurred_at": 1, "kind": "k", "source": "s",
             "payload": {"items": [1, 2]}},
            {"id": "b", "occurred_at": 1, "kind": "k", "source": "s",
             "payload": {"items": [2, 1]}},
        ]
        result = dedupe_transactions(events, {})
        self.assertEqual([e["id"] for e in result], ["a", "b"])

    def test_kind_and_time_separate_duplicates(self):
        events = [
            {"id": "a", "occurred_at": 1, "kind": "fee", "source": "s",
             "payload": {"v": 1}},
            {"id": "b", "occurred_at": 1, "kind": "tax", "source": "s",
             "payload": {"v": 1}},
            {"id": "c", "occurred_at": 2, "kind": "fee", "source": "s",
             "payload": {"v": 1}},
        ]
        result = dedupe_transactions(events, {})
        self.assertEqual([(e["id"], e["occurred_at"], e["kind"]) for e in result],
                         [("a", 1, "fee"), ("b", 1, "tax"), ("c", 2, "fee")])

    def test_output_sort_key(self):
        events = [
            {"id": "a", "occurred_at": 5, "kind": "z", "source": "s",
             "payload": {"p": 1}},
            {"id": "a", "occurred_at": 5, "kind": "a", "source": "s",
             "payload": {"p": 2}},
            {"id": "z", "occurred_at": 5, "kind": "a", "source": "s",
             "payload": {"p": 3}},
        ]
        result = dedupe_transactions(events, {})
        self.assertEqual([(e["id"], e["kind"]) for e in result],
                         [("a", "a"), ("a", "z"), ("z", "a")])

    def test_invalid_events_and_source_rank(self):
        valid = {"id": "a", "occurred_at": 1, "kind": "k",
                 "source": "s", "payload": 1}
        for mutation in [
            {"id": ""},
            {"occurred_at": True},
            {"kind": 5},
            {"source": ""},
        ]:
            event = dict(valid)
            event.update(mutation)
            with self.assertRaises(ValueError):
                dedupe_transactions([event], {})
        with self.assertRaises(ValueError):
            dedupe_transactions(["not a dict"], {})
        for bad_rank in [[], {"s": 1.5}, {"": 1}, {1: 2}]:
            with self.assertRaises(ValueError):
                dedupe_transactions([valid], bad_rank)

    def test_input_not_mutated_and_copy(self):
        events = [
            {"id": "a", "occurred_at": 1, "kind": "k",
             "source": "s", "payload": {"x": 1}},
        ]
        snapshot = [dict(e) for e in events]
        result = dedupe_transactions(events, {})
        self.assertEqual(events, snapshot)
        result[0]["extra"] = 1
        self.assertNotIn("extra", events[0])


if __name__ == '__main__':
    unittest.main()
''',
)

# ============================== BANK E ==============================

add(
    'E', 'algorithm-02', 'warehouse',
    'Warehouse robot grid BFS route',
    'warehouse', 'grid_route',
    r'''
A warehouse robot moves on a rectangular grid of open cells `'.'` and walls
`'#'`, one orthogonal step at a time. Implement
`shortest_route(grid, start, goal)` in `warehouse/grid_route.py`.

Contract:
- `grid` must be a non-empty list of non-empty strings of equal length using
  only `'.'` and `'#'`; otherwise raise `ValueError`.
- `start` and `goal` are `(row, col)` pairs of ints (not bool) inside the grid
  and not on a wall; invalid points raise `ValueError`.
- Movement is 4-directional (up/down/left/right) through non-wall cells; walls
  cannot be entered and movement cannot leave the grid.
- If `start == goal`, return `(0, [start])`.
- If no route exists, return `(None, [])`.
- Otherwise return `(steps, path)` where `steps` is the minimum number of moves
  and `path` is a list of coordinate tuples including start and goal.
- Among all shortest paths, choose the lexicographically smallest coordinate
  sequence (normal Python tuple/list comparison: smaller row then smaller col
  at the first differing position). A BFS that explores neighbors in sorted
  coordinate order `(up, left, right, down)` achieves this.
- Do not mutate `grid` or coordinate arguments.

The current implementation explores neighbors in the wrong order (breaking
lexicographic ties) and lacks validation.
''',
    r'''from collections import deque


def shortest_route(grid, start, goal):
    if start == goal:
        return 0, [start]
    rows = len(grid)
    cols = len(grid[0])
    queue = deque([start])
    parent = {start: None}
    while queue:
        r, c = queue.popleft()
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols and
                    grid[nr][nc] != '#' and (nr, nc) not in parent):
                parent[(nr, nc)] = (r, c)
                if (nr, nc) == goal:
                    path = [goal]
                    cur = goal
                    while cur != start:
                        cur = parent[cur]
                        path.append(cur)
                    path.reverse()
                    return len(path) - 1, path
                queue.append((nr, nc))
    return None, []
''',
    r'''from collections import deque


def shortest_route(grid, start, goal):
    if not isinstance(grid, list) or not grid:
        raise ValueError("grid must be a non-empty list of strings")
    width = None
    for row in grid:
        if not isinstance(row, str) or not row:
            raise ValueError("grid rows must be non-empty strings")
        if any(ch not in ".#" for ch in row):
            raise ValueError("grid may contain only '.' and '#'")
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise ValueError("grid must be rectangular")

    def validate(point, name):
        if not isinstance(point, (tuple, list)) or len(point) != 2:
            raise ValueError(name + " must be a (row, col) pair")
        r, c = point
        if (not isinstance(r, int) or isinstance(r, bool) or
                not isinstance(c, int) or isinstance(c, bool)):
            raise ValueError(name + " coordinates must be integers")
        if not (0 <= r < len(grid) and 0 <= c < width):
            raise ValueError(name + " is out of bounds")
        if grid[r][c] == "#":
            raise ValueError(name + " cannot be on a wall")
        return (r, c)

    start = validate(start, "start")
    goal = validate(goal, "goal")
    if start == goal:
        return 0, [start]
    queue = deque([start])
    parent = {start: None}
    while queue:
        r, c = queue.popleft()
        neighbors = sorted(((r - 1, c), (r, c - 1), (r, c + 1), (r + 1, c)))
        for nr, nc in neighbors:
            if not (0 <= nr < len(grid) and 0 <= nc < width):
                continue
            if grid[nr][nc] == "#" or (nr, nc) in parent:
                continue
            parent[(nr, nc)] = (r, c)
            if (nr, nc) == goal:
                path = [goal]
                cur = goal
                while cur != start:
                    cur = parent[cur]
                    path.append(cur)
                path.reverse()
                return len(path) - 1, path
            queue.append((nr, nc))
    return None, []
''',
    r'''import unittest
from warehouse.grid_route import shortest_route


class TestGridRouteVisible(unittest.TestCase):
    def test_lexicographic_tie_break(self):
        grid = ["..", ".."]
        self.assertEqual(
            shortest_route(grid, (0, 0), (1, 1)),
            (2, [(0, 0), (0, 1), (1, 1)]),
        )

    def test_obstacle_route_and_unreachable(self):
        grid = ["...", ".#.", "..."]
        self.assertEqual(
            shortest_route(grid, (0, 0), (0, 2)),
            (2, [(0, 0), (0, 1), (0, 2)]),
        )
        blocked = ["...", "###", "..."]
        self.assertEqual(shortest_route(blocked, (0, 0), (2, 0)), (None, []))
        self.assertEqual(shortest_route(grid, (0, 0), (0, 0)),
                         (0, [(0, 0)]))

    def test_validation(self):
        with self.assertRaises(ValueError):
            shortest_route([], (0, 0), (0, 0))
        with self.assertRaises(ValueError):
            shortest_route(["..", "."], (0, 0), (1, 0))
        with self.assertRaises(ValueError):
            shortest_route(["..", ".x"], (0, 0), (1, 0))
        with self.assertRaises(ValueError):
            shortest_route(["..", ".."], (0, 0), (0, 2))
        with self.assertRaises(ValueError):
            shortest_route([".#", ".."], (0, 1), (1, 1))
        with self.assertRaises(ValueError):
            shortest_route(["..", ".."], (0, True), (1, 1))


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from warehouse.grid_route import shortest_route


class TestGridRouteHidden(unittest.TestCase):
    def test_open_3x3_path_prefers_smaller_coordinates(self):
        grid = ["...", "...", "..."]
        self.assertEqual(
            shortest_route(grid, (0, 0), (2, 2)),
            (4, [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]),
        )

    def test_winding_corridor(self):
        grid = [
            "....#",
            "###.#",
            "....#",
        ]
        # start (0,0) -> right along top to (0,3), down (1,3),(2,3), left (2,2),(2,1)
        self.assertEqual(
            shortest_route(grid, (0, 0), (2, 1)),
            (7, [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3),
                 (2, 2), (2, 1)]),
        )

    def test_unreachable_and_single_cell(self):
        grid = [".#."]
        self.assertEqual(shortest_route(grid, (0, 0), (0, 2)), (None, []))
        self.assertEqual(shortest_route(["."], (0, 0), (0, 0)), (0, [(0, 0)]))

    def test_invalid_grids_and_points(self):
        bad_calls = [
            ([], (0, 0), (0, 0)),
            (["..", ""], (0, 0), (0, 0)),
            (["..", "..."], (0, 0), (0, 1)),
            (["..", ".#x"], (0, 0), (0, 1)),
            (["..", ".."], (-1, 0), (0, 1)),
            (["..", ".."], (0, 0), (2, 0)),
            (["..", ".."], (0, 0), "bad"),
            ([".#", ".."], (0, 1), (1, 1)),
            (["..", ".."], (0.0, 0), (1, 1)),
        ]
        for args in bad_calls:
            with self.assertRaises(ValueError):
                shortest_route(*args)

    def test_route_properties(self):
        grid = [
            ".....",
            ".##..",
            ".....",
            ".#.##",
            ".....",
        ]
        start, goal = (0, 0), (4, 4)
        steps, path = shortest_route(grid, start, goal)
        self.assertEqual(steps, len(path) - 1)
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], goal)
        for r, c in path:
            self.assertEqual(grid[r][c], ".")
        for (r1, c1), (r2, c2) in zip(path, path[1:]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)
        self.assertEqual(steps, 8)

    def test_input_not_mutated(self):
        grid = ["...", "..."]
        snapshot = list(grid)
        start = (0, 0)
        shortest_route(grid, start, (1, 2))
        self.assertEqual(grid, snapshot)
        self.assertEqual(start, (0, 0))


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-03', 'laboratory',
    'Laboratory longest increasing subsequence indices',
    'laboratory', 'lis',
    r'''
A laboratory analyzes sample measurement sequences. Implement
`longest_increasing_subsequence(values)` in `laboratory/lis.py`.

Contract:
- `values` is an iterable of ints (or comparable values); do not mutate it.
- A valid subsequence is a strictly increasing sequence of values taken at
  strictly increasing 0-based indices. Equal adjacent values do not count as
  increasing.
- Return `(length, indices)` where `length` is the maximum subsequence length
  and `indices` is the list of indices of that subsequence.
- Among all longest strictly increasing subsequences, choose the
  lexicographically smallest list of indices.
- Empty input returns `(0, [])`; a single element returns `(1, [0])`.
- For strictly decreasing input the length is 1 and the lexicographically
  smallest index list is `[0]`.

The current implementation greedily takes each value larger than the previous
one, which is not always longest.
''',
    r'''def longest_increasing_subsequence(values):
    vals = list(values)
    length = 0
    indices = []
    last = None
    for i, value in enumerate(vals):
        if last is None or value > last:
            indices.append(i)
            length += 1
            last = value
    return length, indices
''',
    r'''def longest_increasing_subsequence(values):
    vals = list(values)
    n = len(vals)
    if n == 0:
        return 0, []
    suffix = [1] * n
    for i in range(n - 1, -1, -1):
        best = 1
        for j in range(i + 1, n):
            if vals[j] > vals[i]:
                candidate = 1 + suffix[j]
                if candidate > best:
                    best = candidate
        suffix[i] = best
    length = max(suffix)
    indices = []
    prev_index = -1
    prev_value = None
    remaining = length
    while remaining > 0:
        for i in range(prev_index + 1, n):
            if (suffix[i] == remaining and
                    (prev_index == -1 or vals[i] > prev_value)):
                indices.append(i)
                prev_index = i
                prev_value = vals[i]
                remaining -= 1
                break
        else:
            break
    return length, indices
''',
    r'''import unittest
from laboratory.lis import longest_increasing_subsequence


class TestLisVisible(unittest.TestCase):
    def test_greedy_fails(self):
        self.assertEqual(longest_increasing_subsequence([3, 1, 2]), (2, [1, 2]))
        self.assertEqual(longest_increasing_subsequence([5, 4, 1, 2, 3]),
                         (3, [2, 3, 4]))

    def test_empty_single_and_strict_duplicates(self):
        self.assertEqual(longest_increasing_subsequence([]), (0, []))
        self.assertEqual(longest_increasing_subsequence([5]), (1, [0]))
        self.assertEqual(longest_increasing_subsequence([2, 2, 2]), (1, [0]))

    def test_increasing_all(self):
        self.assertEqual(longest_increasing_subsequence([1, 2, 3, 4]),
                         (4, [0, 1, 2, 3]))


if __name__ == '__main__':
    unittest.main()
''',
    r'''import itertools
import unittest
from laboratory.lis import longest_increasing_subsequence


class TestLisHidden(unittest.TestCase):
    def test_lexicographic_tie(self):
        self.assertEqual(
            longest_increasing_subsequence([1, 0, 2]),
            (2, [0, 2]),
        )

    def test_decreasing_and_negative_values(self):
        self.assertEqual(longest_increasing_subsequence([5, 4, 3, 2]),
                         (1, [0]))
        self.assertEqual(
            longest_increasing_subsequence([-5, -3, -9, -2, -1]),
            (4, [0, 1, 3, 4]),
        )

    def test_duplicates_strictness(self):
        self.assertEqual(
            longest_increasing_subsequence([2, 2, 3, 1, 3]),
            (2, [0, 2]),
        )

    def test_property_against_bruteforce(self):
        datasets = [
            [3, 1, 2],
            [1, 0, 2],
            [4, 10, 4, 3, 8, 9],
            [2, 2, 1, 3, 2, 4],
            [0, 8, 4, 12, 2, 10, 6, 14, 1, 9],
        ]
        for values in datasets:
            n = len(values)
            best_len = 0
            best_indices = ()
            for r in range(1, n + 1):
                for combo in itertools.combinations(range(n), r):
                    seq = [values[i] for i in combo]
                    if all(seq[k] < seq[k + 1] for k in range(len(seq) - 1)):
                        if (r > best_len or
                                (r == best_len and combo < best_indices)):
                            best_len = r
                            best_indices = combo
            self.assertEqual(longest_increasing_subsequence(values),
                             (best_len, list(best_indices)))

    def test_all_equal_and_two_elements(self):
        self.assertEqual(longest_increasing_subsequence([1, 1, 1, 1]),
                         (1, [0]))
        self.assertEqual(longest_increasing_subsequence([2, 1]), (1, [0]))
        self.assertEqual(longest_increasing_subsequence([1, 2]), (2, [0, 1]))

    def test_input_not_mutated(self):
        values = [3, 1, 2]
        snapshot = list(values)
        longest_increasing_subsequence(values)
        self.assertEqual(values, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-04', 'catalog',
    'Catalog code minimum-token segmentation',
    'catalog', 'segmentation',
    r'''
A catalog system segments product codes into known dictionary tokens.
Implement `segment_code(code, dictionary)` in `catalog/segmentation.py`.

Contract:
- `code` must be a `str`, else raise `ValueError`.
- `dictionary` is an iterable of tokens; every token must be a non-empty `str`,
  else raise `ValueError`. Duplicate tokens are ignored. Do not mutate the
  dictionary list.
- Return a list of tokens whose concatenation equals `code`, using only
  dictionary tokens, or `None` if no segmentation exists.
- Choose the segmentation with the minimum number of tokens; tie-break by
  lexicographically smallest token list (normal Python list/string comparison).
- Empty `code` returns `[]` (zero tokens) even if the dictionary is empty.
- A non-empty code with an empty dictionary returns `None`.

The current implementation greedily takes the longest matching token at each
position, which can fail to find any segmentation or use more tokens than
necessary; it also lacks validation.
''',
    r'''def segment_code(code, dictionary):
    words = sorted({w for w in dictionary if w}, key=lambda w: (-len(w), w))
    result = []
    pos = 0
    while pos < len(code):
        matched = None
        for word in words:
            if code.startswith(word, pos):
                matched = word
                break
        if matched is None:
            return None
        result.append(matched)
        pos += len(matched)
    return result
''',
    r'''def segment_code(code, dictionary):
    if not isinstance(code, str):
        raise ValueError("code must be a string")
    words = []
    seen = set()
    for word in dictionary:
        if not isinstance(word, str) or not word:
            raise ValueError("dictionary tokens must be non-empty strings")
        if word not in seen:
            seen.add(word)
            words.append(word)
    n = len(code)
    best = [None] * (n + 1)
    best[n] = []
    for i in range(n - 1, -1, -1):
        chosen = None
        for word in words:
            if code.startswith(word, i):
                rest = best[i + len(word)]
                if rest is not None:
                    candidate = [word] + rest
                    if (chosen is None or
                            (len(candidate), candidate) < (len(chosen), chosen)):
                        chosen = candidate
        best[i] = chosen
    return best[0]
''',
    r'''import unittest
from catalog.segmentation import segment_code


class TestSegmentationVisible(unittest.TestCase):
    def test_greedy_longest_fails(self):
        self.assertEqual(segment_code("abcd", ["ab", "abc", "cd"]),
                         ["ab", "cd"])

    def test_tie_lexicographic_tokens(self):
        self.assertEqual(segment_code("aaa", ["a", "aa"]), ["a", "aa"])
        self.assertEqual(segment_code("abc", ["a", "ab", "bc", "b", "c"]),
                         ["a", "bc"])

    def test_empty_impossible_and_validation(self):
        self.assertEqual(segment_code("", []), [])
        self.assertEqual(segment_code("xyz", ["x", "y"]), None)
        with self.assertRaises(ValueError):
            segment_code(5, ["a"])
        with self.assertRaises(ValueError):
            segment_code("abc", [""])
        with self.assertRaises(ValueError):
            segment_code("abc", ["a", 3])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from catalog.segmentation import segment_code


class TestSegmentationHidden(unittest.TestCase):
    def test_exact_single_token_wins(self):
        self.assertEqual(
            segment_code("premium", ["pre", "mium", "premium"]),
            ["premium"],
        )

    def test_unicode_tie_break(self):
        self.assertEqual(
            segment_code("ééé", ["é", "éé"]),
            ["é", "éé"],
        )
        self.assertEqual(
            segment_code("αβγ", ["αβ", "γ", "α", "βγ"]),
            ["α", "βγ"],
        )

    def test_duplicate_and_unsorted_dictionary(self):
        self.assertEqual(
            segment_code("abc", ["bc", "a", "a", "b", "c", "ab"]),
            ["a", "bc"],
        )

    def test_longer_multi_token_tie(self):
        self.assertEqual(
            segment_code("xyzxyz", ["xyz", "xy", "z", "x", "yz", "xyzxyz"]),
            ["xyzxyz"],
        )
        self.assertEqual(
            segment_code("abcde", ["ab", "abc", "cde", "de", "a", "bcd", "e"]),
            ["ab", "cde"],
        )

    def test_property_matches_bruteforce(self):
        def valid_segmentations(code, tokens):
            results = []
            def rec(pos, acc):
                if pos == len(code):
                    results.append(list(acc))
                    return
                for tok in tokens:
                    if code.startswith(tok, pos):
                        acc.append(tok)
                        rec(pos + len(tok), acc)
                        acc.pop()
            rec(0, [])
            return results
        cases = [
            ("abcd", ["ab", "abc", "cd", "d"]),
            ("abc", ["a", "ab", "bc", "b", "c"]),
            ("aaaa", ["a", "aa", "aaa"]),
            ("xyz", ["x", "y"]),
            ("", ["a"]),
        ]
        for code, tokens in cases:
            options = valid_segmentations(code, tokens)
            if not options:
                expected = None
            else:
                expected = min(options, key=lambda seq: (len(seq), seq))
            self.assertEqual(segment_code(code, tokens), expected)

    def test_input_not_mutated(self):
        tokens = ["bc", "a"]
        snapshot = list(tokens)
        segment_code("abc", tokens)
        self.assertEqual(tokens, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-05', 'courier',
    'Courier minimum refueling stops',
    'courier', 'refuel',
    r'''
A courier drives from position 0 to `target` with an initial fuel amount.
Fuel stations along the route offer fuel that can be taken when the courier
reaches them (each station may be used at most once). Implement
`min_refuels(target, start_fuel, stations)` in `courier/refuel.py` to find the
minimum number of refueling stops, or `-1` if the destination is unreachable.

Contract:
- `target` and `start_fuel` must be ints (not bool) `>= 0`; negative values
  raise `ValueError`.
- `stations` is an iterable of `(position, fuel)` pairs; both must be ints
  (not bool) with `position >= 0` and `fuel >= 0`, else raise `ValueError`.
  Stations at positions `>= target` are irrelevant and ignored.
- Driving consumes 1 fuel per unit distance. At a reached station the courier
  may add that station's full fuel amount to remaining fuel. Initially the
  courier can reach distance `start_fuel` from 0.
- Return the minimum number of stations used to reach `target` (reach exactly
  or exceed is fine), or `-1` if impossible. If `target == 0`, return `0`.
  If `start_fuel >= target`, return `0`.
- Use a max-heap of reachable stations' fuel amounts for the optimal greedy.
- Do not mutate `stations`.

The current implementation stops at every reachable station until it has
enough total fuel, which over-counts stops and lacks validation.
''',
    r'''def min_refuels(target, start_fuel, stations):
    ordered = sorted(stations)
    stops = 0
    total = start_fuel
    for position, fuel in ordered:
        if total >= target:
            break
        if position <= total and position < target:
            total += fuel
            stops += 1
    return stops if total >= target else -1
''',
    r'''import heapq


def min_refuels(target, start_fuel, stations):
    if (not isinstance(target, int) or isinstance(target, bool) or target < 0):
        raise ValueError("target must be a non-negative integer")
    if (not isinstance(start_fuel, int) or isinstance(start_fuel, bool) or
            start_fuel < 0):
        raise ValueError("start_fuel must be a non-negative integer")
    parsed = []
    for station in stations:
        if not isinstance(station, (tuple, list)) or len(station) != 2:
            raise ValueError("station must be a (position, fuel) pair")
        position, fuel = station
        if (not isinstance(position, int) or isinstance(position, bool) or
                position < 0):
            raise ValueError("station position must be a non-negative integer")
        if (not isinstance(fuel, int) or isinstance(fuel, bool) or fuel < 0):
            raise ValueError("station fuel must be a non-negative integer")
        parsed.append((position, fuel))
    if target == 0:
        return 0
    usable = sorted((p, f) for p, f in parsed if p < target)
    heap = []
    total_fuel = start_fuel
    stops = 0
    i = 0
    while total_fuel < target:
        while i < len(usable) and usable[i][0] <= total_fuel:
            heapq.heappush(heap, -usable[i][1])
            i += 1
        if not heap:
            return -1
        total_fuel += -heapq.heappop(heap)
        stops += 1
    return stops
''',
    r'''import unittest
from courier.refuel import min_refuels


class TestRefuelVisible(unittest.TestCase):
    def test_skip_unneeded_small_station(self):
        stations = [(30, 20), (40, 60)]
        self.assertEqual(min_refuels(100, 50, stations), 1)

    def test_no_stops_and_impossible(self):
        self.assertEqual(min_refuels(10, 10, []), 0)
        self.assertEqual(min_refuels(20, 10, []), -1)
        self.assertEqual(min_refuels(0, 0, []), 0)
        self.assertEqual(min_refuels(10, 0, [(0, 10)]), 1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            min_refuels(-1, 5, [])
        with self.assertRaises(ValueError):
            min_refuels(10, -1, [])
        with self.assertRaises(ValueError):
            min_refuels(10, 5, [(-1, 5)])
        with self.assertRaises(ValueError):
            min_refuels(10, 5, [(5, -2)])
        with self.assertRaises(ValueError):
            min_refuels(10, True, [])
        with self.assertRaises(ValueError):
            min_refuels(10, 5, [(5,)])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from courier.refuel import min_refuels


class TestRefuelHidden(unittest.TestCase):
    def test_heap_chooses_largest_reachable(self):
        stations = [(10, 5), (20, 5), (40, 50)]
        self.assertEqual(min_refuels(100, 50, stations), 1)

    def test_two_optimal_stops_vs_greedy_all(self):
        stations = [(10, 10), (15, 15), (30, 65)]
        self.assertEqual(min_refuels(100, 20, stations), 2)

    def test_zero_fuel_station_and_max_heap(self):
        stations = [(5, 0), (5, 5)]
        self.assertEqual(min_refuels(10, 5, stations), 1)

    def test_stations_beyond_target_ignored(self):
        stations = [(20, 100), (5, 5)]
        self.assertEqual(min_refuels(10, 5, stations), 1)
        self.assertEqual(min_refuels(10, 0, [(20, 100)]), -1)

    def test_impossible_with_stations(self):
        stations = [(10, 20), (30, 10)]
        self.assertEqual(min_refuels(100, 10, stations), -1)

    def test_more_stops_needed(self):
        stations = [(10, 20), (25, 20), (40, 30), (60, 5)]
        self.assertEqual(min_refuels(80, 10, stations), 3)

    def test_invalid_types_and_shapes(self):
        for args in [
            (10, 5, [(5, True)]),
            (10, 5, [(True, 5)]),
            (10, 5, [("5", 5)]),
            (10, 5, [5]),
            (10, 5.0, []),
            (10, 5, [(5, 5, 1)]),
        ]:
            with self.assertRaises(ValueError):
                min_refuels(*args)

    def test_input_not_mutated(self):
        stations = [(40, 60), (30, 20)]
        snapshot = list(stations)
        min_refuels(100, 50, stations)
        self.assertEqual(stations, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-06', 'microgrid',
    'Microgrid maximum circular subarray sum',
    'microgrid', 'load',
    r'''
A microgrid control system analyzes cyclic load deltas and needs the maximum
sum of a non-empty contiguous circular subarray. Implement
`max_circular_sum(values)` in `microgrid/load.py`.

Contract:
- `values` is a non-empty iterable of ints; empty input raises `ValueError`.
  Do not mutate the caller's list.
- Consider every non-empty contiguous subarray, including subarrays that wrap
  around from the end of the list back to the beginning. A circular subarray
  may include all `n` elements but must not be empty.
- Return the maximum possible sum as an int.
- If all values are negative, the answer is the largest single value (wrapping
  to an empty subarray is not allowed).
- Single-element input returns that element.

The current implementation is plain non-circular Kadane, so it misses
wrap-around windows, and it returns 0 for empty input instead of raising.
''',
    r'''def max_circular_sum(values):
    vals = list(values)
    if not vals:
        return 0
    best = cur = vals[0]
    for value in vals[1:]:
        cur = max(value, cur + value)
        best = max(best, cur)
    return best
''',
    r'''def max_circular_sum(values):
    vals = list(values)
    if not vals:
        raise ValueError("values must be non-empty")

    def kadane_max(seq):
        best = cur = seq[0]
        for value in seq[1:]:
            cur = max(value, cur + value)
            if cur > best:
                best = cur
        return best

    max_sub = kadane_max(vals)
    if max_sub < 0:
        return max_sub
    total = sum(vals)
    min_best = cur_min = vals[0]
    for value in vals[1:]:
        cur_min = min(value, cur_min + value)
        if cur_min < min_best:
            min_best = cur_min
    return max(max_sub, total - min_best)
''',
    r'''import unittest
from microgrid.load import max_circular_sum


class TestLoadVisible(unittest.TestCase):
    def test_wrap_around_window(self):
        self.assertEqual(max_circular_sum([5, -3, 5]), 10)

    def test_all_negative_and_empty(self):
        self.assertEqual(max_circular_sum([-2, -3, -1]), -1)
        with self.assertRaises(ValueError):
            max_circular_sum([])

    def test_positive_and_single(self):
        self.assertEqual(max_circular_sum([4]), 4)
        self.assertEqual(max_circular_sum([1, 2, 3]), 6)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from microgrid.load import max_circular_sum


class TestLoadHidden(unittest.TestCase):
    def test_wrap_only_case(self):
        self.assertEqual(max_circular_sum([4, -5, 4]), 8)
        self.assertEqual(max_circular_sum([2, -1, 2, -1, 2]), 5)

    def test_zeros_and_mixed_values(self):
        self.assertEqual(max_circular_sum([0, -1, 0]), 0)
        self.assertEqual(max_circular_sum([0, 0, 0]), 0)
        self.assertEqual(max_circular_sum([3, -1, 3, -5]), 5)
        self.assertEqual(max_circular_sum([-1, 5, -2, 3, -4]), 6)

    def test_full_circle_all_positive(self):
        self.assertEqual(max_circular_sum([2, 3, 4]), 9)
        self.assertEqual(max_circular_sum([7]), 7)

    def test_property_against_bruteforce(self):
        def brute(vals):
            n = len(vals)
            best = None
            for start in range(n):
                total = 0
                for length in range(1, n + 1):
                    total += vals[(start + length - 1) % n]
                    if best is None or total > best:
                        best = total
            return best

        datasets = [
            [5, -3, 5],
            [4, -5, 4],
            [-2, -3, -1],
            [1, 2, 3],
            [0, -1, 0],
            [2, -1, 2, -1, 2],
            [-1, 5, -2, 3, -4],
        ]
        for values in datasets:
            self.assertEqual(max_circular_sum(values), brute(values))

    def test_input_not_mutated(self):
        values = [5, -3, 5]
        snapshot = list(values)
        max_circular_sum(values)
        self.assertEqual(values, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-07', 'production',
    'Production job sequencing with deadlines',
    'production', 'jobs',
    r'''
A production planner schedules unit-time jobs with deadlines and profits.
Implement `schedule_jobs(jobs)` in `production/jobs.py`.

Contract:
- `jobs` is an iterable of `(job_id, deadline, profit)` tuples:
  - `job_id` must be a unique non-empty string
  - `deadline` must be an int (not bool) `>= 1`
  - `profit` must be an int (not bool) `>= 0`
  Invalid entries or duplicate ids raise `ValueError`.
- Each job takes one unit time slot. A job with deadline `d` may be placed in
  an integer slot `1 <= slot <= d`; each slot holds at most one job.
- Use this exact deterministic greedy procedure:
  1. Sort jobs by `(-profit, job_id)`.
  2. For each job in that order, assign it to the latest currently free slot
     `<= deadline`; if no free slot exists at or above 1, skip the job.
- Return `(total_profit, schedule)` where `schedule` is a list of
  `(slot, job_id)` pairs sorted by `(slot, job_id)` ascending, and
  `total_profit` is the sum of profits of scheduled jobs.
- Empty jobs returns `(0, [])`. Deadlines may be large efficiently (do not allocate
  an array of size deadline).
- Do not mutate `jobs`.

The current implementation assigns the earliest free slot instead of the
latest, which can block urgent jobs, and lacks validation.
''',
    r'''def schedule_jobs(jobs):
    used = set()
    total = 0
    schedule = []
    for job_id, deadline, profit in sorted(jobs, key=lambda j: (-j[2], j[0])):
        slot = None
        for candidate in range(1, deadline + 1):
            if candidate not in used:
                slot = candidate
                break
        if slot is not None:
            used.add(slot)
            schedule.append((slot, job_id))
            total += profit
    schedule.sort()
    return total, schedule
''',
    r'''def schedule_jobs(jobs):
    parsed = []
    seen = set()
    for job in jobs:
        if not isinstance(job, (tuple, list)) or len(job) != 3:
            raise ValueError("job must be (job_id, deadline, profit)")
        job_id, deadline, profit = job
        if not isinstance(job_id, str) or not job_id:
            raise ValueError("job_id must be a non-empty string")
        if job_id in seen:
            raise ValueError("duplicate job id: " + job_id)
        seen.add(job_id)
        if not isinstance(deadline, int) or isinstance(deadline, bool) or deadline < 1:
            raise ValueError("deadline must be a positive integer")
        if not isinstance(profit, int) or isinstance(profit, bool) or profit < 0:
            raise ValueError("profit must be a non-negative integer")
        parsed.append((job_id, deadline, profit))
    used = set()
    total_profit = 0
    schedule = []
    for job_id, deadline, profit in sorted(parsed, key=lambda j: (-j[2], j[0])):
        slot = deadline
        while slot in used:
            slot -= 1
        if slot >= 1:
            used.add(slot)
            schedule.append((slot, job_id))
            total_profit += profit
    schedule.sort()
    return total_profit, schedule
''',
    r'''import unittest
from production.jobs import schedule_jobs


class TestJobsVisible(unittest.TestCase):
    def test_latest_slot_prevents_blocking(self):
        jobs = [("A", 2, 100), ("B", 1, 90)]
        self.assertEqual(
            schedule_jobs(jobs),
            (190, [(1, "B"), (2, "A")]),
        )

    def test_missed_deadline(self):
        jobs = [("A", 1, 20), ("B", 1, 30), ("C", 2, 10)]
        self.assertEqual(
            schedule_jobs(jobs),
            (40, [(1, "B"), (2, "C")]),
        )
        self.assertEqual(schedule_jobs([]), (0, []))

    def test_validation(self):
        with self.assertRaises(ValueError):
            schedule_jobs([("A", 0, 5)])
        with self.assertRaises(ValueError):
            schedule_jobs([("A", 1, -1)])
        with self.assertRaises(ValueError):
            schedule_jobs([("A", 1, 5), ("A", 2, 6)])
        with self.assertRaises(ValueError):
            schedule_jobs([("A", True, 5)])


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from production.jobs import schedule_jobs


class TestJobsHidden(unittest.TestCase):
    def test_profit_tie_uses_job_id(self):
        jobs = [("b", 1, 10), ("a", 1, 10)]
        self.assertEqual(schedule_jobs(jobs), (10, [(1, "a")]))

    def test_flexible_schedule_with_gaps(self):
        jobs = [("a", 3, 5), ("b", 3, 7), ("c", 2, 6), ("d", 1, 8)]
        self.assertEqual(
            schedule_jobs(jobs),
            (21, [(1, "d"), (2, "c"), (3, "b")]),
        )

    def test_large_deadline_no_huge_allocation(self):
        jobs = [("a", 10 ** 9, 5), ("b", 10 ** 9, 5)]
        self.assertEqual(
            schedule_jobs(jobs),
            (10, [(10 ** 9 - 1, "b"), (10 ** 9, "a")]),
        )

    def test_zero_profit_jobs_follow_procedure(self):
        jobs = [("a", 1, 0), ("b", 1, 5), ("c", 2, 0)]
        self.assertEqual(
            schedule_jobs(jobs),
            (5, [(1, "b"), (2, "c")]),
        )

    def test_property_optimal_total_profit(self):
        jobs = [("a", 2, 5), ("b", 1, 4), ("c", 2, 6), ("d", 3, 3)]
        total, schedule = schedule_jobs(jobs)
        by_id = {j[0]: j for j in jobs}
        used_slots = set()
        computed = 0
        for slot, job_id in schedule:
            self.assertNotIn(slot, used_slots)
            used_slots.add(slot)
            _, deadline, profit = by_id[job_id]
            self.assertLessEqual(slot, deadline)
            self.assertGreaterEqual(slot, 1)
            computed += profit
        self.assertEqual(computed, total)
        # brute force maximum profit over all subsets
        best = 0
        n = len(jobs)
        for mask in range(1 << n):
            chosen = [jobs[i] for i in range(n) if mask & (1 << i)]
            deadlines = sorted(j[1] for j in chosen)
            if all(d >= i + 1 for i, d in enumerate(deadlines)):
                best = max(best, sum(j[2] for j in chosen))
        self.assertEqual(total, best)
        self.assertEqual(schedule, [(1, "a"), (2, "c"), (3, "d")])

    def test_validation_details(self):
        for bad in [
            [("", 1, 5)],
            [("a", 1, 5, 6)],
            [("a", 1.0, 5)],
            [("a", 1, True)],
            [("a", 1, 5), ("a", 2, 6)],
        ]:
            with self.assertRaises(ValueError):
                schedule_jobs(bad)

    def test_input_not_mutated(self):
        jobs = [("a", 2, 5), ("b", 1, 6)]
        snapshot = list(jobs)
        schedule_jobs(jobs)
        self.assertEqual(jobs, snapshot)


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'algorithm-08', 'university',
    'University expression evaluator',
    'university', 'expression',
    r'''
A university grading tool evaluates integer arithmetic expressions. Implement
`evaluate(expression)` in `university/expression.py`.

Contract:
- `expression` must be a `str`, else raise `ValueError`.
- Supported grammar over non-negative integer literals:
  - binary operators `+`, `-`, `*` with standard precedence (`*` higher than
    `+`/`-`) and left associativity for `-` and `*`
  - parentheses `(` `)`
  - unary minus `-` wherever an operand is expected (e.g. `-3`,
    `--3`, `2*-3`, `-(2+3)`); unary plus `+` is NOT supported
  - whitespace characters ignored between tokens
- Return the exact integer result (arbitrary precision).
- Invalid expressions raise `ValueError`: empty or whitespace-only input,
  unmatched/misplaced parentheses, empty parentheses, unsupported characters,
  missing operands, trailing operators, adjacent numbers without an operator,
  or invalid unary plus.
- Do not use `eval`/`exec`; write a tokenizer/parser (e.g. recursive descent or
  shunting-yard).
- Do not mutate anything (expression is a string).

The current implementation ignores operator precedence, fails on parentheses
and unary minus, and returns placeholder values instead of raising on invalid
input.
''',
    r'''def evaluate(expression):
    tokens = []
    number = ""
    for ch in expression.replace(" ", ""):
        if ch.isdigit():
            number += ch
        else:
            if number:
                tokens.append(int(number))
                number = ""
            tokens.append(ch)
    if number:
        tokens.append(int(number))
    if not tokens:
        return 0
    value = tokens[0]
    i = 1
    while i + 1 < len(tokens):
        op = tokens[i]
        rhs = tokens[i + 1]
        if not isinstance(rhs, int):
            return 0
        if op == "+":
            value += rhs
        elif op == "-":
            value -= rhs
        elif op == "*":
            value *= rhs
        else:
            return 0
        i += 2
    return value
''',
    r'''def evaluate(expression):
    if not isinstance(expression, str):
        raise ValueError("expression must be a string")
    n = len(expression)
    pos = 0

    def skip_ws():
        nonlocal pos
        while pos < n and expression[pos].isspace():
            pos += 1

    def parse_primary():
        nonlocal pos
        skip_ws()
        if pos >= n:
            raise ValueError("unexpected end of expression")
        ch = expression[pos]
        if ch == "(":
            pos += 1
            value = parse_expr()
            skip_ws()
            if pos >= n or expression[pos] != ")":
                raise ValueError("missing closing parenthesis")
            pos += 1
            return value
        if "0" <= ch <= "9":
            start = pos
            while pos < n and "0" <= expression[pos] <= "9":
                pos += 1
            return int(expression[start:pos])
        raise ValueError("expected number or '(' at position %d" % pos)

    def parse_unary():
        nonlocal pos
        skip_ws()
        if pos < n and expression[pos] == "-":
            pos += 1
            return -parse_unary()
        return parse_primary()

    def parse_term():
        nonlocal pos
        value = parse_unary()
        while True:
            skip_ws()
            if pos < n and expression[pos] == "*":
                pos += 1
                value *= parse_unary()
            else:
                break
        return value

    def parse_expr():
        nonlocal pos
        value = parse_term()
        while True:
            skip_ws()
            if pos < n and expression[pos] in "+-":
                op = expression[pos]
                pos += 1
                rhs = parse_term()
                if op == "+":
                    value += rhs
                else:
                    value -= rhs
            else:
                break
        return value

    result = parse_expr()
    skip_ws()
    if pos != n:
        raise ValueError("unexpected character at position %d" % pos)
    return result
''',
    r'''import unittest
from university.expression import evaluate


class TestExpressionVisible(unittest.TestCase):
    def test_precedence_and_parentheses(self):
        self.assertEqual(evaluate("2+3*4"), 14)
        self.assertEqual(evaluate("(2+3)*4"), 20)
        self.assertEqual(evaluate("2*3+4*5"), 26)

    def test_subtraction_associativity(self):
        self.assertEqual(evaluate("10-3-2"), 5)
        self.assertEqual(evaluate("10 - (3 - 2)"), 9)

    def test_validation(self):
        for bad in ["", "   ", "1+", "(1+2", "1 2", "1/2"]:
            with self.assertRaises(ValueError):
                evaluate(bad)
        with self.assertRaises(ValueError):
            evaluate(5)


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from university.expression import evaluate


class TestExpressionHidden(unittest.TestCase):
    def test_unary_minus(self):
        self.assertEqual(evaluate("-3"), -3)
        self.assertEqual(evaluate("--3"), 3)
        self.assertEqual(evaluate("2*-3+1"), -5)
        self.assertEqual(evaluate("- (2 + 3) * 2"), -10)
        self.assertEqual(evaluate("10--2"), 12)

    def test_whitespace_and_large_integers(self):
        self.assertEqual(evaluate("  7 * ( 2 + 3 ) - 1 "), 34)
        self.assertEqual(evaluate("12345678901234567890 + 1"),
                         12345678901234567891)

    def test_nested_parentheses(self):
        self.assertEqual(evaluate("((1+2)*(3+4))-5"), 16)
        self.assertEqual(evaluate("((((7))))"), 7)

    def test_valid_expression_set(self):
        cases = [
            ("1+2+3", 6),
            ("2*(3+4)-5", 9),
            ("-2*-3", 6),
            ("10-(2+3)*2", 0),
            ("3*3*3-2*2", 23),
            ("-( -4 + 1)", 3),
        ]
        for expr, expected in cases:
            self.assertEqual(evaluate(expr), expected)

    def test_invalid_expressions(self):
        bad_exprs = [
            "", "   ", "+1", "1++", "1+", "()", "(1+2))", "((1+2)",
            "1 2", "3/4", "1.", "a+1", "2(3)", "2**3", "1++2",
        ]
        for expr in bad_exprs:
            with self.assertRaises(ValueError):
                evaluate(expr)

    def test_unicode_digits_rejected(self):
        with self.assertRaises(ValueError):
            evaluate("١+٢")


if __name__ == '__main__':
    unittest.main()
''',
)

add(
    'E', 'dedupe-events', 'credit',
    'Credit event deduplication with idempotent and conflict handling',
    'credit', 'event_dedupe',
    r'''
A credit event stream needs to distinguish idempotent duplicate events from
conflicting events with the same event_id. Implement
`dedupe_credit_events(events, source_rank)` in `credit/event_dedupe.py`.

Contract:
- `events` is an iterable of dicts with required keys:
  - `event_id`: non-empty `str`
  - `timestamp`: int (not bool)
  - `source`: non-empty `str`
  - `payload`: any JSON-serializable value
  Missing keys or invalid values raise `ValueError`; non-JSON-serializable
  payloads also raise `ValueError`. Extra keys are preserved on returned event
  copies.
- `source_rank` must be a dict mapping non-empty `str` sources to int
  priorities (not bool), else raise `ValueError`. A source absent from the
  mapping has rank 0.
- Canonical payload JSON is:
  `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
- Group events by `event_id`:
  - If every event in the group has the same canonical payload, it is an
    idempotent duplicate group: no conflict is recorded, and the first
    occurrence in input order is kept (regardless of later sources/timestamps).
  - If the group has two or more distinct canonical payloads, record the
    event_id in `conflicts` and choose the winner by:
    1. highest `source_rank.get(source, 0)`
    2. latest `timestamp`
    3. lexicographically smallest `source`
    4. earliest input occurrence
- Return `{"events": [...], "conflicts": [...]}`:
  - `events` is a list of shallow copies of winning event dicts sorted by
    `(timestamp, event_id)` ascending.
  - `conflicts` is a sorted list of unique conflicting event_ids.
- Empty input returns `{"events": [], "conflicts": []}`.
- Do not mutate input events or the input list.

The current implementation only keeps the first event per id, uses direct dict
equality instead of canonical JSON, and does not validate.
''',
    r'''def dedupe_credit_events(events, source_rank):
    seen = {}
    conflicts = []
    for event in events:
        event_id = event["event_id"]
        if event_id not in seen:
            seen[event_id] = event
        elif seen[event_id].get("payload") != event.get("payload"):
            conflicts.append(event_id)
    kept = sorted(seen.values(), key=lambda e: e["event_id"])
    return {"events": kept, "conflicts": sorted(set(conflicts))}
''',
    r'''import json


def _canonical(payload):
    try:
        return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("payload must be JSON-serializable") from exc


def dedupe_credit_events(events, source_rank):
    if not isinstance(source_rank, dict):
        raise ValueError("source_rank must be a dict")
    for source, rank in source_rank.items():
        if not isinstance(source, str) or not source:
            raise ValueError("source_rank keys must be non-empty strings")
        if not isinstance(rank, int) or isinstance(rank, bool):
            raise ValueError("source_rank values must be integers")
    groups = {}
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("event must be a dict")
        for key in ("event_id", "timestamp", "source", "payload"):
            if key not in event:
                raise ValueError("missing event key: " + key)
        event_id = event["event_id"]
        timestamp = event["timestamp"]
        source = event["source"]
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("event_id must be a non-empty string")
        if not isinstance(timestamp, int) or isinstance(timestamp, bool):
            raise ValueError("timestamp must be an integer")
        if not isinstance(source, str) or not source:
            raise ValueError("source must be a non-empty string")
        fingerprint = _canonical(event["payload"])
        groups.setdefault(event_id, []).append((index, event, fingerprint))

    winners = []
    conflicts = []
    for event_id in sorted(groups):
        items = groups[event_id]
        fingerprints = {fingerprint for _, _, fingerprint in items}
        if len(fingerprints) == 1:
            winner = items[0][1]
        else:
            conflicts.append(event_id)
            _, winner, _ = min(
                items,
                key=lambda item: (
                    -source_rank.get(item[1]["source"], 0),
                    -item[1]["timestamp"],
                    item[1]["source"],
                    item[0],
                ),
            )
        winners.append(winner)

    winners.sort(key=lambda e: (e["timestamp"], e["event_id"]))
    return {
        "events": [dict(event) for event in winners],
        "conflicts": conflicts,
    }
''',
    r'''import unittest
from credit.event_dedupe import dedupe_credit_events


class TestCreditDedupeVisible(unittest.TestCase):
    def test_conflict_higher_priority_wins(self):
        events = [
            {"event_id": "e1", "timestamp": 10, "source": "feed",
             "payload": {"amount": 100}, "tag": "first"},
            {"event_id": "e1", "timestamp": 11, "source": "ledger",
             "payload": {"amount": 200}, "tag": "second"},
        ]
        result = dedupe_credit_events(events, {"ledger": 5, "feed": 1})
        self.assertEqual([e["tag"] for e in result["events"]], ["second"])
        self.assertEqual(result["conflicts"], ["e1"])

    def test_idempotent_same_payload_keeps_first(self):
        events = [
            {"event_id": "e2", "timestamp": 5, "source": "feed",
             "payload": {"amount": 50}, "tag": "first"},
            {"event_id": "e2", "timestamp": 6, "source": "ledger",
             "payload": {"amount": 50}, "tag": "second"},
        ]
        result = dedupe_credit_events(events, {"ledger": 5, "feed": 1})
        self.assertEqual([e["tag"] for e in result["events"]], ["first"])
        self.assertEqual(result["conflicts"], [])

    def test_validation_and_empty(self):
        self.assertEqual(dedupe_credit_events([], {}),
                         {"events": [], "conflicts": []})
        with self.assertRaises(ValueError):
            dedupe_credit_events(
                [{"event_id": "a", "timestamp": 1, "source": "s"}], {})
        with self.assertRaises(ValueError):
            dedupe_credit_events(
                [{"event_id": "a", "timestamp": True,
                  "source": "s", "payload": 1}], {})
        with self.assertRaises(ValueError):
            dedupe_credit_events([], {"s": True})


if __name__ == '__main__':
    unittest.main()
''',
    r'''import unittest
from credit.event_dedupe import dedupe_credit_events


class TestCreditDedupeHidden(unittest.TestCase):
    def test_conflict_tie_break_chain(self):
        events = [
            {"event_id": "p", "timestamp": 50, "source": "low",
             "payload": {"v": 1}, "tag": "low"},
            {"event_id": "p", "timestamp": 40, "source": "high",
             "payload": {"v": 2}, "tag": "high"},
            {"event_id": "t", "timestamp": 10, "source": "same",
             "payload": {"v": 1}, "tag": "early"},
            {"event_id": "t", "timestamp": 20, "source": "same",
             "payload": {"v": 2}, "tag": "late"},
            {"event_id": "s", "timestamp": 30, "source": "z",
             "payload": {"v": 1}, "tag": "z"},
            {"event_id": "s", "timestamp": 30, "source": "a",
             "payload": {"v": 2}, "tag": "a"},
            {"event_id": "i", "timestamp": 5, "source": "same",
             "payload": {"v": 1}, "tag": "first"},
            {"event_id": "i", "timestamp": 5, "source": "same",
             "payload": {"v": 2}, "tag": "second"},
        ]
        rank = {"high": 9, "low": 1, "same": 3, "z": 2, "a": 2}
        result = dedupe_credit_events(events, rank)
        self.assertEqual([e["tag"] for e in result["events"]],
                         ["first", "late", "a", "high"])
        self.assertEqual(result["conflicts"], ["i", "p", "s", "t"])

    def test_canonical_payload_key_order_is_idempotent(self):
        events = [
            {"event_id": "e", "timestamp": 1, "source": "feed",
             "payload": {"b": {"y": 1, "x": 2}, "a": [1, 2]}, "tag": "first"},
            {"event_id": "e", "timestamp": 5, "source": "ledger",
             "payload": {"a": [1, 2], "b": {"x": 2, "y": 1}}, "tag": "second"},
        ]
        result = dedupe_credit_events(events, {"ledger": 9, "feed": 1})
        self.assertEqual([e["tag"] for e in result["events"]], ["first"])
        self.assertEqual(result["conflicts"], [])

    def test_list_order_causes_conflict(self):
        events = [
            {"event_id": "e", "timestamp": 1, "source": "a",
             "payload": {"items": [1, 2]}, "tag": "order12"},
            {"event_id": "e", "timestamp": 1, "source": "a",
             "payload": {"items": [2, 1]}, "tag": "order21"},
        ]
        result = dedupe_credit_events(events, {"a": 1})
        self.assertEqual([e["tag"] for e in result["events"]], ["order12"])
        self.assertEqual(result["conflicts"], ["e"])

    def test_multiple_event_ids_sorted_output(self):
        events = [
            {"event_id": "b", "timestamp": 10, "source": "s",
             "payload": {"v": 1}, "tag": "b10"},
            {"event_id": "a", "timestamp": 20, "source": "s",
             "payload": {"v": 2}, "tag": "a20"},
            {"event_id": "c", "timestamp": 5, "source": "s",
             "payload": {"v": 3}, "tag": "c5"},
            {"event_id": "b", "timestamp": 11, "source": "s",
             "payload": {"v": 9}, "tag": "b11"},
        ]
        result = dedupe_credit_events(events, {"s": 1})
        self.assertEqual([e["tag"] for e in result["events"]],
                         ["c5", "b11", "a20"])
        self.assertEqual(result["conflicts"], ["b"])

    def test_unknown_source_rank_default_zero(self):
        events = [
            {"event_id": "e", "timestamp": 1, "source": "who",
             "payload": {"v": 1}, "tag": "who"},
            {"event_id": "e", "timestamp": 1, "source": "neg",
             "payload": {"v": 2}, "tag": "neg"},
        ]
        result = dedupe_credit_events(events, {"neg": -1})
        self.assertEqual([e["tag"] for e in result["events"]], ["who"])
        self.assertEqual(result["conflicts"], ["e"])

    def test_validation_details(self):
        base = {"event_id": "a", "timestamp": 1, "source": "s",
                "payload": {"x": 1}}
        for mutation in [
            {"event_id": ""},
            {"timestamp": False},
            {"source": ""},
        ]:
            event = dict(base)
            event.update(mutation)
            with self.assertRaises(ValueError):
                dedupe_credit_events([event], {})
        with self.assertRaises(ValueError):
            dedupe_credit_events([dict(base, payload={1, 2})], {})
        with self.assertRaises(ValueError):
            dedupe_credit_events([dict(base, payload=1)], [])
        for bad_rank in [{"": 1}, {1: 2}, {"s": 1.5}, {"s": False}]:
            with self.assertRaises(ValueError):
                dedupe_credit_events([base], bad_rank)
        with self.assertRaises(ValueError):
            dedupe_credit_events(["bad"], {})

    def test_input_not_mutated_and_copy(self):
        events = [
            {"event_id": "a", "timestamp": 1, "source": "s",
             "payload": {"x": 1}},
        ]
        snapshot = [dict(e) for e in events]
        result = dedupe_credit_events(events, {})
        self.assertEqual(events, snapshot)
        result["events"][0]["extra"] = 1
        self.assertNotIn("extra", events[0])


if __name__ == '__main__':
    unittest.main()
''',
)

if __name__ == '__main__':
    print(f'generated {len(entries)} entries')
