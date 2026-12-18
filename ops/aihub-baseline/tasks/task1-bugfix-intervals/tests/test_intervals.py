import unittest

from intervals import merge_intervals, total_length


class MergeIntervalsTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(merge_intervals([]), [])

    def test_overlapping_sorted(self):
        self.assertEqual(merge_intervals([(1, 3), (2, 5), (7, 8)]), [(1, 5), (7, 8)])

    def test_touching(self):
        self.assertEqual(merge_intervals([(1, 2), (3, 4)]), [(1, 4)])

    def test_unsorted(self):
        self.assertEqual(merge_intervals([(5, 7), (1, 3), (6, 8)]), [(1, 3), (5, 8)])

    def test_nested(self):
        self.assertEqual(merge_intervals([(1, 10), (2, 3), (4, 5)]), [(1, 10)])

    def test_degenerate(self):
        self.assertEqual(merge_intervals([(2, 2)]), [(2, 2)])

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            merge_intervals([(1, 2), (5, 3)])

    def test_does_not_mutate_input(self):
        values = [(5, 7), (1, 3)]
        merge_intervals(values)
        self.assertEqual(values, [(5, 7), (1, 3)])

    def test_total_length(self):
        self.assertEqual(total_length([(1, 3), (2, 4), (10, 10)]), 5)


if __name__ == "__main__":
    unittest.main()
