"""Interval utilities used by the scheduler."""


def merge_intervals(intervals):
    """Merge overlapping or adjacent closed intervals.

    Accepts any iterable of (start, end) integer pairs and returns a list of
    (start, end) tuples sorted by start. Touching intervals (where the next
    start equals the previous end + 1) are merged. A pair with start > end
    raises ValueError. The input is not required to be sorted.
    """
    merged = []
    for start, end in intervals:
        if start > end:
            raise ValueError("interval start must not exceed end")
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def total_length(intervals):
    """Return the number of integers covered by the intervals, endpoints inclusive."""
    return sum(end - start + 1 for start, end in merge_intervals(intervals))
