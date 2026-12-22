#!/usr/bin/env python3
"""Generate four banks (B, C, D, E) for the data-structures category."""
import sys
sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

CATEGORY = 'data-structures'
TASK_IDS = TASKS[CATEGORY]
ENTRIES = []


def add_task(bank, idx, module, title, ref_code, bug_repls, visible_test, hidden_body, prompt):
    task_id = TASK_IDS[idx]
    theme = THEMES[bank][idx]
    ref_code = ref_code.strip('\n') + '\n'
    bug_code = ref_code
    for old, new in bug_repls:
        if old not in bug_code:
            raise AssertionError(f'{bank}/{task_id}: mutation target missing: {old[:80]!r}')
        bug_code = bug_code.replace(old, new, 1)
    if bug_code == ref_code:
        raise AssertionError(f'{bank}/{task_id}: fixture unchanged')
    repo_files = {
        f'{module}.py': bug_code,
        f'tests/test_{module}.py': visible_test.strip('\n') + '\n',
    }
    hidden = {
        f'test_{module}_hidden.py': hidden_preamble() + hidden_body.strip('\n') + '\n'
    }
    entry = emit(bank, CATEGORY, task_id, title, prompt.strip(),
                 repo_files, {f'{module}.py': ref_code}, hidden)
    ENTRIES.append(entry)
    print(f'  emitted {bank}/{task_id} -> {module} ({theme})')


