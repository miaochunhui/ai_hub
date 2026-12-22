#!/usr/bin/env python3
import sys, textwrap
sys.path.insert(0, "/tmp")
from bank_common import emit, TASKS, THEMES, hidden_preamble

CATEGORY = "cli-tool"
TASK_IDS = TASKS[CATEGORY]
BANKS = ["B", "C", "D", "E"]

STUB = r'''#!/usr/bin/env python3
"""CLI tool stub. Implement the contract described in the task prompt."""
import sys


def main(argv=None):
    print("not implemented", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
'''

VISIBLE_HEAD = r'''import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tool.py"


def run_cli(args, stdin_text=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin_text,
        text=True,
        capture_output=True,
    )


def json_out(result):
    if result.returncode != 0:
        raise AssertionError(f"exit {result.returncode}: {result.stderr}")
    return json.loads(result.stdout)
'''

HIDDEN_HEAD = r'''import json
import subprocess
import tempfile
from pathlib import Path

SCRIPT = Path(REPO) / "tool.py"


def run_cli(args, stdin_text=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin_text,
        text=True,
        capture_output=True,
    )


def json_out(result):
    if result.returncode != 0:
        raise AssertionError(f"exit {result.returncode}: {result.stderr}")
    return json.loads(result.stdout)
'''

REGISTRY = []


def make_visible(methods):
    body = textwrap.indent(textwrap.dedent(methods).strip("\n"), "    ")
    return VISIBLE_HEAD + "\n\nclass TestCliVisible(unittest.TestCase):\n" + body + "\n"


def make_hidden(methods):
    body = textwrap.indent(textwrap.dedent(methods).strip("\n"), "    ")
    return hidden_preamble() + HIDDEN_HEAD + "\n\nclass TestCliHidden(unittest.TestCase):\n" + body + "\n"


def add_task(bank, task_id, slug, title, prompt, ref_code, visible_methods, hidden_methods):
    theme = THEMES[bank][TASK_IDS.index(task_id)]
    prompt_text = f"# {title}\n\nTheme: {theme}.\n\n{prompt.strip()}\n"
    repo_files = {
        "tool.py": STUB,
        f"tests/test_{slug}.py": make_visible(visible_methods),
    }
    reference_changes = {"tool.py": ref_code}
    hidden_tests = {f"test_{slug}_hidden.py": make_hidden(hidden_methods)}
    REGISTRY.append((bank, task_id, title, prompt_text, repo_files, reference_changes, hidden_tests, theme))


# ============================================================================
# BANK B TASKS
# ============================================================================

# --- B cli-tool-02: stockctl (inventory) ---
add_task(
    "B", "cli-tool-02", "stockctl",
    "Inventory stock ledger CLI (stockctl)",
    r"""
Implement `tool.py`, a CLI that builds a per-SKU stock ledger.

Usage: `python3 tool.py INPUT [--json]`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"items": [{"sku": "A", "qty": 10}, ...], "moves": [{"sku": "A", "delta": -3}, ...]}`.
  `items` and `moves` are optional and default to empty lists. Inputs may contain extra keys (ignore them).
- Initial items: `sku` must be a non-empty string, `qty` a non-negative integer (not bool). Duplicate
  initial SKU entries are allowed and their quantities are summed.
- Moves: `sku` must be a non-empty string, `delta` an integer (may be negative; bool is invalid). A move
  for a SKU with no initial item starts from balance 0. Moves are applied in input order.
- Track `on_hand` (final balance) and `min_balance` (the smallest running balance observed, starting with
  the initial balance and updated after every move; for a SKU introduced only by moves, the starting
  balance 0 participates in the minimum).
- `status` is `NEGATIVE` if final `on_hand < 0`; else `SHORT` if `min_balance < 0`; else `OK`.
- Output rows sorted by `sku`. Without `--json`, print one tab-separated line per SKU:
  `sku<TAB>on_hand<TAB>min_balance<TAB>status`. With `--json`, print `{"items": [{"sku","on_hand","min_balance","status"}, ...]}`.
- Empty input (no items, no moves) prints nothing in text mode or `{"items": []}` in JSON mode and exits 0.
- Invalid JSON, wrong types/schema, unreadable file, unknown option, or extra positional arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    path = None
    as_json = False
    for arg in argv:
        if arg == "--json":
            as_json = True
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
    if path is None:
        raise CliError("usage: tool.py INPUT [--json]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    items = data.get("items", [])
    moves = data.get("moves", [])
    if not isinstance(items, list) or not isinstance(moves, list):
        raise CliError("items and moves must be lists")

    balances = {}
    for item in items:
        if not isinstance(item, dict):
            raise CliError("bad item record")
        sku = item.get("sku")
        qty = item.get("qty")
        if not isinstance(sku, str) or not sku or type(qty) is not int or qty < 0:
            raise CliError("bad item record")
        balances[sku] = balances.get(sku, 0) + qty

    mins = dict(balances)
    for move in moves:
        if not isinstance(move, dict):
            raise CliError("bad move record")
        sku = move.get("sku")
        delta = move.get("delta")
        if not isinstance(sku, str) or not sku or type(delta) is not int:
            raise CliError("bad move record")
        if sku not in balances:
            balances[sku] = 0
            mins[sku] = 0
        balances[sku] += delta
        if balances[sku] < mins[sku]:
            mins[sku] = balances[sku]

    rows = []
    for sku in sorted(balances):
        on_hand = balances[sku]
        min_balance = mins[sku]
        if on_hand < 0:
            status = "NEGATIVE"
        elif min_balance < 0:
            status = "SHORT"
        else:
            status = "OK"
        rows.append({
            "sku": sku,
            "on_hand": on_hand,
            "min_balance": min_balance,
            "status": status,
        })

    if as_json:
        print(json.dumps({"items": rows}, sort_keys=True))
    else:
        for row in rows:
            print(f"{row['sku']}\t{row['on_hand']}\t{row['min_balance']}\t{row['status']}")
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_basic_report_json(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "in.json"
            p.write_text(json.dumps({
                "items": [{"sku": "A", "qty": 10}, {"sku": "B", "qty": 5}],
                "moves": [{"sku": "A", "delta": -3}, {"sku": "B", "delta": 2}, {"sku": "A", "delta": -2}],
            }))
            data = json_out(run_cli([str(p), "--json"]))
        self.assertEqual(data["items"], [
            {"sku": "A", "on_hand": 5, "min_balance": 5, "status": "OK"},
            {"sku": "B", "on_hand": 7, "min_balance": 5, "status": "OK"},
        ])

    def test_statuses(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "in.json"
            p.write_text(json.dumps({
                "items": [{"sku": "A", "qty": 5}, {"sku": "B", "qty": 2}],
                "moves": [
                    {"sku": "A", "delta": -7},
                    {"sku": "B", "delta": -3},
                    {"sku": "B", "delta": 1},
                    {"sku": "C", "delta": 4},
                ],
            }))
            data = json_out(run_cli([str(p), "--json"]))
        rows = {r["sku"]: r for r in data["items"]}
        self.assertEqual(rows["A"], {"sku": "A", "on_hand": -2, "min_balance": -2, "status": "NEGATIVE"})
        self.assertEqual(rows["B"], {"sku": "B", "on_hand": 0, "min_balance": -1, "status": "SHORT"})
        self.assertEqual(rows["C"], {"sku": "C", "on_hand": 4, "min_balance": 0, "status": "OK"})

    def test_text_output_sorted(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "in.json"
            p.write_text(json.dumps({
                "items": [{"sku": "B", "qty": 1}, {"sku": "A", "qty": 2}],
                "moves": [],
            }))
            r = run_cli([str(p)])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["A\t2\t2\tOK", "B\t1\t1\tOK"])

    def test_stdin(self):
        payload = json.dumps({"items": [{"sku": "X", "qty": 3}], "moves": [{"sku": "X", "delta": -1}]})
        data = json_out(run_cli(["-", "--json"], stdin_text=payload))
        self.assertEqual(data["items"][0]["on_hand"], 2)
''',
    r'''
    def test_duplicate_initial_and_recovery(self):
        payload = json.dumps({
            "items": [{"sku": "A", "qty": 4}, {"sku": "A", "qty": 6}],
            "moves": [
                {"sku": "A", "delta": -12},
                {"sku": "A", "delta": 20},
                {"sku": "Z", "delta": 5},
            ],
        })
        data = json_out(run_cli(["-", "--json"], stdin_text=payload))
        rows = {r["sku"]: r for r in data["items"]}
        self.assertEqual(rows["A"], {"sku": "A", "on_hand": 18, "min_balance": -2, "status": "SHORT"})
        self.assertEqual(rows["Z"], {"sku": "Z", "on_hand": 5, "min_balance": 0, "status": "OK"})

    def test_empty_input(self):
        r = run_cli(["-"], stdin_text=json.dumps({}))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")
        data = json_out(run_cli(["-", "--json"], stdin_text=json.dumps({"items": [], "moves": []})))
        self.assertEqual(data, {"items": []})

    def test_invalid_inputs(self):
        r = run_cli(["-"], stdin_text="{not json")
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.strip())
        r = run_cli(["-"], stdin_text=json.dumps({"items": [{"sku": "A", "qty": -1}]}))
        self.assertEqual(r.returncode, 2)
        r = run_cli(["-"], stdin_text=json.dumps({"moves": [{"sku": "A", "delta": True}]}))
        self.assertEqual(r.returncode, 2)
        self.assertEqual(run_cli(["/no/such/file.json"]).returncode, 2)
        self.assertEqual(run_cli(["-", "--bogus"], stdin_text="{}").returncode, 2)
''',
)

# --- B cli-tool-03: apptmerge (clinic) ---
add_task(
    "B", "cli-tool-03", "apptmerge",
    "Clinic appointment overlap cluster CLI (apptmerge)",
    r"""
Implement `tool.py`, a CLI that finds overlapping appointment clusters per room.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"appointments": [{"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"}, ...]}`.
  Extra keys are ignored.
- Validate: `appointments` is a list; each `id`, `room`, `start`, `end` is a non-empty string; ids are
  unique across the whole input; timestamps match `YYYY-MM-DDTHH:MM` and are valid calendar times;
  `end` must be strictly after `start`.
- Intervals are half-open `[start, end)`: back-to-back appointments (next start == previous end) do NOT
  overlap. Within a room, sort intervals by `(start, end, id)` and form maximal transitive overlap
  clusters: when the next interval starts strictly before the current cluster's maximum end, it joins the
  cluster and the maximum end is updated; otherwise a new cluster starts.
- Only clusters containing at least 2 appointments are reported. Cluster `ids` are sorted
  lexicographically. Clusters are sorted by `room` then `ids`.
- Output JSON: `{"clusters": [{"room": "R1", "ids": ["a1", "a2"]}, ...], "count": <number of clusters>}`.
  With no conflicts, output `{"clusters": [], "count": 0}`.
- Invalid JSON/schema/timestamp/interval, duplicate id, unreadable file, or wrong arguments: print an
  error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_dt(value):
    if not isinstance(value, str) or not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def run(argv):
    if len(argv) != 1:
        raise CliError("usage: tool.py INPUT")
    path = argv[0]
    if path.startswith("-") and path != "-":
        raise CliError("usage: tool.py INPUT")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    appts = data.get("appointments")
    if not isinstance(appts, list):
        raise CliError("appointments must be a list")

    seen = set()
    by_room = {}
    for a in appts:
        if not isinstance(a, dict):
            raise CliError("bad appointment")
        aid = a.get("id")
        room = a.get("room")
        start = a.get("start")
        end = a.get("end")
        if not isinstance(aid, str) or not aid or not isinstance(room, str) or not room:
            raise CliError("bad appointment id or room")
        if aid in seen:
            raise CliError(f"duplicate appointment id: {aid}")
        seen.add(aid)
        s = parse_dt(start)
        e = parse_dt(end)
        if e <= s:
            raise CliError(f"appointment {aid}: end must be after start")
        by_room.setdefault(room, []).append((s, e, aid))

    clusters = []
    for room in sorted(by_room):
        intervals = sorted(by_room[room], key=lambda x: (x[0], x[1], x[2]))
        cur_ids = []
        cur_end = None
        for s, e, aid in intervals:
            if not cur_ids:
                cur_ids = [aid]
                cur_end = e
            elif s < cur_end:
                cur_ids.append(aid)
                if e > cur_end:
                    cur_end = e
            else:
                if len(cur_ids) >= 2:
                    clusters.append({"room": room, "ids": sorted(cur_ids)})
                cur_ids = [aid]
                cur_end = e
        if len(cur_ids) >= 2:
            clusters.append({"room": room, "ids": sorted(cur_ids)})

    clusters.sort(key=lambda c: (c["room"], c["ids"]))
    print(json.dumps({"clusters": clusters, "count": len(clusters)}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_detects_overlap(self):
        payload = json.dumps({"appointments": [
            {"id": "a2", "room": "R1", "start": "2026-03-01T09:15", "end": "2026-03-01T09:40"},
            {"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data, {"clusters": [{"room": "R1", "ids": ["a1", "a2"]}], "count": 1})

    def test_back_to_back_is_not_overlap(self):
        payload = json.dumps({"appointments": [
            {"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
            {"id": "a2", "room": "R1", "start": "2026-03-01T09:30", "end": "2026-03-01T10:00"},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data, {"clusters": [], "count": 0})

    def test_different_rooms_do_not_merge(self):
        payload = json.dumps({"appointments": [
            {"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
            {"id": "a2", "room": "R2", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data["count"], 0)
''',
    r'''
    def test_transitive_cluster_and_sorting(self):
        payload = json.dumps({"appointments": [
            {"id": "c", "room": "R2", "start": "2026-03-01T10:10", "end": "2026-03-01T10:30"},
            {"id": "a", "room": "R2", "start": "2026-03-01T09:00", "end": "2026-03-01T10:00"},
            {"id": "b", "room": "R2", "start": "2026-03-01T09:45", "end": "2026-03-01T10:15"},
            {"id": "x", "room": "R1", "start": "2026-03-01T08:00", "end": "2026-03-01T09:00"},
            {"id": "y", "room": "R1", "start": "2026-03-01T08:30", "end": "2026-03-01T08:45"},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["clusters"][0], {"room": "R1", "ids": ["x", "y"]})
        self.assertEqual(data["clusters"][1], {"room": "R2", "ids": ["a", "b", "c"]})

    def test_nested_interval_cluster(self):
        payload = json.dumps({"appointments": [
            {"id": "outer", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T12:00"},
            {"id": "inner1", "room": "R1", "start": "2026-03-01T09:30", "end": "2026-03-01T10:00"},
            {"id": "inner2", "room": "R1", "start": "2026-03-01T11:00", "end": "2026-03-01T11:30"},
            {"id": "after", "room": "R1", "start": "2026-03-01T12:00", "end": "2026-03-01T12:30"},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data, {"clusters": [{"room": "R1", "ids": ["inner1", "inner2", "outer"]}], "count": 1})

    def test_invalid_inputs(self):
        bad_interval = json.dumps({"appointments": [
            {"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:00"},
        ]})
        self.assertEqual(run_cli(["-"], stdin_text=bad_interval).returncode, 2)
        dup = json.dumps({"appointments": [
            {"id": "a1", "room": "R1", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
            {"id": "a1", "room": "R2", "start": "2026-03-01T09:00", "end": "2026-03-01T09:30"},
        ]})
        self.assertEqual(run_cli(["-"], stdin_text=dup).returncode, 2)
        bad_time = json.dumps({"appointments": [
            {"id": "a1", "room": "R1", "start": "2026-02-30T09:00", "end": "2026-03-01T09:30"},
        ]})
        self.assertEqual(run_cli(["-"], stdin_text=bad_time).returncode, 2)
''',
)

# --- B cli-tool-04: callnums (library) ---
add_task(
    "B", "cli-tool-04", "callnums",
    "Library call-number sorter CLI (callnums)",
    r"""
Implement `tool.py`, a CLI that validates and sorts library call-number records.

Usage: `python3 tool.py INPUT [--unique]`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin.
- Input is line-oriented. Blank lines and lines whose first non-whitespace character is `#` are ignored.
- Each remaining line must contain exactly two whitespace-separated fields: `<class> <author>`.
  - `<class>` matches `^\d{3}(\.\d+)*$` (three digits, then optional dot-separated digit groups).
  - `<author>` matches `^[A-Z][0-9]*$`.
- Sort key: numeric tuple of the dot-separated `<class>` segments compared element-wise (e.g. `020.2`
  -> `(20, 2)` sorts before `020.10` -> `(20, 10)`; `(5,)` sorts before `(5, 1)`), then the author string,
  then the raw class string as final tie-breaker.
- Output one normalized line `<class> <author>` per record in sorted order (preserve the original class
  text, including leading zeros; normalize internal whitespace to a single space).
- `--unique` removes duplicate normalized output lines after sorting, keeping the first in sorted order.
- If any non-comment line is malformed, print an error mentioning the 1-based line number to stderr and
  exit 2. Empty/comment-only input prints nothing and exits 0. Unknown options or missing/extra arguments:
  stderr error and exit 2.
""",
    r'''#!/usr/bin/env python3
import re
import sys


class CliError(Exception):
    pass


CLASS_RE = re.compile(r"^\d{3}(?:\.\d+)*$")
AUTHOR_RE = re.compile(r"^[A-Z][0-9]*$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def run(argv):
    path = None
    unique = False
    for arg in argv:
        if arg == "--unique":
            unique = True
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
    if path is None:
        raise CliError("usage: tool.py INPUT [--unique]")
    text = read_text(path)

    rows = []
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise CliError(f"line {idx}: expected '<class> <author>'")
        cls, author = parts
        if not CLASS_RE.match(cls) or not AUTHOR_RE.match(author):
            raise CliError(f"line {idx}: invalid call number")
        key = (tuple(int(seg) for seg in cls.split(".")), author, cls)
        rows.append((key, f"{cls} {author}"))

    rows.sort(key=lambda item: item[0])
    if unique:
        seen = set()
        result = []
        for key, line in rows:
            if line not in seen:
                seen.add(line)
                result.append((key, line))
        rows = result

    for _, line in rows:
        print(line)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_numeric_sort_order(self):
        text = "100 B\n020.10 B\n020.5 A\n020.2 A\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "020.2 A", "020.5 A", "020.10 B", "100 B",
        ])

    def test_unique_and_comments(self):
        text = "# header\n\n005.1 A\n005.1   A\n005.1 B\n"
        r = run_cli(["-", "--unique"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["005.1 A", "005.1 B"])

    def test_invalid_author(self):
        r = run_cli(["-"], stdin_text="005.1 a\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("1", r.stderr)
''',
    r'''
    def test_tuple_length_and_tiebreaker(self):
        text = "005.1 A\n005 A\n005.01 A\n005.1 A\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "005 A", "005.01 A", "005.1 A", "005.1 A",
        ])
        r = run_cli(["-", "--unique"], stdin_text=text)
        self.assertEqual(r.stdout.splitlines(), ["005 A", "005.01 A", "005.1 A"])

    def test_leading_zeros_and_authors(self):
        text = "010.2 Z9\n010.2 A\n010.2 A10\n010.2 A2\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "010.2 A", "010.2 A10", "010.2 A2", "010.2 Z9",
        ])

    def test_malformed_lines_and_empty(self):
        r = run_cli(["-"], stdin_text="\n# only comments\n")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertEqual(run_cli(["-"], stdin_text="005.1\n").returncode, 2)
        self.assertEqual(run_cli(["-"], stdin_text="5.1 A\n").returncode, 2)
        self.assertEqual(run_cli(["-"], stdin_text="005.1 A extra\n").returncode, 2)
        self.assertEqual(run_cli(["-", "--bad"], stdin_text="").returncode, 2)
''',
)

# --- B cli-tool-05: farecalc (transit) ---
add_task(
    "B", "cli-tool-05", "farecalc",
    "Transit fare cap and transfer calculator CLI (farecalc)",
    r"""
Implement `tool.py`, a CLI that computes charged fares for transit rides with transfers and a daily cap.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"rides": [{"card": "C1", "date": "2026-05-01", "time": "08:15", "zone": 1}, ...]}`.
  Extra keys are ignored.
- Validate: `card` non-empty string; `date` is a valid `YYYY-MM-DD` date; `time` is valid `HH:MM`
  (00:00-23:59); `zone` is an integer 1, 2, or 3 (not bool). Duplicate rides are allowed.
- Zone base fares in cents: zone 1 = 200, zone 2 = 350, zone 3 = 500.
- Process rides per card in chronological order of `(date, time, input_index)` (input order breaks exact
  ties). A ride is a same-day transfer when the immediate previous ride for the same card has the same
  `date` and its start time is between 0 and 60 minutes earlier inclusive. For a transfer: raw fare is 0
  if `zone <= previous_zone`, otherwise `fare(zone) - fare(previous_zone)`. Non-transfers pay
  `fare(zone)`.
- Daily cap: per `(card, date)` the total charged amount is capped at 700 cents. For each ride,
  `charged_cents = min(raw_fare, max(0, 700 - already_charged_that_day))`; the charged amount accumulates
  (zero-charge rides still become the previous ride for subsequent transfer checks).
- Output JSON: `{"rides": [...], "totals": {card: total_cents}}`. `rides` is ordered by `(card, date,
  time, input_index)` and each entry is `{"card","date","time","zone","charged_cents"}`. `totals` maps each
  card to the sum of all its charged cents.
- Invalid JSON/schema/date/time/zone, unreadable file, or wrong arguments: print an error to stderr and
  exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import date as Date


class CliError(Exception):
    pass


FARES = {1: 200, 2: 350, 3: 500}
CAP = 700
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise CliError(f"bad date: {value!r}")
    try:
        Date.fromisoformat(value)
    except ValueError:
        raise CliError(f"bad date: {value!r}")
    return value


def parse_time(value):
    if not isinstance(value, str) or not TIME_RE.match(value):
        raise CliError(f"bad time: {value!r}")
    hh = int(value[:2])
    mm = int(value[3:])
    if hh > 23 or mm > 59:
        raise CliError(f"bad time: {value!r}")
    return hh * 60 + mm


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    rides = data.get("rides")
    if not isinstance(rides, list):
        raise CliError("rides must be a list")

    parsed = []
    for idx, r in enumerate(rides):
        if not isinstance(r, dict):
            raise CliError("bad ride record")
        card = r.get("card")
        if not isinstance(card, str) or not card:
            raise CliError("bad card")
        day = parse_date(r.get("date"))
        tmin = parse_time(r.get("time"))
        zone = r.get("zone")
        if type(zone) is not int or zone not in FARES:
            raise CliError("bad zone")
        parsed.append({
            "idx": idx,
            "card": card,
            "date": day,
            "time": r.get("time"),
            "tmin": tmin,
            "zone": zone,
        })

    ordered = sorted(parsed, key=lambda x: (x["card"], x["date"], x["tmin"], x["idx"]))
    prev = {}
    accum = {}
    totals = {}
    out = []
    for ride in ordered:
        card = ride["card"]
        day = ride["date"]
        zone = ride["zone"]
        raw = FARES[zone]
        p = prev.get(card)
        if p is not None and p["date"] == day and 0 <= ride["tmin"] - p["tmin"] <= 60:
            if zone <= p["zone"]:
                raw = 0
            else:
                raw = FARES[zone] - FARES[p["zone"]]
        key = (card, day)
        remaining = CAP - accum.get(key, 0)
        charged = min(raw, max(0, remaining))
        accum[key] = accum.get(key, 0) + charged
        totals[card] = totals.get(card, 0) + charged
        prev[card] = ride
        out.append({
            "card": card,
            "date": day,
            "time": ride["time"],
            "zone": zone,
            "charged_cents": charged,
        })

    print(json.dumps({"rides": out, "totals": totals}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_transfer_and_upgrade(self):
        payload = json.dumps({"rides": [
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "08:30", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "09:00", "zone": 2},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual([r["charged_cents"] for r in data["rides"]], [200, 0, 150])
        self.assertEqual(data["totals"], {"C1": 350})

    def test_daily_cap(self):
        payload = json.dumps({"rides": [
            {"card": "C1", "date": "2026-05-01", "time": "07:00", "zone": 3},
            {"card": "C1", "date": "2026-05-01", "time": "12:00", "zone": 3},
            {"card": "C1", "date": "2026-05-01", "time": "18:00", "zone": 1},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual([r["charged_cents"] for r in data["rides"]], [500, 200, 0])
        self.assertEqual(data["totals"]["C1"], 700)

    def test_invalid_zone(self):
        payload = json.dumps({"rides": [
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": 4},
        ]})
        self.assertEqual(run_cli(["-"], stdin_text=payload).returncode, 2)
''',
    r'''
    def test_unsorted_input_and_window_boundary(self):
        payload = json.dumps({"rides": [
            {"card": "C2", "date": "2026-05-01", "time": "09:00", "zone": 2},
            {"card": "C1", "date": "2026-05-01", "time": "09:00", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": 1},
            {"card": "C2", "date": "2026-05-01", "time": "08:00", "zone": 1},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        c2 = [r for r in data["rides"] if r["card"] == "C2"]
        self.assertEqual([r["charged_cents"] for r in c2], [200, 150])
        c1 = [r for r in data["rides"] if r["card"] == "C1"]
        self.assertEqual([r["charged_cents"] for r in c1], [200, 0])

    def test_transfer_just_outside_window(self):
        payload = json.dumps({"rides": [
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "09:01", "zone": 1},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual([r["charged_cents"] for r in data["rides"]], [200, 200])

    def test_cap_reset_next_day_and_partial_cap(self):
        payload = json.dumps({"rides": [
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": 3},
            {"card": "C1", "date": "2026-05-01", "time": "09:01", "zone": 3},
            {"card": "C1", "date": "2026-05-02", "time": "08:00", "zone": 2},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual([r["charged_cents"] for r in data["rides"]], [500, 200, 350])
        self.assertEqual(data["totals"], {"C1": 1050})

    def test_invalid_fields(self):
        for bad in [
            {"card": "C1", "date": "2026-02-30", "time": "08:00", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "24:00", "zone": 1},
            {"card": "C1", "date": "2026-05-01", "time": "08:00", "zone": True},
        ]:
            r = run_cli(["-"], stdin_text=json.dumps({"rides": [bad]}))
            self.assertEqual(r.returncode, 2)
''',
)

# --- B cli-tool-06: tierbill (energy) ---
add_task(
    "B", "cli-tool-06", "tierbill",
    "Tiered energy bill calculator CLI (tierbill)",
    r"""
Implement `tool.py`, a CLI that computes a tiered electricity bill in integer cents.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"usage_kwh": 1200, "peak_kwh": 200}`. Extra keys are ignored.
- Validate: `usage_kwh` and `peak_kwh` are non-negative integers (bool is invalid, floats are invalid);
  `peak_kwh <= usage_kwh`.
