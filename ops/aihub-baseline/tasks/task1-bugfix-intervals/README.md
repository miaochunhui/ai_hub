# intervals

Small interval utility library.

`merge_intervals(intervals)` merges overlapping or adjacent closed integer
intervals and returns them sorted by start as `(start, end)` tuples. Touching
intervals (for example `(1, 2)` and `(3, 4)`) are merged. Degenerate intervals
(`start == end`) are allowed. Intervals where `start > end` raise `ValueError`.

`total_length(intervals)` returns the number of integers covered by the merged
intervals (endpoints inclusive).

Run the tests:

    python3 -m unittest discover -s tests -v