def build_bank_b():
    add_task('B', 0, 'restock_heap', 'Inventory Restock Priority Queue', r'''
class RestockHeap:
    def __init__(self):
        self._heap = []
        self._pos = {}

    def __len__(self):
        return len(self._heap)

    def __contains__(self, item):
        return item in self._pos

    def _less(self, a, b):
        return (a[0], a[1]) < (b[0], b[1])

    def _swap(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]
        self._pos[self._heap[i][1]] = i
        self._pos[self._heap[j][1]] = j

    def _sift_up(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self._less(self._heap[i], self._heap[parent]):
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, i):
        n = len(self._heap)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            smallest = i
            if left < n and self._less(self._heap[left], self._heap[smallest]):
                smallest = left
            if right < n and self._less(self._heap[right], self._heap[smallest]):
                smallest = right
            if smallest == i:
                break
            self._swap(i, smallest)
            i = smallest

    def add(self, item, priority):
        if item in self._pos:
            raise ValueError(f'duplicate item: {item}')
        self._heap.append([priority, item])
        self._pos[item] = len(self._heap) - 1
        self._sift_up(len(self._heap) - 1)

    def update(self, item, priority):
        if item not in self._pos:
            raise KeyError(item)
        i = self._pos[item]
        self._heap[i][0] = priority
        self._sift_up(i)
        self._sift_down(self._pos[item])

    def remove(self, item):
        if item not in self._pos:
            raise KeyError(item)
        i = self._pos.pop(item)
        last = self._heap.pop()
        if i < len(self._heap):
            self._heap[i] = last
            self._pos[last[1]] = i
            self._sift_up(i)
            self._sift_down(self._pos[last[1]])
        return item

    def peek(self):
        if not self._heap:
            raise IndexError('empty heap')
        return self._heap[0][1], self._heap[0][0]

    def pop(self):
        item, priority = self.peek()
        self.remove(item)
        return item, priority

    def ordered(self):
        return [(item, priority) for priority, item in sorted(self._heap)]
''',
        [("        self._heap[i][0] = priority\n        self._sift_up(i)\n        self._sift_down(self._pos[item])",
          "        self._heap[i][0] = priority\n        self._sift_down(i)")],
        r'''
import unittest
from restock_heap import RestockHeap

class RestockHeapVisibleTests(unittest.TestCase):
    def test_basic_order_and_tie_break(self):
        h = RestockHeap()
        h.add('bolts', 5)
        h.add('nuts', 2)
        h.add('gears', 5)
        self.assertEqual(h.peek(), ('nuts', 2))
        self.assertEqual(h.pop(), ('nuts', 2))
        self.assertEqual(h.pop(), ('bolts', 5))
        self.assertEqual(h.pop(), ('gears', 5))
        with self.assertRaises(IndexError):
            h.pop()

    def test_update_to_more_urgent(self):
        h = RestockHeap()
        h.add('a', 10)
        h.add('b', 4)
        h.add('c', 7)
        h.update('c', 1)
        self.assertEqual(h.peek(), ('c', 1))
        self.assertEqual(h.ordered(), [('c', 1), ('b', 4), ('a', 10)])

    def test_remove_and_errors(self):
        h = RestockHeap()
        h.add('a', 2)
        h.add('b', 1)
        self.assertIn('a', h)
        self.assertEqual(h.remove('a'), 'a')
        self.assertNotIn('a', h)
        with self.assertRaises(KeyError):
            h.remove('a')
        with self.assertRaises(ValueError):
            h.add('b', 3)
        with self.assertRaises(IndexError):
            RestockHeap().peek()
''',
        r'''
from restock_heap import RestockHeap

class RestockHeapHiddenTests(unittest.TestCase):
    def test_randomized_mixed_operations(self):
        import random
        rng = random.Random(1234)
        h = RestockHeap()
        model = {}
        for _ in range(300):
            op = rng.choice(['add', 'add', 'update', 'remove', 'pop'])
            if op == 'add' or not model:
                item = f'i{rng.randrange(25)}'
                if item in model:
                    with self.assertRaises(ValueError):
                        h.add(item, rng.randrange(50))
                else:
                    p = rng.randrange(50)
                    model[item] = p
                    h.add(item, p)
            elif op == 'update':
                item = rng.choice(list(model))
                p = rng.randrange(50)
                model[item] = p
                h.update(item, p)
            elif op == 'remove':
                item = rng.choice(list(model))
                del model[item]
                h.remove(item)
            else:
                exp = sorted((p, k) for k, p in model.items())[0]
                self.assertEqual(h.pop(), (exp[1], exp[0]))
                del model[exp[1]]
            self.assertEqual(len(h), len(model))
            expected_ordered = sorted(((k, p) for k, p in model.items()), key=lambda t: (t[1], t[0]))
            self.assertEqual(h.ordered(), expected_ordered)
            if model:
                exp = sorted((p, k) for k, p in model.items())[0]
                self.assertEqual(h.peek(), (exp[1], exp[0]))

    def test_edges(self):
        h = RestockHeap()
        with self.assertRaises(KeyError):
            h.update('x', 1)
        with self.assertRaises(KeyError):
            h.remove('x')
        h.add('x', 5)
        h.update('x', 20)
        self.assertEqual(h.peek(), ('x', 20))
        h.add('y', 20)
        self.assertEqual(h.pop(), ('x', 20))
        h.update('y', 0)
        self.assertEqual(h.remove('y'), 'y')
        self.assertEqual(len(h), 0)
''',
        r'''
The inventory team needs an indexed priority queue in restock_heap.py so warehouse staff can always pull the most urgent item to restock.

Implement class RestockHeap with this exact contract:
- add(item, priority): insert a new item (item is a string, priority is numeric). Ordering is ascending by (priority, item), so lower priority numbers come first and equal priorities are ordered by item name. A duplicate active item raises ValueError.
- update(item, priority): change an existing item's priority and restore heap order in either direction. Missing item raises KeyError.
- remove(item): remove and return the item. Missing item raises KeyError.
- peek() and pop(): return (item, priority) for the smallest entry; pop also removes it. Empty heap raises IndexError.
- ordered(): return all active (item, priority) pairs in heap order without removing them.
- __len__ returns active count and __contains__ checks active membership.

All error cases must leave the heap valid. Standard library only; tests are deterministic and must run quickly. The visible tests cover basic use; hidden tests check mixed updates/removals, ties, duplicates, and randomized sequences.
''',
    )

    add_task('B', 1, 'icd_trie', 'Clinic Diagnosis Code Trie', r'''
class _TrieNode:
    __slots__ = ('children', 'count')
    def __init__(self):
        self.children = {}
        self.count = 0

class DiagnosisTrie:
    def __init__(self):
        self._root = _TrieNode()
        self._distinct = 0

    def insert(self, code):
        if not isinstance(code, str) or not code:
            raise ValueError('code must be a non-empty string')
        node = self._root
        for ch in code:
            node = node.children.setdefault(ch, _TrieNode())
        if node.count == 0:
            self._distinct += 1
        node.count += 1

    def count(self, code):
        if not isinstance(code, str):
            raise TypeError('code must be a string')
        node = self._root
        for ch in code:
            node = node.children.get(ch)
            if node is None:
                return 0
        return node.count

    def remove(self, code):
        if not isinstance(code, str) or not code:
            raise ValueError('code must be a non-empty string')
        node = self._root
        path = []
        for ch in code:
            nxt = node.children.get(ch)
            if nxt is None:
                raise KeyError(code)
            path.append((node, ch))
            node = nxt
        if node.count == 0:
            raise KeyError(code)
        node.count -= 1
        if node.count == 0:
            self._distinct -= 1
            while path:
                parent, ch = path.pop()
                child = parent.children[ch]
                if child.count == 0 and not child.children:
                    del parent.children[ch]
                else:
                    break

    def _collect(self, node, prefix, out):
        if node.count:
            out.append((prefix, node.count))
        for ch in sorted(node.children):
            self._collect(node.children[ch], prefix + ch, out)

    def suggest(self, prefix, limit=None):
        if not isinstance(prefix, str):
            raise TypeError('prefix must be a string')
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError('limit must be a positive int or None')
        node = self._root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        out = []
        self._collect(node, prefix, out)
        out.sort(key=lambda pair: (-pair[1], pair[0]))
        if limit is not None:
            out = out[:limit]
        return out

    def prefix_count(self, prefix):
        if not isinstance(prefix, str):
            raise TypeError('prefix must be a string')
        node = self._root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return 0
        total = 0
        stack = [node]
        while stack:
            cur = stack.pop()
            if cur.count:
                total += 1
            stack.extend(cur.children.values())
        return total

    def __len__(self):
        return self._distinct
''',
        [("        out.sort(key=lambda pair: (-pair[1], pair[0]))",
          "        out.sort(key=lambda pair: pair[0])")],
        r'''
import unittest
from icd_trie import DiagnosisTrie

class DiagnosisTrieVisibleTests(unittest.TestCase):
    def test_counts_and_suggest_order(self):
        t = DiagnosisTrie()
        for code in ['A01', 'A01', 'A02', 'A02', 'A02', 'B10']:
            t.insert(code)
        self.assertEqual(t.count('A01'), 2)
        self.assertEqual(t.count('A02'), 3)
        self.assertEqual(t.count('missing'), 0)
        self.assertEqual(t.suggest('A'), [('A02', 3), ('A01', 2)])
        self.assertEqual(t.suggest('A', limit=1), [('A02', 3)])
        self.assertEqual(t.suggest(''), [('A02', 3), ('A01', 2), ('B10', 1)])

    def test_remove_and_prefix_count(self):
        t = DiagnosisTrie()
        t.insert('C01')
        t.insert('C01')
        t.insert('C02')
        self.assertEqual(t.prefix_count('C'), 2)
        t.remove('C01')
        self.assertEqual(t.count('C01'), 1)
        self.assertEqual(len(t), 2)
        t.remove('C01')
        self.assertEqual(t.prefix_count('C'), 1)
        self.assertEqual(len(t), 1)
        t.remove('C02')
        self.assertEqual(t.suggest('C'), [])
        self.assertEqual(len(t), 0)

    def test_errors(self):
        t = DiagnosisTrie()
        with self.assertRaises(ValueError):
            t.insert('')
        with self.assertRaises(KeyError):
            t.remove('NOPE')
        with self.assertRaises(ValueError):
            t.suggest('A', limit=0)
''',
        r'''
from icd_trie import DiagnosisTrie

class DiagnosisTrieHiddenTests(unittest.TestCase):
    def test_prefix_collection_and_ties(self):
        t = DiagnosisTrie()
        for code in ['AB1', 'AB2', 'AB2', 'ABC', 'ABC', 'ABD', 'ABD', 'B1']:
            t.insert(code)
        self.assertEqual(t.prefix_count('AB'), 4)
        self.assertEqual(t.prefix_count('A'), 4)
        self.assertEqual(t.prefix_count('Z'), 0)
        self.assertEqual(t.suggest('AB'), [('AB2', 2), ('ABC', 2), ('ABD', 2), ('AB1', 1)])
        self.assertEqual(t.suggest('AB', limit=2), [('AB2', 2), ('ABC', 2)])
        self.assertEqual(t.suggest('AB1'), [('AB1', 1)])

    def test_remove_keeps_shared_prefixes(self):
        t = DiagnosisTrie()
        t.insert('X1')
        t.insert('X1')
        t.insert('X2')
        t.remove('X1')
        self.assertEqual(t.suggest('X'), [('X1', 1), ('X2', 1)])
        t.remove('X1')
        t.remove('X2')
        self.assertEqual(len(t), 0)
        with self.assertRaises(KeyError):
            t.remove('X1')
        with self.assertRaises(TypeError):
            t.count(5)
        with self.assertRaises(TypeError):
            t.suggest(5)

    def test_duplicate_removal_and_reinsert(self):
        t = DiagnosisTrie()
        t.insert('Q')
        for _ in range(4):
            t.insert('QQ')
        self.assertEqual(t.prefix_count('Q'), 2)
        for _ in range(4):
            t.remove('QQ')
        self.assertEqual(t.suggest('Q'), [('Q', 1)])
        t.insert('QQ')
        self.assertEqual(t.suggest('Q'), [('Q', 1), ('QQ', 1)])
        self.assertEqual(len(t), 2)
''',
        r'''
The clinic indexes diagnosis codes in icd_trie.py for prefix lookup and frequency ranking.

Implement class DiagnosisTrie:
- insert(code): add one occurrence of a non-empty string code (exact case preserved, no trimming). Empty/non-string raises ValueError. Duplicate inserts increment the terminal count of that code.
- count(code) -> int: terminal count, or 0 if absent. Non-string raises TypeError.
- remove(code): decrement terminal count; delete the code entirely when it reaches 0 and prune dead trie nodes. Removing an absent/empty-exhausted code raises KeyError; empty/non-string raises ValueError.
- suggest(prefix, limit=None): return list of (code, count) for codes starting with prefix, sorted by descending count then ascending code. limit must be None or a positive int (ValueError otherwise); non-string prefix raises TypeError. An unknown prefix returns []. Empty prefix returns all codes.
- prefix_count(prefix): number of distinct codes starting with prefix (0 if none); non-string raises TypeError.
- __len__ is the number of distinct active codes.

The module must use only the standard library. Visible tests check core behavior; hidden tests exercise shared prefixes, ties, repeated removal, reinsertion, and argument validation.
''',
    )

    add_task('B', 2, 'shelf_fenwick', 'Library Shelf Fenwick Tree', r'''
class ShelfFenwick:
    def __init__(self, values):
        self._values = list(values)
        if any(v < 0 for v in self._values):
            raise ValueError('values must be non-negative')
        self._n = len(self._values)
        self._tree = [0] * (self._n + 1)
        for i, value in enumerate(self._values, 1):
            self._tree[i] += value
            j = i + (i & -i)
            if j <= self._n:
                self._tree[j] += self._tree[i]

    def __len__(self):
        return self._n

    def total(self):
        return self.prefix_sum(self._n)

    def add(self, index, delta):
        if type(index) is not int or index < 0 or index >= self._n:
            raise IndexError('index out of range')
        new_value = self._values[index] + delta
        if new_value < 0:
            raise ValueError('shelf count cannot become negative')
        self._values[index] = new_value
        i = index + 1
        while i <= self._n:
            self._tree[i] += delta
            i += i & -i

    def prefix_sum(self, end):
        if type(end) is not int or end < 0 or end > self._n:
            raise IndexError('end out of range')
        result = 0
        i = end
        while i > 0:
            result += self._tree[i]
            i -= i & -i
        return result

    def range_sum(self, left, right):
        if type(left) is not int or type(right) is not int:
            raise TypeError('bounds must be ints')
        if left < 0 or right > self._n:
            raise IndexError('bounds out of range')
        if left > right:
            raise ValueError('left > right')
        return self.prefix_sum(right) - self.prefix_sum(left)

    def kth(self, target):
        total = self.total()
        if target < 0 or target >= total:
            raise ValueError('target out of range')
        index = 0
        bit = 1 << (self._n.bit_length() - 1) if self._n else 0
        remaining = target
        while bit:
            nxt = index + bit
            if nxt <= self._n and self._tree[nxt] <= remaining:
                index = nxt
                remaining -= self._tree[nxt]
            bit >>= 1
        return index
''',
        [("            i -= i & -i", "            i -= 1")],
        r'''
import unittest
from shelf_fenwick import ShelfFenwick

class ShelfFenwickVisibleTests(unittest.TestCase):
    def test_prefix_range_and_total(self):
        f = ShelfFenwick([3, 1, 4, 1, 5])
        self.assertEqual(len(f), 5)
        self.assertEqual(f.total(), 14)
        self.assertEqual(f.prefix_sum(0), 0)
        self.assertEqual(f.prefix_sum(3), 8)
        self.assertEqual(f.range_sum(1, 4), 6)

    def test_add_and_kth(self):
        f = ShelfFenwick([2, 0, 3])
        f.add(1, 4)
        self.assertEqual(f.total(), 9)
        self.assertEqual(f.prefix_sum(2), 6)
        self.assertEqual([f.kth(t) for t in range(9)], [0, 0, 1, 1, 1, 1, 2, 2, 2])
        with self.assertRaises(ValueError):
            f.add(0, -3)
        self.assertEqual(f.prefix_sum(3), 9)

    def test_errors(self):
        f = ShelfFenwick([1, 2])
        with self.assertRaises(IndexError):
            f.prefix_sum(3)
        with self.assertRaises(ValueError):
            f.kth(3)
        with self.assertRaises(ValueError):
            f.range_sum(2, 1)
''',
        r'''
from shelf_fenwick import ShelfFenwick

class ShelfFenwickHiddenTests(unittest.TestCase):
    def test_randomized_updates_and_queries(self):
        import random
        rng = random.Random(77)
        values = [rng.randrange(6) for _ in range(40)]
        f = ShelfFenwick(values)
        for _ in range(250):
            if rng.random() < 0.55:
                i = rng.randrange(len(values))
                delta = rng.randrange(-3, 6)
                if values[i] + delta < 0:
                    with self.assertRaises(ValueError):
                        f.add(i, delta)
                else:
                    values[i] += delta
                    f.add(i, delta)
            else:
                left = rng.randrange(len(values) + 1)
                right = rng.randrange(left, len(values) + 1)
                self.assertEqual(f.range_sum(left, right), sum(values[left:right]))
                self.assertEqual(f.prefix_sum(right), sum(values[:right]))
        total = sum(values)
        for target in range(total):
            acc = 0
            expected = None
            for i, v in enumerate(values):
                acc += v
                if acc > target:
                    expected = i
                    break
            self.assertEqual(f.kth(target), expected)

    def test_empty_and_edges(self):
        f = ShelfFenwick([])
        self.assertEqual(f.total(), 0)
        self.assertEqual(f.prefix_sum(0), 0)
        self.assertEqual(f.range_sum(0, 0), 0)
        with self.assertRaises(ValueError):
            f.kth(0)
        with self.assertRaises(IndexError):
            f.add(0, 1)
        with self.assertRaises(IndexError):
            f.prefix_sum(-1)
        with self.assertRaises(ValueError):
            ShelfFenwick([1, -1])
''',
        r'''
The library inventory app tracks copies on each shelf with shelf_fenwick.py, using a Fenwick tree for fast prefix/range sums and order-statistic lookup.

Implement class ShelfFenwick:
- __init__(values): copy the iterable of non-negative numbers into a 0-indexed shelf array; any negative initial value raises ValueError. Empty input is allowed.
- __len__ returns shelf count; total() returns the sum of all shelves.
- add(index, delta): add delta to a 0-based position. Out-of-range/non-int index raises IndexError. If the resulting value would be negative raise ValueError and leave the structure unchanged.
- prefix_sum(end): sum of values[0:end] for 0 <= end <= n; invalid end raises IndexError.
- range_sum(left, right): sum of values[left:right] for 0 <= left <= right <= n. Inverted bounds raise ValueError; out-of-bounds raise IndexError; non-int bounds raise TypeError.
- kth(target): for 0 <= target < total(), return the 0-based index whose cumulative block contains target (smallest i with prefix_sum(i+1) > target). Otherwise raise ValueError.

Use only the standard library. Visible tests cover basics; hidden tests use randomized updates, order statistics, validation, and empty input.
''',
    )

    add_task('B', 3, 'service_gaps', 'Transit Service Gap Finder', r'''
def merge_intervals(intervals):
    cleaned = []
    for item in intervals:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError('each interval must be a (start, end) pair')
        start, end = item
        if end < start:
            raise ValueError('interval end must be >= start')
        if end > start:
            cleaned.append((start, end))
    if not cleaned:
        return []
    cleaned.sort()
    merged = [[cleaned[0][0], cleaned[0][1]]]
    for start, end in cleaned[1:]:
        if start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def free_gaps(intervals, day_start, day_end):
    if day_end <= day_start:
        raise ValueError('day_end must be greater than day_start')
    merged = merge_intervals(intervals)
    clipped = []
    for start, end in merged:
        cs = max(start, day_start)
        ce = min(end, day_end)
        if ce > cs:
            if clipped and cs <= clipped[-1][1]:
                clipped[-1] = (clipped[-1][0], max(clipped[-1][1], ce))
            else:
                clipped.append((cs, ce))
    gaps = []
    cursor = day_start
    for start, end in clipped:
        if start > cursor:
            gaps.append((cursor, start))
        if end > cursor:
            cursor = end
    if cursor < day_end:
        gaps.append((cursor, day_end))
    return gaps


def first_gap(intervals, day_start, day_end, duration):
    if duration <= 0:
        raise ValueError('duration must be positive')
    for start, end in free_gaps(intervals, day_start, day_end):
        if end - start >= duration:
            return (start, end)
    return None
''',
        [("        if start <= merged[-1][1]:", "        if start < merged[-1][1]:")],
        r'''
import unittest
from service_gaps import merge_intervals, free_gaps, first_gap

class ServiceGapsVisibleTests(unittest.TestCase):
    def test_merge_overlapping_and_adjacent(self):
        self.assertEqual(merge_intervals([]), [])
        self.assertEqual(
            merge_intervals([(540, 600), (600, 660), (650, 700), (720, 720), (800, 900)]),
            [(540, 700), (800, 900)],
        )

    def test_free_gaps_clips_to_day(self):
        intervals = [(0, 30), (100, 200), (300, 500)]
        self.assertEqual(free_gaps(intervals, 60, 400), [(60, 100), (200, 300)])
        self.assertEqual(free_gaps([], 60, 120), [(60, 120)])
        self.assertEqual(free_gaps([(0, 500)], 60, 120), [])

    def test_first_gap(self):
        intervals = [(0, 30), (50, 90)]
        self.assertEqual(first_gap(intervals, 0, 120, 20), (30, 50))
        self.assertEqual(first_gap(intervals, 0, 120, 21), (90, 120))
        self.assertIsNone(first_gap(intervals, 0, 120, 31))
        with self.assertRaises(ValueError):
            first_gap(intervals, 0, 120, 0)
''',
        r'''
from service_gaps import merge_intervals, free_gaps, first_gap

class ServiceGapsHiddenTests(unittest.TestCase):
    def test_merge_containment_unsorted_and_adjacent(self):
        self.assertEqual(
            merge_intervals([(30, 40), (10, 50), (50, 60), (70, 80), (75, 90)]),
            [(10, 60), (70, 90)],
        )
        with self.assertRaises(ValueError):
            merge_intervals([(5, 2)])
        with self.assertRaises(ValueError):
            merge_intervals([(1, 2, 3)])

    def test_gaps_boundaries_and_validation(self):
        self.assertEqual(free_gaps([(0, 10), (10, 20)], 0, 30), [(20, 30)])
        self.assertEqual(free_gaps([(5, 25)], 0, 20), [(0, 5)])
        self.assertEqual(free_gaps([(-10, 5), (15, 25)], 0, 20), [(5, 15)])
        with self.assertRaises(ValueError):
            free_gaps([], 10, 10)
        with self.assertRaises(ValueError):
            free_gaps([], 20, 10)

    def test_first_gap_exact_duration_and_order(self):
        intervals = [(10, 20), (25, 40)]
        self.assertEqual(first_gap(intervals, 0, 60, 10), (0, 10))
        self.assertEqual(first_gap(intervals, 0, 60, 11), (40, 60))
        self.assertEqual(first_gap(intervals, 0, 60, 5), (0, 10))
        self.assertIsNone(first_gap(intervals, 0, 60, 21))
        with self.assertRaises(ValueError):
            merge_intervals([(5, 2)])
''',
        r'''
Transit planners need a timetable utility in service_gaps.py that merges service windows and finds uncovered gaps within an operating day. Intervals are half-open numeric ranges (start, end), so touching intervals [a,b) and [b,c) have no gap and must merge.

Implement three functions:
- merge_intervals(intervals): validate each entry is a 2-item tuple/list with end >= start (ValueError otherwise), ignore empty intervals (end == start), sort, and merge overlapping or adjacent intervals. Return a sorted list of (start, end) tuples. Repeated/contained intervals collapse correctly.
- free_gaps(intervals, day_start, day_end): require day_end > day_start (ValueError). Clip merged service intervals to [day_start, day_end) and return sorted non-empty (start, end) gaps not covered by service. Service intervals extending outside the day are clipped, not treated as errors. No intervals yields one gap covering the whole day.
- first_gap(intervals, day_start, day_end, duration): duration must be positive (ValueError). Return the earliest gap tuple whose length is at least duration, or None. The full gap tuple is returned, not just its start.

Use only the standard library. Visible tests cover normal cases; hidden tests cover unsorted/contained intervals, adjacency, clipping, exact durations, and validation.
''',
    )

    add_task('B', 4, 'grid_union', 'Energy Grid Union-Find', r'''
class GridUnion:
    def __init__(self, n):
        if type(n) is not int or n < 0:
            raise ValueError('n must be a non-negative int')
        self._n = n
        self._parent = list(range(n))
        self._size = [1] * n

    def _check(self, x):
        if type(x) is not int or x < 0 or x >= self._n:
            raise IndexError('node out of range')

    def find(self, x):
        self._check(x)
        root = x
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[x] != x:
            nxt = self._parent[x]
            self._parent[x] = root
            x = nxt
        return root

    def union(self, a, b):
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return False
        if self._size[ra] < self._size[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        self._size[ra] += self._size[rb]
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)

    def size(self, x):
        return self._size[self.find(x)]

    def component_count(self):
        return sum(1 for i in range(self._n) if self._parent[i] == i)

    def components(self):
        groups = {}
        for i in range(self._n):
            groups.setdefault(self.find(i), []).append(i)
        return sorted((sorted(members) for members in groups.values()), key=lambda g: g[0])
''',
        [("        self._size[ra] += self._size[rb]", "        self._size[ra] = self._size[rb]")],
        r'''
import unittest
from grid_union import GridUnion

class GridUnionVisibleTests(unittest.TestCase):
    def test_union_and_sizes(self):
        g = GridUnion(5)
        self.assertEqual(g.component_count(), 5)
        self.assertTrue(g.union(0, 1))
        self.assertTrue(g.union(2, 3))
        self.assertFalse(g.union(1, 0))
        self.assertEqual(g.size(1), 2)
        self.assertEqual(g.size(3), 2)
        self.assertTrue(g.union(1, 3))
        self.assertEqual(g.size(0), 4)
        self.assertEqual(g.size(5 - 1), 1)
        self.assertTrue(g.connected(0, 3))
        self.assertFalse(g.connected(0, 4))

    def test_components(self):
        g = GridUnion(6)
        g.union(4, 5)
        g.union(0, 5)
        g.union(2, 3)
        self.assertEqual(g.components(), [[0, 4, 5], [1], [2, 3]])
        self.assertEqual(g.component_count(), 3)

    def test_errors(self):
        with self.assertRaises(ValueError):
            GridUnion(-1)
        g = GridUnion(2)
        with self.assertRaises(IndexError):
            g.find(2)
        with self.assertRaises(IndexError):
            g.union(0, -1)
''',
        r'''
from grid_union import GridUnion

class GridUnionHiddenTests(unittest.TestCase):
    def test_randomized_union_vs_sets(self):
        import random
        rng = random.Random(2026)
        n = 30
        g = GridUnion(n)
        sets = [{i} for i in range(n)]
        for _ in range(200):
            a = rng.randrange(n)
            b = rng.randrange(n)
            merged = g.union(a, b)
            sa = next(s for s in sets if a in s)
            sb = next(s for s in sets if b in s)
            if sa is sb:
                self.assertFalse(merged)
            else:
                self.assertTrue(merged)
                sa.update(sb)
                sets = [s for s in sets if s is not sb]
            self.assertEqual(g.connected(a, b), True)
            self.assertEqual(g.size(a), len(sa))
            self.assertEqual(g.component_count(), len(sets))
        expected = sorted((sorted(s) for s in sets), key=lambda s: s[0])
        self.assertEqual(g.components(), expected)

    def test_empty_and_singletons(self):
        g = GridUnion(0)
        self.assertEqual(g.components(), [])
        self.assertEqual(g.component_count(), 0)
        with self.assertRaises(IndexError):
            g.find(0)
        h = GridUnion(3)
        self.assertEqual(h.components(), [[0], [1], [2]])
        self.assertEqual(h.size(2), 1)
        with self.assertRaises(IndexError):
            h.size(3)
''',
        r'''
The energy team models substations and interconnectors with a disjoint-set structure in grid_union.py.

Implement class GridUnion:
- __init__(n): create nodes 0..n-1. A non-int or negative n raises ValueError. n == 0 is valid.
- find(x): return representative root, using path compression. Non-int/out-of-range x raises IndexError.
- union(a, b): merge components and return True if two different components were merged, False if already connected. Maintain accurate component sizes; path compression and union by size are expected.
- connected(a, b): bool indicating same component.
- size(x): size of x's component. Invalid x raises IndexError.
- component_count(): number of current components.
- components(): list of sorted member lists, sorted by each component's smallest member.

Use only the standard library. Visible tests check basic union/size/merge behavior; hidden tests compare randomized unions/components against a set model, including n == 0 and invalid nodes.
''',
    )

    add_task('B', 5, 'quality_segtree', 'Factory Quality Segment Tree', r'''
class QualitySegTree:
    def __init__(self, values):
        vals = list(values)
        if not vals:
            raise ValueError('values must be non-empty')
        self._n = len(vals)
        size = 1
        while size < self._n:
            size *= 2
        self._size = size
        inf = float('inf')
        self._min = [inf] * (2 * size)
        self._max = [float('-inf')] * (2 * size)
        for i, value in enumerate(vals):
            self._min[size + i] = value
            self._max[size + i] = value
        for p in range(size - 1, 0, -1):
            self._min[p] = min(self._min[2 * p], self._min[2 * p + 1])
            self._max[p] = max(self._max[2 * p], self._max[2 * p + 1])

    def __len__(self):
        return self._n

    def _check_range(self, left, right):
        if type(left) is not int or type(right) is not int:
            raise TypeError('bounds must be ints')
        if left < 0 or right > self._n:
            raise IndexError('bounds out of range')
        if left >= right:
            raise ValueError('empty range')

    def set(self, index, value):
        if type(index) is not int or index < 0 or index >= self._n:
            raise IndexError('index out of range')
        p = self._size + index
        self._min[p] = value
        self._max[p] = value
        p //= 2
        while p:
            self._min[p] = min(self._min[2 * p], self._min[2 * p + 1])
            self._max[p] = max(self._max[2 * p], self._max[2 * p + 1])
            p //= 2

    def range_min(self, left, right):
        self._check_range(left, right)
        l = left + self._size
        r = right + self._size
        result = float('inf')
        while l < r:
            if l & 1:
                result = min(result, self._min[l])
                l += 1
            if r & 1:
                r -= 1
                result = min(result, self._min[r])
            l //= 2
            r //= 2
        return result

    def range_max(self, left, right):
        self._check_range(left, right)
        l = left + self._size
        r = right + self._size
        result = float('-inf')
        while l < r:
            if l & 1:
                result = max(result, self._max[l])
                l += 1
            if r & 1:
                r -= 1
                result = max(result, self._max[r])
            l //= 2
            r //= 2
        return result

    def first_below(self, start, threshold):
        if type(start) is not int or start < 0 or start > self._n:
            raise IndexError('start out of range')
        if start == self._n:
            return -1
        def search(node, nl, nr):
            if nr <= start or self._min[node] >= threshold:
                return -1
            if nr - nl == 1:
                return nl if nl < self._n else -1
            mid = (nl + nr) // 2
            found = search(node * 2, nl, mid)
            if found != -1:
                return found
            return search(node * 2 + 1, mid, nr)
        return search(1, 0, self._size)
''',
        [("        self._max[p] = value",
          "        self._max[p] = self._max[p]")],
        r'''
import unittest
from quality_segtree import QualitySegTree

class QualitySegTreeVisibleTests(unittest.TestCase):
    def test_queries(self):
        t = QualitySegTree([7, 3, 9, 2, 5])
        self.assertEqual(len(t), 5)
        self.assertEqual(t.range_min(0, 5), 2)
        self.assertEqual(t.range_max(0, 5), 9)
        self.assertEqual(t.range_min(1, 3), 3)
        self.assertEqual(t.range_max(2, 4), 9)

    def test_set_updates_both_trees(self):
        t = QualitySegTree([1, 2, 3, 4])
        t.set(3, 10)
        self.assertEqual(t.range_max(0, 4), 10)
        self.assertEqual(t.range_min(2, 4), 3)
        t.set(2, -4)
        self.assertEqual(t.range_min(0, 4), -4)
        self.assertEqual(t.range_max(1, 2), 2)

    def test_first_below(self):
        t = QualitySegTree([6, 4, 8, 3, 9])
        self.assertEqual(t.first_below(0, 5), 1)
        self.assertEqual(t.first_below(2, 5), 3)
        self.assertEqual(t.first_below(4, 5), -1)
        with self.assertRaises(ValueError):
            t.range_min(2, 2)
''',
        r'''
from quality_segtree import QualitySegTree

class QualitySegTreeHiddenTests(unittest.TestCase):
    def test_randomized_updates_and_queries(self):
        import random
        rng = random.Random(404)
        vals = [rng.randrange(-10, 20) for _ in range(33)]
        t = QualitySegTree(vals)
        for _ in range(220):
            if rng.random() < 0.5:
                i = rng.randrange(len(vals))
                v = rng.randrange(-10, 20)
                vals[i] = v
                t.set(i, v)
            else:
                left = rng.randrange(len(vals))
                right = rng.randrange(left + 1, len(vals) + 1)
                self.assertEqual(t.range_min(left, right), min(vals[left:right]))
                self.assertEqual(t.range_max(left, right), max(vals[left:right]))
            threshold = rng.randrange(-12, 22)
            start = rng.randrange(len(vals) + 1)
            expected = next((i for i in range(start, len(vals)) if vals[i] < threshold), -1)
            self.assertEqual(t.first_below(start, threshold), expected)

    def test_errors_and_padding(self):
        with self.assertRaises(ValueError):
            QualitySegTree([])
        t = QualitySegTree([5])
        self.assertEqual(t.range_min(0, 1), 5)
        self.assertEqual(t.range_max(0, 1), 5)
        self.assertEqual(t.first_below(1, 10), -1)
        with self.assertRaises(IndexError):
            t.range_min(-1, 1)
        with self.assertRaises(IndexError):
            t.range_max(0, 2)
        with self.assertRaises(IndexError):
            t.set(1, 3)
        with self.assertRaises(IndexError):
            t.first_below(2, 1)
''',
        r'''
The factory quality system stores per-batch measurements in quality_segtree.py and needs fast range extremes with point updates.

Implement class QualitySegTree:
- __init__(values): non-empty iterable of numeric measurements; empty raises ValueError.
- set(index, value): replace one 0-based measurement; non-int/out-of-range index raises IndexError. Both min and max aggregates must stay correct.
- range_min(left, right) and range_max(left, right): inclusive-left, exclusive-right [left, right) queries. Bounds may touch the end (right == n) but must satisfy 0 <= left < right <= n. Out-of-bounds raises IndexError, empty or inverted (left >= right) raises ValueError, non-int bounds raise TypeError.
- first_below(start, threshold): return the smallest index >= start whose value is strictly less than threshold, or -1 if none. start may equal n (returns -1); start outside 0..n raises IndexError.
- __len__ returns the number of logical measurements.

Use only the standard library. Visible tests cover basic queries and updates; hidden tests use randomized point updates/queries, first_below, padding edges, and validation.
''',
    )

    add_task('B', 6, 'score_ring', 'School Score Ring Buffer', r'''
class ScoreRing:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive int')
        self._cap = capacity
        self._buf = [None] * capacity
        self._start = 0
        self._count = 0

    @property
    def capacity(self):
        return self._cap

    def __len__(self):
        return self._count

    def push(self, score):
        evicted = None
        if self._count < self._cap:
            idx = (self._start + self._count) % self._cap
            self._buf[idx] = score
            self._count += 1
        else:
            evicted = self._buf[self._start]
            self._buf[self._start] = score
            self._start = (self._start + 1) % self._cap
        return evicted

    def to_list(self):
        return [self._buf[(self._start + i) % self._cap] for i in range(self._count)]

    def average(self):
        if self._count == 0:
            raise IndexError('empty ring')
        return sum(self.to_list()) / self._count

    def min(self):
        if self._count == 0:
            raise IndexError('empty ring')
        return min(self.to_list())

    def max(self):
        if self._count == 0:
            raise IndexError('empty ring')
        return max(self.to_list())

    def last(self, k):
        if type(k) is not int or k < 0:
            raise ValueError('k must be a non-negative int')
        if k == 0:
            return []
        values = self.to_list()
        return values[-k:]
''',
        [("        return [self._buf[(self._start + i) % self._cap] for i in range(self._count)]",
          "        return [self._buf[(self._start + i) % self._cap] for i in range(self._cap)]")],
        r'''
import unittest
from score_ring import ScoreRing

class ScoreRingVisibleTests(unittest.TestCase):
    def test_partial_fill_and_stats(self):
        r = ScoreRing(4)
        self.assertEqual(r.capacity, 4)
        self.assertEqual(len(r), 0)
        for score in [10, 20, 30]:
            self.assertIsNone(r.push(score))
        self.assertEqual(len(r), 3)
        self.assertEqual(r.to_list(), [10, 20, 30])
        self.assertEqual(r.average(), 20.0)
        self.assertEqual(r.min(), 10)
        self.assertEqual(r.max(), 30)
        self.assertEqual(r.last(2), [20, 30])

    def test_overwrite_oldest(self):
        r = ScoreRing(3)
        self.assertIsNone(r.push(1))
        self.assertIsNone(r.push(2))
        self.assertIsNone(r.push(3))
        self.assertEqual(r.push(4), 1)
        self.assertEqual(r.push(5), 2)
        self.assertEqual(r.to_list(), [3, 4, 5])
        self.assertEqual(r.min(), 3)
        self.assertEqual(r.max(), 5)
        self.assertEqual(r.last(10), [3, 4, 5])

    def test_errors(self):
        with self.assertRaises(ValueError):
            ScoreRing(0)
        r = ScoreRing(2)
        with self.assertRaises(IndexError):
            r.average()
        with self.assertRaises(IndexError):
            r.min()
        with self.assertRaises(ValueError):
            r.last(-1)
''',
        r'''
from score_ring import ScoreRing

class ScoreRingHiddenTests(unittest.TestCase):
    def test_randomized_overwrites(self):
        import random
        rng = random.Random(99)
        for cap in (1, 2, 5, 8):
            r = ScoreRing(cap)
            model = []
            for _ in range(120):
                value = rng.randrange(-20, 40)
                if len(model) < cap:
                    self.assertIsNone(r.push(value))
                    model.append(value)
                else:
                    old = model.pop(0)
                    model.append(value)
                    self.assertEqual(r.push(value), old)
                self.assertEqual(r.to_list(), model)
                self.assertEqual(len(r), len(model))
                self.assertEqual(r.average(), sum(model) / len(model))
                self.assertEqual(r.min(), min(model))
                self.assertEqual(r.max(), max(model))
                k = rng.randrange(0, len(model) + 3)
                self.assertEqual(r.last(k), model[-k:] if k else [])

    def test_capacity_one_and_errors(self):
        r = ScoreRing(1)
        self.assertIsNone(r.push(7))
        self.assertEqual(r.push(-2), 7)
        self.assertEqual(r.to_list(), [-2])
        self.assertEqual(r.last(0), [])
        with self.assertRaises(ValueError):
            ScoreRing(True)
        with self.assertRaises(IndexError):
            ScoreRing(2).max()
''',
        r'''
The school assessment tool keeps the most recent exam scores in a fixed-size circular buffer in score_ring.py.

Implement class ScoreRing:
- __init__(capacity): positive int capacity (>= 1, bool rejected) else ValueError.
- property capacity exposes the configured capacity; __len__ returns the number of stored scores.
- push(score): append score. While not full return None; once at capacity, overwrite the oldest score and return the evicted value.
- to_list(): chronological list from oldest to newest (never includes padding/None).
- average(), min(), max(): statistics over the currently stored scores; each raises IndexError when the ring is empty. average() returns a float.
- last(k): chronological list of the last min(k, len) scores; k must be a non-negative int (ValueError otherwise), k == 0 returns [].

Use only the standard library. Visible tests check partial fill, wraparound, and errors; hidden tests use randomized pushes/wraparound, capacity 1, and validation.
''',
    )

    add_task('B', 7, 'lru_cache', 'Banking LRU Cache', r'''
_MISSING = object()


class LRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive int')
        self._capacity = capacity
        self._items = {}

    @property
    def capacity(self):
        return self._capacity

    def __len__(self):
        return len(self._items)

    def __contains__(self, key):
        return key in self._items

    def get(self, key):
        if key not in self._items:
            raise KeyError(key)
        value = self._items.pop(key)
        self._items[key] = value
        return value

    def peek(self, key):
        if key not in self._items:
            raise KeyError(key)
        return self._items[key]

    def put(self, key, value):
        if key in self._items:
            self._items.pop(key)
        self._items[key] = value
        if len(self._items) > self._capacity:
            oldest = next(iter(self._items))
            del self._items[oldest]

    def delete(self, key):
        if key in self._items:
            del self._items[key]
            return True
        return False

    def keys(self):
        return list(reversed(list(self._items.keys())))
''',
        [("        value = self._items.pop(key)\n        self._items[key] = value\n        return value",
          "        value = self._items[key]\n        return value")],
        r'''
import unittest
from lru_cache import LRUCache

class LRUCacheVisibleTests(unittest.TestCase):
    def test_get_refreshes_recency(self):
        c = LRUCache(2)
        c.put('acct', 100)
        c.put('loan', 200)
        self.assertEqual(c.get('acct'), 100)
        c.put('card', 300)
        self.assertIn('acct', c)
        self.assertIn('card', c)
        self.assertNotIn('loan', c)
        self.assertEqual(c.keys(), ['card', 'acct'])

    def test_peek_does_not_refresh(self):
        c = LRUCache(2)
        c.put('a', 1)
        c.put('b', 2)
        self.assertEqual(c.peek('a'), 1)
        c.put('c', 3)
        self.assertNotIn('a', c)
        self.assertEqual(c.get('b'), 2)
        self.assertEqual(c.get('c'), 3)

    def test_update_delete_and_errors(self):
        c = LRUCache(2)
        c.put('a', 1)
        c.put('b', 2)
        c.put('a', 9)
        self.assertEqual(c.keys(), ['a', 'b'])
        self.assertTrue(c.delete('b'))
        self.assertFalse(c.delete('b'))
        with self.assertRaises(KeyError):
            c.get('missing')
        with self.assertRaises(KeyError):
            c.peek('missing')
        with self.assertRaises(ValueError):
            LRUCache(0)
''',
        r'''
from lru_cache import LRUCache

class LRUCacheHiddenTests(unittest.TestCase):
    def test_randomized_reference_model(self):
        import random
        rng = random.Random(314)
        cap = 4
        c = LRUCache(cap)
        order = []
        data = {}
        for _ in range(400):
            op = rng.choice(['put', 'put', 'get', 'peek', 'delete', 'keys'])
            key = rng.choice('abcdefgh')
            if op == 'put':
                val = rng.randrange(100)
                c.put(key, val)
                if key in order:
                    order.remove(key)
                order.append(key)
                data[key] = val
                if len(order) > cap:
                    old = order.pop(0)
                    del data[old]
            elif op == 'get':
                if key in data:
                    self.assertEqual(c.get(key), data[key])
                    order.remove(key)
                    order.append(key)
                else:
                    with self.assertRaises(KeyError):
                        c.get(key)
            elif op == 'peek':
                if key in data:
                    self.assertEqual(c.peek(key), data[key])
                else:
                    with self.assertRaises(KeyError):
                        c.peek(key)
            elif op == 'delete':
                self.assertEqual(c.delete(key), key in data)
                if key in data:
                    del data[key]
                    order.remove(key)
            else:
                self.assertEqual(c.keys(), list(reversed(order)))
            self.assertEqual(len(c), len(data))

    def test_capacity_one(self):
        c = LRUCache(1)
        c.put('x', None)
        self.assertIsNone(c.get('x'))
        c.put('y', 2)
        self.assertNotIn('x', c)
        self.assertEqual(c.get('y'), 2)
        with self.assertRaises(ValueError):
            LRUCache(True)
''',
        r'''
The banking portal needs an in-memory least-recently-used cache in lru_cache.py for recent account lookups.

Implement class LRUCache:
- __init__(capacity): capacity must be a positive int (bool rejected), otherwise ValueError.
- capacity property; __len__ returns current entry count; __contains__ checks key membership.
- get(key): return stored value and mark that key most-recently-used; missing key raises KeyError. Stored values may be None.
- peek(key): return stored value without changing recency; missing key raises KeyError.
- put(key, value): insert or update. Updating an existing key makes it most-recently-used. If insertion exceeds capacity, evict the least-recently-used key. Values can be None.
- delete(key): remove if present and return True, else False.
- keys(): return keys from most-recently-used to least-recently-used.

Use only the standard library. Visible tests cover basic recency and peek; hidden tests run a randomized model with puts/gets/peeks/deletes and capacity 1.
''',
    )