- Energy tiers on `usage_kwh`: first 500 kWh at 12 cents/kWh, next 500 kWh (501-1000) at 18 cents/kWh,
  remaining kWh above 1000 at 25 cents/kWh. Peak energy adds 5 cents per `peak_kwh` (peak kWh is a subset
  of total usage and is NOT charged at a different tier).
- Output JSON with exactly these integer fields:
  `tier1_kwh`, `tier2_kwh`, `tier3_kwh`, `tier1_cents`, `tier2_cents`, `tier3_cents`,
  `peak_cents`, `total_cents` (sum of tier cents plus peak cents).
- Invalid JSON/schema, negative/non-integer values, `peak_kwh > usage_kwh`, unreadable file, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    usage = data.get("usage_kwh")
    peak = data.get("peak_kwh")
    if type(usage) is not int or type(peak) is not int:
        raise CliError("usage_kwh and peak_kwh must be integers")
    if usage < 0 or peak < 0:
        raise CliError("kwh values must be non-negative")
    if peak > usage:
        raise CliError("peak_kwh cannot exceed usage_kwh")

    t1 = min(usage, 500)
    t2 = min(max(usage - 500, 0), 500)
    t3 = max(usage - 1000, 0)
    c1 = t1 * 12
    c2 = t2 * 18
    c3 = t3 * 25
    peak_cents = peak * 5
    out = {
        "tier1_kwh": t1,
        "tier2_kwh": t2,
        "tier3_kwh": t3,
        "tier1_cents": c1,
        "tier2_cents": c2,
        "tier3_cents": c3,
        "peak_cents": peak_cents,
        "total_cents": c1 + c2 + c3 + peak_cents,
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_tiered_bill(self):
        payload = json.dumps({"usage_kwh": 1200, "peak_kwh": 200})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data, {
            "tier1_kwh": 500, "tier2_kwh": 500, "tier3_kwh": 200,
            "tier1_cents": 6000, "tier2_cents": 9000, "tier3_cents": 5000,
            "peak_cents": 1000, "total_cents": 21000,
        })

    def test_zero_usage(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 0, "peak_kwh": 0})))
        self.assertEqual(data["total_cents"], 0)
        self.assertEqual(data["tier1_kwh"], 0)

    def test_peak_exceeds_usage(self):
        r = run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 100, "peak_kwh": 101}))
        self.assertEqual(r.returncode, 2)
''',
    r'''
    def test_tier_boundaries(self):
        d500 = json_out(run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 500, "peak_kwh": 0})))
        self.assertEqual((d500["tier1_kwh"], d500["tier2_kwh"], d500["tier3_kwh"]), (500, 0, 0))
        self.assertEqual(d500["total_cents"], 6000)
        d1000 = json_out(run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 1000, "peak_kwh": 100})))
        self.assertEqual((d1000["tier1_kwh"], d1000["tier2_kwh"], d1000["tier3_kwh"]), (500, 500, 0))
        self.assertEqual(d1000["total_cents"], 6000 + 9000 + 500)
        d1001 = json_out(run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 1001, "peak_kwh": 0})))
        self.assertEqual(d1001["tier3_cents"], 25)
        self.assertEqual(d1001["total_cents"], 15025)

    def test_peak_equal_usage_allowed(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"usage_kwh": 10, "peak_kwh": 10})))
        self.assertEqual(data["peak_cents"], 50)
        self.assertEqual(data["total_cents"], 120 + 50)

    def test_invalid_values(self):
        bad_payloads = [
            {"usage_kwh": -1, "peak_kwh": 0},
            {"usage_kwh": 10.0, "peak_kwh": 0},
            {"usage_kwh": True, "peak_kwh": 0},
            {"usage_kwh": 10},
        ]
        for payload in bad_payloads:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["/missing.json"]).returncode, 2)
        self.assertEqual(run_cli([]).returncode, 2)
''',
)

# --- B cli-tool-07: qcstats (factory) ---
add_task(
    "B", "cli-tool-07", "qcstats",
    "Factory quality-control measurement stats CLI (qcstats)",
    r"""
Implement `tool.py`, a CLI that computes pass/fail quality statistics per manufactured part.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"parts": [{"name": "BOLT", "target": 1000, "tol": 20, "measurements": [990, 1000, 1020]}, ...]}`.
  Extra keys are ignored.
- Validate: `parts` is a list (may be empty); each part `name` is a non-empty string unique within the
  input; `target` and `tol` are integers with `tol >= 0`; `measurements` is a non-empty list of integers
  (booleans and floats are invalid).
- A measurement passes when `abs(measurement - target) <= tol` (inclusive).
- Per part, sorted by `name`: `{"name", "n", "min", "max", "mean", "passed", "failed", "yield_pct"}` where
  `mean` is rounded to 3 decimals using round-half-up and `yield_pct` is `100 * passed / n` rounded to
  2 decimals using round-half-up.
- Top-level output JSON: `{"parts": [...], "n": total, "passed": total, "failed": total, "yield_pct": round-half-up 2}`.
  When `parts` is empty, output `{"parts": [], "n": 0, "passed": 0, "failed": 0, "yield_pct": 0.0}`.
- Invalid JSON/schema, duplicate part name, empty measurements list, non-integer values, unreadable file,
  or wrong arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def round_half_up(value, places):
    quant = Decimal(1).scaleb(-places)
    return float(value.quantize(quant, rounding=ROUND_HALF_UP))


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    parts = data.get("parts")
    if not isinstance(parts, list):
        raise CliError("parts must be a list")

    seen = set()
    rows = []
    total_n = total_passed = total_failed = 0
    for p in parts:
        if not isinstance(p, dict):
            raise CliError("bad part record")
        name = p.get("name")
        target = p.get("target")
        tol = p.get("tol")
        measurements = p.get("measurements")
        if not isinstance(name, str) or not name:
            raise CliError("bad part name")
        if name in seen:
            raise CliError(f"duplicate part name: {name}")
        seen.add(name)
        if type(target) is not int or type(tol) is not int or tol < 0:
            raise CliError(f"{name}: bad target or tolerance")
        if not isinstance(measurements, list) or not measurements:
            raise CliError(f"{name}: measurements must be a non-empty list")
        if any(type(m) is not int for m in measurements):
            raise CliError(f"{name}: measurements must be integers")
        n = len(measurements)
        passed = sum(1 for m in measurements if abs(m - target) <= tol)
        failed = n - passed
        mean = Decimal(sum(measurements)) / Decimal(n)
        yield_pct = Decimal(100 * passed) / Decimal(n)
        rows.append({
            "name": name,
            "n": n,
            "min": min(measurements),
            "max": max(measurements),
            "mean": round_half_up(mean, 3),
            "passed": passed,
            "failed": failed,
            "yield_pct": round_half_up(yield_pct, 2),
        })
        total_n += n
        total_passed += passed
        total_failed += failed

    rows.sort(key=lambda r: r["name"])
    if total_n == 0:
        overall_yield = 0.0
    else:
        overall_yield = round_half_up(Decimal(100 * total_passed) / Decimal(total_n), 2)
    out = {
        "parts": rows,
        "n": total_n,
        "passed": total_passed,
        "failed": total_failed,
        "yield_pct": overall_yield,
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_basic_part_stats(self):
        payload = json.dumps({"parts": [
            {"name": "BOLT", "target": 1000, "tol": 20, "measurements": [990, 1000, 1020, 1021]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        part = data["parts"][0]
        self.assertEqual(part["n"], 4)
        self.assertEqual(part["min"], 990)
        self.assertEqual(part["max"], 1021)
        self.assertEqual(part["passed"], 3)
        self.assertEqual(part["failed"], 1)
        self.assertEqual(part["yield_pct"], 75.0)
        self.assertEqual(data["n"], 4)
        self.assertEqual(data["passed"], 3)

    def test_multiple_parts_sorted(self):
        payload = json.dumps({"parts": [
            {"name": "NUT", "target": 50, "tol": 1, "measurements": [49, 50]},
            {"name": "BOLT", "target": 100, "tol": 0, "measurements": [100, 100]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual([p["name"] for p in data["parts"]], ["BOLT", "NUT"])
        self.assertEqual(data["yield_pct"], 100.0)
''',
    r'''
    def test_boundary_and_rounding(self):
        payload = json.dumps({"parts": [
            {"name": "A", "target": 10, "tol": 2, "measurements": [8, 12, 7, 13]},
            {"name": "B", "target": 0, "tol": 0, "measurements": [1, 2, 2]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        a, b = data["parts"]
        self.assertEqual((a["passed"], a["failed"]), (2, 2))
        self.assertEqual(a["yield_pct"], 50.0)
        self.assertEqual(b["mean"], 1.667)
        self.assertEqual(b["yield_pct"], 0.0)

    def test_empty_parts_and_overall_rounding(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"parts": []})))
        self.assertEqual(data, {"parts": [], "n": 0, "passed": 0, "failed": 0, "yield_pct": 0.0})
        payload = json.dumps({"parts": [
            {"name": "A", "target": 5, "tol": 0, "measurements": [5, 5, 5]},
            {"name": "B", "target": 5, "tol": 0, "measurements": [6, 6, 6]},
        ]})
        d2 = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(d2["yield_pct"], 50.0)

    def test_invalid_records(self):
        cases = [
            {"parts": [{"name": "A", "target": 1, "tol": 0, "measurements": []}]},
            {"parts": [{"name": "A", "target": 1, "tol": -1, "measurements": [1]}]},
            {"parts": [
                {"name": "A", "target": 1, "tol": 0, "measurements": [1]},
                {"name": "A", "target": 2, "tol": 0, "measurements": [2]},
            ]},
            {"parts": [{"name": "A", "target": 1, "tol": 0, "measurements": [1.0]}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- B cli-tool-08: gradecalc (school) ---
add_task(
    "B", "cli-tool-08", "gradecalc",
    "Weighted school grade calculator CLI (gradecalc)",
    r"""
Implement `tool.py`, a CLI that computes weighted category averages and a final letter grade.

Usage: `python3 tool.py INPUT [--drop-lowest]`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"categories": [{"name": "hw", "weight": 30, "scores": [80, 90]}, ...]}`. Extra keys ignored.
- Validate: `categories` is a non-empty list; each `name` is a non-empty string unique in the input;
  `weight` is a non-negative integer; sum of all weights must equal 100; `scores` is a non-empty list of
  integers in 0..100 inclusive (booleans/floats invalid).
- `--drop-lowest`: for each category with more than one score, remove exactly one occurrence of the
  minimum score before averaging. With a single score, nothing is dropped.
- Category average = sum(kept scores) / count(kept), rounded to 2 decimals using round-half-up.
- Final = sum(category_average_rounded * weight / 100), rounded to 2 decimals using round-half-up.
- Letter based on final rounded value: `A` >= 90, `B` >= 80, `C` >= 70, `D` >= 60, else `F`.
- Output JSON: `{"categories": [{"name", "weight", "average"} ... sorted by name], "final": <number>, "letter": "<letter>"}`.
- Invalid JSON/schema/weights/scores, unreadable file, unknown option, or wrong arguments: print an error
  to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


Q2 = Decimal("0.01")


def q2(value):
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def run(argv):
    path = None
    drop = False
    for arg in argv:
        if arg == "--drop-lowest":
            drop = True
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
    if path is None:
        raise CliError("usage: tool.py INPUT [--drop-lowest]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    cats = data.get("categories")
    if not isinstance(cats, list) or not cats:
        raise CliError("categories must be a non-empty list")

    seen = set()
    parsed = []
    weight_sum = 0
    for c in cats:
        if not isinstance(c, dict):
            raise CliError("bad category record")
        name = c.get("name")
        weight = c.get("weight")
        scores = c.get("scores")
        if not isinstance(name, str) or not name:
            raise CliError("bad category name")
        if name in seen:
            raise CliError(f"duplicate category: {name}")
        seen.add(name)
        if type(weight) is not int or weight < 0:
            raise CliError(f"{name}: bad weight")
        if not isinstance(scores, list) or not scores:
            raise CliError(f"{name}: scores must be a non-empty list")
        if any(type(s) is not int or s < 0 or s > 100 for s in scores):
            raise CliError(f"{name}: scores must be integers in 0..100")
        weight_sum += weight
        parsed.append((name, weight, scores))
    if weight_sum != 100:
        raise CliError("weights must sum to 100")

    rows = []
    final = Decimal("0")
    for name, weight, scores in parsed:
        kept = list(scores)
        if drop and len(kept) > 1:
            kept.remove(min(kept))
        avg = q2(Decimal(sum(kept)) / Decimal(len(kept)))
        rows.append({"name": name, "weight": weight, "average": float(avg)})
        final += avg * Decimal(weight) / Decimal(100)
    final = q2(final)
    if final >= 90:
        letter = "A"
    elif final >= 80:
        letter = "B"
    elif final >= 70:
        letter = "C"
    elif final >= 60:
        letter = "D"
    else:
        letter = "F"
    rows.sort(key=lambda r: r["name"])
    print(json.dumps({"categories": rows, "final": float(final), "letter": letter}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_weighted_final(self):
        payload = json.dumps({"categories": [
            {"name": "hw", "weight": 30, "scores": [80, 90]},
            {"name": "exam", "weight": 70, "scores": [88]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        rows = {r["name"]: r for r in data["categories"]}
        self.assertEqual(rows["hw"]["average"], 85.0)
        self.assertEqual(rows["exam"]["average"], 88.0)
        self.assertEqual(data["final"], 87.1)
        self.assertEqual(data["letter"], "B")

    def test_letter_boundary(self):
        payload = json.dumps({"categories": [
            {"name": "only", "weight": 100, "scores": [90]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data["final"], 90.0)
        self.assertEqual(data["letter"], "A")

    def test_bad_weight_sum(self):
        payload = json.dumps({"categories": [
            {"name": "hw", "weight": 99, "scores": [100]},
        ]})
        self.assertEqual(run_cli(["-"], stdin_text=payload).returncode, 2)
''',
    r'''
    def test_drop_lowest_with_tie(self):
        payload = json.dumps({"categories": [
            {"name": "a", "weight": 50, "scores": [10, 10, 20]},
            {"name": "b", "weight": 50, "scores": [100]},
        ]})
        data = json_out(run_cli(["-", "--drop-lowest"], stdin_text=payload))
        rows = {r["name"]: r for r in data["categories"]}
        self.assertEqual(rows["a"]["average"], 15.0)
        self.assertEqual(rows["b"]["average"], 100.0)
        data2 = json_out(run_cli(["-"], stdin_text=payload))
        rows2 = {r["name"]: r for r in data2["categories"]}
        self.assertEqual(rows2["a"]["average"], 13.33)

    def test_half_up_rounding(self):
        payload = json.dumps({"categories": [
            {"name": "a", "weight": 100, "scores": [1, 1, 2]},
        ]})
        data = json_out(run_cli(["-"], stdin_text=payload))
        self.assertEqual(data["categories"][0]["average"], 1.33)
        payload2 = json.dumps({"categories": [
            {"name": "a", "weight": 100, "scores": [2, 2, 3]},
        ]})
        data2 = json_out(run_cli(["-"], stdin_text=payload2))
        self.assertEqual(data2["categories"][0]["average"], 2.33)

    def test_invalid_categories(self):
        cases = [
            {"categories": []},
            {"categories": [{"name": "a", "weight": 100, "scores": []}]},
            {"categories": [{"name": "a", "weight": 100, "scores": [101]}]},
            {"categories": [{"name": "a", "weight": 100, "scores": [90]},
                            {"name": "a", "weight": 0, "scores": [80]}]},
            {"categories": [{"name": "a", "weight": 100, "scores": [True]}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- B log-summary: authlog (banking) ---
add_task(
    "B", "log-summary", "authlog",
    "Banking authentication log summary CLI (authlog)",
    r"""
Implement `tool.py`, a CLI that summarizes banking authentication log lines.

Usage: `python3 tool.py INPUT [--status STATUS]`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin.
- Line format: `<timestamp> user=<user> action=<action> status=<status> latency_ms=<n>` with optional
  extra `key=value` fields (ignored). Blank lines and lines whose first non-whitespace character is `#`
  are ignored.
- Timestamp must match valid `YYYY-MM-DDTHH:MM:SSZ` (UTC). `user`, `action`, `status` are non-empty tokens.
  `latency_ms` is a non-negative integer (digits only). All four fields are required; a token without `=`
  or a malformed line is an error.
- `--status STATUS` filters to lines whose status equals STATUS exactly before summarizing.
- Output JSON:
  `{"total": N, "by_status": {status: count}, "by_action": {action: count},
    "failed_users": [sorted unique users having any non-OK status],
    "latency": {"count": N, "min": int, "max": int, "avg": <2-decimal round-half-up float>}}`.
  Count maps contain only keys that occur (empty map when no records). When there are no records after
  filtering, all counts are 0/empty and latency is `{"count": 0, "min": 0, "max": 0, "avg": 0.0}`.
- Invalid JSON/schema, malformed line, unreadable file, unknown option, or wrong arguments: print an
  error to stderr and exit 2. (Input is line text, not JSON.)
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
INT_RE = re.compile(r"^\d+$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def parse_ts(value):
    if not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def run(argv):
    path = None
    status_filter = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--status":
            i += 1
            if i >= len(argv):
                raise CliError("--status requires a value")
            status_filter = argv[i]
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--status STATUS]")

    text = read_text(path)
    records = []
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = line.split()
        parse_ts(tokens[0])
        fields = {}
        for tok in tokens[1:]:
            if "=" not in tok:
                raise CliError(f"line {idx}: malformed token")
            k, v = tok.split("=", 1)
            if not k:
                raise CliError(f"line {idx}: malformed token")
            fields[k] = v
        for required in ("user", "action", "status", "latency_ms"):
            if required not in fields or fields[required] == "":
                raise CliError(f"line {idx}: missing {required}")
        if not INT_RE.match(fields["latency_ms"]):
            raise CliError(f"line {idx}: bad latency_ms")
        latency = int(fields["latency_ms"])
        if status_filter is not None and fields["status"] != status_filter:
            continue
        records.append({
            "user": fields["user"],
            "action": fields["action"],
            "status": fields["status"],
            "latency": latency,
        })

    by_status = {}
    by_action = {}
    failed_users = set()
    latencies = []
    for rec in records:
        by_status[rec["status"]] = by_status.get(rec["status"], 0) + 1
        by_action[rec["action"]] = by_action.get(rec["action"], 0) + 1
        if rec["status"] != "OK":
            failed_users.add(rec["user"])
        latencies.append(rec["latency"])

    n = len(latencies)
    if n == 0:
        latency_stats = {"count": 0, "min": 0, "max": 0, "avg": 0.0}
    else:
        avg = (Decimal(sum(latencies)) / Decimal(n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        latency_stats = {
            "count": n,
            "min": min(latencies),
            "max": max(latencies),
            "avg": float(avg),
        }
    out = {
        "total": n,
        "by_status": by_status,
        "by_action": by_action,
        "failed_users": sorted(failed_users),
        "latency": latency_stats,
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_summary_counts_and_latency(self):
        text = (
            "2026-01-01T10:00:00Z user=alice action=login status=OK latency_ms=100\n"
            "2026-01-01T10:01:00Z user=bob action=pay status=FAIL latency_ms=300\n"
            "2026-01-01T10:02:00Z user=alice action=pay status=OK latency_ms=200\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["by_status"], {"OK": 2, "FAIL": 1})
        self.assertEqual(data["by_action"], {"login": 1, "pay": 2})
        self.assertEqual(data["failed_users"], ["bob"])
        self.assertEqual(data["latency"], {"count": 3, "min": 100, "max": 300, "avg": 200.0})

    def test_status_filter(self):
        text = (
            "2026-01-01T10:00:00Z user=alice action=login status=OK latency_ms=100\n"
            "2026-01-01T10:01:00Z user=bob action=pay status=FAIL latency_ms=300\n"
        )
        data = json_out(run_cli(["-", "--status", "FAIL"], stdin_text=text))
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["failed_users"], ["bob"])
        self.assertEqual(data["latency"]["avg"], 300.0)

    def test_malformed_line(self):
        r = run_cli(["-"], stdin_text="2026-01-01T10:00:00Z user=alice action=login status=OK\n")
        self.assertEqual(r.returncode, 2)
''',
    r'''
    def test_comments_blank_and_rounding(self):
        text = (
            "# comment\n\n"
            "2026-01-01T10:00:00Z user=u1 action=a status=DENY latency_ms=10 extra=x\n"
            "2026-01-01T10:01:00Z user=u2 action=a status=FAIL latency_ms=11\n"
            "2026-01-01T10:02:00Z user=u2 action=a status=FAIL latency_ms=11\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["failed_users"], ["u1", "u2"])
        self.assertEqual(data["latency"]["avg"], 10.67)

    def test_empty_filter_result(self):
        text = "2026-01-01T10:00:00Z user=u1 action=a status=OK latency_ms=5\n"
        data = json_out(run_cli(["-", "--status", "FAIL"], stdin_text=text))
        self.assertEqual(data, {
            "total": 0, "by_status": {}, "by_action": {}, "failed_users": [],
            "latency": {"count": 0, "min": 0, "max": 0, "avg": 0.0},
        })

    def test_invalid_lines(self):
        bad_lines = [
            "2026-02-30T10:00:00Z user=u action=a status=OK latency_ms=5",
            "2026-01-01T10:00:00Z user=u action=a status=OK latency_ms=-5",
            "2026-01-01T10:00:00Z user=u action=a status=OK",
            "2026-01-01T10:00:00Z user=u action=a status=OK latency_ms=x",
        ]
        for line in bad_lines:
            self.assertEqual(run_cli(["-"], stdin_text=line + "\n").returncode, 2)
        self.assertEqual(run_cli(["-", "--status"], stdin_text="").returncode, 2)
''',
)


# ============================================================================
# BANK C TASKS
# ============================================================================

