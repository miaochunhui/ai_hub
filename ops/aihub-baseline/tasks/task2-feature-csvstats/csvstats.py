"""CSV summary helper (stdlib only)."""

import json
import sys


def summarize_csv(path):
    """Summarize the numeric columns of a CSV file.

    See README.md for the exact contract.
    """
    raise NotImplementedError("implement summarize_csv")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("usage: python3 -m csvstats <csv-path>", file=sys.stderr)
        return 2
    path = argv[0]
    try:
        summary = summarize_csv(path)
    except FileNotFoundError:
        print(f"csvstats: file not found: {path}", file=sys.stderr)
        return 2
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
