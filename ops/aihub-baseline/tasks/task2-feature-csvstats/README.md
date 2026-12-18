# csvstats

Summarize numeric columns in a CSV file.

Interface (implemented in `csvstats.py`):

- `summarize_csv(path)` reads a CSV whose first row is a header. For each
  column where every non-empty cell parses as a float, it returns an entry
  `{"count": int, "min": float, "max": float, "mean": float}`. Empty or
  whitespace-only cells are ignored. A column with no numeric values is
  omitted; a column mixing numeric and non-numeric non-empty cells is omitted.
  A header-only file returns `{}`. A missing file raises `FileNotFoundError`.
- `python3 -m csvstats <csv-path>` prints the summary as a JSON object to
  stdout and exits 0. On a missing file it prints an error to stderr and
  exits 2.

Run the tests:

    python3 -m unittest discover -s tests -v

Standard library only.