# --- C cli-tool-02: shipmentfee (logistics) ---
add_task(
    "C", "cli-tool-02", "shipmentfee",
    "Logistics route load and capacity CLI (shipmentfee)",
    r"""
Implement `tool.py`, a CLI that reports package load and over-capacity amounts per logistics route.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"routes": {"R1": {"capacity_kg": 1000, "packages": [{"id": "P1", "kg": 300}, ...]}, ...}}`.
  Extra keys are ignored.
- Validate: `routes` is an object (may be empty); each route name is non-empty; `capacity_kg` is a
  positive integer (not bool); `packages` is a list; each package `id` is a non-empty string unique across
  ALL routes; each package `kg` is a positive integer.
- Per route compute: `load_kg` = sum of package kg, `over_kg = max(0, load_kg - capacity_kg)`,
  `status = "OK"` if `load_kg <= capacity_kg` else `"OVER"`, and `utilization_pct = 100 * load_kg /
  capacity_kg` rounded to 1 decimal using round-half-up. `package_ids` is sorted lexicographically.
- Output JSON: `{"routes": [{"route", "package_ids", "count", "load_kg", "capacity_kg",
  "over_kg", "utilization_pct", "status"}, ...]}` with routes sorted by name.
- Invalid JSON/schema, duplicate package id, non-positive capacity/kg, unreadable file, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    routes = data.get("routes")
    if not isinstance(routes, dict):
        raise CliError("routes must be an object")

    seen_packages = set()
    rows = []
    for name in sorted(routes):
        if not isinstance(name, str) or not name:
            raise CliError("bad route name")
        spec = routes[name]
        if not isinstance(spec, dict):
            raise CliError(f"route {name}: bad record")
        cap = spec.get("capacity_kg")
        packages = spec.get("packages")
        if type(cap) is not int or cap <= 0:
            raise CliError(f"route {name}: capacity_kg must be a positive integer")
        if not isinstance(packages, list):
            raise CliError(f"route {name}: packages must be a list")
        ids = []
        load = 0
        for pkg in packages:
            if not isinstance(pkg, dict):
                raise CliError(f"route {name}: bad package")
            pid = pkg.get("id")
            kg = pkg.get("kg")
            if not isinstance(pid, str) or not pid:
                raise CliError(f"route {name}: bad package id")
            if pid in seen_packages:
                raise CliError(f"duplicate package id: {pid}")
            seen_packages.add(pid)
            if type(kg) is not int or kg <= 0:
                raise CliError(f"route {name}: package kg must be positive integer")
            ids.append(pid)
            load += kg
        util = (Decimal(load) * Decimal(100) / Decimal(cap)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        rows.append({
            "route": name,
            "package_ids": sorted(ids),
            "count": len(ids),
            "load_kg": load,
            "capacity_kg": cap,
            "over_kg": max(0, load - cap),
            "utilization_pct": float(util),
            "status": "OK" if load <= cap else "OVER",
        })

    print(json.dumps({"routes": rows}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_load_and_utilization(self):
        payload = {"routes": {
            "R2": {"capacity_kg": 500, "packages": [{"id": "P3", "kg": 250}, {"id": "P1", "kg": 300}]},
            "R1": {"capacity_kg": 1000, "packages": [{"id": "P2", "kg": 400}]},
        }}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([r["route"] for r in data["routes"]], ["R1", "R2"])
        r1, r2 = data["routes"]
        self.assertEqual(r1["status"], "OK")
        self.assertEqual(r1["utilization_pct"], 40.0)
        self.assertEqual(r2["status"], "OVER")
        self.assertEqual(r2["over_kg"], 50)
        self.assertEqual(r2["package_ids"], ["P1", "P3"])
        self.assertEqual(r2["utilization_pct"], 110.0)

    def test_invalid_capacity(self):
        payload = {"routes": {"R1": {"capacity_kg": 0, "packages": []}}}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_exact_capacity_and_empty_packages(self):
        payload = {"routes": {
            "A": {"capacity_kg": 100, "packages": [{"id": "p1", "kg": 100}]},
            "B": {"capacity_kg": 100, "packages": []},
        }}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        a, b = data["routes"]
        self.assertEqual(a["status"], "OK")
        self.assertEqual(a["over_kg"], 0)
        self.assertEqual(a["utilization_pct"], 100.0)
        self.assertEqual(b, {"route": "B", "package_ids": [], "count": 0, "load_kg": 0,
                             "capacity_kg": 100, "over_kg": 0, "utilization_pct": 0.0, "status": "OK"})

    def test_empty_routes(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"routes": {}})))
        self.assertEqual(data, {"routes": []})

    def test_duplicate_package_across_routes(self):
        payload = {"routes": {
            "A": {"capacity_kg": 100, "packages": [{"id": "p1", "kg": 10}]},
            "B": {"capacity_kg": 100, "packages": [{"id": "p1", "kg": 20}]},
        }}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)

    def test_invalid_package_fields(self):
        for payload in [
            {"routes": {"A": {"capacity_kg": 100, "packages": [{"id": "p1", "kg": 0}]}}},
            {"routes": {"A": {"capacity_kg": 100, "packages": [{"id": "", "kg": 5}]}}},
            {"routes": {"A": {"capacity_kg": True, "packages": []}}},
        ]:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- C cli-tool-03: triagequeue (hospital) ---
add_task(
    "C", "cli-tool-03", "triagequeue",
    "Hospital triage priority queue simulator CLI (triagequeue)",
    r"""
Implement `tool.py`, a CLI that simulates a single-server triage queue with non-preemptive priority scheduling.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"patients": [{"id": "P1", "arrival": 0, "acuity": 2, "service_minutes": 10}, ...]}`.
  Extra keys are ignored. `patients` may be empty.
- Validate: each `id` non-empty and unique; `arrival` integer >= 0; `acuity` integer in 1..5 (1 is most
  urgent); `service_minutes` integer > 0. Booleans are invalid for numeric fields.
- Simulation: one server starts free at time 0. At each step, if no unscheduled patient has
  `arrival <= now`, advance `now` to the smallest arrival among unscheduled patients. Among all
  unscheduled patients with `arrival <= now`, choose the one with smallest tuple `(acuity, arrival, id)`.
  That patient starts at `now`, waits `now - arrival` minutes, and occupies the server for
  `service_minutes`; set `now = start + service_minutes`. This is non-preemptive: a more urgent patient
  arriving during service does not interrupt the current patient.
- Output JSON: `{"schedule": [{"id", "arrival", "acuity", "start", "end", "wait"}, ...]}` in
  service order, plus `"avg_wait"` (mean wait rounded to 2 decimals round-half-up; 0.0 if empty) and
  `"max_wait"` (0 if empty).
- Invalid JSON/schema/values, unreadable file, or wrong arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    patients = data.get("patients")
    if not isinstance(patients, list):
        raise CliError("patients must be a list")

    seen = set()
    parsed = []
    for p in patients:
        if not isinstance(p, dict):
            raise CliError("bad patient record")
        pid = p.get("id")
        arrival = p.get("arrival")
        acuity = p.get("acuity")
        service = p.get("service_minutes")
        if not isinstance(pid, str) or not pid:
            raise CliError("bad patient id")
        if pid in seen:
            raise CliError(f"duplicate patient id: {pid}")
        seen.add(pid)
        if type(arrival) is not int or arrival < 0:
            raise CliError(f"{pid}: bad arrival")
        if type(acuity) is not int or acuity < 1 or acuity > 5:
            raise CliError(f"{pid}: bad acuity")
        if type(service) is not int or service <= 0:
            raise CliError(f"{pid}: bad service_minutes")
        parsed.append({
            "id": pid, "arrival": arrival, "acuity": acuity, "service_minutes": service
        })

    pending = list(parsed)
    now = 0
    schedule = []
    waits = []
    while pending:
        arrived = [p for p in pending if p["arrival"] <= now]
        if not arrived:
            now = min(p["arrival"] for p in pending)
            arrived = [p for p in pending if p["arrival"] <= now]
        chosen = min(arrived, key=lambda p: (p["acuity"], p["arrival"], p["id"]))
        start = now
        end = start + chosen["service_minutes"]
        wait = start - chosen["arrival"]
        schedule.append({
            "id": chosen["id"],
            "arrival": chosen["arrival"],
            "acuity": chosen["acuity"],
            "start": start,
            "end": end,
            "wait": wait,
        })
        waits.append(wait)
        pending.remove(chosen)
        now = end

    if waits:
        avg = (Decimal(sum(waits)) / Decimal(len(waits))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        avg_wait = float(avg)
        max_wait = max(waits)
    else:
        avg_wait = 0.0
        max_wait = 0
    print(json.dumps({"schedule": schedule, "avg_wait": avg_wait, "max_wait": max_wait}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_priority_order(self):
        payload = {"patients": [
            {"id": "P1", "arrival": 0, "acuity": 3, "service_minutes": 10},
            {"id": "P2", "arrival": 1, "acuity": 1, "service_minutes": 5},
            {"id": "P3", "arrival": 2, "acuity": 2, "service_minutes": 5},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([s["id"] for s in data["schedule"]], ["P1", "P2", "P3"])
        self.assertEqual([s["start"] for s in data["schedule"]], [0, 10, 15])
        self.assertEqual(data["max_wait"], 13)

    def test_tie_break_arrival_and_id(self):
        payload = {"patients": [
            {"id": "B", "arrival": 0, "acuity": 2, "service_minutes": 4},
            {"id": "A", "arrival": 0, "acuity": 2, "service_minutes": 4},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([s["id"] for s in data["schedule"]], ["A", "B"])

    def test_invalid_acuity(self):
        payload = {"patients": [{"id": "P1", "arrival": 0, "acuity": 6, "service_minutes": 5}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_non_preemptive(self):
        payload = {"patients": [
            {"id": "low", "arrival": 0, "acuity": 5, "service_minutes": 10},
            {"id": "high", "arrival": 1, "acuity": 1, "service_minutes": 2},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        first, second = data["schedule"]
        self.assertEqual(first["id"], "low")
        self.assertEqual((first["start"], first["end"]), (0, 10))
        self.assertEqual(second["id"], "high")
        self.assertEqual((second["start"], second["wait"]), (10, 9))
        self.assertEqual(data["avg_wait"], 4.5)

    def test_idle_gap_and_rounding(self):
        payload = {"patients": [
            {"id": "P1", "arrival": 5, "acuity": 2, "service_minutes": 1},
            {"id": "P2", "arrival": 5, "acuity": 2, "service_minutes": 1},
            {"id": "P3", "arrival": 5, "acuity": 2, "service_minutes": 1},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([s["start"] for s in data["schedule"]], [5, 6, 7])
        self.assertEqual([s["wait"] for s in data["schedule"]], [0, 1, 2])
        self.assertEqual(data["avg_wait"], 1.0)

    def test_empty_patients(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"patients": []})))
        self.assertEqual(data, {"schedule": [], "avg_wait": 0.0, "max_wait": 0})

    def test_invalid_records(self):
        cases = [
            {"patients": [{"id": "P1", "arrival": -1, "acuity": 1, "service_minutes": 1}]},
            {"patients": [{"id": "P1", "arrival": 0, "acuity": 0, "service_minutes": 1}]},
            {"patients": [{"id": "P1", "arrival": 0, "acuity": 1, "service_minutes": 0}]},
            {"patients": [
                {"id": "P1", "arrival": 0, "acuity": 1, "service_minutes": 1},
                {"id": "P1", "arrival": 1, "acuity": 2, "service_minutes": 1},
            ]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- C cli-tool-04: catalogq (museum) ---
add_task(
    "C", "cli-tool-04", "catalogq",
    "Museum catalog query CLI (catalogq)",
    r"""
Implement `tool.py`, a CLI that filters and sorts museum catalog records.

Usage: `python3 tool.py INPUT [--artist GLOB] [--title GLOB] [--tag TAG] [--year-from N] [--year-to N] [--sort FIELD]`
- `INPUT` is a file path, or `-` to read JSON from stdin. Options may appear before or after INPUT.
- Input JSON: `{"records": [{"id": "A1", "title": "...", "artist": "...", "year": 1889, "tags": ["oil"]}, ...]}`.
- Validate every record: `id`, `title`, `artist` non-empty strings; `id` unique; `year` integer;
  `tags` list of strings. `records` may be empty.
- Filters are combined with AND:
  - `--artist G` / `--title G`: case-insensitive `fnmatch` glob match against the field.
  - `--tag T`: case-insensitive exact match against any tag.
  - `--year-from N` / `--year-to N`: inclusive integer bounds. If both given, from must be <= to.
- `--sort FIELD` is one of `id` (default), `title` (case-insensitive, then id), or `year` (then id).
  Any other value is an error.
- Output JSON: `{"count": N, "ids": [matching record ids in sorted order]}`.
- Invalid JSON/schema, duplicate id, bad option value, missing option argument, unreadable file, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import fnmatch
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_int(value, opt):
    try:
        if not isinstance(value, str) or value.strip() != value or value == "":
            raise ValueError
        return int(value)
    except ValueError:
        raise CliError(f"{opt}: expected integer")


def run(argv):
    path = None
    opts = {"artist": None, "title": None, "tag": None,
            "year_from": None, "year_to": None, "sort": "id"}
    flag_map = {
        "--artist": "artist", "--title": "title", "--tag": "tag",
        "--year-from": "year_from", "--year-to": "year_to", "--sort": "sort",
    }
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in flag_map:
            i += 1
            if i >= len(argv):
                raise CliError(f"{arg} requires a value")
            val = argv[i]
            key = flag_map[arg]
            if key in ("year_from", "year_to"):
                val = parse_int(val, arg)
            opts[key] = val
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [options]")
    if opts["sort"] not in ("id", "title", "year"):
        raise CliError("bad sort field")
    if opts["year_from"] is not None and opts["year_to"] is not None:
        if opts["year_from"] > opts["year_to"]:
            raise CliError("year-from exceeds year-to")

    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    records = data.get("records")
    if not isinstance(records, list):
        raise CliError("records must be a list")

    seen = set()
    parsed = []
    for rec in records:
        if not isinstance(rec, dict):
            raise CliError("bad record")
        rid = rec.get("id")
        title = rec.get("title")
        artist = rec.get("artist")
        year = rec.get("year")
        tags = rec.get("tags")
        if not isinstance(rid, str) or not rid:
            raise CliError("bad record id")
        if rid in seen:
            raise CliError(f"duplicate id: {rid}")
        seen.add(rid)
        if not isinstance(title, str) or not title or not isinstance(artist, str) or not artist:
            raise CliError(f"{rid}: bad title or artist")
        if type(year) is not int:
            raise CliError(f"{rid}: bad year")
        if not isinstance(tags, list) or any(not isinstance(t, str) for t in tags):
            raise CliError(f"{rid}: bad tags")
        parsed.append({"id": rid, "title": title, "artist": artist, "year": year, "tags": tags})

    matches = []
    for rec in parsed:
        if opts["artist"] is not None and not fnmatch.fnmatch(rec["artist"].lower(), opts["artist"].lower()):
            continue
        if opts["title"] is not None and not fnmatch.fnmatch(rec["title"].lower(), opts["title"].lower()):
            continue
        if opts["tag"] is not None and not any(t.lower() == opts["tag"].lower() for t in rec["tags"]):
            continue
        if opts["year_from"] is not None and rec["year"] < opts["year_from"]:
            continue
        if opts["year_to"] is not None and rec["year"] > opts["year_to"]:
            continue
        matches.append(rec)

    if opts["sort"] == "title":
        matches.sort(key=lambda r: (r["title"].lower(), r["id"]))
    elif opts["sort"] == "year":
        matches.sort(key=lambda r: (r["year"], r["id"]))
    else:
        matches.sort(key=lambda r: r["id"])
    print(json.dumps({"count": len(matches), "ids": [r["id"] for r in matches]}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_artist_wildcard_case_insensitive(self):
        records = [
            {"id": "A2", "title": "Second", "artist": "Van Gogh", "year": 1889, "tags": ["oil"]},
            {"id": "A1", "title": "First", "artist": "Monet", "year": 1872, "tags": ["oil"]},
        ]
        payload = {"records": records}
        data = json_out(run_cli(["-", "--artist", "van*"], stdin_text=json.dumps(payload)))
        self.assertEqual(data, {"count": 1, "ids": ["A2"]})

    def test_tag_and_year_range(self):
        records = [
            {"id": "A", "title": "T1", "artist": "X", "year": 1900, "tags": ["Oil"]},
            {"id": "B", "title": "T2", "artist": "X", "year": 1950, "tags": ["oil", "ink"]},
            {"id": "C", "title": "T3", "artist": "X", "year": 1925, "tags": ["oil"]},
        ]
        data = json_out(run_cli(["-", "--tag", "OIL", "--year-from", "1900", "--year-to", "1925"],
                                stdin_text=json.dumps({"records": records})))
        self.assertEqual(data["ids"], ["A", "C"])

    def test_sort_by_title(self):
        records = [
            {"id": "Z", "title": "beta", "artist": "X", "year": 2000, "tags": []},
            {"id": "Y", "title": "Alpha", "artist": "X", "year": 1990, "tags": []},
            {"id": "X", "title": "alpha", "artist": "X", "year": 1999, "tags": []},
        ]
        data = json_out(run_cli(["-", "--sort", "title"], stdin_text=json.dumps({"records": records})))
        self.assertEqual(data["ids"], ["X", "Y", "Z"])
        bad = run_cli(["-", "--sort", "year2"], stdin_text=json.dumps({"records": records}))
        self.assertEqual(bad.returncode, 2)
''',
    r'''
    def test_combined_filters_and_boundaries(self):
        records = [
            {"id": "A", "title": "Blue Vase", "artist": "Monet", "year": 1880, "tags": ["oil"]},
            {"id": "B", "title": "Blue Sky", "artist": "Monet", "year": 1890, "tags": ["oil"]},
            {"id": "C", "title": "Blue Vase 2", "artist": "Monet", "year": 1880, "tags": ["ink"]},
        ]
        payload = {"records": records}
        data = json_out(run_cli(["--title", "blue*", "--year-from", "1880", "--year-to", "1880", "-"],
                                stdin_text=json.dumps(payload)))
        self.assertEqual(data["ids"], ["A", "C"])
        data2 = json_out(run_cli(["-", "--year-to", "1880"], stdin_text=json.dumps(payload)))
        self.assertEqual(data2["ids"], ["A", "C"])
        data3 = json_out(run_cli(["-", "--year-from", "1890"], stdin_text=json.dumps(payload)))
        self.assertEqual(data3["ids"], ["B"])
        data4 = json_out(run_cli(["-", "--tag", "ink", "--year-from", "1881"],
                                 stdin_text=json.dumps(payload)))
        self.assertEqual(data4, {"count": 0, "ids": []})

    def test_sort_year_tie_and_empty(self):
        records = [
            {"id": "B", "title": "b", "artist": "X", "year": 2000, "tags": []},
            {"id": "A", "title": "a", "artist": "X", "year": 2000, "tags": []},
            {"id": "C", "title": "c", "artist": "X", "year": 1999, "tags": []},
        ]
        data = json_out(run_cli(["-", "--sort", "year"], stdin_text=json.dumps({"records": records})))
        self.assertEqual(data["ids"], ["C", "A", "B"])
        self.assertEqual(json_out(run_cli(["-"], stdin_text=json.dumps({"records": []}))), {"count": 0, "ids": []})

    def test_invalid_inputs(self):
        rec = {"id": "A", "title": "t", "artist": "a", "year": 1900, "tags": []}
        dup = {"records": [rec, dict(rec)]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(dup)).returncode, 2)
        bad_rec = {"records": [{"id": "A", "title": "t", "artist": "a", "year": 1900}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad_rec)).returncode, 2)
        self.assertEqual(run_cli(["-", "--artist"], stdin_text=json.dumps({"records": []})).returncode, 2)
        self.assertEqual(run_cli(["-", "--year-from", "x"], stdin_text=json.dumps({"records": []})).returncode, 2)
        self.assertEqual(run_cli(["-", "--year-from", "2000", "--year-to", "1999"],
                                 stdin_text=json.dumps({"records": []})).returncode, 2)
''',
)

# --- C cli-tool-05: delaycalc (railway) ---
add_task(
    "C", "cli-tool-05", "delaycalc",
    "Railway stop delay report CLI (delaycalc)",
    r"""
Implement `tool.py`, a CLI that computes per-run stop delays from scheduled and actual times.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"runs": [{"train": "T1", "stops": [{"station": "S1", "scheduled": "08:00", "actual": "08:02"}, ...]}, ...]}`.
  Extra keys are ignored. `runs` may be empty.
- Validate: each run has non-empty unique `train` and non-empty `stops` list; each stop has non-empty
  `station`; `scheduled` and `actual` match strict `HH:MM` (00:00-23:59).
- Stop delay = `actual_minutes - scheduled_minutes` (signed within the same day, so early is negative).
- Per run: `max_delay` = maximum stop delay, `final_delay` = last stop's delay, `status = "ON_TIME"` if
  `max_delay <= 5` else `"LATE"`.
- Output JSON: `{"runs": [{"train", "stops": [{"station", "delay"}, ...], "max_delay",
  "final_delay", "status"}, ...]}`. Keep each run's stop order as input; sort runs by `train`.
- Invalid JSON/schema/time, duplicate train, empty stops, unreadable file, or wrong arguments: print an
  error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys


class CliError(Exception):
    pass


TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_hhmm(value):
    if not isinstance(value, str) or not TIME_RE.match(value):
        raise CliError(f"bad time: {value!r}")
    hh = int(value[:2])
    mm = int(value[3:])
    if hh > 23 or mm > 59:
        raise CliError(f"bad time: {value!r}")
    return hh * 60 + mm


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    runs = data.get("runs")
    if not isinstance(runs, list):
        raise CliError("runs must be a list")

    seen = set()
    out_runs = []
    for run_rec in runs:
        if not isinstance(run_rec, dict):
            raise CliError("bad run record")
        train = run_rec.get("train")
        stops = run_rec.get("stops")
        if not isinstance(train, str) or not train:
            raise CliError("bad train id")
        if train in seen:
            raise CliError(f"duplicate train: {train}")
        seen.add(train)
        if not isinstance(stops, list) or not stops:
            raise CliError(f"{train}: stops must be a non-empty list")
        stop_rows = []
        for stop in stops:
            if not isinstance(stop, dict):
                raise CliError(f"{train}: bad stop")
            station = stop.get("station")
            if not isinstance(station, str) or not station:
                raise CliError(f"{train}: bad station")
            sched = parse_hhmm(stop.get("scheduled"))
            actual = parse_hhmm(stop.get("actual"))
            stop_rows.append({"station": station, "delay": actual - sched})
        delays = [s["delay"] for s in stop_rows]
        max_delay = max(delays)
        out_runs.append({
            "train": train,
            "stops": stop_rows,
            "max_delay": max_delay,
            "final_delay": delays[-1],
            "status": "ON_TIME" if max_delay <= 5 else "LATE",
        })

    out_runs.sort(key=lambda r: r["train"])
    print(json.dumps({"runs": out_runs}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_on_time_and_late(self):
        payload = {"runs": [
            {"train": "T2", "stops": [
                {"station": "A", "scheduled": "08:00", "actual": "08:01"},
                {"station": "B", "scheduled": "08:30", "actual": "08:40"},
            ]},
            {"train": "T1", "stops": [
                {"station": "A", "scheduled": "09:00", "actual": "09:05"},
                {"station": "B", "scheduled": "09:20", "actual": "09:24"},
            ]},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([r["train"] for r in data["runs"]], ["T1", "T2"])
        t1, t2 = data["runs"]
        self.assertEqual(t1["status"], "ON_TIME")
        self.assertEqual(t1["max_delay"], 5)
        self.assertEqual(t2["status"], "LATE")
        self.assertEqual(t2["final_delay"], 10)
        self.assertEqual([s["delay"] for s in t2["stops"]], [1, 10])

    def test_early_negative(self):
        payload = {"runs": [
            {"train": "T1", "stops": [
                {"station": "A", "scheduled": "08:10", "actual": "08:00"},
                {"station": "B", "scheduled": "08:30", "actual": "08:25"},
            ]},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        run = data["runs"][0]
        self.assertEqual([s["delay"] for s in run["stops"]], [-10, -5])
        self.assertEqual(run["max_delay"], -5)
        self.assertEqual(run["status"], "ON_TIME")

    def test_invalid_time(self):
        payload = {"runs": [{"train": "T1", "stops": [
            {"station": "A", "scheduled": "08:00", "actual": "25:00"},
        ]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_threshold_boundary(self):
        def run_with_delay(d):
            payload = {"runs": [{"train": "T1", "stops": [
                {"station": "A", "scheduled": "08:00", "actual": f"08:{d:02d}"},
            ]}]}
            return json_out(run_cli(["-"], stdin_text=json.dumps(payload)))["runs"][0]
        self.assertEqual(run_with_delay(5)["status"], "ON_TIME")
        self.assertEqual(run_with_delay(6)["status"], "LATE")

    def test_empty_runs_and_invalid_records(self):
        self.assertEqual(json_out(run_cli(["-"], stdin_text=json.dumps({"runs": []}))), {"runs": []})
        cases = [
            {"runs": [{"train": "T1", "stops": []}]},
            {"runs": [
                {"train": "T1", "stops": [{"station": "A", "scheduled": "08:00", "actual": "08:01"}]},
                {"train": "T1", "stops": [{"station": "A", "scheduled": "08:00", "actual": "08:01"}]},
            ]},
            {"runs": [{"train": "T1", "stops": [
                {"station": "", "scheduled": "08:00", "actual": "08:01"},
            ]}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        bad = {"runs": [{"train": "T1", "stops": [
            {"station": "A", "scheduled": "8:00", "actual": "08:01"},
        ]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad)).returncode, 2)
''',
)

# --- C cli-tool-06: solarcalc (solar) ---
add_task(
    "C", "cli-tool-06", "solarcalc",
    "Solar generation and inverter clipping CLI (solarcalc)",
    r"""
Implement `tool.py`, a CLI that estimates hourly solar generation with inverter clipping.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"panels": [{"watts": 300, "count": 20}, ...], "hours": [{"hour": 9, "irradiance": 400}, ...],
  "inverter_limit_w": 5000, "performance_ratio": 0.8}`. Extra keys ignored.
- Validate: `panels` non-empty list of objects with positive integer `watts` and positive integer `count`;
  `hours` list of objects with integer `hour` in 0..23 unique across the input and integer `irradiance`
  in 0..1200; `inverter_limit_w` positive integer; `performance_ratio` number (int/float, not bool) with
  `0 < performance_ratio <= 1`.
- DC capacity = sum of `watts * count` over panels (= `capacity_w`).
- For each hour (output sorted by hour): `raw_w = capacity_w * irradiance / 1000 * performance_ratio`,
  `clipped_w = min(raw_w, inverter_limit_w)`, `curtailed_w = raw_w - clipped_w`. Round these reported
  values to 2 decimals using round-half-up. Assume each hour is a 1-hour interval.
- Output JSON: `{"capacity_w": int, "inverter_limit_w": int, "hours": [{"hour", "raw_w", "clipped_w",
  "curtailed_w"}, ...], "raw_kwh": <sum raw_w / 1000 rounded 3 half-up>, "clipped_kwh": <sum clipped_w / 1000
  rounded 3 half-up>, "curtailed_kwh": <sum curtailed_w / 1000 rounded 3 half-up>}`.
  Empty `hours` yields empty list and all three totals as 0.0.
- Invalid JSON/schema/values, duplicate hour, unreadable file, or wrong arguments: print an error to
  stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def q(value, places):
    quant = Decimal(1).scaleb(-places)
    return float(value.quantize(quant, rounding=ROUND_HALF_UP))


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    panels = data.get("panels")
    hours = data.get("hours")
    limit = data.get("inverter_limit_w")
    pr = data.get("performance_ratio")
    if not isinstance(panels, list) or not panels:
        raise CliError("panels must be a non-empty list")
    if not isinstance(hours, list):
        raise CliError("hours must be a list")
    if type(limit) is not int or limit <= 0:
        raise CliError("inverter_limit_w must be a positive integer")
    if isinstance(pr, bool) or not isinstance(pr, (int, float)):
        raise CliError("bad performance_ratio")
    pr_dec = Decimal(str(pr))
    if pr_dec <= 0 or pr_dec > 1:
        raise CliError("performance_ratio must be in (0, 1]")

    capacity = 0
    for panel in panels:
        if not isinstance(panel, dict):
            raise CliError("bad panel")
        watts = panel.get("watts")
        count = panel.get("count")
        if type(watts) is not int or watts <= 0 or type(count) is not int or count <= 0:
            raise CliError("bad panel watts/count")
        capacity += watts * count

    seen_hours = set()
    parsed_hours = []
    for h in hours:
        if not isinstance(h, dict):
            raise CliError("bad hour record")
        hour = h.get("hour")
        irr = h.get("irradiance")
        if type(hour) is not int or hour < 0 or hour > 23:
            raise CliError("bad hour")
        if hour in seen_hours:
            raise CliError(f"duplicate hour: {hour}")
        seen_hours.add(hour)
        if type(irr) is not int or irr < 0 or irr > 1200:
            raise CliError("bad irradiance")
        parsed_hours.append((hour, irr))

    limit_dec = Decimal(limit)
    cap_dec = Decimal(capacity)
    out_hours = []
    sum_raw = Decimal(0)
    sum_clipped = Decimal(0)
    sum_curtailed = Decimal(0)
    for hour, irr in sorted(parsed_hours):
        raw = cap_dec * Decimal(irr) / Decimal(1000) * pr_dec
        clipped = min(raw, limit_dec)
        curtailed = raw - clipped
        sum_raw += raw
        sum_clipped += clipped
        sum_curtailed += curtailed
        out_hours.append({
            "hour": hour,
            "raw_w": q(raw, 2),
            "clipped_w": q(clipped, 2),
            "curtailed_w": q(curtailed, 2),
        })
    out = {
        "capacity_w": capacity,
        "inverter_limit_w": limit,
        "hours": out_hours,
        "raw_kwh": q(sum_raw / Decimal(1000), 3),
        "clipped_kwh": q(sum_clipped / Decimal(1000), 3),
        "curtailed_kwh": q(sum_curtailed / Decimal(1000), 3),
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_clipping_math(self):
        payload = {
            "panels": [{"watts": 100, "count": 10}],
            "hours": [
                {"hour": 10, "irradiance": 800},
                {"hour": 9, "irradiance": 500},
            ],
            "inverter_limit_w": 500,
            "performance_ratio": 0.9,
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["capacity_w"], 1000)
        h9, h10 = data["hours"]
        self.assertEqual(h9["hour"], 9)
        self.assertEqual(h9["raw_w"], 450.0)
        self.assertEqual(h9["clipped_w"], 450.0)
        self.assertEqual(h10["raw_w"], 720.0)
        self.assertEqual(h10["clipped_w"], 500.0)
        self.assertEqual(h10["curtailed_w"], 220.0)
        self.assertEqual(data["raw_kwh"], 1.17)
        self.assertEqual(data["clipped_kwh"], 0.95)
        self.assertEqual(data["curtailed_kwh"], 0.22)

    def test_invalid_pr(self):
        payload = {
            "panels": [{"watts": 100, "count": 1}], "hours": [],
            "inverter_limit_w": 100, "performance_ratio": 0,
        }
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_zero_irradiance_and_pr_one(self):
        payload = {
            "panels": [{"watts": 250, "count": 4}],
            "hours": [{"hour": 6, "irradiance": 0}, {"hour": 12, "irradiance": 1000}],
            "inverter_limit_w": 2000,
            "performance_ratio": 1,
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["hours"][0]["raw_w"], 0.0)
        self.assertEqual(data["hours"][1]["raw_w"], 1000.0)
        self.assertEqual(data["clipped_kwh"], 1.0)

    def test_hours_sorted(self):
        payload = {
            "panels": [{"watts": 50, "count": 2}],
            "hours": [{"hour": 14, "irradiance": 100}, {"hour": 8, "irradiance": 200}],
            "inverter_limit_w": 1000,
            "performance_ratio": 0.5,
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([h["hour"] for h in data["hours"]], [8, 14])
        self.assertEqual(data["hours"][0]["raw_w"], 10.0)
        self.assertEqual(data["hours"][1]["raw_w"], 5.0)

    def test_empty_hours(self):
        payload = {
            "panels": [{"watts": 100, "count": 1}], "hours": [],
            "inverter_limit_w": 100, "performance_ratio": 0.8,
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["hours"], [])
        self.assertEqual((data["raw_kwh"], data["clipped_kwh"], data["curtailed_kwh"]), (0.0, 0.0, 0.0))

    def test_invalid_inputs(self):
        base = {
            "panels": [{"watts": 100, "count": 1}],
            "hours": [{"hour": 10, "irradiance": 500}],
            "inverter_limit_w": 100,
            "performance_ratio": 0.8,
        }
        cases = [
            dict(base, panels=[]),
            dict(base, performance_ratio=1.1),
            dict(base, inverter_limit_w=0),
            dict(base, hours=[{"hour": 24, "irradiance": 100}]),
            dict(base, hours=[{"hour": 10, "irradiance": 1201}]),
            dict(base, hours=[{"hour": 10, "irradiance": 100}, {"hour": 10, "irradiance": 200}]),
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- C cli-tool-07: cyclecount (warehouse) ---
add_task(
    "C", "cli-tool-07", "cyclecount",
    "Warehouse cycle-count variance CLI (cyclecount)",
    r"""
Implement `tool.py`, a CLI that reconciles cycle-count variances against a percentage threshold.

Usage: `python3 tool.py INPUT [--threshold-pct X]`
- `INPUT` is a file path, or `-` to read JSON from stdin. Default threshold is `1.0` (percent).
- Input JSON: `{"counts": [{"sku": "A", "expected": 100, "counted": 95}, ...]}`. Extra keys ignored.
  `counts` may be empty.
- Validate: `sku` non-empty string unique in input; `expected` positive integer; `counted` non-negative
  integer (booleans/floats invalid). `--threshold-pct X` is a finite non-negative decimal number.
- For each SKU: `variance = counted - expected`; `variance_pct = (variance / expected * 100)` reported
  rounded to 2 decimals using round-half-up. Status is `MATCH` when `abs(variance * 100) <= threshold * expected`
  (compare raw unrounded values), else `SHORT` if variance < 0, else `OVER`.
- Output JSON: `{"items": [{"sku", "expected", "counted", "variance", "variance_pct", "status"}, ...]
  sorted by sku], "summary": {"MATCH": n, "SHORT": n, "OVER": n}}` (all three summary keys always
  present, including zeros).
- Invalid JSON/schema/values, duplicate sku, bad threshold, unreadable file, or wrong arguments: print an
  error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_threshold(value):
    try:
        d = Decimal(value)
    except (InvalidOperation, ValueError, TypeError):
        raise CliError("bad threshold")
    if not d.is_finite() or d < 0:
        raise CliError("bad threshold")
    return d


def run(argv):
    path = None
    threshold = Decimal("1.0")
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--threshold-pct":
            i += 1
            if i >= len(argv):
                raise CliError("--threshold-pct requires a value")
            threshold = parse_threshold(argv[i])
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--threshold-pct X]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    counts = data.get("counts")
    if not isinstance(counts, list):
        raise CliError("counts must be a list")

    seen = set()
    items = []
    summary = {"MATCH": 0, "SHORT": 0, "OVER": 0}
    for rec in counts:
        if not isinstance(rec, dict):
            raise CliError("bad count record")
        sku = rec.get("sku")
        expected = rec.get("expected")
        counted = rec.get("counted")
        if not isinstance(sku, str) or not sku:
            raise CliError("bad sku")
        if sku in seen:
            raise CliError(f"duplicate sku: {sku}")
        seen.add(sku)
        if type(expected) is not int or expected <= 0:
            raise CliError(f"{sku}: expected must be positive integer")
        if type(counted) is not int or counted < 0:
            raise CliError(f"{sku}: counted must be non-negative integer")
        variance = counted - expected
        pct = (Decimal(variance) * Decimal(100) / Decimal(expected)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if abs(Decimal(variance) * Decimal(100)) <= threshold * Decimal(expected):
            status = "MATCH"
        elif variance < 0:
            status = "SHORT"
        else:
            status = "OVER"
        summary[status] += 1
        items.append({
            "sku": sku,
            "expected": expected,
            "counted": counted,
            "variance": variance,
            "variance_pct": float(pct),
            "status": status,
        })

    items.sort(key=lambda r: r["sku"])
    print(json.dumps({"items": items, "summary": summary}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_statuses_and_summary(self):
        payload = {"counts": [
            {"sku": "B", "expected": 100, "counted": 100},
            {"sku": "A", "expected": 100, "counted": 90},
            {"sku": "C", "expected": 100, "counted": 110},
        ]}
        data = json_out(run_cli(["-", "--threshold-pct", "2"], stdin_text=json.dumps(payload)))
        self.assertEqual([i["sku"] for i in data["items"]], ["A", "B", "C"])
        self.assertEqual([i["status"] for i in data["items"]], ["SHORT", "MATCH", "OVER"])
        self.assertEqual(data["summary"], {"MATCH": 1, "SHORT": 1, "OVER": 1})
        self.assertEqual(data["items"][1]["variance_pct"], 0.0)

    def test_threshold_boundary_inclusive(self):
        payload = {"counts": [{"sku": "A", "expected": 100, "counted": 102}]}
        data = json_out(run_cli(["-", "--threshold-pct", "2.0"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["items"][0]["status"], "MATCH")
        data2 = json_out(run_cli(["-", "--threshold-pct", "1.99"], stdin_text=json.dumps(payload)))
        self.assertEqual(data2["items"][0]["status"], "OVER")

    def test_bad_expected_zero(self):
        payload = {"counts": [{"sku": "A", "expected": 0, "counted": 1}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_default_threshold_and_rounding(self):
        payload = {"counts": [
            {"sku": "A", "expected": 1000, "counted": 1009},
            {"sku": "B", "expected": 1000, "counted": 1011},
            {"sku": "C", "expected": 3, "counted": 4},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        rows = {r["sku"]: r for r in data["items"]}
        self.assertEqual(rows["A"]["status"], "MATCH")
        self.assertEqual(rows["B"]["status"], "OVER")
        self.assertEqual(rows["C"]["variance_pct"], 33.33)
        self.assertEqual(rows["C"]["status"], "OVER")

    def test_zero_threshold(self):
        payload = {"counts": [
            {"sku": "A", "expected": 10, "counted": 10},
            {"sku": "B", "expected": 10, "counted": 9},
        ]}
        data = json_out(run_cli(["-", "--threshold-pct", "0"], stdin_text=json.dumps(payload)))
        rows = {r["sku"]: r for r in data["items"]}
        self.assertEqual(rows["A"]["status"], "MATCH")
        self.assertEqual(rows["B"]["status"], "SHORT")

    def test_empty_counts(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"counts": []})))
        self.assertEqual(data, {"items": [], "summary": {"MATCH": 0, "SHORT": 0, "OVER": 0}})

    def test_invalid_records_and_threshold(self):
        cases = [
            {"counts": [{"sku": "A", "expected": 10, "counted": 10},
                        {"sku": "A", "expected": 10, "counted": 9}]},
            {"counts": [{"sku": "A", "expected": 10, "counted": -1}]},
            {"counts": [{"sku": "A", "expected": True, "counted": 1}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["-", "--threshold-pct", "-1"],
                                 stdin_text=json.dumps({"counts": []})).returncode, 2)
        self.assertEqual(run_cli(["-", "--threshold-pct", "nan"],
                                 stdin_text=json.dumps({"counts": []})).returncode, 2)
''',
)

# --- C cli-tool-08: enrollctl (campus) ---
add_task(
    "C", "cli-tool-08", "enrollctl",
    "Campus course enrollment processor CLI (enrollctl)",
    r"""
Implement `tool.py`, a CLI that processes course enrollment requests with priorities, prerequisites,
credit limits, and capacities.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"students": {"s1": {"max_credits": 15, "completed": ["C1"]}},
  "courses": [{"code": "C1", "credits": 3, "capacity": 2, "prereqs": []}],
  "requests": [{"student": "s1", "course": "C2", "priority": 1}]}`.
  Extra keys ignored. All top-level keys must be present with the right types (`students` object,
  `courses` list, `requests` list); requests may be empty.
- Validate: student keys non-empty; `max_credits` int >= 0; `completed` list of non-empty unique strings.
  Course `code` non-empty unique; `credits` int > 0; `capacity` int >= 0; `prereqs` list of unique known
  course codes (all prereq codes must exist in `courses`). Request `student`/`course` non-empty strings,
  `priority` any integer (bool invalid).
- Process requests sorted by `(priority, student, course, original_index)` ascending (smaller priority
  number first). For each request, evaluate in this exact order:
  1. If the same `(student, course)` pair was already encountered earlier in processing order, reject
     with reason `DUPLICATE`.
  2. Unknown student -> reject `UNKNOWN_STUDENT`.
  3. Unknown course -> reject `UNKNOWN_COURSE`.
  4. Course already in the student's completed list -> reject `COMPLETED`.
  5. Any prerequisite not in the student's completed list -> reject `PREREQ`.
  6. Adding the course credits would exceed `max_credits` -> reject `CREDIT_LIMIT`.
  7. If the course is at capacity -> add to waitlisted (does not consume credits).
  8. Otherwise enroll: consume credits and one seat.
- Output JSON: `{"enrolled": [{"student", "course"}], "waitlisted": [{"student", "course"}],
  "rejected": [{"student", "course", "reason"}]}`. Each list preserves processing order.
- Invalid JSON/schema/values, unknown prerequisite definition, unreadable file, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    students = data.get("students")
    courses = data.get("courses")
    requests = data.get("requests")
    if not isinstance(students, dict) or not isinstance(courses, list) or not isinstance(requests, list):
        raise CliError("bad top-level schema")

    stu_info = {}
    for sid in students:
        info = students[sid]
        if not isinstance(sid, str) or not sid or not isinstance(info, dict):
            raise CliError("bad student record")
        max_credits = info.get("max_credits")
        completed = info.get("completed")
        if type(max_credits) is not int or max_credits < 0:
            raise CliError(f"{sid}: bad max_credits")
        if not isinstance(completed, list) or any(not isinstance(c, str) or not c for c in completed):
            raise CliError(f"{sid}: bad completed list")
        if len(set(completed)) != len(completed):
            raise CliError(f"{sid}: duplicate completed course")
        stu_info[sid] = {"max_credits": max_credits, "completed": set(completed)}

    course_map = {}
    for c in courses:
        if not isinstance(c, dict):
            raise CliError("bad course record")
        code = c.get("code")
        credits = c.get("credits")
        capacity = c.get("capacity")
        prereqs = c.get("prereqs")
        if not isinstance(code, str) or not code:
            raise CliError("bad course code")
        if code in course_map:
            raise CliError(f"duplicate course: {code}")
        if type(credits) is not int or credits <= 0:
            raise CliError(f"{code}: bad credits")
        if type(capacity) is not int or capacity < 0:
            raise CliError(f"{code}: bad capacity")
        if not isinstance(prereqs, list) or any(not isinstance(p, str) or not p for p in prereqs):
            raise CliError(f"{code}: bad prereqs")
        if len(set(prereqs)) != len(prereqs):
            raise CliError(f"{code}: duplicate prereq")
        course_map[code] = {
            "credits": credits, "capacity": capacity, "prereqs": list(prereqs)
        }
    for code, cinfo in course_map.items():
        for p in cinfo["prereqs"]:
            if p not in course_map:
                raise CliError(f"{code}: unknown prereq {p}")

    parsed_reqs = []
    for idx, req in enumerate(requests):
        if not isinstance(req, dict):
            raise CliError("bad request record")
        sid = req.get("student")
        code = req.get("course")
        priority = req.get("priority")
        if not isinstance(sid, str) or not sid or not isinstance(code, str) or not code:
            raise CliError("bad request student/course")
        if type(priority) is not int:
            raise CliError("bad request priority")
        parsed_reqs.append((priority, sid, code, idx))
    parsed_reqs.sort(key=lambda x: (x[0], x[1], x[2], x[3]))

    enrolled = []
    waitlisted = []
    rejected = []
    seen_pairs = set()
    used_credits = {sid: 0 for sid in stu_info}
    filled = {code: 0 for code in course_map}

    for priority, sid, code, idx in parsed_reqs:
        pair = (sid, code)
        if pair in seen_pairs:
            rejected.append({"student": sid, "course": code, "reason": "DUPLICATE"})
            continue
        seen_pairs.add(pair)
        if sid not in stu_info:
            rejected.append({"student": sid, "course": code, "reason": "UNKNOWN_STUDENT"})
            continue
        if code not in course_map:
            rejected.append({"student": sid, "course": code, "reason": "UNKNOWN_COURSE"})
            continue
        cinfo = course_map[code]
        completed = stu_info[sid]["completed"]
        if code in completed:
            rejected.append({"student": sid, "course": code, "reason": "COMPLETED"})
            continue
        if any(p not in completed for p in cinfo["prereqs"]):
            rejected.append({"student": sid, "course": code, "reason": "PREREQ"})
            continue
        if used_credits[sid] + cinfo["credits"] > stu_info[sid]["max_credits"]:
            rejected.append({"student": sid, "course": code, "reason": "CREDIT_LIMIT"})
            continue
        if filled[code] >= cinfo["capacity"]:
            waitlisted.append({"student": sid, "course": code})
            continue
        filled[code] += 1
        used_credits[sid] += cinfo["credits"]
        enrolled.append({"student": sid, "course": code})

    out = {"enrolled": enrolled, "waitlisted": waitlisted, "rejected": rejected}
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_capacity_waitlist(self):
        payload = {
            "students": {"s1": {"max_credits": 12, "completed": []},
                         "s2": {"max_credits": 12, "completed": []}},
            "courses": [{"code": "C1", "credits": 3, "capacity": 1, "prereqs": []}],
            "requests": [
                {"student": "s2", "course": "C1", "priority": 2},
                {"student": "s1", "course": "C1", "priority": 1},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["enrolled"], [{"student": "s1", "course": "C1"}])
        self.assertEqual(data["waitlisted"], [{"student": "s2", "course": "C1"}])
        self.assertEqual(data["rejected"], [])

    def test_prereq_rejection(self):
        payload = {
            "students": {"s1": {"max_credits": 12, "completed": ["C0"]}},
            "courses": [
                {"code": "C0", "credits": 1, "capacity": 5, "prereqs": []},
                {"code": "C1", "credits": 3, "capacity": 5, "prereqs": ["C0", "C2"]},
                {"code": "C2", "credits": 3, "capacity": 5, "prereqs": []},
            ],
            "requests": [{"student": "s1", "course": "C1", "priority": 1}],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["rejected"][0]["reason"], "PREREQ")

    def test_invalid_unknown_prereq_definition(self):
        payload = {
            "students": {}, "courses": [{"code": "C1", "credits": 3, "capacity": 1, "prereqs": ["NOPE"]}],
            "requests": [],
        }
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_credit_limit_does_not_consume_seat(self):
        payload = {
            "students": {
                "a": {"max_credits": 2, "completed": []},
                "b": {"max_credits": 10, "completed": []},
            },
            "courses": [{"code": "C1", "credits": 3, "capacity": 1, "prereqs": []}],
            "requests": [
                {"student": "a", "course": "C1", "priority": 1},
                {"student": "b", "course": "C1", "priority": 2},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["enrolled"], [{"student": "b", "course": "C1"}])
        self.assertEqual(data["rejected"], [{"student": "a", "course": "C1", "reason": "CREDIT_LIMIT"}])

    def test_duplicate_completed_unknown(self):
        payload = {
            "students": {
                "s1": {"max_credits": 10, "completed": ["C0"]},
                "s2": {"max_credits": 10, "completed": []},
            },
            "courses": [
                {"code": "C0", "credits": 1, "capacity": 2, "prereqs": []},
                {"code": "C1", "credits": 3, "capacity": 2, "prereqs": []},
            ],
            "requests": [
                {"student": "s1", "course": "C1", "priority": 1},
                {"student": "s1", "course": "C1", "priority": 2},
                {"student": "ghost", "course": "C1", "priority": 3},
                {"student": "s2", "course": "NOPE", "priority": 4},
                {"student": "s1", "course": "C0", "priority": 5},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["enrolled"], [{"student": "s1", "course": "C1"}])
        self.assertEqual([r["reason"] for r in data["rejected"]],
                         ["DUPLICATE", "UNKNOWN_STUDENT", "UNKNOWN_COURSE", "COMPLETED"])

    def test_priority_tie_order_and_invalid_schema(self):
        payload = {
            "students": {
                "b": {"max_credits": 10, "completed": []},
                "a": {"max_credits": 10, "completed": []},
            },
            "courses": [{"code": "C1", "credits": 2, "capacity": 1, "prereqs": []}],
            "requests": [
                {"student": "b", "course": "C1", "priority": 1},
                {"student": "a", "course": "C1", "priority": 1},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["enrolled"], [{"student": "a", "course": "C1"}])
        self.assertEqual(data["waitlisted"], [{"student": "b", "course": "C1"}])
        bad_cases = [
            {"students": {}, "courses": [
                {"code": "C1", "credits": 3, "capacity": 1, "prereqs": []},
                {"code": "C1", "credits": 3, "capacity": 1, "prereqs": []}], "requests": []},
            {"students": {"a": {"max_credits": 5, "completed": []}},
             "courses": [{"code": "C1", "credits": 0, "capacity": 1, "prereqs": []}], "requests": []},
            {"students": {}, "courses": [{"code": "C1", "credits": 1, "capacity": -1, "prereqs": []}],
             "requests": []},
            {"students": {}, "courses": [], "requests": [{"student": "x", "course": "y", "priority": True}]},
        ]
        for payload in bad_cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- C log-summary: claimlog (insurance) ---
add_task(
    "C", "log-summary", "claimlog",
    "Insurance claim event log summary CLI (claimlog)",
    r"""
Implement `tool.py`, a CLI that summarizes insurance claim lifecycle event logs.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin.
- Line format: `<timestamp> claim=<id> event=<event>` plus optional extra `key=value` fields (ignored).
  Blank lines and lines starting with `#` (after stripping whitespace) are ignored.
- Timestamp must be valid `YYYY-MM-DDTHH:MM:SSZ`. `claim` is a non-empty token. `event` is one of
  `submitted`, `assigned`, `approved`, `rejected`, `paid`. A token without `=` or a missing/malformed
  required field is an error.
- For each claim: `events` = number of event lines; final `status` = event of the record with the latest
  `(timestamp, line_index)` (later line wins exact timestamp ties); `hours` = elapsed hours between the
  earliest and latest timestamp for that claim, rounded to 2 decimals using round-half-up.
- Output JSON: `{"claims": {claim_id: {"events": n, "status": final_event, "hours": h}}, "by_status":
  {final_status: number_of_claims}, "pending_claims": [sorted claim ids whose final status is not `paid`
  and not `rejected`]}`.
- Invalid line/schema/timestamp/event, unreadable file, or wrong arguments: print an error to stderr and
  exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
EVENTS = {"submitted", "assigned", "approved", "rejected", "paid"}


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def parse_ts(value):
    if not isinstance(value, str) or not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    text = read_text(argv[0])
    claims = {}
    for idx, raw in enumerate(text.splitlines()):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = line.split()
        ts = parse_ts(tokens[0])
        fields = {}
        for tok in tokens[1:]:
            if "=" not in tok:
                raise CliError(f"line {idx + 1}: malformed token")
            k, v = tok.split("=", 1)
            if not k:
                raise CliError(f"line {idx + 1}: malformed token")
            fields[k] = v
        claim = fields.get("claim")
        event = fields.get("event")
        if not claim:
            raise CliError(f"line {idx + 1}: missing claim")
        if event not in EVENTS:
            raise CliError(f"line {idx + 1}: bad event")
        claims.setdefault(claim, []).append((ts, idx, event))

    out_claims = {}
    by_status = {}
    pending = []
    for claim in sorted(claims):
        records = claims[claim]
        min_ts = min(r[0] for r in records)
        max_rec = max(records, key=lambda r: (r[0], r[1]))
        max_ts = max(r[0] for r in records)
        status = max_rec[2]
        delta = max_ts - min_ts
        hours = (Decimal(delta.total_seconds()) / Decimal(3600)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        out_claims[claim] = {
            "events": len(records),
            "status": status,
            "hours": float(hours),
        }
        by_status[status] = by_status.get(status, 0) + 1
        if status not in ("paid", "rejected"):
            pending.append(claim)

    out = {"claims": out_claims, "by_status": by_status, "pending_claims": sorted(pending)}
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_claim_lifecycle_summary(self):
        text = (
            "2026-01-01T09:00:00Z claim=C1 event=submitted actor=u1\n"
            "2026-01-01T11:30:00Z claim=C1 event=paid actor=u2\n"
            "2026-01-01T10:00:00Z claim=C2 event=submitted\n"
            "2026-01-01T12:00:00Z claim=C2 event=approved\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["claims"]["C1"], {"events": 2, "status": "paid", "hours": 2.5})
        self.assertEqual(data["claims"]["C2"], {"events": 2, "status": "approved", "hours": 2.0})
        self.assertEqual(data["by_status"], {"paid": 1, "approved": 1})
        self.assertEqual(data["pending_claims"], ["C2"])

    def test_out_of_order_timestamps(self):
        text = (
            "2026-01-01T12:00:00Z claim=C1 event=rejected\n"
            "2026-01-01T09:00:00Z claim=C1 event=submitted\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["claims"]["C1"], {"events": 2, "status": "rejected", "hours": 3.0})
        self.assertEqual(data["pending_claims"], [])

    def test_bad_event(self):
        text = "2026-01-01T09:00:00Z claim=C1 event=bogus\n"
        self.assertEqual(run_cli(["-"], stdin_text=text).returncode, 2)
''',
    r'''
    def test_same_timestamp_later_line_wins(self):
        text = (
            "2026-01-01T09:00:00Z claim=C1 event=assigned\n"
            "2026-01-01T09:00:00Z claim=C1 event=approved\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["claims"]["C1"], {"events": 2, "status": "approved", "hours": 0.0})
        self.assertEqual(data["pending_claims"], ["C1"])

    def test_single_event_and_rounding(self):
        text = (
            "2026-01-01T09:00:00Z claim=C1 event=submitted\n"
            "2026-01-01T09:00:00Z claim=C2 event=submitted\n"
            "2026-01-01T10:20:00Z claim=C2 event=assigned\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["claims"]["C1"]["hours"], 0.0)
        self.assertEqual(data["claims"]["C2"]["hours"], 1.33)
        self.assertEqual(data["pending_claims"], ["C1", "C2"])

    def test_comments_blank_and_empty(self):
        data = json_out(run_cli(["-"], stdin_text="# note\n\n"))
        self.assertEqual(data, {"claims": {}, "by_status": {}, "pending_claims": []})

    def test_malformed_lines(self):
        cases = [
            "2026-01-01T09:00:00Z claim=C1\n",
            "2026-01-01T09:00:00Z event=submitted\n",
            "2026-02-30T09:00:00Z claim=C1 event=submitted\n",
            "2026-01-01T09:00:00Z claim=C1 event=submitted badtoken\n",
        ]
        for text in cases:
            self.assertEqual(run_cli(["-"], stdin_text=text).returncode, 2)
''',
)


# ============================================================================
# BANK D TASKS
# ============================================================================

# --- D cli-tool-02: basketpricing (retail) ---
add_task(
    "D", "cli-tool-02", "basketpricing",
    "Retail basket promotion and discount CLI (basketpricing)",
    r"""
Implement `tool.py`, a CLI that prices a retail basket with B2G1 promotions and a percent discount.

Usage: `python3 tool.py INPUT [--percent P]`
- `INPUT` is a file path, or `-` to read JSON from stdin. `--percent P` is an integer 0..100 (default 0).
- Input JSON: `{"items": [{"sku": "A", "qty": 3, "unit_cents": 250, "promo": "B2G1"}, ...]}`.
  `promo` is optional and defaults to `""`; allowed values are `""` and `"B2G1"`. Extra keys ignored.
  `items` may be empty.
- Validate: `sku` non-empty string; `qty` integer > 0; `unit_cents` integer >= 0; `promo` string in
  `{"", "B2G1"}`; booleans/floats invalid for numeric fields. Duplicate SKU entries are merged by summing
  `qty`, but all duplicates of a SKU must have the same `unit_cents` and `promo` or it is an error.
- Pricing per SKU: for `B2G1`, `charged_qty = qty - qty // 3` (every group of 3 pays for 2); otherwise
  `charged_qty = qty`. `line_cents = charged_qty * unit_cents`; `savings_cents = (qty - charged_qty) * unit_cents`.
- `subtotal_cents` = sum of line_cents. `promo_savings_cents` = sum of savings_cents (informational only;
  subtotal already reflects it). `percent_discount_cents = subtotal_cents * percent // 100` (floor).
  `total_cents = subtotal_cents - percent_discount_cents`.
- Output JSON: `{"lines": [{"sku", "qty", "charged_qty", "line_cents", "savings_cents"}, ...] sorted
  by sku], "subtotal_cents", "promo_savings_cents", "percent_discount_cents", "total_cents"}`.
- Invalid JSON/schema/values, conflicting duplicates, unreadable file, bad option, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys


class CliError(Exception):
    pass


INT_RE = re.compile(r"^\d+$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    path = None
    percent = 0
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--percent":
            i += 1
            if i >= len(argv):
                raise CliError("--percent requires a value")
            raw = argv[i]
            if not INT_RE.match(raw):
                raise CliError("percent must be an integer")
            percent = int(raw)
            if percent > 100:
                raise CliError("percent must be 0..100")
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--percent P]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    items = data.get("items")
    if not isinstance(items, list):
        raise CliError("items must be a list")

    merged = {}
    for item in items:
        if not isinstance(item, dict):
            raise CliError("bad item")
        sku = item.get("sku")
        qty = item.get("qty")
        unit = item.get("unit_cents")
        promo = item.get("promo", "")
        if promo is None:
            promo = ""
        if not isinstance(sku, str) or not sku:
            raise CliError("bad sku")
        if type(qty) is not int or qty <= 0:
            raise CliError(f"{sku}: bad qty")
        if type(unit) is not int or unit < 0:
            raise CliError(f"{sku}: bad unit_cents")
        if not isinstance(promo, str) or promo not in ("", "B2G1"):
            raise CliError(f"{sku}: bad promo")
        if sku in merged:
            prev = merged[sku]
            if prev["unit_cents"] != unit or prev["promo"] != promo:
                raise CliError(f"{sku}: conflicting duplicate entries")
            prev["qty"] += qty
        else:
            merged[sku] = {"qty": qty, "unit_cents": unit, "promo": promo}

    lines = []
    subtotal = 0
    promo_savings = 0
    for sku in sorted(merged):
        rec = merged[sku]
        qty = rec["qty"]
        unit = rec["unit_cents"]
        if rec["promo"] == "B2G1":
            charged = qty - qty // 3
        else:
            charged = qty
        line = charged * unit
        savings = (qty - charged) * unit
        subtotal += line
        promo_savings += savings
        lines.append({
            "sku": sku, "qty": qty, "charged_qty": charged,
            "line_cents": line, "savings_cents": savings,
        })
    percent_discount = subtotal * percent // 100
    out = {
        "lines": lines,
        "subtotal_cents": subtotal,
        "promo_savings_cents": promo_savings,
        "percent_discount_cents": percent_discount,
        "total_cents": subtotal - percent_discount,
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_promo_and_percent(self):
        payload = {"items": [
            {"sku": "A", "qty": 3, "unit_cents": 250, "promo": "B2G1"},
            {"sku": "B", "qty": 2, "unit_cents": 100},
        ]}
        data = json_out(run_cli(["-", "--percent", "10"], stdin_text=json.dumps(payload)))
        lines = {l["sku"]: l for l in data["lines"]}
        self.assertEqual(lines["A"]["charged_qty"], 2)
        self.assertEqual(lines["A"]["line_cents"], 500)
        self.assertEqual(lines["A"]["savings_cents"], 250)
        self.assertEqual(data["subtotal_cents"], 700)
        self.assertEqual(data["promo_savings_cents"], 250)
        self.assertEqual(data["percent_discount_cents"], 70)
        self.assertEqual(data["total_cents"], 630)

    def test_empty_basket(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"items": []})))
        self.assertEqual(data, {"lines": [], "subtotal_cents": 0, "promo_savings_cents": 0,
                               "percent_discount_cents": 0, "total_cents": 0})

    def test_bad_percent(self):
        payload = {"items": []}
        self.assertEqual(run_cli(["-", "--percent", "101"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["-", "--percent", "-5"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_b2g1_larger_quantities(self):
        payload = {"items": [
            {"sku": "A", "qty": 5, "unit_cents": 100, "promo": "B2G1"},
            {"sku": "B", "qty": 6, "unit_cents": 50, "promo": "B2G1"},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        lines = {l["sku"]: l for l in data["lines"]}
        self.assertEqual(lines["A"]["charged_qty"], 4)
        self.assertEqual(lines["B"]["charged_qty"], 4)
        self.assertEqual(data["subtotal_cents"], 600)

    def test_duplicate_merge_and_floor_discount(self):
        payload = {"items": [
            {"sku": "A", "qty": 1, "unit_cents": 199},
            {"sku": "A", "qty": 1, "unit_cents": 199},
        ]}
        data = json_out(run_cli(["-", "--percent", "15"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["lines"], [{"sku": "A", "qty": 2, "charged_qty": 2,
                                           "line_cents": 398, "savings_cents": 0}])
        self.assertEqual(data["percent_discount_cents"], 59)
        self.assertEqual(data["total_cents"], 339)

    def test_conflicting_duplicate(self):
        payload = {"items": [
            {"sku": "A", "qty": 1, "unit_cents": 100},
            {"sku": "A", "qty": 1, "unit_cents": 120},
        ]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        payload2 = {"items": [
            {"sku": "A", "qty": 1, "unit_cents": 100, "promo": "B2G1"},
            {"sku": "A", "qty": 1, "unit_cents": 100},
        ]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload2)).returncode, 2)

    def test_invalid_items(self):
        for item in [
            {"sku": "", "qty": 1, "unit_cents": 100},
            {"sku": "A", "qty": 0, "unit_cents": 100},
            {"sku": "A", "qty": 1, "unit_cents": -1},
            {"sku": "A", "qty": 1, "unit_cents": 100, "promo": "BOGO"},
        ]:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps({"items": [item]})).returncode, 2)
''',
)

# --- D cli-tool-03: refillcheck (pharmacy) ---
add_task(
    "D", "cli-tool-03", "refillcheck",
    "Pharmacy prescription refill eligibility CLI (refillcheck)",
    r"""
Implement `tool.py`, a CLI that determines prescription refill eligibility as of a given date.

Usage: `python3 tool.py INPUT --as-of YYYY-MM-DD` (options may appear before or after INPUT)
- `INPUT` is a file path, or `-` to read JSON from stdin. `--as-of` is required.
- Input JSON: `{"prescriptions": [{"id": "RX1", "patient": "p1", "drug": "M1", "days_supply": 30,
  "refills_left": 2, "last_fill": "2026-01-01"}, ...]}`. Extra keys ignored; list may be empty.
- Validate: `id`, `patient`, `drug` non-empty strings; `id` unique; `days_supply` integer > 0;
  `refills_left` integer >= 0; `last_fill` and `--as-of` are valid `YYYY-MM-DD` dates. Booleans invalid
  for integers.
- `next_eligible = last_fill + days_supply days`. `days_delta = (as_of - next_eligible).days` (negative
  when too early, positive when overdue).
- Eligibility rules in precedence order:
  1. `refills_left == 0` -> `eligible: false`, `reason: "NO_REFILLS"`.
  2. `as_of < next_eligible` -> `eligible: false`, `reason: "TOO_EARLY"`.
  3. Otherwise -> `eligible: true`, `reason: ""`.
- Output JSON: `{"as_of": "YYYY-MM-DD", "items": [{"id", "patient", "drug", "eligible", "reason",
  "next_eligible", "days_delta"}, ...] sorted by id}`.
- Invalid JSON/schema/date, duplicate id, unreadable file, missing/bad options, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import date as Date, timedelta


class CliError(Exception):
    pass


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise CliError(f"bad date: {value!r}")
    try:
        return Date.fromisoformat(value)
    except ValueError:
        raise CliError(f"bad date: {value!r}")


def run(argv):
    path = None
    as_of_raw = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--as-of":
            i += 1
            if i >= len(argv):
                raise CliError("--as-of requires a value")
            as_of_raw = argv[i]
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None or as_of_raw is None:
        raise CliError("usage: tool.py INPUT --as-of YYYY-MM-DD")
    as_of = parse_date(as_of_raw)
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    rxs = data.get("prescriptions")
    if not isinstance(rxs, list):
        raise CliError("prescriptions must be a list")

    seen = set()
    items = []
    for rx in rxs:
        if not isinstance(rx, dict):
            raise CliError("bad prescription record")
        rid = rx.get("id")
        patient = rx.get("patient")
        drug = rx.get("drug")
        days_supply = rx.get("days_supply")
        refills_left = rx.get("refills_left")
        if not all(isinstance(x, str) and x for x in (rid, patient, drug)):
            raise CliError("bad prescription id/patient/drug")
        if rid in seen:
            raise CliError(f"duplicate prescription id: {rid}")
        seen.add(rid)
        if type(days_supply) is not int or days_supply <= 0:
            raise CliError(f"{rid}: bad days_supply")
        if type(refills_left) is not int or refills_left < 0:
            raise CliError(f"{rid}: bad refills_left")
        last_fill = parse_date(rx.get("last_fill"))
        next_eligible = last_fill + timedelta(days=days_supply)
        if refills_left == 0:
            eligible, reason = False, "NO_REFILLS"
        elif as_of < next_eligible:
            eligible, reason = False, "TOO_EARLY"
        else:
            eligible, reason = True, ""
        items.append({
            "id": rid,
            "patient": patient,
            "drug": drug,
            "eligible": eligible,
            "reason": reason,
            "next_eligible": next_eligible.isoformat(),
            "days_delta": (as_of - next_eligible).days,
        })

    items.sort(key=lambda r: r["id"])
    print(json.dumps({"as_of": as_of.isoformat(), "items": items}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_eligible_and_too_early(self):
        payload = {"prescriptions": [
            {"id": "RX2", "patient": "p1", "drug": "M1", "days_supply": 30,
             "refills_left": 2, "last_fill": "2026-01-01"},
            {"id": "RX1", "patient": "p2", "drug": "M2", "days_supply": 30,
             "refills_left": 1, "last_fill": "2026-01-15"},
        ]}
        data = json_out(run_cli(["-", "--as-of", "2026-01-31"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["as_of"], "2026-01-31")
        self.assertEqual([i["id"] for i in data["items"]], ["RX1", "RX2"])
        rx1, rx2 = data["items"]
        self.assertEqual(rx1["eligible"], False)
        self.assertEqual(rx1["reason"], "TOO_EARLY")
        self.assertEqual(rx1["days_delta"], -14)
        self.assertEqual(rx2["eligible"], True)
        self.assertEqual(rx2["reason"], "")

    def test_exact_eligible_day(self):
        payload = {"prescriptions": [
            {"id": "RX1", "patient": "p1", "drug": "M1", "days_supply": 30,
             "refills_left": 1, "last_fill": "2026-01-01"},
        ]}
        data = json_out(run_cli(["--as-of", "2026-01-31", "-"], stdin_text=json.dumps(payload)))
        item = data["items"][0]
        self.assertEqual(item["eligible"], True)
        self.assertEqual(item["reason"], "")
        self.assertEqual(item["next_eligible"], "2026-01-31")
        self.assertEqual(item["days_delta"], 0)

    def test_missing_as_of(self):
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps({"prescriptions": []})).returncode, 2)
''',
    r'''
    def test_no_refills_precedence_and_overdue(self):
        payload = {"prescriptions": [
            {"id": "A", "patient": "p", "drug": "d", "days_supply": 10,
             "refills_left": 0, "last_fill": "2026-01-01"},
            {"id": "B", "patient": "p", "drug": "d", "days_supply": 10,
             "refills_left": 5, "last_fill": "2026-01-01"},
        ]}
        data = json_out(run_cli(["-", "--as-of", "2026-01-05"], stdin_text=json.dumps(payload)))
        a, b = data["items"]
        self.assertEqual(a["reason"], "NO_REFILLS")
        self.assertEqual(b["reason"], "TOO_EARLY")
        self.assertEqual(b["days_delta"], -6)
        data2 = json_out(run_cli(["-", "--as-of", "2026-01-20"], stdin_text=json.dumps(payload)))
        b2 = data2["items"][1]
        self.assertEqual(b2["eligible"], True)
        self.assertEqual(b2["days_delta"], 9)

    def test_empty_list(self):
        data = json_out(run_cli(["-", "--as-of", "2026-01-01"], stdin_text=json.dumps({"prescriptions": []})))
        self.assertEqual(data, {"as_of": "2026-01-01", "items": []})

    def test_invalid_inputs(self):
        base = {"id": "A", "patient": "p", "drug": "d", "days_supply": 10,
                "refills_left": 1, "last_fill": "2026-01-01"}
        cases = [
            {"prescriptions": [dict(base, days_supply=0)]},
            {"prescriptions": [dict(base, refills_left=-1)]},
            {"prescriptions": [base, dict(base)]},
            {"prescriptions": [dict(base, last_fill="2026-02-30")]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-", "--as-of", "2026-02-01"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["-", "--as-of", "bad"], stdin_text=json.dumps({"prescriptions": []})).returncode, 2)
''',
)

# --- D cli-tool-04: boxindex (archive) ---
add_task(
    "D", "cli-tool-04", "boxindex",
    "Archive box date and tag finder CLI (boxindex)",
    r"""
Implement `tool.py`, a CLI that finds archive boxes covering a date and/or tag.

Usage: `python3 tool.py INPUT [--date YYYY-MM-DD] [--tag TAG]` (options may appear before or after INPUT)
- `INPUT` is a file path, or `-` to read JSON from stdin. At least one of `--date` or `--tag` is required.
- Input JSON: `{"boxes": [{"box": "B01", "from": "2020-01-01", "to": "2020-12-31", "tags": ["tax"]}, ...]}`.
  Extra keys ignored; `boxes` may be empty.
- Validate: `box` non-empty string unique; `from` and `to` valid `YYYY-MM-DD` dates with `from <= to`;
  `tags` list of strings.
- A box matches if all provided filters match:
  - `--date D`: `from <= D <= to` (inclusive boundaries).
  - `--tag T`: T matches one of the box tags case-insensitively (exact string, not glob).
- Output JSON: `{"date": <provided date string or null>, "tag": <provided tag or null>, "count": N,
  "boxes": [matching box ids sorted lexicographically]}`.
- Invalid JSON/schema/date/range, duplicate box id, no filters, unreadable file, bad options, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import date as Date


class CliError(Exception):
    pass


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise CliError(f"bad date: {value!r}")
    try:
        return Date.fromisoformat(value)
    except ValueError:
        raise CliError(f"bad date: {value!r}")


def run(argv):
    path = None
    date_filter = None
    tag_filter = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--date":
            i += 1
            if i >= len(argv):
                raise CliError("--date requires a value")
            date_filter = parse_date(argv[i])
        elif arg == "--tag":
            i += 1
            if i >= len(argv):
                raise CliError("--tag requires a value")
            tag_filter = argv[i]
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--date D] [--tag T]")
    if date_filter is None and tag_filter is None:
        raise CliError("at least one of --date or --tag is required")

    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    boxes = data.get("boxes")
    if not isinstance(boxes, list):
        raise CliError("boxes must be a list")

    seen = set()
    parsed = []
    for b in boxes:
        if not isinstance(b, dict):
            raise CliError("bad box record")
        bid = b.get("box")
        tag_list = b.get("tags")
        if not isinstance(bid, str) or not bid:
            raise CliError("bad box id")
        if bid in seen:
            raise CliError(f"duplicate box id: {bid}")
        seen.add(bid)
        start = parse_date(b.get("from"))
        end = parse_date(b.get("to"))
        if start > end:
            raise CliError(f"{bid}: from date after to date")
        if not isinstance(tag_list, list) or any(not isinstance(t, str) for t in tag_list):
            raise CliError(f"{bid}: bad tags")
        parsed.append({"box": bid, "from": start, "to": end, "tags": tag_list})

    matches = []
    for rec in parsed:
        if date_filter is not None and not (rec["from"] <= date_filter <= rec["to"]):
            continue
        if tag_filter is not None and not any(t.lower() == tag_filter.lower() for t in rec["tags"]):
            continue
        matches.append(rec["box"])
    matches.sort()
    out = {
        "date": date_filter.isoformat() if date_filter is not None else None,
        "tag": tag_filter,
        "count": len(matches),
        "boxes": matches,
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_date_boundaries_inclusive(self):
        payload = {"boxes": [
            {"box": "B2", "from": "2020-01-01", "to": "2020-12-31", "tags": ["tax"]},
            {"box": "B1", "from": "2020-06-01", "to": "2020-06-30", "tags": []},
        ]}
        data = json_out(run_cli(["-", "--date", "2020-01-01"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["boxes"], ["B2"])
        self.assertEqual(data["count"], 1)
        data2 = json_out(run_cli(["-", "--date", "2020-06-30"], stdin_text=json.dumps(payload)))
        self.assertEqual(data2["boxes"], ["B1", "B2"])

    def test_tag_filter_case_insensitive(self):
        payload = {"boxes": [
            {"box": "B1", "from": "2020-01-01", "to": "2020-12-31", "tags": ["Tax", "legal"]},
            {"box": "B2", "from": "2020-01-01", "to": "2020-12-31", "tags": ["legal"]},
        ]}
        data = json_out(run_cli(["-", "--tag", "TAX"], stdin_text=json.dumps(payload)))
        self.assertEqual(data, {"date": None, "tag": "TAX", "count": 1, "boxes": ["B1"]})

    def test_no_filter_error(self):
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps({"boxes": []})).returncode, 2)
''',
    r'''
    def test_both_filters_and_sort(self):
        payload = {"boxes": [
            {"box": "Z", "from": "2020-01-01", "to": "2020-12-31", "tags": ["tax"]},
            {"box": "A", "from": "2020-03-01", "to": "2020-09-30", "tags": ["tax"]},
            {"box": "M", "from": "2020-03-01", "to": "2020-09-30", "tags": ["other"]},
        ]}
        data = json_out(run_cli(["--date", "2020-06-15", "--tag", "Tax", "-"],
                                stdin_text=json.dumps(payload)))
        self.assertEqual(data["boxes"], ["A", "Z"])
        self.assertEqual(data["date"], "2020-06-15")
        data2 = json_out(run_cli(["-", "--tag", "tax"], stdin_text=json.dumps(payload)))
        self.assertEqual(data2["boxes"], ["A", "Z"])

    def test_invalid_range_and_duplicates(self):
        bad_range = {"boxes": [{"box": "A", "from": "2021-01-01", "to": "2020-01-01", "tags": []}]}
        self.assertEqual(run_cli(["-", "--tag", "x"], stdin_text=json.dumps(bad_range)).returncode, 2)
        dup = {"boxes": [
            {"box": "A", "from": "2020-01-01", "to": "2020-12-31", "tags": []},
            {"box": "A", "from": "2020-01-01", "to": "2020-12-31", "tags": []},
        ]}
        self.assertEqual(run_cli(["-", "--tag", "x"], stdin_text=json.dumps(dup)).returncode, 2)
        self.assertEqual(run_cli(["-", "--date", "2020-02-30"],
                                 stdin_text=json.dumps({"boxes": []})).returncode, 2)

    def test_empty_boxes(self):
        data = json_out(run_cli(["-", "--date", "2020-01-01"], stdin_text=json.dumps({"boxes": []})))
        self.assertEqual(data, {"date": "2020-01-01", "tag": None, "count": 0, "boxes": []})
''',
)

# --- D cli-tool-05: zonerate (shipping) ---
add_task(
    "D", "cli-tool-05", "zonerate",
    "Shipping zone rate calculator CLI (zonerate)",
    r"""
Implement `tool.py`, a CLI that calculates shipping charges from weight, zone, and express flag.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"shipments": [{"id": "S1", "weight_g": 1200, "zone": 3, "express": false}, ...]}`.
  Extra keys ignored; `shipments` may be empty.
- Validate: `id` non-empty unique string; `weight_g` integer in 1..30000 inclusive; `zone` integer in
  1..4; `express` must be a JSON boolean. Booleans are invalid for integer fields.
- Rate table (cents):
  zone 1: base 400, per_unit 100; zone 2: base 550, per_unit 120;
  zone 3: base 700, per_unit 150; zone 4: base 900, per_unit 200.
- `units = ceil(weight_g / 500)` = `(weight_g + 499) // 500`. `base_cents` = zone base;
  `weight_cents = units * per_unit`; `express_cents = 300 + weight_cents` if express else 0;
  `total_cents = base_cents + weight_cents + express_cents`.
- Output JSON: `{"shipments": [{"id", "zone", "units", "base_cents", "weight_cents", "express_cents",
  "total_cents"}, ...] sorted by id, "grand_total_cents": <sum of all total_cents>}`.
- Invalid JSON/schema/values, duplicate id, unreadable file, or wrong arguments: print an error to
  stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


RATES = {
    1: (400, 100),
    2: (550, 120),
    3: (700, 150),
    4: (900, 200),
}


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    shipments = data.get("shipments")
    if not isinstance(shipments, list):
        raise CliError("shipments must be a list")

    seen = set()
    rows = []
    grand = 0
    for s in shipments:
        if not isinstance(s, dict):
            raise CliError("bad shipment")
        sid = s.get("id")
        weight = s.get("weight_g")
        zone = s.get("zone")
        express = s.get("express")
        if not isinstance(sid, str) or not sid:
            raise CliError("bad shipment id")
        if sid in seen:
            raise CliError(f"duplicate shipment id: {sid}")
        seen.add(sid)
        if type(weight) is not int or weight < 1 or weight > 30000:
            raise CliError(f"{sid}: bad weight_g")
        if type(zone) is not int or zone not in RATES:
            raise CliError(f"{sid}: bad zone")
        if not isinstance(express, bool):
            raise CliError(f"{sid}: bad express")
        base, per = RATES[zone]
        units = (weight + 499) // 500
        weight_cents = units * per
        express_cents = 300 + weight_cents if express else 0
        total = base + weight_cents + express_cents
        grand += total
        rows.append({
            "id": sid, "zone": zone, "units": units, "base_cents": base,
            "weight_cents": weight_cents, "express_cents": express_cents,
            "total_cents": total,
        })

    rows.sort(key=lambda r: r["id"])
    print(json.dumps({"shipments": rows, "grand_total_cents": grand}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_standard_and_express(self):
        payload = {"shipments": [
            {"id": "S2", "weight_g": 1200, "zone": 3, "express": True},
            {"id": "S1", "weight_g": 500, "zone": 1, "express": False},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([s["id"] for s in data["shipments"]], ["S1", "S2"])
        s1, s2 = data["shipments"]
        self.assertEqual(s1, {"id": "S1", "zone": 1, "units": 1, "base_cents": 400,
                               "weight_cents": 100, "express_cents": 0, "total_cents": 500})
        self.assertEqual(s2["units"], 3)
        self.assertEqual(s2["base_cents"], 700)
        self.assertEqual(s2["weight_cents"], 450)
        self.assertEqual(s2["express_cents"], 750)
        self.assertEqual(s2["total_cents"], 1900)
        self.assertEqual(data["grand_total_cents"], 2400)

    def test_ceil_boundary(self):
        payload = {"shipments": [{"id": "S1", "weight_g": 501, "zone": 1, "express": False}]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["shipments"][0]["units"], 2)

    def test_invalid_zone(self):
        payload = {"shipments": [{"id": "S1", "weight_g": 100, "zone": 5, "express": False}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_weight_limits(self):
        payload = {"shipments": [{"id": "S1", "weight_g": 30000, "zone": 4, "express": False}]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        s = data["shipments"][0]
        self.assertEqual(s["units"], 60)
        self.assertEqual(s["weight_cents"], 60 * 200)
        self.assertEqual(s["total_cents"], 900 + 12000)
        bad = {"shipments": [{"id": "S1", "weight_g": 30001, "zone": 1, "express": False}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad)).returncode, 2)
        bad0 = {"shipments": [{"id": "S1", "weight_g": 0, "zone": 1, "express": False}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad0)).returncode, 2)

    def test_empty_shipments(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"shipments": []})))
        self.assertEqual(data, {"shipments": [], "grand_total_cents": 0})

    def test_invalid_types_and_duplicates(self):
        cases = [
            {"shipments": [{"id": "A", "weight_g": 100, "zone": 1, "express": "yes"}]},
            {"shipments": [{"id": "A", "weight_g": True, "zone": 1, "express": False}]},
            {"shipments": [
                {"id": "A", "weight_g": 100, "zone": 1, "express": False},
                {"id": "A", "weight_g": 200, "zone": 2, "express": False},
            ]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- D cli-tool-06: meteraudit (utility) ---
add_task(
    "D", "cli-tool-06", "meteraudit",
    "Utility meter reading audit CLI (meteraudit)",
    r"""
Implement `tool.py`, a CLI that computes usage and detects rollovers/anomalies from meter readings.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"meters": [{"id": "M1", "readings": [{"date": "2026-01-01", "value": 1000}, ...]}, ...]}`.
  Extra keys ignored; `meters` may be empty; a meter's `readings` list may be empty.
- Validate: meter `id` non-empty and unique; each reading has valid `YYYY-MM-DD` date unique within that
  meter and integer `value` in 0..99999 inclusive. Booleans/floats invalid.
- Sort each meter's readings by date. For each consecutive pair `(prev, curr)`:
  - if `curr.value >= prev.value`: `usage = curr.value - prev.value`, `rollover = false`, `anomaly = false`.
  - else if `prev.value > 90000` and `curr.value < 10000`: meter rollover, `usage = 100000 - prev.value +
    curr.value`, `rollover = true`, `anomaly = false`.
  - else: `usage = 0`, `rollover = false`, `anomaly = true`.
- Per meter output (sorted by meter id): `id`, `segments` (chronological, each `{"from", "to", "usage",
  "rollover", "anomaly"}`), `total_usage` (sum of segment usages), `anomalies` (count of anomaly
  segments), `rollovers` (count of rollover segments).
- Output JSON: `{"meters": [...]}`.
- Invalid JSON/schema/date/value, duplicate meter id, duplicate reading date, unreadable file, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import date as Date


class CliError(Exception):
    pass


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise CliError(f"bad date: {value!r}")
    try:
        return Date.fromisoformat(value)
    except ValueError:
        raise CliError(f"bad date: {value!r}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    meters = data.get("meters")
    if not isinstance(meters, list):
        raise CliError("meters must be a list")

    seen_ids = set()
    out_meters = []
    for m in meters:
        if not isinstance(m, dict):
            raise CliError("bad meter record")
        mid = m.get("id")
        readings = m.get("readings")
        if not isinstance(mid, str) or not mid:
            raise CliError("bad meter id")
        if mid in seen_ids:
            raise CliError(f"duplicate meter id: {mid}")
        seen_ids.add(mid)
        if not isinstance(readings, list):
            raise CliError(f"{mid}: readings must be a list")
        seen_dates = set()
        parsed = []
        for r in readings:
            if not isinstance(r, dict):
                raise CliError(f"{mid}: bad reading")
            d = parse_date(r.get("date"))
            v = r.get("value")
            if d in seen_dates:
                raise CliError(f"{mid}: duplicate reading date {d.isoformat()}")
            seen_dates.add(d)
            if type(v) is not int or v < 0 or v > 99999:
                raise CliError(f"{mid}: bad reading value")
            parsed.append((d, v))
        parsed.sort(key=lambda x: x[0])
        segments = []
        total = 0
        anomalies = 0
        rollovers = 0
        for (d1, v1), (d2, v2) in zip(parsed, parsed[1:]):
            if v2 >= v1:
                usage, rollover, anomaly = v2 - v1, False, False
            elif v1 > 90000 and v2 < 10000:
                usage, rollover, anomaly = 100000 - v1 + v2, True, False
            else:
                usage, rollover, anomaly = 0, False, True
            total += usage
            if anomaly:
                anomalies += 1
            if rollover:
                rollovers += 1
            segments.append({
                "from": d1.isoformat(), "to": d2.isoformat(), "usage": usage,
                "rollover": rollover, "anomaly": anomaly,
            })
        out_meters.append({
            "id": mid, "segments": segments, "total_usage": total,
            "anomalies": anomalies, "rollovers": rollovers,
        })

    out_meters.sort(key=lambda r: r["id"])
    print(json.dumps({"meters": out_meters}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_normal_and_rollover(self):
        payload = {"meters": [{
            "id": "M1",
            "readings": [
                {"date": "2026-03-01", "value": 1500},
                {"date": "2026-01-01", "value": 99990},
                {"date": "2026-02-01", "value": 100},
            ],
        }]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        m = data["meters"][0]
        self.assertEqual([s["usage"] for s in m["segments"]], [110, 1400])
        self.assertEqual(m["segments"][0]["rollover"], True)
        self.assertEqual(m["segments"][0]["anomaly"], False)
        self.assertEqual(m["total_usage"], 1510)
        self.assertEqual(m["rollovers"], 1)

    def test_empty_meters(self):
        self.assertEqual(json_out(run_cli(["-"], stdin_text=json.dumps({"meters": []}))), {"meters": []})

    def test_invalid_value(self):
        payload = {"meters": [{"id": "M1", "readings": [{"date": "2026-01-01", "value": 100000}]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_anomaly_drop(self):
        payload = {"meters": [{
            "id": "M1",
            "readings": [
                {"date": "2026-01-01", "value": 5000},
                {"date": "2026-02-01", "value": 4000},
                {"date": "2026-03-01", "value": 4500},
            ],
        }]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        m = data["meters"][0]
        self.assertEqual(m["segments"][0], {"from": "2026-01-01", "to": "2026-02-01",
                                            "usage": 0, "rollover": False, "anomaly": True})
        self.assertEqual(m["segments"][1]["usage"], 500)
        self.assertEqual(m["anomalies"], 1)
        self.assertEqual(m["total_usage"], 500)

    def test_rollover_boundary(self):
        payload = {"meters": [{
            "id": "M1",
            "readings": [
                {"date": "2026-01-01", "value": 90001},
                {"date": "2026-02-01", "value": 9999},
            ],
        }, {
            "id": "M2",
            "readings": [
                {"date": "2026-01-01", "value": 90000},
                {"date": "2026-02-01", "value": 9999},
            ],
        }]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        m1, m2 = data["meters"]
        self.assertEqual(m1["segments"][0]["usage"], 100000 - 90001 + 9999)
        self.assertEqual(m1["segments"][0]["rollover"], True)
        self.assertEqual(m2["segments"][0]["anomaly"], True)
        self.assertEqual(m2["segments"][0]["usage"], 0)

    def test_single_and_empty_readings(self):
        payload = {"meters": [
            {"id": "A", "readings": []},
            {"id": "B", "readings": [{"date": "2026-01-01", "value": 5}]},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        for m in data["meters"]:
            self.assertEqual(m["segments"], [])
            self.assertEqual(m["total_usage"], 0)

    def test_duplicate_dates_and_bad_types(self):
        dup = {"meters": [{"id": "M1", "readings": [
            {"date": "2026-01-01", "value": 1},
            {"date": "2026-01-01", "value": 2},
        ]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(dup)).returncode, 2)
        bad_date = {"meters": [{"id": "M1", "readings": [{"date": "2026-02-30", "value": 1}]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad_date)).returncode, 2)
        bad_val = {"meters": [{"id": "M1", "readings": [{"date": "2026-01-01", "value": True}]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(bad_val)).returncode, 2)
''',
)

# --- D cli-tool-07: bomcheck (assembly) ---
add_task(
    "D", "cli-tool-07", "bomcheck",
    "Assembly bill-of-materials explosion CLI (bomcheck)",
    r"""
Implement `tool.py`, a CLI that explodes a bill of materials against demand and stock.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"demand": [{"part": "P1", "qty": 2}], "bom": {"P1": [{"part": "P2", "qty": 3}], "P2": []},
  "stock": {"P2": 4}}`. Missing `demand`/`bom`/`stock` default to empty; extra keys ignored.
- Validate: `demand` list of objects with non-empty `part` string and positive integer `qty`; duplicate
  demand entries for the same part are summed. `bom` object mapping non-empty part names to lists of
  child objects with non-empty `part` string and positive integer `qty`; duplicate child entries for the
  same part within one parent are summed. `stock` object mapping part names to non-negative integer
  quantities (missing parts default to 0). Booleans/floats invalid for quantities.
- A part not present in `bom` (or mapped to an empty list) is a leaf. Required quantities explode
  recursively: each demanded part contributes its demanded quantity, and each parent's children
  contribute `parent_required * child_qty`. The output includes all parts that appear in demand or in
  the explosion (including top-level demanded parts). Cycles in `bom` are errors (stderr message mentions
  `cycle`, exit 2).
- Output JSON: `{"parts": [{"part", "required", "in_stock", "shortage"}, ...] sorted by part,
  "total_shortage": sum of shortages}` where `in_stock = stock.get(part, 0)` and
  `shortage = max(0, required - in_stock)`.
- Invalid JSON/schema/values, cycle, unreadable file, or wrong arguments: print an error to stderr and
  exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    demand = data.get("demand", [])
    bom = data.get("bom", {})
    stock = data.get("stock", {})
    if not isinstance(demand, list) or not isinstance(bom, dict) or not isinstance(stock, dict):
        raise CliError("bad top-level schema")

    demand_map = {}
    for d in demand:
        if not isinstance(d, dict):
            raise CliError("bad demand record")
        part = d.get("part")
        qty = d.get("qty")
        if not isinstance(part, str) or not part:
            raise CliError("bad demand part")
        if type(qty) is not int or qty <= 0:
            raise CliError("bad demand qty")
        demand_map[part] = demand_map.get(part, 0) + qty

    bom_children = {}
    for parent, children in bom.items():
        if not isinstance(parent, str) or not parent:
            raise CliError("bad bom part")
        if not isinstance(children, list):
            raise CliError(f"{parent}: children must be a list")
        cmap = {}
        for child in children:
            if not isinstance(child, dict):
                raise CliError(f"{parent}: bad child record")
            cpart = child.get("part")
            cqty = child.get("qty")
            if not isinstance(cpart, str) or not cpart:
                raise CliError(f"{parent}: bad child part")
            if type(cqty) is not int or cqty <= 0:
                raise CliError(f"{parent}: bad child qty")
            cmap[cpart] = cmap.get(cpart, 0) + cqty
        bom_children[parent] = cmap

    stock_map = {}
    for part, qty in stock.items():
        if not isinstance(part, str) or not part:
            raise CliError("bad stock part")
        if type(qty) is not int or qty < 0:
            raise CliError(f"{part}: bad stock qty")
        stock_map[part] = qty

    required = {}
    visiting = []

    def explode(part, mult):
        if part in visiting:
            raise CliError(f"cycle detected involving {part}")
        required[part] = required.get(part, 0) + mult
        children = bom_children.get(part)
        if children:
            visiting.append(part)
            for cpart, cqty in children.items():
                explode(cpart, mult * cqty)
            visiting.pop()

    for part in sorted(demand_map):
        explode(part, demand_map[part])

    rows = []
    total_shortage = 0
    for part in sorted(required):
        req = required[part]
        in_stock = stock_map.get(part, 0)
        shortage = max(0, req - in_stock)
        total_shortage += shortage
        rows.append({
            "part": part, "required": req, "in_stock": in_stock, "shortage": shortage
        })
    print(json.dumps({"parts": rows, "total_shortage": total_shortage}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_explosion_and_shortage(self):
        payload = {
            "demand": [{"part": "P1", "qty": 2}],
            "bom": {
                "P1": [{"part": "P2", "qty": 3}, {"part": "P3", "qty": 1}],
                "P2": [{"part": "P4", "qty": 2}],
                "P3": [],
            },
            "stock": {"P2": 4, "P4": 2},
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        rows = {r["part"]: r for r in data["parts"]}
        self.assertEqual(rows["P1"], {"part": "P1", "required": 2, "in_stock": 0, "shortage": 2})
        self.assertEqual(rows["P2"]["required"], 6)
        self.assertEqual(rows["P2"]["shortage"], 2)
        self.assertEqual(rows["P3"]["required"], 2)
        self.assertEqual(rows["P4"]["required"], 12)
        self.assertEqual(rows["P4"]["shortage"], 10)
        self.assertEqual(data["total_shortage"], 16)

    def test_invalid_qty(self):
        payload = {"demand": [{"part": "P1", "qty": 0}], "bom": {}, "stock": {}}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_shared_subassembly_and_duplicate_entries(self):
        payload = {
            "demand": [{"part": "A", "qty": 1}, {"part": "B", "qty": 2}, {"part": "A", "qty": 1}],
            "bom": {
                "A": [{"part": "S", "qty": 1}, {"part": "S", "qty": 2}],
                "B": [{"part": "S", "qty": 1}],
                "S": [{"part": "L", "qty": 2}],
            },
            "stock": {},
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        rows = {r["part"]: r for r in data["parts"]}
        self.assertEqual(rows["A"]["required"], 2)
        self.assertEqual(rows["B"]["required"], 2)
        self.assertEqual(rows["S"]["required"], 2 * 3 + 2 * 1)
        self.assertEqual(rows["L"]["required"], 16)
        self.assertEqual(data["total_shortage"], 2 + 2 + 8 + 16)

    def test_cycle_detection(self):
        payload = {
            "demand": [{"part": "A", "qty": 1}],
            "bom": {"A": [{"part": "B", "qty": 1}], "B": [{"part": "A", "qty": 1}]},
            "stock": {},
        }
        r = run_cli(["-"], stdin_text=json.dumps(payload))
        self.assertEqual(r.returncode, 2)
        self.assertIn("cycle", r.stderr.lower())

    def test_empty_and_missing_defaults(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({})))
        self.assertEqual(data, {"parts": [], "total_shortage": 0})
        data2 = json_out(run_cli(["-"], stdin_text=json.dumps({"demand": [{"part": "X", "qty": 3}]})))
        self.assertEqual(data2, {"parts": [{"part": "X", "required": 3, "in_stock": 0, "shortage": 3}],
                                "total_shortage": 3})

    def test_invalid_bom_and_stock(self):
        cases = [
            {"demand": [], "bom": {"A": [{"part": "B", "qty": 0}]}, "stock": {}},
            {"demand": [], "bom": {}, "stock": {"A": -1}},
            {"demand": [], "bom": {"A": [{"part": "", "qty": 1}]}, "stock": {}},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- D cli-tool-08: attendance (academy) ---
add_task(
    "D", "cli-tool-08", "attendance",
    "Academy session attendance rate CLI (attendance)",
    r"""
Implement `tool.py`, a CLI that computes per-student attendance rates from session rosters.

Usage: `python3 tool.py INPUT [--min-rate X]`
- `INPUT` is a file path, or `-` to read JSON from stdin. `--min-rate X` is a decimal in [0, 1],
  default `0.9`.
- Input JSON: `{"sessions": [{"id": "S1", "roster": ["s1", "s2"], "present": ["s1"],
  "excused": ["s2"]}, ...]}`. Extra keys ignored; `sessions` may be empty.
- Validate: each session `id` non-empty unique; `roster`, `present`, `excused` are lists of non-empty
  student id strings with no duplicates within each list; `present` and `excused` must be disjoint and
  both must be subsets of `roster`.
- For each student appearing in any roster: `total` = number of sessions whose roster contains the
  student; `present`/`excused` counts; `unexcused = total - present - excused`; `attended = present +
  excused`; `rate = attended / total` reported rounded to 4 decimals using round-half-up; status is `OK`
  when the unrounded rate >= `--min-rate` (inclusive), else `WARN`.
- Output JSON: `{"students": [{"student", "total", "present", "excused", "unexcused", "rate",
  "status"}, ...] sorted by student, "warn_count": number_of_WARN_students}`.
- Invalid JSON/schema/values, duplicate session id, bad `--min-rate`, unreadable file, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_rate(value):
    try:
        d = Decimal(value)
    except (InvalidOperation, ValueError, TypeError):
        raise CliError("bad min-rate")
    if not d.is_finite() or d < 0 or d > 1:
        raise CliError("min-rate must be in [0, 1]")
    return d


def run(argv):
    path = None
    min_rate = Decimal("0.9")
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--min-rate":
            i += 1
            if i >= len(argv):
                raise CliError("--min-rate requires a value")
            min_rate = parse_rate(argv[i])
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--min-rate X]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    sessions = data.get("sessions")
    if not isinstance(sessions, list):
        raise CliError("sessions must be a list")

    seen_sessions = set()
    totals = {}
    presents = {}
    excused_counts = {}
    for s in sessions:
        if not isinstance(s, dict):
            raise CliError("bad session record")
        sid = s.get("id")
        if not isinstance(sid, str) or not sid:
            raise CliError("bad session id")
        if sid in seen_sessions:
            raise CliError(f"duplicate session id: {sid}")
        seen_sessions.add(sid)
        lists = {}
        for key in ("roster", "present", "excused"):
            val = s.get(key)
            if not isinstance(val, list) or any(not isinstance(x, str) or not x for x in val):
                raise CliError(f"{sid}: bad {key} list")
            if len(set(val)) != len(val):
                raise CliError(f"{sid}: duplicate student in {key}")
            lists[key] = set(val)
        roster = lists["roster"]
        present = lists["present"]
        excused = lists["excused"]
        if not present.issubset(roster) or not excused.issubset(roster):
            raise CliError(f"{sid}: present/excused must be subsets of roster")
        if present & excused:
            raise CliError(f"{sid}: present and excused must be disjoint")
        for student in roster:
            totals[student] = totals.get(student, 0) + 1
        for student in present:
            presents[student] = presents.get(student, 0) + 1
        for student in excused:
            excused_counts[student] = excused_counts.get(student, 0) + 1

    rows = []
    warn_count = 0
    for student in sorted(totals):
        total = totals[student]
        p = presents.get(student, 0)
        e = excused_counts.get(student, 0)
        attended = p + e
        raw_rate = Decimal(attended) / Decimal(total)
        rounded = raw_rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        if raw_rate >= min_rate:
            status = "OK"
        else:
            status = "WARN"
            warn_count += 1
        rows.append({
            "student": student,
            "total": total,
            "present": p,
            "excused": e,
            "unexcused": total - p - e,
            "rate": float(rounded),
            "status": status,
        })
    print(json.dumps({"students": rows, "warn_count": warn_count}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_rates_and_excused(self):
        payload = {"sessions": [
            {"id": "S1", "roster": ["s1", "s2"], "present": ["s1"], "excused": ["s2"]},
            {"id": "S2", "roster": ["s1"], "present": [], "excused": []},
        ]}
        data = json_out(run_cli(["-", "--min-rate", "0.5"], stdin_text=json.dumps(payload)))
        rows = {r["student"]: r for r in data["students"]}
        self.assertEqual(rows["s1"], {"student": "s1", "total": 2, "present": 1, "excused": 0,
                                      "unexcused": 1, "rate": 0.5, "status": "OK"})
        self.assertEqual(rows["s2"]["rate"], 1.0)
        self.assertEqual(data["warn_count"], 0)

    def test_invalid_subset(self):
        payload = {"sessions": [{"id": "S1", "roster": ["s1"], "present": ["s2"], "excused": []}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_boundary_rate_is_ok(self):
        payload = {"sessions": [
            {"id": "S1", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S2", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S3", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S4", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S5", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S6", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S7", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S8", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S9", "roster": ["a"], "present": ["a"], "excused": []},
            {"id": "S10", "roster": ["a"], "present": [], "excused": []},
        ]}
        data = json_out(run_cli(["-", "--min-rate", "0.9"], stdin_text=json.dumps(payload)))
        row = data["students"][0]
        self.assertEqual(row["rate"], 0.9)
        self.assertEqual(row["status"], "OK")
        self.assertEqual(data["warn_count"], 0)

    def test_missing_from_some_rosters_and_sort(self):
        payload = {"sessions": [
            {"id": "S1", "roster": ["z", "a"], "present": ["z", "a"], "excused": []},
            {"id": "S2", "roster": ["a"], "present": ["a"], "excused": []},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([r["student"] for r in data["students"]], ["a", "z"])
        a, z = data["students"]
        self.assertEqual((a["total"], a["rate"], a["status"]), (2, 1.0, "OK"))
        self.assertEqual((z["total"], z["rate"], z["status"]), (1, 1.0, "OK"))
        self.assertEqual(data["warn_count"], 0)

    def test_empty_sessions(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"sessions": []})))
        self.assertEqual(data, {"students": [], "warn_count": 0})

    def test_invalid_inputs(self):
        base = {"id": "S1", "roster": ["a", "b"], "present": ["a"], "excused": ["b"]}
        cases = [
            {"sessions": [dict(base), dict(base)]},
            {"sessions": [dict(base, present=["a", "a"])]},
            {"sessions": [dict(base, present=["a"], excused=["a"])]},
            {"sessions": [dict(base, roster=["a"], present=["a"], excused=["b"])]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["-", "--min-rate", "1.5"],
                                 stdin_text=json.dumps({"sessions": []})).returncode, 2)
        self.assertEqual(run_cli(["-", "--min-rate", "abc"],
                                 stdin_text=json.dumps({"sessions": []})).returncode, 2)
''',
)

# --- D log-summary: wirelog (treasury) ---
add_task(
    "D", "log-summary", "wirelog",
    "Treasury wire transaction log summary CLI (wirelog)",
    r"""
Implement `tool.py`, a CLI that summarizes treasury wire transaction logs.

Usage: `python3 tool.py INPUT [--large N]`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin. `--large N` is a non-negative integer
  threshold in minor units (default 10000).
- Line format: `<timestamp> id=<id> currency=<CCY> amount=<n> status=<status> from=<acct> to=<acct>`
  with optional extra `key=value` fields ignored. Blank lines and lines starting with `#` (after
  stripping) are ignored.
- Timestamp must be valid `YYYY-MM-DDTHH:MM:SSZ`. `id` non-empty and unique across all lines (duplicate is
  an error); `currency` matches exactly 3 uppercase letters `[A-Z]{3}`; `amount` is a non-negative integer
  (digits only); `status` is one of `SETTLED`, `PENDING`, `FAILED`; `from` and `to` are non-empty tokens.
  All fields are required; a token without `=` is an error.
- Output JSON: `{"total": N, "by_status": {status: line_count}, "settled_by_currency": {currency:
  summed_amount_of_SETTLED_lines_only}, "large_pending": [sorted ids of lines with status PENDING and
  amount >= threshold]}`. `settled_by_currency` only includes currencies with at least one SETTLED line.
- Invalid JSON/schema, malformed line, duplicate id, unreadable file, bad option, or wrong arguments:
  print an error to stderr and exit 2. (Input is line text, not JSON.)
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
CUR_RE = re.compile(r"^[A-Z]{3}$")
INT_RE = re.compile(r"^\d+$")
STATUSES = {"SETTLED", "PENDING", "FAILED"}


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def parse_ts(value):
    if not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def run(argv):
    path = None
    large = 10000
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--large":
            i += 1
            if i >= len(argv):
                raise CliError("--large requires a value")
            raw = argv[i]
            if not INT_RE.match(raw):
                raise CliError("large threshold must be a non-negative integer")
            large = int(raw)
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--large N]")

    text = read_text(path)
    seen_ids = set()
    total = 0
    by_status = {}
    settled_by_currency = {}
    large_pending = []
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = line.split()
        parse_ts(tokens[0])
        fields = {}
        for tok in tokens[1:]:
            if "=" not in tok:
                raise CliError(f"line {idx}: malformed token")
            k, v = tok.split("=", 1)
            if not k:
                raise CliError(f"line {idx}: malformed token")
            fields[k] = v
        for req in ("id", "currency", "amount", "status", "from", "to"):
            if not fields.get(req):
                raise CliError(f"line {idx}: missing {req}")
        wid = fields["id"]
        if wid in seen_ids:
            raise CliError(f"line {idx}: duplicate id {wid}")
        seen_ids.add(wid)
        if not CUR_RE.match(fields["currency"]):
            raise CliError(f"line {idx}: bad currency")
        if not INT_RE.match(fields["amount"]):
            raise CliError(f"line {idx}: bad amount")
        if fields["status"] not in STATUSES:
            raise CliError(f"line {idx}: bad status")
        amount = int(fields["amount"])
        status = fields["status"]
        total += 1
        by_status[status] = by_status.get(status, 0) + 1
        if status == "SETTLED":
            cur = fields["currency"]
            settled_by_currency[cur] = settled_by_currency.get(cur, 0) + amount
        if status == "PENDING" and amount >= large:
            large_pending.append(wid)

    out = {
        "total": total,
        "by_status": by_status,
        "settled_by_currency": settled_by_currency,
        "large_pending": sorted(large_pending),
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_summary_and_settled_totals(self):
        text = (
            "2026-01-02T03:04:05Z id=W2 currency=EUR amount=500 status=SETTLED from=a to=b\n"
            "2026-01-02T03:05:05Z id=W1 currency=USD amount=1500 status=PENDING from=a to=b\n"
            "2026-01-02T03:06:05Z id=W3 currency=USD amount=2000 status=SETTLED from=a to=c\n"
            "2026-01-02T03:07:05Z id=W4 currency=USD amount=300 status=FAILED from=a to=c\n"
        )
        data = json_out(run_cli(["-", "--large", "1000"], stdin_text=text))
        self.assertEqual(data["total"], 4)
        self.assertEqual(data["by_status"], {"SETTLED": 2, "PENDING": 1, "FAILED": 1})
        self.assertEqual(data["settled_by_currency"], {"EUR": 500, "USD": 2000})
        self.assertEqual(data["large_pending"], ["W1"])

    def test_large_threshold_boundary(self):
        text = (
            "2026-01-02T03:04:05Z id=B currency=USD amount=1000 status=PENDING from=a to=b\n"
            "2026-01-02T03:05:05Z id=A currency=USD amount=999 status=PENDING from=a to=b\n"
        )
        data = json_out(run_cli(["-", "--large", "1000"], stdin_text=text))
        self.assertEqual(data["large_pending"], ["B"])

    def test_duplicate_id(self):
        line = "2026-01-02T03:04:05Z id=W1 currency=USD amount=100 status=PENDING from=a to=b\n"
        self.assertEqual(run_cli(["-"], stdin_text=line + line).returncode, 2)
''',
    r'''
    def test_comments_and_empty(self):
        data = json_out(run_cli(["-"], stdin_text="# hi\n\n"))
        self.assertEqual(data, {"total": 0, "by_status": {}, "settled_by_currency": {}, "large_pending": []})
        text = ("# comment\n"
                "2026-01-02T03:04:05Z id=B currency=USD amount=20000 status=PENDING from=a to=b extra=x\n"
                "2026-01-02T03:04:06Z id=A currency=USD amount=15000 status=PENDING from=a to=b\n")
        data2 = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data2["large_pending"], ["A", "B"])

    def test_settled_currency_only(self):
        text = (
            "2026-01-02T03:04:05Z id=W1 currency=USD amount=100 status=SETTLED from=a to=b\n"
            "2026-01-02T03:04:06Z id=W2 currency=USD amount=50 status=SETTLED from=a to=b\n"
            "2026-01-02T03:04:07Z id=W3 currency=EUR amount=700 status=PENDING from=a to=b\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["settled_by_currency"], {"USD": 150})

    def test_invalid_lines_and_option(self):
        bad_lines = [
            "2026-01-02T03:04:05Z id=W1 currency=usd amount=100 status=PENDING from=a to=b",
            "2026-01-02T03:04:05Z id=W1 currency=USD amount=100 status=OPEN from=a to=b",
            "2026-01-02T03:04:05Z id=W1 currency=USD amount=-5 status=PENDING from=a to=b",
            "2026-01-02T03:04:05Z id=W1 currency=USD amount=5 status=PENDING from=a",
            "2026-01-02T03:04:05Z id=W1 currency=USD amount=5 status=PENDING from=a to=b badtoken",
        ]
        for line in bad_lines:
            self.assertEqual(run_cli(["-"], stdin_text=line + "\n").returncode, 2)
        self.assertEqual(run_cli(["-", "--large", "-1"], stdin_text="").returncode, 2)
        self.assertEqual(run_cli(["-", "--large", "x"], stdin_text="").returncode, 2)
''',
)


# ============================================================================
# BANK E TASKS
# ============================================================================

# --- E cli-tool-02: binstock (warehouse) ---
add_task(
    "E", "cli-tool-02", "binstock",
    "Warehouse bin putaway and pick event CLI (binstock)",
    r"""
Implement `tool.py`, a CLI that applies putaway and pick events to warehouse bins with capacity checks.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"bins": {"A1": {"capacity": 100, "initial": 20}, ...},
  "events": [{"bin": "A1", "type": "put", "qty": 30}, ...]}`. Extra keys ignored; `bins` and `events`
  may be empty (missing lists default to empty).
- Validate: bin names non-empty; `capacity` integer >= 0; `initial` integer with `0 <= initial <= capacity`;
  each event has `bin` naming an existing bin, `type` in `{"put", "pick"}`, and positive integer `qty`.
  Booleans/floats invalid for integers.
- Process events in input order from each bin's initial quantity:
  - `put`: if `current + qty > capacity`, reject it (no state change, increment `rejected_puts`); else add.
  - `pick`: if `qty > current`, reject it (no state change, increment `rejected_picks`); else subtract.
- Output JSON: `{"bins": [{"bin", "capacity", "final", "rejected_puts", "rejected_picks"}, ...] sorted
  by bin id}`.
- Invalid JSON/schema/values, unknown bin in event, unreadable file, or wrong arguments: print an error
  to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    bins = data.get("bins", {})
    events = data.get("events", [])
    if not isinstance(bins, dict) or not isinstance(events, list):
        raise CliError("bad bins/events schema")

    state = {}
    for name, spec in bins.items():
        if not isinstance(name, str) or not name or not isinstance(spec, dict):
            raise CliError("bad bin record")
        cap = spec.get("capacity")
        init = spec.get("initial")
        if type(cap) is not int or cap < 0:
            raise CliError(f"{name}: bad capacity")
        if type(init) is not int or init < 0 or init > cap:
            raise CliError(f"{name}: bad initial quantity")
        state[name] = {
            "capacity": cap, "current": init, "rejected_puts": 0, "rejected_picks": 0
        }

    for ev in events:
        if not isinstance(ev, dict):
            raise CliError("bad event")
        bname = ev.get("bin")
        etype = ev.get("type")
        qty = ev.get("qty")
        if not isinstance(bname, str) or bname not in state:
            raise CliError("unknown bin in event")
        if etype not in ("put", "pick"):
            raise CliError("bad event type")
        if type(qty) is not int or qty <= 0:
            raise CliError("bad event qty")
        rec = state[bname]
        if etype == "put":
            if rec["current"] + qty > rec["capacity"]:
                rec["rejected_puts"] += 1
            else:
                rec["current"] += qty
        else:
            if qty > rec["current"]:
                rec["rejected_picks"] += 1
            else:
                rec["current"] -= qty

    rows = []
    for name in sorted(state):
        rec = state[name]
        rows.append({
            "bin": name,
            "capacity": rec["capacity"],
            "final": rec["current"],
            "rejected_puts": rec["rejected_puts"],
            "rejected_picks": rec["rejected_picks"],
        })
    print(json.dumps({"bins": rows}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_put_and_pick(self):
        payload = {
            "bins": {"B1": {"capacity": 100, "initial": 20}, "A1": {"capacity": 50, "initial": 10}},
            "events": [
                {"bin": "B1", "type": "put", "qty": 30},
                {"bin": "B1", "type": "pick", "qty": 15},
                {"bin": "A1", "type": "pick", "qty": 5},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([b["bin"] for b in data["bins"]], ["A1", "B1"])
        a1, b1 = data["bins"]
        self.assertEqual(a1, {"bin": "A1", "capacity": 50, "final": 5,
                               "rejected_puts": 0, "rejected_picks": 0})
        self.assertEqual(b1["final"], 35)

    def test_overflow_rejected(self):
        payload = {
            "bins": {"A1": {"capacity": 100, "initial": 90}},
            "events": [{"bin": "A1", "type": "put", "qty": 20}],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["bins"][0]["final"], 90)
        self.assertEqual(data["bins"][0]["rejected_puts"], 1)
''',
    r'''
    def test_exact_capacity_and_underflow(self):
        payload = {
            "bins": {"A1": {"capacity": 100, "initial": 0}},
            "events": [
                {"bin": "A1", "type": "put", "qty": 100},
                {"bin": "A1", "type": "put", "qty": 1},
                {"bin": "A1", "type": "pick", "qty": 101},
                {"bin": "A1", "type": "pick", "qty": 40},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        row = data["bins"][0]
        self.assertEqual(row["final"], 60)
        self.assertEqual(row["rejected_puts"], 1)
        self.assertEqual(row["rejected_picks"], 1)

    def test_zero_capacity_and_empty(self):
        payload = {"bins": {"Z": {"capacity": 0, "initial": 0}}, "events": [
            {"bin": "Z", "type": "put", "qty": 1},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        row = data["bins"][0]
        self.assertEqual((row["final"], row["rejected_puts"]), (0, 1))
        self.assertEqual(json_out(run_cli(["-"], stdin_text=json.dumps({}))), {"bins": []})

    def test_invalid_bins_and_events(self):
        cases = [
            {"bins": {"A": {"capacity": 10, "initial": 11}}, "events": []},
            {"bins": {"A": {"capacity": -1, "initial": 0}}, "events": []},
            {"bins": {"A": {"capacity": 10, "initial": 0}}, "events": [{"bin": "B", "type": "put", "qty": 1}]},
            {"bins": {"A": {"capacity": 10, "initial": 0}}, "events": [{"bin": "A", "type": "move", "qty": 1}]},
            {"bins": {"A": {"capacity": 10, "initial": 0}}, "events": [{"bin": "A", "type": "put", "qty": 0}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- E cli-tool-03: turnaround (laboratory) ---
add_task(
    "E", "cli-tool-03", "turnaround",
    "Laboratory specimen turnaround time CLI (turnaround)",
    r"""
Implement `tool.py`, a CLI that computes specimen processing durations and flags SLA breaches.

Usage: `python3 tool.py INPUT [--sla-hours X]`
- `INPUT` is a file path, or `-` to read JSON from stdin. `--sla-hours X` is a finite non-negative decimal
  number of hours, default `24`.
- Input JSON: `{"samples": [{"id": "S1", "collected": "2026-01-01T08:00:00Z",
  "received": "2026-01-01T09:00:00Z", "resulted": "2026-01-01T12:00:00Z"}, ...]}`.
  Extra keys ignored; `samples` may be empty.
- Validate: `id` non-empty unique; all three timestamps are valid strict `YYYY-MM-DDTHH:MM:SSZ` UTC
  timestamps; chronological order `collected <= received <= resulted` (equal allowed).
- Per sample: `collect_to_receive_h = (received - collected)` in hours rounded to 2 decimals round-half-up;
  `receive_to_result_h = (resulted - received)` in hours rounded the same way; `total_h = (resulted -
  collected)` in hours rounded the same way. Status is `OVERDUE` when the unrounded total duration is
  strictly greater than the SLA hours, else `OK` (exact boundary is `OK`).
- Output JSON: `{"sla_hours": <number>, "samples": [{"id", "collect_to_receive_h",
  "receive_to_result_h", "total_h", "status"}, ...] sorted by id, "overdue": <count of OVERDUE>}`.
- Invalid JSON/schema/timestamp/chronology, duplicate id, bad option, unreadable file, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def parse_ts(value):
    if not isinstance(value, str) or not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def parse_sla(value):
    try:
        d = Decimal(value)
    except (InvalidOperation, ValueError, TypeError):
        raise CliError("bad sla-hours")
    if not d.is_finite() or d < 0:
        raise CliError("bad sla-hours")
    return d


def hours_between(a, b):
    seconds = Decimal(str((b - a).total_seconds()))
    return seconds / Decimal(3600)


def q2(value):
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def run(argv):
    path = None
    sla = Decimal("24")
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--sla-hours":
            i += 1
            if i >= len(argv):
                raise CliError("--sla-hours requires a value")
            sla = parse_sla(argv[i])
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--sla-hours X]")
    data = load_json(path)
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    samples = data.get("samples")
    if not isinstance(samples, list):
        raise CliError("samples must be a list")

    seen = set()
    rows = []
    overdue = 0
    for s in samples:
        if not isinstance(s, dict):
            raise CliError("bad sample")
        sid = s.get("id")
        if not isinstance(sid, str) or not sid:
            raise CliError("bad sample id")
        if sid in seen:
            raise CliError(f"duplicate sample id: {sid}")
        seen.add(sid)
        collected = parse_ts(s.get("collected"))
        received = parse_ts(s.get("received"))
        resulted = parse_ts(s.get("resulted"))
        if not (collected <= received <= resulted):
            raise CliError(f"{sid}: timestamps out of chronological order")
        total_raw = hours_between(collected, resulted)
        status = "OVERDUE" if total_raw > sla else "OK"
        if status == "OVERDUE":
            overdue += 1
        rows.append({
            "id": sid,
            "collect_to_receive_h": q2(hours_between(collected, received)),
            "receive_to_result_h": q2(hours_between(received, resulted)),
            "total_h": q2(total_raw),
            "status": status,
        })
    rows.sort(key=lambda r: r["id"])
    out = {"sla_hours": float(sla), "samples": rows, "overdue": overdue}
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_durations_and_status(self):
        payload = {"samples": [
            {"id": "S2", "collected": "2026-01-01T08:00:00Z",
             "received": "2026-01-01T08:20:00Z", "resulted": "2026-01-02T08:20:00Z"},
            {"id": "S1", "collected": "2026-01-01T08:00:00Z",
             "received": "2026-01-01T09:00:00Z", "resulted": "2026-01-01T12:00:00Z"},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([r["id"] for r in data["samples"]], ["S1", "S2"])
        s1, s2 = data["samples"]
        self.assertEqual(s1, {"id": "S1", "collect_to_receive_h": 1.0,
                              "receive_to_result_h": 3.0, "total_h": 4.0, "status": "OK"})
        self.assertEqual(s2["total_h"], 24.33)
        self.assertEqual(s2["status"], "OVERDUE")
        self.assertEqual(data["overdue"], 1)

    def test_bad_chronology(self):
        payload = {"samples": [
            {"id": "S1", "collected": "2026-01-01T09:00:00Z",
             "received": "2026-01-01T08:00:00Z", "resulted": "2026-01-01T10:00:00Z"},
        ]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_exact_sla_boundary(self):
        payload = {"samples": [
            {"id": "A", "collected": "2026-01-01T00:00:00Z",
             "received": "2026-01-01T00:00:00Z", "resulted": "2026-01-02T00:00:00Z"},
            {"id": "B", "collected": "2026-01-01T00:00:00Z",
             "received": "2026-01-01T00:00:00Z", "resulted": "2026-01-02T00:00:01Z"},
        ]}
        data = json_out(run_cli(["-", "--sla-hours", "24"], stdin_text=json.dumps(payload)))
        a, b = data["samples"]
        self.assertEqual(a["status"], "OK")
        self.assertEqual(b["status"], "OVERDUE")
        self.assertEqual(data["overdue"], 1)
        self.assertEqual(a["collect_to_receive_h"], 0.0)

    def test_fractional_rounding_and_sort(self):
        payload = {"samples": [
            {"id": "Z", "collected": "2026-01-01T00:00:00Z",
             "received": "2026-01-01T00:20:00Z", "resulted": "2026-01-01T00:50:00Z"},
            {"id": "A", "collected": "2026-01-01T00:00:00Z",
             "received": "2026-01-01T00:00:00Z", "resulted": "2026-01-01T00:00:00Z"},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([r["id"] for r in data["samples"]], ["A", "Z"])
        z = data["samples"][1]
        self.assertEqual(z["collect_to_receive_h"], 0.33)
        self.assertEqual(z["receive_to_result_h"], 0.5)
        self.assertEqual(z["total_h"], 0.83)

    def test_empty_and_invalid(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"samples": []})))
        self.assertEqual(data, {"sla_hours": 24.0, "samples": [], "overdue": 0})
        base = {"id": "S1", "collected": "2026-01-01T00:00:00Z",
                "received": "2026-01-01T00:00:00Z", "resulted": "2026-01-01T01:00:00Z"}
        cases = [
            {"samples": [base, dict(base)]},
            {"samples": [dict(base, resulted="2026-01-01T00:00:00")]},
            {"samples": [dict(base, collected="2026-02-30T00:00:00Z")]},
            {"samples": [dict(base, collected="2026-01-01T01:00:00Z")]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
        self.assertEqual(run_cli(["-", "--sla-hours", "-1"],
                                 stdin_text=json.dumps({"samples": []})).returncode, 2)
''',
)

# --- E cli-tool-04: isbnnorm (catalog) ---
add_task(
    "E", "cli-tool-04", "isbnnorm",
    "Catalog ISBN normalization CLI (isbnnorm)",
    r"""
Implement `tool.py`, a CLI that validates ISBN-10/ISBN-13 values and normalizes them to ISBN-13.

Usage: `python3 tool.py INPUT [--unique]`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin.
- Each input line: strip leading/trailing whitespace; ignore blank lines and lines whose first character
  is `#`. For remaining lines, remove all whitespace and hyphen characters (`-`) before validation.
- ISBN-10 (length 10): first 9 characters digits, last character digit or `X`/`x`. Checksum with weights
  10,9,...,2 for the first 9 digits and weight 1 for the last character:
  `sum((10 - i) * digit_i for i=0..8) + last_value` must be divisible by 11, where X/x has value 10.
  Convert to ISBN-13: prefix `978` to the first 9 digits, then append the ISBN-13 check digit computed
  with alternating weights 1,3,1,3,... over the first 12 digits: `check = (10 - sum % 10) % 10`.
- ISBN-13 (length 13): all digits; verify its check digit using the same alternating 1,3 formula over the
  first 12 digits. Normalized value is the 13 digits unchanged.
- Output valid normalized ISBN-13 values one per line, in input order. With `--unique`, suppress any
  normalized value already emitted earlier (dedupe after normalization, preserving first occurrence).
- For each invalid non-ignored line, write a diagnostic mentioning the 1-based line number to stderr,
  continue processing other lines, and exit with code 1 if any line was invalid (even though valid lines
  are still printed to stdout). If all lines are valid (or input has no lines), exit 0.
- Do not print anything to stdout for invalid lines. Unknown option or wrong arguments: stderr error and
  exit 2.
""",
    r'''#!/usr/bin/env python3
import re
import sys


class CliError(Exception):
    pass


CLEAN_RE = re.compile(r"[\s-]+")


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def isbn13_check(base12):
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(base12))
    return str((10 - total % 10) % 10)


def normalize(raw):
    clean = CLEAN_RE.sub("", raw)
    if len(clean) == 10:
        if not clean[:9].isdigit() or not (clean[9].isdigit() or clean[9] in "Xx"):
            return None
        last = 10 if clean[9] in "Xx" else int(clean[9])
        total = sum((10 - i) * int(clean[i]) for i in range(9)) + last
        if total % 11 != 0:
            return None
        base12 = "978" + clean[:9]
        return base12 + isbn13_check(base12)
    if len(clean) == 13:
        if not clean.isdigit():
            return None
        if isbn13_check(clean[:12]) != clean[12]:
            return None
        return clean
    return None


def run(argv):
    path = None
    unique = False
    for arg in argv:
        if arg == "--unique":
            unique = True
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
    if path is None:
        raise CliError("usage: tool.py INPUT [--unique]")
    text = read_text(path)
    seen = set()
    had_error = False
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        result = normalize(line)
        if result is None:
            print(f"line {idx}: invalid ISBN", file=sys.stderr)
            had_error = True
            continue
        if unique:
            if result in seen:
                continue
            seen.add(result)
        print(result)
    return 1 if had_error else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_isbn10_conversion(self):
        text = "0-306-40615-2\n080442957X\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["9780306406157", "9780804429573"])

    def test_isbn13_valid_and_noise(self):
        text = "# list\n\n978-0-13-110362-7\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["9780131103627"])

    def test_invalid_checksum(self):
        r = run_cli(["-"], stdin_text="0-306-40615-3\n")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")
        self.assertIn("1", r.stderr)
''',
    r'''
    def test_unique_after_normalization(self):
        text = "0-306-40615-2\n9780306406157\n0 306 40615 2\n9780804429573\n"
        r = run_cli(["-", "--unique"], stdin_text=text)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["9780306406157", "9780804429573"])

    def test_lowercase_x_and_spaces(self):
        r = run_cli(["-"], stdin_text=" 0 804 42957 x \n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["9780804429573"])

    def test_mixed_valid_and_invalid_exit_one(self):
        text = "9780131103627\n1234567890\n9780131103628\n0-306-40615-2\n"
        r = run_cli(["-"], stdin_text=text)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.splitlines(), ["9780131103627", "9780306406157"])
        self.assertIn("2", r.stderr)
        self.assertIn("3", r.stderr)

    def test_empty_and_bad_lengths(self):
        r = run_cli(["-"], stdin_text="# only\n\n")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        for bad in ["123", "12345678901234", "0-306-40615-A", "978013110362X", "---"]:
            r = run_cli(["-"], stdin_text=bad + "\n")
            self.assertEqual(r.returncode, 1)
        self.assertEqual(run_cli(["-", "--bad"], stdin_text="").returncode, 2)
''',
)

# --- E cli-tool-05: parcelassign (courier) ---
add_task(
    "E", "cli-tool-05", "parcelassign",
    "Courier parcel assignment CLI (parcelassign)",
    r"""
Implement `tool.py`, a CLI that greedily assigns parcels to couriers by priority, zone, and best-fit capacity.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"couriers": [{"id": "C1", "capacity_kg": 10, "zone": "N"}, ...],
  "parcels": [{"id": "P1", "kg": 4, "zone": "N", "priority": 1}, ...]}`. Extra keys ignored;
  both lists may be empty.
- Validate: courier ids non-empty unique; `capacity_kg` integer >= 0; zone non-empty string. Parcel ids
  non-empty unique; `kg` integer > 0; zone non-empty string; `priority` integer (booleans invalid for
  integers).
- Process parcels sorted by `(priority ascending, kg descending, id ascending)`. For each parcel, consider
  couriers in the same zone whose remaining capacity is >= parcel kg. If none, add parcel id to
  `unassigned`. Otherwise pick the courier with smallest `(remaining_capacity, courier_id)` (best fit,
  tie by courier id), subtract kg, and append parcel id to that courier.
- Output JSON: `{"assignments": {courier_id: [parcel ids sorted] for every courier}, "load_kg": {courier_id:
  total assigned kg for every courier}, "unassigned": [parcel ids sorted]}`.
- Invalid JSON/schema/values, duplicate ids, unreadable file, or wrong arguments: print an error to stderr
  and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    couriers = data.get("couriers")
    parcels = data.get("parcels")
    if not isinstance(couriers, list) or not isinstance(parcels, list):
        raise CliError("couriers and parcels must be lists")

    courier_map = {}
    for c in couriers:
        if not isinstance(c, dict):
            raise CliError("bad courier")
        cid = c.get("id")
        cap = c.get("capacity_kg")
        zone = c.get("zone")
        if not isinstance(cid, str) or not cid:
            raise CliError("bad courier id")
        if cid in courier_map:
            raise CliError(f"duplicate courier id: {cid}")
        if type(cap) is not int or cap < 0:
            raise CliError(f"{cid}: bad capacity_kg")
        if not isinstance(zone, str) or not zone:
            raise CliError(f"{cid}: bad zone")
        courier_map[cid] = {"capacity": cap, "zone": zone}

    parsed_parcels = []
    seen_parcels = set()
    for p in parcels:
        if not isinstance(p, dict):
            raise CliError("bad parcel")
        pid = p.get("id")
        kg = p.get("kg")
        zone = p.get("zone")
        priority = p.get("priority")
        if not isinstance(pid, str) or not pid:
            raise CliError("bad parcel id")
        if pid in seen_parcels:
            raise CliError(f"duplicate parcel id: {pid}")
        seen_parcels.add(pid)
        if type(kg) is not int or kg <= 0:
            raise CliError(f"{pid}: bad kg")
        if not isinstance(zone, str) or not zone:
            raise CliError(f"{pid}: bad zone")
        if type(priority) is not int:
            raise CliError(f"{pid}: bad priority")
        parsed_parcels.append({"id": pid, "kg": kg, "zone": zone, "priority": priority})

    parsed_parcels.sort(key=lambda p: (p["priority"], -p["kg"], p["id"]))
    remaining = {cid: rec["capacity"] for cid, rec in courier_map.items()}
    assignments = {cid: [] for cid in courier_map}
    unassigned = []
    for parcel in parsed_parcels:
        candidates = [
            cid for cid, rec in courier_map.items()
            if rec["zone"] == parcel["zone"] and remaining[cid] >= parcel["kg"]
        ]
        if not candidates:
            unassigned.append(parcel["id"])
            continue
        chosen = min(candidates, key=lambda cid: (remaining[cid], cid))
        remaining[chosen] -= parcel["kg"]
        assignments[chosen].append(parcel["id"])

    out_assign = {cid: sorted(ids) for cid, ids in assignments.items()}
    out_load = {cid: courier_map[cid]["capacity"] - remaining[cid] for cid in courier_map}
    out = {"assignments": out_assign, "load_kg": out_load, "unassigned": sorted(unassigned)}
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_basic_assignment(self):
        payload = {
            "couriers": [{"id": "C1", "capacity_kg": 10, "zone": "N"}],
            "parcels": [
                {"id": "P1", "kg": 4, "zone": "N", "priority": 1},
                {"id": "P2", "kg": 6, "zone": "N", "priority": 1},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["assignments"], {"C1": ["P1", "P2"]})
        self.assertEqual(data["load_kg"], {"C1": 10})
        self.assertEqual(data["unassigned"], [])

    def test_zone_isolation(self):
        payload = {
            "couriers": [{"id": "C1", "capacity_kg": 10, "zone": "N"}],
            "parcels": [{"id": "P1", "kg": 4, "zone": "S", "priority": 1}],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["assignments"], {"C1": []})
        self.assertEqual(data["unassigned"], ["P1"])

    def test_duplicate_courier(self):
        payload = {
            "couriers": [
                {"id": "C1", "capacity_kg": 10, "zone": "N"},
                {"id": "C1", "capacity_kg": 5, "zone": "N"},
            ],
            "parcels": [],
        }
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_priority_changes_outcome(self):
        payload = {
            "couriers": [{"id": "C1", "capacity_kg": 10, "zone": "N"}],
            "parcels": [
                {"id": "A", "kg": 9, "zone": "N", "priority": 2},
                {"id": "Z", "kg": 6, "zone": "N", "priority": 1},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["assignments"], {"C1": ["Z"]})
        self.assertEqual(data["unassigned"], ["A"])

    def test_best_fit_and_kg_tie_order(self):
        payload = {
            "couriers": [
                {"id": "C1", "capacity_kg": 10, "zone": "N"},
                {"id": "C2", "capacity_kg": 10, "zone": "N"},
            ],
            "parcels": [
                {"id": "P1", "kg": 6, "zone": "N", "priority": 1},
                {"id": "P2", "kg": 4, "zone": "N", "priority": 1},
                {"id": "P3", "kg": 5, "zone": "N", "priority": 1},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["assignments"]["C1"], ["P1", "P2"])
        self.assertEqual(data["assignments"]["C2"], ["P3"])
        self.assertEqual(data["load_kg"], {"C1": 10, "C2": 5})
        self.assertEqual(data["unassigned"], [])

    def test_capacity_exact_and_over(self):
        payload = {
            "couriers": [{"id": "C1", "capacity_kg": 0, "zone": "N"}],
            "parcels": [{"id": "P1", "kg": 1, "zone": "N", "priority": 1}],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["unassigned"], ["P1"])
        self.assertEqual(data["load_kg"], {"C1": 0})

    def test_empty_and_invalid(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"couriers": [], "parcels": []})))
        self.assertEqual(data, {"assignments": {}, "load_kg": {}, "unassigned": []})
        cases = [
            {"couriers": [{"id": "C1", "capacity_kg": -1, "zone": "N"}], "parcels": []},
            {"couriers": [{"id": "C1", "capacity_kg": 5, "zone": "N"}],
             "parcels": [{"id": "P1", "kg": 0, "zone": "N", "priority": 1}]},
            {"couriers": [{"id": "C1", "capacity_kg": 5, "zone": "N"}],
             "parcels": [{"id": "P1", "kg": 2, "zone": "N", "priority": True}]},
            {"couriers": [], "parcels": [
                {"id": "P1", "kg": 2, "zone": "N", "priority": 1},
                {"id": "P1", "kg": 3, "zone": "N", "priority": 1},
            ]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- E cli-tool-06: batterydispatch (microgrid) ---
add_task(
    "E", "cli-tool-06", "batterydispatch",
    "Microgrid battery dispatch simulator CLI (batterydispatch)",
    r"""
Implement `tool.py`, a CLI that simulates greedy battery charge/discharge across hourly microgrid steps.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"min_soc": 1, "max_soc": 10, "initial_soc": 5, "charge_efficiency": 0.9,
  "discharge_efficiency": 0.9, "steps": [{"hour": 0, "load": 4, "solar": 2}, ...]}`. Extra keys ignored;
  `steps` may be empty.
- Validate: numeric fields are finite ints/floats (not bool); `min_soc >= 0`; `max_soc > min_soc`;
  `min_soc <= initial_soc <= max_soc`; both efficiencies in `(0, 1]`; each step has integer `hour` in
  0..23 unique, and non-negative numeric `load` and `solar`.
- Process steps sorted by hour. For each step `net = solar - load` (kWh):
  - If `net > 0`: `stored = min(net * charge_efficiency, max_soc - soc)`; energy drawn from net is
    `stored / charge_efficiency`; `grid_export = net - stored / charge_efficiency`; `grid_import = 0`;
    `battery_delta = stored`; `soc += stored`.
  - If `net < 0` with `deficit = -net`: `draw = min(soc - min_soc, deficit / discharge_efficiency)`;
    `served = draw * discharge_efficiency`; `grid_import = deficit - served`; `grid_export = 0`;
    `battery_delta = -draw`; `soc -= draw`.
  - If `net == 0`: all flows and delta are 0 and `soc` unchanged.
- Report all numbers rounded to 3 decimals round-half-up. Output JSON: `{"steps": [{"hour", "net",
  "battery_delta", "grid_import", "grid_export", "soc"}, ...] sorted by hour, "total_grid_import_kwh",
  "total_grid_export_kwh", "final_soc"}`. Empty steps yields empty list, zero totals, `final_soc =
  initial_soc` (rounded).
- Invalid JSON/schema/values, duplicate hour, unreadable file, or wrong arguments: print an error to
  stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def is_num(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def q3(value):
    d = Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    if d == 0:
        d = Decimal("0.000")
    return float(d)


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    min_soc = data.get("min_soc")
    max_soc = data.get("max_soc")
    initial = data.get("initial_soc")
    ce = data.get("charge_efficiency")
    de = data.get("discharge_efficiency")
    steps = data.get("steps")
    if not all(is_num(x) for x in (min_soc, max_soc, initial, ce, de)):
        raise CliError("bad numeric parameter")
    if min_soc < 0 or max_soc <= min_soc:
        raise CliError("bad soc bounds")
    if initial < min_soc or initial > max_soc:
        raise CliError("initial_soc out of range")
    if not (0 < ce <= 1) or not (0 < de <= 1):
        raise CliError("efficiencies must be in (0, 1]")
    if not isinstance(steps, list):
        raise CliError("steps must be a list")

    parsed_steps = []
    seen_hours = set()
    for st in steps:
        if not isinstance(st, dict):
            raise CliError("bad step")
        hour = st.get("hour")
        load = st.get("load")
        solar = st.get("solar")
        if type(hour) is not int or hour < 0 or hour > 23:
            raise CliError("bad hour")
        if hour in seen_hours:
            raise CliError(f"duplicate hour: {hour}")
        seen_hours.add(hour)
        if not is_num(load) or load < 0 or not is_num(solar) or solar < 0:
            raise CliError("bad load or solar")
        parsed_steps.append((hour, float(load), float(solar)))

    min_s = float(min_soc)
    max_s = float(max_soc)
    soc = float(initial)
    ce_f = float(ce)
    de_f = float(de)
    total_import = 0.0
    total_export = 0.0
    out_steps = []
    for hour, load, solar in sorted(parsed_steps):
        net = solar - load
        if net > 0:
            stored = min(net * ce_f, max_s - soc)
            grid_export = net - stored / ce_f
            grid_import = 0.0
            delta = stored
            soc += stored
        elif net < 0:
            deficit = -net
            draw = min(soc - min_s, deficit / de_f)
            served = draw * de_f
            grid_import = deficit - served
            grid_export = 0.0
            delta = -draw
            soc -= draw
        else:
            grid_import = 0.0
            grid_export = 0.0
            delta = 0.0
        total_import += grid_import
        total_export += grid_export
        out_steps.append({
            "hour": hour,
            "net": q3(net),
            "battery_delta": q3(delta),
            "grid_import": q3(grid_import),
            "grid_export": q3(grid_export),
            "soc": q3(soc),
        })

    out = {
        "steps": out_steps,
        "total_grid_import_kwh": q3(total_import),
        "total_grid_export_kwh": q3(total_export),
        "final_soc": q3(soc),
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_charge_and_discharge_with_clipping(self):
        payload = {
            "min_soc": 1, "max_soc": 10, "initial_soc": 5,
            "charge_efficiency": 0.8, "discharge_efficiency": 0.8,
            "steps": [
                {"hour": 0, "load": 4, "solar": 2},
                {"hour": 1, "load": 1, "solar": 6},
                {"hour": 2, "load": 0, "solar": 8},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        s0, s1, s2 = data["steps"]
        self.assertAlmostEqual(s0["net"], -2.0)
        self.assertAlmostEqual(s0["battery_delta"], -2.5)
        self.assertAlmostEqual(s0["grid_import"], 0.0)
        self.assertAlmostEqual(s0["soc"], 2.5)
        self.assertAlmostEqual(s1["battery_delta"], 4.0)
        self.assertAlmostEqual(s1["grid_export"], 0.0)
        self.assertAlmostEqual(s1["soc"], 6.5)
        self.assertAlmostEqual(s2["battery_delta"], 3.5)
        self.assertAlmostEqual(s2["grid_export"], 3.625)
        self.assertAlmostEqual(s2["soc"], 10.0)
        self.assertAlmostEqual(data["total_grid_export_kwh"], 3.625)
        self.assertAlmostEqual(data["total_grid_import_kwh"], 0.0)
        self.assertAlmostEqual(data["final_soc"], 10.0)

    def test_invalid_initial_soc(self):
        payload = {
            "min_soc": 1, "max_soc": 10, "initial_soc": 11,
            "charge_efficiency": 0.9, "discharge_efficiency": 0.9, "steps": [],
        }
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_discharge_limited_by_min_soc(self):
        payload = {
            "min_soc": 0, "max_soc": 5, "initial_soc": 1,
            "charge_efficiency": 1, "discharge_efficiency": 1,
            "steps": [{"hour": 10, "load": 3, "solar": 0}],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        s = data["steps"][0]
        self.assertAlmostEqual(s["battery_delta"], -1.0)
        self.assertAlmostEqual(s["grid_import"], 2.0)
        self.assertAlmostEqual(s["soc"], 0.0)
        self.assertAlmostEqual(data["total_grid_import_kwh"], 2.0)

    def test_efficiency_losses_and_export(self):
        payload = {
            "min_soc": 0, "max_soc": 2, "initial_soc": 2,
            "charge_efficiency": 0.5, "discharge_efficiency": 0.5,
            "steps": [
                {"hour": 1, "load": 2, "solar": 0},
                {"hour": 2, "load": 0, "solar": 6},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        s1, s2 = data["steps"]
        self.assertAlmostEqual(s1["battery_delta"], -2.0)
        self.assertAlmostEqual(s1["grid_import"], 1.0)
        self.assertAlmostEqual(s1["soc"], 0.0)
        self.assertAlmostEqual(s2["battery_delta"], 2.0)
        self.assertAlmostEqual(s2["grid_export"], 2.0)
        self.assertAlmostEqual(s2["soc"], 2.0)

    def test_zero_net_and_hour_sort(self):
        payload = {
            "min_soc": 0, "max_soc": 10, "initial_soc": 3,
            "charge_efficiency": 1, "discharge_efficiency": 1,
            "steps": [
                {"hour": 5, "load": 2, "solar": 2},
                {"hour": 1, "load": 1, "solar": 2},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual([s["hour"] for s in data["steps"]], [1, 5])
        self.assertAlmostEqual(data["steps"][1]["net"], 0.0)
        self.assertAlmostEqual(data["steps"][1]["soc"], 4.0)
        self.assertAlmostEqual(data["steps"][1]["battery_delta"], 0.0)

    def test_empty_steps(self):
        payload = {
            "min_soc": 1, "max_soc": 10, "initial_soc": 5,
            "charge_efficiency": 0.9, "discharge_efficiency": 0.9, "steps": [],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data, {"steps": [], "total_grid_import_kwh": 0.0,
                                "total_grid_export_kwh": 0.0, "final_soc": 5.0})

    def test_invalid_parameters(self):
        base = {"min_soc": 0, "max_soc": 5, "initial_soc": 1,
                "charge_efficiency": 0.9, "discharge_efficiency": 0.9,
                "steps": [{"hour": 0, "load": 1, "solar": 1}]}
        cases = [
            dict(base, min_soc=5, max_soc=5),
            dict(base, initial_soc=-1),
            dict(base, charge_efficiency=0),
            dict(base, discharge_efficiency=1.1),
            dict(base, steps=[{"hour": 24, "load": 1, "solar": 1}]),
            dict(base, steps=[{"hour": 0, "load": -1, "solar": 1}]),
            dict(base, steps=[{"hour": 0, "load": 1, "solar": 1}, {"hour": 0, "load": 2, "solar": 2}]),
            dict(base, steps=[{"hour": 0, "load": True, "solar": 1}]),
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- E cli-tool-07: worksched (production) ---
add_task(
    "E", "cli-tool-07", "worksched",
    "Production work-order dependency scheduler CLI (worksched)",
    r"""
Implement `tool.py`, a CLI that schedules production work orders from dependency durations.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"orders": [{"id": "W1", "minutes": 30, "deps": ["W2"]}, ...]}`. Extra keys ignored;
  `orders` may be empty.
- Validate: each `id` non-empty unique string; `minutes` positive integer; `deps` list of non-empty
  strings with no duplicates. Every dependency id must exist in `orders`.
- Schedule with unlimited parallelism subject only to dependencies: an order starts at 0 if it has no
  dependencies, otherwise at the maximum end time of its dependencies; `end = start + minutes`. A cycle in
  dependencies is an error (stderr message mentions `cycle`, exit 2).
- Output JSON: `{"orders": [{"id", "start", "end"}, ...] sorted by (start, id), "makespan": maximum end
  time across orders or 0 if there are no orders}`.
- Invalid JSON/schema/values, unknown dependency, duplicate order id, cycle, unreadable file, or wrong
  arguments: print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    orders = data.get("orders")
    if not isinstance(orders, list):
        raise CliError("orders must be a list")

    order_map = {}
    for o in orders:
        if not isinstance(o, dict):
            raise CliError("bad order record")
        oid = o.get("id")
        minutes = o.get("minutes")
        deps = o.get("deps")
        if not isinstance(oid, str) or not oid:
            raise CliError("bad order id")
        if oid in order_map:
            raise CliError(f"duplicate order id: {oid}")
        if type(minutes) is not int or minutes <= 0:
            raise CliError(f"{oid}: bad minutes")
        if not isinstance(deps, list) or any(not isinstance(d, str) or not d for d in deps):
            raise CliError(f"{oid}: bad deps")
        if len(set(deps)) != len(deps):
            raise CliError(f"{oid}: duplicate dependency")
        order_map[oid] = {"minutes": minutes, "deps": list(deps)}
    for oid, rec in order_map.items():
        for dep in rec["deps"]:
            if dep not in order_map:
                raise CliError(f"{oid}: unknown dependency {dep}")

    state = {}
    start_map = {}
    end_map = {}

    def visit(oid):
        st = state.get(oid, 0)
        if st == 1:
            raise CliError(f"cycle detected involving {oid}")
        if st == 2:
            return end_map[oid]
        state[oid] = 1
        start = 0
        for dep in order_map[oid]["deps"]:
            dep_end = visit(dep)
            if dep_end > start:
                start = dep_end
        end = start + order_map[oid]["minutes"]
        start_map[oid] = start
        end_map[oid] = end
        state[oid] = 2
        return end

    for oid in sorted(order_map):
        visit(oid)

    rows = [{"id": oid, "start": start_map[oid], "end": end_map[oid]} for oid in order_map]
    rows.sort(key=lambda r: (r["start"], r["id"]))
    makespan = max(end_map.values()) if end_map else 0
    print(json.dumps({"orders": rows, "makespan": makespan}, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_chain(self):
        payload = {"orders": [
            {"id": "W1", "minutes": 30, "deps": ["W2"]},
            {"id": "W2", "minutes": 20, "deps": []},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["orders"], [
            {"id": "W2", "start": 0, "end": 20},
            {"id": "W1", "start": 20, "end": 50},
        ])
        self.assertEqual(data["makespan"], 50)

    def test_parallel(self):
        payload = {"orders": [
            {"id": "B", "minutes": 5, "deps": []},
            {"id": "A", "minutes": 10, "deps": []},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["orders"], [
            {"id": "A", "start": 0, "end": 10},
            {"id": "B", "start": 0, "end": 5},
        ])
        self.assertEqual(data["makespan"], 10)

    def test_unknown_dep(self):
        payload = {"orders": [{"id": "W1", "minutes": 5, "deps": ["NOPE"]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_diamond_dependency(self):
        payload = {"orders": [
            {"id": "D", "minutes": 5, "deps": ["B", "C"]},
            {"id": "B", "minutes": 8, "deps": ["A"]},
            {"id": "C", "minutes": 3, "deps": ["A"]},
            {"id": "A", "minutes": 10, "deps": []},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        rows = {r["id"]: r for r in data["orders"]}
        self.assertEqual(rows["A"], {"id": "A", "start": 0, "end": 10})
        self.assertEqual(rows["C"], {"id": "C", "start": 10, "end": 13})
        self.assertEqual(rows["B"], {"id": "B", "start": 10, "end": 18})
        self.assertEqual(rows["D"], {"id": "D", "start": 18, "end": 23})
        self.assertEqual(data["makespan"], 23)

    def test_cycle_and_self_dep(self):
        cyc = {"orders": [
            {"id": "A", "minutes": 1, "deps": ["B"]},
            {"id": "B", "minutes": 1, "deps": ["A"]},
        ]}
        r = run_cli(["-"], stdin_text=json.dumps(cyc))
        self.assertEqual(r.returncode, 2)
        self.assertIn("cycle", r.stderr.lower())
        self_dep = {"orders": [{"id": "A", "minutes": 1, "deps": ["A"]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(self_dep)).returncode, 2)

    def test_empty_and_invalid(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"orders": []})))
        self.assertEqual(data, {"orders": [], "makespan": 0})
        cases = [
            {"orders": [{"id": "A", "minutes": 0, "deps": []}]},
            {"orders": [{"id": "A", "minutes": 1, "deps": []}, {"id": "A", "minutes": 2, "deps": []}]},
            {"orders": [{"id": "A", "minutes": 1, "deps": ["A", "A"]}]},
            {"orders": [{"id": "", "minutes": 1, "deps": []}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- E cli-tool-08: prereqplan (university) ---
add_task(
    "E", "cli-tool-08", "prereqplan",
    "University prerequisite semester planner CLI (prereqplan)",
    r"""
Implement `tool.py`, a CLI that assigns remaining courses to minimal semesters based on prerequisites.

Usage: `python3 tool.py INPUT`
- `INPUT` is a file path, or `-` to read JSON from stdin.
- Input JSON: `{"completed": ["C1"], "courses": [{"code": "C1", "prereqs": []},
  {"code": "C2", "prereqs": ["C1"]}, ...]}`. Extra keys ignored. `completed` may reference codes not in
  `courses`; `courses` may be empty.
- Validate: `completed` list of non-empty unique strings; `courses` list with non-empty unique `code`;
  each `prereqs` list has unique non-empty strings and every prerequisite code must exist in `courses`.
- Completed courses are not scheduled. For every remaining course, its semester is 1 if all prerequisites
  are completed (or it has none), otherwise `1 + max(semester of each non-completed prerequisite)`. A
  dependency cycle among remaining courses is an error (stderr mentions `cycle`, exit 2).
- Output JSON: `{"completed": [completed codes sorted], "semesters": [{"semester": N, "courses":
  [codes sorted]}, ...]}` with semesters 1..max level; if no courses remain, `semesters` is `[]`.
- Invalid JSON/schema/unknown prerequisite, duplicate code, cycle, unreadable file, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import sys


class CliError(Exception):
    pass


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def load_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as e:
        raise CliError(f"invalid json: {e}")


def run(argv):
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        raise CliError("usage: tool.py INPUT")
    data = load_json(argv[0])
    if not isinstance(data, dict):
        raise CliError("input must be a JSON object")
    completed = data.get("completed")
    courses = data.get("courses")
    if not isinstance(completed, list) or not isinstance(courses, list):
        raise CliError("completed and courses must be lists")
    if any(not isinstance(c, str) or not c for c in completed):
        raise CliError("bad completed course")
    if len(set(completed)) != len(completed):
        raise CliError("duplicate completed course")
    completed_set = set(completed)

    prereq_map = {}
    for c in courses:
        if not isinstance(c, dict):
            raise CliError("bad course record")
        code = c.get("code")
        prereqs = c.get("prereqs")
        if not isinstance(code, str) or not code:
            raise CliError("bad course code")
        if code in prereq_map:
            raise CliError(f"duplicate course: {code}")
        if not isinstance(prereqs, list) or any(not isinstance(p, str) or not p for p in prereqs):
            raise CliError(f"{code}: bad prereqs")
        if len(set(prereqs)) != len(prereqs):
            raise CliError(f"{code}: duplicate prereq")
        prereq_map[code] = list(prereqs)
    for code, prereqs in prereq_map.items():
        for p in prereqs:
            if p not in prereq_map:
                raise CliError(f"{code}: unknown prerequisite {p}")

    level = {}
    state = {}

    def get_level(code):
        if code in completed_set:
            return 0
        st = state.get(code, 0)
        if st == 1:
            raise CliError(f"cycle detected involving {code}")
        if st == 2:
            return level[code]
        state[code] = 1
        best = 0
        for p in prereq_map[code]:
            if p in completed_set:
                continue
            lvl = get_level(p)
            if lvl > best:
                best = lvl
        level[code] = best + 1
        state[code] = 2
        return level[code]

    for code in sorted(prereq_map):
        if code not in completed_set:
            get_level(code)

    max_level = max(level.values()) if level else 0
    semesters = []
    for sem in range(1, max_level + 1):
        codes = sorted(code for code, lvl in level.items() if lvl == sem)
        if codes:
            semesters.append({"semester": sem, "courses": codes})
    out = {"completed": sorted(completed_set), "semesters": semesters}
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_two_levels_with_completed(self):
        payload = {
            "completed": ["C0"],
            "courses": [
                {"code": "C0", "prereqs": []},
                {"code": "C1", "prereqs": ["C0"]},
                {"code": "C2", "prereqs": ["C1"]},
                {"code": "C3", "prereqs": ["C0"]},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["completed"], ["C0"])
        self.assertEqual(data["semesters"], [
            {"semester": 1, "courses": ["C1", "C3"]},
            {"semester": 2, "courses": ["C2"]},
        ])

    def test_completed_only(self):
        payload = {"completed": ["C1", "C2"], "courses": [{"code": "C1", "prereqs": []}]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data, {"completed": ["C1", "C2"], "semesters": []})

    def test_unknown_prereq(self):
        payload = {"completed": [], "courses": [{"code": "C1", "prereqs": ["NOPE"]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
    r'''
    def test_deep_chain_and_parallel(self):
        payload = {
            "completed": [],
            "courses": [
                {"code": "C3", "prereqs": ["C2"]},
                {"code": "C2", "prereqs": ["C1"]},
                {"code": "C1", "prereqs": []},
                {"code": "X", "prereqs": ["C1"]},
                {"code": "Y", "prereqs": []},
            ],
        }
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data["semesters"], [
            {"semester": 1, "courses": ["C1", "Y"]},
            {"semester": 2, "courses": ["C2", "X"]},
            {"semester": 3, "courses": ["C3"]},
        ])

    def test_cycles(self):
        cyc = {"completed": [], "courses": [
            {"code": "A", "prereqs": ["B"]},
            {"code": "B", "prereqs": ["A"]},
        ]}
        r = run_cli(["-"], stdin_text=json.dumps(cyc))
        self.assertEqual(r.returncode, 2)
        self.assertIn("cycle", r.stderr.lower())
        self_cycle = {"completed": [], "courses": [{"code": "A", "prereqs": ["A"]}]}
        self.assertEqual(run_cli(["-"], stdin_text=json.dumps(self_cycle)).returncode, 2)

    def test_completed_breaks_cycle_path(self):
        payload = {"completed": ["A"], "courses": [
            {"code": "A", "prereqs": ["B"]},
            {"code": "B", "prereqs": ["A"]},
        ]}
        data = json_out(run_cli(["-"], stdin_text=json.dumps(payload)))
        self.assertEqual(data, {"completed": ["A"], "semesters": [{"semester": 1, "courses": ["B"]}]})

    def test_empty_and_invalid(self):
        data = json_out(run_cli(["-"], stdin_text=json.dumps({"completed": [], "courses": []})))
        self.assertEqual(data, {"completed": [], "semesters": []})
        cases = [
            {"completed": [], "courses": [
                {"code": "A", "prereqs": []}, {"code": "A", "prereqs": []}]},
            {"completed": [], "courses": [{"code": "A", "prereqs": ["A", "A"]}]},
            {"completed": ["A", "A"], "courses": []},
            {"completed": [], "courses": [{"code": "", "prereqs": []}]},
        ]
        for payload in cases:
            self.assertEqual(run_cli(["-"], stdin_text=json.dumps(payload)).returncode, 2)
''',
)

# --- E log-summary: creditlog (credit) ---
add_task(
    "E", "log-summary", "creditlog",
    "Credit decision log summary CLI (creditlog)",
    r"""
Implement `tool.py`, a CLI that summarizes credit decision log lines.

Usage: `python3 tool.py INPUT [--band BAND]`
- `INPUT` is a file path, or `-` to read UTF-8 text from stdin. `--band` filters records to exactly that
  band and must be one of `subprime`, `nearprime`, `prime` if provided.
- Line format: `<timestamp> app=<id> band=<band> score=<n> decision=<decision> latency_ms=<n>` plus
  optional extra `key=value` fields ignored. Blank lines and lines starting with `#` after stripping are
  ignored.
- Validate: timestamp valid `YYYY-MM-DDTHH:MM:SSZ`; `app` non-empty token; `band` in `{subprime,
  nearprime, prime}`; `score` integer in 300..850 inclusive; `decision` in `{APPROVE, DECLINE, REFER}`;
  `latency_ms` non-negative integer (digits only). All fields required; malformed tokens are errors.
- Summarize filtered records. Output JSON:
  - `total`: number of filtered records.
  - `by_decision`: counts per decision (only occurring keys).
  - `by_band`: counts per band (only occurring keys).
  - `band_stats`: for each occurring band: `{"total", "approved", "approval_rate_pct"}` where
    `approval_rate_pct = approved * 100 / total` rounded to 1 decimal round-half-up.
  - `latency_p50` and `latency_p95`: nearest-rank percentiles on sorted latencies: index `ceil(p/100 * n)
    - 1` (0-based) for n > 0; both 0 when n == 0.
  - `refer_apps`: sorted unique `app` ids among records with decision `REFER`.
  - When there are no filtered records all count maps/stats are empty, percentiles are 0, refer_apps `[]`.
- Invalid line/schema/values, unknown `--band` value, unreadable file, bad options, or wrong arguments:
  print an error to stderr and exit 2.
""",
    r'''#!/usr/bin/env python3
import json
import math
import re
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


class CliError(Exception):
    pass


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
INT_RE = re.compile(r"^\d+$")
BANDS = ("subprime", "nearprime", "prime")
DECISIONS = {"APPROVE", "DECLINE", "REFER"}


def read_text(path):
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise CliError(f"cannot read {path}: {e}")


def parse_ts(value):
    if not TS_RE.match(value):
        raise CliError(f"bad timestamp: {value!r}")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CliError(f"bad timestamp: {value!r}")


def percentile(sorted_vals, p):
    if not sorted_vals:
        return 0
    idx = math.ceil(p / 100.0 * len(sorted_vals)) - 1
    if idx < 0:
        idx = 0
    if idx >= len(sorted_vals):
        idx = len(sorted_vals) - 1
    return sorted_vals[idx]


def run(argv):
    path = None
    band_filter = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--band":
            i += 1
            if i >= len(argv):
                raise CliError("--band requires a value")
            band_filter = argv[i]
            if band_filter not in BANDS:
                raise CliError("bad band filter")
        elif arg.startswith("-") and arg != "-":
            raise CliError(f"unknown option: {arg}")
        elif path is None:
            path = arg
        else:
            raise CliError("too many arguments")
        i += 1
    if path is None:
        raise CliError("usage: tool.py INPUT [--band BAND]")

    text = read_text(path)
    records = []
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = line.split()
        parse_ts(tokens[0])
        fields = {}
        for tok in tokens[1:]:
            if "=" not in tok:
                raise CliError(f"line {idx}: malformed token")
            k, v = tok.split("=", 1)
            if not k:
                raise CliError(f"line {idx}: malformed token")
            fields[k] = v
        for req in ("app", "band", "score", "decision", "latency_ms"):
            if not fields.get(req):
                raise CliError(f"line {idx}: missing {req}")
        if fields["band"] not in BANDS:
            raise CliError(f"line {idx}: bad band")
        if fields["decision"] not in DECISIONS:
            raise CliError(f"line {idx}: bad decision")
        if not INT_RE.match(fields["score"]) or not INT_RE.match(fields["latency_ms"]):
            raise CliError(f"line {idx}: bad score or latency")
        score = int(fields["score"])
        if score < 300 or score > 850:
            raise CliError(f"line {idx}: score out of range")
        latency = int(fields["latency_ms"])
        if band_filter is not None and fields["band"] != band_filter:
            continue
        records.append({
            "app": fields["app"],
            "band": fields["band"],
            "score": score,
            "decision": fields["decision"],
            "latency": latency,
        })

    by_decision = {}
    by_band = {}
    band_totals = {}
    band_approved = {}
    latencies = []
    refer_apps = set()
    for rec in records:
        by_decision[rec["decision"]] = by_decision.get(rec["decision"], 0) + 1
        by_band[rec["band"]] = by_band.get(rec["band"], 0) + 1
        band_totals[rec["band"]] = band_totals.get(rec["band"], 0) + 1
        if rec["decision"] == "APPROVE":
            band_approved[rec["band"]] = band_approved.get(rec["band"], 0) + 1
        latencies.append(rec["latency"])
        if rec["decision"] == "REFER":
            refer_apps.add(rec["app"])
    band_stats = {}
    for band in sorted(band_totals):
        tot = band_totals[band]
        appr = band_approved.get(band, 0)
        rate = (Decimal(appr) * Decimal(100) / Decimal(tot)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        band_stats[band] = {
            "total": tot,
            "approved": appr,
            "approval_rate_pct": float(rate),
        }
    latencies.sort()
    out = {
        "total": len(records),
        "by_decision": by_decision,
        "by_band": by_band,
        "band_stats": band_stats,
        "latency_p50": percentile(latencies, 50),
        "latency_p95": percentile(latencies, 95),
        "refer_apps": sorted(refer_apps),
    }
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        return run(argv)
    except CliError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
''',
    r'''
    def test_summary_stats_and_percentiles(self):
        text = (
            "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE latency_ms=45\n"
            "2026-01-01T10:01:00Z app=A2 band=prime score=700 decision=DECLINE latency_ms=60\n"
            "2026-01-01T10:02:00Z app=A3 band=nearprime score=650 decision=REFER latency_ms=75\n"
            "2026-01-01T10:03:00Z app=A4 band=prime score=720 decision=APPROVE latency_ms=55\n"
            "2026-01-01T10:04:00Z app=A1 band=nearprime score=640 decision=REFER latency_ms=90\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["by_decision"], {"APPROVE": 2, "DECLINE": 1, "REFER": 2})
        self.assertEqual(data["by_band"], {"prime": 3, "nearprime": 2})
        self.assertEqual(data["band_stats"]["prime"], {"total": 3, "approved": 2, "approval_rate_pct": 66.7})
        self.assertEqual(data["band_stats"]["nearprime"], {"total": 2, "approved": 0, "approval_rate_pct": 0.0})
        self.assertEqual(data["latency_p50"], 60)
        self.assertEqual(data["latency_p95"], 90)
        self.assertEqual(data["refer_apps"], ["A1", "A3"])

    def test_band_filter(self):
        text = (
            "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE latency_ms=45\n"
            "2026-01-01T10:02:00Z app=A3 band=nearprime score=650 decision=REFER latency_ms=75\n"
        )
        data = json_out(run_cli(["-", "--band", "nearprime"], stdin_text=text))
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["refer_apps"], ["A3"])
        self.assertEqual(data["latency_p50"], 75)

    def test_bad_decision(self):
        line = "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=MAYBE latency_ms=45\n"
        self.assertEqual(run_cli(["-"], stdin_text=line).returncode, 2)
''',
    r'''
    def test_even_percentiles_and_rounding(self):
        text = (
            "2026-01-01T10:00:00Z app=A1 band=prime score=800 decision=APPROVE latency_ms=100\n"
            "2026-01-01T10:01:00Z app=A2 band=prime score=800 decision=APPROVE latency_ms=200\n"
            "2026-01-01T10:02:00Z app=A3 band=prime score=800 decision=DECLINE latency_ms=300\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["latency_p50"], 200)
        self.assertEqual(data["latency_p95"], 300)
        self.assertEqual(data["band_stats"]["prime"]["approval_rate_pct"], 66.7)

    def test_filter_no_matches_and_empty(self):
        line = "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE latency_ms=45\n"
        data = json_out(run_cli(["-", "--band", "subprime"], stdin_text=line))
        self.assertEqual(data, {"total": 0, "by_decision": {}, "by_band": {}, "band_stats": {},
                                "latency_p50": 0, "latency_p95": 0, "refer_apps": []})
        self.assertEqual(json_out(run_cli(["-"], stdin_text="# x\n")), data)

    def test_extra_fields_and_unique_refer(self):
        text = (
            "# header\n"
            "2026-01-01T10:00:00Z app=X band=subprime score=500 decision=REFER latency_ms=10 note=y\n"
            "2026-01-01T10:01:00Z app=X band=subprime score=501 decision=REFER latency_ms=20\n"
        )
        data = json_out(run_cli(["-"], stdin_text=text))
        self.assertEqual(data["refer_apps"], ["X"])
        self.assertEqual(data["total"], 2)

    def test_invalid_lines_and_band_option(self):
        bad_lines = [
            "2026-01-01T10:00:00Z app=A1 band=vip score=760 decision=APPROVE latency_ms=45",
            "2026-01-01T10:00:00Z app=A1 band=prime score=299 decision=APPROVE latency_ms=45",
            "2026-01-01T10:00:00Z app=A1 band=prime score=851 decision=APPROVE latency_ms=45",
            "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE latency_ms=-1",
            "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE",
            "2026-01-01T10:00:00Z app=A1 band=prime score=760 decision=APPROVE latency_ms=5 bad",
        ]
        for line in bad_lines:
            self.assertEqual(run_cli(["-"], stdin_text=line + "\n").returncode, 2)
        self.assertEqual(run_cli(["-", "--band", "vip"], stdin_text="").returncode, 2)
''',
)


# === MAIN ===
def build_all():
    entries = []
    for bank, task_id, title, prompt, repo_files, reference_changes, hidden_tests, theme in REGISTRY:
        entries.append(emit(bank, CATEGORY, task_id, title, prompt, repo_files, reference_changes, hidden_tests))
    return entries


if __name__ == "__main__":
    # Build only the bank tasks currently registered.
    seen = set()
    for item in REGISTRY:
        bank, task_id = item[0], item[1]
        key = (bank, task_id)
        if key in seen:
            raise SystemExit(f"duplicate registration: {key}")
        seen.add(key)
    entries = build_all()
    print(f"generated {len(entries)} tasks")