def build_bank_c():
    add_task('C', 0, 'load_window', 'Logistics Sliding Window Extremes', r'''
from collections import deque


def _window_extreme(values, k, want_max):
    if type(k) is not int or k <= 0:
        raise ValueError('k must be a positive int')
    vals = list(values)
    n = len(vals)
    if k > n:
        return []
    dq = deque()
    out = []
    for i, value in enumerate(vals):
        if want_max:
            while dq and vals[dq[-1]] <= value:
                dq.pop()
        else:
            while dq and vals[dq[-1]] >= value:
                dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(vals[dq[0]])
    return out


def window_max(values, k):
    return _window_extreme(values, k, True)


def window_min(values, k):
    return _window_extreme(values, k, False)
''',
        [("        if dq[0] <= i - k:", "        if dq[0] < i - k:")],
        r'''
import unittest
from load_window import window_max, window_min

class LoadWindowVisibleTests(unittest.TestCase):
    def test_window_max(self):
        self.assertEqual(window_max([5, 1, 2, 8, 3], 2), [5, 2, 8, 8])
        self.assertEqual(window_max([4, 4, 2, 4], 3), [4, 4])
        self.assertEqual(window_max([1, 2, 3], 5), [])

    def test_window_min(self):
        self.assertEqual(window_min([5, 1, 2, 8, 3], 2), [1, 1, 2, 3])
        self.assertEqual(window_min([-1, -5, 2, -5], 3), [-5, -5])

    def test_errors_and_k_one(self):
        self.assertEqual(window_max([3, 1, 2], 1), [3, 1, 2])
        with self.assertRaises(ValueError):
            window_max([1, 2], 0)
        with self.assertRaises(ValueError):
            window_min([1, 2], -1)
''',
        r'''
from load_window import window_max, window_min

class LoadWindowHiddenTests(unittest.TestCase):
    def test_randomized_against_naive(self):
        import random
        rng = random.Random(515)
        for n in range(1, 25):
            for _ in range(8):
                vals = [rng.randrange(-15, 15) for _ in range(n)]
                k = rng.randrange(1, n + 4)
                exp_max = [] if k > n else [max(vals[i:i + k]) for i in range(n - k + 1)]
                exp_min = [] if k > n else [min(vals[i:i + k]) for i in range(n - k + 1)]
                self.assertEqual(window_max(vals, k), exp_max)
                self.assertEqual(window_min(vals, k), exp_min)

    def test_empty_duplicates_and_validation(self):
        self.assertEqual(window_max([], 1), [])
        self.assertEqual(window_min([], 3), [])
        self.assertEqual(window_max([7, 7, 7, 7], 4), [7])
        self.assertEqual(window_min([2, 1, 1, 2], 3), [1, 1])
        with self.assertRaises(ValueError):
            window_max([1], True)
        with self.assertRaises(ValueError):
            window_min([1], 1.5)
''',
        r'''
The logistics team monitors package weights with load_window.py and needs sliding-window maximum and minimum values.

Implement two functions using an O(n) monotonic-deque approach (or any correct standard-library implementation):
- window_max(values, k): return a list containing the maximum of every contiguous window of length k, in order from left to right. Consume values as an iterable once.
- window_min(values, k): same for the minimum.

Contract details:
- k must be a positive int (bool is rejected); otherwise raise ValueError.
- If k is greater than the number of values (including empty input), return [].
- Duplicate values, negatives, k == 1, and k == len(values) must all work.
- Values may be any mutually comparable numbers; do not mutate the input.

Use only the standard library. Visible tests cover small cases; hidden tests compare randomized inputs against a naive implementation and check validation/edges.
''',
    )

    add_task('C', 1, 'bed_heap', 'Hospital Bed Priority Queue', r'''
import heapq


class BedQueue:
    def __init__(self):
        self._heap = []
        self._active = {}
        self._seq = 0

    def __len__(self):
        return len(self._active)

    def __contains__(self, patient):
        return patient in self._active

    def schedule(self, patient, priority):
        if patient in self._active:
            raise ValueError(f'patient already scheduled: {patient}')
        seq = self._seq
        self._seq += 1
        self._active[patient] = (seq, priority)
        heapq.heappush(self._heap, (priority, seq, patient))

    def cancel(self, patient):
        if patient not in self._active:
            return False
        del self._active[patient]
        return True

    def _clean(self):
        while self._heap:
            priority, seq, patient = self._heap[0]
            record = self._active.get(patient)
            if record is not None and record[0] == seq:
                return
            heapq.heappop(self._heap)

    def peek(self):
        self._clean()
        if not self._heap:
            raise IndexError('no scheduled patients')
        priority, seq, patient = self._heap[0]
        return patient, priority

    def pop(self):
        self._clean()
        if not self._heap:
            raise IndexError('no scheduled patients')
        priority, seq, patient = heapq.heappop(self._heap)
        del self._active[patient]
        return patient, priority

    def ordered(self):
        rows = sorted((priority, seq, patient)
                      for patient, (seq, priority) in self._active.items())
        return [(patient, priority) for priority, seq, patient in rows]
''',
        [("            if record is not None and record[0] == seq:",
          "            if record is not None:")],
        r'''
import unittest
from bed_heap import BedQueue

class BedQueueVisibleTests(unittest.TestCase):
    def test_priority_and_insertion_tie_break(self):
        q = BedQueue()
        q.schedule('p1', 5)
        q.schedule('p2', 1)
        q.schedule('p3', 1)
        self.assertEqual(len(q), 3)
        self.assertIn('p2', q)
        self.assertEqual(q.ordered(), [('p2', 1), ('p3', 1), ('p1', 5)])
        self.assertEqual(q.peek(), ('p2', 1))
        self.assertEqual(q.pop(), ('p2', 1))
        self.assertEqual(q.pop(), ('p3', 1))
        self.assertEqual(q.pop(), ('p1', 5))

    def test_cancel_and_reschedule(self):
        q = BedQueue()
        q.schedule('p1', 1)
        q.schedule('p2', 5)
        self.assertTrue(q.cancel('p1'))
        self.assertFalse(q.cancel('p1'))
        self.assertEqual(q.peek(), ('p2', 5))
        self.assertTrue(q.cancel('p2'))
        q.schedule('p2', 9)
        self.assertEqual(q.peek(), ('p2', 9))
        self.assertEqual(q.pop(), ('p2', 9))
        with self.assertRaises(IndexError):
            q.pop()

    def test_errors(self):
        q = BedQueue()
        q.schedule('a', 1)
        with self.assertRaises(ValueError):
            q.schedule('a', 2)
        with self.assertRaises(IndexError):
            BedQueue().peek()
''',
        r'''
from bed_heap import BedQueue

class BedQueueHiddenTests(unittest.TestCase):
    def test_randomized_schedule_cancel_pop(self):
        import random
        rng = random.Random(808)
        q = BedQueue()
        active = {}
        seq = 0
        stale = {}
        for _ in range(350):
            op = rng.choice(['schedule', 'schedule', 'cancel', 'pop', 'peek', 'ordered'])
            patient = f'p{rng.randrange(12)}'
            if op == 'schedule':
                if patient in active:
                    with self.assertRaises(ValueError):
                        q.schedule(patient, rng.randrange(10))
                else:
                    priority = rng.randrange(10)
                    active[patient] = (priority, seq)
                    seq += 1
                    q.schedule(patient, priority)
            elif op == 'cancel':
                self.assertEqual(q.cancel(patient), patient in active)
                active.pop(patient, None)
            elif op == 'pop':
                if active:
                    exp = min(((p, s, k) for k, (p, s) in active.items()))
                    self.assertEqual(q.pop(), (exp[2], exp[0]))
                    del active[exp[2]]
                else:
                    with self.assertRaises(IndexError):
                        q.pop()
            elif op == 'peek':
                if active:
                    exp = min(((p, s, k) for k, (p, s) in active.items()))
                    self.assertEqual(q.peek(), (exp[2], exp[0]))
                else:
                    with self.assertRaises(IndexError):
                        q.peek()
            else:
                expected = [(k, p) for p, s, k in sorted((p, s, k) for k, (p, s) in active.items())]
                self.assertEqual(q.ordered(), expected)
            self.assertEqual(len(q), len(active))

    def test_stale_entries_after_repeated_reschedules(self):
        q = BedQueue()
        q.schedule('x', 1)
        q.cancel('x')
        q.schedule('x', 7)
        q.cancel('x')
        q.schedule('x', 3)
        q.schedule('y', 4)
        self.assertEqual(q.peek(), ('x', 3))
        self.assertEqual(q.pop(), ('x', 3))
        self.assertEqual(q.pop(), ('y', 4))
        self.assertEqual(len(q), 0)
''',
        r'''
The hospital admissions desk uses bed_heap.py to prioritize patients waiting for beds.

Implement class BedQueue:
- schedule(patient, priority): add a patient with numeric priority (lower number is more urgent). Equal priorities are served first-come-first-scheduled. Scheduling a patient who is currently active raises ValueError.
- cancel(patient): cancel an active schedule and return True; return False if the patient is not active. Cancellation may be lazy internally but cancelled entries must never be returned by peek/pop/ordered.
- peek() and pop(): return (patient, priority) for the next patient, or raise IndexError if empty. pop removes the patient.
- ordered(): return all active (patient, priority) pairs in service order without removing them.
- __len__ returns active count; __contains__ checks active membership.
- A patient may be rescheduled after cancellation; all stale heap entries for earlier schedules must be ignored.

Use only the standard library. Visible tests cover ordering and rescheduling; hidden tests run a randomized model with cancellations, reschedules, stale entries, and validation.
''',
    )

    add_task('C', 2, 'versioned_array', 'Museum Versioned Array', r'''
class VersionedArray:
    def __init__(self, values):
        self._versions = [list(values)]

    @property
    def latest(self):
        return len(self._versions) - 1

    def _check_version(self, version):
        if type(version) is not int or version < 0 or version >= len(self._versions):
            raise IndexError('version out of range')

    def _check_index(self, index):
        if type(index) is not int or index < 0 or index >= len(self._versions[0]):
            raise IndexError('index out of range')

    def set(self, index, value):
        self._check_index(index)
        prev = list(self._versions[-1])
        prev[index] = value
        self._versions.append(prev)
        return self.latest

    def get(self, version, index):
        self._check_version(version)
        self._check_index(index)
        return self._versions[version][index]

    def range_sum(self, version, left, right):
        self._check_version(version)
        n = len(self._versions[0])
        if type(left) is not int or type(right) is not int:
            raise TypeError('bounds must be ints')
        if left < 0 or right > n:
            raise IndexError('bounds out of range')
        if left > right:
            raise ValueError('left > right')
        return sum(self._versions[version][left:right])
''',
        [("        prev = list(self._versions[-1])\n        prev[index] = value\n        self._versions.append(prev)",
          "        prev = self._versions[-1]\n        prev[index] = value\n        self._versions.append(list(prev))")],
        r'''
import unittest
from versioned_array import VersionedArray

class VersionedArrayVisibleTests(unittest.TestCase):
    def test_initial_and_versions(self):
        v = VersionedArray([10, 20, 30])
        self.assertEqual(v.latest, 0)
        self.assertEqual(v.get(0, 1), 20)
        self.assertEqual(v.range_sum(0, 0, 3), 60)
        v1 = v.set(1, 5)
        self.assertEqual(v1, 1)
        self.assertEqual(v.get(1, 1), 5)
        self.assertEqual(v.get(0, 1), 20)
        self.assertEqual(v.range_sum(0, 0, 3), 60)
        self.assertEqual(v.range_sum(1, 0, 3), 45)

    def test_multiple_branches_from_history(self):
        v = VersionedArray([1, 2, 3])
        v1 = v.set(0, 9)
        v2 = v.set(2, 10)
        self.assertEqual(v.get(v1, 2), 3)
        self.assertEqual(v.get(v2, 2), 10)
        self.assertEqual(v.get(v2, 0), 9)
        self.assertEqual(v.latest, v2)

    def test_errors(self):
        v = VersionedArray([1, 2])
        with self.assertRaises(IndexError):
            v.set(2, 0)
        with self.assertRaises(IndexError):
            v.get(1, 0)
        with self.assertRaises(ValueError):
            v.range_sum(0, 2, 1)
        with self.assertRaises(IndexError):
            v.range_sum(0, 0, 3)
''',
        r'''
from versioned_array import VersionedArray

class VersionedArrayHiddenTests(unittest.TestCase):
    def test_snapshots_are_isolated(self):
        v = VersionedArray([0, 0, 0, 0])
        versions = [[0, 0, 0, 0]]
        for i, value in enumerate([5, -2, 8, 1, 4, -7, 3]):
            idx = i % 4
            ver = v.set(idx, value)
            self.assertEqual(ver, i + 1)
            last = list(versions[-1])
            last[idx] = value
            versions.append(last)
        for ver, expected in enumerate(versions):
            self.assertEqual([v.get(ver, i) for i in range(4)], expected)
            self.assertEqual(v.range_sum(ver, 1, 4), sum(expected[1:4]))
        with self.assertRaises(IndexError):
            v.get(99, 0)
        with self.assertRaises(IndexError):
            v.get(0, 1.5)
        with self.assertRaises(IndexError):
            v.set(0.5, 1)

    def test_empty_array(self):
        v = VersionedArray([])
        self.assertEqual(v.latest, 0)
        self.assertEqual(v.range_sum(0, 0, 0), 0)
        with self.assertRaises(IndexError):
            v.set(0, 1)
        with self.assertRaises(IndexError):
            v.get(-1, 0)
''',
        r'''
The museum conservation database uses versioned_array.py to keep immutable inspection snapshots of artifact measurement arrays.

Implement class VersionedArray:
- __init__(values): store version 0 as a copy of the iterable (empty array allowed).
- latest property: integer id of the newest version (starts at 0).
- set(index, value): create a new version by replacing one 0-based element of the latest version and return the new version id. Older versions must remain completely unchanged. Out-of-range/non-int index raises IndexError.
- get(version, index): return the element at that version and index. Invalid version or index raises IndexError; non-int types raise IndexError (version/index checks).
- range_sum(version, left, right): sum of [left, right) for that version. Non-int bounds raise TypeError; out-of-bounds raises IndexError; left > right raises ValueError.

Versions are sequential ints starting at 0 and never removed. Use only the standard library. Visible tests cover basic snapshots; hidden tests verify isolation across many versions, empty arrays, and validation.
''',
    )

    add_task('C', 3, 'rail_dijkstra', 'Railway Shortest Route Planner', r'''
import heapq


class RailGraph:
    def __init__(self):
        self._adj = {}

    def add_station(self, name):
        self._adj.setdefault(name, {})

    def add_edge(self, u, v, weight, bidirectional=False):
        if u == v:
            raise ValueError('self edges are not allowed')
        if weight <= 0:
            raise ValueError('weight must be positive')
        self.add_station(u)
        self.add_station(v)
        if v in self._adj[u]:
            raise ValueError(f'duplicate edge: {u}->{v}')
        if bidirectional and u in self._adj[v]:
            raise ValueError(f'duplicate edge: {v}->{u}')
        self._adj[u][v] = weight
        if bidirectional:
            self._adj[v][u] = weight

    def _best(self, source):
        if source not in self._adj:
            raise KeyError(source)
        best = {source: (0, (source,))}
        heap = [(0, (source,), source)]
        while heap:
            cost, path, node = heapq.heappop(heap)
            if best.get(node) != (cost, path):
                continue
            for nxt, weight in self._adj[node].items():
                new_cost = cost + weight
                new_path = path + (nxt,)
                old = best.get(nxt)
                if old is None or (new_cost, new_path) < old:
                    best[nxt] = (new_cost, new_path)
                    heapq.heappush(heap, (new_cost, new_path, nxt))
        return best

    def shortest_path(self, source, target):
        if target not in self._adj:
            raise KeyError(target)
        best = self._best(source)
        if target not in best:
            return None
        cost, path = best[target]
        return cost, list(path)

    def distances(self, source):
        best = self._best(source)
        return {node: cost for node, (cost, path) in best.items()}
''',
        [("                if old is None or (new_cost, new_path) < old:",
          "                if old is None or new_cost < old[0]:")],
        r'''
import unittest
from rail_dijkstra import RailGraph

class RailGraphVisibleTests(unittest.TestCase):
    def test_shortest_path_and_unreachable(self):
        g = RailGraph()
        g.add_edge('A', 'B', 2)
        g.add_edge('B', 'C', 3)
        g.add_edge('A', 'C', 10)
        g.add_station('Z')
        self.assertEqual(g.shortest_path('A', 'C'), (5, ['A', 'B', 'C']))
        self.assertEqual(g.shortest_path('A', 'A'), (0, ['A']))
        self.assertIsNone(g.shortest_path('A', 'Z'))
        self.assertEqual(g.distances('A'), {'A': 0, 'B': 2, 'C': 5})

    def test_lexicographic_tie_break(self):
        g = RailGraph()
        g.add_edge('S', 'B', 1)
        g.add_edge('B', 'T', 3)
        g.add_edge('S', 'A', 2)
        g.add_edge('A', 'T', 2)
        self.assertEqual(g.shortest_path('S', 'T'), (4, ['S', 'A', 'T']))

    def test_errors(self):
        g = RailGraph()
        g.add_edge('A', 'B', 1, bidirectional=True)
        self.assertEqual(g.shortest_path('B', 'A'), (1, ['B', 'A']))
        with self.assertRaises(ValueError):
            g.add_edge('A', 'A', 1)
        with self.assertRaises(ValueError):
            g.add_edge('A', 'C', 0)
        with self.assertRaises(ValueError):
            g.add_edge('A', 'B', 1)
        with self.assertRaises(KeyError):
            g.shortest_path('X', 'A')
''',
        r'''
from rail_dijkstra import RailGraph

class RailGraphHiddenTests(unittest.TestCase):
    def test_multiple_equal_cost_routes(self):
        g = RailGraph()
        for u, v, w in [
            ('S', 'C', 1), ('C', 'T', 6),
            ('S', 'B', 2), ('B', 'T', 5),
            ('S', 'A', 3), ('A', 'T', 4),
            ('A', 'X', 1), ('X', 'T', 0),
        ]:
            if w == 0:
                with self.assertRaises(ValueError):
                    g.add_edge(u, v, w)
            else:
                g.add_edge(u, v, w)
        self.assertEqual(g.shortest_path('S', 'T'), (7, ['S', 'A', 'T']))
        self.assertEqual(g.distances('S'), {'S': 0, 'A': 3, 'B': 2, 'C': 1, 'T': 7, 'X': 4})

    def test_bidirectional_and_isolated(self):
        g = RailGraph()
        g.add_edge('n1', 'n2', 4, bidirectional=True)
        g.add_edge('n2', 'n3', 1, bidirectional=True)
        g.add_station('island')
        self.assertEqual(g.shortest_path('n3', 'n1'), (5, ['n3', 'n2', 'n1']))
        self.assertIsNone(g.shortest_path('n1', 'island'))
        with self.assertRaises(KeyError):
            g.distances('missing')
        with self.assertRaises(ValueError):
            g.add_edge('n1', 'n4', -2)
        with self.assertRaises(ValueError):
            g.add_edge('n2', 'n1', 1, bidirectional=True)
        self.assertEqual(g.shortest_path('n1', 'n3'), (5, ['n1', 'n2', 'n3']))

    def test_same_source_target(self):
        g = RailGraph()
        g.add_station('only')
        self.assertEqual(g.shortest_path('only', 'only'), (0, ['only']))
        self.assertEqual(g.distances('only'), {'only': 0})
''',
        r'''
The railway planning engine in rail_dijkstra.py models a directed weighted graph of stations and tracks.

Implement class RailGraph:
- add_station(name): create an isolated station if not present; idempotent.
- add_edge(u, v, weight, bidirectional=False): add a directed edge u->v (and v->u if bidirectional). u == v raises ValueError; weight <= 0 raises ValueError; duplicate edge in either required direction raises ValueError without partially adding the edge. Stations are auto-created.
- shortest_path(source, target): return (total_cost, path_list) for the minimum-cost route. If multiple routes have equal cost, choose the lexicographically smallest sequence of station names. If target is unreachable return None. If source == target (and stations exist) return (0, [source]). Missing source/target raises KeyError.
- distances(source): dict mapping every reachable station (including source with 0) to its minimum cost; missing source raises KeyError.
- All weights are positive numbers.

Use only the standard library. Visible tests cover basic routing and a tie; hidden tests exercise multiple equal-cost routes, bidirectional edges, isolated stations, atomic duplicate rejection, and validation.
''',
    )

    add_task('C', 4, 'solar_rmq', 'Solar Output Sparse Table', r'''
class SparseTableRMQ:
    def __init__(self, values):
        self._values = list(values)
        if not self._values:
            raise ValueError('values must be non-empty')
        n = len(self._values)
        self._logs = [0] * (n + 1)
        for i in range(2, n + 1):
            self._logs[i] = self._logs[i // 2] + 1
        levels = self._logs[n] + 1
        self._min = [[0] * n for _ in range(levels)]
        self._max = [[0] * n for _ in range(levels)]
        self._min[0] = list(self._values)
        self._max[0] = list(self._values)
        j = 1
        while (1 << j) <= n:
            half = 1 << (j - 1)
            count = n - (1 << j) + 1
            prev_min = self._min[j - 1]
            prev_max = self._max[j - 1]
            cur_min = self._min[j]
            cur_max = self._max[j]
            for i in range(count):
                cur_min[i] = min(prev_min[i], prev_min[i + half])
                cur_max[i] = max(prev_max[i], prev_max[i + half])
            j += 1

    def __len__(self):
        return len(self._values)

    def query(self, left, right):
        n = len(self._values)
        if type(left) is not int or type(right) is not int:
            raise TypeError('indices must be ints')
        if left < 0 or right < 0 or left >= n or right >= n:
            raise IndexError('index out of range')
        if left > right:
            raise ValueError('left > right')
        length = right - left + 1
        j = self._logs[length]
        span = 1 << j
        lo = min(self._min[j][left], self._min[j][right - span + 1])
        hi = max(self._max[j][left], self._max[j][right - span + 1])
        return lo, hi
''',
        [("        lo = min(self._min[j][left], self._min[j][right - span + 1])\n        hi = max(self._max[j][left], self._max[j][right - span + 1])",
          "        lo = min(self._min[j][left], self._min[j][right - span])\n        hi = max(self._max[j][left], self._max[j][right - span])")],
        r'''
import unittest
from solar_rmq import SparseTableRMQ

class SparseTableRMQVisibleTests(unittest.TestCase):
    def test_queries(self):
        st = SparseTableRMQ([5, 1, 7, 3, 9, 2])
        self.assertEqual(len(st), 6)
        self.assertEqual(st.query(0, 5), (1, 9))
        self.assertEqual(st.query(0, 3), (1, 7))
        self.assertEqual(st.query(2, 4), (3, 9))
        self.assertEqual(st.query(4, 4), (9, 9))

    def test_negatives_and_duplicates(self):
        st = SparseTableRMQ([-2, -2, 4, 0])
        self.assertEqual(st.query(0, 1), (-2, -2))
        self.assertEqual(st.query(1, 3), (-2, 4))
        self.assertEqual(st.query(2, 3), (0, 4))

    def test_errors(self):
        with self.assertRaises(ValueError):
            SparseTableRMQ([])
        st = SparseTableRMQ([1, 2])
        with self.assertRaises(IndexError):
            st.query(0, 2)
        with self.assertRaises(ValueError):
            st.query(1, 0)
''',
        r'''
from solar_rmq import SparseTableRMQ

class SparseTableRMQHiddenTests(unittest.TestCase):
    def test_randomized_against_naive(self):
        import random
        rng = random.Random(611)
        for n in (1, 2, 3, 4, 5, 8, 13, 17):
            vals = [rng.randrange(-30, 30) for _ in range(n)]
            st = SparseTableRMQ(vals)
            for _ in range(60):
                left = rng.randrange(n)
                right = rng.randrange(left, n)
                segment = vals[left:right + 1]
                self.assertEqual(st.query(left, right), (min(segment), max(segment)))

    def test_validation_and_edges(self):
        st = SparseTableRMQ([42])
        self.assertEqual(st.query(0, 0), (42, 42))
        with self.assertRaises(IndexError):
            st.query(-1, 0)
        with self.assertRaises(IndexError):
            st.query(0, 1)
        with self.assertRaises(TypeError):
            st.query(0.0, 0)
        with self.assertRaises(ValueError):
            SparseTableRMQ([])
''',
        r'''
The solar forecasting service stores daily generation readings in solar_rmq.py and needs fast static range minimum/maximum queries.

Implement class SparseTableRMQ:
- __init__(values): non-empty iterable of numeric readings; empty raises ValueError. Build whatever immutable/static structure you need (a sparse table is ideal).
- __len__ returns the number of readings.
- query(left, right): inclusive index range [left, right]. Return a tuple (minimum, maximum) of values in that range. Non-int indices raise TypeError. Out-of-bounds indices (including negatives or indices >= len) raise IndexError. left > right raises ValueError (check bounds before inversion; inversion after bounds if both in range).
- Single-element and power-of-two ranges must work, as must negatives and duplicate values.

Use only the standard library. Visible tests cover basic ranges; hidden tests compare randomized queries against a naive scan and verify validation/edges.
''',
    )

    add_task('C', 5, 'slot_map', 'Warehouse Open-Addressing Slot Map', r'''
_EMPTY = object()
_DELETED = object()
_MISSING = object()


class SlotMap:
    def __init__(self, capacity=8):
        if type(capacity) is not int or capacity < 2:
            raise ValueError('capacity must be an int >= 2')
        self._capacity = capacity
        self._slots = [_EMPTY] * capacity
        self._size = 0

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.get(key, _MISSING) is not _MISSING

    def _locate(self, key):
        idx = hash(key) % self._capacity
        first_deleted = None
        for _ in range(self._capacity):
            slot = self._slots[idx]
            if slot is _EMPTY:
                return idx, False, first_deleted
            if slot is _DELETED:
                if first_deleted is None:
                    first_deleted = idx
            elif slot[0] == key:
                return idx, True, None
            idx = (idx + 1) % self._capacity
        return idx, False, first_deleted

    def _resize(self):
        old_slots = self._slots
        self._capacity *= 2
        self._slots = [_EMPTY] * self._capacity
        self._size = 0
        for slot in old_slots:
            if slot is not _EMPTY and slot is not _DELETED:
                self.put(slot[0], slot[1])

    def put(self, key, value):
        idx, exists, insert_idx = self._locate(key)
        if exists:
            self._slots[idx] = (key, value)
            return
        if self._size + 1 > self._capacity * 0.7:
            self._resize()
            idx, exists, insert_idx = self._locate(key)
        target = insert_idx if insert_idx is not None else idx
        self._slots[target] = (key, value)
        self._size += 1

    def get(self, key, default=None):
        idx = hash(key) % self._capacity
        for _ in range(self._capacity):
            slot = self._slots[idx]
            if slot is _EMPTY:
                return default
            if slot is not _DELETED and slot[0] == key:
                return slot[1]
            idx = (idx + 1) % self._capacity
        return default

    def delete(self, key):
        idx, exists, _ = self._locate(key)
        if not exists:
            return False
        self._slots[idx] = _DELETED
        self._size -= 1
        return True

    def clear(self):
        self._slots = [_EMPTY] * self._capacity
        self._size = 0

    def items(self):
        return [slot for slot in self._slots
                if slot is not _EMPTY and slot is not _DELETED]
''',
        [("        self._slots[idx] = _DELETED", "        self._slots[idx] = _EMPTY")],
        r'''
import unittest
from slot_map import SlotMap

class SlotMapVisibleTests(unittest.TestCase):
    def test_basic_map_operations(self):
        m = SlotMap(4)
        self.assertEqual(len(m), 0)
        m.put('a', 1)
        m.put('b', 2)
        m.put('a', 3)
        self.assertEqual(len(m), 2)
        self.assertEqual(m.get('a'), 3)
        self.assertEqual(m.get('missing', 99), 99)
        self.assertIn('b', m)
        self.assertTrue(m.delete('b'))
        self.assertFalse(m.delete('b'))
        self.assertNotIn('b', m)
        self.assertEqual(dict(m.items()), {'a': 3})

    def test_collision_after_delete(self):
        m = SlotMap(8)
        m.put(0, 'zero')
        m.put(8, 'eight')
        m.put(16, 'sixteen')
        self.assertTrue(m.delete(0))
        self.assertEqual(m.get(8), 'eight')
        self.assertEqual(m.get(16), 'sixteen')
        self.assertIsNone(m.get(0))

    def test_resize_and_clear(self):
        m = SlotMap(2)
        for i in range(20):
            m.put(i, i * i)
        self.assertEqual(len(m), 20)
        self.assertEqual(m.get(17), 289)
        m.clear()
        self.assertEqual(len(m), 0)
        self.assertIsNone(m.get(17))
        with self.assertRaises(ValueError):
            SlotMap(1)
''',
        r'''
from slot_map import SlotMap

class SlotMapHiddenTests(unittest.TestCase):
    def test_tombstone_chains_and_reuse(self):
        m = SlotMap(8)
        for k in (0, 8, 16, 24):
            m.put(k, str(k))
        self.assertTrue(m.delete(0))
        self.assertTrue(m.delete(8))
        self.assertEqual(m.get(16), '16')
        self.assertEqual(m.get(24), '24')
        m.put(32, '32')
        self.assertEqual(m.get(32), '32')
        self.assertIn(16, m)
        self.assertNotIn(0, m)

    def test_randomized_against_dict(self):
        import random
        rng = random.Random(733)
        m = SlotMap(4)
        model = {}
        for _ in range(500):
            op = rng.choice(['put', 'put', 'get', 'delete', 'contains', 'items'])
            key = f'k{rng.randrange(30)}'
            if op == 'put':
                val = None if rng.random() < 0.1 else rng.randrange(1000)
                m.put(key, val)
                model[key] = val
            elif op == 'get':
                self.assertEqual(m.get(key, 'D'), model.get(key, 'D'))
            elif op == 'delete':
                self.assertEqual(m.delete(key), key in model)
                model.pop(key, None)
            elif op == 'contains':
                self.assertEqual(key in m, key in model)
            else:
                self.assertEqual(dict(m.items()), model)
            self.assertEqual(len(m), len(model))

    def test_none_values_and_validation(self):
        m = SlotMap()
        m.put('none', None)
        self.assertIn('none', m)
        self.assertIsNone(m.get('none', 'fallback'))
        with self.assertRaises(ValueError):
            SlotMap(0)
        self.assertTrue(m.delete('none'))
        self.assertFalse(m.delete('none'))
''',
        r'''
The warehouse inventory service in slot_map.py needs a compact hash map implemented with open addressing and linear probing.

Implement class SlotMap:
- __init__(capacity=8): initial table capacity must be an int >= 2, otherwise ValueError. You may resize internally as entries grow.
- put(key, value): insert or update any hashable key; values may be None. Updating does not change length.
- get(key, default=None): return stored value or default when the key is absent. A stored None must be returned as None, not replaced by default.
- __contains__(key): membership test distinguishing stored None values.
- delete(key): remove key and return True, or return False if absent. Deleting must preserve probing for colliding keys (tombstones or equivalent).
- __len__, clear(), and items(): items returns a list of (key, value) pairs for all live entries in any order.

The structure must survive collisions, deletions followed by lookups/reinserts, and table resizing. Use only the standard library. Visible tests cover basics and an int-key collision; hidden tests stress tombstones, randomized operations against dict, None values, and validation.
''',
    )

    add_task('C', 6, 'course_dag', 'Campus Course Prerequisite DAG', r'''
import heapq


class CourseGraph:
    def __init__(self):
        self._courses = set()
        self._prereqs = {}
        self._dependents = {}

    def add_course(self, name):
        if name in self._courses:
            raise ValueError(f'duplicate course: {name}')
        self._courses.add(name)
        self._prereqs[name] = set()
        self._dependents[name] = set()

    def _require(self, name):
        if name not in self._courses:
            raise KeyError(name)

    def add_prerequisite(self, course, prereq):
        self._require(course)
        self._require(prereq)
        if course == prereq:
            raise ValueError('course cannot require itself')
        if prereq in self._prereqs[course]:
            return
        self._prereqs[course].add(prereq)
        self._dependents[prereq].add(course)

    def topological_order(self):
        indegree = {course: len(self._prereqs[course]) for course in self._courses}
        available = [course for course, degree in indegree.items() if degree == 0]
        heapq.heapify(available)
        order = []
        while available:
            course = heapq.heappop(available)
            order.append(course)
            for nxt in sorted(self._dependents[course]):
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    heapq.heappush(available, nxt)
        if len(order) != len(self._courses):
            raise ValueError('cycle detected')
        return order

    def has_cycle(self):
        try:
            self.topological_order()
            return False
        except ValueError:
            return True
''',
        [("            course = heapq.heappop(available)", "            course = available.pop()")],
        r'''
import unittest
from course_dag import CourseGraph

class CourseGraphVisibleTests(unittest.TestCase):
    def test_lexicographic_topological_order(self):
        g = CourseGraph()
        for name in ['CS3', 'CS2', 'CS1', 'MA1']:
            g.add_course(name)
        g.add_prerequisite('CS3', 'CS1')
        g.add_prerequisite('CS3', 'CS2')
        g.add_prerequisite('CS2', 'MA1')
        g.add_prerequisite('CS1', 'MA1')
        self.assertFalse(g.has_cycle())
        self.assertEqual(g.topological_order(), ['MA1', 'CS1', 'CS2', 'CS3'])

    def test_duplicate_prerequisite_and_errors(self):
        g = CourseGraph()
        g.add_course('A')
        g.add_course('B')
        g.add_prerequisite('B', 'A')
        g.add_prerequisite('B', 'A')
        self.assertEqual(g.topological_order(), ['A', 'B'])
        with self.assertRaises(ValueError):
            g.add_course('A')
        with self.assertRaises(KeyError):
            g.add_prerequisite('B', 'missing')
        with self.assertRaises(ValueError):
            g.add_prerequisite('A', 'A')

    def test_cycle_detection(self):
        g = CourseGraph()
        for name in 'ABC':
            g.add_course(name)
        g.add_prerequisite('A', 'B')
        g.add_prerequisite('B', 'C')
        g.add_prerequisite('C', 'A')
        self.assertTrue(g.has_cycle())
        with self.assertRaises(ValueError):
            g.topological_order()
''',
        r'''
from course_dag import CourseGraph

class CourseGraphHiddenTests(unittest.TestCase):
    def test_independent_chains_and_greedy_order(self):
        g = CourseGraph()
        for name in ['Z', 'A', 'M', 'B', 'C', 'D']:
            g.add_course(name)
        g.add_prerequisite('M', 'Z')
        g.add_prerequisite('M', 'A')
        g.add_prerequisite('D', 'C')
        g.add_prerequisite('C', 'B')
        self.assertEqual(g.topological_order(), ['A', 'B', 'C', 'D', 'Z', 'M'])

    def test_validity_and_partial_cycle(self):
        g = CourseGraph()
        for name in ['a', 'b', 'c', 'd', 'e', 'f']:
            g.add_course(name)
        for course, prereq in [('b', 'a'), ('c', 'a'), ('d', 'b'), ('e', 'c'), ('f', 'd'), ('f', 'e')]:
            g.add_prerequisite(course, prereq)
        order = g.topological_order()
        self.assertEqual(sorted(order), ['a', 'b', 'c', 'd', 'e', 'f'])
        pos = {name: i for i, name in enumerate(order)}
        for course, prereq in [('b', 'a'), ('c', 'a'), ('d', 'b'), ('e', 'c'), ('f', 'd'), ('f', 'e')]:
            self.assertLess(pos[prereq], pos[course])
        g.add_prerequisite('a', 'f')
        self.assertTrue(g.has_cycle())
        with self.assertRaises(ValueError):
            g.topological_order()
        with self.assertRaises(KeyError):
            g.add_prerequisite('zzz', 'a')

    def test_empty_graph(self):
        g = CourseGraph()
        self.assertEqual(g.topological_order(), [])
        self.assertFalse(g.has_cycle())
''',
        r'''
The campus curriculum planner in course_dag.py manages course prerequisites and produces a deterministic study order.

Implement class CourseGraph:
- add_course(name): add a new course; duplicate name raises ValueError. Names are comparable strings.
- add_prerequisite(course, prereq): record that prereq must be completed before course. Both courses must exist (missing raises KeyError). course == prereq raises ValueError. Adding the same prerequisite twice is idempotent.
- topological_order(): return a list of all courses where every prerequisite appears before its dependent. Among all currently available courses (indegree zero), always choose the lexicographically smallest name next. If a cycle exists (including a partial cycle), raise ValueError.
- has_cycle(): return True if the graph contains a cycle, else False. An empty graph is valid and returns [].

Use only the standard library. Visible tests cover order and cycles; hidden tests verify greedy ordering, validity on chains, partial cycles, duplicates, and empty graphs.
''',
    )

    add_task('C', 7, 'ttl_lru', 'Insurance TTL LRU Cache', r'''
class TTLLRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive int')
        self._capacity = capacity
        self._items = {}

    def _expired(self, now, expires):
        return now >= expires

    def put(self, key, value, now, ttl):
        if type(ttl) is bool or ttl <= 0:
            raise ValueError('ttl must be positive')
        self.purge_expired(now)
        if key in self._items:
            del self._items[key]
        self._items[key] = (value, now + ttl)
        while len(self._items) > self._capacity:
            oldest = next(iter(self._items))
            del self._items[oldest]

    def get(self, key, now):
        if key not in self._items:
            raise KeyError(key)
        value, expires = self._items.pop(key)
        if self._expired(now, expires):
            raise KeyError(key)
        self._items[key] = (value, expires)
        return value

    def peek(self, key, now):
        if key not in self._items:
            raise KeyError(key)
        value, expires = self._items[key]
        if self._expired(now, expires):
            del self._items[key]
            raise KeyError(key)
        return value

    def purge_expired(self, now):
        expired = [k for k, (_, exp) in self._items.items() if self._expired(now, exp)]
        for key in expired:
            del self._items[key]
        return len(expired)

    def delete(self, key):
        if key in self._items:
            del self._items[key]
            return True
        return False

    def keys(self, now):
        self.purge_expired(now)
        return list(reversed(list(self._items.keys())))
''',
        [("        return now >= expires", "        return now > expires")],
        r'''
import unittest
from ttl_lru import TTLLRUCache

class TTLLRUCacheVisibleTests(unittest.TestCase):
    def test_recency_and_capacity(self):
        c = TTLLRUCache(2)
        c.put('a', 1, 0, 100)
        c.put('b', 2, 1, 100)
        self.assertEqual(c.get('a', 2), 1)
        c.put('c', 3, 3, 100)
        self.assertEqual(c.keys(4), ['c', 'a'])
        with self.assertRaises(KeyError):
            c.get('b', 4)

    def test_expiration_boundary_and_peek(self):
        c = TTLLRUCache(2)
        c.put('a', 10, 0, 5)
        c.put('b', 20, 0, 10)
        self.assertEqual(c.peek('a', 4), 10)
        with self.assertRaises(KeyError):
            c.get('a', 5)
        self.assertEqual(c.peek('b', 9), 20)
        self.assertEqual(c.keys(10), [])

    def test_purge_delete_and_errors(self):
        c = TTLLRUCache(2)
        c.put('a', 1, 0, 5)
        c.put('b', 2, 0, 10)
        self.assertEqual(c.purge_expired(5), 1)
        self.assertTrue(c.delete('b'))
        self.assertFalse(c.delete('b'))
        with self.assertRaises(ValueError):
            c.put('x', 1, 0, 0)
        with self.assertRaises(ValueError):
            TTLLRUCache(0)
''',
        r'''
from ttl_lru import TTLLRUCache

class TTLLRUCacheHiddenTests(unittest.TestCase):
    def test_expiry_interactions_with_recency(self):
        c = TTLLRUCache(3)
        c.put('a', 1, 0, 5)
        c.put('b', 2, 1, 20)
        c.put('c', 3, 2, 4)
        self.assertEqual(c.keys(5), ['c', 'b'])
        self.assertEqual(c.peek('c', 5), 3)
        with self.assertRaises(KeyError):
            c.peek('c', 6)
        self.assertEqual(c.purge_expired(30), 1)
        self.assertEqual(c.keys(30), [])

    def test_update_refreshes_ttl_and_order(self):
        c = TTLLRUCache(2)
        c.put('a', 'v1', 0, 10)
        c.put('b', 'v2', 1, 10)
        c.put('a', 'v3', 4, 3)
        self.assertEqual(c.keys(4), ['a', 'b'])
        self.assertEqual(c.peek('a', 6), 'v3')
        with self.assertRaises(KeyError):
            c.get('a', 7)
        self.assertEqual(c.keys(7), ['b'])

    def test_boundary_put_eviction_and_errors(self):
        c = TTLLRUCache(2)
        c.put('a', 1, 0, 10)
        c.put('b', 2, 10, 10)
        self.assertEqual(c.keys(10), ['b'])
        c.put('c', 3, 10, 5)
        self.assertEqual(c.keys(14), ['c', 'b'])
        c.put('d', 4, 14, 5)
        self.assertEqual(c.keys(14), ['d', 'c'])
        with self.assertRaises(ValueError):
            c.put('z', 1, 14, -1)
        with self.assertRaises(KeyError):
            c.get('nope', 14)
        with self.assertRaises(ValueError):
            c.put('z', 1, 14, True)
''',
        r'''
The insurance claims portal uses ttl_lru.py for a capacity-bounded cache whose entries expire after a time-to-live. Time is passed explicitly to every operation as `now` so behavior is completely deterministic.

Implement class TTLLRUCache:
- __init__(capacity): positive int capacity (bool rejected), else ValueError.
- An entry inserted at time now with ttl lives until expires_at = now + ttl. It is expired once `now >= expires_at` (the boundary is expired).
- put(key, value, now, ttl): ttl must be a positive number (ValueError otherwise). First purge all expired entries at `now`. If key exists, remove it and reinsert (refreshing value, expiry, and recency). Insert at most-recently-used position, then while over capacity evict the least-recently-used entry.
- get(key, now): missing or expired key raises KeyError and removes the expired entry if present. Live entry becomes most-recently-used and its value is returned. Stored values may be None.
- peek(key, now): same missing/expired/removal behavior as get but does NOT change recency.
- purge_expired(now): remove all entries expired at now and return the count removed.
- delete(key): remove if present and return True, else False.
- keys(now): purge expired entries at now, then return live keys from most-recently-used to least-recently-used.

Use only the standard library. Visible tests cover recency, boundaries, and purge; hidden tests exercise interleaved expiry/recency, TTL refresh, boundary eviction, None values, and validation.
''',
    )

