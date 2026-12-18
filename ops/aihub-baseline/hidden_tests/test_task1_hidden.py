import os
import sys
import unittest

sys.path.insert(0, os.environ["BASELINE_REPO"])

from intervals import merge_intervals, total_length


class HiddenMergeIntervalsTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(merge_intervals([]), [])

    def test_unsorted_overlap(self):
        self.assertEqual(merge_intervals([(5, 7), (1, 3), (6, 8)]), [(1, 3), (5, 8)])

    def test_unsorted_adjacent(self):
        self.assertEqual(merge_intervals([(10, 12), (1, 2), (3, 4)]), [(1, 4), (10, 12)])

    def test_negatives_and_chain(self):
        self.assertEqual(merge_intervals([(-5, -1), (-10, -5), (0, 2), (-3, 3)]), [(-10, 3)])

    def test_nested_and_duplicates(self):
        self.assertEqual(merge_intervals([(2, 2), (2, 2), (1, 10), (3, 4)]), [(1, 10)])

    def test_degenerate_preserved(self):
        self.assertEqual(merge_intervals([(9, 9), (1, 1)]), [(1, 1), (9, 9)])

    def test_touching_unsorted(self):
        self.assertEqual(merge_intervals([(7, 8), (1, 3), (4, 5)]), [(1, 5), (7, 8)])

    def test_returns_tuples(self):
        result = merge_intervals([(2, 4), (1, 2)])
        self.assertEqual(result, [(1, 4)])
        for item in result:
            self.assertIsInstance(item, tuple)

    def test_invalid_unsorted(self):
        with self.assertRaises(ValueError):
            merge_intervals([(10, 12), (5, 3)])

    def test_generator_input(self):
        self.assertEqual(merge_intervals(x for x in [(5, 7), (1, 3), (6, 8)]), [(1, 3), (5, 8)])

    def test_input_not_mutated(self):
        values = [(5, 7), (1, 3), (6, 8)]
        old = list(values)
        merge_intervals(values)
        self.assertEqual(values, old)

    def test_total_length_unsorted(self):
        self.assertEqual(total_length([(5, 7), (1, 3), (2, 4)]), 7)

    def test_total_length_empty(self):
        self.assertEqual(total_length([]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