def build_bank_d():
    add_task('D', 0, 'price_multiset', 'Retail Price Multiset', r'''
import bisect


class PriceMultiset:
    def __init__(self, values=()):
        self._items = sorted(values)

    def __len__(self):
        return len(self._items)

    def add(self, value):
        bisect.insort(self._items, value)

    def discard(self, value):
        i = bisect.bisect_left(self._items, value)
        if i < len(self._items) and self._items[i] == value:
            del self._items[i]
            return True
        return False

    def count(self, value):
        lo = bisect.bisect_left(self._items, value)
        hi = bisect.bisect_right(self._items, value)
        return hi - lo

    def rank(self, value):
        return bisect.bisect_left(self._items, value)

    def kth(self, k):
        if type(k) is not int or k < 0 or k >= len(self._items):
            raise IndexError('k out of range')
        return self._items[k]

    def range_count(self, low, high):
        if low > high:
            return 0
        return bisect.bisect_right(self._items, high) - bisect.bisect_left(self._items, low)

    def to_list(self):
        return list(self._items)
''',
        [("        return bisect.bisect_left(self._items, value)\n\n    def kth",
          "        return bisect.bisect_right(self._items, value)\n\n    def kth")],
        r'''
import unittest
from price_multiset import PriceMultiset

class PriceMultisetVisibleTests(unittest.TestCase):
    def test_counts_rank_and_kth(self):
        m = PriceMultiset([5, 1, 2, 2])
        self.assertEqual(len(m), 4)
        self.assertEqual(m.to_list(), [1, 2, 2, 5])
        self.assertEqual(m.count(2), 2)
        self.assertEqual(m.rank(2), 1)
        self.assertEqual(m.rank(5), 3)
        self.assertEqual([m.kth(i) for i in range(4)], [1, 2, 2, 5])
        self.assertEqual(m.range_count(2, 5), 3)
        self.assertEqual(m.range_count(8, 3), 0)

    def test_add_discard(self):
        m = PriceMultiset()
        m.add(4)
        m.add(4)
        m.add(1)
        self.assertTrue(m.discard(4))
        self.assertEqual(m.count(4), 1)
        self.assertTrue(m.discard(4))
        self.assertFalse(m.discard(4))
        self.assertEqual(m.to_list(), [1])

    def test_errors(self):
        m = PriceMultiset([1, 2])
        with self.assertRaises(IndexError):
            m.kth(-1)
        with self.assertRaises(IndexError):
            m.kth(2)
        with self.assertRaises(IndexError):
            m.kth(1.5)
''',
        r'''
from price_multiset import PriceMultiset

class PriceMultisetHiddenTests(unittest.TestCase):
    def test_randomized_against_sorted_model(self):
        import bisect
        import random
        rng = random.Random(1201)
        m = PriceMultiset()
        model = []
        for _ in range(300):
            op = rng.choice(['add', 'add', 'discard', 'rank', 'count', 'kth', 'range'])
            value = rng.randrange(-10, 15)
            if op == 'add':
                m.add(value)
                bisect.insort(model, value)
            elif op == 'discard':
                expected = value in model
                if expected:
                    model.remove(value)
                self.assertEqual(m.discard(value), expected)
            elif op == 'rank':
                self.assertEqual(m.rank(value), bisect.bisect_left(model, value))
            elif op == 'count':
                self.assertEqual(m.count(value), model.count(value))
            elif op == 'kth':
                if model:
                    k = rng.randrange(len(model))
                    self.assertEqual(m.kth(k), model[k])
            else:
                high = rng.randrange(-10, 15)
                self.assertEqual(m.range_count(value, high),
                                 sum(1 for x in model if value <= x <= high) if value <= high else 0)
            self.assertEqual(len(m), len(model))
            self.assertEqual(m.to_list(), model)

    def test_boundaries_and_copy_isolation(self):
        m = PriceMultiset([3, 3])
        snapshot = m.to_list()
        snapshot.append(99)
        self.assertEqual(m.to_list(), [3, 3])
        self.assertEqual(m.range_count(3, 3), 2)
        self.assertEqual(m.range_count(4, 3), 0)
        self.assertEqual(m.rank(3), 0)
        self.assertEqual(m.rank(4), 2)
        self.assertEqual(m.rank(-5), 0)

    def test_empty_and_errors(self):
        m = PriceMultiset()
        self.assertEqual(m.rank(0), 0)
        self.assertEqual(m.count(0), 0)
        with self.assertRaises(IndexError):
            m.kth(0)
        self.assertFalse(m.discard(0))
''',
        r'''
The retail pricing dashboard needs an ordered multiset in price_multiset.py that supports duplicate prices and order statistics.

Implement class PriceMultiset:
- __init__(values=()): initialize with an iterable of numeric values (duplicates preserved).
- add(value): insert one occurrence.
- discard(value): remove one occurrence if present and return True; otherwise return False.
- count(value): number of occurrences.
- rank(value): number of stored elements strictly less than value.
- kth(k): return the 0-based k-th smallest element; non-int or out-of-range k raises IndexError.
- range_count(low, high): count of elements x with low <= x <= high (inclusive both ends). If low > high return 0.
- to_list(): return a sorted copy (mutating it must not affect the multiset); __len__ returns total count.

Use only the standard library. Visible tests cover duplicates and rank; hidden tests run randomized comparisons against a sorted-list model and check boundaries/copy isolation.
''',
    )

    add_task('D', 1, 'expiry_heap', 'Pharmacy Expiry Lazy Heap', r'''
import heapq


class ExpiryQueue:
    def __init__(self):
        self._heap = []
        self._active = {}

    def __len__(self):
        return len(self._active)

    def __contains__(self, batch):
        return batch in self._active

    def _check_batch(self, batch):
        if not isinstance(batch, str) or not batch:
            raise ValueError('batch must be a non-empty string')

    def add(self, batch, expiry, quantity=1):
        self._check_batch(batch)
        if batch in self._active:
            raise ValueError(f'duplicate batch: {batch}')
        if type(quantity) is not int or quantity < 1:
            raise ValueError('quantity must be a positive int')
        self._active[batch] = [expiry, quantity]
        heapq.heappush(self._heap, (expiry, batch))

    def _clean(self):
        while self._heap:
            expiry, batch = self._heap[0]
            record = self._active.get(batch)
            if record is not None and record[0] == expiry:
                return
            heapq.heappop(self._heap)

    def peek(self):
        self._clean()
        if not self._heap:
            raise IndexError('no active batches')
        expiry, batch = self._heap[0]
        return batch, expiry, self._active[batch][1]

    def pop(self):
        self._clean()
        if not self._heap:
            raise IndexError('no active batches')
        expiry, batch = heapq.heappop(self._heap)
        record = self._active.pop(batch)
        return batch, expiry, record[1]

    def update_expiry(self, batch, new_expiry):
        if batch not in self._active:
            raise KeyError(batch)
        self._active[batch][0] = new_expiry
        heapq.heappush(self._heap, (new_expiry, batch))

    def consume(self, batch, amount=1):
        if batch not in self._active:
            raise KeyError(batch)
        if type(amount) is not int or amount < 1:
            raise ValueError('amount must be a positive int')
        _, quantity = self._active[batch]
        if amount > quantity:
            raise ValueError('amount exceeds available quantity')
        if amount == quantity:
            del self._active[batch]
            return 0
        self._active[batch][1] = quantity - amount
        return quantity - amount

    def remove(self, batch):
        if batch in self._active:
            del self._active[batch]
            return True
        return False
''',
        [("            if record is not None and record[0] == expiry:",
          "            if record is not None:")],
        r'''
import unittest
from expiry_heap import ExpiryQueue

class ExpiryQueueVisibleTests(unittest.TestCase):
    def test_order_and_tie_break(self):
        q = ExpiryQueue()
        q.add('B2', 20, 5)
        q.add('B1', 10, 2)
        q.add('B0', 10, 3)
        self.assertEqual(len(q), 3)
        self.assertIn('B1', q)
        self.assertEqual(q.peek(), ('B0', 10, 3))
        self.assertEqual(q.pop(), ('B0', 10, 3))
        self.assertEqual(q.pop(), ('B1', 10, 2))
        self.assertEqual(q.pop(), ('B2', 20, 5))
        with self.assertRaises(IndexError):
            q.pop()

    def test_update_expiry(self):
        q = ExpiryQueue()
        q.add('x', 30, 4)
        q.add('y', 20, 1)
        q.update_expiry('x', 5)
        self.assertEqual(q.peek(), ('x', 5, 4))
        q.update_expiry('y', 50)
        self.assertEqual(q.pop(), ('x', 5, 4))
        self.assertEqual(q.peek(), ('y', 50, 1))

    def test_consume_remove_and_errors(self):
        q = ExpiryQueue()
        q.add('a', 1, 5)
        self.assertEqual(q.consume('a', 2), 3)
        self.assertEqual(q.consume('a', 3), 0)
        self.assertNotIn('a', q)
        self.assertFalse(q.remove('a'))
        q.add('b', 2, 1)
        self.assertTrue(q.remove('b'))
        with self.assertRaises(ValueError):
            q.add('b', 3, 0)
        with self.assertRaises(ValueError):
            q.add('', 3)
        with self.assertRaises(KeyError):
            q.update_expiry('missing', 1)
        with self.assertRaises(KeyError):
            q.consume('missing', 1)
''',
        r'''
from expiry_heap import ExpiryQueue

class ExpiryQueueHiddenTests(unittest.TestCase):
    def test_randomized_against_model(self):
        import random
        rng = random.Random(1404)
        q = ExpiryQueue()
        active = {}
        for _ in range(350):
            op = rng.choice(['add', 'add', 'update', 'consume', 'remove', 'pop', 'peek'])
            batch = f'b{rng.randrange(14)}'
            if op == 'add':
                if batch in active:
                    with self.assertRaises(ValueError):
                        q.add(batch, rng.randrange(1, 20), 1)
                else:
                    expiry = rng.randrange(1, 20)
                    qty = rng.randrange(1, 6)
                    active[batch] = [expiry, qty]
                    q.add(batch, expiry, qty)
            elif op == 'update':
                if batch in active:
                    expiry = rng.randrange(1, 20)
                    active[batch][0] = expiry
                    q.update_expiry(batch, expiry)
                else:
                    with self.assertRaises(KeyError):
                        q.update_expiry(batch, 1)
            elif op == 'consume':
                if batch in active:
                    amt = rng.randrange(1, active[batch][1] + 2)
                    if amt > active[batch][1]:
                        with self.assertRaises(ValueError):
                            q.consume(batch, amt)
                    else:
                        expected = active[batch][1] - amt
                        self.assertEqual(q.consume(batch, amt), expected)
                        if expected == 0:
                            del active[batch]
                        else:
                            active[batch][1] = expected
                else:
                    with self.assertRaises(KeyError):
                        q.consume(batch, 1)
            elif op == 'remove':
                self.assertEqual(q.remove(batch), batch in active)
                active.pop(batch, None)
            elif op == 'pop':
                if active:
                    exp = min((v[0], k) for k, v in active.items())
                    self.assertEqual(q.pop(), (exp[1], exp[0], active[exp[1]][1]))
                    del active[exp[1]]
                else:
                    with self.assertRaises(IndexError):
                        q.pop()
            else:
                if active:
                    exp = min((v[0], k) for k, v in active.items())
                    self.assertEqual(q.peek(), (exp[1], exp[0], active[exp[1]][1]))
                else:
                    with self.assertRaises(IndexError):
                        q.peek()
            self.assertEqual(len(q), len(active))

    def test_stale_entries_after_updates(self):
        q = ExpiryQueue()
        q.add('a', 5, 1)
        q.add('b', 10, 2)
        q.update_expiry('a', 20)
        q.update_expiry('b', 15)
        q.update_expiry('b', 3)
        self.assertEqual(q.peek(), ('b', 3, 2))
        self.assertEqual(q.pop(), ('b', 3, 2))
        self.assertEqual(q.pop(), ('a', 20, 1))
        with self.assertRaises(IndexError):
            q.peek()
''',
        r'''
The pharmacy stock system tracks batch expiration in expiry_heap.py using a min-heap with lazy invalidation for rescheduled expiries.

Implement class ExpiryQueue:
- Batch ids are non-empty strings; expiry is numeric. Active batches are unique.
- add(batch, expiry, quantity=1): validate non-empty string batch, positive int quantity (ValueError otherwise), and reject duplicate active batch with ValueError. Ordering key is (expiry, batch).
- peek() and pop(): return (batch, expiry, quantity) for the active batch with smallest (expiry, batch). Empty raises IndexError. pop removes the batch.
- update_expiry(batch, new_expiry): change an active batch's expiry and keep heap ordering correct; stale heap entries must be ignored. Missing batch raises KeyError.
- consume(batch, amount=1): remove amount units; missing batch raises KeyError; amount must be positive int and <= available quantity (ValueError otherwise, leaving state unchanged). Return remaining quantity, or 0 when the batch is fully consumed and removed.
- remove(batch): remove active batch and return True, else False. __len__ and __contains__ refer only to active batches.

Use only the standard library. Visible tests cover ordering and updates; hidden tests run a randomized model against the API and stress stale entries from repeated updates.
''',
    )

    add_task('D', 2, 'range_assign', 'Archive Range Assignment Map', r'''
class RangeMap:
    def __init__(self, default=None):
        self._default = default
        self._runs = []

    def _check_bounds(self, start, end):
        if type(start) is not int or type(end) is not int:
            raise ValueError('start and end must be ints')
        if start < 0 or end < start:
            raise ValueError('invalid range bounds')

    def assign(self, start, end, value):
        self._check_bounds(start, end)
        if end == start:
            return
        new_runs = []
        for s, e, v in self._runs:
            if e <= start or s >= end:
                new_runs.append([s, e, v])
            else:
                if s < start:
                    new_runs.append([s, start, v])
                if e > end:
                    new_runs.append([end, e, v])
        if value != self._default:
            new_runs.append([start, end, value])
        new_runs.sort(key=lambda run: run[0])
        merged = []
        for s, e, v in new_runs:
            if merged and merged[-1][2] == v and merged[-1][1] >= s:
                if e > merged[-1][1]:
                    merged[-1][1] = e
            else:
                merged.append([s, e, v])
        self._runs = merged

    def query(self, pos):
        if type(pos) is not int or pos < 0:
            raise ValueError('pos must be a non-negative int')
        for start, end, value in self._runs:
            if start <= pos < end:
                return value
            if start > pos:
                break
        return self._default

    def runs(self):
        return [(s, e, v) for s, e, v in self._runs]

    def clear(self):
        self._runs = []
''',
        [("        if value != self._default:", "        if True:")],
        r'''
import unittest
from range_assign import RangeMap

class RangeMapVisibleTests(unittest.TestCase):
    def test_assign_query_and_split(self):
        m = RangeMap('none')
        m.assign(0, 10, 'A')
        self.assertEqual(m.query(0), 'A')
        self.assertEqual(m.query(9), 'A')
        self.assertEqual(m.query(10), 'none')
        m.assign(3, 5, 'B')
        self.assertEqual(m.runs(), [(0, 3, 'A'), (3, 5, 'B'), (5, 10, 'A')])
        self.assertEqual(m.query(4), 'B')
        m.assign(3, 5, 'A')
        self.assertEqual(m.runs(), [(0, 10, 'A')])

    def test_clearing_with_default(self):
        m = RangeMap(0)
        m.assign(2, 8, 5)
        m.assign(4, 6, 0)
        self.assertEqual(m.query(4), 0)
        self.assertEqual(m.runs(), [(2, 4, 5), (6, 8, 5)])
        m.assign(2, 8, 0)
        self.assertEqual(m.runs(), [])
        self.assertEqual(m.query(3), 0)

    def test_errors_and_clear(self):
        m = RangeMap()
        with self.assertRaises(ValueError):
            m.assign(-1, 2, 'x')
        with self.assertRaises(ValueError):
            m.assign(5, 2, 'x')
        with self.assertRaises(ValueError):
            m.query(-1)
        m.assign(1, 3, 'x')
        m.assign(2, 2, 'y')
        self.assertEqual(m.runs(), [(1, 3, 'x')])
        m.clear()
        self.assertEqual(m.runs(), [])
''',
        r'''
from range_assign import RangeMap

class RangeMapHiddenTests(unittest.TestCase):
    def test_randomized_against_point_model(self):
        import random
        rng = random.Random(1717)
        default = 'empty'
        m = RangeMap(default)
        points = [default] * 25
        for _ in range(300):
            start = rng.randrange(0, 25)
            end = rng.randrange(start, 26)
            value = rng.choice(['A', 'B', 'C', default])
            m.assign(start, end, value)
            for i in range(start, end):
                points[i] = value
            for pos in rng.sample(range(25), 3):
                self.assertEqual(m.query(pos), points[pos])
            runs = m.runs()
            reconstructed = [default] * 25
            for s, e, v in runs:
                self.assertIsNotNone(v)
                self.assertNotEqual(v, default)
                self.assertLess(s, e)
                for i in range(s, e):
                    reconstructed[i] = v
            self.assertEqual(reconstructed, points)
            for (s1, e1, v1), (s2, e2, v2) in zip(runs, runs[1:]):
                self.assertLessEqual(e1, s2)
                self.assertTrue(e1 < s2 or v1 != v2)

    def test_multiple_defaults_and_splits(self):
        m = RangeMap(None)
        m.assign(0, 5, 1)
        m.assign(5, 10, 2)
        self.assertEqual(m.runs(), [(0, 5, 1), (5, 10, 2)])
        m.assign(2, 8, None)
        self.assertEqual(m.runs(), [(0, 2, 1), (8, 10, 2)])
        m.assign(0, 20, None)
        self.assertEqual(m.runs(), [])
        self.assertIsNone(m.query(15))
''',
        r'''
The archive shelf map in range_assign.py stores disjoint labeled ranges and supports overwriting subranges.

Implement class RangeMap:
- __init__(default=None): value returned for unassigned positions and used as the erasing value.
- assign(start, end, value): assign half-open integer interval [start, end) to value. Non-int bounds, negative start, or end < start raise ValueError. end == start is a no-op. Overwriting splits existing runs as needed. Assigning value == default erases any assignment in the interval. Adjacent runs with the same non-default value must be coalesced.
- query(pos): return assigned value at non-negative int position pos, or default if unassigned. Invalid pos (non-int or negative) raises ValueError.
- runs(): return sorted list of (start, end, value) tuples for explicitly assigned non-default runs only (no default-valued runs, no adjacent same-valued runs, no empty runs). Mutating the returned list must not affect the map.
- clear(): remove all assignments.

Use only the standard library. Visible tests cover splits/coalescing/erasing; hidden tests compare randomized assignments against a point array model and verify run invariants.
''',
    )

    add_task('D', 3, 'graph_bfs', 'Shipping BFS Route Graph', r'''
from collections import deque


class UndirectedGraph:
    def __init__(self):
        self._adj = {}

    def add_node(self, node):
        self._adj.setdefault(node, set())

    def add_edge(self, u, v):
        if u == v:
            raise ValueError('self loops are not allowed')
        self.add_node(u)
        self.add_node(v)
        self._adj[u].add(v)
        self._adj[v].add(u)

    def neighbors(self, node):
        if node not in self._adj:
            raise KeyError(node)
        return sorted(self._adj[node])

    def _bfs(self, source):
        if source not in self._adj:
            raise KeyError(source)
        parent = {source: None}
        queue = deque([source])
        while queue:
            node = queue.popleft()
            for nxt in sorted(self._adj[node]):
                if nxt not in parent:
                    parent[nxt] = node
                    queue.append(nxt)
        return parent

    def shortest_path(self, source, target):
        if source not in self._adj:
            raise KeyError(source)
        if target not in self._adj:
            raise KeyError(target)
        if source == target:
            return [source]
        parent = self._bfs(source)
        if target not in parent:
            return None
        path = []
        cur = target
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return path[::-1]

    def distance(self, source, target):
        path = self.shortest_path(source, target)
        return None if path is None else len(path) - 1

    def components(self):
        seen = set()
        result = []
        for start in sorted(self._adj):
            if start in seen:
                continue
            seen.add(start)
            queue = deque([start])
            comp = []
            while queue:
                node = queue.popleft()
                comp.append(node)
                for nxt in sorted(self._adj[node]):
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            result.append(sorted(comp))
        result.sort(key=lambda comp: comp[0])
        return result
''',
        [("            for nxt in sorted(self._adj[node]):\n                if nxt not in parent:",
          "            for nxt in sorted(self._adj[node], reverse=True):\n                if nxt not in parent:")],
        r'''
import unittest
from graph_bfs import UndirectedGraph

class UndirectedGraphVisibleTests(unittest.TestCase):
    def test_shortest_path_and_tie_break(self):
        g = UndirectedGraph()
        g.add_edge('S', 'B')
        g.add_edge('B', 'T')
        g.add_edge('S', 'A')
        g.add_edge('A', 'T')
        self.assertEqual(g.shortest_path('S', 'T'), ['S', 'A', 'T'])
        self.assertEqual(g.distance('S', 'T'), 2)
        self.assertEqual(g.shortest_path('S', 'S'), ['S'])

    def test_components_and_neighbors(self):
        g = UndirectedGraph()
        g.add_edge('d', 'b')
        g.add_edge('b', 'a')
        g.add_node('z')
        self.assertEqual(g.neighbors('b'), ['a', 'd'])
        self.assertEqual(g.components(), [['a', 'b', 'd'], ['z']])
        self.assertIsNone(g.shortest_path('a', 'z'))
        self.assertIsNone(g.distance('a', 'z'))

    def test_errors(self):
        g = UndirectedGraph()
        g.add_edge('a', 'b')
        g.add_edge('a', 'b')
        self.assertEqual(g.neighbors('a'), ['b'])
        with self.assertRaises(ValueError):
            g.add_edge('a', 'a')
        with self.assertRaises(KeyError):
            g.neighbors('missing')
        with self.assertRaises(KeyError):
            g.shortest_path('missing', 'a')
''',
        r'''
from graph_bfs import UndirectedGraph

class UndirectedGraphHiddenTests(unittest.TestCase):
    def test_multiple_shortest_routes_lexicographic(self):
        g = UndirectedGraph()
        for u, v in [('s', 'c'), ('c', 't'), ('s', 'a'), ('a', 't'),
                     ('s', 'b'), ('b', 't'), ('a', 'm'), ('m', 't')]:
            g.add_edge(u, v)
        self.assertEqual(g.shortest_path('s', 't'), ['s', 'a', 't'])
        self.assertEqual(g.distance('s', 't'), 2)
        self.assertEqual(g.shortest_path('c', 'm'), ['c', 't', 'm'])

    def test_chain_cycle_and_disconnected(self):
        g = UndirectedGraph()
        g.add_edge(1, 2)
        g.add_edge(2, 3)
        g.add_edge(3, 1)
        g.add_edge(10, 11)
        g.add_node(20)
        self.assertEqual(g.shortest_path(1, 3), [1, 3])
        self.assertEqual(g.components(), [[1, 2, 3], [10, 11], [20]])
        self.assertIsNone(g.shortest_path(1, 10))
        with self.assertRaises(KeyError):
            g.distance(1, 99)
        with self.assertRaises(ValueError):
            g.add_edge(1, 1)

    def test_neighbors_sorted_after_duplicates(self):
        g = UndirectedGraph()
        g.add_edge('b', 'c')
        g.add_edge('b', 'a')
        g.add_edge('c', 'b')
        self.assertEqual(g.neighbors('b'), ['a', 'c'])
        self.assertEqual(g.shortest_path('a', 'c'), ['a', 'b', 'c'])
''',
        r'''
The shipping network team models warehouse connections as an unweighted undirected graph in graph_bfs.py.

Implement class UndirectedGraph:
- add_node(node): add an isolated node if absent; idempotent.
- add_edge(u, v): add an undirected edge, auto-creating nodes; duplicate edges are ignored; u == v raises ValueError.
- neighbors(node): return sorted list of adjacent nodes; missing node raises KeyError.
- shortest_path(source, target): BFS shortest path as a list of nodes. Among all shortest paths choose the lexicographically smallest node sequence. Return [source] when source == target. Return None if unreachable. Missing source or target raises KeyError.
- distance(source, target): number of edges in the shortest path, or None if unreachable; missing nodes raise KeyError.
- components(): list of connected components, each a sorted node list, with components sorted by their smallest node.

Use only the standard library. Visible tests cover ties and components; hidden tests check lexicographic shortest routes, cycles, disconnected/isolated nodes, sorted neighbors, and validation.
''',
    )

    add_task('D', 4, 'range_add_tree', 'Utility Lazy Range Sum Tree', r'''
class RangeSumTree:
    def __init__(self, values):
        vals = list(values)
        if not vals:
            raise ValueError('values must be non-empty')
        self._n = len(vals)
        self._sum = [0] * (4 * self._n)
        self._lazy = [0] * (4 * self._n)
        self._build(1, 0, self._n, vals)

    def __len__(self):
        return self._n

    def _build(self, node, left, right, vals):
        if right - left == 1:
            self._sum[node] = vals[left]
            return
        mid = (left + right) // 2
        self._build(node * 2, left, mid, vals)
        self._build(node * 2 + 1, mid, right, vals)
        self._sum[node] = self._sum[node * 2] + self._sum[node * 2 + 1]

    def _apply(self, node, left, right, delta):
        self._sum[node] += delta * (right - left)
        self._lazy[node] += delta

    def _push(self, node, left, right):
        lazy = self._lazy[node]
        if lazy == 0:
            return
        if right - left > 1:
            mid = (left + right) // 2
            self._apply(node * 2, left, mid, lazy)
            self._apply(node * 2 + 1, mid, right, lazy)
        self._lazy[node] = 0

    def _add(self, node, left, right, ql, qr, delta):
        if qr <= left or right <= ql:
            return
        if ql <= left and right <= qr:
            self._apply(node, left, right, delta)
            return
        self._push(node, left, right)
        mid = (left + right) // 2
        self._add(node * 2, left, mid, ql, qr, delta)
        self._add(node * 2 + 1, mid, right, ql, qr, delta)
        self._sum[node] = self._sum[node * 2] + self._sum[node * 2 + 1]

    def _query(self, node, left, right, ql, qr):
        if qr <= left or right <= ql:
            return 0
        if ql <= left and right <= qr:
            return self._sum[node]
        self._push(node, left, right)
        mid = (left + right) // 2
        return (self._query(node * 2, left, mid, ql, qr)
                + self._query(node * 2 + 1, mid, right, ql, qr))

    def _check(self, left, right):
        if type(left) is not int or type(right) is not int:
            raise TypeError('bounds must be ints')
        if left < 0 or right > self._n:
            raise IndexError('bounds out of range')
        if left > right:
            raise ValueError('left > right')

    def range_add(self, left, right, delta):
        self._check(left, right)
        if left < right:
            self._add(1, 0, self._n, left, right, delta)

    def range_sum(self, left, right):
        self._check(left, right)
        if left == right:
            return 0
        return self._query(1, 0, self._n, left, right)
''',
        [("        self._push(node, left, right)\n        mid = (left + right) // 2\n        return (self._query(node * 2, left, mid, ql, qr)",
          "        mid = (left + right) // 2\n        return (self._query(node * 2, left, mid, ql, qr)")],
        r'''
import unittest
from range_add_tree import RangeSumTree

class RangeSumTreeVisibleTests(unittest.TestCase):
    def test_basic_sums(self):
        t = RangeSumTree([1, 2, 3, 4, 5])
        self.assertEqual(len(t), 5)
        self.assertEqual(t.range_sum(0, 5), 15)
        self.assertEqual(t.range_sum(1, 4), 9)
        self.assertEqual(t.range_sum(2, 2), 0)

    def test_range_add_and_partial_query(self):
        t = RangeSumTree([1, 2, 3, 4])
        t.range_add(0, 4, 5)
        self.assertEqual(t.range_sum(1, 3), 15)
        t.range_add(1, 3, -2)
        self.assertEqual(t.range_sum(0, 4), 26)
        self.assertEqual(t.range_sum(2, 4), 15)
        self.assertEqual(t.range_sum(1, 2), 5)

    def test_errors(self):
        with self.assertRaises(ValueError):
            RangeSumTree([])
        t = RangeSumTree([1, 2])
        with self.assertRaises(IndexError):
            t.range_sum(-1, 1)
        with self.assertRaises(ValueError):
            t.range_sum(2, 1)
        with self.assertRaises(TypeError):
            t.range_add(0.5, 1, 2)
''',
        r'''
from range_add_tree import RangeSumTree

class RangeSumTreeHiddenTests(unittest.TestCase):
    def test_randomized_range_updates(self):
        import random
        rng = random.Random(1909)
        vals = [rng.randrange(-10, 15) for _ in range(23)]
        t = RangeSumTree(vals)
        for _ in range(250):
            if rng.random() < 0.55:
                left = rng.randrange(len(vals) + 1)
                right = rng.randrange(left, len(vals) + 1)
                delta = rng.randrange(-7, 8)
                t.range_add(left, right, delta)
                for i in range(left, right):
                    vals[i] += delta
            else:
                left = rng.randrange(len(vals) + 1)
                right = rng.randrange(left, len(vals) + 1)
                self.assertEqual(t.range_sum(left, right), sum(vals[left:right]))

    def test_single_element_and_validation(self):
        t = RangeSumTree([7])
        self.assertEqual(t.range_sum(0, 1), 7)
        t.range_add(0, 1, -10)
        self.assertEqual(t.range_sum(0, 1), -3)
        self.assertEqual(t.range_sum(0, 0), 0)
        with self.assertRaises(IndexError):
            t.range_add(0, 2, 1)
        with self.assertRaises(ValueError):
            t.range_sum(2, 1)
        with self.assertRaises(TypeError):
            t.range_sum('0', 1)
''',
        r'''
The utility billing engine in range_add_tree.py maintains a numeric array under range additions and range-sum queries.

Implement class RangeSumTree:
- __init__(values): non-empty iterable of numbers; empty raises ValueError.
- __len__ returns array length.
- range_add(left, right, delta): add delta to every element in half-open [left, right). Bounds must be ints (TypeError otherwise), satisfy 0 <= left <= right <= n (IndexError if out of bounds, ValueError if left > right). Empty ranges are no-ops.
- range_sum(left, right): sum of [left, right) with the same validation; empty range returns 0.
- Operations may be interleaved arbitrarily; lazy propagation must keep partial queries correct after full-range updates.

Use only the standard library. Visible tests cover a lazy-propagation case; hidden tests run randomized range adds/sums against a naive list and check validation/edges.
''',
    )

    add_task('D', 5, 'minmax_stack', 'Assembly Min-Max Stack', r'''
class MinMaxStack:
    def __init__(self):
        self._items = []
        self._mins = []
        self._maxs = []

    def __len__(self):
        return len(self._items)

    def push(self, value):
        self._items.append(value)
        if not self._mins:
            self._mins.append(value)
            self._maxs.append(value)
        else:
            self._mins.append(value if value < self._mins[-1] else self._mins[-1])
            self._maxs.append(value if value > self._maxs[-1] else self._maxs[-1])

    def pop(self):
        if not self._items:
            raise IndexError('pop from empty stack')
        self._mins.pop()
        self._maxs.pop()
        return self._items.pop()

    def top(self):
        if not self._items:
            raise IndexError('top from empty stack')
        return self._items[-1]

    def minimum(self):
        if not self._mins:
            raise IndexError('minimum from empty stack')
        return self._mins[-1]

    def maximum(self):
        if not self._maxs:
            raise IndexError('maximum from empty stack')
        return self._maxs[-1]

    def to_list(self):
        return list(self._items)

    def extend(self, values):
        for value in values:
            self.push(value)

    def clear(self):
        self._items.clear()
        self._mins.clear()
        self._maxs.clear()
''',
        [("        self._mins.pop()\n        self._maxs.pop()\n        return self._items.pop()",
          "        self._mins.pop()\n        return self._items.pop()")],
        r'''
import unittest
from minmax_stack import MinMaxStack

class MinMaxStackVisibleTests(unittest.TestCase):
    def test_push_and_stats(self):
        s = MinMaxStack()
        self.assertEqual(len(s), 0)
        for v in [5, 1, 9, 3]:
            s.push(v)
        self.assertEqual(s.top(), 3)
        self.assertEqual(s.minimum(), 1)
        self.assertEqual(s.maximum(), 9)
        self.assertEqual(s.to_list(), [5, 1, 9, 3])

    def test_pop_restores_previous_extremes(self):
        s = MinMaxStack()
        s.extend([4, 8, 2, 8, 1])
        self.assertEqual(s.pop(), 1)
        self.assertEqual(s.minimum(), 2)
        self.assertEqual(s.pop(), 8)
        self.assertEqual(s.maximum(), 8)
        s2 = MinMaxStack()
        s2.extend([5, 1, 9])
        self.assertEqual(s2.pop(), 9)
        self.assertEqual(s2.maximum(), 5)
        self.assertEqual(s2.pop(), 1)
        self.assertEqual(s2.minimum(), 5)

    def test_clear_and_errors(self):
        s = MinMaxStack()
        with self.assertRaises(IndexError):
            s.pop()
        with self.assertRaises(IndexError):
            s.top()
        with self.assertRaises(IndexError):
            s.minimum()
        with self.assertRaises(IndexError):
            s.maximum()
        s.extend([1, 2])
        s.clear()
        self.assertEqual(len(s), 0)
        self.assertEqual(s.to_list(), [])
''',
        r'''
from minmax_stack import MinMaxStack

class MinMaxStackHiddenTests(unittest.TestCase):
    def test_randomized_stack_operations(self):
        import random
        rng = random.Random(2121)
        s = MinMaxStack()
        model = []
        for _ in range(400):
            op = rng.choice(['push', 'push', 'pop', 'top', 'min', 'max', 'extend'])
            if op == 'push':
                value = rng.randrange(-20, 20)
                s.push(value)
                model.append(value)
            elif op == 'extend':
                values = [rng.randrange(-10, 10) for _ in range(rng.randrange(1, 4))]
                s.extend(values)
                model.extend(values)
            elif op == 'pop':
                if model:
                    self.assertEqual(s.pop(), model.pop())
                else:
                    with self.assertRaises(IndexError):
                        s.pop()
            elif op == 'top':
                if model:
                    self.assertEqual(s.top(), model[-1])
                else:
                    with self.assertRaises(IndexError):
                        s.top()
            elif op == 'min':
                if model:
                    self.assertEqual(s.minimum(), min(model))
                else:
                    with self.assertRaises(IndexError):
                        s.minimum()
            else:
                if model:
                    self.assertEqual(s.maximum(), max(model))
                else:
                    with self.assertRaises(IndexError):
                        s.maximum()
            self.assertEqual(len(s), len(model))
            self.assertEqual(s.to_list(), model)

    def test_duplicates_and_alternating_extremes(self):
        s = MinMaxStack()
        s.extend([3, 3, -1, -1, 7, 7])
        self.assertEqual((s.minimum(), s.maximum()), (-1, 7))
        self.assertEqual(s.pop(), 7)
        self.assertEqual((s.minimum(), s.maximum()), (-1, 7))
        self.assertEqual(s.pop(), 7)
        self.assertEqual((s.minimum(), s.maximum()), (-1, 3))
        self.assertEqual(s.pop(), -1)
        self.assertEqual((s.minimum(), s.maximum()), (-1, 3))
        self.assertEqual(s.pop(), -1)
        self.assertEqual((s.minimum(), s.maximum()), (3, 3))
        self.assertEqual(s.pop(), 3)
        self.assertEqual(s.pop(), 3)
        self.assertEqual(len(s), 0)
        with self.assertRaises(IndexError):
            s.maximum()
''',
        r'''
The assembly line controller uses minmax_stack.py for a stack that reports its minimum and maximum in O(1) time.

Implement class MinMaxStack:
- push(value): push a numeric value.
- pop(): remove and return the top value; empty raises IndexError.
- top(): return the top value without removing; empty raises IndexError.
- minimum() and maximum(): return the minimum/maximum among all currently stacked values; empty raises IndexError. They must stay correct after arbitrary pops, including popping a previous extreme or duplicate extreme.
- extend(values): push each value in order.
- clear(): remove all values.
- to_list(): return bottom-to-top list copy; __len__ returns size.

All operations should be O(1) amortized (except clear/to_list/extend). Use only the standard library. Visible tests check popping extremes; hidden tests run randomized stack operations against a list model and check duplicates/empty errors.
''',
    )

    add_task('D', 6, 'roster_bst', 'Academy Student Roster BST', r'''
class _Node:
    __slots__ = ('value', 'left', 'right')
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


class RosterBST:
    def __init__(self):
        self._root = None
        self._size = 0

    def __len__(self):
        return self._size

    def insert(self, value):
        if self._root is None:
            self._root = _Node(value)
            self._size = 1
            return True
        cur = self._root
        while True:
            if value == cur.value:
                return False
            if value < cur.value:
                if cur.left is None:
                    cur.left = _Node(value)
                    self._size += 1
                    return True
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = _Node(value)
                    self._size += 1
                    return True
                cur = cur.right

    def contains(self, value):
        cur = self._root
        while cur is not None:
            if value == cur.value:
                return True
            cur = cur.left if value < cur.value else cur.right
        return False

    def remove(self, value):
        if not self.contains(value):
            return False
        self._root = self._remove(self._root, value)
        self._size -= 1
        return True

    def _remove(self, node, value):
        if value < node.value:
            node.left = self._remove(node.left, value)
            return node
        if value > node.value:
            node.right = self._remove(node.right, value)
            return node
        if node.left is None:
            return node.right
        if node.right is None:
            return node.left
        successor = node.right
        while successor.left is not None:
            successor = successor.left
        node.value = successor.value
        node.right = self._remove(node.right, successor.value)
        return node

    def inorder(self):
        out = []
        stack = []
        cur = self._root
        while stack or cur is not None:
            while cur is not None:
                stack.append(cur)
                cur = cur.left
            cur = stack.pop()
            out.append(cur.value)
            cur = cur.right
        return out

    def height(self):
        def calc(node):
            if node is None:
                return 0
            return 1 + max(calc(node.left), calc(node.right))
        return calc(self._root)

    def floor(self, value):
        cur = self._root
        best = None
        while cur is not None:
            if cur.value == value:
                return cur.value
            if cur.value < value:
                best = cur.value
                cur = cur.right
            else:
                cur = cur.left
        return best

    def ceil(self, value):
        cur = self._root
        best = None
        while cur is not None:
            if cur.value == value:
                return cur.value
            if cur.value > value:
                best = cur.value
                cur = cur.left
            else:
                cur = cur.right
        return best
''',
        [("        node.right = self._remove(node.right, successor.value)",
          "        node.right = node.right")],
        r'''
import unittest
from roster_bst import RosterBST

class RosterBSTVisibleTests(unittest.TestCase):
    def test_insert_contains_inorder(self):
        t = RosterBST()
        self.assertTrue(t.insert(50))
        self.assertTrue(t.insert(30))
        self.assertTrue(t.insert(70))
        self.assertFalse(t.insert(30))
        self.assertEqual(len(t), 3)
        self.assertTrue(t.contains(70))
        self.assertFalse(t.contains(40))
        self.assertEqual(t.inorder(), [30, 50, 70])
        self.assertEqual(t.height(), 2)

    def test_remove_two_children(self):
        t = RosterBST()
        for v in [50, 30, 70, 60, 80]:
            t.insert(v)
        self.assertTrue(t.remove(50))
        self.assertEqual(t.inorder(), [30, 60, 70, 80])
        self.assertEqual(len(t), 4)
        self.assertFalse(t.remove(50))
        self.assertTrue(t.remove(30))
        self.assertEqual(t.inorder(), [60, 70, 80])

    def test_floor_ceil_errors(self):
        t = RosterBST()
        for v in [10, 20, 30]:
            t.insert(v)
        self.assertEqual(t.floor(25), 20)
        self.assertEqual(t.ceil(25), 30)
        self.assertEqual(t.floor(5), None)
        self.assertEqual(t.ceil(35), None)
        self.assertEqual(t.floor(20), 20)
        self.assertEqual(t.height(), 3)
''',
        r'''
from roster_bst import RosterBST

class RosterBSTHiddenTests(unittest.TestCase):
    def test_randomized_set_model(self):
        import bisect
        import random
        rng = random.Random(2424)
        t = RosterBST()
        model = []
        for _ in range(400):
            op = rng.choice(['insert', 'insert', 'remove', 'contains', 'floor', 'ceil'])
            value = rng.randrange(-15, 20)
            if op == 'insert':
                expected = value not in model
                if expected:
                    bisect.insort(model, value)
                self.assertEqual(t.insert(value), expected)
            elif op == 'remove':
                expected = value in model
                if expected:
                    model.remove(value)
                self.assertEqual(t.remove(value), expected)
            elif op == 'contains':
                self.assertEqual(t.contains(value), value in model)
            elif op == 'floor':
                idx = bisect.bisect_right(model, value) - 1
                self.assertEqual(t.floor(value), model[idx] if idx >= 0 else None)
            else:
                idx = bisect.bisect_left(model, value)
                self.assertEqual(t.ceil(value), model[idx] if idx < len(model) else None)
            self.assertEqual(t.inorder(), model)
            self.assertEqual(len(t), len(model))

    def test_height_and_deletions(self):
        t = RosterBST()
        self.assertEqual(t.height(), 0)
        for v in [1, 2, 3, 4, 5]:
            t.insert(v)
        self.assertEqual(t.height(), 5)
        self.assertTrue(t.remove(3))
        self.assertEqual(t.inorder(), [1, 2, 4, 5])
        self.assertTrue(t.remove(1))
        self.assertTrue(t.remove(5))
        self.assertEqual(t.inorder(), [2, 4])
        self.assertEqual(t.floor(3), 2)
        self.assertEqual(t.ceil(3), 4)

    def test_remove_root_two_children_deep_successor(self):
        t = RosterBST()
        for v in [8, 4, 12, 2, 6, 10, 14, 5, 7]:
            t.insert(v)
        self.assertTrue(t.remove(8))
        self.assertEqual(t.inorder(), [2, 4, 5, 6, 7, 10, 12, 14])
        self.assertEqual(len(t), 8)
        self.assertEqual(t.floor(8), 7)
        self.assertEqual(t.ceil(8), 10)
''',
        r'''
The academy registrar keeps student ids in an unbalanced binary search tree in roster_bst.py.

Implement class RosterBST:
- insert(value): insert a unique numeric id; return True if inserted, False if already present.
- contains(value): membership bool.
- remove(value): remove if present and return True, else False. Deletion must correctly handle leaves, one-child nodes, and two-child nodes (standard successor replacement without leaving duplicates).
- inorder(): return sorted list of all values.
- height(): number of nodes on the longest root-to-leaf path; empty tree has height 0, single node height 1.
- floor(value): largest stored value <= value, or None; ceil(value): smallest stored value >= value, or None.
- __len__ returns number of stored values.

Use only the standard library. Visible tests cover insertion and two-child deletion; hidden tests run randomized set-model operations and check deletion/height/floor/ceil edge cases.
''',
    )

    add_task('D', 7, 'weighted_lru', 'Treasury Weighted LRU Cache', r'''
class WeightedLRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive int')
        self._capacity = capacity
        self._items = {}
        self._weights = {}
        self._total = 0

    @property
    def capacity(self):
        return self._capacity

    def __len__(self):
        return len(self._items)

    def __contains__(self, key):
        return key in self._items

    def total_weight(self):
        return self._total

    def get(self, key):
        if key not in self._items:
            raise KeyError(key)
        value = self._items.pop(key)
        self._items[key] = value
        return value

    def peek(self, key):
        if key not in self._items:
            raise KeyError(key)
        return self._items[key]

    def put(self, key, value, weight):
        if type(weight) is not int or weight < 1:
            raise ValueError('weight must be a positive int')
        if weight > self._capacity:
            raise ValueError('single item exceeds capacity')
        if key in self._items:
            old_weight = self._weights.pop(key)
            self._items.pop(key)
            self._total -= old_weight
        self._items[key] = value
        self._weights[key] = weight
        self._total += weight
        while self._total > self._capacity:
            oldest = next(iter(self._items))
            self._items.pop(oldest)
            self._total -= self._weights.pop(oldest)

    def delete(self, key):
        if key not in self._items:
            return False
        self._items.pop(key)
        self._total -= self._weights.pop(key)
        return True

    def keys(self):
        return list(reversed(list(self._items.keys())))
''',
        [("        while self._total > self._capacity:", "        if self._total > self._capacity:")],
        r'''
import unittest
from weighted_lru import WeightedLRUCache

class WeightedLRUCacheVisibleTests(unittest.TestCase):
    def test_weight_eviction_and_recency(self):
        c = WeightedLRUCache(10)
        c.put('a', 1, 4)
        c.put('b', 2, 3)
        c.put('c', 3, 3)
        c.get('a')
        c.put('d', 4, 2)
        self.assertLessEqual(c.total_weight(), 10)
        self.assertNotIn('b', c)
        self.assertIn('a', c)
        self.assertIn('c', c)
        self.assertIn('d', c)
        self.assertEqual(c.keys(), ['d', 'a', 'c'])

    def test_put_requires_multiple_evictions(self):
        c = WeightedLRUCache(10)
        for i in range(10):
            c.put(f'k{i}', i, 1)
        c.put('big', 99, 9)
        self.assertLessEqual(c.total_weight(), 10)
        self.assertEqual(c.total_weight(), 10)
        self.assertEqual(len(c), 2)
        self.assertEqual(c.keys(), ['big', 'k9'])

    def test_update_delete_and_errors(self):
        c = WeightedLRUCache(5)
        c.put('a', 1, 2)
        c.put('b', 2, 2)
        c.put('a', 3, 1)
        self.assertEqual(c.total_weight(), 3)
        self.assertEqual(c.keys(), ['a', 'b'])
        self.assertTrue(c.delete('a'))
        self.assertFalse(c.delete('a'))
        self.assertEqual(c.total_weight(), 2)
        with self.assertRaises(ValueError):
            c.put('huge', 1, 6)
        self.assertEqual(c.total_weight(), 2)
        with self.assertRaises(ValueError):
            c.put('zero', 1, 0)
        with self.assertRaises(KeyError):
            c.get('missing')
        with self.assertRaises(KeyError):
            c.peek('missing')
''',
        r'''
from weighted_lru import WeightedLRUCache

class WeightedLRUCacheHiddenTests(unittest.TestCase):
    def test_randomized_weight_model(self):
        import random
        rng = random.Random(2727)
        cap = 12
        c = WeightedLRUCache(cap)
        order = []
        values = {}
        weights = {}
        for _ in range(350):
            op = rng.choice(['put', 'put', 'get', 'peek', 'delete', 'keys'])
            key = f'k{rng.randrange(10)}'
            if op == 'put':
                weight = rng.randrange(1, 15)
                if weight > cap:
                    with self.assertRaises(ValueError):
                        c.put(key, 999, weight)
                else:
                    value = rng.randrange(100)
                    c.put(key, value, weight)
                    if key in order:
                        order.remove(key)
                        del values[key]
                        weights.pop(key)
                    order.append(key)
                    values[key] = value
                    weights[key] = weight
                    total = sum(weights[k] for k in order)
                    while total > cap:
                        old = order.pop(0)
                        total -= weights.pop(old)
                        del values[old]
            elif op == 'get':
                if key in values:
                    self.assertEqual(c.get(key), values[key])
                    order.remove(key)
                    order.append(key)
                else:
                    with self.assertRaises(KeyError):
                        c.get(key)
            elif op == 'peek':
                if key in values:
                    self.assertEqual(c.peek(key), values[key])
                else:
                    with self.assertRaises(KeyError):
                        c.peek(key)
            elif op == 'delete':
                self.assertEqual(c.delete(key), key in values)
                if key in values:
                    order.remove(key)
                    del values[key]
                    weights.pop(key)
            else:
                self.assertEqual(c.keys(), list(reversed(order)))
            self.assertEqual(len(c), len(order))
            self.assertEqual(c.total_weight(), sum(weights.values()))
            self.assertLessEqual(c.total_weight(), cap)

    def test_oversize_rejects_without_changing_existing(self):
        c = WeightedLRUCache(5)
        c.put('a', 1, 3)
        with self.assertRaises(ValueError):
            c.put('a', 2, 6)
        self.assertEqual(c.peek('a'), 1)
        self.assertEqual(c.total_weight(), 3)
        c.put('a', 2, 5)
        self.assertEqual(c.get('a'), 2)
        self.assertEqual(c.total_weight(), 5)
        self.assertEqual(c.keys(), ['a'])
''',
        r'''
The treasury reporting service in weighted_lru.py caches report payloads where items have integer weights and capacity is a total weight budget.

Implement class WeightedLRUCache:
- __init__(capacity): capacity must be a positive int (bool rejected), else ValueError.
- capacity property; __len__ entry count; __contains__ membership; total_weight() sum of active weights.
- put(key, value, weight): weight must be a positive int (bool rejected) and must not exceed capacity (ValueError otherwise, leaving the cache completely unchanged). If key exists, remove old entry/weight first, then insert at most-recently-used position. Repeatedly evict the least-recently-used entry until total_weight() <= capacity.
- get(key): return value and mark most-recently-used; missing raises KeyError.
- peek(key): return value without changing recency; missing raises KeyError.
- delete(key): remove and return True if present else False, updating total weight.
- keys(): list keys from most-recently-used to least-recently-used.

Use only the standard library. Visible tests cover eviction (including multiple evictions) and updates; hidden tests run a randomized model with weights and check oversize rejection.
''',
    )

def build_bank_e():
    add_task('E', 0, 'stream_merge', 'Warehouse Sorted Stream Merger', r'''
import heapq


class SortedStreamMerger:
    def __init__(self, streams):
        self._iters = [iter(stream) for stream in streams]
        self._heap = []
        for index, it in enumerate(self._iters):
            try:
                value = next(it)
            except StopIteration:
                continue
            heapq.heappush(self._heap, (value, index))

    def __iter__(self):
        return self

    def _advance(self, index):
        try:
            value = next(self._iters[index])
        except StopIteration:
            return
        heapq.heappush(self._heap, (value, index))

    def peek(self):
        if not self._heap:
            raise StopIteration
        return self._heap[0][0]

    def __next__(self):
        if not self._heap:
            raise StopIteration
        value, index = heapq.heappop(self._heap)
        self._advance(index)
        return value

    def take(self, n):
        if type(n) is not int or n < 0:
            raise ValueError('n must be a non-negative int')
        out = []
        for _ in range(n):
            try:
                out.append(next(self))
            except StopIteration:
                break
        return out
''',
        [("        value, index = heapq.heappop(self._heap)\n        self._advance(index)\n        return value",
          "        value, index = heapq.heappop(self._heap)\n        return value")],
        r'''
import unittest
from stream_merge import SortedStreamMerger

class SortedStreamMergerVisibleTests(unittest.TestCase):
    def test_merge_and_tie_order(self):
        m = SortedStreamMerger([[1, 3, 5], [1, 2, 4], []])
        self.assertEqual(list(m), [1, 1, 2, 3, 4, 5])

    def test_peek_and_take(self):
        m = SortedStreamMerger([(x for x in [2, 6]), [3, 9], [7]])
        self.assertEqual(m.peek(), 2)
        self.assertEqual(m.take(3), [2, 3, 6])
        self.assertEqual(m.peek(), 7)
        self.assertEqual(m.take(10), [7, 9])
        with self.assertRaises(StopIteration):
            m.peek()
        with self.assertRaises(StopIteration):
            next(m)

    def test_empty_and_validation(self):
        self.assertEqual(list(SortedStreamMerger([])), [])
        self.assertEqual(list(SortedStreamMerger([[], []])), [])
        m = SortedStreamMerger([[1]])
        self.assertEqual(m.take(0), [])
        with self.assertRaises(ValueError):
            m.take(-1)
''',
        r'''
from stream_merge import SortedStreamMerger

class SortedStreamMergerHiddenTests(unittest.TestCase):
    def test_randomized_sorted_streams(self):
        import itertools
        import random
        rng = random.Random(3003)
        for _ in range(80):
            streams = []
            for _ in range(rng.randrange(0, 6)):
                length = rng.randrange(0, 8)
                streams.append(sorted(rng.randrange(-5, 10) for _ in range(length)))
            expected = sorted(itertools.chain.from_iterable(streams))
            m = SortedStreamMerger([iter(s) for s in streams])
            out = []
            while True:
                try:
                    out.append(next(m))
                except StopIteration:
                    break
            self.assertEqual(out, expected)

    def test_peek_iteration_and_take_edges(self):
        m = SortedStreamMerger([[5, 5, 8], [5, 6]])
        self.assertEqual(m.peek(), 5)
        self.assertEqual(m.take(2), [5, 5])
        self.assertEqual(m.peek(), 5)
        self.assertEqual(next(m), 5)
        self.assertEqual(list(m), [6, 8])
        self.assertEqual(list(m), [])
        with self.assertRaises(StopIteration):
            next(m)
        with self.assertRaises(ValueError):
            SortedStreamMerger([[1]]).take(True)

    def test_generators_and_large_duplicates(self):
        streams = [(i for i in [1, 4, 7]), iter([1, 4, 7]), [2, 4, 8]]
        self.assertEqual(list(SortedStreamMerger(streams)), [1, 1, 2, 4, 4, 4, 7, 7, 8])
''',
        r'''
The warehouse sortation line receives several already-sorted pallet streams and needs a k-way merge iterator in stream_merge.py.

Implement class SortedStreamMerger:
- __init__(streams): accept an iterable of already-sorted iterables (the outer and inner iterables may be one-shot generators). Empty streams and an empty outer collection are valid.
- Iteration yields all values in non-decreasing order. For equal values coming from different streams, break ties by original stream order (stream index 0 before stream index 1, etc.); stable sorted concatenation is the reference behavior.
- __iter__ returns the merger itself; __next__ yields the next smallest value or raises StopIteration when exhausted. After exhaustion, repeated next() raises StopIteration.
- peek(): return the next value without consuming it, or raise StopIteration if empty.
- take(n): return a list of up to n next values (fewer if exhausted). n must be a non-negative int (bool rejected), otherwise ValueError.

Use only the standard library. Visible tests cover merging/take; hidden tests merge randomized sorted streams, one-shot generators, duplicates across streams, and exhaustion.
''',
    )

    add_task('E', 1, 'sample_bitset', 'Laboratory Sample Bitset', r'''
class SampleBitset:
    def __init__(self, values=()):
        self._bits = 0
        for value in values:
            self.add(value)

    @staticmethod
    def _check_value(value):
        if type(value) is not int or value < 0:
            raise ValueError('bit index must be a non-negative int')

    def add(self, value):
        self._check_value(value)
        self._bits |= (1 << value)

    def discard(self, value):
        self._check_value(value)
        mask = 1 << value
        if self._bits & mask:
            self._bits &= ~mask
            return True
        return False

    def contains(self, value):
        self._check_value(value)
        return bool(self._bits & (1 << value))

    def toggle(self, value):
        self._check_value(value)
        self._bits ^= (1 << value)
        return self.contains(value)

    def __len__(self):
        return self._bits.bit_count()

    def to_list(self):
        out = []
        bits = self._bits
        while bits:
            lowest = bits & -bits
            out.append(lowest.bit_length() - 1)
            bits ^= lowest
        return out

    def _check_other(self, other):
        if not isinstance(other, SampleBitset):
            raise TypeError('other must be a SampleBitset')

    def union(self, other):
        self._check_other(other)
        result = SampleBitset()
        result._bits = self._bits | other._bits
        return result

    def intersection(self, other):
        self._check_other(other)
        result = SampleBitset()
        result._bits = self._bits & other._bits
        return result

    def difference(self, other):
        self._check_other(other)
        result = SampleBitset()
        result._bits = self._bits & ~other._bits
        return result

    def count_range(self, low, high):
        if (type(low) is not int or type(high) is not int
                or low < 0 or high < low):
            raise ValueError('invalid range')
        width = high - low + 1
        mask = ((1 << width) - 1) << low
        return (self._bits & mask).bit_count()
''',
        [("        width = high - low + 1", "        width = high - low")],
        r'''
import unittest
from sample_bitset import SampleBitset

class SampleBitsetVisibleTests(unittest.TestCase):
    def test_basic_bits(self):
        b = SampleBitset([5, 1, 5])
        self.assertEqual(len(b), 2)
        self.assertEqual(b.to_list(), [1, 5])
        self.assertTrue(b.contains(5))
        self.assertFalse(b.contains(2))
        self.assertTrue(b.discard(5))
        self.assertFalse(b.discard(5))
        self.assertTrue(b.toggle(5))
        self.assertFalse(b.toggle(5))
        self.assertFalse(b.contains(5))

    def test_set_algebra_is_non_mutating(self):
        a = SampleBitset([0, 1, 5, 9])
        b = SampleBitset([1, 2, 5])
        self.assertEqual(a.union(b).to_list(), [0, 1, 2, 5, 9])
        self.assertEqual(a.intersection(b).to_list(), [1, 5])
        self.assertEqual(a.difference(b).to_list(), [0, 9])
        self.assertEqual(a.to_list(), [0, 1, 5, 9])
        self.assertEqual(b.to_list(), [1, 2, 5])

    def test_count_range_and_errors(self):
        b = SampleBitset([0, 2, 3, 7, 10])
        self.assertEqual(b.count_range(0, 0), 1)
        self.assertEqual(b.count_range(2, 7), 3)
        self.assertEqual(b.count_range(4, 6), 0)
        with self.assertRaises(ValueError):
            b.add(-1)
        with self.assertRaises(ValueError):
            b.count_range(5, 4)
        with self.assertRaises(TypeError):
            b.union(set([1]))
''',
        r'''
from sample_bitset import SampleBitset

class SampleBitsetHiddenTests(unittest.TestCase):
    def test_randomized_against_set_model(self):
        import random
        rng = random.Random(3434)
        b = SampleBitset()
        model = set()
        for _ in range(400):
            op = rng.choice(['add', 'discard', 'toggle', 'contains', 'range'])
            value = rng.randrange(0, 80)
            if op == 'add':
                b.add(value); model.add(value)
            elif op == 'discard':
                expected = value in model
                model.discard(value)
                self.assertEqual(b.discard(value), expected)
            elif op == 'toggle':
                if value in model:
                    model.remove(value); present = False
                else:
                    model.add(value); present = True
                self.assertEqual(b.toggle(value), present)
            elif op == 'contains':
                self.assertEqual(b.contains(value), value in model)
            else:
                low = rng.randrange(0, 80)
                high = rng.randrange(low, 80)
                self.assertEqual(b.count_range(low, high), sum(1 for x in model if low <= x <= high))
            self.assertEqual(len(b), len(model))
            self.assertEqual(b.to_list(), sorted(model))

    def test_algebra_and_validation(self):
        a = SampleBitset([0, 10, 100, 200])
        b = SampleBitset([10, 50, 200, 300])
        self.assertEqual(a.union(b).to_list(), [0, 10, 50, 100, 200, 300])
        self.assertEqual(a.intersection(b).to_list(), [10, 200])
        self.assertEqual(b.difference(a).to_list(), [50, 300])
        self.assertEqual(a.count_range(10, 200), 3)
        self.assertEqual(a.count_range(11, 99), 0)
        self.assertEqual(a.count_range(0, 200), 4)
        with self.assertRaises(ValueError):
            a.contains(-1)
        with self.assertRaises(ValueError):
            a.toggle(True)
        with self.assertRaises(ValueError):
            a.count_range(-1, 5)
        with self.assertRaises(TypeError):
            a.difference([1])
''',
        r'''
The laboratory sample tracker in sample_bitset.py represents sets of non-negative integer sample ids as a compact bitset.

Implement class SampleBitset:
- __init__(values=()): add all initial non-negative int values (duplicates collapse).
- add(value), discard(value) -> bool (True if removed), contains(value) -> bool, toggle(value) -> bool (True if present after toggling). Values must be non-negative ints; bool and negative or non-int raise ValueError. Large ids (hundreds or more) must work.
- __len__: number of distinct stored ids; to_list(): sorted list of stored ids.
- union(other), intersection(other), difference(other): return NEW SampleBitset instances and do not mutate self or other. Non-SampleBitset argument raises TypeError.
- count_range(low, high): count stored ids in inclusive range [low, high]. low/high must be non-negative ints with low <= high; otherwise ValueError.

Use only the standard library. Visible tests cover basics and algebra; hidden tests run randomized operations against a set model, non-mutation, large ids, ranges, and validation.
''',
    )

    add_task('E', 2, 'grid_fenwick', 'Catalog 2D Grid Fenwick Tree', r'''
class GridFenwick:
    def __init__(self, rows, cols):
        if type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1:
            raise ValueError('rows and cols must be positive ints')
        self._rows = rows
        self._cols = cols
        self._tree = [[0] * (cols + 1) for _ in range(rows + 1)]

    def add(self, row, col, delta):
        if (type(row) is not int or type(col) is not int
                or not (0 <= row < self._rows and 0 <= col < self._cols)):
            raise IndexError('index out of range')
        i = row + 1
        while i <= self._rows:
            j = col + 1
            while j <= self._cols:
                self._tree[i][j] += delta
                j += j & -j
            i += i & -i

    def prefix_sum(self, row, col):
        if (type(row) is not int or type(col) is not int
                or not (0 <= row < self._rows and 0 <= col < self._cols)):
            raise IndexError('index out of range')
        total = 0
        i = row + 1
        while i > 0:
            j = col + 1
            while j > 0:
                total += self._tree[i][j]
                j -= j & -j
            i -= i & -i
        return total

    def rect_sum(self, r1, c1, r2, c2):
        if any(type(v) is not int for v in (r1, c1, r2, c2)):
            raise IndexError('index out of range')
        if not (0 <= r1 < self._rows and 0 <= r2 < self._rows
                and 0 <= c1 < self._cols and 0 <= c2 < self._cols):
            raise IndexError('index out of range')
        if r1 > r2 or c1 > c2:
            raise ValueError('invalid rectangle')
        total = self.prefix_sum(r2, c2)
        if r1 > 0:
            total -= self.prefix_sum(r1 - 1, c2)
        if c1 > 0:
            total -= self.prefix_sum(r2, c1 - 1)
        if r1 > 0 and c1 > 0:
            total += self.prefix_sum(r1 - 1, c1 - 1)
        return total
''',
        [("                j -= j & -j", "                j -= 1")],
        r'''
import unittest
from grid_fenwick import GridFenwick

class GridFenwickVisibleTests(unittest.TestCase):
    def test_prefix_and_rect(self):
        g = GridFenwick(3, 4)
        g.add(0, 0, 1)
        g.add(1, 2, 5)
        g.add(2, 3, 7)
        g.add(1, 2, -2)
        self.assertEqual(g.prefix_sum(0, 0), 1)
        self.assertEqual(g.prefix_sum(1, 2), 4)
        self.assertEqual(g.rect_sum(1, 1, 2, 3), 10)
        self.assertEqual(g.rect_sum(0, 0, 0, 0), 1)

    def test_full_grid_and_boundaries(self):
        g = GridFenwick(2, 2)
        for r in range(2):
            for c in range(2):
                g.add(r, c, r * 2 + c + 1)
        self.assertEqual(g.prefix_sum(1, 1), 10)
        self.assertEqual(g.rect_sum(0, 1, 1, 1), 6)
        self.assertEqual(g.rect_sum(1, 0, 1, 1), 7)

    def test_errors(self):
        g = GridFenwick(2, 3)
        with self.assertRaises(ValueError):
            GridFenwick(0, 2)
        with self.assertRaises(IndexError):
            g.add(2, 0, 1)
        with self.assertRaises(IndexError):
            g.prefix_sum(0, -1)
        with self.assertRaises(ValueError):
            g.rect_sum(1, 0, 0, 1)
''',
        r'''
from grid_fenwick import GridFenwick

class GridFenwickHiddenTests(unittest.TestCase):
    def test_randomized_against_naive_grid(self):
        import random
        rng = random.Random(3707)
        rows, cols = 6, 7
        g = GridFenwick(rows, cols)
        grid = [[0] * cols for _ in range(rows)]
        for _ in range(260):
            if rng.random() < 0.6:
                r = rng.randrange(rows)
                c = rng.randrange(cols)
                delta = rng.randrange(-8, 9)
                g.add(r, c, delta)
                grid[r][c] += delta
            else:
                r1 = rng.randrange(rows)
                r2 = rng.randrange(r1, rows)
                c1 = rng.randrange(cols)
                c2 = rng.randrange(c1, cols)
                expected = sum(grid[r][c] for r in range(r1, r2 + 1)
                               for c in range(c1, c2 + 1))
                self.assertEqual(g.rect_sum(r1, c1, r2, c2), expected)
                self.assertEqual(g.prefix_sum(r2, c2),
                                 sum(grid[r][c] for r in range(r2 + 1)
                                     for c in range(c2 + 1)))

    def test_single_cell_and_validation(self):
        g = GridFenwick(1, 1)
        self.assertEqual(g.prefix_sum(0, 0), 0)
        g.add(0, 0, 4)
        g.add(0, 0, -1)
        self.assertEqual(g.rect_sum(0, 0, 0, 0), 3)
        with self.assertRaises(ValueError):
            GridFenwick(2, True)
        with self.assertRaises(IndexError):
            g.prefix_sum(1, 0)
        with self.assertRaises(IndexError):
            g.rect_sum(0, 0, 1, 0)
        g2 = GridFenwick(1, 2)
        with self.assertRaises(ValueError):
            g2.rect_sum(0, 1, 0, 0)
        with self.assertRaises(IndexError):
            g2.rect_sum(0, 0, 0, 2)
''',
        r'''
The catalog system in grid_fenwick.py stores counts on a 2D shelf grid and needs 2D prefix/rectangle sums with point updates.

Implement class GridFenwick:
- __init__(rows, cols): positive int dimensions (bool rejected), else ValueError. Grid starts all zeros.
- add(row, col, delta): add delta to 0-based cell. Non-int or out-of-range indices raise IndexError. Delta may be negative.
- prefix_sum(row, col): inclusive sum of the rectangle [0..row] x [0..col]. Non-int/out-of-range indices raise IndexError.
- rect_sum(r1, c1, r2, c2): inclusive rectangle [r1..r2] x [c1..c2]. First validate all four are ints and within bounds (IndexError), then if r1 > r2 or c1 > c2 raise ValueError.
- Use a 2D Fenwick tree (or any correct standard-library structure) so updates and queries are fast; counts can be negative after updates.

Use only the standard library. Visible tests cover basic sums; hidden tests run randomized updates/queries against a naive 2D array and check 1x1 grids and validation.
''',
    )

    add_task('E', 3, 'route_list', 'Courier Doubly Linked Route List', r'''
class _Node:
    __slots__ = ('key', 'prev', 'next')
    def __init__(self, key):
        self.key = key
        self.prev = None
        self.next = None


class RouteList:
    def __init__(self, items=()):
        self._map = {}
        self._head = None
        self._tail = None
        self._size = 0
        for item in items:
            self.append(item)

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return key in self._map

    def __iter__(self):
        cur = self._head
        while cur is not None:
            yield cur.key
            cur = cur.next

    def _link_between(self, node, prev, nxt):
        node.prev = prev
        node.next = nxt
        if prev is not None:
            prev.next = node
        else:
            self._head = node
        if nxt is not None:
            nxt.prev = node
        else:
            self._tail = node
        self._map[node.key] = node
        self._size += 1

    def _unlink(self, node):
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self._head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self._tail = node.prev
        del self._map[node.key]
        self._size -= 1
        node.prev = None
        node.next = None
        return node

    def append(self, key):
        if key in self._map:
            raise ValueError(f'duplicate key: {key}')
        self._link_between(_Node(key), self._tail, None)

    def prepend(self, key):
        if key in self._map:
            raise ValueError(f'duplicate key: {key}')
        self._link_between(_Node(key), None, self._head)

    def insert_after(self, existing, key):
        if existing not in self._map:
            raise KeyError(existing)
        if key in self._map:
            raise ValueError(f'duplicate key: {key}')
        node = self._map[existing]
        self._link_between(_Node(key), node, node.next)

    def insert_before(self, existing, key):
        if existing not in self._map:
            raise KeyError(existing)
        if key in self._map:
            raise ValueError(f'duplicate key: {key}')
        node = self._map[existing]
        self._link_between(_Node(key), node.prev, node)

    def remove(self, key):
        if key not in self._map:
            raise KeyError(key)
        self._unlink(self._map[key])

    def move_to_front(self, key):
        if key not in self._map:
            raise KeyError(key)
        node = self._map[key]
        if node is self._head:
            return
        self._unlink(node)
        self._link_between(node, None, self._head)

    def move_to_back(self, key):
        if key not in self._map:
            raise KeyError(key)
        node = self._map[key]
        if node is self._tail:
            return
        self._unlink(node)
        self._link_between(node, self._tail, None)

    def rotate(self, k):
        if type(k) is not int:
            raise ValueError('k must be an int')
        if self._size <= 1:
            return
        steps = k % self._size
        for _ in range(steps):
            node = self._unlink(self._head)
            self._link_between(node, self._tail, None)

    def reverse(self):
        cur = self._head
        self._head, self._tail = self._tail, self._head
        while cur is not None:
            nxt = cur.next
            cur.prev, cur.next = cur.next, cur.prev
            cur = nxt

    def to_list(self):
        return list(self)
''',
        [("        self._link_between(_Node(key), node, node.next)",
          "        self._link_between(_Node(key), node.prev, node)")],
        r'''
import unittest
from route_list import RouteList

class RouteListVisibleTests(unittest.TestCase):
    def test_append_prepend_insert(self):
        r = RouteList(['a', 'b'])
        self.assertEqual(r.to_list(), ['a', 'b'])
        r.prepend('z')
        r.insert_after('a', 'x')
        r.insert_before('a', 'w')
        r.append('c')
        self.assertEqual(r.to_list(), ['z', 'w', 'a', 'x', 'b', 'c'])
        self.assertEqual(len(r), 6)
        self.assertIn('x', r)

    def test_moves_rotate_reverse_remove(self):
        r = RouteList(['a', 'b', 'c', 'd'])
        r.move_to_back('a')
        self.assertEqual(r.to_list(), ['b', 'c', 'd', 'a'])
        r.move_to_front('d')
        self.assertEqual(r.to_list(), ['d', 'b', 'c', 'a'])
        r.rotate(1)
        self.assertEqual(r.to_list(), ['b', 'c', 'a', 'd'])
        r.rotate(-2)
        self.assertEqual(r.to_list(), ['a', 'd', 'b', 'c'])
        r.reverse()
        self.assertEqual(r.to_list(), ['c', 'b', 'd', 'a'])
        r.remove('b')
        self.assertEqual(r.to_list(), ['c', 'd', 'a'])

    def test_errors(self):
        r = RouteList(['a'])
        with self.assertRaises(ValueError):
            r.append('a')
        with self.assertRaises(ValueError):
            r.prepend('a')
        with self.assertRaises(KeyError):
            r.insert_after('missing', 'b')
        with self.assertRaises(KeyError):
            r.remove('missing')
        with self.assertRaises(KeyError):
            r.move_to_front('missing')
        with self.assertRaises(ValueError):
            r.rotate(1.5)
''',
        r'''
from route_list import RouteList

class RouteListHiddenTests(unittest.TestCase):
    def test_randomized_against_list_model(self):
        import random
        rng = random.Random(4040)
        r = RouteList()
        model = []
        for _ in range(350):
            op = rng.choice(['append', 'prepend', 'insert_after', 'insert_before',
                             'remove', 'move_front', 'move_back', 'rotate', 'reverse'])
            key = f's{rng.randrange(12)}'
            if op == 'append':
                if key in model:
                    with self.assertRaises(ValueError):
                        r.append(key)
                else:
                    r.append(key); model.append(key)
            elif op == 'prepend':
                if key in model:
                    with self.assertRaises(ValueError):
                        r.prepend(key)
                else:
                    r.prepend(key); model.insert(0, key)
            elif op in ('insert_after', 'insert_before'):
                existing = rng.choice(model) if model else 'missing'
                if key in model:
                    with self.assertRaises(ValueError):
                        getattr(r, op)(existing, key)
                elif existing not in model:
                    with self.assertRaises(KeyError):
                        getattr(r, op)(existing, key)
                else:
                    getattr(r, op)(existing, key)
                    pos = model.index(existing)
                    model.insert(pos + (1 if op == 'insert_after' else 0), key)
            elif op == 'remove':
                if key in model:
                    r.remove(key); model.remove(key)
                else:
                    with self.assertRaises(KeyError):
                        r.remove(key)
            elif op == 'move_front':
                if key in model:
                    r.move_to_front(key); model.remove(key); model.insert(0, key)
                else:
                    with self.assertRaises(KeyError):
                        r.move_to_front(key)
            elif op == 'move_back':
                if key in model:
                    r.move_to_back(key); model.remove(key); model.append(key)
                else:
                    with self.assertRaises(KeyError):
                        r.move_to_back(key)
            elif op == 'rotate':
                k = rng.randrange(-15, 16)
                r.rotate(k)
                if model:
                    steps = k % len(model)
                    model = model[steps:] + model[:steps]
            else:
                r.reverse(); model.reverse()
            self.assertEqual(r.to_list(), model)
            self.assertEqual(len(r), len(model))

    def test_empty_and_single_edges(self):
        r = RouteList()
        r.rotate(5)
        r.reverse()
        self.assertEqual(r.to_list(), [])
        self.assertEqual(len(r), 0)
        r.append(None)
        self.assertEqual(r.to_list(), [None])
        r.rotate(3)
        self.assertEqual(r.to_list(), [None])
        self.assertIn(None, r)
        r.remove(None)
        self.assertEqual(r.to_list(), [])
        with self.assertRaises(ValueError):
            r.rotate(True)
''',
        r'''
The courier dispatch board keeps an ordered route of unique stop keys in route_list.py using a doubly linked list.

Implement class RouteList:
- __init__(items=()): append initial items in order; duplicate item raises ValueError.
- append(key), prepend(key): add at back/front; duplicate raises ValueError.
- insert_after(existing, key), insert_before(existing, key): insert relative to existing; missing existing raises KeyError; duplicate key raises ValueError.
- remove(key): remove; missing raises KeyError.
- move_to_front(key), move_to_back(key): move existing node; missing raises KeyError; moving an already-front/back item is a no-op.
- rotate(k): rotate left by k positions (front moves to back). Negative k rotates right; empty/single list unaffected. k must be an int (bool rejected), else ValueError.
- reverse(): reverse order in place.
- to_list(): front-to-back list; __len__ and __contains__; iteration yields keys front-to-back.
- Keys are unique and may be any hashable value, including None.

Use only the standard library. Visible tests check list operations; hidden tests run randomized operations against a list model, including None key and validation.
''',
    )

    add_task('E', 4, 'rollback_dsu', 'Microgrid Rollback Disjoint Set', r'''
class RollbackDSU:
    def __init__(self, n):
        if type(n) is not int or n < 0:
            raise ValueError('n must be a non-negative int')
        self._n = n
        self._parent = list(range(n))
        self._size = [1] * n
        self._history = []

    def _check(self, x):
        if type(x) is not int or x < 0 or x >= self._n:
            raise IndexError('node out of range')

    def find(self, x):
        self._check(x)
        while self._parent[x] != x:
            x = self._parent[x]
        return x

    def union(self, a, b):
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return False
        if self._size[ra] < self._size[rb] or (self._size[ra] == self._size[rb] and ra > rb):
            ra, rb = rb, ra
        self._history.append((rb, ra, self._size[ra]))
        self._parent[rb] = ra
        self._size[ra] += self._size[rb]
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)

    def size(self, x):
        return self._size[self.find(x)]

    def component_count(self):
        return sum(1 for i in range(self._n) if self._parent[i] == i)

    def components(self):
        groups = {}
        for i in range(self._n):
            groups.setdefault(self.find(i), []).append(i)
        return sorted((sorted(members) for members in groups.values()), key=lambda g: g[0])

    def snapshot(self):
        return len(self._history)

    def rollback(self, token):
        if type(token) is not int or token < 0 or token > len(self._history):
            raise ValueError('invalid snapshot token')
        while len(self._history) > token:
            rb, ra, old_size = self._history.pop()
            self._parent[rb] = rb
            self._size[ra] = old_size
''',
        [("        while self._parent[x] != x:\n            x = self._parent[x]\n        return x",
          "        while self._parent[x] != x:\n            self._parent[x] = self._parent[self._parent[x]]\n            x = self._parent[x]\n        return x")],
        r'''
import unittest
from rollback_dsu import RollbackDSU

class RollbackDSUVisibleTests(unittest.TestCase):
    def test_snapshot_rollback_restores_partition(self):
        d = RollbackDSU(4)
        self.assertTrue(d.union(0, 1))
        self.assertTrue(d.union(2, 3))
        token = d.snapshot()
        self.assertTrue(d.union(0, 2))
        self.assertEqual(d.size(3), 4)
        self.assertEqual(d.find(3), 0)
        d.rollback(token)
        self.assertTrue(d.connected(2, 3))
        self.assertFalse(d.connected(0, 2))
        self.assertEqual(d.size(2), 2)
        self.assertEqual(d.component_count(), 2)
        self.assertEqual(d.components(), [[0, 1], [2, 3]])

    def test_nested_rollbacks(self):
        d = RollbackDSU(5)
        t0 = d.snapshot()
        d.union(0, 1)
        t1 = d.snapshot()
        d.union(1, 2)
        d.union(3, 4)
        d.rollback(t1)
        self.assertTrue(d.connected(0, 1))
        self.assertFalse(d.connected(1, 2))
        self.assertFalse(d.connected(3, 4))
        d.rollback(t0)
        self.assertEqual(d.component_count(), 5)

    def test_errors(self):
        with self.assertRaises(ValueError):
            RollbackDSU(-1)
        d = RollbackDSU(2)
        with self.assertRaises(IndexError):
            d.find(2)
        with self.assertRaises(ValueError):
            d.rollback(1)
        d.union(0, 1)
        with self.assertRaises(ValueError):
            d.rollback(-1)
''',
        r'''
from rollback_dsu import RollbackDSU

class RollbackDSUHiddenTests(unittest.TestCase):
    def test_randomized_snapshots_against_partitions(self):
        import random
        rng = random.Random(4545)
        n = 12
        d = RollbackDSU(n)
        partition = [{i} for i in range(n)]
        states = [frozenset(frozenset(s) for s in partition)]
        history = 0
        for _ in range(250):
            r = rng.random()
            if r < 0.55:
                a = rng.randrange(n)
                b = rng.randrange(n)
                sa = next(s for s in partition if a in s)
                sb = next(s for s in partition if b in s)
                merged = d.union(a, b)
                if sa is sb:
                    self.assertFalse(merged)
                else:
                    self.assertTrue(merged)
                    sa.update(sb)
                    partition = [s for s in partition if s is not sb]
                    history += 1
                    states.append(frozenset(frozenset(s) for s in partition))
            elif r < 0.7:
                a = rng.randrange(n)
                root = d.find(a)
                self.assertTrue(0 <= root < n)
                self.assertEqual(d.size(a), len(next(s for s in partition if a in s)))
            elif r < 0.85:
                token = d.snapshot()
                self.assertEqual(token, history)
                target = rng.randrange(0, history + 1)
                d.rollback(target)
                history = target
                states = states[:target + 1]
                partition = [set(s) for s in states[target]]
            expected = sorted((sorted(s) for s in partition), key=lambda s: s[0])
            self.assertEqual(d.component_count(), len(partition))
            self.assertEqual(d.components(), expected)

    def test_no_compression_corruption_after_rollback(self):
        d = RollbackDSU(6)
        d.union(0, 1)
        d.union(2, 3)
        d.union(4, 5)
        tok = d.snapshot()
        d.union(0, 2)
        d.union(2, 4)
        for i in range(6):
            d.find(i)
        d.rollback(tok)
        self.assertEqual(d.components(), [[0, 1], [2, 3], [4, 5]])
        self.assertEqual(d.size(5), 2)
        d.union(1, 3)
        self.assertEqual(d.components(), [[0, 1, 2, 3], [4, 5]])

    def test_empty_and_errors(self):
        d = RollbackDSU(0)
        self.assertEqual(d.snapshot(), 0)
        self.assertEqual(d.components(), [])
        d.rollback(0)
        with self.assertRaises(IndexError):
            d.find(0)
        with self.assertRaises(ValueError):
            d.rollback(1)
        with self.assertRaises(ValueError):
            RollbackDSU(True)
''',
        r'''
The microgrid switching controller needs a rollback-capable disjoint-set structure in rollback_dsu.py to evaluate temporary feeder ties and then revert them.

Implement class RollbackDSU:
- __init__(n): non-negative int node count (0 allowed, bool rejected), else ValueError.
- find(x): return root representative. IMPORTANT: do not use path compression, and do not mutate any state during find, so rollbacks remain exact. Non-int/out-of-range x raises IndexError.
- union(a, b): merge components by size and return True if merged, False if already connected. Validate nodes via IndexError.
- connected(a, b), size(x), components() (sorted member lists sorted by minimum member), component_count() behave like a normal DSU.
- snapshot(): return an integer token equal to the number of successful unions so far.
- rollback(token): undo all successful unions after token, restoring exact parent/size state. token must be an int with 0 <= token <= current history length, else ValueError. Tokens beyond the current history become invalid after rolling back.

Use only the standard library. Visible tests check nested rollback; hidden tests run randomized unions/snapshots/rollbacks against a partition model and explicitly test that find/query operations do not corrupt a later rollback.
''',
    )

    add_task('E', 5, 'run_length', 'Production Run-Length Sequence', r'''
class RunLengthSequence:
    def __init__(self, items=()):
        self._runs = []
        for value in items:
            self.append(value)

    @staticmethod
    def _build(items):
        runs = []
        for value in items:
            if runs and runs[-1][0] == value:
                runs[-1][1] += 1
            else:
                runs.append([value, 1])
        return runs

    def __len__(self):
        return sum(count for _, count in self._runs)

    def append(self, value, count=1):
        if type(count) is not int or count < 1:
            raise ValueError('count must be a positive int')
        if self._runs and self._runs[-1][0] == value:
            self._runs[-1][1] += count
        else:
            self._runs.append([value, count])

    def extend(self, values):
        for value in values:
            self.append(value)

    def assign(self, start, end, value):
        n = len(self)
        if type(start) is not int or type(end) is not int:
            raise ValueError('bounds must be ints')
        if start < 0 or end > n or start > end:
            raise ValueError('invalid bounds')
        if start == end:
            return
        items = self.to_list()
        items[start:end] = [value] * (end - start)
        self._runs = self._build(items)

    def count(self, value):
        return sum(count for v, count in self._runs if v == value)

    def runs(self):
        return [(value, count) for value, count in self._runs]

    def to_list(self):
        out = []
        for value, count in self._runs:
            out.extend([value] * count)
        return out
''',
        [("        if self._runs and self._runs[-1][0] == value:",
          "        if self._runs and self._runs[-1][0] == value and count > 1:")],
        r'''
import unittest
from run_length import RunLengthSequence

class RunLengthSequenceVisibleTests(unittest.TestCase):
    def test_init_append_and_runs(self):
        r = RunLengthSequence(['A', 'A', 'B', 'A'])
        self.assertEqual(len(r), 4)
        self.assertEqual(r.runs(), [('A', 2), ('B', 1), ('A', 1)])
        r.append('A', 2)
        self.assertEqual(r.runs(), [('A', 2), ('B', 1), ('A', 3)])
        self.assertEqual(r.count('A'), 5)
        self.assertEqual(r.to_list(), ['A', 'A', 'B', 'A', 'A', 'A'])
        r.extend(['B', 'B', 'C'])
        self.assertEqual(len(r), 9)
        self.assertEqual(r.runs(), [('A', 2), ('B', 1), ('A', 3), ('B', 2), ('C', 1)])

    def test_assign_splits_and_coalesces(self):
        r = RunLengthSequence(list('AAABBBCCC'))
        r.assign(2, 7, 'A')
        self.assertEqual(r.runs(), [('A', 7), ('C', 2)])
        r.assign(5, 6, 'B')
        self.assertEqual(r.runs(), [('A', 5), ('B', 1), ('A', 1), ('C', 2)])
        self.assertEqual(r.count('A'), 6)
        r.assign(0, 0, 'Z')
        self.assertEqual(len(r), 9)

    def test_errors(self):
        r = RunLengthSequence(['x'])
        with self.assertRaises(ValueError):
            r.append('y', 0)
        with self.assertRaises(ValueError):
            r.assign(-1, 1, 'z')
        with self.assertRaises(ValueError):
            r.assign(0, 2, 'z')
        with self.assertRaises(ValueError):
            r.assign(2, 1, 'z')
''',
        r'''
from run_length import RunLengthSequence

class RunLengthSequenceHiddenTests(unittest.TestCase):
    def test_randomized_against_list_model(self):
        import random
        rng = random.Random(4848)
        r = RunLengthSequence()
        model = []
        alphabet = ['A', 'B', 'C']
        for _ in range(280):
            op = rng.choice(['append', 'extend', 'assign', 'count', 'runs'])
            if op == 'append':
                value = rng.choice(alphabet)
                count = rng.randrange(1, 5)
                r.append(value, count)
                model.extend([value] * count)
            elif op == 'extend':
                values = [rng.choice(alphabet) for _ in range(rng.randrange(0, 5))]
                r.extend(values)
                model.extend(values)
            elif op == 'assign':
                start = rng.randrange(len(model) + 1)
                end = rng.randrange(start, len(model) + 1)
                value = rng.choice(alphabet)
                r.assign(start, end, value)
                model[start:end] = [value] * (end - start)
            elif op == 'count':
                value = rng.choice(alphabet)
                self.assertEqual(r.count(value), model.count(value))
            else:
                runs = r.runs()
                for (v1, c1), (v2, c2) in zip(runs, runs[1:]):
                    self.assertNotEqual(v1, v2)
                    self.assertGreater(c1, 0)
                    self.assertGreater(c2, 0)
                rebuilt = []
                for value, count in runs:
                    rebuilt.extend([value] * count)
                self.assertEqual(rebuilt, model)
            self.assertEqual(len(r), len(model))
            self.assertEqual(r.to_list(), model)

    def test_empty_and_errors(self):
        r = RunLengthSequence()
        self.assertEqual(r.runs(), [])
        self.assertEqual(r.count('A'), 0)
        r.append('A', 3)
        r.assign(0, 3, 'A')
        self.assertEqual(r.runs(), [('A', 3)])
        with self.assertRaises(ValueError):
            r.append('A', True)
        with self.assertRaises(ValueError):
            r.assign(0.0, 1, 'B')
        with self.assertRaises(ValueError):
            r.assign(0, 4, 'B')
''',
        r'''
The production line status log in run_length.py stores sequences in run-length encoded form while supporting range assignment.

Implement class RunLengthSequence:
- __init__(items=()): build from an iterable of values, coalescing adjacent equal values into runs.
- append(value, count=1): append count copies of value. count must be a positive int (bool rejected), else ValueError. Adjacent runs with the same value MUST coalesce.
- extend(values): append each value once, coalescing as needed.
- assign(start, end, value): replace elements in half-open index range [start, end) with value, preserving sequence length. Bounds must be non-negative ints with 0 <= start <= end <= len; invalid bounds raise ValueError. Adjacent equal runs before/after/inside must coalesce. Empty range is a no-op.
- count(value): total occurrences of value.
- runs(): list of (value, count) tuples with positive counts and no two adjacent runs sharing a value.
- to_list(): expanded list; __len__ returns total sequence length.

Use only the standard library. Visible tests cover append and assignment; hidden tests run randomized operations against a list model and verify run invariants/validation.
''',
    )

    add_task('E', 6, 'grade_median', 'University Running Median Tracker', r'''
import heapq


class MedianTracker:
    def __init__(self):
        self._low = []
        self._high = []
        self._size = 0

    def __len__(self):
        return self._size

    def add(self, value):
        self._size += 1
        if not self._low or value <= -self._low[0]:
            heapq.heappush(self._low, -value)
        else:
            heapq.heappush(self._high, value)
        if len(self._low) > len(self._high) + 1:
            heapq.heappush(self._high, -heapq.heappop(self._low))
        elif len(self._high) > len(self._low):
            heapq.heappush(self._low, -heapq.heappop(self._high))

    def median(self):
        if self._size == 0:
            raise ValueError('no values')
        if len(self._low) > len(self._high):
            return -self._low[0]
        return (-self._low[0] + self._high[0]) / 2
''',
        [("            heapq.heappush(self._high, -heapq.heappop(self._low))",
          "            heapq.heappush(self._high, heapq.heappop(self._low))")],
        r'''
import unittest
from grade_median import MedianTracker

class MedianTrackerVisibleTests(unittest.TestCase):
    def test_running_median(self):
        t = MedianTracker()
        self.assertEqual(len(t), 0)
        t.add(5)
        self.assertEqual(t.median(), 5)
        t.add(3)
        self.assertEqual(t.median(), 4.0)
        t.add(1)
        self.assertEqual(t.median(), 3)
        t.add(9)
        self.assertEqual(t.median(), 4.0)

    def test_negatives_and_duplicates(self):
        t = MedianTracker()
        for v in [-5, -5, 10, -2]:
            t.add(v)
        self.assertEqual(t.median(), -3.5)
        t.add(100)
        self.assertEqual(t.median(), -2)

    def test_empty_error(self):
        t = MedianTracker()
        with self.assertRaises(ValueError):
            t.median()
        self.assertEqual(len(t), 0)
''',
        r'''
from grade_median import MedianTracker

class MedianTrackerHiddenTests(unittest.TestCase):
    def test_randomized_running_medians(self):
        import random
        rng = random.Random(5151)
        t = MedianTracker()
        seen = []
        for _ in range(250):
            value = rng.randrange(-30, 31)
            t.add(value)
            seen.append(value)
            ordered = sorted(seen)
            n = len(ordered)
            expected = ordered[n // 2] if n % 2 == 1 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
            self.assertEqual(t.median(), expected)
            self.assertEqual(len(t), n)

    def test_alternating_extremes_and_duplicates(self):
        t = MedianTracker()
        values = [1, 100, -50, 100, 100, -50, 0, 7]
        for length, value in enumerate(values, 1):
            t.add(value)
            ordered = sorted(values[:length])
            n = len(ordered)
            expected = ordered[n // 2] if n % 2 == 1 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
            self.assertEqual(t.median(), expected)
        with self.assertRaises(ValueError):
            MedianTracker().median()
''',
        r'''
The university analytics office in grade_median.py needs a streaming tracker that reports the median of all scores seen so far after each insertion.

Implement class MedianTracker:
- add(value): insert a numeric score (negative values and duplicates allowed).
- median(): return the middle value when count is odd, or the arithmetic mean of the two middle values as a float when count is even. Values should be exact (integers returned as int for odd count). Empty tracker raises ValueError.
- __len__ returns number of inserted values.
- Maintain two balanced heaps so median() is O(1) and add() is O(log n).

Use only the standard library. Visible tests cover a short sequence and negatives; hidden tests compare medians after every insertion on randomized and extreme/duplicate sequences.
''',
    )

    add_task('E', 7, 'slru_cache', 'Credit Segmented LRU Cache', r'''
from collections import OrderedDict


class SLRUCache:
    def __init__(self, capacity, protected_capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive int')
        if type(protected_capacity) is not int or not (0 <= protected_capacity < capacity):
            raise ValueError('protected_capacity must be in [0, capacity)')
        self._capacity = capacity
        self._protected_capacity = protected_capacity
        self._prob = OrderedDict()
        self._prot = OrderedDict()

    def __len__(self):
        return len(self._prob) + len(self._prot)

    def __contains__(self, key):
        return key in self._prob or key in self._prot

    def get(self, key):
        if key in self._prot:
            self._prot.move_to_end(key)
            return self._prot[key]
        if key not in self._prob:
            raise KeyError(key)
        value = self._prob.pop(key)
        self._prot[key] = value
        if len(self._prot) > self._protected_capacity:
            dkey, dval = self._prot.popitem(last=False)
            self._prob[dkey] = dval
        return value

    def put(self, key, value):
        if key in self._prot:
            self._prot[key] = value
            self._prot.move_to_end(key)
            return
        if key in self._prob:
            self._prob[key] = value
            self._prob.move_to_end(key)
            return
        self._prob[key] = value
        while len(self) > self._capacity:
            if self._prob:
                self._prob.popitem(last=False)
            else:
                self._prot.popitem(last=False)

    def peek(self, key):
        if key in self._prot:
            return self._prot[key]
        if key in self._prob:
            return self._prob[key]
        raise KeyError(key)

    def delete(self, key):
        if key in self._prot:
            del self._prot[key]
            return True
        if key in self._prob:
            del self._prob[key]
            return True
        return False

    def segments(self):
        return (list(reversed(self._prob)), list(reversed(self._prot)))
''',
        [("            dkey, dval = self._prot.popitem(last=False)",
          "            dkey, dval = self._prot.popitem(last=True)")],
        r'''
import unittest
from slru_cache import SLRUCache

class SLRUCacheVisibleTests(unittest.TestCase):
    def test_promotion_and_demotion_segments(self):
        c = SLRUCache(4, 2)
        c.put('a', 1)
        c.put('b', 2)
        c.put('c', 3)
        self.assertEqual(c.segments(), (['c', 'b', 'a'], []))
        self.assertEqual(c.get('a'), 1)
        self.assertEqual(c.segments(), (['c', 'b'], ['a']))
        self.assertEqual(c.get('b'), 2)
        self.assertEqual(c.segments(), (['c'], ['b', 'a']))
        self.assertEqual(c.get('c'), 3)
        self.assertEqual(c.segments(), (['a'], ['c', 'b']))
        self.assertEqual(c.peek('a'), 1)
        self.assertEqual(c.segments(), (['a'], ['c', 'b']))

    def test_eviction_and_updates(self):
        c = SLRUCache(3, 1)
        c.put('a', 1)
        c.put('b', 2)
        c.put('c', 3)
        self.assertEqual(c.get('a'), 1)
        self.assertEqual(c.segments(), (['c', 'b'], ['a']))
        c.put('d', 4)
        self.assertEqual(c.segments(), (['d', 'c'], ['a']))
        self.assertNotIn('b', c)
        c.put('c', 30)
        self.assertEqual(c.peek('c'), 30)
        self.assertEqual(c.segments(), (['c', 'd'], ['a']))
        self.assertTrue(c.delete('a'))
        self.assertFalse(c.delete('a'))

    def test_zero_protected_and_errors(self):
        c = SLRUCache(2, 0)
        c.put('a', 1)
        c.put('b', 2)
        self.assertEqual(c.segments(), (['b', 'a'], []))
        self.assertEqual(c.get('a'), 1)
        self.assertEqual(c.segments(), (['a', 'b'], []))
        with self.assertRaises(KeyError):
            c.get('missing')
        with self.assertRaises(KeyError):
            c.peek('missing')
        with self.assertRaises(ValueError):
            SLRUCache(3, 3)
        with self.assertRaises(ValueError):
            SLRUCache(0, 0)
''',
        r'''
from slru_cache import SLRUCache

class SLRUCacheHiddenTests(unittest.TestCase):
    def test_randomized_against_segment_model(self):
        import random
        rng = random.Random(5454)
        cap, pcap = 5, 2
        c = SLRUCache(cap, pcap)
        prob = []
        prot = []
        data = {}
        for _ in range(350):
            op = rng.choice(['put', 'put', 'get', 'peek', 'delete', 'segments'])
            key = rng.choice('abcdefghij')
            if op == 'put':
                value = rng.randrange(100)
                c.put(key, value)
                data[key] = value
                if key in prot:
                    prot.remove(key)
                    prot.append(key)
                elif key in prob:
                    prob.remove(key)
                    prob.append(key)
                else:
                    prob.append(key)
                    while len(prob) + len(prot) > cap:
                        if prob:
                            gone = prob.pop(0)
                        else:
                            gone = prot.pop(0)
                        del data[gone]
            elif op == 'get':
                if key in data:
                    self.assertEqual(c.get(key), data[key])
                    if key in prot:
                        prot.remove(key)
                        prot.append(key)
                    else:
                        prob.remove(key)
                        prot.append(key)
                        if len(prot) > pcap:
                            demoted = prot.pop(0)
                            prob.append(demoted)
                else:
                    with self.assertRaises(KeyError):
                        c.get(key)
            elif op == 'peek':
                if key in data:
                    self.assertEqual(c.peek(key), data[key])
                else:
                    with self.assertRaises(KeyError):
                        c.peek(key)
            elif op == 'delete':
                self.assertEqual(c.delete(key), key in data)
                if key in data:
                    if key in prot:
                        prot.remove(key)
                    else:
                        prob.remove(key)
                    del data[key]
            else:
                self.assertEqual(c.segments(), (list(reversed(prob)), list(reversed(prot))))
            self.assertEqual(len(c), len(data))
            self.assertEqual(c.segments(), (list(reversed(prob)), list(reversed(prot))))

    def test_fixed_demotion_and_delete_edges(self):
        c = SLRUCache(3, 2)
        c.put('x', 1)
        c.put('y', 2)
        c.put('z', 3)
        self.assertEqual(c.get('x'), 1)
        self.assertEqual(c.get('y'), 2)
        self.assertEqual(c.get('z'), 3)
        self.assertEqual(c.segments(), (['x'], ['z', 'y']))
        self.assertTrue(c.delete('x'))
        self.assertEqual(c.segments(), ([], ['z', 'y']))
        with self.assertRaises(ValueError):
            SLRUCache(4, -1)
        with self.assertRaises(ValueError):
            SLRUCache(4, True)
''',
        r'''
The credit reporting service uses a segmented LRU cache in slru_cache.py with a probation segment and a protected segment for frequently reused report keys.

Implement class SLRUCache:
- __init__(capacity, protected_capacity): capacity must be a positive int; protected_capacity must be an int with 0 <= protected_capacity < capacity (bool rejected). Otherwise ValueError.
- Two disjoint segments: probation (new keys) and protected (frequently used keys). Total live entries never exceed capacity.
- put(key, value): if key in protected, update value and move to protected MRU. If key in probation, update value and move to probation MRU (no promotion on put). For a new key, insert at probation MRU; while total size exceeds capacity, evict probation LRU (if probation nonempty) else protected LRU.
- get(key): missing raises KeyError. If in protected, move to protected MRU and return value. If in probation, remove from probation, insert at protected MRU, and if protected exceeds protected_capacity demote the protected LRU entry to probation MRU; return value.
- peek(key): return value without changing any segment or recency; missing raises KeyError.
- delete(key): remove from whichever segment, return True if present else False.
- segments(): return (probation_keys, protected_keys), each listed from MRU to LRU.
- __len__ and __contains__.

Stored values may be None. Use only the standard library. Visible tests cover promotion/demotion and eviction; hidden tests run a randomized segment-model comparison plus zero/edge protected capacities and validation.
''',
    )

# __BANKS__


def main():
    build_bank_b()
    build_bank_c()
    build_bank_d()
    build_bank_e()
    print(f'generated {len(ENTRIES)} data-structures tasks (no manifest written)')


if __name__ == '__main__':
    main()
