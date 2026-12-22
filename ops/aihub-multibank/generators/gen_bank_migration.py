#!/usr/bin/env python3
"""Generate migration-category tasks for banks B, C, D, E."""
import sys
sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

CATEGORY = 'migration'
TASK_IDS = TASKS[CATEGORY]
assert len(TASK_IDS) == 8


def add_task(bank, idx, slug, title, prompt, module, ref, broken, visible, hidden):
    task_id = TASK_IDS[idx]
    repo_files = {
        module: broken.strip() + '\n',
        'tests/test_' + slug + '.py': visible.strip() + '\n',
    }
    reference_changes = {module: ref.strip() + '\n'}
    hidden_tests = {
        'test_' + slug + '_hidden.py': hidden_preamble() + hidden.strip() + '\n',
    }
    return emit(bank, CATEGORY, task_id, title, prompt.strip(), repo_files,
                reference_changes, hidden_tests)


# =====================================================================
# BANK B
# =====================================================================

def bank_b():
    # -------------------------------------------------------------
    # B migration-02 inventory: legacy pipe catalog -> normalized JSON
    # -------------------------------------------------------------
    add_task(
        'B', 0, 'inventory_migration',
        'Migrate legacy inventory catalog rows to normalized records',
        r"""
The warehouse inventory team keeps a legacy pipe-delimited stock catalog in
`legacy_inventory.py`. Implement `migrate_inventory(text)` so it migrates the
legacy text into canonical inventory records.

Legacy format:
- One record per line. Strip whitespace around the line. Ignore blank lines and
  lines whose first non-space character is `#`.
- Each data line has exactly 5 `|`-separated fields:
  `sku | name | quantity | unit_price | tags`.
- `sku`: strip and uppercase; must match `[A-Z]{2}\d{3}`. Duplicate normalized
  SKUs anywhere in the input raise `ValueError`.
- `name`: collapse all runs of whitespace to single spaces and strip; must be
  non-empty after collapse.
- `quantity`: ASCII digits only, integer 0..999999 inclusive.
- `unit_price`: optional leading `$`, then digits with an optional decimal
  point and 1 or 2 fractional digits (no commas, no sign). Parse exactly to
  cents, e.g. `$12.50` -> 1250, `3` -> 300, `0.5` -> 50. Value must be
  0..100000000 cents inclusive.
- `tags`: comma-separated list; strip each tag, lowercase, drop empty entries,
  and de-duplicate while preserving first-seen order.

Return a list of dicts in input order, each with keys:
`sku` (str), `name` (str), `quantity` (int), `unit_price_cents` (int),
`tags` (list[str]).
Any malformed line or field raises `ValueError`.
""",
        'legacy_inventory.py',
        r"""
import re

_SKU_RE = re.compile(r'[A-Z]{2}\d{3}')
_PRICE_RE = re.compile(r'\$?(\d+)(?:\.(\d{1,2}))?')


def migrate_inventory(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    records = []
    seen_skus = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 5:
            raise ValueError('expected exactly 5 fields')
        sku_raw, name_raw, qty_raw, price_raw, tags_raw = parts
        sku = sku_raw.upper()
        if not _SKU_RE.fullmatch(sku):
            raise ValueError('invalid sku: ' + sku_raw)
        if sku in seen_skus:
            raise ValueError('duplicate sku: ' + sku)
        seen_skus.add(sku)
        name = ' '.join(name_raw.split())
        if not name:
            raise ValueError('empty product name')
        if not re.fullmatch(r'\d+', qty_raw):
            raise ValueError('invalid quantity: ' + qty_raw)
        quantity = int(qty_raw)
        if quantity > 999999:
            raise ValueError('quantity out of range')
        match = _PRICE_RE.fullmatch(price_raw)
        if not match:
            raise ValueError('invalid price: ' + price_raw)
        whole = match.group(1)
        frac = match.group(2) or ''
        cents = int(whole) * 100 + int(frac.ljust(2, '0') or '0')
        if cents > 100000000:
            raise ValueError('price out of range')
        tags = []
        seen_tags = set()
        for tag_raw in tags_raw.split(','):
            tag = tag_raw.strip().lower()
            if not tag or tag in seen_tags:
                continue
            seen_tags.add(tag)
            tags.append(tag)
        records.append({
            'sku': sku,
            'name': name,
            'quantity': quantity,
            'unit_price_cents': cents,
            'tags': tags,
        })
    return records
""",
        r"""
# Legacy inventory migrator is not implemented yet.

def migrate_inventory(text):
    raise NotImplementedError('legacy inventory migration not implemented')
""",
        r"""
import unittest
from legacy_inventory import migrate_inventory


class InventoryMigrationVisibleTests(unittest.TestCase):
    def test_basic_migration(self):
        text = (
            "# legacy stock export\n"
            "ab123 | Widget   Box | 007 | $12.50 | Red, blue, red, BLUE\n"
            "\n"
            "CD456|Cable|2|3|blue\n"
        )
        self.assertEqual(
            migrate_inventory(text),
            [
                {
                    'sku': 'AB123',
                    'name': 'Widget Box',
                    'quantity': 7,
                    'unit_price_cents': 1250,
                    'tags': ['red', 'blue'],
                },
                {
                    'sku': 'CD456',
                    'name': 'Cable',
                    'quantity': 2,
                    'unit_price_cents': 300,
                    'tags': ['blue'],
                },
            ],
        )

    def test_duplicate_sku_rejected(self):
        text = "AB123|One|1|1|x\nab123|Two|1|1|y\n"
        with self.assertRaises(ValueError):
            migrate_inventory(text)

    def test_invalid_price_rejected(self):
        with self.assertRaises(ValueError):
            migrate_inventory("AB123|One|1|1.234|x\n")
""",
        r"""
import unittest
from legacy_inventory import migrate_inventory


class InventoryMigrationHiddenTests(unittest.TestCase):
    def test_price_and_tag_edge_cases(self):
        text = (
            "zz999|  Item   Name  |0|0.05| A ,, b,A\n"
            "yy888|Other|999999|$1000000| z \n"
        )
        rows = migrate_inventory(text)
        self.assertEqual(rows[0]['sku'], 'ZZ999')
        self.assertEqual(rows[0]['name'], 'Item Name')
        self.assertEqual(rows[0]['quantity'], 0)
        self.assertEqual(rows[0]['unit_price_cents'], 5)
        self.assertEqual(rows[0]['tags'], ['a', 'b'])
        self.assertEqual(rows[1]['unit_price_cents'], 100000000)
        self.assertEqual(rows[1]['tags'], ['z'])

    def test_duplicate_after_normalization_rejected(self):
        with self.assertRaises(ValueError):
            migrate_inventory("ab123|A|1|1|x\nAB123|B|2|2|y\n")

    def test_bad_prices_rejected(self):
        for price in ['1.234', '-1', '1,000', 'abc', '', '.5']:
            with self.subTest(price=price):
                with self.assertRaises(ValueError):
                    migrate_inventory("AB123|A|1|%s|x\n" % price)

    def test_bad_quantity_and_sku_rejected(self):
        bad_lines = [
            "AB123|A|-1|1|x\n",
            "AB123|A|1.0|1|x\n",
            "A123|A|1|1|x\n",
            "AB1234|A|1|1|x\n",
            "AB123|   |1|1|x\n",
        ]
        for line in bad_lines:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    migrate_inventory(line)

    def test_wrong_field_count_and_comments(self):
        with self.assertRaises(ValueError):
            migrate_inventory("AB123|A|1|1\n")
        self.assertEqual(
            migrate_inventory("  # comment\n\n"),
            [],
        )
""",
    )

    # -------------------------------------------------------------
    # B migration-03 clinic: appointment date/time schema migration
    # -------------------------------------------------------------
    add_task(
        'B', 1, 'appointment_migration',
        'Migrate legacy clinic appointment rows to ISO date-time records',
        r"""
A clinic is migrating its legacy appointment table in `appointments.py`.
Implement `migrate_appointments(rows)` to convert legacy dict rows to the new
appointment schema.

Each input row is a dict requiring keys `id`, `patient`, `date`, `time`,
`duration_min`, `status` (extra keys are ignored; missing keys raise
`ValueError`).
- `id`: int or digit-only string, 1..999999 inclusive. Normalize to int and
  reject duplicate ids.
- `patient`: string; collapse internal whitespace, strip, must be non-empty.
- `date`: legacy `MM/DD/YYYY` (exactly 2-digit month, 2-digit day, 4-digit
  year). Must be a real calendar date with year in 1900..2100.
- `time`: legacy 12-hour `H:MM AM` or `HH:MM PM` (case-insensitive, one or two
  hour digits, 2-digit minutes 00..59). Hour must be 1..12. Convert 12 AM to
  00:00 and 12 PM to 12:xx.
- `duration_min`: int or digit-only string, 1..480 inclusive.
- `status`: strip and uppercase legacy code: `SCHED` -> `scheduled`,
  `CANCEL` -> `cancelled`, `DONE` -> `completed`, `NO_SHOW` -> `no_show`.
  Unknown codes raise `ValueError`.

Compute `ends_at` by adding duration minutes to start time (may cross midnight,
which rolls the date forward). Format both `starts_at` and `ends_at` as naive
local timestamps `YYYY-MM-DDTHH:MM:00`.

Return records with keys `appointment_id` (int), `patient`, `starts_at`,
`ends_at`, `status`, sorted by `(starts_at, appointment_id)`.
Invalid values raise `ValueError`.
""",
        'appointments.py',
        r"""
import re
from datetime import date, datetime, timedelta

_STATUS = {
    'SCHED': 'scheduled',
    'CANCEL': 'cancelled',
    'DONE': 'completed',
    'NO_SHOW': 'no_show',
}


def _parse_time(value):
    if not isinstance(value, str):
        raise ValueError('time must be a string')
    match = re.fullmatch(r'(\d{1,2}):(\d{2})\s*(AM|PM)', value.strip(), re.I)
    if not match:
        raise ValueError('invalid time: ' + value)
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour < 1 or hour > 12 or minute > 59:
        raise ValueError('invalid time: ' + value)
    if match.group(3).upper() == 'AM':
        if hour == 12:
            hour = 0
    else:
        if hour != 12:
            hour += 12
    return hour, minute


def _parse_date(value):
    if not isinstance(value, str):
        raise ValueError('date must be a string')
    match = re.fullmatch(r'(\d{2})/(\d{2})/(\d{4})', value.strip())
    if not match:
        raise ValueError('invalid date: ' + value)
    month, day, year = (int(part) for part in match.groups())
    if year < 1900 or year > 2100:
        raise ValueError('year out of range')
    try:
        return date(year, month, day)
    except ValueError:
        raise ValueError('invalid calendar date: ' + value)


def _parse_int(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError('invalid ' + label)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid ' + label)
    if number < low or number > high:
        raise ValueError(label + ' out of range')
    return number


def migrate_appointments(rows):
    if not isinstance(rows, list):
        raise ValueError('rows must be a list')
    output = []
    seen_ids = set()
    required = ('id', 'patient', 'date', 'time', 'duration_min', 'status')
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('row must be a dict')
        for key in required:
            if key not in row:
                raise ValueError('missing field: ' + key)
        appointment_id = _parse_int(row['id'], 1, 999999, 'id')
        if appointment_id in seen_ids:
            raise ValueError('duplicate id: %d' % appointment_id)
        seen_ids.add(appointment_id)
        patient = row['patient']
        if not isinstance(patient, str):
            raise ValueError('patient must be a string')
        patient = ' '.join(patient.split())
        if not patient:
            raise ValueError('empty patient')
        day = _parse_date(row['date'])
        hour, minute = _parse_time(row['time'])
        duration = _parse_int(row['duration_min'], 1, 480, 'duration_min')
        status_raw = row['status']
        if not isinstance(status_raw, str):
            raise ValueError('status must be a string')
        status_key = status_raw.strip().upper()
        if status_key not in _STATUS:
            raise ValueError('unknown status: ' + status_raw)
        start = datetime(day.year, day.month, day.day, hour, minute)
        end = start + timedelta(minutes=duration)
        output.append({
            'appointment_id': appointment_id,
            'patient': patient,
            'starts_at': start.strftime('%Y-%m-%dT%H:%M:00'),
            'ends_at': end.strftime('%Y-%m-%dT%H:%M:00'),
            'status': _STATUS[status_key],
        })
    output.sort(key=lambda item: (item['starts_at'], item['appointment_id']))
    return output
""",
        r"""
# Legacy clinic appointment migrator is not implemented yet.

def migrate_appointments(rows):
    raise NotImplementedError('appointment migration not implemented')
""",
        r"""
import unittest
from appointments import migrate_appointments


class AppointmentMigrationVisibleTests(unittest.TestCase):
    def test_basic_migration_and_sorting(self):
        rows = [
            {
                'id': '12', 'patient': '  Jane   Doe ', 'date': '03/14/2024',
                'time': '1:05 PM', 'duration_min': '30', 'status': 'sched',
            },
            {
                'id': 3, 'patient': 'John Smith', 'date': '03/14/2024',
                'time': '8:00 AM', 'duration_min': 45, 'status': 'DONE',
            },
        ]
        self.assertEqual(
            migrate_appointments(rows),
            [
                {
                    'appointment_id': 3, 'patient': 'John Smith',
                    'starts_at': '2024-03-14T08:00:00',
                    'ends_at': '2024-03-14T08:45:00', 'status': 'completed',
                },
                {
                    'appointment_id': 12, 'patient': 'Jane Doe',
                    'starts_at': '2024-03-14T13:05:00',
                    'ends_at': '2024-03-14T13:35:00', 'status': 'scheduled',
                },
            ],
        )

    def test_invalid_date_rejected(self):
        rows = [{
            'id': 1, 'patient': 'A', 'date': '02/30/2024',
            'time': '9:00 AM', 'duration_min': 10, 'status': 'SCHED',
        }]
        with self.assertRaises(ValueError):
            migrate_appointments(rows)

    def test_unknown_status_rejected(self):
        rows = [{
            'id': 1, 'patient': 'A', 'date': '01/02/2024',
            'time': '9:00 AM', 'duration_min': 10, 'status': 'WAIT',
        }]
        with self.assertRaises(ValueError):
            migrate_appointments(rows)
""",
        r"""
import unittest
from appointments import migrate_appointments


class AppointmentMigrationHiddenTests(unittest.TestCase):
    def _row(self, **overrides):
        row = {
            'id': 1, 'patient': 'Pat', 'date': '01/02/2024',
            'time': '9:00 AM', 'duration_min': 10, 'status': 'SCHED',
        }
        row.update(overrides)
        return row

    def test_noon_and_midnight_and_overnight(self):
        rows = [
            self._row(id=1, time='12:00 AM', duration_min=30),
            self._row(id=2, time='12:30 PM', duration_min=60),
            self._row(id=3, date='12/31/2024', time='11:45 PM', duration_min=30),
        ]
        result = migrate_appointments(rows)
        self.assertEqual(result[0]['starts_at'], '2024-01-02T00:00:00')
        self.assertEqual(result[0]['ends_at'], '2024-01-02T00:30:00')
        self.assertEqual(result[1]['starts_at'], '2024-01-02T12:30:00')
        self.assertEqual(result[2]['starts_at'], '2024-12-31T23:45:00')
        self.assertEqual(result[2]['ends_at'], '2025-01-01T00:15:00')

    def test_leap_year_validation(self):
        ok = migrate_appointments([self._row(date='02/29/2024')])
        self.assertEqual(ok[0]['starts_at'], '2024-02-29T09:00:00')
        with self.assertRaises(ValueError):
            migrate_appointments([self._row(date='02/29/2023')])

    def test_duration_and_time_bounds(self):
        for duration in (0, 481, 'x', True):
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    migrate_appointments([self._row(duration_min=duration)])
        for clock in ('0:10 AM', '13:00 PM', '9:60 AM', '9:00'):
            with self.subTest(clock=clock):
                with self.assertRaises(ValueError):
                    migrate_appointments([self._row(time=clock)])

    def test_duplicate_id_and_missing_field(self):
        with self.assertRaises(ValueError):
            migrate_appointments([self._row(id='5'), self._row(id=5)])
        bad = self._row()
        del bad['status']
        with self.assertRaises(ValueError):
            migrate_appointments([bad])

    def test_sort_tie_break_and_status_case(self):
        rows = [
            self._row(id=9, time='9:00 AM', status='no_show', patient=' A  B '),
            self._row(id=2, time='09:00 AM', status='CANCEL'),
        ]
        result = migrate_appointments(rows)
        self.assertEqual([r['appointment_id'] for r in result], [2, 9])
        self.assertEqual(result[0]['status'], 'cancelled')
        self.assertEqual(result[1]['status'], 'no_show')
        self.assertEqual(result[1]['patient'], 'A B')
""",
    )

    # -------------------------------------------------------------
    # B migration-04 library: fixed-width catalog + ISBN-10 validation
    # -------------------------------------------------------------
    add_task(
        'B', 2, 'fixed_width_catalog',
        'Migrate fixed-width library catalog records with ISBN-10 validation',
        r"""
A library is migrating fixed-width legacy catalog records in `marc_migrate.py`.
Implement `parse_catalog(text)` to convert the legacy text into structured
catalog records.

Line handling:
- Split on newlines and remove a trailing `\r` from each line.
- Ignore lines that are blank after stripping whitespace, and lines that start
  with `#` in column 0 (comments).
- Every data record line must be exactly 57 characters long (do not strip
  spaces from the line before checking length). Otherwise raise `ValueError`.

Fixed-width layout (0-based slices):
- `[0:7]` item id, 7 chars, strip and uppercase; must match `[A-Z]{2}-\d{4}`.
- `[7:37]` title, 30 chars; collapse internal whitespace and strip; must be
  non-empty.
- `[37:41]` year, 4 chars, strip; must be 4 digits and integer 1450..2100.
- `[41:44]` copies, 3 chars, strip; digits only, integer 1..999.
- `[44:47]` media code, 3 chars, strip and uppercase; map
  `BK` -> `book`, `DVD` -> `dvd`, `CD` -> `cd`, `LP` -> `vinyl`.
  Any other code raises `ValueError`.
- `[47:57]` ISBN, 10 chars, strip and uppercase; must match `\d{9}[\dX]` and
  have a valid ISBN-10 check digit: the weighted sum
  `sum(digit_i * (10 - i) for first 9 digits) + check_value` is divisible by
  11, where `X` has value 10. Otherwise raise `ValueError`.

Duplicate item ids or duplicate ISBNs anywhere in the input raise `ValueError`.
Return records sorted by `item_id`, each a dict with keys:
`item_id` (str), `title` (str), `year` (int), `copies` (int), `media` (str),
`isbn` (str, uppercase).
""",
        'marc_migrate.py',
        r"""
import re

_ITEM_RE = re.compile(r'[A-Z]{2}-\d{4}')
_ISBN_RE = re.compile(r'\d{9}[\dX]')
_MEDIA = {'BK': 'book', 'DVD': 'dvd', 'CD': 'cd', 'LP': 'vinyl'}


def _valid_isbn(isbn):
    if not _ISBN_RE.fullmatch(isbn):
        return False
    check = 10 if isbn[9] == 'X' else int(isbn[9])
    total = sum(int(digit) * (10 - index) for index, digit in enumerate(isbn[:9]))
    total += check
    return total % 11 == 0


def parse_catalog(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    records = []
    seen_ids = set()
    seen_isbns = set()
    for raw_line in text.splitlines():
        line = raw_line.rstrip('\r')
        if not line.strip():
            continue
        if line.startswith('#'):
            continue
        if len(line) != 57:
            raise ValueError('record must be 57 characters')
        item_id = line[0:7].strip().upper()
        title = ' '.join(line[7:37].split())
        year_raw = line[37:41].strip()
        copies_raw = line[41:44].strip()
        media_raw = line[44:47].strip().upper()
        isbn = line[47:57].strip().upper()
        if not _ITEM_RE.fullmatch(item_id):
            raise ValueError('invalid item id: ' + item_id)
        if not title:
            raise ValueError('empty title')
        if not re.fullmatch(r'\d{4}', year_raw):
            raise ValueError('invalid year: ' + year_raw)
        year = int(year_raw)
        if year < 1450 or year > 2100:
            raise ValueError('year out of range')
        if not re.fullmatch(r'\d+', copies_raw):
            raise ValueError('invalid copies: ' + copies_raw)
        copies = int(copies_raw)
        if copies < 1 or copies > 999:
            raise ValueError('copies out of range')
        if media_raw not in _MEDIA:
            raise ValueError('invalid media code: ' + media_raw)
        if not _valid_isbn(isbn):
            raise ValueError('invalid isbn: ' + isbn)
        if item_id in seen_ids:
            raise ValueError('duplicate item id: ' + item_id)
        if isbn in seen_isbns:
            raise ValueError('duplicate isbn: ' + isbn)
        seen_ids.add(item_id)
        seen_isbns.add(isbn)
        records.append({
            'item_id': item_id,
            'title': title,
            'year': year,
            'copies': copies,
            'media': _MEDIA[media_raw],
            'isbn': isbn,
        })
    records.sort(key=lambda record: record['item_id'])
    return records
""",
        r"""
# Fixed-width library catalog migrator is not implemented yet.

def parse_catalog(text):
    raise NotImplementedError('fixed-width catalog migration not implemented')
""",
        r"""
import unittest
from marc_migrate import parse_catalog


def record(item_id, title, year, copies, media, isbn):
    return f"{item_id:<7}{title:<30}{year:04d}{copies:03d}{media:<3}{isbn:<10}"


class CatalogMigrationVisibleTests(unittest.TestCase):
    def test_basic_records(self):
        text = (
            "# legacy export\n"
            + record('ZZ-0002', 'Second Book', 1999, 2, 'BK', '0306406152') + '\n'
            + record('AA-0001', '  First   Book ', 2001, 1, 'DVD', '080442957X') + '\n'
        )
        self.assertEqual(
            parse_catalog(text),
            [
                {
                    'item_id': 'AA-0001', 'title': 'First Book', 'year': 2001,
                    'copies': 1, 'media': 'dvd', 'isbn': '080442957X',
                },
                {
                    'item_id': 'ZZ-0002', 'title': 'Second Book', 'year': 1999,
                    'copies': 2, 'media': 'book', 'isbn': '0306406152',
                },
            ],
        )

    def test_invalid_length_rejected(self):
        with self.assertRaises(ValueError):
            parse_catalog("too short\n")

    def test_bad_isbn_checksum_rejected(self):
        line = record('AA-0001', 'Book', 2001, 1, 'BK', '0306406153')
        with self.assertRaises(ValueError):
            parse_catalog(line + '\n')
""",
        r"""
import unittest
from marc_migrate import parse_catalog


def record(item_id, title, year, copies, media, isbn):
    return f"{item_id:<7}{title:<30}{year:04d}{copies:03d}{media:<3}{isbn:<10}"


class CatalogMigrationHiddenTests(unittest.TestCase):
    def test_isbn_check_digit_x_and_invalid(self):
        valid = record('aa-0001', 'Book', 2001, 1, 'bk', '080442957x')
        rows = parse_catalog(valid + '\n')
        self.assertEqual(rows[0]['item_id'], 'AA-0001')
        self.assertEqual(rows[0]['isbn'], '080442957X')
        self.assertEqual(rows[0]['media'], 'book')
        for bad in ('0804429571', '1234567890', '030640615X'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_catalog(record('AA-0001', 'Book', 2001, 1, 'BK', bad) + '\n')

    def test_duplicate_id_and_isbn(self):
        a = record('AA-0001', 'One', 2001, 1, 'BK', '0306406152')
        b = record('AA-0001', 'Two', 2002, 1, 'BK', '080442957X')
        c = record('BB-0002', 'Three', 2002, 1, 'BK', '0306406152')
        with self.assertRaises(ValueError):
            parse_catalog(a + '\n' + b + '\n')
        with self.assertRaises(ValueError):
            parse_catalog(a + '\n' + c + '\n')

    def test_field_bounds_and_media(self):
        cases = [
            record('AA-0001', 'Book', 1449, 1, 'BK', '0306406152'),
            record('AA-0001', 'Book', 2101, 1, 'BK', '0306406152'),
            record('AA-0001', 'Book', 2001, 0, 'BK', '0306406152'),
            record('AA-0001', 'Book', 2001, 1, 'VHS', '0306406152'),
            record('AA-0001', '     ', 2001, 1, 'BK', '0306406152'),
            record('a-0001', 'Book', 2001, 1, 'BK', '0306406152'),
        ]
        for line in cases:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    parse_catalog(line + '\n')

    def test_comments_blank_and_sorting(self):
        lines = [
            '# comment',
            '',
            record('MM-0002', 'M', 2000, 10, 'CD', '0306406152'),
            '   ',
            record('BB-0001', 'B', 2000, 1, 'LP', '080442957X'),
        ]
        rows = parse_catalog('\n'.join(lines) + '\n')
        self.assertEqual([r['item_id'] for r in rows], ['BB-0001', 'MM-0002'])
        self.assertEqual(rows[0]['media'], 'vinyl')
        self.assertEqual(rows[1]['copies'], 10)
""",
    )

    # -------------------------------------------------------------
    # B migration-05 transit: route/trip timetable migration
    # -------------------------------------------------------------
    add_task(
        'B', 3, 'transit_routes',
        'Migrate legacy transit timetable text into grouped trip records',
        r"""
Transit scheduling is migrating legacy timetable text in `transit_routes.py`.
Implement `migrate_routes(text)` returning canonical trip records.

Input lines:
- Split on newlines; ignore blank lines and lines whose stripped text starts
  with `#`.
- Each data line is `route|direction|trip|seq|stop_code|arrival|departure`
  with exactly 7 fields; strip each field.
- `route`: uppercase, must match `R\d{2}[A-Z]?`.
- `direction`: case-insensitive mapping `OUT` -> `outbound`, `IN` -> `inbound`,
  `0` -> `outbound`, `1` -> `inbound`; anything else raises `ValueError`.
- `trip`: ASCII digits, integer 1..9999.
- `seq`: ASCII digits, integer 1..999.
- `stop_code`: uppercase, must match `[A-Z]{3}`.
- `arrival` and `departure`: times in `H:MM` or `HH:MM` format with 0..29
  hours (hours 24..29 denote after midnight) and 2-digit minutes 00..59.
  Normalize to `HH:MM` with two-digit hour (e.g. `8:05` -> `08:05`,
  `24:10` -> `24:10`).

Group lines by `(route, direction, trip)`. Within each trip:
- Sequences must be unique and form the contiguous range `1..n` with `n >= 2`;
  sort stops by sequence in the output.
- Stop codes must be unique within a trip.
- At each stop, arrival minutes <= departure minutes.
- Between consecutive stops, previous departure minutes <= next arrival minutes
  (equal values are allowed).
- Duplicate sequence numbers or any violation raise `ValueError`.

Return a list of trips sorted by `(route, direction, trip_id)` where
`direction` is compared as its canonical string (`inbound` before `outbound`).
Each trip is:
`{"route": str, "direction": str, "trip_id": int, "stops": [...]}`.
Each stop is:
`{"sequence": int, "stop_code": str, "arrival": str, "departure": str}`.
""",
        'transit_routes.py',
        r"""
import re

_DIRECTIONS = {
    'OUT': 'outbound', 'IN': 'inbound',
    '0': 'outbound', '1': 'inbound',
}
_ROUTE_RE = re.compile(r'R\d{2}[A-Z]?')
_STOP_RE = re.compile(r'[A-Z]{3}')


def _parse_clock(value):
    match = re.fullmatch(r'(\d{1,2}):(\d{2})', value)
    if not match:
        raise ValueError('invalid time: ' + value)
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 29 or minute > 59:
        raise ValueError('time out of range: ' + value)
    return hour * 60 + minute, '%02d:%02d' % (hour, minute)


def migrate_routes(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    trips = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 7:
            raise ValueError('expected 7 fields')
        route_raw, direction_raw, trip_raw, seq_raw, stop_raw, arr_raw, dep_raw = parts
        route = route_raw.upper()
        if not _ROUTE_RE.fullmatch(route):
            raise ValueError('invalid route: ' + route_raw)
        direction_key = direction_raw.upper()
        if direction_key not in _DIRECTIONS:
            raise ValueError('invalid direction: ' + direction_raw)
        direction = _DIRECTIONS[direction_key]
        if not re.fullmatch(r'\d+', trip_raw):
            raise ValueError('invalid trip: ' + trip_raw)
        trip_id = int(trip_raw)
        if trip_id < 1 or trip_id > 9999:
            raise ValueError('trip out of range')
        if not re.fullmatch(r'\d+', seq_raw):
            raise ValueError('invalid sequence: ' + seq_raw)
        sequence = int(seq_raw)
        if sequence < 1 or sequence > 999:
            raise ValueError('sequence out of range')
        stop_code = stop_raw.upper()
        if not _STOP_RE.fullmatch(stop_code):
            raise ValueError('invalid stop code: ' + stop_raw)
        arr_min, arr_norm = _parse_clock(arr_raw)
        dep_min, dep_norm = _parse_clock(dep_raw)
        key = (route, direction, trip_id)
        stops = trips.setdefault(key, {})
        if sequence in stops:
            raise ValueError('duplicate sequence %d for trip %s' % (sequence, key))
        stops[sequence] = {
            'sequence': sequence,
            'stop_code': stop_code,
            'arrival': arr_norm,
            'departure': dep_norm,
            'arrival_min': arr_min,
            'departure_min': dep_min,
        }
    output = []
    for (route, direction, trip_id), stop_map in trips.items():
        sequences = sorted(stop_map)
        if len(sequences) < 2:
            raise ValueError('trip must have at least 2 stops')
        if sequences != list(range(1, len(sequences) + 1)):
            raise ValueError('sequences must be contiguous from 1')
        ordered = [stop_map[seq] for seq in sequences]
        seen_stops = set()
        for index, stop in enumerate(ordered):
            if stop['stop_code'] in seen_stops:
                raise ValueError('duplicate stop code in trip')
            seen_stops.add(stop['stop_code'])
            if stop['arrival_min'] > stop['departure_min']:
                raise ValueError('arrival after departure')
            if index > 0:
                prev = ordered[index - 1]
                if prev['departure_min'] > stop['arrival_min']:
                    raise ValueError('non-monotonic trip times')
        output.append({
            'route': route,
            'direction': direction,
            'trip_id': trip_id,
            'stops': [
                {
                    'sequence': stop['sequence'],
                    'stop_code': stop['stop_code'],
                    'arrival': stop['arrival'],
                    'departure': stop['departure'],
                }
                for stop in ordered
            ],
        })
    output.sort(key=lambda trip: (trip['route'], trip['direction'], trip['trip_id']))
    return output
""",
        r"""
# Legacy transit timetable migrator is not implemented yet.

def migrate_routes(text):
    raise NotImplementedError('transit route migration not implemented')
""",
        r"""
import unittest
from transit_routes import migrate_routes


class TransitRoutesVisibleTests(unittest.TestCase):
    def test_basic_trips(self):
        text = (
            "# weekday timetable\n"
            "r12|out|10|1|AAA|8:00|8:05\n"
            "R12|OUT|10|2|BBB|8:15|8:20\n"
            "R12|IN|10|1|BBB|9:00|9:00\n"
            "R12|IN|10|2|AAA|9:15|9:20\n"
        )
        result = migrate_routes(text)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]['direction'], 'inbound')
        self.assertEqual(result[1]['direction'], 'outbound')
        self.assertEqual(result[1]['stops'][0]['arrival'], '08:00')
        self.assertEqual(result[1]['trip_id'], 10)

    def test_gap_in_sequence_rejected(self):
        text = "R12|OUT|1|1|AAA|8:00|8:05\nR12|OUT|1|3|BBB|8:15|8:20\n"
        with self.assertRaises(ValueError):
            migrate_routes(text)

    def test_unknown_direction_rejected(self):
        text = "R12|SIDEWAYS|1|1|AAA|8:00|8:05\n"
        with self.assertRaises(ValueError):
            migrate_routes(text)
""",
        r"""
import unittest
from transit_routes import migrate_routes


class TransitRoutesHiddenTests(unittest.TestCase):
    def test_past_midnight_and_interleaved_lines(self):
        text = (
            "R07|1|42|2|BBB|24:10|24:12\n"
            "R07A|0|41|1|AAA|23:55|24:00\n"
            "R07|1|42|1|AAA|23:50|23:55\n"
            "R07A|0|41|2|CCC|24:10|24:10\n"
        )
        result = migrate_routes(text)
        self.assertEqual([r['route'] for r in result], ['R07', 'R07A'])
        trip = result[0]
        self.assertEqual([s['sequence'] for s in trip['stops']], [1, 2])
        self.assertEqual(trip['stops'][1]['arrival'], '24:10')
        self.assertEqual(trip['stops'][1]['departure'], '24:12')

    def test_time_order_violations(self):
        cases = [
            "R12|OUT|1|1|AAA|8:10|8:05\nR12|OUT|1|2|BBB|8:20|8:25\n",
            "R12|OUT|1|1|AAA|8:00|8:10\nR12|OUT|1|2|BBB|8:05|8:20\n",
            "R12|OUT|1|1|AAA|30:00|30:05\nR12|OUT|1|2|BBB|30:10|30:15\n",
            "R12|OUT|1|1|AAA|8:00|8:05\nR12|OUT|1|2|AAA|8:10|8:15\n",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    migrate_routes(text)

    def test_sequence_duplicate_single_stop_and_bounds(self):
        with self.assertRaises(ValueError):
            migrate_routes("R12|OUT|1|1|AAA|8:00|8:05\nR12|OUT|1|1|BBB|8:10|8:15\n")
        with self.assertRaises(ValueError):
            migrate_routes("R12|OUT|1|1|AAA|8:00|8:05\n")
        with self.assertRaises(ValueError):
            migrate_routes("R12|OUT|0|1|AAA|8:00|8:05\nR12|OUT|0|2|BBB|8:10|8:15\n")
        with self.assertRaises(ValueError):
            migrate_routes("R12|OUT|1|1|AAA|8:00|8:05|extra\n")

    def test_equal_times_and_sorting(self):
        text = (
            "R20|OUT|2|2|ZZZ|10:00|10:00\n"
            "R20|OUT|2|1|AAA|10:00|10:00\n"
            "R20|OUT|1|2|ZZZ|9:00|9:00\n"
            "R20|OUT|1|1|AAA|9:00|9:00\n"
        )
        result = migrate_routes(text)
        self.assertEqual([r['trip_id'] for r in result], [1, 2])
        self.assertEqual(result[0]['stops'][0]['stop_code'], 'AAA')
""",
    )

    # -------------------------------------------------------------
    # B migration-06 energy: meter config schema v1 -> v2
    # -------------------------------------------------------------
    add_task(
        'B', 4, 'meter_config',
        'Migrate legacy energy meter configuration to v2 with Wh units',
        r"""
An energy utility is migrating meter configuration dictionaries in
`meter_config.py`. Implement `migrate_config(legacy)` converting the legacy v1
schema into the canonical v2 schema.

Legacy v1 input is a dict with keys:
- `meter_id`: strip and uppercase; must match `M-\d{3}`.
- `unit`: case-insensitive `kwh` or `mwh`.
- `readings`: non-empty list of dicts each with keys `ts` and `val`.
  - `ts`: `YYYY-MM-DDTHH:MM` or `YYYY-MM-DDTHH:MM:SS`, with optional
    trailing `Z`; must be a real date/time. Normalize to
    `YYYY-MM-DDTHH:MM:SSZ`. Normalized timestamps must be unique.
  - `val`: non-negative decimal value (string, int, or float; booleans and
    non-finite values are invalid). Convert to watt-hours exactly:
    `kwh` multiplies by 1000, `mwh` by 1000000. The result must be a whole
    integer number of Wh; otherwise raise `ValueError`.
- `thresholds`: dict with `low` and `high` decimal values in the same meter
  unit. Convert each to whole Wh exactly. Require `0 <= low < high`.
- `tariff`: case-insensitive string `flat` or `tou`.
  - `flat`: optional legacy `periods` must be absent or an empty list.
  - `tou`: legacy top-level `periods` must be a non-empty list of dicts with
    keys `start`, `end`, `rate_cents`.
    - `start`/`end`: `HH:MM` (2-digit hour 00..23, 2-digit minute 00..59),
      require `start < end` (no overnight periods).
    - `rate_cents`: int or digit string, 1..100000.
    - Sort periods by `(start, end)` and reject overlapping intervals
      (`previous.end > current.start`; touching boundaries are allowed).
- Unknown legacy top-level keys raise `ValueError`.

Output schema:
```
{
  "schema_version": 2,
  "meter": {"id": str, "energy_unit": "kwh"},
  "readings": [{"timestamp": str, "wh": int}, ...],   # sorted by timestamp
  "thresholds_wh": {"low": int, "high": int},
  "tariff": {"mode": "flat"|"tou", "periods": [
      {"start": str, "end": str, "rate_cents": int}, ...
  ]}
}
```
`readings` output is sorted by normalized timestamp. All validation failures
raise `ValueError`.
""",
        'meter_config.py',
        r"""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

_TS_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?Z?')
_METER_RE = re.compile(r'M-\d{3}')
_ALLOWED_KEYS = {'meter_id', 'unit', 'readings', 'thresholds', 'tariff', 'periods'}


def _decimal(value):
    if isinstance(value, bool):
        raise ValueError('boolean is not a number')
    if isinstance(value, (int, float, str)):
        try:
            number = Decimal(str(value).strip())
        except (InvalidOperation, ValueError):
            raise ValueError('invalid decimal: %r' % (value,))
    else:
        raise ValueError('invalid decimal type')
    if not number.is_finite():
        raise ValueError('non-finite decimal')
    return number


def _to_wh(value, unit):
    number = _decimal(value)
    if number < 0:
        raise ValueError('negative energy value')
    factor = Decimal(1000) if unit == 'kwh' else Decimal(1000000)
    watts = number * factor
    if watts != watts.to_integral_value():
        raise ValueError('value is not a whole number of Wh')
    return int(watts)


def _parse_timestamp(value):
    if not isinstance(value, str):
        raise ValueError('timestamp must be a string')
    match = _TS_RE.fullmatch(value.strip())
    if not match:
        raise ValueError('invalid timestamp: ' + value)
    year, month, day, hour, minute = (int(match.group(i)) for i in range(1, 6))
    second = int(match.group(6)) if match.group(6) is not None else 0
    try:
        datetime(year, month, day, hour, minute, second)
    except ValueError:
        raise ValueError('invalid calendar timestamp: ' + value)
    return '%04d-%02d-%02dT%02d:%02d:%02dZ' % (year, month, day, hour, minute, second)


def _parse_int(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError('invalid ' + label)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid ' + label)
    if number < low or number > high:
        raise ValueError(label + ' out of range')
    return number


def _clock(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-2]\d:[0-5]\d', value.strip()):
        raise ValueError('invalid clock time: %r' % (value,))
    text = value.strip()
    if int(text[:2]) > 23:
        raise ValueError('clock hour out of range')
    return text


def migrate_config(legacy):
    if not isinstance(legacy, dict):
        raise ValueError('legacy config must be a dict')
    unknown = set(legacy) - _ALLOWED_KEYS
    if unknown:
        raise ValueError('unknown legacy keys: %s' % sorted(unknown))
    for required in ('meter_id', 'unit', 'readings', 'thresholds', 'tariff'):
        if required not in legacy:
            raise ValueError('missing key: ' + required)
    meter_raw = legacy['meter_id']
    if not isinstance(meter_raw, str):
        raise ValueError('meter_id must be a string')
    meter_id = meter_raw.strip().upper()
    if not _METER_RE.fullmatch(meter_id):
        raise ValueError('invalid meter id: ' + meter_raw)
    unit_raw = legacy['unit']
    if not isinstance(unit_raw, str):
        raise ValueError('unit must be a string')
    unit = unit_raw.strip().lower()
    if unit not in ('kwh', 'mwh'):
        raise ValueError('invalid unit: ' + unit_raw)

    readings_raw = legacy['readings']
    if not isinstance(readings_raw, list) or not readings_raw:
        raise ValueError('readings must be a non-empty list')
    readings = []
    seen_ts = set()
    for item in readings_raw:
        if not isinstance(item, dict) or 'ts' not in item or 'val' not in item:
            raise ValueError('invalid reading record')
        ts = _parse_timestamp(item['ts'])
        if ts in seen_ts:
            raise ValueError('duplicate timestamp: ' + ts)
        seen_ts.add(ts)
        readings.append({'timestamp': ts, 'wh': _to_wh(item['val'], unit)})
    readings.sort(key=lambda row: row['timestamp'])

    thresholds_raw = legacy['thresholds']
    if not isinstance(thresholds_raw, dict):
        raise ValueError('thresholds must be a dict')
    if 'low' not in thresholds_raw or 'high' not in thresholds_raw:
        raise ValueError('thresholds require low and high')
    if set(thresholds_raw) - {'low', 'high'}:
        raise ValueError('unknown threshold keys')
    low = _to_wh(thresholds_raw['low'], unit)
    high = _to_wh(thresholds_raw['high'], unit)
    if low < 0 or high <= low:
        raise ValueError('thresholds must satisfy 0 <= low < high')

    tariff_raw = legacy['tariff']
    if not isinstance(tariff_raw, str):
        raise ValueError('tariff must be a string')
    mode = tariff_raw.strip().lower()
    if mode not in ('flat', 'tou'):
        raise ValueError('unknown tariff: ' + tariff_raw)
    periods_raw = legacy.get('periods')
    periods = []
    if mode == 'flat':
        if periods_raw not in (None, []):
            raise ValueError('flat tariff must not have periods')
    else:
        if not isinstance(periods_raw, list) or not periods_raw:
            raise ValueError('tou tariff requires non-empty periods')
        seen_starts = set()
        for period in periods_raw:
            if not isinstance(period, dict):
                raise ValueError('period must be a dict')
            if set(period) != {'start', 'end', 'rate_cents'}:
                raise ValueError('period requires start, end, rate_cents')
            start = _clock(period['start'])
            end = _clock(period['end'])
            rate = _parse_int(period['rate_cents'], 1, 100000, 'rate_cents')
            if start >= end:
                raise ValueError('period start must be before end')
            periods.append({'start': start, 'end': end, 'rate_cents': rate})
        periods.sort(key=lambda p: (p['start'], p['end']))
        for previous, current in zip(periods, periods[1:]):
            if previous['end'] > current['start']:
                raise ValueError('overlapping tariff periods')

    return {
        'schema_version': 2,
        'meter': {'id': meter_id, 'energy_unit': 'kwh'},
        'readings': readings,
        'thresholds_wh': {'low': low, 'high': high},
        'tariff': {'mode': mode, 'periods': periods},
    }
""",
        r"""
# Legacy energy meter config migrator is not implemented yet.

def migrate_config(legacy):
    raise NotImplementedError('meter config migration not implemented')
""",
        r"""
import unittest
from meter_config import migrate_config


class MeterConfigVisibleTests(unittest.TestCase):
    def test_basic_flat_config(self):
        legacy = {
            'meter_id': 'm-001',
            'unit': 'kwh',
            'readings': [
                {'ts': '2024-01-01T00:10', 'val': '1.5'},
                {'ts': '2024-01-01T00:00:00Z', 'val': 2},
            ],
            'thresholds': {'low': '0.5', 'high': 10},
            'tariff': 'flat',
        }
        self.assertEqual(
            migrate_config(legacy),
            {
                'schema_version': 2,
                'meter': {'id': 'M-001', 'energy_unit': 'kwh'},
                'readings': [
                    {'timestamp': '2024-01-01T00:00:00Z', 'wh': 2000},
                    {'timestamp': '2024-01-01T00:10:00Z', 'wh': 1500},
                ],
                'thresholds_wh': {'low': 500, 'high': 10000},
                'tariff': {'mode': 'flat', 'periods': []},
            },
        )

    def test_mwh_conversion(self):
        legacy = {
            'meter_id': 'M-002', 'unit': 'MWh',
            'readings': [{'ts': '2024-02-01T12:00', 'val': '0.0015'}],
            'thresholds': {'low': 0, 'high': '1'},
            'tariff': 'flat',
        }
        result = migrate_config(legacy)
        self.assertEqual(result['readings'][0]['wh'], 1500)
        self.assertEqual(result['thresholds_wh'], {'low': 0, 'high': 1000000})

    def test_bad_threshold_order_rejected(self):
        legacy = {
            'meter_id': 'M-002', 'unit': 'kwh',
            'readings': [{'ts': '2024-02-01T12:00', 'val': 1}],
            'thresholds': {'low': 10, 'high': 5},
            'tariff': 'flat',
        }
        with self.assertRaises(ValueError):
            migrate_config(legacy)
""",
        r"""
import unittest
from meter_config import migrate_config


class MeterConfigHiddenTests(unittest.TestCase):
    def base(self, **updates):
        data = {
            'meter_id': 'M-010', 'unit': 'kwh',
            'readings': [{'ts': '2024-01-01T00:00', 'val': '1.234'}],
            'thresholds': {'low': '0', 'high': '10'},
            'tariff': 'flat',
        }
        data.update(updates)
        return data

    def test_fractional_wh_and_negative_rejected(self):
        with self.assertRaises(ValueError):
            migrate_config(self.base(readings=[{'ts': '2024-01-01T00:00', 'val': '0.0001'}]))
        with self.assertRaises(ValueError):
            migrate_config(self.base(thresholds={'low': '-1', 'high': '2'}))
        with self.assertRaises(ValueError):
            migrate_config(self.base(readings=[{'ts': '2024-01-01T00:00', 'val': True}]))

    def test_timestamp_validation_and_duplicates(self):
        result = migrate_config(self.base(readings=[
            {'ts': '2024-03-01T08:30:15', 'val': 1},
            {'ts': '2024-03-01T08:30', 'val': 2},
        ]))
        self.assertEqual(
            [r['timestamp'] for r in result['readings']],
            ['2024-03-01T08:30:00Z', '2024-03-01T08:30:15Z'],
        )
        with self.assertRaises(ValueError):
            migrate_config(self.base(readings=[
                {'ts': '2024-03-01T08:30Z', 'val': 1},
                {'ts': '2024-03-01T08:30:00', 'val': 2},
            ]))
        for ts in ('2024-02-30T00:00', '2024-01-01 00:00', '2024-01-01T00:00+01:00'):
            with self.subTest(ts=ts):
                with self.assertRaises(ValueError):
                    migrate_config(self.base(readings=[{'ts': ts, 'val': 1}]))

    def test_tou_periods_sort_overlap_and_bounds(self):
        data = self.base(
            tariff='tou',
            periods=[
                {'start': '18:00', 'end': '22:00', 'rate_cents': '20'},
                {'start': '06:00', 'end': '18:00', 'rate_cents': 10},
            ],
        )
        result = migrate_config(data)
        self.assertEqual(
            [p['start'] for p in result['tariff']['periods']],
            ['06:00', '18:00'],
        )
        overlap = self.base(
            tariff='tou',
            periods=[
                {'start': '06:00', 'end': '18:00', 'rate_cents': 10},
                {'start': '17:00', 'end': '22:00', 'rate_cents': 20},
            ],
        )
        with self.assertRaises(ValueError):
            migrate_config(overlap)
        bad_rate = self.base(
            tariff='tou',
            periods=[{'start': '06:00', 'end': '18:00', 'rate_cents': 0}],
        )
        with self.assertRaises(ValueError):
            migrate_config(bad_rate)
        with self.assertRaises(ValueError):
            migrate_config(self.base(tariff='flat', periods=[{'start': '06:00', 'end': '18:00', 'rate_cents': 1}]))

    def test_unknown_keys_and_empty_readings(self):
        with self.assertRaises(ValueError):
            migrate_config(self.base(extra=1))
        with self.assertRaises(ValueError):
            migrate_config(self.base(readings=[]))
        with self.assertRaises(ValueError):
            migrate_config(self.base(unit='w'))
        with self.assertRaises(ValueError):
            migrate_config(self.base(tariff='tiered'))
""",
    )

    # -------------------------------------------------------------
    # B migration-07 factory: machine state code migration + durations
    # -------------------------------------------------------------
    add_task(
        'B', 5, 'machine_states',
        'Migrate legacy factory machine state logs into per-machine summaries',
        r"""
A factory is migrating numeric machine-state event logs in `machine_states.py`.
Implement `migrate_state_log(events, window_end)` returning per-machine
summaries.

`window_end` is a timestamp string strictly `YYYY-MM-DDTHH:MM:SS` (no timezone
suffix) representing a valid calendar time. Events after `window_end` are
invalid.

`events` is a list of dicts requiring keys `machine`, `code`, `at` (extra keys
are ignored):
- `machine`: strip and uppercase; must match `[A-Z0-9][A-Z0-9-]{0,11}`.
- `code`: int or digit string mapping legacy numeric codes:
  `0` -> `idle`, `1` -> `running`, `2` -> `blocked`, `3` -> `fault`,
  `9` -> `maintenance`. Booleans and unknown codes raise `ValueError`.
- `at`: timestamp strictly `YYYY-MM-DDTHH:MM:SS`, valid calendar time, and
  must be <= `window_end`. Duplicate timestamps for the same machine raise
  `ValueError`.

For each machine, sort its events by timestamp and accumulate seconds spent
in each state from each event until the next event (or `window_end` for the
last event). Timestamps have whole-second precision, so durations are ints.
`current` is the state of the last event. `fault_count` is the number of
events whose state is `fault`. `durations_seconds` must contain all five state
names as keys, initialized to 0.

Return:
```
{
  "machines": {
    "<normalized machine>": {
      "current": "<state>",
      "durations_seconds": {
        "idle": int, "running": int, "blocked": int,
        "fault": int, "maintenance": int
      },
      "fault_count": int
    }
  }
}
```
Machines with no events are omitted. Empty events returns `{"machines": {}}`.
Malformed input raises `ValueError`.
""",
        'machine_states.py',
        r"""
import re
from datetime import datetime

_CODES = {0: 'idle', 1: 'running', 2: 'blocked', 3: 'fault', 9: 'maintenance'}
_STATES = ['idle', 'running', 'blocked', 'fault', 'maintenance']
_MACHINE_RE = re.compile(r'[A-Z0-9][A-Z0-9-]{0,11}')
_TS_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})')


def _parse_ts(value):
    if not isinstance(value, str):
        raise ValueError('timestamp must be a string')
    match = _TS_RE.fullmatch(value.strip())
    if not match:
        raise ValueError('invalid timestamp: ' + value)
    parts = [int(part) for part in match.groups()]
    try:
        return datetime(*parts)
    except ValueError:
        raise ValueError('invalid timestamp: ' + value)


def _parse_code(value):
    if isinstance(value, bool):
        raise ValueError('invalid state code')
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid state code')
    if number not in _CODES:
        raise ValueError('unknown state code: %r' % (value,))
    return _CODES[number]


def migrate_state_log(events, window_end):
    end_time = _parse_ts(window_end)
    if not isinstance(events, list):
        raise ValueError('events must be a list')
    per_machine = {}
    for event in events:
        if not isinstance(event, dict):
            raise ValueError('event must be a dict')
        for key in ('machine', 'code', 'at'):
            if key not in event:
                raise ValueError('missing event key: ' + key)
        machine_raw = event['machine']
        if not isinstance(machine_raw, str):
            raise ValueError('machine must be a string')
        machine = machine_raw.strip().upper()
        if not _MACHINE_RE.fullmatch(machine):
            raise ValueError('invalid machine: ' + machine_raw)
        state = _parse_code(event['code'])
        timestamp = _parse_ts(event['at'])
        if timestamp > end_time:
            raise ValueError('event after window_end')
        records = per_machine.setdefault(machine, [])
        if any(existing[0] == timestamp for existing in records):
            raise ValueError('duplicate timestamp for machine ' + machine)
        records.append((timestamp, state))
    machines = {}
    for machine, records in per_machine.items():
        records.sort(key=lambda item: item[0])
        durations = {state: 0 for state in _STATES}
        for index, (timestamp, state) in enumerate(records):
            next_time = records[index + 1][0] if index + 1 < len(records) else end_time
            durations[state] += int((next_time - timestamp).total_seconds())
        machines[machine] = {
            'current': records[-1][1],
            'durations_seconds': durations,
            'fault_count': sum(1 for _, state in records if state == 'fault'),
        }
    return {'machines': machines}
""",
        r"""
# Legacy factory machine state migrator is not implemented yet.

def migrate_state_log(events, window_end):
    raise NotImplementedError('machine state migration not implemented')
""",
        r"""
import unittest
from machine_states import migrate_state_log


class MachineStatesVisibleTests(unittest.TestCase):
    def test_basic_durations(self):
        events = [
            {'machine': 'm-1', 'code': 0, 'at': '2024-05-01T08:00:00'},
            {'machine': 'M-1', 'code': '1', 'at': '2024-05-01T08:10:00'},
            {'machine': 'M-2', 'code': 3, 'at': '2024-05-01T08:05:00'},
        ]
        result = migrate_state_log(events, '2024-05-01T08:30:00')
        self.assertEqual(result['machines']['M-1']['durations_seconds']['idle'], 600)
        self.assertEqual(result['machines']['M-1']['durations_seconds']['running'], 1200)
        self.assertEqual(result['machines']['M-1']['current'], 'running')
        self.assertEqual(result['machines']['M-2']['fault_count'], 1)
        self.assertEqual(
            result['machines']['M-2']['durations_seconds'],
            {'idle': 0, 'running': 0, 'blocked': 0, 'fault': 1500, 'maintenance': 0},
        )

    def test_unknown_code_rejected(self):
        with self.assertRaises(ValueError):
            migrate_state_log(
                [{'machine': 'M1', 'code': 7, 'at': '2024-05-01T08:00:00'}],
                '2024-05-01T09:00:00',
            )

    def test_event_after_window_rejected(self):
        with self.assertRaises(ValueError):
            migrate_state_log(
                [{'machine': 'M1', 'code': 0, 'at': '2024-05-01T09:00:01'}],
                '2024-05-01T09:00:00',
            )
""",
        r"""
import unittest
from machine_states import migrate_state_log


class MachineStatesHiddenTests(unittest.TestCase):
    def test_interleaved_unsorted_and_multiple_faults(self):
        events = [
            {'machine': 'press-2', 'code': 1, 'at': '2024-06-01T10:00:00'},
            {'machine': 'PRESS-1', 'code': 9, 'at': '2024-06-01T09:00:00'},
            {'machine': 'press-2', 'code': 3, 'at': '2024-06-01T10:05:00'},
            {'machine': 'press-2', 'code': 3, 'at': '2024-06-01T10:07:00'},
            {'machine': 'press-1', 'code': 0, 'at': '2024-06-01T09:30:00'},
        ]
        result = migrate_state_log(events, '2024-06-01T11:00:00')
        press2 = result['machines']['PRESS-2']
        self.assertEqual(press2['durations_seconds']['running'], 300)
        self.assertEqual(press2['durations_seconds']['fault'], 3300)
        self.assertEqual(press2['fault_count'], 2)
        self.assertEqual(press2['current'], 'fault')
        press1 = result['machines']['PRESS-1']
        self.assertEqual(press1['durations_seconds']['maintenance'], 1800)
        self.assertEqual(press1['durations_seconds']['idle'], 5400)

    def test_duplicate_timestamp_and_invalid_inputs(self):
        with self.assertRaises(ValueError):
            migrate_state_log([
                {'machine': 'M1', 'code': 0, 'at': '2024-06-01T10:00:00'},
                {'machine': 'm1', 'code': 1, 'at': '2024-06-01T10:00:00'},
            ], '2024-06-01T11:00:00')
        for event in (
            {'machine': 'M1', 'code': True, 'at': '2024-06-01T10:00:00'},
            {'machine': 'M1', 'code': 0, 'at': '2024-06-01T10:00:00Z'},
            {'machine': 'bad machine', 'code': 0, 'at': '2024-06-01T10:00:00'},
            {'machine': 'M1', 'code': 0, 'at': '2024-02-30T10:00:00'},
        ):
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    migrate_state_log([event], '2024-06-01T11:00:00')

    def test_empty_and_event_at_window_end(self):
        self.assertEqual(migrate_state_log([], '2024-06-01T11:00:00'), {'machines': {}})
        result = migrate_state_log(
            [{'machine': 'M1', 'code': 2, 'at': '2024-06-01T11:00:00'}],
            '2024-06-01T11:00:00',
        )
        self.assertEqual(result['machines']['M1']['current'], 'blocked')
        self.assertEqual(sum(result['machines']['M1']['durations_seconds'].values()), 0)

    def test_missing_event_key(self):
        with self.assertRaises(ValueError):
            migrate_state_log([{'machine': 'M1', 'code': 0}], '2024-06-01T11:00:00')
        with self.assertRaises(ValueError):
            migrate_state_log([], 'not-a-timestamp')
""",
    )

    # -------------------------------------------------------------
    # B migration-08 school: grade scale conversion to GPA
    # -------------------------------------------------------------
    add_task(
        'B', 6, 'grade_migration',
        'Migrate legacy school grade records to percent, letter, and GPA',
        r"""
A school is migrating legacy gradebook records in `grade_migrate.py`.
Implement `convert_grades(records)` producing normalized grade records.

Each input record is a dict requiring keys `student_id`, `course`, `grade`
(extra keys ignored):
- `student_id`: strip and uppercase; must match `[A-Z0-9_-]{1,16}`.
- `course`: strip and uppercase; must match `[A-Z]{2,4}\d{3}`.
- `grade`: if `None` or a string that is empty after stripping, skip the
  record entirely. Otherwise must be a string and one of:
  - A numeric percentage: ASCII digits with optional decimal part and optional
    trailing `%` (e.g. `92`, `87.5%`, `100`). Raw value must be 0..100.
    Round to one decimal place using ROUND_HALF_UP (for example `92.95` ->
    `93.0`), then derive letter and GPA from the rounded percentage.
  - A letter grade (case-insensitive): `A`, `A-`, `B+`, `B`, `B-`, `C+`, `C`,
    `C-`, `D+`, `D`, `D-`, `F`. For letter input, output `percent` is `None`
    and `gpa` comes from the mapping below.

Letter thresholds (rounded percent >= threshold) and GPA values:
- A: 93, 4.0
- A-: 90, 3.7
- B+: 87, 3.3
- B: 83, 3.0
- B-: 80, 2.7
- C+: 77, 2.3
- C: 73, 2.0
- C-: 70, 1.7
- D+: 67, 1.3
- D: 63, 1.0
- D-: 60, 0.7
- F: below 60, 0.0

Duplicate `(student_id, course)` pairs among non-skipped records raise
`ValueError`. Return records sorted by `(student_id, course)`, each dict with
keys `student_id`, `course`, `percent` (float rounded to 1 decimal or None),
`letter` (str), `gpa` (float). Invalid input raises `ValueError`.
""",
        'grade_migrate.py',
        r"""
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_STUDENT_RE = re.compile(r'[A-Z0-9_-]{1,16}')
_COURSE_RE = re.compile(r'[A-Z]{2,4}\d{3}')
_NUMERIC_RE = re.compile(r'(\d+(?:\.\d+)?)%?')
_SCALE = [
    ('A', Decimal('93'), 4.0),
    ('A-', Decimal('90'), 3.7),
    ('B+', Decimal('87'), 3.3),
    ('B', Decimal('83'), 3.0),
    ('B-', Decimal('80'), 2.7),
    ('C+', Decimal('77'), 2.3),
    ('C', Decimal('73'), 2.0),
    ('C-', Decimal('70'), 1.7),
    ('D+', Decimal('67'), 1.3),
    ('D', Decimal('63'), 1.0),
    ('D-', Decimal('60'), 0.7),
    ('F', Decimal('0'), 0.0),
]
_GPA = {letter: gpa for letter, _, gpa in _SCALE}


def _grade_from_percent(percent):
    for letter, threshold, gpa in _SCALE:
        if percent >= threshold:
            return letter, gpa
    return 'F', 0.0


def convert_grades(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    output = []
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('student_id', 'course', 'grade'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        student_raw = record['student_id']
        course_raw = record['course']
        if not isinstance(student_raw, str) or not isinstance(course_raw, str):
            raise ValueError('student_id and course must be strings')
        student = student_raw.strip().upper()
        course = course_raw.strip().upper()
        if not _STUDENT_RE.fullmatch(student):
            raise ValueError('invalid student_id: ' + student_raw)
        if not _COURSE_RE.fullmatch(course):
            raise ValueError('invalid course: ' + course_raw)
        raw_grade = record['grade']
        if raw_grade is None:
            continue
        if not isinstance(raw_grade, str):
            raise ValueError('grade must be a string or None')
        grade_text = raw_grade.strip()
        if not grade_text:
            continue
        numeric = _NUMERIC_RE.fullmatch(grade_text)
        if numeric:
            try:
                raw_percent = Decimal(numeric.group(1))
            except InvalidOperation:
                raise ValueError('invalid numeric grade')
            if raw_percent < 0 or raw_percent > 100:
                raise ValueError('percent out of range')
            rounded = raw_percent.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
            letter, gpa = _grade_from_percent(rounded)
            percent = float(rounded)
        else:
            letter = grade_text.upper()
            if letter not in _GPA:
                raise ValueError('invalid letter grade: ' + raw_grade)
            gpa = _GPA[letter]
            percent = None
        key = (student, course)
        if key in seen:
            raise ValueError('duplicate grade record for %s %s' % key)
        seen.add(key)
        output.append({
            'student_id': student,
            'course': course,
            'percent': percent,
            'letter': letter,
            'gpa': gpa,
        })
    output.sort(key=lambda row: (row['student_id'], row['course']))
    return output
""",
        r"""
# Legacy school grade migrator is not implemented yet.

def convert_grades(records):
    raise NotImplementedError('grade migration not implemented')
""",
        r"""
import unittest
from grade_migrate import convert_grades


class GradeMigrationVisibleTests(unittest.TestCase):
    def test_numeric_and_letter_grades(self):
        records = [
            {'student_id': 's2', 'course': 'MATH101', 'grade': '92'},
            {'student_id': 'S1', 'course': 'BIO101', 'grade': 'b+'},
            {'student_id': 'S1', 'course': 'CS101', 'grade': '87.5%'},
        ]
        self.assertEqual(
            convert_grades(records),
            [
                {'student_id': 'S1', 'course': 'BIO101', 'percent': None,
                 'letter': 'B+', 'gpa': 3.3},
                {'student_id': 'S1', 'course': 'CS101', 'percent': 87.5,
                 'letter': 'B+', 'gpa': 3.3},
                {'student_id': 'S2', 'course': 'MATH101', 'percent': 92.0,
                 'letter': 'A-', 'gpa': 3.7},
            ],
        )

    def test_skipped_empty_grade(self):
        records = [
            {'student_id': 'S1', 'course': 'MATH101', 'grade': ''},
            {'student_id': 'S1', 'course': 'MATH101', 'grade': ' 90 '},
        ]
        result = convert_grades(records)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['letter'], 'A-')

    def test_invalid_grade_rejected(self):
        with self.assertRaises(ValueError):
            convert_grades([{'student_id': 'S1', 'course': 'MATH101', 'grade': 'A+'}])
""",
        r"""
import unittest
from grade_migrate import convert_grades


class GradeMigrationHiddenTests(unittest.TestCase):
    def test_rounding_boundaries(self):
        cases = [
            ('92.95', 93.0, 'A', 4.0),
            ('59.95', 60.0, 'D-', 0.7),
            ('59.94', 59.9, 'F', 0.0),
            ('100', 100.0, 'A', 4.0),
            ('0', 0.0, 'F', 0.0),
            ('82.5', 82.5, 'B-', 2.7),
        ]
        for raw, percent, letter, gpa in cases:
            with self.subTest(raw=raw):
                row = convert_grades([{'student_id': 'S1', 'course': 'MATH101', 'grade': raw}])[0]
                self.assertEqual(row['percent'], percent)
                self.assertEqual(row['letter'], letter)
                self.assertEqual(row['gpa'], gpa)

    def test_letter_mapping_all_values(self):
        expected = {'A': 4.0, 'A-': 3.7, 'B+': 3.3, 'B': 3.0, 'B-': 2.7,
                    'C+': 2.3, 'C': 2.0, 'C-': 1.7, 'D+': 1.3, 'D': 1.0,
                    'D-': 0.7, 'F': 0.0}
        for index, (letter, gpa) in enumerate(expected.items()):
            row = convert_grades([
                {'student_id': 'S%d' % (index + 1), 'course': 'ART101', 'grade': letter.lower()}
            ])[0]
            self.assertIsNone(row['percent'])
            self.assertEqual(row['letter'], letter)
            self.assertEqual(row['gpa'], gpa)

    def test_duplicates_and_invalid_values(self):
        with self.assertRaises(ValueError):
            convert_grades([
                {'student_id': 's1', 'course': 'math101', 'grade': '90'},
                {'student_id': 'S1', 'course': 'MATH101', 'grade': '95'},
            ])
        for grade in ('101', '-1', '90..5', 'A+', 'E', '1e2'):
            with self.subTest(grade=grade):
                with self.assertRaises(ValueError):
                    convert_grades([{'student_id': 'S1', 'course': 'MATH101', 'grade': grade}])
        for sid, course in (('bad id', 'MATH101'), ('S1', 'MATH10'), ('S1', 'MATH1010')):
            with self.subTest(sid=sid, course=course):
                with self.assertRaises(ValueError):
                    convert_grades([{'student_id': sid, 'course': course, 'grade': '90'}])

    def test_none_skipped_and_sorting(self):
        records = [
            {'student_id': 'S2', 'course': 'MAT201', 'grade': None},
            {'student_id': 'S1', 'course': 'MAT201', 'grade': '  '},
            {'student_id': 'S2', 'course': 'BIO101', 'grade': '80'},
            {'student_id': 'S1', 'course': 'BIO101', 'grade': '80'},
        ]
        result = convert_grades(records)
        self.assertEqual(
            [(r['student_id'], r['course']) for r in result],
            [('S1', 'BIO101'), ('S2', 'BIO101')],
        )
""",
    )

    # -------------------------------------------------------------
    # B task3-migration-config banking: legacy INI-like config -> JSON
    # -------------------------------------------------------------
    add_task(
        'B', 7, 'bank_config',
        'Migrate legacy banking configuration sections to v2 JSON config',
        r"""
A bank is migrating a legacy sectioned configuration file in `bank_config.py`.
Implement `migrate_banking_config(text)` returning the canonical v2 dict.

Legacy format:
- Lines are processed after stripping surrounding whitespace. Blank lines and
  lines starting with `#` or `;` are comments. Inline comments are not
  stripped (everything after `=` is the value, trimmed).
- Section headers look like `[section]` (letters/digits/underscore); section
  names are case-insensitive and normalized lowercase. Allowed sections:
  `bank`, `accounts`, `notify`. Unknown section, duplicate section, or a key
  before any section raises `ValueError`.
- Key/value lines must contain `=`; split on the first `=`. Keys are trimmed
  and lowercased. Keys not allowed in the current section, malformed lines,
  and duplicate keys within a section raise `ValueError`.

Allowed keys and migration rules:
- `bank.name` (required): trimmed non-empty string.
- `bank.routing` (required): string of exactly 9 ASCII digits; keep leading
  zeros and output as string.
- `accounts.allow_overdraft` (optional, default False): boolean parsed
  case-insensitively from `yes/true/1` -> True and `no/false/0` -> False.
- `accounts.daily_limit` (required): currency amount with optional leading
  `$`, optional correctly grouped thousands commas, and optional 1-2 decimal
  digits (e.g. `$1,500.00`, `1500`, `0.5`). Parse exactly to integer cents,
  must be non-negative. Invalid grouping, more than 2 decimals, negatives, or
  other characters raise `ValueError`.
- `accounts.currency` (optional, default `USD`): exactly 3 ASCII letters,
  uppercased.
- `notify.email` (optional, default None): if present, trimmed value must
  match `^[^@\s]+@[^@\s]+$`.
- `notify.sms` (optional, default False): boolean parsed like
  `accounts.allow_overdraft`.

Required keys are `bank.name`, `bank.routing`, and `accounts.daily_limit`;
missing required keys or sections raise `ValueError`.

Output:
```
{
  "schema_version": 2,
  "bank": {"name": str, "routing_number": str},
  "accounts": {
    "allow_overdraft": bool,
    "daily_limit_cents": int,
    "currency": str
  },
  "notifications": {"email": str | None, "sms": bool}
}
```
""",
        'bank_config.py',
        r"""
import re

_SECTIONS = {'bank', 'accounts', 'notify'}
_ALLOWED = {
    'bank': {'name', 'routing'},
    'accounts': {'allow_overdraft', 'daily_limit', 'currency'},
    'notify': {'email', 'sms'},
}
_MONEY_RE = re.compile(r'\$?((?:\d{1,3}(?:,\d{3})*)|\d+)(?:\.(\d{1,2}))?')


def _parse_bool(raw):
    value = raw.strip().lower()
    if value in ('yes', 'true', '1'):
        return True
    if value in ('no', 'false', '0'):
        return False
    raise ValueError('invalid boolean: ' + raw)


def _parse_money(raw):
    text = raw.strip()
    match = _MONEY_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid money amount: ' + raw)
    whole = match.group(1).replace(',', '')
    frac = match.group(2) or ''
    cents = int(whole) * 100 + int(frac.ljust(2, '0') or '0')
    if cents < 0:
        raise ValueError('negative amount')
    return cents


def migrate_banking_config(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    values = {}
    sections_seen = set()
    current = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or line.startswith(';'):
            continue
        header = re.fullmatch(r'\[([A-Za-z0-9_]+)\]', line)
        if header:
            name = header.group(1).lower()
            if name not in _SECTIONS:
                raise ValueError('unknown section: ' + name)
            if name in sections_seen:
                raise ValueError('duplicate section: ' + name)
            sections_seen.add(name)
            current = name
            continue
        if current is None:
            raise ValueError('key before section')
        if '=' not in line:
            raise ValueError('malformed line: ' + line)
        key_raw, value_raw = line.split('=', 1)
        key = key_raw.strip().lower()
        value = value_raw.strip()
        if key not in _ALLOWED[current]:
            raise ValueError('unknown key %s in section %s' % (key, current))
        if (current, key) in values:
            raise ValueError('duplicate key: %s.%s' % (current, key))
        values[(current, key)] = value

    if ('bank', 'name') not in values or ('bank', 'routing') not in values:
        raise ValueError('missing required bank fields')
    if ('accounts', 'daily_limit') not in values:
        raise ValueError('missing accounts.daily_limit')
    name = values[('bank', 'name')]
    if not name:
        raise ValueError('empty bank name')
    routing = values[('bank', 'routing')]
    if not re.fullmatch(r'\d{9}', routing):
        raise ValueError('invalid routing number')
    allow_overdraft = _parse_bool(values.get(('accounts', 'allow_overdraft'), 'no'))
    daily_limit_cents = _parse_money(values[('accounts', 'daily_limit')])
    currency_raw = values.get(('accounts', 'currency'), 'USD')
    if not re.fullmatch(r'[A-Za-z]{3}', currency_raw):
        raise ValueError('invalid currency')
    currency = currency_raw.upper()
    email = values.get(('notify', 'email'))
    if email is not None and not re.fullmatch(r'[^@\s]+@[^@\s]+', email):
        raise ValueError('invalid email')
    sms = _parse_bool(values.get(('notify', 'sms'), 'no'))
    return {
        'schema_version': 2,
        'bank': {'name': name, 'routing_number': routing},
        'accounts': {
            'allow_overdraft': allow_overdraft,
            'daily_limit_cents': daily_limit_cents,
            'currency': currency,
        },
        'notifications': {'email': email, 'sms': sms},
    }
""",
        r"""
# Legacy banking configuration migrator is not implemented yet.

def migrate_banking_config(text):
    raise NotImplementedError('banking config migration not implemented')
""",
        r"""
import unittest
from bank_config import migrate_banking_config


class BankConfigVisibleTests(unittest.TestCase):
    def test_basic_configuration(self):
        text = (
            "# legacy settings\n"
            "[Bank]\n"
            "name = First National\n"
            "routing = 021000021\n"
            "[accounts]\n"
            "allow_overdraft = yes\n"
            "daily_limit = $1,500.00\n"
            "[notify]\n"
            "email = ops@example.com\n"
        )
        self.assertEqual(
            migrate_banking_config(text),
            {
                'schema_version': 2,
                'bank': {'name': 'First National', 'routing_number': '021000021'},
                'accounts': {
                    'allow_overdraft': True,
                    'daily_limit_cents': 150000,
                    'currency': 'USD',
                },
                'notifications': {'email': 'ops@example.com', 'sms': False},
            },
        )

    def test_invalid_routing_rejected(self):
        text = "[bank]\nname = X\nrouting = 12345\n[accounts]\ndaily_limit = 10\n"
        with self.assertRaises(ValueError):
            migrate_banking_config(text)

    def test_missing_required_rejected(self):
        text = "[bank]\nname = X\n[accounts]\ndaily_limit = 10\n"
        with self.assertRaises(ValueError):
            migrate_banking_config(text)
""",
        r"""
import unittest
from bank_config import migrate_banking_config


class BankConfigHiddenTests(unittest.TestCase):
    def base(self, extra=''):
        return (
            "[bank]\nname = Bank\nrouting = 000123456\n"
            "[accounts]\ndaily_limit = 0.5\n" + extra
        )

    def test_defaults_currency_and_money_variants(self):
        result = migrate_banking_config(
            "[bank]\nname = Bank\nrouting = 000123456\n"
            "[accounts]\ndaily_limit = $1,234,567.8\ncurrency = eur\n"
            "[notify]\nsms = 1\n"
        )
        self.assertEqual(result['bank']['routing_number'], '000123456')
        self.assertEqual(result['accounts']['daily_limit_cents'], 123456780)
        self.assertEqual(result['accounts']['currency'], 'EUR')
        self.assertTrue(result['notifications']['sms'])
        self.assertIsNone(result['notifications']['email'])

    def test_bad_money_rejected(self):
        for amount in ('1,23', '1.234', '-5', '1,0000', 'abc', ''):
            with self.subTest(amount=amount):
                text = "[bank]\nname = B\nrouting = 123456789\n[accounts]\ndaily_limit = %s\n" % amount
                with self.assertRaises(ValueError):
                    migrate_banking_config(text)

    def test_duplicates_unknown_keys_and_sections(self):
        cases = [
            "[bank]\nname = B\nrouting = 123456789\n[accounts]\ndaily_limit = 1\ndaily_limit = 2\n",
            "[bank]\nname = B\nrouting = 123456789\n[accounts]\ndaily_limit = 1\nunknown = x\n",
            "[bank]\nname = B\nrouting = 123456789\n[other]\nx = 1\n",
            "[bank]\nname = B\nrouting = 123456789\n[bank]\nx = 1\n",
            "name = before section\n",
            "[bank]\nname = B\nrouting = 123456789\n[accounts]\ndaily_limit = 1\nallow_overdraft = maybe\n",
            "[bank]\nname = B\nrouting = 123456789\n[accounts]\ndaily_limit = 1\n[notify]\nemail = bad email\n",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    migrate_banking_config(text)

    def test_comments_case_insensitive_keys_and_inline_text(self):
        text = (
            "; comment\n"
            "[BANK]\n"
            "NAME = First # National\n"
            "Routing = 021000021\n"
            "[Accounts]\n"
            "Daily_Limit = 0\n"
            "Allow_Overdraft = 0\n"
        )
        result = migrate_banking_config(text)
        self.assertEqual(result['bank']['name'], 'First # National')
        self.assertEqual(result['accounts']['daily_limit_cents'], 0)
        self.assertFalse(result['accounts']['allow_overdraft'])
""",
    )


# =====================================================================
# BANK C
# =====================================================================

def bank_c():
    # -------------------------------------------------------------
    # C migration-02 logistics: pipe manifest -> canonical shipment records
    # -------------------------------------------------------------
    add_task(
        'C', 0, 'shipment_manifest',
        'Migrate legacy logistics shipment manifests to canonical records',
        r"""
A logistics operator is migrating pipe-delimited shipment manifests in
`shipment_manifest.py`. Implement `migrate_manifest(text)` returning a list
of canonical shipment dicts.

Line handling:
- Split on newlines; ignore blank lines and lines whose stripped text starts
  with `#`.
- Each data line has exactly 7 `|`-separated fields:
  `shipment_id | origin | destination | weight | weight_unit | pieces | priority`.
  Strip every field.

Field rules:
- `shipment_id`: strip and uppercase; must match `SHP-\d{6}`. Duplicate ids
  raise `ValueError`.
- `origin`, `destination`: uppercase; each must match `[A-Z]{3}`. Origin and
  destination must differ.
- `weight`: positive finite decimal (string permitted). `weight_unit` is
  case-insensitive `kg` or `lb`.
  - For `kg`, convert to grams as `weight * 1000`; the result must be a whole
    number of grams (at most 3 fractional kg digits).
  - For `lb`, convert with exact factor `1 lb = 453.59237 g` and round to the
    nearest integer gram using ROUND_HALF_UP.
  - Converted weight must be an integer > 0 and <= 100000000 grams.
- `pieces`: ASCII digits, integer 1..10000.
- `priority`: case-insensitive mapping `STD` -> `standard`, `EXP` -> `express`,
  `FRT` -> `freight`; unknown values raise `ValueError`.

Return records in input order with keys `shipment_id`, `origin`,
`destination`, `weight_grams` (int), `pieces` (int), `priority` (str).
Malformed input raises `ValueError`.
""",
        'shipment_manifest.py',
        r"""
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_ID_RE = re.compile(r'SHP-\d{6}')
_CODE_RE = re.compile(r'[A-Z]{3}')
_DEC_RE = re.compile(r'\d+(?:\.\d+)?')
_PRIORITY = {'STD': 'standard', 'EXP': 'express', 'FRT': 'freight'}


def migrate_manifest(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    output = []
    seen_ids = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 7:
            raise ValueError('expected 7 fields')
        ship_raw, origin_raw, dest_raw, weight_raw, unit_raw, pieces_raw, priority_raw = parts
        shipment_id = ship_raw.upper()
        if not _ID_RE.fullmatch(shipment_id):
            raise ValueError('invalid shipment id: ' + ship_raw)
        if shipment_id in seen_ids:
            raise ValueError('duplicate shipment id: ' + shipment_id)
        seen_ids.add(shipment_id)
        origin = origin_raw.upper()
        destination = dest_raw.upper()
        if not _CODE_RE.fullmatch(origin) or not _CODE_RE.fullmatch(destination):
            raise ValueError('invalid location code')
        if origin == destination:
            raise ValueError('origin and destination must differ')
        if not _DEC_RE.fullmatch(weight_raw):
            raise ValueError('invalid weight: ' + weight_raw)
        try:
            weight = Decimal(weight_raw)
        except InvalidOperation:
            raise ValueError('invalid weight')
        if weight <= 0:
            raise ValueError('weight must be positive')
        unit = unit_raw.lower()
        if unit == 'kg':
            grams_decimal = weight * Decimal(1000)
            if grams_decimal != grams_decimal.to_integral_value():
                raise ValueError('kg weight must be whole grams')
            grams = int(grams_decimal)
        elif unit == 'lb':
            grams = int((weight * Decimal('453.59237')).quantize(
                Decimal('1'), rounding=ROUND_HALF_UP))
        else:
            raise ValueError('invalid weight unit: ' + unit_raw)
        if grams <= 0 or grams > 100000000:
            raise ValueError('weight out of range')
        if not re.fullmatch(r'\d+', pieces_raw):
            raise ValueError('invalid pieces: ' + pieces_raw)
        pieces = int(pieces_raw)
        if pieces < 1 or pieces > 10000:
            raise ValueError('pieces out of range')
        priority_key = priority_raw.upper()
        if priority_key not in _PRIORITY:
            raise ValueError('invalid priority: ' + priority_raw)
        output.append({
            'shipment_id': shipment_id,
            'origin': origin,
            'destination': destination,
            'weight_grams': grams,
            'pieces': pieces,
            'priority': _PRIORITY[priority_key],
        })
    return output
""",
        r"""
# Legacy logistics manifest migrator is not implemented yet.

def migrate_manifest(text):
    raise NotImplementedError('shipment manifest migration not implemented')
""",
        r"""
import unittest
from shipment_manifest import migrate_manifest


class ShipmentManifestVisibleTests(unittest.TestCase):
    def test_basic_conversion(self):
        text = (
            "# day shift\n"
            "shp-000001|fra|ams|1.25|kg|3|std\n"
            "SHP-000002|LAX|JFK|2|LB|10|EXP\n"
        )
        self.assertEqual(
            migrate_manifest(text),
            [
                {'shipment_id': 'SHP-000001', 'origin': 'FRA', 'destination': 'AMS',
                 'weight_grams': 1250, 'pieces': 3, 'priority': 'standard'},
                {'shipment_id': 'SHP-000002', 'origin': 'LAX', 'destination': 'JFK',
                 'weight_grams': 907, 'pieces': 10, 'priority': 'express'},
            ],
        )

    def test_duplicate_shipment_rejected(self):
        text = (
            "SHP-000001|FRA|AMS|1|kg|1|STD\n"
            "shp-000001|AMS|FRA|1|kg|1|STD\n"
        )
        with self.assertRaises(ValueError):
            migrate_manifest(text)

    def test_same_origin_destination_rejected(self):
        with self.assertRaises(ValueError):
            migrate_manifest("SHP-000001|FRA|fra|1|kg|1|STD\n")
""",
        r"""
import unittest
from shipment_manifest import migrate_manifest


class ShipmentManifestHiddenTests(unittest.TestCase):
    def test_lb_rounding_and_kg_precision(self):
        text = (
            "SHP-000001|AAA|BBB|0.5|lb|1|std\n"
            "SHP-000002|AAA|BBB|2.5|lb|1|std\n"
            "SHP-000003|AAA|BBB|1.234|KG|1|frt\n"
        )
        rows = migrate_manifest(text)
        self.assertEqual([r['weight_grams'] for r in rows], [227, 1134, 1234])
        self.assertEqual(rows[2]['priority'], 'freight')
        with self.assertRaises(ValueError):
            migrate_manifest("SHP-000001|AAA|BBB|1.2345|kg|1|STD\n")

    def test_invalid_fields_and_bounds(self):
        bad = [
            "SHP-000001|AAA|BBB|0|kg|1|STD\n",
            "SHP-000001|AAA|BBB|1|kg|0|STD\n",
            "SHP-000001|AAA|BBB|1|kg|10001|STD\n",
            "SHP-000001|AAA|BBB|1|stone|1|STD\n",
            "SHP-000001|AAA|BBB|1|kg|1|URGENT\n",
            "SHP-000001|AA|BBB|1|kg|1|STD\n",
            "SHP-000001|AAA|BBB|1|kg|1\n",
        ]
        for line in bad:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    migrate_manifest(line)

    def test_order_comments_and_empty(self):
        text = "\n  # header\nSHP-000002|AAA|BBB|1|kg|1|STD\nSHP-000001|AAA|CCC|1|kg|1|STD\n"
        rows = migrate_manifest(text)
        self.assertEqual([r['shipment_id'] for r in rows], ['SHP-000002', 'SHP-000001'])
        self.assertEqual(migrate_manifest(" # only comment\n"), [])
""",
    )

    # -------------------------------------------------------------
    # C migration-03 hospital: segment message parser with escapes
    # -------------------------------------------------------------
    add_task(
        'C', 1, 'hl7_segments',
        'Migrate legacy hospital patient segment messages to structured JSON',
        r"""
A hospital is migrating legacy pipe-segment patient messages in
`hl7_segments.py`. Implement `migrate_hl7(message)` returning one structured
patient dict.

Message parsing:
- Split on newline; remove a trailing `\r`; ignore lines that are empty after
  stripping whitespace.
- Fields are separated by `|`. Field values may use escape sequences:
  `\F\` -> `|`, `\S\` -> `^`, `\T\` -> `~`, `\E\` -> `\`.
  Split raw fields/components/repetitions BEFORE unescaping tokens, then
  unescape each token. Any backslash not forming one of these four valid
  sequences raises `ValueError`.
- The first segment must be `PAT`; exactly one `PAT` is allowed.
  Allowed segment types are `PAT`, `ADDR`, `NOTE`; anything else raises
  `ValueError`. At most one `ADDR` is allowed.

`PAT|patient_id|last^first^middle|YYYYMMDD|sex|phones` must have 6 fields:
- `patient_id`: strip and uppercase; must match `[A-Z0-9]{4,12}`.
- name has exactly 3 `^`-separated components. Unescape and strip each;
  last and first must be non-empty; empty middle becomes `None`.
- `YYYYMMDD`: 8 digits, real date, year 1900..2100; output `YYYY-MM-DD`.
- `sex`: case-insensitive `M` -> `male`, `F` -> `female`, `O` -> `other`,
  `U` -> `unknown`; anything else raises `ValueError`.
- `phones`: `~`-separated entries; unescape and strip each; ignore empty
  entries, de-duplicate preserving first-seen order, and require each phone
  to match `\+?[0-9][0-9-]{6,14}`. Empty field yields `[]`.

`ADDR|street^unit|city|state|zip` must have 5 fields:
- street/unit: exactly 2 `^` components; street non-empty; empty unit ->
  `None`.
- city non-empty after unescape/strip.
- state: strip and uppercase, exactly 2 ASCII letters.
- zip: `\d{5}` or `\d{5}-\d{4}`.

`NOTE|text` must have 2 fields; unescaped stripped text must be non-empty.
Collect notes in order.

Return:
```
{
  "patient_id": str,
  "name": {"last": str, "first": str, "middle": str | None},
  "birth_date": str,
  "sex": str,
  "phones": [str, ...],
  "address": {"line1": str, "line2": str | None, "city": str,
              "state": str, "zip": str} | None,
  "notes": [str, ...]
}
```
Malformed messages raise `ValueError`.
""",
        'hl7_segments.py',
        r"""
import re
from datetime import date

_ESCAPES = {'F': '|', 'S': '^', 'T': '~', 'E': '\\'}
_ID_RE = re.compile(r'[A-Z0-9]{4,12}')
_PHONE_RE = re.compile(r'\+?[0-9][0-9-]{6,14}')
_STATE_RE = re.compile(r'[A-Z]{2}')
_ZIP_RE = re.compile(r'\d{5}(?:-\d{4})?')
_SEX = {'M': 'male', 'F': 'female', 'O': 'other', 'U': 'unknown'}


def _unescape(text):
    out = []
    index = 0
    while index < len(text):
        char = text[index]
        if char == '\\':
            if (index + 2 < len(text) and text[index + 1] in _ESCAPES
                    and text[index + 2] == '\\'):
                out.append(_ESCAPES[text[index + 1]])
                index += 3
            else:
                raise ValueError('malformed escape sequence')
        else:
            out.append(char)
            index += 1
    return ''.join(out)


def migrate_hl7(message):
    if not isinstance(message, str):
        raise ValueError('message must be a string')
    lines = [raw.rstrip('\r') for raw in message.split('\n')]
    lines = [line for line in lines if line.strip()]
    if not lines:
        raise ValueError('empty message')
    patient = None
    address = None
    notes = []
    for index, line in enumerate(lines):
        parts = line.split('|')
        kind = parts[0].strip().upper()
        if index == 0 and kind != 'PAT':
            raise ValueError('PAT must be the first segment')
        if kind == 'PAT':
            if patient is not None:
                raise ValueError('duplicate PAT segment')
            if len(parts) != 6:
                raise ValueError('PAT requires 6 fields')
            patient_id = _unescape(parts[1]).strip().upper()
            if not _ID_RE.fullmatch(patient_id):
                raise ValueError('invalid patient id')
            name_parts = parts[2].split('^')
            if len(name_parts) != 3:
                raise ValueError('name requires 3 components')
            last, first, middle = (_unescape(p).strip() for p in name_parts)
            if not last or not first:
                raise ValueError('last and first name required')
            birth_raw = _unescape(parts[3]).strip()
            if not re.fullmatch(r'\d{8}', birth_raw):
                raise ValueError('invalid birth date format')
            year = int(birth_raw[:4])
            month = int(birth_raw[4:6])
            day = int(birth_raw[6:8])
            if year < 1900 or year > 2100:
                raise ValueError('birth year out of range')
            try:
                birth = date(year, month, day)
            except ValueError:
                raise ValueError('invalid birth date')
            sex_raw = _unescape(parts[4]).strip().upper()
            if sex_raw not in _SEX:
                raise ValueError('invalid sex code')
            phones = []
            seen_phones = set()
            for token in parts[5].split('~'):
                phone = _unescape(token).strip()
                if not phone:
                    continue
                if not _PHONE_RE.fullmatch(phone):
                    raise ValueError('invalid phone: ' + phone)
                if phone not in seen_phones:
                    seen_phones.add(phone)
                    phones.append(phone)
            patient = {
                'patient_id': patient_id,
                'name': {
                    'last': last,
                    'first': first,
                    'middle': middle or None,
                },
                'birth_date': birth.strftime('%Y-%m-%d'),
                'sex': _SEX[sex_raw],
                'phones': phones,
            }
        elif kind == 'ADDR':
            if address is not None:
                raise ValueError('duplicate ADDR segment')
            if len(parts) != 5:
                raise ValueError('ADDR requires 5 fields')
            street_parts = parts[1].split('^')
            if len(street_parts) != 2:
                raise ValueError('ADDR street requires 2 components')
            line1, line2 = (_unescape(p).strip() for p in street_parts)
            if not line1:
                raise ValueError('empty street')
            city = _unescape(parts[2]).strip()
            if not city:
                raise ValueError('empty city')
            state = _unescape(parts[3]).strip().upper()
            if not _STATE_RE.fullmatch(state):
                raise ValueError('invalid state')
            zip_code = _unescape(parts[4]).strip()
            if not _ZIP_RE.fullmatch(zip_code):
                raise ValueError('invalid zip')
            address = {
                'line1': line1,
                'line2': line2 or None,
                'city': city,
                'state': state,
                'zip': zip_code,
            }
        elif kind == 'NOTE':
            if len(parts) != 2:
                raise ValueError('NOTE requires 2 fields')
            text = _unescape(parts[1]).strip()
            if not text:
                raise ValueError('empty note')
            notes.append(text)
        else:
            raise ValueError('unknown segment: ' + kind)
    if patient is None:
        raise ValueError('missing PAT segment')
    patient['address'] = address
    patient['notes'] = notes
    return patient
""",
        r"""
# Legacy hospital segment parser is not implemented yet.

def migrate_hl7(message):
    raise NotImplementedError('hospital segment migration not implemented')
""",
        r"""
import unittest
from hl7_segments import migrate_hl7


class Hl7MigrationVisibleTests(unittest.TestCase):
    def test_basic_message(self):
        message = (
            "PAT|ab1234|Doe^Jane^M|19850412|f|555-0100~555-0199\n"
            "ADDR|12 Main St^Apt 4|Springfield|il|62704\n"
            "NOTE|Allergic to penicillin\n"
        )
        self.assertEqual(
            migrate_hl7(message),
            {
                'patient_id': 'AB1234',
                'name': {'last': 'Doe', 'first': 'Jane', 'middle': 'M'},
                'birth_date': '1985-04-12',
                'sex': 'female',
                'phones': ['555-0100', '555-0199'],
                'address': {'line1': '12 Main St', 'line2': 'Apt 4',
                            'city': 'Springfield', 'state': 'IL', 'zip': '62704'},
                'notes': ['Allergic to penicillin'],
            },
        )

    def test_missing_address_and_notes(self):
        message = "PAT|P0001|Smith^John^|20000102|M|\n"
        result = migrate_hl7(message)
        self.assertIsNone(result['address'])
        self.assertEqual(result['notes'], [])
        self.assertIsNone(result['name']['middle'])
        self.assertEqual(result['phones'], [])

    def test_invalid_birth_date_rejected(self):
        with self.assertRaises(ValueError):
            migrate_hl7("PAT|P0001|Smith^John^|20230229|M|555-0100\n")
""",
        r"""
import unittest
from hl7_segments import migrate_hl7


class Hl7MigrationHiddenTests(unittest.TestCase):
    def test_escapes_in_names_address_and_notes(self):
        message = (
            "PAT|P0001|Doe\\S\\Sr^Jane^|19700101|O|555-0100~555-0100~555-0101\n"
            "ADDR|1 Main\\T\\St^\\E\\Unit|Town|CA|90210-1234\n"
            "NOTE|Said \\F\\ hello\\S\\world\n"
            "NOTE|Second\n"
        )
        result = migrate_hl7(message)
        self.assertEqual(result['name']['last'], 'Doe^Sr')
        self.assertEqual(result['sex'], 'other')
        self.assertEqual(result['phones'], ['555-0100', '555-0101'])
        self.assertEqual(result['address']['line1'], '1 Main~St')
        self.assertEqual(result['address']['line2'], '\\Unit')
        self.assertEqual(result['address']['zip'], '90210-1234')
        self.assertEqual(result['notes'], ['Said | hello^world', 'Second'])

    def test_segment_order_and_duplicates(self):
        with self.assertRaises(ValueError):
            migrate_hl7("ADDR|1 Main^|Town|CA|90210\nPAT|P0001|A^B^|19700101|M|555-0100\n")
        with self.assertRaises(ValueError):
            migrate_hl7("PAT|P0001|A^B^|19700101|M|555-0100\nPAT|P0002|C^D^|19700101|M|555-0100\n")
        with self.assertRaises(ValueError):
            migrate_hl7("PAT|P0001|A^B^|19700101|M|555-0100\nADDR|1^|T|CA|90210\nADDR|2^|T|CA|90210\n")
        with self.assertRaises(ValueError):
            migrate_hl7("PAT|P0001|A^B^|19700101|M|555-0100\nOBX|1\n")

    def test_bad_escapes_fields_and_values(self):
        cases = [
            "PAT|P0001|A^B^|19700101|M|555-0100\nNOTE|bad \\Q\\ escape\n",
            "PAT|P0001|A^B|19700101|M|555-0100\n",
            "PAT|P0001|^B^|19700101|M|555-0100\n",
            "PAT|P0001|A^B^|19700101|X|555-0100\n",
            "PAT|P0001|A^B^|19700101|M|not-a-phone\n",
            "PAT|P0001|A^B^|19700101|M|555-0100\nADDR|1 Main^|Town|C1|90210\n",
            "PAT|P0001|A^B^|19700101|M|555-0100\nADDR|1 Main^|Town|CA|9021\n",
        ]
        for message in cases:
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    migrate_hl7(message)

    def test_blank_lines_and_missing_pat(self):
        result = migrate_hl7("\n\r\nPAT|P0001|A^B^|19700101|U|\r\n\n")
        self.assertEqual(result['sex'], 'unknown')
        with self.assertRaises(ValueError):
            migrate_hl7("NOTE|orphan\n")
        with self.assertRaises(ValueError):
            migrate_hl7("\n")
""",
    )

    # -------------------------------------------------------------
    # C migration-04 museum: fuzzy accession date span migration
    # -------------------------------------------------------------
    add_task(
        'C', 2, 'accession_dates',
        'Migrate legacy museum fuzzy accession dates to structured spans',
        r"""
A museum is migrating legacy accession records with free-text dates in
`accession_dates.py`. Implement `migrate_accession(records)` returning
canonical records.

Each input record is a dict requiring keys `accession`, `title`, `date_text`
(extra keys ignored):
- `accession`: strip and uppercase; must match `MUS-\d{4}-\d{3}`; duplicate
  accessions raise `ValueError`.
- `title`: collapse whitespace and strip; must be non-empty.
- `date_text`: collapse whitespace and strip; must be non-empty. Supported
  forms (keywords case-insensitive):
  - `undated` -> `start=None, end=None, precision="unknown", circa=False`
  - `circa YYYY` or `c. YYYY` (optional space after `c.`) -> `start=end=YYYY`,
    `precision="year"`, `circa=True`
  - `YYYY` -> `start=end=YYYY`, `precision="year"`, `circa=False`
  - `YYYY-YYYY` (optional spaces around `-`) -> `start,end`, must have
    `start <= end`, `precision="range"`, `circa=False`
  - `YYYYs` -> decade: year must end in `0`; `start=YYYY`, `end=YYYY+9`,
    `precision="decade"`, `circa=False`
  - `Nth century` -> `N` from 1..21 and the ordinal suffix must be correct
    (`1st`, `2nd`, `3rd`, `4th`, `11th`, `12th`, `13th`, `21st`, ...);
    `start=(N-1)*100`, `end=N*100-1`, `precision="century"`, `circa=False`
  - `before YYYY` -> `start=None, end=YYYY-1`, `precision="before"`, `circa=False`
  - `after YYYY` -> `start=YYYY+1, end=None`, `precision="after"`, `circa=False`
  All explicit years must be 1000..2100; for `after`, year must be <= 2099.
  Any other form raises `ValueError`.

Return records sorted by `accession`, each:
`{"accession": str, "title": str, "date": {"start": int|None,
"end": int|None, "precision": str, "circa": bool}}`.
""",
        'accession_dates.py',
        r"""
import re

_ACC_RE = re.compile(r'MUS-\d{4}-\d{3}')


def _year(text):
    if not re.fullmatch(r'\d{4}', text):
        raise ValueError('invalid year: ' + text)
    value = int(text)
    if value < 1000 or value > 2100:
        raise ValueError('year out of range: ' + text)
    return value


def _ordinal_suffix(number):
    if 11 <= number % 100 <= 13:
        return 'th'
    return {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')


def _parse_date_text(text):
    raw = ' '.join(text.split())
    lowered = raw.lower()
    if lowered == 'undated':
        return {'start': None, 'end': None, 'precision': 'unknown', 'circa': False}
    match = re.fullmatch(r'(?:circa|c\.)\s*(\d{4})', raw, re.I)
    if match:
        year = _year(match.group(1))
        return {'start': year, 'end': year, 'precision': 'year', 'circa': True}
    match = re.fullmatch(r'(\d{4})', raw)
    if match:
        year = _year(match.group(1))
        return {'start': year, 'end': year, 'precision': 'year', 'circa': False}
    match = re.fullmatch(r'(\d{4})\s*-\s*(\d{4})', raw)
    if match:
        start = _year(match.group(1))
        end = _year(match.group(2))
        if start > end:
            raise ValueError('range start after end')
        return {'start': start, 'end': end, 'precision': 'range', 'circa': False}
    match = re.fullmatch(r'(\d{4})s', raw, re.I)
    if match:
        year = _year(match.group(1))
        if year % 10 != 0:
            raise ValueError('decade must end in 0')
        if year + 9 > 2100:
            raise ValueError('decade out of range')
        return {'start': year, 'end': year + 9, 'precision': 'decade', 'circa': False}
    match = re.fullmatch(r'(\d{1,2})(st|nd|rd|th)\s+century', raw, re.I)
    if match:
        number = int(match.group(1))
        suffix = match.group(2).lower()
        if number < 1 or number > 21:
            raise ValueError('century out of range')
        if suffix != _ordinal_suffix(number):
            raise ValueError('bad ordinal suffix')
        return {
            'start': (number - 1) * 100,
            'end': number * 100 - 1,
            'precision': 'century',
            'circa': False,
        }
    match = re.fullmatch(r'before\s+(\d{4})', raw, re.I)
    if match:
        year = _year(match.group(1))
        return {'start': None, 'end': year - 1, 'precision': 'before', 'circa': False}
    match = re.fullmatch(r'after\s+(\d{4})', raw, re.I)
    if match:
        year = _year(match.group(1))
        if year > 2099:
            raise ValueError('after year out of range')
        return {'start': year + 1, 'end': None, 'precision': 'after', 'circa': False}
    raise ValueError('unsupported date text: ' + text)


def migrate_accession(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    output = []
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('accession', 'title', 'date_text'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        accession_raw = record['accession']
        title_raw = record['title']
        date_raw = record['date_text']
        if not all(isinstance(v, str) for v in (accession_raw, title_raw, date_raw)):
            raise ValueError('accession, title and date_text must be strings')
        accession = accession_raw.strip().upper()
        if not _ACC_RE.fullmatch(accession):
            raise ValueError('invalid accession: ' + accession_raw)
        if accession in seen:
            raise ValueError('duplicate accession: ' + accession)
        seen.add(accession)
        title = ' '.join(title_raw.split())
        if not title:
            raise ValueError('empty title')
        date_text = ' '.join(date_raw.split())
        if not date_text:
            raise ValueError('empty date_text')
        span = _parse_date_text(date_text)
        output.append({'accession': accession, 'title': title, 'date': span})
    output.sort(key=lambda row: row['accession'])
    return output
""",
        r"""
# Legacy museum accession date migrator is not implemented yet.

def migrate_accession(records):
    raise NotImplementedError('accession date migration not implemented')
""",
        r"""
import unittest
from accession_dates import migrate_accession


class AccessionDatesVisibleTests(unittest.TestCase):
    def test_basic_date_forms(self):
        records = [
            {'accession': 'mus-2024-002', 'title': '  Bowl ', 'date_text': '1890-1910'},
            {'accession': 'MUS-2024-001', 'title': 'Plate', 'date_text': 'circa 1890'},
        ]
        self.assertEqual(
            migrate_accession(records),
            [
                {'accession': 'MUS-2024-001', 'title': 'Plate',
                 'date': {'start': 1890, 'end': 1890, 'precision': 'year', 'circa': True}},
                {'accession': 'MUS-2024-002', 'title': 'Bowl',
                 'date': {'start': 1890, 'end': 1910, 'precision': 'range', 'circa': False}},
            ],
        )

    def test_invalid_format_rejected(self):
        with self.assertRaises(ValueError):
            migrate_accession([
                {'accession': 'MUS-2024-001', 'title': 'X', 'date_text': 'some time ago'}
            ])

    def test_duplicate_accession_rejected(self):
        with self.assertRaises(ValueError):
            migrate_accession([
                {'accession': 'MUS-2024-001', 'title': 'X', 'date_text': '1890'},
                {'accession': 'mus-2024-001', 'title': 'Y', 'date_text': '1891'},
            ])
""",
        r"""
import unittest
from accession_dates import migrate_accession


def one(text, accession='MUS-2024-001', title='Item'):
    return migrate_accession([{'accession': accession, 'title': title, 'date_text': text}])[0]


class AccessionDatesHiddenTests(unittest.TestCase):
    def test_all_supported_forms(self):
        cases = [
            ('undated', None, None, 'unknown', False),
            ('C.1900', 1900, 1900, 'year', True),
            ('1800', 1800, 1800, 'year', False),
            (' 1890 - 1910 ', 1890, 1910, 'range', False),
            ('1890s', 1890, 1899, 'decade', False),
            ('19th century', 1800, 1899, 'century', False),
            ('21st century', 2000, 2099, 'century', False),
            ('before 1900', None, 1899, 'before', False),
            ('after 1850', 1851, None, 'after', False),
        ]
        for text, start, end, precision, circa in cases:
            with self.subTest(text=text):
                date = one(text)['date']
                self.assertEqual(date['start'], start)
                self.assertEqual(date['end'], end)
                self.assertEqual(date['precision'], precision)
                self.assertEqual(date['circa'], circa)

    def test_invalid_ranges_decades_centuries(self):
        bad = ['1910-1890', '1895s', '22nd century', '19st century',
               '0th century', 'after 2100', 'circa 1890s', 'before',
               '1890-', 'the 1900s']
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    one(text)

    def test_year_bounds_and_ordinals(self):
        self.assertEqual(one('11th century')['date']['start'], 1000)
        self.assertEqual(one('3rd century')['date']['end'], 299)
        self.assertEqual(one('1st century')['date']['start'], 0)
        for text in ('0999', '2101', 'before 0999'):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    one(text)

    def test_field_validation_and_sorting(self):
        with self.assertRaises(ValueError):
            migrate_accession([{'accession': 'MUS-2024-001', 'title': '   ', 'date_text': '1900'}])
        with self.assertRaises(ValueError):
            migrate_accession([{'accession': 'MUS-2024-1', 'title': 'X', 'date_text': '1900'}])
        with self.assertRaises(ValueError):
            migrate_accession([{'accession': 'MUS-2024-001', 'title': 'X', 'date_text': '   '}])
        rows = migrate_accession([
            {'accession': 'MUS-2024-002', 'title': 'B', 'date_text': '1900'},
            {'accession': 'MUS-2024-001', 'title': 'A', 'date_text': '1901'},
        ])
        self.assertEqual([r['accession'] for r in rows], ['MUS-2024-001', 'MUS-2024-002'])
""",
    )

    # -------------------------------------------------------------
    # C migration-05 railway: timetable with day rollover
    # -------------------------------------------------------------
    add_task(
        'C', 3, 'timetable_migrate',
        'Migrate legacy railway timetables including past-midnight services',
        r"""
A railway operator is migrating legacy timetable text in `timetable_migrate.py`.
Implement `migrate_timetable(text)` returning structured trip records.

Line handling:
- Split on newlines; ignore blank lines and lines whose stripped text starts
  with `#`.
- Each data line has exactly 5 `|`-separated fields:
  `trip_code | service_day | station_code | arrival | departure`.
  Strip every field.
- `trip_code`: strip and uppercase; must match `TR-\d{3}`. All lines for a
  trip must declare the same `service_day`.
- `service_day`: case-insensitive mapping `WD` -> `weekday`,
  `WE` -> `weekend`, `DAILY` -> `daily`; unknown values raise `ValueError`.
- `station_code`: strip and uppercase; must match `[A-Z]{3}`. Station codes
  must be unique within a trip.
- Arrival/departure are either the terminal marker `--` or a time in `H:MM`
  or `HH:MM` with hours 0..29 and 2-digit minutes 00..59. Hours 24..29 mean
  the following day. Normalize a time to a 24-hour clock string `HH:MM` plus
  day offset `total_minutes // 1440` (e.g. `25:10` -> time `01:10`, day 1).

The stops of a trip are the order in which its lines appear in the file
(lines of different trips may be interleaved). Number stops sequentially from
1 in output. Validate each trip:
- At least 2 stops.
- First stop must have arrival `--` and a valid departure.
- Last stop must have a valid arrival and departure `--`.
- Intermediate stops must have both arrival and departure times (not `--`).
- Within a stop, arrival minutes <= departure minutes.
- Between consecutive stops, previous departure minutes <= next arrival
  minutes (equality allowed).
- Trip duration `last_arrival_minutes - first_departure_minutes` must be > 0.

Return trips sorted by `trip_code`:
```
{
  "trip": str,
  "service": str,
  "stops": [
    {"sequence": int, "station": str,
     "arrival": str|None, "arrival_day": int|None,
     "departure": str|None, "departure_day": int|None}
  ],
  "duration_minutes": int
}
```
Malformed input raises `ValueError`.
""",
        'timetable_migrate.py',
        r"""
import re

_TRIP_RE = re.compile(r'TR-\d{3}')
_STATION_RE = re.compile(r'[A-Z]{3}')
_TIME_RE = re.compile(r'(\d{1,2}):(\d{2})')
_SERVICES = {'WD': 'weekday', 'WE': 'weekend', 'DAILY': 'daily'}


def _parse_time(value):
    if value == '--':
        return None
    match = _TIME_RE.fullmatch(value)
    if not match:
        raise ValueError('invalid time: ' + value)
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 29 or minute > 59:
        raise ValueError('time out of range: ' + value)
    total = hour * 60 + minute
    day = total // 1440
    clock_hour = (total // 60) % 24
    return total, '%02d:%02d' % (clock_hour, minute), day


def migrate_timetable(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    trips = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 5:
            raise ValueError('expected 5 fields')
        trip_raw, service_raw, station_raw, arrival_raw, departure_raw = parts
        trip_code = trip_raw.upper()
        if not _TRIP_RE.fullmatch(trip_code):
            raise ValueError('invalid trip code: ' + trip_raw)
        service_key = service_raw.upper()
        if service_key not in _SERVICES:
            raise ValueError('invalid service day: ' + service_raw)
        service = _SERVICES[service_key]
        station = station_raw.upper()
        if not _STATION_RE.fullmatch(station):
            raise ValueError('invalid station code: ' + station_raw)
        arrival = _parse_time(arrival_raw)
        departure = _parse_time(departure_raw)
        entry = trips.get(trip_code)
        if entry is None:
            entry = {'service': service, 'stops': []}
            trips[trip_code] = entry
        elif entry['service'] != service:
            raise ValueError('inconsistent service day for ' + trip_code)
        entry['stops'].append({
            'station': station,
            'arrival': arrival,
            'departure': departure,
        })
    output = []
    for trip_code in sorted(trips):
        entry = trips[trip_code]
        raw_stops = entry['stops']
        if len(raw_stops) < 2:
            raise ValueError('trip must have at least 2 stops')
        stations = [stop['station'] for stop in raw_stops]
        if len(set(stations)) != len(stations):
            raise ValueError('duplicate station in trip')
        if raw_stops[0]['arrival'] is not None:
            raise ValueError('first stop arrival must be --')
        if raw_stops[0]['departure'] is None:
            raise ValueError('first stop needs departure time')
        if raw_stops[-1]['departure'] is not None:
            raise ValueError('last stop departure must be --')
        if raw_stops[-1]['arrival'] is None:
            raise ValueError('last stop needs arrival time')
        for index, stop in enumerate(raw_stops):
            arr = stop['arrival']
            dep = stop['departure']
            if 0 < index < len(raw_stops) - 1:
                if arr is None or dep is None:
                    raise ValueError('intermediate stop needs both times')
            if arr is not None and dep is not None and arr[0] > dep[0]:
                raise ValueError('arrival after departure')
            if index > 0:
                prev_dep = raw_stops[index - 1]['departure']
                if prev_dep is None or arr is None:
                    raise ValueError('missing connecting times')
                if prev_dep[0] > arr[0]:
                    raise ValueError('non-monotonic trip times')
        first_dep = raw_stops[0]['departure'][0]
        last_arr = raw_stops[-1]['arrival'][0]
        duration = last_arr - first_dep
        if duration <= 0:
            raise ValueError('duration must be positive')
        stops = []
        for sequence, stop in enumerate(raw_stops, start=1):
            arr = stop['arrival']
            dep = stop['departure']
            stops.append({
                'sequence': sequence,
                'station': stop['station'],
                'arrival': arr[1] if arr else None,
                'arrival_day': arr[2] if arr else None,
                'departure': dep[1] if dep else None,
                'departure_day': dep[2] if dep else None,
            })
        output.append({
            'trip': trip_code,
            'service': entry['service'],
            'stops': stops,
            'duration_minutes': duration,
        })
    return output
""",
        r"""
# Legacy railway timetable migrator is not implemented yet.

def migrate_timetable(text):
    raise NotImplementedError('timetable migration not implemented')
""",
        r"""
import unittest
from timetable_migrate import migrate_timetable


class TimetableVisibleTests(unittest.TestCase):
    def test_basic_trip(self):
        text = (
            "# morning service\n"
            "TR-101|WD|AAA|--|08:00\n"
            "TR-101|wd|BBB|08:30|08:35\n"
            "TR-101|WD|CCC|09:10|--\n"
        )
        result = migrate_timetable(text)
        self.assertEqual(len(result), 1)
        trip = result[0]
        self.assertEqual(trip['trip'], 'TR-101')
        self.assertEqual(trip['service'], 'weekday')
        self.assertEqual(trip['duration_minutes'], 70)
        self.assertEqual(trip['stops'][0]['arrival'], None)
        self.assertEqual(trip['stops'][2]['departure'], None)
        self.assertEqual([s['sequence'] for s in trip['stops']], [1, 2, 3])

    def test_missing_terminal_marker_rejected(self):
        text = "TR-101|WD|AAA|08:00|08:05\nTR-101|WD|BBB|08:30|--\n"
        with self.assertRaises(ValueError):
            migrate_timetable(text)

    def test_unknown_service_rejected(self):
        text = "TR-101|XX|AAA|--|08:00\nTR-101|XX|BBB|09:00|--\n"
        with self.assertRaises(ValueError):
            migrate_timetable(text)
""",
        r"""
import unittest
from timetable_migrate import migrate_timetable


class TimetableHiddenTests(unittest.TestCase):
    def test_midnight_rollover_and_original_seconds(self):
        text = (
            "TR-102|WE|AAA|--|23:50\n"
            "TR-102|WE|BBB|24:00|24:10\n"
            "TR-102|WE|CCC|25:05|--\n"
        )
        trip = migrate_timetable(text)[0]
        self.assertEqual(trip['duration_minutes'], 75)
        self.assertEqual(trip['stops'][1]['arrival'], '00:00')
        self.assertEqual(trip['stops'][1]['arrival_day'], 1)
        self.assertEqual(trip['stops'][2]['arrival'], '01:05')
        self.assertEqual(trip['stops'][2]['arrival_day'], 1)

    def test_interleaved_and_sorted_trips(self):
        text = (
            "TR-202|DAILY|AAA|--|10:00\n"
            "TR-201|WD|XXX|--|08:00\n"
            "TR-202|DAILY|BBB|10:30|--\n"
            "TR-201|WD|YYY|08:30|08:31\n"
            "TR-201|WD|ZZZ|09:00|--\n"
        )
        result = migrate_timetable(text)
        self.assertEqual([t['trip'] for t in result], ['TR-201', 'TR-202'])
        self.assertEqual([s['station'] for s in result[0]['stops']], ['XXX', 'YYY', 'ZZZ'])
        self.assertEqual(result[1]['service'], 'daily')

    def test_time_and_structure_violations(self):
        cases = [
            "TR-101|WD|AAA|--|8:10\nTR-101|WD|BBB|8:05|--\n",
            "TR-101|WD|AAA|--|8:10\nTR-101|WD|BBB|7:50|7:55\nTR-101|WD|CCC|8:20|--\n",
            "TR-101|WD|AAA|--|8:10\nTR-101|WD|AAA|8:20|--\n",
            "TR-101|WD|AAA|--|8:10\nTR-101|WD|BBB|8:05|8:15\nTR-101|WD|CCC|8:20|--\n",
            "TR-101|WD|AAA|--|8:10\n",
            "TR-101|WD|AAA|--|8:10\nTR-101|WE|BBB|8:20|--\n",
            "TR-101|WD|AAA|--|30:00\nTR-101|WD|BBB|30:10|--\n",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    migrate_timetable(text)

    def test_equal_connection_times_allowed(self):
        text = ("TR-301|WD|AAA|--|09:00\n"
                "TR-301|WD|BBB|09:00|09:00\n"
                "TR-301|WD|CCC|09:05|--\n")
        trip = migrate_timetable(text)[0]
        self.assertEqual(trip['duration_minutes'], 5)
        self.assertEqual(trip['stops'][1]['arrival'], '09:00')
""",
    )

    # -------------------------------------------------------------
    # C migration-06 solar: semicolon telemetry CSV migration
    # -------------------------------------------------------------
    add_task(
        'C', 4, 'inverter_telemetry',
        'Migrate legacy solar inverter telemetry CSV to canonical records',
        r"""
A solar operator is migrating legacy semicolon-delimited inverter telemetry
CSV in `inverter_telemetry.py`. Implement `migrate_telemetry(csv_text)`
returning canonical records.

Parsing rules:
- Parse with the standard `csv` module using `;` as delimiter.
- Ignore rows where every cell is empty after stripping whitespace.
- The first non-empty row is the header. Compare its 5 stripped cells
  case-insensitively against `ts`, `device`, `power_kw`, `energy_kwh`,
  `status`; any mismatch raises `ValueError`. The header only is allowed and
  returns an empty list.
- Every data row must have exactly 5 cells (strip each). Anything else raises
  `ValueError`.

Field rules:
- `ts`: strict legacy `YYYY/MM/DD HH:MM`; must be a real date/time. Normalize
  to `YYYY-MM-DDTHH:MM:00Z`. Duplicate `(timestamp, device)` pairs raise
  `ValueError`.
- `device`: strip and uppercase; must match `[A-Z]{3}-\d{2}`.
- `power_kw`: ASCII decimal string with 0..3 fractional digits (no sign);
  value 0..1000 inclusive. Convert exactly to integer watts (`* 1000`) as
  `power_w`.
- `energy_kwh`: either empty or `NA` (case-insensitive) -> output `None`;
  otherwise ASCII decimal string with 0..3 fractional digits, value >= 0.
  Convert exactly to integer Wh (`* 1000`) as `energy_wh`; must be
  <= 1000000000 Wh.
- `status`: strip and uppercase mapping `OK` -> `ok`, `WARN` -> `warning`,
  `ERR` -> `error`, `OFF` -> `offline`. If status is `OFF`, `power_kw` must be
  exactly zero. Unknown statuses raise `ValueError`.

Return records sorted by `(timestamp, device)`, each with keys `timestamp`,
`device`, `power_w` (int), `energy_wh` (int|None), `status` (str).
Malformed input raises `ValueError`.
""",
        'inverter_telemetry.py',
        r"""
import csv
import io
import re
from datetime import datetime

_HEADER = ['ts', 'device', 'power_kw', 'energy_kwh', 'status']
_DEVICE_RE = re.compile(r'[A-Z]{3}-\d{2}')
_DEC_RE = re.compile(r'(\d+)(?:\.(\d{1,3}))?')
_TS_RE = re.compile(r'(\d{4})/(\d{2})/(\d{2}) (\d{2}):(\d{2})')
_STATUS = {'OK': 'ok', 'WARN': 'warning', 'ERR': 'error', 'OFF': 'offline'}


def _parse_decimal(text, label):
    match = _DEC_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid %s: %r' % (label, text))
    whole = int(match.group(1))
    frac = match.group(2) or ''
    return whole * 1000 + int(frac.ljust(3, '0') or '0')


def _parse_ts(text):
    match = _TS_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid timestamp: ' + text)
    year, month, day, hour, minute = (int(x) for x in match.groups())
    try:
        datetime(year, month, day, hour, minute)
    except ValueError:
        raise ValueError('invalid calendar timestamp: ' + text)
    return '%04d-%02d-%02dT%02d:%02d:00Z' % (year, month, day, hour, minute)


def migrate_telemetry(csv_text):
    if not isinstance(csv_text, str):
        raise ValueError('csv_text must be a string')
    reader = csv.reader(io.StringIO(csv_text), delimiter=';')
    rows = []
    for raw in reader:
        cells = [cell.strip() for cell in raw]
        if not any(cells):
            continue
        rows.append(cells)
    if not rows:
        raise ValueError('missing header')
    header = [cell.lower() for cell in rows[0]]
    if header != _HEADER:
        raise ValueError('invalid header: %r' % (rows[0],))
    output = []
    seen = set()
    for cells in rows[1:]:
        if len(cells) != 5:
            raise ValueError('expected 5 columns')
        ts_raw, device_raw, power_raw, energy_raw, status_raw = cells
        ts = _parse_ts(ts_raw)
        device = device_raw.upper()
        if not _DEVICE_RE.fullmatch(device):
            raise ValueError('invalid device: ' + device_raw)
        power_mw = _parse_decimal(power_raw, 'power_kw')
        if power_mw > 1000 * 1000:
            raise ValueError('power out of range')
        power_w = power_mw
        if energy_raw == '' or energy_raw.lower() == 'na':
            energy_wh = None
        else:
            energy_wh = _parse_decimal(energy_raw, 'energy_kwh')
            if energy_wh > 1000000000:
                raise ValueError('energy out of range')
        status_key = status_raw.upper()
        if status_key not in _STATUS:
            raise ValueError('invalid status: ' + status_raw)
        status = _STATUS[status_key]
        if status == 'offline' and power_w != 0:
            raise ValueError('offline inverter must have zero power')
        key = (ts, device)
        if key in seen:
            raise ValueError('duplicate reading for %s at %s' % (device, ts))
        seen.add(key)
        output.append({
            'timestamp': ts,
            'device': device,
            'power_w': power_w,
            'energy_wh': energy_wh,
            'status': status,
        })
    output.sort(key=lambda row: (row['timestamp'], row['device']))
    return output
""",
        r"""
# Legacy solar telemetry migrator is not implemented yet.

def migrate_telemetry(csv_text):
    raise NotImplementedError('inverter telemetry migration not implemented')
""",
        r"""
import unittest
from inverter_telemetry import migrate_telemetry


class InverterTelemetryVisibleTests(unittest.TestCase):
    def test_basic_conversion_and_sorting(self):
        text = (
            "ts;device;power_kw;energy_kwh;status\n"
            "2024/05/01 12:00;inv-02;2.5;10.125;OK\n"
            "2024/05/01 11:00;INV-01;0;NA;off\n"
        )
        self.assertEqual(
            migrate_telemetry(text),
            [
                {'timestamp': '2024-05-01T11:00:00Z', 'device': 'INV-01',
                 'power_w': 0, 'energy_wh': None, 'status': 'offline'},
                {'timestamp': '2024-05-01T12:00:00Z', 'device': 'INV-02',
                 'power_w': 2500, 'energy_wh': 10125, 'status': 'ok'},
            ],
        )

    def test_duplicate_reading_rejected(self):
        text = (
            "ts;device;power_kw;energy_kwh;status\n"
            "2024/05/01 12:00;INV-01;1;1;OK\n"
            "2024/05/01 12:00;inv-01;1;1;OK\n"
        )
        with self.assertRaises(ValueError):
            migrate_telemetry(text)

    def test_bad_status_rejected(self):
        text = "ts;device;power_kw;energy_kwh;status\n2024/05/01 12:00;INV-01;1;1;UNKNOWN\n"
        with self.assertRaises(ValueError):
            migrate_telemetry(text)
""",
        r"""
import unittest
from inverter_telemetry import migrate_telemetry


class InverterTelemetryHiddenTests(unittest.TestCase):
    def test_offline_and_missing_energy(self):
        text = (
            "TS;DEVICE;POWER_KW;ENERGY_KWH;STATUS\n"
            "2024/02/29 23:59;inv-01;0.000;na;off\n"
            "2024/02/29 23:58;inv-01;1000;0;warn\n"
        )
        rows = migrate_telemetry(text)
        self.assertEqual(rows[0]['power_w'], 1000000)
        self.assertEqual(rows[0]['status'], 'warning')
        self.assertEqual(rows[0]['energy_wh'], 0)
        self.assertEqual(rows[1]['energy_wh'], None)
        self.assertEqual(rows[1]['status'], 'offline')
        with self.assertRaises(ValueError):
            migrate_telemetry(
                "ts;device;power_kw;energy_kwh;status\n"
                "2024/02/29 23:59;INV-01;0.1;1;OFF\n")

    def test_date_and_decimal_validation(self):
        header = "ts;device;power_kw;energy_kwh;status\n"
        bad_rows = [
            "2023/02/29 12:00;INV-01;1;1;OK\n",
            "2024/05/01 24:00;INV-01;1;1;OK\n",
            "2024/05/01 12:00;INV-01;1.2345;1;OK\n",
            "2024/05/01 12:00;INV-01;1000.1;1;OK\n",
            "2024/05/01 12:00;INV-01;-1;1;OK\n",
            "2024/05/01 12:00;INV-01;1;-1;OK\n",
            "2024/05/01 12:00;INV-1;1;1;OK\n",
            "2024/05/01 12:00;INV-01;1;1;OK;extra\n",
        ]
        for row in bad_rows:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    migrate_telemetry(header + row)

    def test_header_and_blank_rows(self):
        with self.assertRaises(ValueError):
            migrate_telemetry("ts;device;power;energy;status\n")
        self.assertEqual(
            migrate_telemetry("\n;;;\nTS;device;power_kw;energy_kwh;status\n;;;\n"),
            [],
        )
""",
    )

    # -------------------------------------------------------------
    # C migration-07 warehouse: legacy bin code migration with zone rules
    # -------------------------------------------------------------
    add_task(
        'C', 5, 'bin_codes',
        'Migrate legacy warehouse bin codes to canonical zone/aisle codes',
        r"""
A warehouse is migrating legacy bin location codes in `bin_codes.py`.
Implement `migrate_bin_locations(codes)` returning canonical bin dicts.

Input `codes` is a list of strings; each is stripped. A legacy code has
exactly the form `<zone letter>-<aisle>-<shelf>` where `<zone letter>` is a
single ASCII letter (case-insensitive), and aisle/shelf are 1 or 2 ASCII
digits (leading zeros allowed). Anything else raises `ValueError`.

Zone mapping and allowed ranges (aisle/shelf integers):
- `A`, `B`, `C` -> zone `ambient`, code prefix `AMB`, aisle 1..30, shelf 1..10
- `D`, `E` -> zone `chilled`, code prefix `CHL`, aisle 1..12, shelf 1..6
- `F` -> zone `frozen`, code prefix `FRZ`, aisle 1..8, shelf 1..4
- `H` -> zone `hazmat`, code prefix `HAZ`, aisle 1..4, shelf 1..2

Any other zone letter or out-of-range aisle/shelf raises `ValueError`.
Canonical code format: `PREFIX-AA-SS` where aisle and shelf are zero-padded
to 2 digits (e.g. `a-3-2` -> `AMB-03-02`). Duplicate canonical codes after
normalization raise `ValueError`.

Return records sorted by `code`, each with keys `zone` (str), `aisle` (int),
`shelf` (int), `code` (str).
""",
        'bin_codes.py',
        r"""
import re

_ZONES = {
    'A': ('ambient', 'AMB', 30, 10),
    'B': ('ambient', 'AMB', 30, 10),
    'C': ('ambient', 'AMB', 30, 10),
    'D': ('chilled', 'CHL', 12, 6),
    'E': ('chilled', 'CHL', 12, 6),
    'F': ('frozen', 'FRZ', 8, 4),
    'H': ('hazmat', 'HAZ', 4, 2),
}
_CODE_RE = re.compile(r'([A-Za-z])-(\d{1,2})-(\d{1,2})')


def migrate_bin_locations(codes):
    if not isinstance(codes, list):
        raise ValueError('codes must be a list')
    output = []
    seen = set()
    for raw in codes:
        if not isinstance(raw, str):
            raise ValueError('code must be a string')
        text = raw.strip()
        match = _CODE_RE.fullmatch(text)
        if not match:
            raise ValueError('invalid bin code: %r' % (raw,))
        letter = match.group(1).upper()
        if letter not in _ZONES:
            raise ValueError('unknown zone letter: ' + letter)
        zone, prefix, max_aisle, max_shelf = _ZONES[letter]
        aisle = int(match.group(2))
        shelf = int(match.group(3))
        if aisle < 1 or aisle > max_aisle:
            raise ValueError('aisle out of range for zone')
        if shelf < 1 or shelf > max_shelf:
            raise ValueError('shelf out of range for zone')
        code = '%s-%02d-%02d' % (prefix, aisle, shelf)
        if code in seen:
            raise ValueError('duplicate canonical code: ' + code)
        seen.add(code)
        output.append({'zone': zone, 'aisle': aisle, 'shelf': shelf, 'code': code})
    output.sort(key=lambda row: row['code'])
    return output
""",
        r"""
# Legacy warehouse bin code migrator is not implemented yet.

def migrate_bin_locations(codes):
    raise NotImplementedError('bin code migration not implemented')
""",
        r"""
import unittest
from bin_codes import migrate_bin_locations


class BinCodesVisibleTests(unittest.TestCase):
    def test_basic_mapping_and_sorting(self):
        result = migrate_bin_locations(['d-3-2', 'A-01-10', 'F-2-1'])
        self.assertEqual(
            result,
            [
                {'zone': 'ambient', 'aisle': 1, 'shelf': 10, 'code': 'AMB-01-10'},
                {'zone': 'chilled', 'aisle': 3, 'shelf': 2, 'code': 'CHL-03-02'},
                {'zone': 'frozen', 'aisle': 2, 'shelf': 1, 'code': 'FRZ-02-01'},
            ],
        )

    def test_unknown_zone_rejected(self):
        with self.assertRaises(ValueError):
            migrate_bin_locations(['Z-1-1'])

    def test_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            migrate_bin_locations(['F-2-5'])
""",
        r"""
import unittest
from bin_codes import migrate_bin_locations


class BinCodesHiddenTests(unittest.TestCase):
    def test_zone_ranges_boundaries(self):
        good = ['A-30-10', 'E-12-6', 'F-8-4', 'H-4-2']
        result = migrate_bin_locations(good)
        self.assertEqual(len(result), 4)
        bad = ['A-31-1', 'A-1-11', 'E-13-1', 'E-1-7', 'F-9-1', 'F-1-5',
               'H-5-1', 'H-1-3', 'A-0-1', 'A-1-0']
        for code in bad:
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    migrate_bin_locations([code])

    def test_collision_after_normalization(self):
        with self.assertRaises(ValueError):
            migrate_bin_locations(['A-1-2', 'a-01-02'])
        with self.assertRaises(ValueError):
            migrate_bin_locations(['B-5-5', 'C-05-05'])

    def test_malformed_and_type_validation(self):
        bad = ['A-1', 'A-1-2-3', 'A--2', '1-2-3', 'A-123-1', ' A 1 2', '']
        for code in bad:
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    migrate_bin_locations([code])
        with self.assertRaises(ValueError):
            migrate_bin_locations([123])
        with self.assertRaises(ValueError):
            migrate_bin_locations('A-1-2')

    def test_whitespace_and_empty(self):
        self.assertEqual(migrate_bin_locations([]), [])
        result = migrate_bin_locations(['  b-2-3  '])
        self.assertEqual(result[0]['code'], 'AMB-02-03')
""",
    )

    # -------------------------------------------------------------
    # C migration-08 campus: course code + prereq expression migration
    # -------------------------------------------------------------
    add_task(
        'C', 6, 'course_codes',
        'Migrate legacy campus course codes and prerequisite expressions',
        r"""
A campus registrar is migrating legacy course catalog records in
`course_codes.py`. Implement `migrate_course_catalog(records)` returning
migrated records.

Each input record is a dict requiring keys `code`, `title`, `credits`,
`prereqs` (extra keys ignored):
- `code`: strip and uppercase. Must match `([A-Z]{2,4})\s*(\d{3})`; the
  numeric part must be 100..999. Department mapping:
  `CS` -> `COMP`, `EE` -> `ELEC`, `ME` -> `MECH`, `BIO` -> `BIOL`,
  `MATH` -> `MATH`, `PHYS` -> `PHYS`, `CHEM` -> `CHEM`.
  Unknown departments raise `ValueError`. New code is
  `NEWDEPT-NNN` (3-digit number). Duplicate input courses (after
  normalization) raise `ValueError`.
- `title`: collapse whitespace and strip; non-empty.
- `credits`: int, float, or string representing a positive decimal, at most
  one decimal place, <= 12 (e.g. `3`, `3.5`, `"4.0"`). Booleans, non-finite
  values, >1 decimal place, or out-of-range values raise `ValueError`.
  Output `credit_units` = credits * 10 as an int (e.g. 3.5 -> 35).
- `prereqs`: `None`, empty/whitespace string, or a string describing AND
  groups separated by `;`, where each group contains OR alternatives
  separated by `|`. Empty groups or empty alternatives raise `ValueError`.
  Each alternative is a legacy course code parsed with the same rules and
  rewritten to its new code. Within each OR group, de-duplicate alternatives
  preserving first-seen order. A course may not list itself. Every
  prerequisite must refer to a course present in the input records.
  The resulting prerequisite graph must be acyclic (any cycle raises
  `ValueError`).

Return records sorted by new `code`, each with keys `code`, `title`,
`credit_units` (int), `prereqs` (list of list of new codes).
""",
        'course_codes.py',
        r"""
import re
from decimal import Decimal, InvalidOperation

_DEPTS = {
    'CS': 'COMP', 'EE': 'ELEC', 'ME': 'MECH', 'BIO': 'BIOL',
    'MATH': 'MATH', 'PHYS': 'PHYS', 'CHEM': 'CHEM',
}
_CODE_RE = re.compile(r'([A-Z]{2,4})\s*(\d{3})')


def _parse_code(raw):
    if not isinstance(raw, str):
        raise ValueError('course code must be a string')
    text = raw.strip().upper()
    match = _CODE_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid course code: ' + raw)
    dept = match.group(1)
    number = int(match.group(2))
    if dept not in _DEPTS:
        raise ValueError('unknown department: ' + dept)
    if number < 100 or number > 999:
        raise ValueError('course number out of range')
    return '%s-%03d' % (_DEPTS[dept], number)


def _parse_credits(value):
    if isinstance(value, bool):
        raise ValueError('invalid credits')
    if isinstance(value, (int, float, str)):
        try:
            number = Decimal(str(value).strip())
        except (InvalidOperation, ValueError):
            raise ValueError('invalid credits')
    else:
        raise ValueError('invalid credits type')
    if not number.is_finite() or number <= 0 or number > 12:
        raise ValueError('credits out of range')
    units = number * 10
    if units != units.to_integral_value():
        raise ValueError('credits may have at most 1 decimal place')
    return int(units)


def migrate_course_catalog(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    parsed = []
    seen_codes = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('code', 'title', 'credits', 'prereqs'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        if not isinstance(record['code'], str):
            raise ValueError('code must be a string')
        legacy_code = record['code'].strip().upper()
        new_code = _parse_code(record['code'])
        if new_code in seen_codes:
            raise ValueError('duplicate course code: ' + legacy_code)
        seen_codes.add(new_code)
        title_raw = record['title']
        if not isinstance(title_raw, str):
            raise ValueError('title must be a string')
        title = ' '.join(title_raw.split())
        if not title:
            raise ValueError('empty title')
        credit_units = _parse_credits(record['credits'])
        prereqs_raw = record['prereqs']
        groups = []
        if prereqs_raw is None:
            pass
        elif isinstance(prereqs_raw, str):
            stripped = prereqs_raw.strip()
            if stripped:
                for group_raw in stripped.split(';'):
                    group_text = group_raw.strip()
                    if not group_text:
                        raise ValueError('empty prerequisite group')
                    alternatives = []
                    seen_alt = set()
                    for alt_raw in group_text.split('|'):
                        alt_text = alt_raw.strip()
                        if not alt_text:
                            raise ValueError('empty prerequisite alternative')
                        alt_new = _parse_code(alt_text)
                        if alt_new == new_code:
                            raise ValueError('course cannot require itself')
                        if alt_new not in seen_alt:
                            seen_alt.add(alt_new)
                            alternatives.append(alt_new)
                    groups.append(alternatives)
        else:
            raise ValueError('prereqs must be a string or None')
        parsed.append({
            'legacy': legacy_code,
            'code': new_code,
            'title': title,
            'credit_units': credit_units,
            'prereqs': groups,
        })
    valid_new = {row['code'] for row in parsed}
    graph = {}
    for row in parsed:
        edges = []
        for group in row['prereqs']:
            for req in group:
                if req not in valid_new:
                    raise ValueError('unknown prerequisite: ' + req)
                edges.append(req)
        graph[row['code']] = edges
    # Cycle detection via DFS colors.
    color = {}

    def visit(node):
        color[node] = 1
        for nxt in graph[node]:
            state = color.get(nxt, 0)
            if state == 1:
                raise ValueError('prerequisite cycle detected')
            if state == 0:
                visit(nxt)
        color[node] = 2

    for node in sorted(graph):
        if color.get(node, 0) == 0:
            visit(node)
    output = [
        {
            'code': row['code'],
            'title': row['title'],
            'credit_units': row['credit_units'],
            'prereqs': row['prereqs'],
        }
        for row in parsed
    ]
    output.sort(key=lambda row: row['code'])
    return output
""",
        r"""
# Legacy campus course catalog migrator is not implemented yet.

def migrate_course_catalog(records):
    raise NotImplementedError('course code migration not implemented')
""",
        r"""
import unittest
from course_codes import migrate_course_catalog


class CourseCodesVisibleTests(unittest.TestCase):
    def test_basic_catalog(self):
        records = [
            {'code': 'cs101', 'title': ' Intro  Programming ', 'credits': '3',
             'prereqs': None},
            {'code': 'CS 201', 'title': 'Data Structures', 'credits': 3.5,
             'prereqs': 'cs101'},
            {'code': 'MATH120', 'title': 'Calculus', 'credits': '4.0',
             'prereqs': ''},
        ]
        self.assertEqual(
            migrate_course_catalog(records),
            [
                {'code': 'COMP-101', 'title': 'Intro Programming',
                 'credit_units': 30, 'prereqs': []},
                {'code': 'COMP-201', 'title': 'Data Structures',
                 'credit_units': 35, 'prereqs': [['COMP-101']]},
                {'code': 'MATH-120', 'title': 'Calculus',
                 'credit_units': 40, 'prereqs': []},
            ],
        )

    def test_unknown_department_rejected(self):
        with self.assertRaises(ValueError):
            migrate_course_catalog([
                {'code': 'XYZ101', 'title': 'X', 'credits': 3, 'prereqs': ''}
            ])

    def test_unknown_prerequisite_rejected(self):
        with self.assertRaises(ValueError):
            migrate_course_catalog([
                {'code': 'CS101', 'title': 'X', 'credits': 3, 'prereqs': 'MATH100'}
            ])
""",
        r"""
import unittest
from course_codes import migrate_course_catalog


def course(code, prereqs='', credits=3, title='T'):
    return {'code': code, 'title': title, 'credits': credits, 'prereqs': prereqs}


class CourseCodesHiddenTests(unittest.TestCase):
    def test_department_mapping_and_credit_units(self):
        records = [
            course('ee200', credits='3.5'),
            course('me300', credits=' 4.0 '),
            course('bio400', credits=1),
            course('phys500', credits='12'),
            course('chem600', credits='0.1'),
        ]
        result = migrate_course_catalog(records)
        self.assertEqual(
            [(r['code'], r['credit_units']) for r in result],
            [('BIOL-400', 10), ('CHEM-600', 1), ('ELEC-200', 35),
             ('MECH-300', 40), ('PHYS-500', 120)],
        )
        for bad in ('3.25', 0, -1, 12.1, 'nan', True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    migrate_course_catalog([course('CS101', credits=bad)])

    def test_prereq_groups_and_dedupe(self):
        records = [
            course('CS101'),
            course('MATH120'),
            course('MATH125'),
            course('CS201', ' cs101 | MATH120 | CS101 ; math120 | math125 | MATH120 '),
        ]
        result = migrate_course_catalog(records)
        cs201 = [r for r in result if r['code'] == 'COMP-201'][0]
        self.assertEqual(
            cs201['prereqs'],
            [['COMP-101', 'MATH-120'], ['MATH-120', 'MATH-125']],
        )

    def test_cycles_self_and_unknown(self):
        with self.assertRaises(ValueError):
            migrate_course_catalog([course('CS101', 'CS101')])
        with self.assertRaises(ValueError):
            migrate_course_catalog([
                course('CS101', 'CS102'),
                course('CS102', 'CS103'),
                course('CS103', 'CS101'),
            ])
        with self.assertRaises(ValueError):
            migrate_course_catalog([course('CS101', 'CS102')]) # unknown prereq

    def test_duplicate_and_malformed_input(self):
        with self.assertRaises(ValueError):
            migrate_course_catalog([course('CS101'), course('cs 101')])
        for bad_code in ('CS099', 'CS1000', 'CS010', 'MATH10', 'CS101x'):
            with self.subTest(bad_code=bad_code):
                with self.assertRaises(ValueError):
                    migrate_course_catalog([course(bad_code)])
        for bad_prereq in ('CS101;;MATH120', 'CS101|', '|CS101', 'MATH120;'):
            with self.subTest(bad_prereq=bad_prereq):
                with self.assertRaises(ValueError):
                    migrate_course_catalog([
                        course('CS101'),
                        course('MATH120'),
                        course('CS201', bad_prereq),
                    ])
        with self.assertRaises(ValueError):
            migrate_course_catalog([course('CS101', title='   ')])
        with self.assertRaises(ValueError):
            migrate_course_catalog([course('CS101', prereqs=42)])
""",
    )

    # -------------------------------------------------------------
    # C task3-migration-config insurance: versioned rating config chain
    # -------------------------------------------------------------
    add_task(
        'C', 7, 'policy_config',
        'Migrate versioned insurance rating configuration to schema v3',
        r"""
An insurance team is migrating versioned policy rating configurations in
`policy_config.py`. Implement `migrate_policy_config(config)` returning the
normalized schema v3 dict.

Input must be a dict. Determine version from exactly one of:
- key `version` == 1 (legacy v1), or
- key `schema_version` == 2 (v2), or
- key `schema_version` == 3 (already current).
Missing/both version keys, unsupported versions, booleans as versions, or
unknown keys at any level raise `ValueError`.

Legacy v1 shape (exact keys):
- `version`: 1
- `policy`: exact keys `term` (`"<N>m"`, N=1..120) and `grace`
  (`"<N>d"`, N=0..180).
- `premium`: exact keys `base` (non-negative decimal dollars string, no `$`
  or commas, at most 2 decimals -> cents), `currency` (3 ASCII letters,
  uppercased), `tiers` (non-empty list of dicts with exact keys `from` and
  `rate_percent`). `from` is a money string like `base` -> `min_cents`.
  `rate_percent` is a plain decimal percent string (no `%`, at most 2
  decimal places) converted to basis points (`percent * 100`, must be an
  integer 0..10000) -> `rate_bps`.
- `discounts`: exact key `multi`, a percent string WITH trailing `%` (at most
  2 decimals) converted to `multi_policy_bps` (`percent * 100`, integer
  0..5000; max 50%).
- `flags` (optional): dict of optional keys `auto_renew`, `paperless`, each
  accepting a real bool or case-insensitive string `yes/true/1` or
  `no/false/0`; defaults False.

v2 and v3 shape (exact keys at every level; all top-level keys required):
- `schema_version`: 2 or 3
- `policy`: exact keys `term_months` int 1..120, `grace_days` int 0..180
  (booleans invalid)
- `premium`: exact keys `base_cents` int >=0, `currency` 3 letters
  (normalize uppercase), `tiers` non-empty list of dicts with exact keys
  `min_cents` (int >=0) and `rate_bps` (int 0..10000)
- `discounts`: exact key `multi_policy_bps` int 0..5000
- `flags`: exact keys `auto_renew`, `paperless`, both must be actual bools
  (strings are invalid in v2/v3).

Validation/normalization for all versions:
- Sort tiers by `min_cents`. After sorting, `min_cents` must be strictly
  increasing, the first tier must have `min_cents == 0`, and there must be no
  duplicate thresholds.
- Output is always normalized v3:
```
{
  "schema_version": 3,
  "policy": {"term_months": int, "grace_days": int},
  "premium": {"base_cents": int, "currency": str,
              "tiers": [{"min_cents": int, "rate_bps": int}, ...]},
  "discounts": {"multi_policy_bps": int},
  "flags": {"auto_renew": bool, "paperless": bool}
}
```
""",
        'policy_config.py',
        r"""
import re
from decimal import Decimal, InvalidOperation

_MONEY_RE = re.compile(r'\d+(?:\.\d{1,2})?')
_RATE_RE = re.compile(r'\d+(?:\.\d{1,2})?')
_DISCOUNT_RE = re.compile(r'(\d+(?:\.\d{1,2})?)%')
_CURRENCY_RE = re.compile(r'[A-Za-z]{3}')


def _strict_int(value, low, high, label):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + label)
    if value < low or value > high:
        raise ValueError(label + ' out of range')
    return value


def _money_cents(text):
    if not isinstance(text, str):
        raise ValueError('money must be a string')
    if not _MONEY_RE.fullmatch(text.strip()):
        raise ValueError('invalid money: ' + text)
    value = Decimal(text.strip())
    return int((value * 100).to_integral_value())


def _percent_bps(text, label, high):
    if not isinstance(text, str):
        raise ValueError(label + ' must be a string')
    if not _RATE_RE.fullmatch(text.strip()):
        raise ValueError('invalid ' + label + ': ' + text)
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError('invalid ' + label)
    bps = value * 100
    if bps != bps.to_integral_value():
        raise ValueError(label + ' has too many decimals')
    number = int(bps)
    if number < 0 or number > high:
        raise ValueError(label + ' out of range')
    return number


def _discount_bps(text):
    if not isinstance(text, str):
        raise ValueError('discount must be a string')
    match = _DISCOUNT_RE.fullmatch(text.strip())
    if not match:
        raise ValueError('invalid discount: ' + text)
    value = Decimal(match.group(1))
    bps = value * 100
    if bps != bps.to_integral_value():
        raise ValueError('discount has too many decimals')
    number = int(bps)
    if number < 0 or number > 5000:
        raise ValueError('discount out of range')
    return number


def _legacy_bool(value, label):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ('yes', 'true', '1'):
            return True
        if lowered in ('no', 'false', '0'):
            return False
    raise ValueError('invalid boolean for ' + label)


def _normalize_tiers(tiers):
    if not isinstance(tiers, list) or not tiers:
        raise ValueError('tiers must be a non-empty list')
    normalized = []
    for tier in tiers:
        if isinstance(tier, dict):
            normalized.append(tier)
        else:
            raise ValueError('tier must be a dict')
    return normalized


def _validate_v3(data):
    if not isinstance(data, dict):
        raise ValueError('config must be a dict')
    if set(data) != {'schema_version', 'policy', 'premium', 'discounts', 'flags'}:
        raise ValueError('invalid top-level keys')
    version = data['schema_version']
    if isinstance(version, bool) or version not in (2, 3):
        raise ValueError('invalid schema_version')
    policy = data['policy']
    if not isinstance(policy, dict) or set(policy) != {'term_months', 'grace_days'}:
        raise ValueError('invalid policy section')
    term = _strict_int(policy['term_months'], 1, 120, 'term_months')
    grace = _strict_int(policy['grace_days'], 0, 180, 'grace_days')
    premium = data['premium']
    if not isinstance(premium, dict) or set(premium) != {'base_cents', 'currency', 'tiers'}:
        raise ValueError('invalid premium section')
    base_cents = premium['base_cents']
    if isinstance(base_cents, bool) or not isinstance(base_cents, int) or base_cents < 0:
        raise ValueError('invalid base_cents')
    currency_raw = premium['currency']
    if not isinstance(currency_raw, str) or not _CURRENCY_RE.fullmatch(currency_raw):
        raise ValueError('invalid currency')
    tiers_raw = _normalize_tiers(premium['tiers'])
    tiers = []
    for tier in tiers_raw:
        if set(tier) != {'min_cents', 'rate_bps'}:
            raise ValueError('invalid tier keys')
        min_cents = tier['min_cents']
        rate_bps = tier['rate_bps']
        if isinstance(min_cents, bool) or not isinstance(min_cents, int) or min_cents < 0:
            raise ValueError('invalid min_cents')
        rate_bps = _strict_int(rate_bps, 0, 10000, 'rate_bps')
        tiers.append({'min_cents': min_cents, 'rate_bps': rate_bps})
    tiers.sort(key=lambda item: item['min_cents'])
    if tiers[0]['min_cents'] != 0:
        raise ValueError('first tier must start at 0')
    for prev, cur in zip(tiers, tiers[1:]):
        if cur['min_cents'] <= prev['min_cents']:
            raise ValueError('duplicate tier threshold')
    discounts = data['discounts']
    if not isinstance(discounts, dict) or set(discounts) != {'multi_policy_bps'}:
        raise ValueError('invalid discounts section')
    discount = _strict_int(discounts['multi_policy_bps'], 0, 5000, 'multi_policy_bps')
    flags = data['flags']
    if not isinstance(flags, dict) or set(flags) != {'auto_renew', 'paperless'}:
        raise ValueError('invalid flags section')
    if not isinstance(flags['auto_renew'], bool) or not isinstance(flags['paperless'], bool):
        raise ValueError('flags must be booleans')
    return {
        'schema_version': 3,
        'policy': {'term_months': term, 'grace_days': grace},
        'premium': {
            'base_cents': base_cents,
            'currency': currency_raw.upper(),
            'tiers': tiers,
        },
        'discounts': {'multi_policy_bps': discount},
        'flags': {'auto_renew': flags['auto_renew'], 'paperless': flags['paperless']},
    }


def _from_v1(data):
    if set(data) - {'version', 'policy', 'premium', 'discounts', 'flags'}:
        raise ValueError('unknown v1 keys')
    for key in ('policy', 'premium', 'discounts'):
        if key not in data:
            raise ValueError('missing v1 key: ' + key)
    policy = data['policy']
    if not isinstance(policy, dict) or set(policy) != {'term', 'grace'}:
        raise ValueError('invalid v1 policy')
    term_raw = policy['term']
    grace_raw = policy['grace']
    if not isinstance(term_raw, str) or not re.fullmatch(r'\d+m', term_raw.strip()):
        raise ValueError('invalid legacy term')
    if not isinstance(grace_raw, str) or not re.fullmatch(r'\d+d', grace_raw.strip()):
        raise ValueError('invalid legacy grace')
    term = _strict_int(int(term_raw.strip()[:-1]), 1, 120, 'term_months')
    grace = _strict_int(int(grace_raw.strip()[:-1]), 0, 180, 'grace_days')
    premium = data['premium']
    if not isinstance(premium, dict) or set(premium) != {'base', 'currency', 'tiers'}:
        raise ValueError('invalid v1 premium')
    base_cents = _money_cents(premium['base'])
    currency = premium['currency']
    if not isinstance(currency, str) or not _CURRENCY_RE.fullmatch(currency.strip()):
        raise ValueError('invalid currency')
    tiers_raw = _normalize_tiers(premium['tiers'])
    tiers = []
    for tier in tiers_raw:
        if set(tier) != {'from', 'rate_percent'}:
            raise ValueError('invalid v1 tier keys')
        min_cents = _money_cents(tier['from'])
        rate_bps = _percent_bps(tier['rate_percent'], 'rate_percent', 10000)
        tiers.append({'min_cents': min_cents, 'rate_bps': rate_bps})
    discounts = data['discounts']
    if not isinstance(discounts, dict) or set(discounts) != {'multi'}:
        raise ValueError('invalid v1 discounts')
    discount_bps = _discount_bps(discounts['multi'])
    flags_raw = data.get('flags', {})
    if not isinstance(flags_raw, dict):
        raise ValueError('invalid v1 flags')
    if set(flags_raw) - {'auto_renew', 'paperless'}:
        raise ValueError('unknown v1 flag keys')
    auto_renew = _legacy_bool(flags_raw.get('auto_renew', False), 'auto_renew')
    paperless = _legacy_bool(flags_raw.get('paperless', False), 'paperless')
    return _validate_v3({
        'schema_version': 2,
        'policy': {'term_months': term, 'grace_days': grace},
        'premium': {
            'base_cents': base_cents,
            'currency': currency.strip().upper(),
            'tiers': tiers,
        },
        'discounts': {'multi_policy_bps': discount_bps},
        'flags': {'auto_renew': auto_renew, 'paperless': paperless},
    })


def migrate_policy_config(config):
    if not isinstance(config, dict):
        raise ValueError('config must be a dict')
    has_version = 'version' in config
    has_schema = 'schema_version' in config
    if has_version == has_schema:
        raise ValueError('config must have exactly one version key')
    if has_version:
        version = config['version']
        if isinstance(version, bool) or version != 1:
            raise ValueError('unsupported legacy version')
        return _from_v1(config)
    version = config['schema_version']
    if isinstance(version, bool) or version not in (2, 3):
        raise ValueError('unsupported schema version')
    return _validate_v3(config)
""",
        r"""
# Legacy insurance rating config migrator is not implemented yet.

def migrate_policy_config(config):
    raise NotImplementedError('policy config migration not implemented')
""",
        r"""
import unittest
from policy_config import migrate_policy_config


class PolicyConfigVisibleTests(unittest.TestCase):
    def test_v1_migration(self):
        legacy = {
            'version': 1,
            'policy': {'term': '12m', 'grace': '30d'},
            'premium': {
                'base': '500.00',
                'currency': 'usd',
                'tiers': [{'from': '0', 'rate_percent': '1.0'}],
            },
            'discounts': {'multi': '10%'},
        }
        self.assertEqual(
            migrate_policy_config(legacy),
            {
                'schema_version': 3,
                'policy': {'term_months': 12, 'grace_days': 30},
                'premium': {
                    'base_cents': 50000, 'currency': 'USD',
                    'tiers': [{'min_cents': 0, 'rate_bps': 100}],
                },
                'discounts': {'multi_policy_bps': 1000},
                'flags': {'auto_renew': False, 'paperless': False},
            },
        )

    def test_v2_migration(self):
        v2 = {
            'schema_version': 2,
            'policy': {'term_months': 6, 'grace_days': 15},
            'premium': {
                'base_cents': 100, 'currency': 'USD',
                'tiers': [{'min_cents': 0, 'rate_bps': 50}],
            },
            'discounts': {'multi_policy_bps': 0},
            'flags': {'auto_renew': True, 'paperless': False},
        }
        result = migrate_policy_config(v2)
        self.assertEqual(result['schema_version'], 3)
        self.assertEqual(result['flags'], {'auto_renew': True, 'paperless': False})

    def test_unsupported_version_rejected(self):
        with self.assertRaises(ValueError):
            migrate_policy_config({'schema_version': 4})
""",
        r"""
import unittest
from policy_config import migrate_policy_config


class PolicyConfigHiddenTests(unittest.TestCase):
    def v1(self):
        return {
            'version': 1,
            'policy': {'term': '6m', 'grace': '15d'},
            'premium': {
                'base': '100.5', 'currency': 'eur',
                'tiers': [
                    {'from': '500', 'rate_percent': '1.25'},
                    {'from': '0', 'rate_percent': '0.5'},
                ],
            },
            'discounts': {'multi': '12.5%'},
            'flags': {'auto_renew': 'yes', 'paperless': '0'},
        }

    def test_v1_tiers_sorted_and_flags_parsed(self):
        result = migrate_policy_config(self.v1())
        self.assertEqual(result['premium']['base_cents'], 10050)
        self.assertEqual(result['premium']['currency'], 'EUR')
        self.assertEqual(
            result['premium']['tiers'],
            [{'min_cents': 0, 'rate_bps': 50}, {'min_cents': 50000, 'rate_bps': 125}],
        )
        self.assertEqual(result['discounts']['multi_policy_bps'], 1250)
        self.assertEqual(result['flags'], {'auto_renew': True, 'paperless': False})

    def test_v1_validation_errors(self):
        bad_changes = [
            {'premium': {'base': '$500', 'currency': 'usd', 'tiers': [{'from': '0', 'rate_percent': '1'}]}},
            {'premium': {'base': '500.123', 'currency': 'usd', 'tiers': [{'from': '0', 'rate_percent': '1'}]}},
            {'premium': {'base': '500', 'currency': 'usd', 'tiers': [{'from': '0', 'rate_percent': '1.234'}]}},
            {'premium': {'base': '500', 'currency': 'usd', 'tiers': [{'from': '10', 'rate_percent': '1'}]}},
            {'discounts': {'multi': '50.01%'}},
            {'discounts': {'multi': '10'}},
            {'policy': {'term': '0m', 'grace': '30d'}},
            {'policy': {'term': '12y', 'grace': '30d'}},
        ]
        for changes in bad_changes:
            data = self.v1()
            data.update(changes)
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    migrate_policy_config(data)

    def test_v2_v3_strictness(self):
        good = {
            'schema_version': 2,
            'policy': {'term_months': 12, 'grace_days': 0},
            'premium': {
                'base_cents': 0, 'currency': 'usd',
                'tiers': [
                    {'min_cents': 100, 'rate_bps': 10},
                    {'min_cents': 0, 'rate_bps': 5},
                ],
            },
            'discounts': {'multi_policy_bps': 5000},
            'flags': {'auto_renew': False, 'paperless': True},
        }
        result = migrate_policy_config(good)
        self.assertEqual(result['premium']['currency'], 'USD')
        self.assertEqual([t['min_cents'] for t in result['premium']['tiers']], [0, 100])
        idempotent = dict(result)
        self.assertEqual(migrate_policy_config(idempotent), result)
        bad_variants = []
        variant = {**good, 'flags': {'auto_renew': 'yes', 'paperless': True}}
        bad_variants.append(variant)
        variant = {**good, 'premium': {**good['premium'], 'tiers': [
            {'min_cents': 10, 'rate_bps': 1}, {'min_cents': 10, 'rate_bps': 2}]}}
        bad_variants.append(variant)
        variant = {**good, 'schema_version': 2, 'extra': 1}
        bad_variants.append(variant)
        variant = {**good, 'policy': {'term_months': True, 'grace_days': 0}}
        bad_variants.append(variant)
        variant = {**good, 'discounts': {'multi_policy_bps': 5001}}
        bad_variants.append(variant)
        variant = {**good, 'version': 1}
        bad_variants.append(variant)
        for variant in bad_variants:
            with self.subTest(variant=variant):
                with self.assertRaises(ValueError):
                    migrate_policy_config(variant)
""",
    )


# =====================================================================
# BANK D
# =====================================================================

def bank_d():
    # -------------------------------------------------------------
    # D migration-02 retail: legacy price file -> canonical records
    # -------------------------------------------------------------
    add_task(
        'D', 0, 'price_file',
        'Migrate legacy retail price files to canonical price records',
        r"""
A retailer is migrating legacy comma-separated price files in `price_file.py`.
Implement `migrate_price_file(text)` returning canonical records.

Parsing rules:
- Parse with the standard `csv` module using `,` as delimiter.
- Ignore rows where every cell is empty after stripping whitespace.
- The first non-empty row must be a header whose 5 stripped cells equal
  `sku`, `dept`, `price`, `tax_code`, `effective` case-insensitively; else
  raise `ValueError`. A header-only file returns `[]`.
- Every data row must have exactly 5 cells (strip each); otherwise raise
  `ValueError`.

Field rules:
- `sku`: strip and uppercase; must match `[A-Z]{3}\d{4}`. Duplicate normalized
  SKUs raise `ValueError`.
- `dept`: ASCII digits, 1 or 2 digits, integer 1..99 (leading zeros allowed,
  e.g. `07` -> 7). Output `department` as int.
- `price`: legacy integer cents with optional trailing `c` or `C`, digits
  only before the suffix, 0..999999 inclusive. Reject decimal points,
  currency symbols, signs, or other characters. Output `price_cents` as int.
- `tax_code`: strip and uppercase; map `T` -> `taxable`, `E` -> `exempt`,
  `Z` -> `zero_rated`; unknown values raise `ValueError`. Output key `tax`.
- `effective`: legacy `YYYYMMDD` (8 digits, real date, year 1900..2100);
  output ISO `YYYY-MM-DD`.

Return records sorted by `sku`, each with keys `sku`, `department` (int),
`price_cents` (int), `tax` (str), `effective` (str).
Malformed input raises `ValueError`.
""",
        'price_file.py',
        r"""
import csv
import io
import re
from datetime import date

_HEADER = ['sku', 'dept', 'price', 'tax_code', 'effective']
_SKU_RE = re.compile(r'[A-Z]{3}\d{4}')
_PRICE_RE = re.compile(r'(\d+)[cC]?')
_TAX = {'T': 'taxable', 'E': 'exempt', 'Z': 'zero_rated'}


def _parse_date(raw):
    if not re.fullmatch(r'\d{8}', raw):
        raise ValueError('invalid effective date: ' + raw)
    year = int(raw[:4])
    month = int(raw[4:6])
    day = int(raw[6:8])
    if year < 1900 or year > 2100:
        raise ValueError('year out of range')
    try:
        value = date(year, month, day)
    except ValueError:
        raise ValueError('invalid effective date: ' + raw)
    return value.strftime('%Y-%m-%d')


def migrate_price_file(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    rows = []
    for raw in csv.reader(io.StringIO(text), delimiter=','):
        cells = [cell.strip() for cell in raw]
        if not any(cells):
            continue
        rows.append(cells)
    if not rows:
        raise ValueError('missing header')
    header = [cell.lower() for cell in rows[0]]
    if header != _HEADER:
        raise ValueError('invalid header: %r' % (rows[0],))
    output = []
    seen_skus = set()
    for cells in rows[1:]:
        if len(cells) != 5:
            raise ValueError('expected 5 columns')
        sku_raw, dept_raw, price_raw, tax_raw, effective_raw = cells
        sku = sku_raw.upper()
        if not _SKU_RE.fullmatch(sku):
            raise ValueError('invalid sku: ' + sku_raw)
        if sku in seen_skus:
            raise ValueError('duplicate sku: ' + sku)
        seen_skus.add(sku)
        if not re.fullmatch(r'\d{1,2}', dept_raw):
            raise ValueError('invalid department: ' + dept_raw)
        department = int(dept_raw)
        if department < 1 or department > 99:
            raise ValueError('department out of range')
        price_match = _PRICE_RE.fullmatch(price_raw)
        if not price_match:
            raise ValueError('invalid price: ' + price_raw)
        price_cents = int(price_match.group(1))
        if price_cents > 999999:
            raise ValueError('price out of range')
        tax_key = tax_raw.upper()
        if tax_key not in _TAX:
            raise ValueError('invalid tax code: ' + tax_raw)
        effective = _parse_date(effective_raw)
        output.append({
            'sku': sku,
            'department': department,
            'price_cents': price_cents,
            'tax': _TAX[tax_key],
            'effective': effective,
        })
    output.sort(key=lambda row: row['sku'])
    return output
""",
        r"""
# Legacy retail price file migrator is not implemented yet.

def migrate_price_file(text):
    raise NotImplementedError('price file migration not implemented')
""",
        r"""
import unittest
from price_file import migrate_price_file


class PriceFileVisibleTests(unittest.TestCase):
    def test_basic_migration(self):
        text = (
            "SKU,dept,price,tax_code,effective\n"
            "zzz0002,07,1299c,T,20240131\n"
            "AAA0001,3,0,E,20240229\n"
        )
        self.assertEqual(
            migrate_price_file(text),
            [
                {'sku': 'AAA0001', 'department': 3, 'price_cents': 0,
                 'tax': 'exempt', 'effective': '2024-02-29'},
                {'sku': 'ZZZ0002', 'department': 7, 'price_cents': 1299,
                 'tax': 'taxable', 'effective': '2024-01-31'},
            ],
        )

    def test_duplicate_sku_rejected(self):
        text = "sku,dept,price,tax_code,effective\naaa0001,1,100,T,20240101\nAAA0001,2,200,E,20240102\n"
        with self.assertRaises(ValueError):
            migrate_price_file(text)

    def test_missing_header_rejected(self):
        with self.assertRaises(ValueError):
            migrate_price_file("AAA0001,1,100,T,20240101\n")
""",
        r"""
import unittest
from price_file import migrate_price_file


def wrap(row):
    return "sku,dept,price,tax_code,effective\n" + row + "\n"


class PriceFileHiddenTests(unittest.TestCase):
    def test_price_forms_and_bounds(self):
        result = migrate_price_file(wrap("AAA0001,01,999999C,Z,20240101"))
        self.assertEqual(result[0]['price_cents'], 999999)
        self.assertEqual(result[0]['department'], 1)
        self.assertEqual(result[0]['tax'], 'zero_rated')
        for price in ('1000000', '12.99', '$100', '-1', '12c3', ''):
            with self.subTest(price=price):
                with self.assertRaises(ValueError):
                    migrate_price_file(wrap("AAA0001,1,%s,T,20240101" % price))

    def test_dates_and_departments(self):
        for raw in ('20230229', '20241301', '18991231', '2024011', '2024-01-01'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    migrate_price_file(wrap("AAA0001,1,100,T,%s" % raw))
        for dept in ('0', '100', '-1', 'x'):
            with self.subTest(dept=dept):
                with self.assertRaises(ValueError):
                    migrate_price_file(wrap("AAA0001,%s,100,T,20240101" % dept))

    def test_header_blank_rows_and_columns(self):
        self.assertEqual(
            migrate_price_file("\nSKU,DEPT,PRICE,TAX_CODE,EFFECTIVE\n\n"),
            [],
        )
        with self.assertRaises(ValueError):
            migrate_price_file("SKU;DEPT;PRICE;TAX_CODE;EFFECTIVE\n")
        with self.assertRaises(ValueError):
            migrate_price_file("sku,dept,price,tax_code\n")
        with self.assertRaises(ValueError):
            migrate_price_file(wrap("AAA0001,1,10,T,20240101,extra"))
        rows = migrate_price_file(
            "SKU,DEPT,PRICE,TAX_CODE,EFFECTIVE\n\nAAA0001,1,10,T,20240101\n"
        )
        self.assertEqual(len(rows), 1)
""",
    )

    # -------------------------------------------------------------
    # D migration-03 pharmacy: legacy prescription records
    # -------------------------------------------------------------
    add_task(
        'D', 1, 'prescriptions',
        'Migrate legacy pharmacy prescription records with dose validation',
        r"""
A pharmacy is migrating legacy prescription records in `prescriptions.py`.
Implement `migrate_prescriptions(records)` returning canonical records.

Each input record is a dict requiring keys `rx_id`, `patient`, `drug`,
`dose_mg`, `frequency`, `days`; optional key `refills` defaults to 0.
Extra keys are ignored.

Drug table (legacy code -> generic name, max daily mg):
- `AMOX500` -> `amoxicillin`, 4000
- `LISI10` -> `lisinopril`, 40
- `METF500` -> `metformin`, 2000
- `ATOR20` -> `atorvastatin`, 80

Field rules (codes are stripped and uppercased):
- `rx_id`: must match `RX-\d{6}`; duplicate ids raise `ValueError`.
- `patient`: must match `P-\d{5}`.
- `drug`: must be in the table; unknown drugs raise `ValueError`.
- `dose_mg`: int or digit-only string, integer 1..(drug max daily mg).
  Booleans are invalid.
- `frequency`: case-insensitive mapping:
  `QD` -> `once_daily` (1 dose/day), `BID` -> `twice_daily` (2),
  `TID` -> `three_times_daily` (3), `QID` -> `four_times_daily` (4),
  `PRN` -> `as_needed` (no fixed daily dose).
  For scheduled frequencies, `dose_mg * doses_per_day` must be <= the drug's
  max daily mg; otherwise raise `ValueError`.
- `days`: int or digit-only string, 1..90 -> `duration_days`.
- `refills`: int or digit-only string, 0..12 -> `refills`.

Return records sorted by `rx_id`, each with keys:
`rx_id`, `patient`, `drug` (generic name), `dose_mg` (int), `frequency` (str),
`doses_per_day` (int|None), `daily_dose_mg` (int|None),
`duration_days` (int), `refills` (int).
Malformed input raises `ValueError`.
""",
        'prescriptions.py',
        r"""
import re

_DRUGS = {
    'AMOX500': ('amoxicillin', 4000),
    'LISI10': ('lisinopril', 40),
    'METF500': ('metformin', 2000),
    'ATOR20': ('atorvastatin', 80),
}
_FREQ = {
    'QD': ('once_daily', 1),
    'BID': ('twice_daily', 2),
    'TID': ('three_times_daily', 3),
    'QID': ('four_times_daily', 4),
    'PRN': ('as_needed', None),
}
_RX_RE = re.compile(r'RX-\d{6}')
_PATIENT_RE = re.compile(r'P-\d{5}')


def _parse_int(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError('invalid ' + label)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid ' + label)
    if number < low or number > high:
        raise ValueError(label + ' out of range')
    return number


def migrate_prescriptions(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    output = []
    seen_rx = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('rx_id', 'patient', 'drug', 'dose_mg', 'frequency', 'days'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        if not isinstance(record['rx_id'], str) or not isinstance(record['patient'], str):
            raise ValueError('rx_id and patient must be strings')
        rx_id = record['rx_id'].strip().upper()
        if not _RX_RE.fullmatch(rx_id):
            raise ValueError('invalid rx_id: ' + record['rx_id'])
        if rx_id in seen_rx:
            raise ValueError('duplicate rx_id: ' + rx_id)
        seen_rx.add(rx_id)
        patient = record['patient'].strip().upper()
        if not _PATIENT_RE.fullmatch(patient):
            raise ValueError('invalid patient: ' + record['patient'])
        drug_raw = record['drug']
        if not isinstance(drug_raw, str):
            raise ValueError('drug must be a string')
        drug_key = drug_raw.strip().upper()
        if drug_key not in _DRUGS:
            raise ValueError('unknown drug: ' + drug_raw)
        generic, max_daily = _DRUGS[drug_key]
        dose = _parse_int(record['dose_mg'], 1, max_daily, 'dose_mg')
        freq_raw = record['frequency']
        if not isinstance(freq_raw, str):
            raise ValueError('frequency must be a string')
        freq_key = freq_raw.strip().upper()
        if freq_key not in _FREQ:
            raise ValueError('unknown frequency: ' + freq_raw)
        freq_name, doses = _FREQ[freq_key]
        if doses is None:
            daily_dose = None
        else:
            daily_dose = dose * doses
            if daily_dose > max_daily:
                raise ValueError('daily dose exceeds maximum')
        duration = _parse_int(record['days'], 1, 90, 'days')
        refills = _parse_int(record.get('refills', 0), 0, 12, 'refills')
        output.append({
            'rx_id': rx_id,
            'patient': patient,
            'drug': generic,
            'dose_mg': dose,
            'frequency': freq_name,
            'doses_per_day': doses,
            'daily_dose_mg': daily_dose,
            'duration_days': duration,
            'refills': refills,
        })
    output.sort(key=lambda row: row['rx_id'])
    return output
""",
        r"""
# Legacy pharmacy prescription migrator is not implemented yet.

def migrate_prescriptions(records):
    raise NotImplementedError('prescription migration not implemented')
""",
        r"""
import unittest
from prescriptions import migrate_prescriptions


class PrescriptionsVisibleTests(unittest.TestCase):
    def test_basic_migration(self):
        records = [
            {'rx_id': 'rx-000002', 'patient': 'p-00001', 'drug': 'lisi10',
             'dose_mg': '10', 'frequency': 'bid', 'days': '30'},
            {'rx_id': 'RX-000001', 'patient': 'P-00002', 'drug': 'AMOX500',
             'dose_mg': 500, 'frequency': 'TID', 'days': 7, 'refills': 1},
        ]
        self.assertEqual(
            migrate_prescriptions(records),
            [
                {'rx_id': 'RX-000001', 'patient': 'P-00002', 'drug': 'amoxicillin',
                 'dose_mg': 500, 'frequency': 'three_times_daily',
                 'doses_per_day': 3, 'daily_dose_mg': 1500,
                 'duration_days': 7, 'refills': 1},
                {'rx_id': 'RX-000002', 'patient': 'P-00001', 'drug': 'lisinopril',
                 'dose_mg': 10, 'frequency': 'twice_daily',
                 'doses_per_day': 2, 'daily_dose_mg': 20,
                 'duration_days': 30, 'refills': 0},
            ],
        )

    def test_daily_dose_limit_rejected(self):
        records = [
            {'rx_id': 'RX-000001', 'patient': 'P-00001', 'drug': 'LISI10',
             'dose_mg': 20, 'frequency': 'TID', 'days': 30},
        ]
        with self.assertRaises(ValueError):
            migrate_prescriptions(records)

    def test_unknown_drug_rejected(self):
        records = [
            {'rx_id': 'RX-000001', 'patient': 'P-00001', 'drug': 'NOPE',
             'dose_mg': 10, 'frequency': 'QD', 'days': 30},
        ]
        with self.assertRaises(ValueError):
            migrate_prescriptions(records)
""",
        r"""
import unittest
from prescriptions import migrate_prescriptions


def rx(**updates):
    base = {'rx_id': 'RX-000001', 'patient': 'P-00001', 'drug': 'METF500',
            'dose_mg': 500, 'frequency': 'BID', 'days': 30}
    base.update(updates)
    return base


class PrescriptionsHiddenTests(unittest.TestCase):
    def test_frequencies_and_prn(self):
        rows = migrate_prescriptions([
            rx(rx_id='RX-000001', frequency='QD'),
            rx(rx_id='RX-000002', frequency='QID'),
            rx(rx_id='RX-000003', frequency='PRN'),
        ])
        self.assertEqual([r['frequency'] for r in rows],
                         ['once_daily', 'four_times_daily', 'as_needed'])
        self.assertEqual([r['doses_per_day'] for r in rows], [1, 4, None])
        self.assertEqual([r['daily_dose_mg'] for r in rows], [500, 2000, None])

    def test_limits_and_bounds(self):
        with self.assertRaises(ValueError):
            migrate_prescriptions([rx(rx_id='RX-000001', dose_mg=2500)])
        with self.assertRaises(ValueError):
            migrate_prescriptions([rx(rx_id='RX-000001', dose_mg=1001, frequency='BID')])
        for field, value in (('days', 0), ('days', 91), ('refills', 13),
                             ('refills', -1), ('dose_mg', 'x'), ('dose_mg', True)):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    migrate_prescriptions([rx(**{field: value})])

    def test_ids_duplicates_and_missing(self):
        with self.assertRaises(ValueError):
            migrate_prescriptions([rx(), rx(rx_id='rx-000001')])
        with self.assertRaises(ValueError):
            migrate_prescriptions([rx(patient='P-1')])
        with self.assertRaises(ValueError):
            migrate_prescriptions([rx(rx_id='RX-1')])
        bad = rx()
        del bad['days']
        with self.assertRaises(ValueError):
            migrate_prescriptions([bad])

    def test_ator_and_amox_doses_and_sorting(self):
        rows = migrate_prescriptions([
            rx(rx_id='RX-000009', drug='ator20', dose_mg=20, frequency='QID'),
            rx(rx_id='RX-000002', drug='amox500', dose_mg=1000, frequency='QID'),
        ])
        self.assertEqual([r['rx_id'] for r in rows], ['RX-000002', 'RX-000009'])
        self.assertEqual([r['daily_dose_mg'] for r in rows], [4000, 80])
""",
    )

    # -------------------------------------------------------------
    # D migration-04 archive: XML catalog migration
    # -------------------------------------------------------------
    add_task(
        'D', 2, 'archive_xml',
        'Migrate legacy archive XML catalog records to structured JSON',
        r"""
An archive is migrating legacy XML catalog data in `archive_xml.py`. Implement
`migrate_archive_xml(xml_text)` returning canonical records.

XML structure:
```
<catalog version="1">
  <item accession="ARC-2024-001" status="AVAILABLE">
    <title>Title text</title>
    <dates><start>1890-01-02</start><end>1890-12-31</end></dates>
    <tags><tag>photo</tag><tag>glass</tag></tags>
  </item>
</catalog>
```
Rules:
- Parse with `xml.etree.ElementTree`. Well-formed XML is required; parse
  errors or non-string input raise `ValueError`.
- Root tag must be `catalog` with exactly attribute `version="1"`; otherwise
  raise `ValueError`. Direct children of root must all be `item` (an empty
  catalog is allowed and returns `[]`).
- Each `item` must have exactly attributes `accession` and `status`:
  - `accession`: must match `ARC-\d{4}-\d{3}`; duplicate accessions raise
    `ValueError`.
  - `status`: strip and uppercase; map `AVAILABLE` -> `available`,
    `OUT` -> `checked_out`, `LOST` -> `lost`, `MISSING` -> `missing`;
    unknown values raise `ValueError`.
- Allowed item children: exactly one `title`, exactly one `dates`, and at
  most one `tags`; unknown or duplicate child tags raise `ValueError`.
- `title`: must have no child elements; collapse whitespace and strip; must
  be non-empty.
- `dates`: must contain exactly one `start` and zero or one `end` child (no
  other children), each with no nested elements. Date text is strict
  `YYYY-MM-DD`, real date, year 1000..2100. If `end` is present it must be
  >= `start`. Output `date_range`: `{"start": str, "end": str|None}`.
- `tags`: if present, may contain only `tag` children (no other tags, no
  nested elements). Each tag text is collapsed/stripped/lowercased and must
  be non-empty; de-duplicate and sort ascending. Missing `tags` yields `[]`.

Return records sorted by `id` (the accession), each with keys `id`, `status`,
`title`, `date_range`, `tags`.
""",
        'archive_xml.py',
        r"""
import re
import xml.etree.ElementTree as ET
from datetime import date

_ACC_RE = re.compile(r'ARC-\d{4}-\d{3}')
_DATE_RE = re.compile(r'\d{4}-\d{2}-\d{2}')
_STATUS = {
    'AVAILABLE': 'available',
    'OUT': 'checked_out',
    'LOST': 'lost',
    'MISSING': 'missing',
}


def _require_text_only(elem, label):
    if len(elem) != 0:
        raise ValueError(label + ' must not contain child elements')
    return elem.text or ''


def _parse_date_text(raw, label):
    text = raw.strip()
    if not _DATE_RE.fullmatch(text):
        raise ValueError('invalid ' + label + ' date: ' + raw)
    year, month, day = (int(part) for part in text.split('-'))
    if year < 1000 or year > 2100:
        raise ValueError(label + ' date out of range')
    try:
        value = date(year, month, day)
    except ValueError:
        raise ValueError('invalid ' + label + ' date: ' + raw)
    return '%04d-%02d-%02d' % (value.year, value.month, value.day)


def migrate_archive_xml(xml_text):
    if not isinstance(xml_text, str):
        raise ValueError('xml_text must be a string')
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        raise ValueError('malformed XML')
    if root.tag != 'catalog':
        raise ValueError('root must be catalog')
    if dict(root.attrib) != {'version': '1'}:
        raise ValueError('catalog must have version="1" only')
    output = []
    seen = set()
    for item in root:
        if item.tag != 'item':
            raise ValueError('unexpected root child: ' + item.tag)
        if set(item.attrib) != {'accession', 'status'}:
            raise ValueError('item requires exactly accession and status attributes')
        accession = item.attrib['accession'].strip()
        if not _ACC_RE.fullmatch(accession):
            raise ValueError('invalid accession: ' + accession)
        if accession in seen:
            raise ValueError('duplicate accession: ' + accession)
        seen.add(accession)
        status_raw = item.attrib['status'].strip().upper()
        if status_raw not in _STATUS:
            raise ValueError('invalid status: ' + item.attrib['status'])
        title_elem = None
        dates_elem = None
        tags_elem = None
        for child in item:
            if child.tag == 'title':
                if title_elem is not None:
                    raise ValueError('duplicate title element')
                title_elem = child
            elif child.tag == 'dates':
                if dates_elem is not None:
                    raise ValueError('duplicate dates element')
                dates_elem = child
            elif child.tag == 'tags':
                if tags_elem is not None:
                    raise ValueError('duplicate tags element')
                tags_elem = child
            else:
                raise ValueError('unknown item child: ' + child.tag)
        if title_elem is None or dates_elem is None:
            raise ValueError('item requires title and dates')
        title = ' '.join(_require_text_only(title_elem, 'title').split())
        if not title:
            raise ValueError('empty title')
        start_text = None
        end_text = None
        for child in dates_elem:
            if child.tag == 'start':
                if start_text is not None:
                    raise ValueError('duplicate start element')
                start_text = _require_text_only(child, 'start')
            elif child.tag == 'end':
                if end_text is not None:
                    raise ValueError('duplicate end element')
                end_text = _require_text_only(child, 'end')
            else:
                raise ValueError('unknown dates child: ' + child.tag)
        if start_text is None:
            raise ValueError('dates requires start')
        start = _parse_date_text(start_text, 'start')
        end = _parse_date_text(end_text, 'end') if end_text is not None else None
        if end is not None and end < start:
            raise ValueError('end date before start date')
        tags = []
        if tags_elem is not None:
            seen_tags = set()
            for child in tags_elem:
                if child.tag != 'tag':
                    raise ValueError('unknown tags child: ' + child.tag)
                raw_tag = _require_text_only(child, 'tag')
                tag = ' '.join(raw_tag.split()).lower()
                if not tag:
                    raise ValueError('empty tag')
                if tag not in seen_tags:
                    seen_tags.add(tag)
                    tags.append(tag)
            tags.sort()
        output.append({
            'id': accession,
            'status': _STATUS[status_raw],
            'title': title,
            'date_range': {'start': start, 'end': end},
            'tags': tags,
        })
    output.sort(key=lambda row: row['id'])
    return output
""",
        r"""
# Legacy archive XML migrator is not implemented yet.

def migrate_archive_xml(xml_text):
    raise NotImplementedError('archive XML migration not implemented')
""",
        r"""
import unittest
from archive_xml import migrate_archive_xml


class ArchiveXmlVisibleTests(unittest.TestCase):
    def test_basic_archive(self):
        xml = (
            '<catalog version="1">'
            '<item accession="ARC-2024-002" status="OUT">'
            '<title>  Glass   Plate </title>'
            '<dates><start>1890-01-02</start></dates>'
            '<tags><tag>Glass</tag><tag>photo</tag><tag>glass</tag></tags>'
            '</item>'
            '<item accession="ARC-2024-001" status="available">'
            '<title>&amp; Bowl</title>'
            '<dates><start>1900-01-01</start><end>1900-12-31</end></dates>'
            '</item>'
            '</catalog>'
        )
        self.assertEqual(
            migrate_archive_xml(xml),
            [
                {'id': 'ARC-2024-001', 'status': 'available', 'title': '& Bowl',
                 'date_range': {'start': '1900-01-01', 'end': '1900-12-31'},
                 'tags': []},
                {'id': 'ARC-2024-002', 'status': 'checked_out', 'title': 'Glass Plate',
                 'date_range': {'start': '1890-01-02', 'end': None},
                 'tags': ['glass', 'photo']},
            ],
        )

    def test_malformed_xml_rejected(self):
        with self.assertRaises(ValueError):
            migrate_archive_xml('<catalog version="1"><item>')

    def test_unknown_status_rejected(self):
        xml = (
            '<catalog version="1"><item accession="ARC-2024-001" status="BROKEN">'
            '<title>X</title><dates><start>1900-01-01</start></dates></item></catalog>'
        )
        with self.assertRaises(ValueError):
            migrate_archive_xml(xml)
""",
        r"""
import unittest
from archive_xml import migrate_archive_xml


def item(accession='ARC-2024-001', status='AVAILABLE', title='<title>X</title>',
         dates='<dates><start>1900-01-01</start></dates>', tags=''):
    return '<item accession="%s" status="%s">%s%s%s</item>' % (
        accession, status, title, dates, tags)


def catalog(*items):
    return '<catalog version="1">' + ''.join(items) + '</catalog>'


class ArchiveXmlHiddenTests(unittest.TestCase):
    def test_empty_catalog_and_root_checks(self):
        self.assertEqual(migrate_archive_xml(catalog()), [])
        for xml in ('<catalog version="2"/>', '<catalog/>',
                    '<root version="1"/>',
                    '<catalog version="1" extra="x"/>',
                    '<catalog version="1"><other/></catalog>'):
            with self.subTest(xml=xml):
                with self.assertRaises(ValueError):
                    migrate_archive_xml(xml)

    def test_dates_and_tags_validation(self):
        row = migrate_archive_xml(catalog(
            item(dates='<dates><start>1900-02-28</start><end>1900-02-28</end></dates>',
                 tags='<tags><tag> Z </tag><tag>a</tag><tag>Z</tag></tags>')
        ))[0]
        self.assertEqual(row['date_range']['end'], '1900-02-28')
        self.assertEqual(row['tags'], ['a', 'z'])
        bad_items = [
            item(dates='<dates><start>1900-02-30</start></dates>'),
            item(dates='<dates><start>1900-01-02</start><end>1900-01-01</end></dates>'),
            item(dates='<dates></dates>'),
            item(dates='<dates><start>1900-01-01</start><end>1900-01-02</end><x/></dates>'),
            item(tags='<tags><tag>  </tag></tags>'),
            item(tags='<tags><other>x</other></tags>'),
            item(title='<title>A</title><title>B</title>'),
            item(title='<title><b>A</b></title>'),
        ]
        for bad in bad_items:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    migrate_archive_xml(catalog(bad))

    def test_duplicates_attrs_and_sorting(self):
        with self.assertRaises(ValueError):
            migrate_archive_xml(catalog(item(), item()))
        with self.assertRaises(ValueError):
            migrate_archive_xml('<catalog version="1"><item accession="ARC-2024-001"/></catalog>')
        with self.assertRaises(ValueError):
            migrate_archive_xml(catalog(item(accession='ARC-24-001')))
        xml = catalog(
            item(accession='ARC-2024-002', title='<title>B</title>'),
            item(accession='ARC-2024-001', title='<title>A</title>'),
        )
        rows = migrate_archive_xml(xml)
        self.assertEqual([r['id'] for r in rows], ['ARC-2024-001', 'ARC-2024-002'])
""",
    )

    # -------------------------------------------------------------
    # D migration-05 shipping: rate table config v1 -> v2
    # -------------------------------------------------------------
    add_task(
        'D', 3, 'shipping_rates',
        'Migrate legacy shipping rate tables to normalized schema v2',
        r"""
A shipping company is migrating legacy rate-table dicts in
`shipping_rates.py`. Implement `migrate_rate_table(data)` returning schema v2.

Legacy input dict allowed/required keys:
- `id` (required): string; strip and lowercase; must match
  `[a-z0-9][a-z0-9-]{2,31}` after lowering.
- `currency` (required): 3 ASCII letters; output uppercased.
- `zones` (required): non-empty list of dicts with exact keys `code`,
  `countries`, `surcharge`.
  - `code`: single ASCII letter, normalized uppercase; must be unique.
  - `countries`: non-empty list of 2-letter codes, strip/uppercase; each
    country may appear at most once overall (duplicate within a zone or across
    zones raises `ValueError`). Output sorted ascending.
  - `surcharge`: non-negative decimal dollars string with up to 2 fractional
    digits (no `$` or commas) -> `surcharge_cents` int.
  - Sort output zones by `code`.
- `weight_bands` (required): non-empty list of dicts with exact keys
  `max_kg`, `base`, `per_kg`.
  - `max_kg`: positive decimal string with up to 3 fractional digits ->
    integer grams (`* 1000`), max 1000000 grams.
  - `base`, `per_kg`: non-negative dollar strings with up to 2 decimals ->
    integer cents.
  - Sort output bands by `max_grams`; thresholds must be strictly increasing
    after sorting (duplicate thresholds raise `ValueError`). Output key is
    `bands`, entries have keys `max_grams`, `base_cents`, `per_kg_cents`.
- `free_shipping_threshold` (optional): if absent, `None`, or the string
  `none` (case-insensitive) -> `None`; otherwise a non-negative dollar string
  with up to 2 decimals -> integer cents.
- Unknown keys at top level, zone level, or band level raise `ValueError`;
  missing required keys raise `ValueError`.

Output:
```
{
  "schema_version": 2,
  "id": str,
  "currency": str,
  "zones": [{"code": str, "countries": [str, ...], "surcharge_cents": int}],
  "bands": [{"max_grams": int, "base_cents": int, "per_kg_cents": int}],
  "free_shipping_threshold_cents": int | None
}
```
""",
        'shipping_rates.py',
        r"""
import re

_ID_RE = re.compile(r'[a-z0-9][a-z0-9-]{2,31}')
_CURRENCY_RE = re.compile(r'[A-Za-z]{3}')
_COUNTRY_RE = re.compile(r'[A-Za-z]{2}')
_ZONE_CODE_RE = re.compile(r'[A-Za-z]')
_MONEY_RE = re.compile(r'\d+(?:\.\d{1,2})?')
_KG_RE = re.compile(r'\d+(?:\.\d{1,3})?')


def _money_cents(raw, label):
    if not isinstance(raw, str):
        raise ValueError(label + ' must be a string')
    text = raw.strip()
    if not _MONEY_RE.fullmatch(text):
        raise ValueError('invalid ' + label + ': ' + raw)
    whole, _, frac = text.partition('.')
    return int(whole) * 100 + int((frac or '').ljust(2, '0') or '0')


def _max_grams(raw):
    if not isinstance(raw, str):
        raise ValueError('max_kg must be a string')
    text = raw.strip()
    if not _KG_RE.fullmatch(text):
        raise ValueError('invalid max_kg: ' + raw)
    whole, _, frac = text.partition('.')
    grams = int(whole) * 1000 + int((frac or '').ljust(3, '0') or '0')
    if grams <= 0 or grams > 1000000:
        raise ValueError('max_kg out of range')
    return grams


def migrate_rate_table(data):
    if not isinstance(data, dict):
        raise ValueError('data must be a dict')
    allowed_top = {'id', 'currency', 'zones', 'weight_bands', 'free_shipping_threshold'}
    if set(data) - allowed_top:
        raise ValueError('unknown top-level keys')
    for key in ('id', 'currency', 'zones', 'weight_bands'):
        if key not in data:
            raise ValueError('missing key: ' + key)
    raw_id = data['id']
    if not isinstance(raw_id, str):
        raise ValueError('id must be a string')
    table_id = raw_id.strip().lower()
    if not _ID_RE.fullmatch(table_id):
        raise ValueError('invalid id: ' + raw_id)
    raw_currency = data['currency']
    if not isinstance(raw_currency, str) or not _CURRENCY_RE.fullmatch(raw_currency.strip()):
        raise ValueError('invalid currency')
    currency = raw_currency.strip().upper()

    zones_raw = data['zones']
    if not isinstance(zones_raw, list) or not zones_raw:
        raise ValueError('zones must be a non-empty list')
    zones = []
    seen_zone_codes = set()
    seen_countries = set()
    for zone in zones_raw:
        if not isinstance(zone, dict) or set(zone) != {'code', 'countries', 'surcharge'}:
            raise ValueError('invalid zone object')
        raw_code = zone['code']
        if not isinstance(raw_code, str) or not _ZONE_CODE_RE.fullmatch(raw_code.strip()):
            raise ValueError('invalid zone code')
        code = raw_code.strip().upper()
        if code in seen_zone_codes:
            raise ValueError('duplicate zone code: ' + code)
        seen_zone_codes.add(code)
        countries_raw = zone['countries']
        if not isinstance(countries_raw, list) or not countries_raw:
            raise ValueError('countries must be a non-empty list')
        countries = []
        local_seen = set()
        for country_raw in countries_raw:
            if not isinstance(country_raw, str) or not _COUNTRY_RE.fullmatch(country_raw.strip()):
                raise ValueError('invalid country code')
            country = country_raw.strip().upper()
            if country in local_seen:
                raise ValueError('duplicate country in zone: ' + country)
            if country in seen_countries:
                raise ValueError('country in multiple zones: ' + country)
            local_seen.add(country)
            seen_countries.add(country)
            countries.append(country)
        countries.sort()
        surcharge_cents = _money_cents(zone['surcharge'], 'surcharge')
        zones.append({
            'code': code,
            'countries': countries,
            'surcharge_cents': surcharge_cents,
        })
    zones.sort(key=lambda item: item['code'])

    bands_raw = data['weight_bands']
    if not isinstance(bands_raw, list) or not bands_raw:
        raise ValueError('weight_bands must be a non-empty list')
    bands = []
    for band in bands_raw:
        if not isinstance(band, dict) or set(band) != {'max_kg', 'base', 'per_kg'}:
            raise ValueError('invalid band object')
        max_grams = _max_grams(band['max_kg'])
        base_cents = _money_cents(band['base'], 'base')
        per_kg_cents = _money_cents(band['per_kg'], 'per_kg')
        bands.append({
            'max_grams': max_grams,
            'base_cents': base_cents,
            'per_kg_cents': per_kg_cents,
        })
    bands.sort(key=lambda item: item['max_grams'])
    for previous, current in zip(bands, bands[1:]):
        if current['max_grams'] <= previous['max_grams']:
            raise ValueError('duplicate weight threshold')

    threshold_raw = data.get('free_shipping_threshold')
    if threshold_raw is None or (isinstance(threshold_raw, str)
                                 and threshold_raw.strip().lower() == 'none'):
        threshold_cents = None
    else:
        threshold_cents = _money_cents(threshold_raw, 'free_shipping_threshold')
    return {
        'schema_version': 2,
        'id': table_id,
        'currency': currency,
        'zones': zones,
        'bands': bands,
        'free_shipping_threshold_cents': threshold_cents,
    }
""",
        r"""
# Legacy shipping rate table migrator is not implemented yet.

def migrate_rate_table(data):
    raise NotImplementedError('shipping rate migration not implemented')
""",
        r"""
import unittest
from shipping_rates import migrate_rate_table


class ShippingRatesVisibleTests(unittest.TestCase):
    def test_basic_migration(self):
        legacy = {
            'id': 'STD-2024',
            'currency': 'usd',
            'zones': [
                {'code': 'b', 'countries': ['ca', 'us'], 'surcharge': '1.50'},
            ],
            'weight_bands': [
                {'max_kg': '1', 'base': '5.00', 'per_kg': '1.50'},
            ],
            'free_shipping_threshold': '75.00',
        }
        self.assertEqual(
            migrate_rate_table(legacy),
            {
                'schema_version': 2,
                'id': 'std-2024',
                'currency': 'USD',
                'zones': [{'code': 'B', 'countries': ['CA', 'US'],
                           'surcharge_cents': 150}],
                'bands': [{'max_grams': 1000, 'base_cents': 500,
                           'per_kg_cents': 150}],
                'free_shipping_threshold_cents': 7500,
            },
        )

    def test_country_overlap_rejected(self):
        legacy = {
            'id': 'std', 'currency': 'USD',
            'zones': [
                {'code': 'A', 'countries': ['US'], 'surcharge': '0'},
                {'code': 'B', 'countries': ['us'], 'surcharge': '0'},
            ],
            'weight_bands': [{'max_kg': '1', 'base': '0', 'per_kg': '0'}],
        }
        with self.assertRaises(ValueError):
            migrate_rate_table(legacy)

    def test_bad_band_order_rejected(self):
        legacy = {
            'id': 'std', 'currency': 'USD',
            'zones': [{'code': 'A', 'countries': ['US'], 'surcharge': '0'}],
            'weight_bands': [
                {'max_kg': '2', 'base': '0', 'per_kg': '0'},
                {'max_kg': '02.000', 'base': '0', 'per_kg': '0'},
            ],
        }
        with self.assertRaises(ValueError):
            migrate_rate_table(legacy)
""",
        r"""
import unittest
from shipping_rates import migrate_rate_table


def base(**updates):
    data = {
        'id': 'std-1', 'currency': 'usd',
        'zones': [{'code': 'A', 'countries': ['US'], 'surcharge': '0'}],
        'weight_bands': [{'max_kg': '1', 'base': '5', 'per_kg': '1'}],
    }
    data.update(updates)
    return data


class ShippingRatesHiddenTests(unittest.TestCase):
    def test_bands_sorted_and_grams(self):
        data = base(weight_bands=[
            {'max_kg': '10.5', 'base': '10.25', 'per_kg': '2.5'},
            {'max_kg': '0.001', 'base': '0', 'per_kg': '0'},
            {'max_kg': '2', 'base': '5', 'per_kg': '1.25'},
        ])
        result = migrate_rate_table(data)
        self.assertEqual([b['max_grams'] for b in result['bands']], [1, 2000, 10500])
        self.assertEqual(result['bands'][2]['base_cents'], 1025)
        self.assertEqual(result['bands'][2]['per_kg_cents'], 250)
        for kg in ('0', '-1', '1.2345', '1000.001', 'x'):
            with self.subTest(kg=kg):
                with self.assertRaises(ValueError):
                    migrate_rate_table(base(weight_bands=[
                        {'max_kg': kg, 'base': '0', 'per_kg': '0'}]))

    def test_threshold_variants(self):
        self.assertIsNone(migrate_rate_table(base())['free_shipping_threshold_cents'])
        self.assertIsNone(migrate_rate_table(base(
            free_shipping_threshold='NONE'))['free_shipping_threshold_cents'])
        self.assertIsNone(migrate_rate_table(base(
            free_shipping_threshold=None))['free_shipping_threshold_cents'])
        self.assertEqual(migrate_rate_table(base(
            free_shipping_threshold='0'))['free_shipping_threshold_cents'], 0)
        for value in ('1.234', '-1', '$5'):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    migrate_rate_table(base(free_shipping_threshold=value))

    def test_zones_sorting_and_validation(self):
        data = base(zones=[
            {'code': 'b', 'countries': ['ca', 'us'], 'surcharge': '2'},
            {'code': 'A', 'countries': ['mx'], 'surcharge': '0.5'},
        ])
        result = migrate_rate_table(data)
        self.assertEqual([z['code'] for z in result['zones']], ['A', 'B'])
        self.assertEqual(result['zones'][1]['countries'], ['CA', 'US'])
        bad_zones = [
            [{'code': 'A', 'countries': ['US', 'us'], 'surcharge': '0'}],
            [{'code': 'A', 'countries': [], 'surcharge': '0'}],
            [{'code': 'AA', 'countries': ['US'], 'surcharge': '0'}],
            [{'code': 'A', 'countries': ['USA'], 'surcharge': '0'}],
            [{'code': 'A', 'countries': ['US'], 'surcharge': '0'},
             {'code': 'a', 'countries': ['CA'], 'surcharge': '0'}],
        ]
        for zones in bad_zones:
            with self.subTest(zones=zones):
                with self.assertRaises(ValueError):
                    migrate_rate_table(base(zones=zones))

    def test_unknown_and_missing_keys(self):
        with self.assertRaises(ValueError):
            migrate_rate_table(base(extra=1))
        with self.assertRaises(ValueError):
            migrate_rate_table(base(zones=[{'code': 'A', 'countries': ['US'],
                                            'surcharge': '0', 'extra': 1}]))
        with self.assertRaises(ValueError):
            migrate_rate_table(base(weight_bands=[{'max_kg': '1', 'base': '0',
                                                   'per_kg': '0', 'extra': 1}]))
        for key in ('id', 'currency', 'zones', 'weight_bands'):
            data = base()
            del data[key]
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    migrate_rate_table(data)
        with self.assertRaises(ValueError):
            migrate_rate_table(base(id='A'))
        with self.assertRaises(ValueError):
            migrate_rate_table(base(currency='US'))
""",
    )

    # -------------------------------------------------------------
    # D migration-06 utility: legacy rate schedule text -> JSON
    # -------------------------------------------------------------
    add_task(
        'D', 4, 'rate_schedule',
        'Migrate legacy utility rate schedule blocks to canonical JSON',
        r"""
A utility is migrating legacy text rate schedules in `rate_schedule.py`.
Implement `migrate_schedule(text)` returning the canonical config.

Legacy text format:
- Split on newlines; ignore blank lines and lines whose stripped text starts
  with `#` or `;`.
- Section headers are `[name]` where `name` matches `[a-z][a-z0-9_]*`
  (case-insensitive, normalized lowercase). Section names are normalized to
  lowercase; duplicate sections or keys before any section raise
  `ValueError`.
- Inside a section, each line is `key = value` (split on first `=`). Lowercase
  the trimmed key. Allowed keys:
  - `daily_fixed`: required exactly once per section; non-negative decimal
    dollars string with 0..2 fractional digits -> `daily_fixed_cents` int.
  - `tier START-END` or `tier START+`: one or more tier lines where START and
    END are non-negative ASCII integers in kWh, and the value is a non-negative
    decimal dollars-per-kWh string with 0..3 fractional digits, converted to
    integer mills (`dollars * 1000`, e.g. `0.125` -> 125). Closed range
    `START-END` is inclusive (covers START through END); `START+` is
    open-ended. Rate must be <= 100000 mills.
  - Any other key or malformed line raises `ValueError`.
- Each section must have `daily_fixed` and at least one tier.
- Tier validation after sorting by START (input order need not be sorted):
  - `START` values must be unique; first tier must start at 0.
  - For each closed tier (`END` is not None), `END >= START`, and the next
    tier's START must equal `END + 1`.
  - Only the final tier may be open-ended, and the final tier MUST be
    open-ended.

Output:
```
{
  "schema_version": 2,
  "plans": {
    "<section>": {
      "daily_fixed_cents": int,
      "tiers": [
        {"start_kwh": int, "up_to_kwh": int | None, "rate_mills": int}
      ]
    }
  }
}
```
Malformed input raises `ValueError`.
""",
        'rate_schedule.py',
        r"""
import re

_SECTION_RE = re.compile(r'\[([A-Za-z][A-Za-z0-9_]*)\]')
_CLOSED_RE = re.compile(r'tier\s+(\d+)\s*-\s*(\d+)')
_OPEN_RE = re.compile(r'tier\s+(\d+)\s*\+')
_FIXED_RE = re.compile(r'\d+(?:\.\d{1,2})?')
_RATE_RE = re.compile(r'\d+(?:\.\d{1,3})?')


def _fixed_cents(raw):
    text = raw.strip()
    if not _FIXED_RE.fullmatch(text):
        raise ValueError('invalid daily_fixed: ' + raw)
    whole, _, frac = text.partition('.')
    return int(whole) * 100 + int((frac or '').ljust(2, '0') or '0')


def _rate_mills(raw):
    text = raw.strip()
    if not _RATE_RE.fullmatch(text):
        raise ValueError('invalid rate: ' + raw)
    whole, _, frac = text.partition('.')
    mills = int(whole) * 1000 + int((frac or '').ljust(3, '0') or '0')
    if mills > 100000:
        raise ValueError('rate out of range')
    return mills


def migrate_schedule(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    sections = {}
    current = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or line.startswith(';'):
            continue
        header = _SECTION_RE.fullmatch(line)
        if header:
            name = header.group(1).lower()
            if name in sections:
                raise ValueError('duplicate section: ' + name)
            sections[name] = {'daily_fixed': None, 'tiers': []}
            current = name
            continue
        if current is None:
            raise ValueError('key before section')
        if '=' not in line:
            raise ValueError('malformed line: ' + line)
        key_raw, value_raw = line.split('=', 1)
        key = key_raw.strip().lower()
        value = value_raw.strip()
        section = sections[current]
        if key == 'daily_fixed':
            if section['daily_fixed'] is not None:
                raise ValueError('duplicate daily_fixed')
            section['daily_fixed'] = _fixed_cents(value)
        else:
            closed = _CLOSED_RE.fullmatch(key)
            opened = _OPEN_RE.fullmatch(key)
            if not closed and not opened:
                raise ValueError('unknown key: ' + key_raw)
            if closed:
                start = int(closed.group(1))
                end = int(closed.group(2))
            else:
                start = int(opened.group(1))
                end = None
            section['tiers'].append({
                'start_kwh': start,
                'up_to_kwh': end,
                'rate_mills': _rate_mills(value),
            })
    if not sections:
        raise ValueError('no sections found')
    plans = {}
    for name, section in sections.items():
        if section['daily_fixed'] is None:
            raise ValueError('missing daily_fixed in ' + name)
        tiers = section['tiers']
        if not tiers:
            raise ValueError('missing tiers in ' + name)
        tiers.sort(key=lambda item: item['start_kwh'])
        for index, tier in enumerate(tiers):
            if index > 0 and tier['start_kwh'] == tiers[index - 1]['start_kwh']:
                raise ValueError('duplicate tier start')
        if tiers[0]['start_kwh'] != 0:
            raise ValueError('first tier must start at 0')
        for index, tier in enumerate(tiers):
            start = tier['start_kwh']
            end = tier['up_to_kwh']
            is_last = index == len(tiers) - 1
            if end is None:
                if not is_last:
                    raise ValueError('open-ended tier must be last')
            else:
                if end < start:
                    raise ValueError('tier end before start')
                if is_last:
                    raise ValueError('last tier must be open-ended')
                nxt = tiers[index + 1]
                if nxt['start_kwh'] != end + 1:
                    raise ValueError('tiers must be contiguous')
        plans[name] = {
            'daily_fixed_cents': section['daily_fixed'],
            'tiers': tiers,
        }
    return {'schema_version': 2, 'plans': plans}
""",
        r"""
# Legacy utility rate schedule migrator is not implemented yet.

def migrate_schedule(text):
    raise NotImplementedError('rate schedule migration not implemented')
""",
        r"""
import unittest
from rate_schedule import migrate_schedule


class RateScheduleVisibleTests(unittest.TestCase):
    def test_basic_schedule(self):
        text = (
            "# residential rates\n"
            "[residential]\n"
            "daily_fixed = 0.45\n"
            "tier 1001+ = 0.18\n"
            "tier 0-500 = 0.12\n"
            "tier 501-1000 = 0.15\n"
            "[commercial]\n"
            "daily_fixed = 1.20\n"
            "tier 0+ = 0.11\n"
        )
        self.assertEqual(
            migrate_schedule(text),
            {
                'schema_version': 2,
                'plans': {
                    'residential': {
                        'daily_fixed_cents': 45,
                        'tiers': [
                            {'start_kwh': 0, 'up_to_kwh': 500, 'rate_mills': 120},
                            {'start_kwh': 501, 'up_to_kwh': 1000, 'rate_mills': 150},
                            {'start_kwh': 1001, 'up_to_kwh': None, 'rate_mills': 180},
                        ],
                    },
                    'commercial': {
                        'daily_fixed_cents': 120,
                        'tiers': [
                            {'start_kwh': 0, 'up_to_kwh': None, 'rate_mills': 110},
                        ],
                    },
                },
            },
        )

    def test_gap_rejected(self):
        text = "[p]\ndaily_fixed = 0\ntier 0-100 = 0.1\ntier 102+ = 0.2\n"
        with self.assertRaises(ValueError):
            migrate_schedule(text)

    def test_bad_rate_rejected(self):
        text = "[p]\ndaily_fixed = 0\ntier 0+ = 0.1234\n"
        with self.assertRaises(ValueError):
            migrate_schedule(text)
""",
        r"""
import unittest
from rate_schedule import migrate_schedule


class RateScheduleHiddenTests(unittest.TestCase):
    def test_tier_validation_variants(self):
        cases = [
            "[p]\ndaily_fixed = 0\ntier 1+ = 0.1\n",
            "[p]\ndaily_fixed = 0\ntier 0-100 = 0.1\ntier 101-200 = 0.2\n",
            "[p]\ndaily_fixed = 0\ntier 0-200 = 0.1\ntier 101+ = 0.2\n",
            "[p]\ndaily_fixed = 0\ntier 0-100 = 0.1\ntier 101+ = 0.2\ntier 300-400 = 0.3\n",
            "[p]\ndaily_fixed = 0\ntier 0-0 = 0.1\ntier 1+ = 0.2\n",
            "[p]\ndaily_fixed = 0\ntier 100-50 = 0.1\ntier 51+ = 0.2\n",
            "[p]\ntier 0+ = 0.1\n",
            "[p]\ndaily_fixed = 0\n",
        ]
        for text in cases[:3] + cases[5:]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    migrate_schedule(text)
        # zero-length closed tier is allowed and contiguous.
        result = migrate_schedule("[p]\ndaily_fixed = 0\ntier 0-0 = 0.1\ntier 1+ = 0.2\n")
        self.assertEqual(result['plans']['p']['tiers'][0]['up_to_kwh'], 0)
        # Out-of-order declaration with redundant non-last open-ended tier is rejected.
        with self.assertRaises(ValueError):
            migrate_schedule("[p]\ndaily_fixed = 0\ntier 0-100 = 0.1\ntier 101+ = 0.2\ntier 300-400 = 0.3\n")

    def test_rates_fixed_and_parsing(self):
        text = "[p]\nDaily_Fixed = 1.2\ntier 0-9 = 0.125\ntier 10+ = 0\n"
        result = migrate_schedule(text)
        plan = result['plans']['p']
        self.assertEqual(plan['daily_fixed_cents'], 120)
        self.assertEqual(plan['tiers'][0]['rate_mills'], 125)
        self.assertEqual(plan['tiers'][1]['rate_mills'], 0)
        bad = [
            "[p]\ndaily_fixed = -1\ntier 0+ = 0.1\n",
            "[p]\ndaily_fixed = 1.234\ntier 0+ = 0.1\n",
            "[p]\ndaily_fixed = 0\ntier 0+ = 0.1\ntier 0+ = 0.2\n",
            "[p]\ndaily_fixed = 0\ndaily_fixed = 1\ntier 0+ = 0.1\n",
            "[p]\ndaily_fixed = 0\nother = 1\ntier 0+ = 0.1\n",
            "[p]\ndaily_fixed = 0\ntier 0+ = 100000.1\n",
        ]
        for value in bad:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    migrate_schedule(value)

    def test_sections_and_comments(self):
        with self.assertRaises(ValueError):
            migrate_schedule("[p]\ndaily_fixed = 0\ntier 0+ = 0.1\n[P]\ndaily_fixed = 0\ntier 0+ = 0.2\n")
        with self.assertRaises(ValueError):
            migrate_schedule("daily_fixed = 0\ntier 0+ = 0.1\n")
        with self.assertRaises(ValueError):
            migrate_schedule("")
        text = "; comment\n\n[p]\n# c\ndaily_fixed = 0\ntier 0+ = 0.1\n"
        self.assertIn('p', migrate_schedule(text)['plans'])
""",
    )

    # -------------------------------------------------------------
    # D migration-07 assembly: flat BOM rows -> nested tree
    # -------------------------------------------------------------
    add_task(
        'D', 5, 'bom_migrate',
        'Migrate flat bill-of-materials rows into a validated assembly tree',
        r"""
An assembly plant is migrating flat bill-of-materials rows in `bom_migrate.py`.
Implement `migrate_bom(root, rows)` returning a nested tree and rolled-up
part totals.

Part ids are stripped and uppercased; each must match
`[A-Z0-9][A-Z0-9-]{0,11}`. `root` is parsed the same way.

`rows` is a list of dicts requiring keys `parent`, `child`, `qty` (extra keys
ignored):
- `parent`, `child`: normalized part ids.
- `qty`: int or digit-only string (booleans invalid), integer 1..999.
- Self-edges (`parent == child`) and duplicate `(parent, child)` edges raise
  `ValueError`.

The graph built from all rows must be entirely reachable from `root`: every
part appearing in any row (as parent or child) must be reachable from `root`,
otherwise raise `ValueError`. Any cycle reachable from `root` raises
`ValueError`. Multiple parents or repeated subassemblies are allowed (a DAG).

Build the nested tree by expanding children recursively. Children at every
level are sorted ascending by part id. Output child nodes have keys `part`,
`qty` (the edge quantity), `children`. The root node has `qty` 1.
Roll up `total_parts`: a dict mapping every reachable part (including root)
to the cumulative quantity required for the whole root assembly
(multiplicative through levels; a shared subassembly accumulates every path).

Return:
```
{
  "root": {"part": root, "qty": 1, "children": [...]},
  "total_parts": {part: int, ...}
}
```
Empty `rows` is valid and yields a leaf root with totals `{root: 1}`.
Malformed input raises `ValueError`.
""",
        'bom_migrate.py',
        r"""
import re

_PART_RE = re.compile(r'[A-Z0-9][A-Z0-9-]{0,11}')


def _part(raw):
    if not isinstance(raw, str):
        raise ValueError('part id must be a string')
    value = raw.strip().upper()
    if not _PART_RE.fullmatch(value):
        raise ValueError('invalid part id: ' + raw)
    return value


def _qty(raw):
    if isinstance(raw, bool):
        raise ValueError('invalid qty')
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str) and re.fullmatch(r'\d+', raw.strip()):
        value = int(raw.strip())
    else:
        raise ValueError('invalid qty')
    if value < 1 or value > 999:
        raise ValueError('qty out of range')
    return value


def migrate_bom(root, rows):
    root_id = _part(root)
    if not isinstance(rows, list):
        raise ValueError('rows must be a list')
    edges = {}
    all_parts = {root_id}
    seen_edges = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('row must be a dict')
        for key in ('parent', 'child', 'qty'):
            if key not in row:
                raise ValueError('missing field: ' + key)
        parent = _part(row['parent'])
        child = _part(row['child'])
        qty = _qty(row['qty'])
        if parent == child:
            raise ValueError('self edge not allowed')
        edge = (parent, child)
        if edge in seen_edges:
            raise ValueError('duplicate edge: %s -> %s' % edge)
        seen_edges.add(edge)
        all_parts.add(parent)
        all_parts.add(child)
        edges.setdefault(parent, []).append((child, qty))
    for parent in edges:
        edges[parent].sort(key=lambda item: item[0])

    totals = {root_id: 1}
    visited = {root_id}

    def build_child(part, mult, path, edge_qty):
        if part in path:
            raise ValueError('cycle detected in BOM')
        visited.add(part)
        new_path = path | {part}
        children = []
        for child, qty in edges.get(part, []):
            child_mult = mult * qty
            totals[child] = totals.get(child, 0) + child_mult
            children.append(build_child(child, child_mult, new_path, qty))
        return {'part': part, 'qty': edge_qty, 'children': children}

    root_children = []
    new_path = {root_id}
    for child, qty in edges.get(root_id, []):
        totals[child] = totals.get(child, 0) + qty
        root_children.append(build_child(child, qty, new_path, qty))
    if all_parts - visited:
        raise ValueError('unreachable parts in BOM: %s' % sorted(all_parts - visited))
    tree = {'part': root_id, 'qty': 1, 'children': root_children}
    totals_sorted = {key: totals[key] for key in sorted(totals)}
    return {'root': tree, 'total_parts': totals_sorted}
""",
        r"""
# Legacy bill-of-materials migrator is not implemented yet.

def migrate_bom(root, rows):
    raise NotImplementedError('BOM migration not implemented')
""",
        r"""
import unittest
from bom_migrate import migrate_bom


class BomMigrateVisibleTests(unittest.TestCase):
    def test_basic_tree_and_totals(self):
        rows = [
            {'parent': 'bike', 'child': 'frame', 'qty': '1'},
            {'parent': 'bike', 'child': 'wheel', 'qty': 2},
            {'parent': 'wheel', 'child': 'spoke', 'qty': '10'},
        ]
        result = migrate_bom('bike', rows)
        self.assertEqual(result['total_parts'], {'BIKE': 1, 'FRAME': 1, 'SPOKE': 20, 'WHEEL': 2})
        self.assertEqual([c['part'] for c in result['root']['children']], ['FRAME', 'WHEEL'])
        self.assertEqual(result['root']['children'][1]['children'][0]['part'], 'SPOKE')

    def test_cycle_rejected(self):
        rows = [
            {'parent': 'A', 'child': 'B', 'qty': 1},
            {'parent': 'B', 'child': 'A', 'qty': 1},
        ]
        with self.assertRaises(ValueError):
            migrate_bom('A', rows)

    def test_unreachable_rejected(self):
        rows = [
            {'parent': 'A', 'child': 'B', 'qty': 1},
            {'parent': 'C', 'child': 'D', 'qty': 1},
        ]
        with self.assertRaises(ValueError):
            migrate_bom('A', rows)
""",
        r"""
import unittest
from bom_migrate import migrate_bom


def row(parent, child, qty=1):
    return {'parent': parent, 'child': child, 'qty': qty}


class BomMigrateHiddenTests(unittest.TestCase):
    def test_shared_subassembly_totals_and_sorting(self):
        rows = [
            row('TOOL', 'HANDLE', 2),
            row('TOOL', 'HEAD', 1),
            row('HANDLE', 'BOLT', 3),
            row('HEAD', 'BOLT', 4),
            row('HEAD', 'BLADE', 2),
        ]
        result = migrate_bom('tool', rows)
        self.assertEqual(result['total_parts'], {
            'BLADE': 2, 'BOLT': 10, 'HANDLE': 2, 'HEAD': 1, 'TOOL': 1,
        })
        self.assertEqual([c['part'] for c in result['root']['children']], ['HANDLE', 'HEAD'])
        handle = result['root']['children'][0]
        self.assertEqual(handle['qty'], 2)
        self.assertEqual(handle['children'][0]['part'], 'BOLT')

    def test_empty_root_and_multi_level(self):
        self.assertEqual(
            migrate_bom('root-1', []),
            {'root': {'part': 'ROOT-1', 'qty': 1, 'children': []},
             'total_parts': {'ROOT-1': 1}},
        )
        rows = [
            row('A', 'B', '2'),
            row('B', 'C', '3'),
            row('C', 'D', '4'),
        ]
        result = migrate_bom('A', rows)
        self.assertEqual(result['total_parts'], {'A': 1, 'B': 2, 'C': 6, 'D': 24})

    def test_cycles_duplicates_and_self(self):
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'A')])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B'), row('A', 'B')])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B'), row('B', 'C'), row('C', 'A')])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B'), row('B', 'C'), row('C', 'B')])

    def test_reachability_and_validation(self):
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B'), row('B', 'C'), row('D', 'C')])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B', 0)])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B', 1000)])
        with self.assertRaises(ValueError):
            migrate_bom('A', [{'parent': 'A', 'child': 'B'}])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'bad part')])
        with self.assertRaises(ValueError):
            migrate_bom('A', [row('A', 'B', True)])
""",
    )

    # -------------------------------------------------------------
    # D migration-08 academy: transcript CSV migration
    # -------------------------------------------------------------
    add_task(
        'D', 6, 'transcripts',
        'Migrate legacy academy transcript CSV with latest-attempt policy',
        r"""
An academy is migrating legacy transcript CSV files in `transcripts.py`.
Implement `migrate_transcripts(csv_text)` returning canonical records.

Parsing rules:
- Parse with the standard `csv` module using `,` as delimiter.
- Ignore rows where every cell is empty after stripping whitespace.
- The first non-empty row must be a header with 5 stripped cells equal to
  `student`, `term`, `course`, `grade`, `status` case-insensitively; else
  raise `ValueError`. A header-only file returns `[]`.
- Every data row must have exactly 5 cells (strip each); otherwise raise
  `ValueError`.

Field rules:
- `student`: strip and uppercase; must match `[A-Z]\d{6}`.
- `term`: strip and uppercase; must match `(SP|SU|FA)(\d{4})` with year
  2000..2100. Map to `{"year": int, "season": "spring"|"summer"|"fall"}`.
  Attempt recency ordering is by year, then spring < summer < fall.
- `course`: strip and uppercase; must match `[A-Z]{2,4}\d{3}`.
- `status`: strip and uppercase; map `COMP` -> `completed`,
  `W` -> `withdrawn`, `IP` -> `in_progress`, `AUDIT` -> `audit`.
- `grade`:
  - For `completed`, must be one of the letter grades `A`, `A-`, `B+`, `B`,
    `B-`, `C+`, `C`, `C-`, `D+`, `D`, `D-`, `F` (case-insensitive). GPA
    points: A=4.0, A-=3.7, B+=3.3, B=3.0, B-=2.7, C+=2.3, C=2.0, C-=1.7,
    D+=1.3, D=1.0, D-=0.7, F=0.0. Output canonical letter and float points.
  - For all other statuses, grade must be empty after stripping; output
    `grade=None`, `grade_points=None`. A non-empty grade or invalid completed
    grade raises `ValueError`.

Attempt handling:
- Duplicate `(student, course, term)` rows raise `ValueError`.
- For repeated `(student, course)` attempts across different terms, keep
  only the latest attempt by recency ordering (even if withdrawn/in-progress).

Return records sorted by `(student, course)`, each with keys `student`,
`course`, `term` (dict with `year`, `season`), `grade` (str|None),
`grade_points` (float|None), `status` (str).
Malformed input raises `ValueError`.
""",
        'transcripts.py',
        r"""
import csv
import io
import re

_HEADER = ['student', 'term', 'course', 'grade', 'status']
_STUDENT_RE = re.compile(r'[A-Z]\d{6}')
_TERM_RE = re.compile(r'(SP|SU|FA)(\d{4})')
_COURSE_RE = re.compile(r'[A-Z]{2,4}\d{3}')
_SEASONS = {'SP': 'spring', 'SU': 'summer', 'FA': 'fall'}
_SEASON_RANK = {'spring': 1, 'summer': 2, 'fall': 3}
_STATUS = {
    'COMP': 'completed',
    'W': 'withdrawn',
    'IP': 'in_progress',
    'AUDIT': 'audit',
}
_GPA = {
    'A': 4.0, 'A-': 3.7, 'B+': 3.3, 'B': 3.0, 'B-': 2.7,
    'C+': 2.3, 'C': 2.0, 'C-': 1.7, 'D+': 1.3, 'D': 1.0,
    'D-': 0.7, 'F': 0.0,
}


def _parse_term(raw):
    match = _TERM_RE.fullmatch(raw)
    if not match:
        raise ValueError('invalid term: ' + raw)
    year = int(match.group(2))
    if year < 2000 or year > 2100:
        raise ValueError('term year out of range')
    return {'year': year, 'season': _SEASONS[match.group(1)]}


def migrate_transcripts(csv_text):
    if not isinstance(csv_text, str):
        raise ValueError('csv_text must be a string')
    rows = []
    for raw in csv.reader(io.StringIO(csv_text), delimiter=','):
        cells = [cell.strip() for cell in raw]
        if not any(cells):
            continue
        rows.append(cells)
    if not rows:
        raise ValueError('missing header')
    header = [cell.lower() for cell in rows[0]]
    if header != _HEADER:
        raise ValueError('invalid header')
    attempts = {}
    seen_rows = set()
    for cells in rows[1:]:
        if len(cells) != 5:
            raise ValueError('expected 5 columns')
        student_raw, term_raw, course_raw, grade_raw, status_raw = cells
        student = student_raw.upper()
        if not _STUDENT_RE.fullmatch(student):
            raise ValueError('invalid student: ' + student_raw)
        term = _parse_term(term_raw.upper())
        course = course_raw.upper()
        if not _COURSE_RE.fullmatch(course):
            raise ValueError('invalid course: ' + course_raw)
        status_key = status_raw.upper()
        if status_key not in _STATUS:
            raise ValueError('invalid status: ' + status_raw)
        status = _STATUS[status_key]
        if status == 'completed':
            grade = grade_raw.upper()
            if grade not in _GPA:
                raise ValueError('invalid completed grade: ' + grade_raw)
            grade_points = _GPA[grade]
        else:
            if grade_raw != '':
                raise ValueError('non-completed course must have empty grade')
            grade = None
            grade_points = None
        term_key = (term['year'], term['season'])
        row_key = (student, course, term_key)
        if row_key in seen_rows:
            raise ValueError('duplicate transcript row')
        seen_rows.add(row_key)
        record = {
            'student': student,
            'course': course,
            'term': term,
            'grade': grade,
            'grade_points': grade_points,
            'status': status,
        }
        rank = (term['year'], _SEASON_RANK[term['season']])
        key = (student, course)
        existing = attempts.get(key)
        if existing is None or rank > existing[0]:
            attempts[key] = (rank, record)
    output = [record for _, record in attempts.values()]
    output.sort(key=lambda row: (row['student'], row['course']))
    return output
""",
        r"""
# Legacy transcript CSV migrator is not implemented yet.

def migrate_transcripts(csv_text):
    raise NotImplementedError('transcript migration not implemented')
""",
        r"""
import unittest
from transcripts import migrate_transcripts


class TranscriptsVisibleTests(unittest.TestCase):
    def test_basic_migration_and_latest_attempt(self):
        text = (
            "student,term,course,grade,status\n"
            "S123456,FA2023,MATH101,C,COMP\n"
            "S123456,SP2024,MATH101,b+,COMP\n"
            "S123456,SP2024,BIO101,,W\n"
        )
        self.assertEqual(
            migrate_transcripts(text),
            [
                {'student': 'S123456', 'course': 'BIO101',
                 'term': {'year': 2024, 'season': 'spring'},
                 'grade': None, 'grade_points': None, 'status': 'withdrawn'},
                {'student': 'S123456', 'course': 'MATH101',
                 'term': {'year': 2024, 'season': 'spring'},
                 'grade': 'B+', 'grade_points': 3.3, 'status': 'completed'},
            ],
        )

    def test_status_grade_mismatch_rejected(self):
        text = "student,term,course,grade,status\nS123456,FA2023,MATH101,A,W\n"
        with self.assertRaises(ValueError):
            migrate_transcripts(text)

    def test_bad_term_rejected(self):
        text = "student,term,course,grade,status\nS123456,XX2023,MATH101,A,COMP\n"
        with self.assertRaises(ValueError):
            migrate_transcripts(text)
""",
        r"""
import unittest
from transcripts import migrate_transcripts


def wrap(*rows):
    return "student,term,course,grade,status\n" + "\n".join(rows) + "\n"


class TranscriptsHiddenTests(unittest.TestCase):
    def test_latest_term_across_years_and_seasons(self):
        text = wrap(
            "S123456,SP2024,MATH101,A,COMP",
            "S123456,FA2023,MATH101,F,COMP",
            "S123456,SU2024,MATH101,,IP",
            "S123456,FA2024,MATH101,B,COMP",
            "S654321,SU2024,BIO101,,IP",
        )
        rows = migrate_transcripts(text)
        by_key = {(r['student'], r['course']): r for r in rows}
        self.assertEqual(by_key[('S123456', 'MATH101')]['grade'], 'B')
        self.assertEqual(by_key[('S123456', 'MATH101')]['term'],
                         {'year': 2024, 'season': 'fall'})
        self.assertIsNone(by_key[('S654321', 'BIO101')]['grade_points'])

    def test_grade_mapping_and_statuses(self):
        text = wrap(
            "S000001,FA2023,MATH101,a,COMP",
            "S000001,FA2023,MATH102,a-,COMP",
            "S000001,FA2023,MATH103,f,COMP",
            "S000001,FA2023,MATH104,,AUDIT",
        )
        rows = migrate_transcripts(text)
        by_course = {r['course']: r for r in rows}
        self.assertEqual(by_course['MATH101']['grade'], 'A')
        self.assertEqual(by_course['MATH101']['grade_points'], 4.0)
        self.assertEqual(by_course['MATH102']['grade_points'], 3.7)
        self.assertEqual(by_course['MATH103']['grade_points'], 0.0)
        self.assertEqual(by_course['MATH104']['status'], 'audit')
        self.assertIsNone(by_course['MATH104']['grade'])

    def test_duplicate_same_term(self):
        with self.assertRaises(ValueError):
            migrate_transcripts(wrap(
                "S123456,FA2023,MATH101,A,COMP",
                "S123456,FA2023,MATH101,B,COMP",
            ))

    def test_invalid_rows(self):
        bad_rows = [
            "S123456,FA2023,MATH101,A,COMP,extra",
            "123456,FA2023,MATH101,A,COMP",
            "S123456,FA1999,MATH101,A,COMP",
            "S123456,FA2023,MATH10,A,COMP",
            "S123456,FA2023,MATH101,A,UNKNOWN",
            "S123456,FA2023,MATH101,,COMP",
            "S123456,FA2023,MATH101,,COMP",
            "S123456,FA2023,MATH101,A,IP",
        ]
        for row in bad_rows:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    migrate_transcripts(wrap(row))

    def test_header_and_blanks(self):
        with self.assertRaises(ValueError):
            migrate_transcripts("student,term,course,grade\n")
        text = "\nSTUDENT,TERM,COURSE,GRADE,STATUS\n\n"
        self.assertEqual(migrate_transcripts(text), [])
        rows = migrate_transcripts(
            "student,term,course,grade,status\n\nS123456,FA2023,MATH101,A,COMP\n"
        )
        self.assertEqual(rows[0]['grade_points'], 4.0)
""",
    )

    # -------------------------------------------------------------
    # D task3-migration-config treasury: indented legacy config
    # -------------------------------------------------------------
    add_task(
        'D', 7, 'treasury_config',
        'Migrate legacy indented treasury configuration with env interpolation',
        r"""
A treasury team is migrating legacy indentation-based configuration in
`treasury_config.py`. Implement `migrate_treasury_config(text, env=None)`
returning canonical schema v2.

Legacy text format:
- Split on newlines and remove trailing `\r`. Reject any line containing a
  tab character. Ignore blank lines and lines whose stripped text starts
  with `#`.
- Indentation is spaces only and must be an even number of spaces. Indent
  depth = spaces // 2. Content is the stripped line. Odd indentation raises
  `ValueError`.
- A line is `key: value` (split on first `:`). Keys must match
  `[a-z][a-z0-9_]*`; duplicate keys in the same mapping raise `ValueError`.
- Structure:
  - Depth 0: only `accounts:` and `sweep:` are allowed, both mapping headers
    (empty value after colon). Unknown or scalar top-level keys raise
    `ValueError`.
  - Under `accounts:` (depth 1): account names matching
    `[a-z][a-z0-9_]*`, each a mapping header (empty value). At least one
    account is required.
  - Under an account (depth 2): exactly keys `id`, `currency`, `limit`, all
    scalar and all required. Unknown keys or duplicate keys raise `ValueError`.
  - Under `sweep:` (depth 1): exactly keys `enabled`, `target`, `threshold`,
    all scalar and all required. Unknown/duplicate keys raise `ValueError`.
  - Depth > 2, indentation jumps (e.g. depth 2 with no preceding account),
    or structural mismatches raise `ValueError`.

Scalar parsing:
- Let `env` default to an empty mapping. Replace every `${NAME}` where
  `NAME` matches `[A-Z_][A-Z0-9_]*` using `env[NAME]` converted to string.
  Any unresolved placeholder raises `ValueError`. Literal `$` not forming a
  placeholder is left as-is.
- After substitution, parse the trimmed scalar: case-insensitive `yes` or
  `true` -> True; `no` or `false` -> False; an optionally negative ASCII
  integer -> int; otherwise the string itself. Empty scalar values are
  invalid for scalar fields.

Field validation:
- Account `id`: must be a string matching `TR-\d{3}`; unique across accounts.
- Account `currency`: must be a string of 3 ASCII letters -> output uppercase.
- Account `limit`: must be an int (not bool) whole dollars, 1..1000000000 ->
  output `limit_cents` = limit * 100.
- Sweep `enabled`: must be a bool.
- Sweep `target`: must be a string naming an existing account key (not its
  id).
- Sweep `threshold`: must be an int (not bool) whole dollars,
  0..1000000000 -> output `threshold_cents` = threshold * 100.

Output:
```
{
  "schema_version": 2,
  "accounts": {
    "<name>": {"account_id": str, "currency": str, "limit_cents": int}
  },
  "sweep": {"enabled": bool, "target": str, "threshold_cents": int}
}
```
Malformed input raises `ValueError`.
""",
        'treasury_config.py',
        r"""
import re

_KEY_RE = re.compile(r'[a-z][a-z0-9_]*')
_VAR_RE = re.compile(r'\$\{([A-Z_][A-Z0-9_]*)\}')
_INT_RE = re.compile(r'-?\d+')
_ACCOUNT_ID_RE = re.compile(r'TR-\d{3}')
_CURRENCY_RE = re.compile(r'[A-Za-z]{3}')


def _parse_scalar(raw, env):
    def replace(match):
        name = match.group(1)
        if name not in env:
            raise ValueError('unresolved environment variable: ' + name)
        return str(env[name])

    text = _VAR_RE.sub(replace, raw).strip()
    if not text:
        raise ValueError('empty scalar value')
    lowered = text.lower()
    if lowered in ('yes', 'true'):
        return True
    if lowered in ('no', 'false'):
        return False
    if _INT_RE.fullmatch(text):
        return int(text)
    return text


def migrate_treasury_config(text, env=None):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    if env is None:
        env = {}
    if not isinstance(env, dict):
        raise ValueError('env must be a dict')
    top = {}
    section = None
    account = None
    account_seen_fields = None
    sweep = None
    for raw_line in text.splitlines():
        line = raw_line.rstrip('\r')
        if '\t' in line:
            raise ValueError('tabs are not allowed')
        if not line.strip() or line.strip().startswith('#'):
            continue
        leading = len(line) - len(line.lstrip(' '))
        if leading % 2 != 0:
            raise ValueError('odd indentation')
        depth = leading // 2
        if depth > 2:
            raise ValueError('indentation too deep')
        content = line.strip()
        if ':' not in content:
            raise ValueError('malformed line: ' + content)
        key, rest = content.split(':', 1)
        key = key.strip()
        if not _KEY_RE.fullmatch(key):
            raise ValueError('invalid key: ' + key)
        value = rest.strip()
        if depth == 0:
            if value != '':
                raise ValueError('top-level keys must be mappings')
            if key not in ('accounts', 'sweep'):
                raise ValueError('unknown top-level key: ' + key)
            if key in top:
                raise ValueError('duplicate top-level key: ' + key)
            top[key] = {}
            section = key
            account = None
            account_seen_fields = None
            if key == 'sweep':
                sweep = {}
        elif depth == 1:
            if section is None:
                raise ValueError('nested key before section')
            if section == 'accounts':
                if value != '':
                    raise ValueError('account entry must be a mapping')
                if key in top['accounts']:
                    raise ValueError('duplicate account: ' + key)
                top['accounts'][key] = {}
                account = key
                account_seen_fields = top['accounts'][key]
            else:
                if key not in ('enabled', 'target', 'threshold'):
                    raise ValueError('unknown sweep key: ' + key)
                if key in sweep:
                    raise ValueError('duplicate sweep key: ' + key)
                sweep[key] = _parse_scalar(value, env)
                account = None
                account_seen_fields = None
        else:
            if section != 'accounts' or account is None or account_seen_fields is None:
                raise ValueError('unexpected indented field')
            if key not in ('id', 'currency', 'limit'):
                raise ValueError('unknown account key: ' + key)
            if key in account_seen_fields:
                raise ValueError('duplicate account field: ' + key)
            account_seen_fields[key] = _parse_scalar(value, env)

    if 'accounts' not in top or not top['accounts']:
        raise ValueError('accounts section is required')
    if 'sweep' not in top:
        raise ValueError('sweep section is required')
    if set(sweep) != {'enabled', 'target', 'threshold'}:
        raise ValueError('sweep requires enabled, target, threshold')

    accounts = {}
    seen_ids = set()
    for name, fields in top['accounts'].items():
        if set(fields) != {'id', 'currency', 'limit'}:
            raise ValueError('account %s requires id, currency, limit' % name)
        account_id = fields['id']
        if not isinstance(account_id, str) or not _ACCOUNT_ID_RE.fullmatch(account_id):
            raise ValueError('invalid account id')
        if account_id in seen_ids:
            raise ValueError('duplicate account id: ' + account_id)
        seen_ids.add(account_id)
        currency = fields['currency']
        if not isinstance(currency, str) or not _CURRENCY_RE.fullmatch(currency):
            raise ValueError('invalid currency')
        limit = fields['limit']
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError('limit must be an integer')
        if limit < 1 or limit > 1000000000:
            raise ValueError('limit out of range')
        accounts[name] = {
            'account_id': account_id,
            'currency': currency.upper(),
            'limit_cents': limit * 100,
        }

    enabled = sweep['enabled']
    if not isinstance(enabled, bool):
        raise ValueError('sweep enabled must be boolean')
    target = sweep['target']
    if not isinstance(target, str) or target not in accounts:
        raise ValueError('sweep target must name an existing account')
    threshold = sweep['threshold']
    if isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError('threshold must be an integer')
    if threshold < 0 or threshold > 1000000000:
        raise ValueError('threshold out of range')
    return {
        'schema_version': 2,
        'accounts': accounts,
        'sweep': {
            'enabled': enabled,
            'target': target,
            'threshold_cents': threshold * 100,
        },
    }
""",
        r"""
# Legacy treasury configuration migrator is not implemented yet.

def migrate_treasury_config(text, env=None):
    raise NotImplementedError('treasury config migration not implemented')
""",
        r"""
import unittest
from treasury_config import migrate_treasury_config


class TreasuryConfigVisibleTests(unittest.TestCase):
    def test_basic_config(self):
        text = (
            '# treasury layout\n'
            'accounts:\n'
            '  operating:\n'
            '    id: TR-001\n'
            '    currency: usd\n'
            '    limit: 10000\n'
            '  reserve:\n'
            '    id: TR-002\n'
            '    currency: eur\n'
            '    limit: ${RESERVE_LIMIT}\n'
            'sweep:\n'
            '  enabled: yes\n'
            '  target: operating\n'
            '  threshold: 2500\n'
        )
        result = migrate_treasury_config(text, {'RESERVE_LIMIT': '5000'})
        self.assertEqual(result['accounts']['reserve']['limit_cents'], 500000)
        self.assertEqual(result['accounts']['operating']['currency'], 'USD')
        self.assertEqual(result['sweep'], {
            'enabled': True, 'target': 'operating', 'threshold_cents': 250000,
        })

    def test_unresolved_variable_rejected(self):
        text = (
            'accounts:\n  a:\n    id: TR-001\n    currency: usd\n'
            '    limit: ${LIMIT}\nsweep:\n  enabled: yes\n  target: a\n  threshold: 0\n'
        )
        with self.assertRaises(ValueError):
            migrate_treasury_config(text, {})

    def test_unknown_target_rejected(self):
        text = (
            'accounts:\n  a:\n    id: TR-001\n    currency: usd\n    limit: 10\n'
            'sweep:\n  enabled: yes\n  target: missing\n  threshold: 0\n'
        )
        with self.assertRaises(ValueError):
            migrate_treasury_config(text)
""",
        r"""
import unittest
from treasury_config import migrate_treasury_config


def config(limit='100', extra=''):
    return (
        'accounts:\n'
        '  main:\n'
        '    id: TR-001\n'
        '    currency: usd\n'
        '    limit: %s\n'
        'sweep:\n'
        '  enabled: true\n'
        '  target: main\n'
        '  threshold: 0\n' % limit + extra
    )


class TreasuryConfigHiddenTests(unittest.TestCase):
    def test_interpolation_typed_and_embedded(self):
        text = (
            'accounts:\n'
            '  a:\n'
            '    id: TR-${NUM}\n'
            '    currency: ${CUR}\n'
            '    limit: ${LIMIT}\n'
            'sweep:\n'
            '  enabled: ${FLAG}\n'
            '  target: a\n'
            '  threshold: ${THRESH}\n'
        )
        result = migrate_treasury_config(text, {
            'NUM': '007', 'CUR': 'gbp', 'LIMIT': '750',
            'FLAG': 'no', 'THRESH': '12',
        })
        self.assertEqual(result['accounts']['a']['account_id'], 'TR-007')
        self.assertEqual(result['accounts']['a']['currency'], 'GBP')
        self.assertEqual(result['accounts']['a']['limit_cents'], 75000)
        self.assertFalse(result['sweep']['enabled'])
        self.assertEqual(result['sweep']['threshold_cents'], 1200)

    def test_structure_errors(self):
        cases = [
            config().replace('  main:', '\tmain:'),
            config().replace('    id:', '   id:'),
            config().replace('  main:', 'main:'),
            config(extra='      nested: 1\n'),
            config(extra='  extra:\n'),
            config(extra='other:\n'),
            config().replace('sweep:', 'sweep: value'),
            config().replace('accounts:\n', ''),
            config().replace(
                '  enabled: true\n  target: main\n  threshold: 0\n',
                '  enabled: true\n  target: main\n'),
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    migrate_treasury_config(text)

    def test_field_validation(self):
        with self.assertRaises(ValueError):
            migrate_treasury_config(config().replace('TR-001', 'TR-1'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config(limit='0'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config(limit='-5'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config(limit='abc'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config().replace('currency: usd', 'currency: US'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config().replace('enabled: true', 'enabled: maybe'))
        with self.assertRaises(ValueError):
            migrate_treasury_config(config().replace('threshold: 0', 'threshold: yes'))
        duplicate_id = (
            'accounts:\n'
            '  a:\n    id: TR-001\n    currency: usd\n    limit: 10\n'
            '  b:\n    id: TR-001\n    currency: usd\n    limit: 10\n'
            'sweep:\n  enabled: yes\n  target: a\n  threshold: 0\n'
        )
        with self.assertRaises(ValueError):
            migrate_treasury_config(duplicate_id)

    def test_duplicates_and_comments(self):
        dup_field = config().replace('    currency: usd\n', '    currency: usd\n    currency: eur\n')
        with self.assertRaises(ValueError):
            migrate_treasury_config(dup_field)
        dup_account = (
            'accounts:\n'
            '  main:\n    id: TR-001\n    currency: usd\n    limit: 10\n'
            '  main:\n    id: TR-002\n    currency: usd\n    limit: 10\n'
            'sweep:\n  enabled: yes\n  target: main\n  threshold: 0\n'
        )
        with self.assertRaises(ValueError):
            migrate_treasury_config(dup_account)
        text = '# top\n\n' + config().replace('  enabled: true', '  # comment\n  enabled: true')
        self.assertTrue(migrate_treasury_config(text)['sweep']['enabled'])
""",
    )


# =====================================================================
# BANK E
# =====================================================================

def bank_e():
    # -------------------------------------------------------------
    # E migration-02 warehouse: forklift logs with timezone normalization
    # -------------------------------------------------------------
    add_task(
        'E', 0, 'forklift_log',
        'Migrate legacy warehouse forklift task logs to UTC records',
        r"""
A warehouse is migrating legacy pipe-delimited forklift task logs in
`forklift_log.py`. Implement `migrate_task_log(text)` returning canonical
task records.

Line handling:
- Split on newlines; ignore blank lines and lines whose stripped text starts
  with `#`.
- Each data line has exactly 6 `|`-separated fields:
  `task_id | operator | start_local | end_local | tz | code`.
  Strip every field.

Field rules:
- `task_id`: strip and uppercase; must match `JOB-\d{5}`; duplicate ids
  raise `ValueError`.
- `operator`: strip and uppercase; must match `EMP-\d{3}`.
- `start_local`, `end_local`: strict `YYYY-MM-DD HH:MM` (valid calendar date
  and time).
- `tz`: either `Z` or `UTC` (case-insensitive) for UTC, or a numeric offset
  `+HH:MM` / `-HH:MM` where HH is 00..14, MM is 00..59, and if HH == 14 then
  MM must be 00. Other forms raise `ValueError`.
- Convert start and end to UTC using the offset. Format both UTC timestamps as
  `YYYY-MM-DDTHH:MM:00Z`.
- `duration_minutes` = whole minutes from UTC start to UTC end; must be
  1..1440 inclusive (end must be after start).
- `code`: strip and uppercase mapping `DONE` -> `completed`,
  `CANCEL` -> `cancelled`, `HOLD` -> `on_hold`, `FAIL` -> `failed`;
  unknown codes raise `ValueError`.

Return records sorted by `(started_at, task_id)`, each with keys `task_id`,
`operator`, `started_at`, `ended_at`, `duration_minutes` (int), `status`.
Malformed input raises `ValueError`.
""",
        'forklift_log.py',
        r"""
import re
from datetime import datetime, timedelta, timezone

_ID_RE = re.compile(r'JOB-\d{5}')
_OP_RE = re.compile(r'EMP-\d{3}')
_DT_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})')
_TZ_RE = re.compile(r'([+-])(\d{2}):(\d{2})')
_STATUS = {
    'DONE': 'completed',
    'CANCEL': 'cancelled',
    'HOLD': 'on_hold',
    'FAIL': 'failed',
}


def _parse_local(raw):
    match = _DT_RE.fullmatch(raw)
    if not match:
        raise ValueError('invalid local timestamp: ' + raw)
    parts = [int(part) for part in match.groups()]
    try:
        return datetime(*parts)
    except ValueError:
        raise ValueError('invalid calendar timestamp: ' + raw)


def _parse_tz(raw):
    text = raw.strip()
    if text.upper() in ('Z', 'UTC'):
        return timezone.utc
    match = _TZ_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid timezone: ' + raw)
    sign = 1 if match.group(1) == '+' else -1
    hours = int(match.group(2))
    minutes = int(match.group(3))
    if hours > 14 or minutes > 59 or (hours == 14 and minutes != 0):
        raise ValueError('timezone offset out of range: ' + raw)
    delta = timedelta(hours=hours, minutes=minutes) * sign
    return timezone(delta)


def migrate_task_log(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    output = []
    seen_ids = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 6:
            raise ValueError('expected 6 fields')
        task_raw, operator_raw, start_raw, end_raw, tz_raw, code_raw = parts
        task_id = task_raw.upper()
        if not _ID_RE.fullmatch(task_id):
            raise ValueError('invalid task id: ' + task_raw)
        if task_id in seen_ids:
            raise ValueError('duplicate task id: ' + task_id)
        seen_ids.add(task_id)
        operator = operator_raw.upper()
        if not _OP_RE.fullmatch(operator):
            raise ValueError('invalid operator: ' + operator_raw)
        local_start = _parse_local(start_raw)
        local_end = _parse_local(end_raw)
        tz = _parse_tz(tz_raw)
        start_utc = local_start.replace(tzinfo=tz).astimezone(timezone.utc)
        end_utc = local_end.replace(tzinfo=tz).astimezone(timezone.utc)
        total_seconds = (end_utc - start_utc).total_seconds()
        if total_seconds <= 0 or total_seconds % 60 != 0:
            raise ValueError('invalid task duration')
        duration = int(total_seconds // 60)
        if duration < 1 or duration > 1440:
            raise ValueError('task duration out of range')
        code_key = code_raw.upper()
        if code_key not in _STATUS:
            raise ValueError('unknown task code: ' + code_raw)
        output.append({
            'task_id': task_id,
            'operator': operator,
            'started_at': start_utc.strftime('%Y-%m-%dT%H:%M:00Z'),
            'ended_at': end_utc.strftime('%Y-%m-%dT%H:%M:00Z'),
            'duration_minutes': duration,
            'status': _STATUS[code_key],
        })
    output.sort(key=lambda row: (row['started_at'], row['task_id']))
    return output
""",
        r"""
# Legacy forklift task log migrator is not implemented yet.

def migrate_task_log(text):
    raise NotImplementedError('forklift log migration not implemented')
""",
        r"""
import unittest
from forklift_log import migrate_task_log


class ForkliftLogVisibleTests(unittest.TestCase):
    def test_basic_timezone_conversion(self):
        text = (
            "# shift log\n"
            "job-00002|emp-002|2024-06-01 10:00|2024-06-01 10:45|-05:00|done\n"
            "JOB-00001|EMP-001|2024-06-01 12:00|2024-06-01 13:30|UTC|hold\n"
        )
        self.assertEqual(
            migrate_task_log(text),
            [
                {'task_id': 'JOB-00001', 'operator': 'EMP-001',
                 'started_at': '2024-06-01T12:00:00Z',
                 'ended_at': '2024-06-01T13:30:00Z',
                 'duration_minutes': 90, 'status': 'on_hold'},
                {'task_id': 'JOB-00002', 'operator': 'EMP-002',
                 'started_at': '2024-06-01T15:00:00Z',
                 'ended_at': '2024-06-01T15:45:00Z',
                 'duration_minutes': 45, 'status': 'completed'},
            ],
        )

    def test_duplicate_task_rejected(self):
        text = (
            "JOB-00001|EMP-001|2024-06-01 10:00|2024-06-01 11:00|UTC|DONE\n"
            "job-00001|EMP-002|2024-06-01 10:00|2024-06-01 11:00|UTC|DONE\n"
        )
        with self.assertRaises(ValueError):
            migrate_task_log(text)

    def test_bad_timezone_rejected(self):
        text = "JOB-00001|EMP-001|2024-06-01 10:00|2024-06-01 11:00|+15:00|DONE\n"
        with self.assertRaises(ValueError):
            migrate_task_log(text)
""",
        r"""
import unittest
from forklift_log import migrate_task_log


def line(task='JOB-00001', operator='EMP-001', start='2024-06-01 10:00',
         end='2024-06-01 11:00', tz='UTC', code='DONE'):
    return '%s|%s|%s|%s|%s|%s\n' % (task, operator, start, end, tz, code)


class ForkliftLogHiddenTests(unittest.TestCase):
    def test_cross_date_and_tie_sorting(self):
        text = (
            line(task='JOB-00003', start='2024-06-01 23:30',
                 end='2024-06-02 00:15', tz='-05:00')
            + line(task='JOB-00002', start='2024-06-01 10:00',
                   end='2024-06-01 10:30', tz='+02:00', code='cancel')
            + line(task='JOB-00001', start='2024-06-01 03:00',
                   end='2024-06-01 03:20', tz='-05:00', code='fail')
        )
        rows = migrate_task_log(text)
        self.assertEqual(rows[0]['started_at'], '2024-06-01T08:00:00Z')
        self.assertEqual(rows[0]['task_id'], 'JOB-00001')
        self.assertEqual(rows[0]['status'], 'failed')
        self.assertEqual(rows[1]['task_id'], 'JOB-00002')
        self.assertEqual(rows[1]['started_at'], '2024-06-01T08:00:00Z')
        self.assertEqual(rows[1]['status'], 'cancelled')
        self.assertEqual(rows[2]['started_at'], '2024-06-02T04:30:00Z')
        self.assertEqual(rows[2]['ended_at'], '2024-06-02T05:15:00Z')
        self.assertEqual(rows[2]['duration_minutes'], 45)

    def test_tz_validation(self):
        for tz in ('+15:00', '+14:01', '+05:60', 'UTC+1', '05:00', ''):
            with self.subTest(tz=tz):
                with self.assertRaises(ValueError):
                    migrate_task_log(line(tz=tz))
        rows = migrate_task_log(
            line(task='JOB-00001', tz='Z')
            + line(task='JOB-00002', tz='+14:00', start='2024-06-01 00:00',
                   end='2024-06-01 01:00')
        )
        by_id = {row['task_id']: row for row in rows}
        self.assertEqual(by_id['JOB-00001']['started_at'], '2024-06-01T10:00:00Z')
        self.assertEqual(by_id['JOB-00002']['started_at'], '2024-05-31T10:00:00Z')

    def test_duration_bounds_and_dates(self):
        ok = migrate_task_log(line(
            start='2024-06-01 00:00', end='2024-06-02 00:00', tz='UTC'))
        self.assertEqual(ok[0]['duration_minutes'], 1440)
        bad_lines = [
            line(end='2024-06-01 10:00'),
            line(start='2024-06-01 10:00', end='2024-06-01 09:00'),
            line(start='2024-06-01 00:00', end='2024-06-02 00:01'),
            line(start='2024-02-30 10:00'),
            line(start='2024-06-01T10:00'),
            line(task='JOB-1'),
            line(operator='EMP-1'),
            line(code='UNKNOWN'),
            'JOB-00001|EMP-001|2024-06-01 10:00|2024-06-01 11:00|UTC\n',
        ]
        for bad in bad_lines:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    migrate_task_log(bad)

    def test_comments_and_empty(self):
        self.assertEqual(migrate_task_log('  # header\n\n'), [])
""",
    )

    # -------------------------------------------------------------
    # E migration-03 laboratory: specimen units and reference flags
    # -------------------------------------------------------------
    add_task(
        'E', 1, 'lab_specimens',
        'Migrate legacy laboratory specimen results with unit conversion',
        r"""
A laboratory is migrating legacy specimen result dicts in `lab_specimens.py`.
Implement `migrate_specimens(records)` returning canonical lab records.

Each input record is a dict requiring keys `specimen_id`, `patient`, `test`,
`value`, `unit`, `collected` (extra keys ignored):
- `specimen_id`: strip and uppercase; must match `LAB-\d{4}`; duplicate ids
  raise `ValueError`.
- `patient`: strip and uppercase; must match `P-\d{3}`.
- `test`: strip and lowercase; must be `glucose`, `hemoglobin`, or
  `creatinine`.
- `value`: int, float, or string decimal; booleans invalid; must be finite
  and > 0.
- `unit`: matched case-insensitively. Conversions to canonical units:
  - `glucose`: `mg/dL` -> divide by 18 to `mmol/L`; `mmol/L` is canonical.
  - `hemoglobin`: `g/dL` -> multiply by 10 to `g/L`; `g/L` is canonical.
  - `creatinine`: `mg/dL` -> multiply by 88.4 to `umol/L`; `umol/L` is
    canonical.
  Any other unit for that test raises `ValueError`. Quantize the converted
  canonical value to 2 decimal places using ROUND_HALF_UP; the result must be
  > 0 and <= 100000. Output as float.
- `collected`: strict `YYYY-MM-DD HH:MM`, valid calendar date/time; output
  `YYYY-MM-DDTHH:MM:00`.
- Reference ranges (canonical units, inclusive normal range):
  - glucose mmol/L: 3.9 .. 7.8
  - hemoglobin g/L: 120.0 .. 175.0
  - creatinine umol/L: 50.0 .. 110.0
  Set `flag` to `low` if rounded value < low, `high` if > high, otherwise
  `normal`.

Return records sorted by `(collected, specimen_id)`, each with keys
`specimen_id`, `patient`, `test`, `value` (float), `unit` (canonical), 
`collected`, `flag`. Malformed input raises `ValueError`.
""",
        'lab_specimens.py',
        r"""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_SPEC_RE = re.compile(r'LAB-\d{4}')
_PATIENT_RE = re.compile(r'P-\d{3}')
_COLLECTED_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})')
_TESTS = {
    'glucose': {
        'mg/dl': ('mmol/L', 'div', Decimal(18)),
        'mmol/l': ('mmol/L', 'mul', Decimal(1)),
    },
    'hemoglobin': {
        'g/dl': ('g/L', 'mul', Decimal(10)),
        'g/l': ('g/L', 'mul', Decimal(1)),
    },
    'creatinine': {
        'mg/dl': ('umol/L', 'mul', Decimal('88.4')),
        'umol/l': ('umol/L', 'mul', Decimal(1)),
    },
}
_RANGES = {
    'glucose': (Decimal('3.9'), Decimal('7.8')),
    'hemoglobin': (Decimal('120.0'), Decimal('175.0')),
    'creatinine': (Decimal('50.0'), Decimal('110.0')),
}


def _parse_value(value):
    if isinstance(value, bool):
        raise ValueError('invalid value')
    if not isinstance(value, (int, float, str)):
        raise ValueError('invalid value')
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError('invalid value')
    if not number.is_finite() or number <= 0:
        raise ValueError('value must be positive and finite')
    return number


def _parse_collected(raw):
    if not isinstance(raw, str):
        raise ValueError('collected must be a string')
    match = _COLLECTED_RE.fullmatch(raw.strip())
    if not match:
        raise ValueError('invalid collected timestamp: ' + raw)
    parts = [int(part) for part in match.groups()]
    try:
        datetime(*parts)
    except ValueError:
        raise ValueError('invalid collected date/time: ' + raw)
    return '%04d-%02d-%02dT%02d:%02d:00' % tuple(parts)


def migrate_specimens(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    output = []
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('specimen_id', 'patient', 'test', 'value', 'unit', 'collected'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        if not isinstance(record['specimen_id'], str) or not isinstance(record['patient'], str):
            raise ValueError('specimen_id and patient must be strings')
        specimen_id = record['specimen_id'].strip().upper()
        if not _SPEC_RE.fullmatch(specimen_id):
            raise ValueError('invalid specimen id: ' + record['specimen_id'])
        if specimen_id in seen:
            raise ValueError('duplicate specimen id: ' + specimen_id)
        seen.add(specimen_id)
        patient = record['patient'].strip().upper()
        if not _PATIENT_RE.fullmatch(patient):
            raise ValueError('invalid patient: ' + record['patient'])
        test_raw = record['test']
        if not isinstance(test_raw, str):
            raise ValueError('test must be a string')
        test = test_raw.strip().lower()
        if test not in _TESTS:
            raise ValueError('unknown test: ' + test_raw)
        unit_raw = record['unit']
        if not isinstance(unit_raw, str):
            raise ValueError('unit must be a string')
        unit_key = unit_raw.strip().lower()
        if unit_key not in _TESTS[test]:
            raise ValueError('unsupported unit %s for %s' % (unit_raw, test))
        canonical_unit, op, factor = _TESTS[test][unit_key]
        number = _parse_value(record['value'])
        if op == 'div':
            converted = number / factor
        else:
            converted = number * factor
        rounded = converted.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if rounded <= 0 or rounded > Decimal(100000):
            raise ValueError('value out of range')
        low, high = _RANGES[test]
        if rounded < low:
            flag = 'low'
        elif rounded > high:
            flag = 'high'
        else:
            flag = 'normal'
        collected = _parse_collected(record['collected'])
        output.append({
            'specimen_id': specimen_id,
            'patient': patient,
            'test': test,
            'value': float(rounded),
            'unit': canonical_unit,
            'collected': collected,
            'flag': flag,
        })
    output.sort(key=lambda row: (row['collected'], row['specimen_id']))
    return output
""",
        r"""
# Legacy laboratory specimen migrator is not implemented yet.

def migrate_specimens(records):
    raise NotImplementedError('lab specimen migration not implemented')
""",
        r"""
import unittest
from lab_specimens import migrate_specimens


class LabSpecimensVisibleTests(unittest.TestCase):
    def test_basic_conversions(self):
        records = [
            {'specimen_id': 'lab-0002', 'patient': 'p-002', 'test': 'glucose',
             'value': '95', 'unit': 'mg/dL', 'collected': '2024-03-01 07:30'},
            {'specimen_id': 'LAB-0001', 'patient': 'P-001', 'test': 'hemoglobin',
             'value': '17.6', 'unit': 'g/dL', 'collected': '2024-03-01 07:00'},
        ]
        self.assertEqual(
            migrate_specimens(records),
            [
                {'specimen_id': 'LAB-0001', 'patient': 'P-001', 'test': 'hemoglobin',
                 'value': 176.0, 'unit': 'g/L',
                 'collected': '2024-03-01T07:00:00', 'flag': 'high'},
                {'specimen_id': 'LAB-0002', 'patient': 'P-002', 'test': 'glucose',
                 'value': 5.28, 'unit': 'mmol/L',
                 'collected': '2024-03-01T07:30:00', 'flag': 'normal'},
            ],
        )

    def test_unsupported_unit_rejected(self):
        records = [
            {'specimen_id': 'LAB-0001', 'patient': 'P-001', 'test': 'glucose',
             'value': 5, 'unit': 'g/L', 'collected': '2024-03-01 07:00'},
        ]
        with self.assertRaises(ValueError):
            migrate_specimens(records)

    def test_duplicate_specimen_rejected(self):
        base = {'specimen_id': 'LAB-0001', 'patient': 'P-001', 'test': 'glucose',
                'value': 5, 'unit': 'mmol/L', 'collected': '2024-03-01 07:00'}
        with self.assertRaises(ValueError):
            migrate_specimens([base, dict(base, specimen_id='lab-0001')])
""",
        r"""
import unittest
from lab_specimens import migrate_specimens


def rec(**updates):
    base = {'specimen_id': 'LAB-0001', 'patient': 'P-001', 'test': 'glucose',
            'value': 5, 'unit': 'mmol/L', 'collected': '2024-03-01 07:00'}
    base.update(updates)
    return base


class LabSpecimensHiddenTests(unittest.TestCase):
    def test_conversion_rounding_and_flags(self):
        records = [
            rec(specimen_id='LAB-0001', value='70', unit='mg/dL'),
            rec(specimen_id='LAB-0002', value='141', unit='MG/DL'),
            rec(specimen_id='LAB-0003', test='creatinine', value='1.3', unit='mg/dL'),
            rec(specimen_id='LAB-0004', test='creatinine', value='0.5', unit='mg/dL'),
            rec(specimen_id='LAB-0005', test='hemoglobin', value='12', unit='g/dL'),
        ]
        rows = migrate_specimens(records)
        by_id = {r['specimen_id']: r for r in rows}
        self.assertEqual(by_id['LAB-0001']['value'], 3.89)
        self.assertEqual(by_id['LAB-0001']['flag'], 'low')
        self.assertEqual(by_id['LAB-0002']['value'], 7.83)
        self.assertEqual(by_id['LAB-0002']['flag'], 'high')
        self.assertEqual(by_id['LAB-0002']['unit'], 'mmol/L')
        self.assertEqual(by_id['LAB-0003']['value'], 114.92)
        self.assertEqual(by_id['LAB-0003']['flag'], 'high')
        self.assertEqual(by_id['LAB-0004']['flag'], 'low')
        self.assertEqual(by_id['LAB-0005']['value'], 120.0)
        self.assertEqual(by_id['LAB-0005']['flag'], 'normal')

    def test_reference_boundaries_inclusive(self):
        records = [
            rec(specimen_id='LAB-0001', value='3.9'),
            rec(specimen_id='LAB-0002', value='7.8'),
            rec(specimen_id='LAB-0003', test='hemoglobin', value='175', unit='g/L'),
            rec(specimen_id='LAB-0004', test='creatinine', value='50', unit='umol/L'),
            rec(specimen_id='LAB-0005', test='creatinine', value='110', unit='umol/L'),
        ]
        for row in migrate_specimens(records):
            self.assertEqual(row['flag'], 'normal')

    def test_bad_values_units_and_dates(self):
        bad = [
            rec(value=0),
            rec(value='-1'),
            rec(value='nan'),
            rec(value=True),
            rec(unit='g/L'),
            rec(test='platelets'),
            rec(collected='2024-02-30 10:00'),
            rec(collected='2024-03-01T07:00'),
            rec(specimen_id='LAB-1'),
            rec(patient='P-1'),
        ]
        for record in bad:
            with self.subTest(record=record):
                with self.assertRaises(ValueError):
                    migrate_specimens([record])
        bad_rec = rec()
        del bad_rec['value']
        with self.assertRaises(ValueError):
            migrate_specimens([bad_rec])

    def test_sorting_by_collected_then_id(self):
        rows = migrate_specimens([
            rec(specimen_id='LAB-0002', collected='2024-03-01 08:00'),
            rec(specimen_id='LAB-0001', collected='2024-03-01 08:00'),
            rec(specimen_id='LAB-0003', collected='2024-03-01 07:59'),
        ])
        self.assertEqual([r['specimen_id'] for r in rows],
                         ['LAB-0003', 'LAB-0001', 'LAB-0002'])
""",
    )

    # -------------------------------------------------------------
    # E migration-04 catalog: locale-formatted product catalog
    # -------------------------------------------------------------
    add_task(
        'E', 2, 'catalog_locale',
        'Migrate locale-formatted product catalog CSV to canonical records',
        r"""
A catalog team is migrating legacy semicolon-delimited product CSV in
`catalog_locale.py`. Implement `migrate_catalog(text)` returning canonical
records.

Parsing rules:
- Parse with the standard `csv` module using `;` as delimiter.
- Ignore rows where every cell is empty after stripping whitespace.
- The first non-empty row must be a header whose 6 stripped cells equal
  `ref`, `name`, `price`, `stock`, `active`, `updated` case-insensitively;
  else raise `ValueError`. Header-only returns `[]`.
- Each data row must have exactly 6 cells (strip each); else raise `ValueError`.

Field rules:
- `ref`: strip and uppercase; must match `[A-Z]{2}-\d{4}`; duplicate refs
  (case-insensitive) raise `ValueError`.
- `name`: collapse whitespace and strip; must non-empty (case preserved).
- `price`: European decimal format. Integer part is either plain digits or
  digits grouped with `.` thousands separators in groups of exactly 3 after
  a 1-3 digit first group (e.g. `1234`, `1.234`, `1.234.567`). Optional decimal
  part is `,` followed by 1-2 digits. No sign, spaces, or other characters.
  Parse exactly to integer cents (e.g. `1.234,50` -> 123450, `12,5` -> 1250,
  `0,05` -> 5, `1.234` -> 123400). Value must be 0..999999999999 cents.
- `stock`: ASCII digits, integer 0..1000000.
- `active`: case-insensitive mapping to bool:
  true tokens: `yes`, `oui`, `ja`, `1`; false tokens: `no`, `non`, `nein`, `0`.
  Any other token raises `ValueError`.
- `updated`: legacy `DD/MM/YYYY` (exactly 2-digit day, 2-digit month, 4-digit
  year, year 1900..2100), real date; output ISO `YYYY-MM-DD`.

Return records sorted by `ref`, each with keys `ref`, `name`, `price_cents`
(int), `stock` (int), `active` (bool), `updated` (str).
Malformed input raises `ValueError`.
""",
        'catalog_locale.py',
        r"""
import csv
import io
import re
from datetime import date

_HEADER = ['ref', 'name', 'price', 'stock', 'active', 'updated']
_REF_RE = re.compile(r'[A-Z]{2}-\d{4}')
_PRICE_RE = re.compile(r'((?:\d{1,3}(?:\.\d{3})+)|(?:\d+))(?:,(\d{1,2}))?')
_DATE_RE = re.compile(r'(\d{2})/(\d{2})/(\d{4})')
_BOOL_TRUE = {'yes', 'oui', 'ja', '1'}
_BOOL_FALSE = {'no', 'non', 'nein', '0'}


def _price_cents(raw):
    match = _PRICE_RE.fullmatch(raw)
    if not match:
        raise ValueError('invalid price: ' + raw)
    whole = int(match.group(1).replace('.', ''))
    frac = match.group(2) or ''
    cents = whole * 100 + int(frac.ljust(2, '0') or '0')
    if cents > 999999999999:
        raise ValueError('price out of range')
    return cents


def _parse_date(raw):
    match = _DATE_RE.fullmatch(raw)
    if not match:
        raise ValueError('invalid date: ' + raw)
    day, month, year = (int(part) for part in match.groups())
    if year < 1900 or year > 2100:
        raise ValueError('date year out of range')
    try:
        value = date(year, month, day)
    except ValueError:
        raise ValueError('invalid calendar date: ' + raw)
    return '%04d-%02d-%02d' % (value.year, value.month, value.day)


def migrate_catalog(text):
    if not isinstance(text, str):
        raise ValueError('text must be a string')
    rows = []
    for raw in csv.reader(io.StringIO(text), delimiter=';'):
        cells = [cell.strip() for cell in raw]
        if not any(cells):
            continue
        rows.append(cells)
    if not rows:
        raise ValueError('missing header')
    header = [cell.lower() for cell in rows[0]]
    if header != _HEADER:
        raise ValueError('invalid header')
    output = []
    seen_refs = set()
    for cells in rows[1:]:
        if len(cells) != 6:
            raise ValueError('expected 6 columns')
        ref_raw, name_raw, price_raw, stock_raw, active_raw, updated_raw = cells
        ref = ref_raw.upper()
        if not _REF_RE.fullmatch(ref):
            raise ValueError('invalid ref: ' + ref_raw)
        if ref in seen_refs:
            raise ValueError('duplicate ref: ' + ref)
        seen_refs.add(ref)
        name = ' '.join(name_raw.split())
        if not name:
            raise ValueError('empty name')
        price_cents = _price_cents(price_raw)
        if not re.fullmatch(r'\d+', stock_raw):
            raise ValueError('invalid stock: ' + stock_raw)
        stock = int(stock_raw)
        if stock > 1000000:
            raise ValueError('stock out of range')
        active_key = active_raw.strip().lower()
        if active_key in _BOOL_TRUE:
            active = True
        elif active_key in _BOOL_FALSE:
            active = False
        else:
            raise ValueError('invalid active value: ' + active_raw)
        updated = _parse_date(updated_raw)
        output.append({
            'ref': ref,
            'name': name,
            'price_cents': price_cents,
            'stock': stock,
            'active': active,
            'updated': updated,
        })
    output.sort(key=lambda row: row['ref'])
    return output
""",
        r"""
# Legacy locale catalog migrator is not implemented yet.

def migrate_catalog(text):
    raise NotImplementedError('catalog migration not implemented')
""",
        r"""
import unittest
from catalog_locale import migrate_catalog


class CatalogLocaleVisibleTests(unittest.TestCase):
    def test_basic_locale_migration(self):
        text = (
            "ref;name;price;stock;active;updated\n"
            "fr-0042;Café   Mug;1.234,50;10;oui;05/03/2024\n"
            "DE-0001;Lamp;12,5;0;NEIN;29/02/2024\n"
        )
        self.assertEqual(
            migrate_catalog(text),
            [
                {'ref': 'DE-0001', 'name': 'Lamp', 'price_cents': 1250,
                 'stock': 0, 'active': False, 'updated': '2024-02-29'},
                {'ref': 'FR-0042', 'name': 'Café Mug', 'price_cents': 123450,
                 'stock': 10, 'active': True, 'updated': '2024-03-05'},
            ],
        )

    def test_bad_price_rejected(self):
        text = "ref;name;price;stock;active;updated\nFR-0001;X;12.5;1;yes;01/01/2024\n"
        with self.assertRaises(ValueError):
            migrate_catalog(text)

    def test_bad_active_rejected(self):
        text = "ref;name;price;stock;active;updated\nFR-0001;X;1;1;vrai;01/01/2024\n"
        with self.assertRaises(ValueError):
            migrate_catalog(text)
""",
        r"""
import unittest
from catalog_locale import migrate_catalog


def wrap(row):
    return "ref;name;price;stock;active;updated\n" + row + "\n"


class CatalogLocaleHiddenTests(unittest.TestCase):
    def test_price_variants_and_bounds(self):
        cases = [
            ('0,05', 5),
            ('1.234', 123400),
            ('1234,00', 123400),
            ('999.999.999,99', 99999999999),
            ('0', 0),
        ]
        for price, cents in cases:
            with self.subTest(price=price):
                row = migrate_catalog(wrap("FR-0001;X;%s;1;yes;01/01/2024" % price))[0]
                self.assertEqual(row['price_cents'], cents)
        for price in ('12.5', '1.23', '1,234,5', '1.23,45', '-1', '1.2345',
                      '', '1 000', '1.234,567'):
            with self.subTest(price=price):
                with self.assertRaises(ValueError):
                    migrate_catalog(wrap("FR-0001;X;%s;1;yes;01/01/2024" % price))

    def test_localized_booleans_and_dates(self):
        trues = ['yes', 'YES', 'oui', 'ja', '1']
        falses = ['no', 'NON', 'nein', '0']
        for token in trues:
            row = migrate_catalog(wrap("FR-0001;X;1;1;%s;01/01/2024" % token))[0]
            self.assertTrue(row['active'])
        for token in falses:
            row = migrate_catalog(wrap("FR-0001;X;1;1;%s;01/01/2024" % token))[0]
            self.assertFalse(row['active'])
        for date_raw in ('31/02/2024', '29/02/2023', '1/2/2024', '2024-03-05',
                         '01/13/2024', '01/01/1899'):
            with self.subTest(date_raw=date_raw):
                with self.assertRaises(ValueError):
                    migrate_catalog(wrap("FR-0001;X;1;1;yes;%s" % date_raw))

    def test_stock_name_duplicates_and_header(self):
        for stock in ('-1', '1000001', 'x', ''):
            with self.subTest(stock=stock):
                with self.assertRaises(ValueError):
                    migrate_catalog(wrap("FR-0001;X;1;%s;yes;01/01/2024" % stock))
        with self.assertRaises(ValueError):
            migrate_catalog(wrap("FR-0001;   ;1;1;yes;01/01/2024"))
        with self.assertRaises(ValueError):
            migrate_catalog(
                "ref;name;price;stock;active;updated\n"
                "FR-0001;X;1;1;yes;01/01/2024\n"
                "fr-0001;Y;2;1;no;01/01/2024\n"
            )
        with self.assertRaises(ValueError):
            migrate_catalog("ref;name;price;stock;active\n")
        self.assertEqual(migrate_catalog("\nREF;NAME;PRICE;STOCK;ACTIVE;UPDATED\n\n"), [])
        rows = migrate_catalog(
            "REF;NAME;PRICE;STOCK;ACTIVE;UPDATED\n"
            "ZZ-0002;  B   Item ;1;1;yes;01/01/2024\n"
            "AA-0001;A;1;1;yes;01/01/2024\n"
        )
        self.assertEqual([r['ref'] for r in rows], ['AA-0001', 'ZZ-0002'])
        self.assertEqual(rows[1]['name'], 'B Item')
""",
    )

    # -------------------------------------------------------------
    # E migration-05 courier: compact route code with checksum
    # -------------------------------------------------------------
    add_task(
        'E', 3, 'route_codes',
        'Migrate compact legacy courier route codes with checksum validation',
        r"""
A courier is migrating compact legacy route codes in `route_codes.py`.
Implement `migrate_route_code(code)` returning one structured route dict.

Legacy code format (after stripping whitespace, case-insensitive; normalize
uppercase before parsing):
`<zone><route> - <stop>.<stop>[.<stop>...] # <checksum>` with no spaces.
Precisely, it must fullmatch:
`([A-Z])(\d{2})-((?:\d{3})(?:\.\d{3})*)#(\d{1,3})`.

Rules:
- Zone letter mapping: `A`-`C` -> `north`, `D`-`F` -> `east`,
  `G`-`I` -> `south`, `J`-`L` -> `west`, `M`-`O` -> `central`.
  Any other letter raises `ValueError`.
- Route number is the two-digit number parsed as int; must be 1..99
  (`00` invalid). Output `route_id` = uppercase zone letter + zero-padded
  2-digit route number.
- Stops are `.`-separated 3-digit codes parsed as ints; each must be 1..999
  (`000` invalid). There must be 2..12 stops inclusive. Duplicate stop codes
  raise `ValueError`. Preserve stop order in output as zero-padded 3-digit
  strings.
- Checksum is the decimal integer value (leading zeros allowed). It must
  equal `(route_number + sum(stop_numbers)) % 97`; otherwise raise
  `ValueError`.

Return a dict with keys: `route_id` (str), `region` (str), `stops`
(list[str] of 3-digit codes), `stop_count` (int), `checksum` (int, the parsed
checksum value which matches the computed value).
Malformed input raises `ValueError`.
""",
        'route_codes.py',
        r"""
import re

_CODE_RE = re.compile(r'([A-Z])(\d{2})-((?:\d{3})(?:\.\d{3})*)#(\d{1,3})')
_REGIONS = {
    'A': 'north', 'B': 'north', 'C': 'north',
    'D': 'east', 'E': 'east', 'F': 'east',
    'G': 'south', 'H': 'south', 'I': 'south',
    'J': 'west', 'K': 'west', 'L': 'west',
    'M': 'central', 'N': 'central', 'O': 'central',
}


def migrate_route_code(code):
    if not isinstance(code, str):
        raise ValueError('code must be a string')
    text = code.strip().upper()
    match = _CODE_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid route code: ' + code)
    zone = match.group(1)
    if zone not in _REGIONS:
        raise ValueError('unknown zone letter: ' + zone)
    route_number = int(match.group(2))
    if route_number < 1 or route_number > 99:
        raise ValueError('route number out of range')
    stop_parts = match.group(3).split('.')
    if len(stop_parts) < 2 or len(stop_parts) > 12:
        raise ValueError('route requires 2..12 stops')
    stops = []
    seen = set()
    total = route_number
    for part in stop_parts:
        value = int(part)
        if value < 1 or value > 999:
            raise ValueError('stop code out of range')
        if value in seen:
            raise ValueError('duplicate stop code')
        seen.add(value)
        stops.append('%03d' % value)
        total += value
    checksum = int(match.group(4))
    if checksum != total % 97:
        raise ValueError('checksum mismatch')
    return {
        'route_id': '%s%02d' % (zone, route_number),
        'region': _REGIONS[zone],
        'stops': stops,
        'stop_count': len(stops),
        'checksum': checksum,
    }
""",
        r"""
# Legacy courier route code migrator is not implemented yet.

def migrate_route_code(code):
    raise NotImplementedError('route code migration not implemented')
""",
        r"""
import unittest
from route_codes import migrate_route_code


class RouteCodesVisibleTests(unittest.TestCase):
    def test_basic_route(self):
        self.assertEqual(
            migrate_route_code('A12-010.025.047#94'),
            {
                'route_id': 'A12',
                'region': 'north',
                'stops': ['010', '025', '047'],
                'stop_count': 3,
                'checksum': 94,
            },
        )

    def test_checksum_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            migrate_route_code('N12-010.025.047#95')

    def test_bad_zone_rejected(self):
        with self.assertRaises(ValueError):
            migrate_route_code('P12-010.025#47')
""",
        r"""
import unittest
from route_codes import migrate_route_code


def make(zone, route, stops):
    total = route + sum(stops)
    body = '.'.join('%03d' % value for value in stops)
    return '%s%02d-%s#%d' % (zone, route, body, total % 97)


class RouteCodesHiddenTests(unittest.TestCase):
    def test_zone_regions_and_normalization(self):
        expected = {'A': 'north', 'C': 'north', 'D': 'east', 'F': 'east',
                    'G': 'south', 'I': 'south', 'J': 'west', 'L': 'west',
                    'M': 'central', 'O': 'central'}
        for letter, region in expected.items():
            with self.subTest(letter=letter):
                result = migrate_route_code(make(letter, 3, [1, 2]))
                self.assertEqual(result['region'], region)
                self.assertEqual(result['route_id'], '%s03' % letter)
        lower = migrate_route_code(make('d', 7, [4, 8]).lower())
        self.assertEqual(lower['route_id'], 'D07')
        self.assertEqual(lower['region'], 'east')
        with self.assertRaises(ValueError):
            migrate_route_code(make('P', 3, [1, 2]))

    def test_stop_and_route_validation(self):
        with self.assertRaises(ValueError):
            migrate_route_code(make('N', 1, [1]))
        with self.assertRaises(ValueError):
            migrate_route_code(make('N', 1, list(range(1, 14))))
        with self.assertRaises(ValueError):
            migrate_route_code(make('N', 1, [10, 10]))
        with self.assertRaises(ValueError):
            migrate_route_code('N01-000.001#2')
        with self.assertRaises(ValueError):
            migrate_route_code('N00-001.002#3')
        # leading zero checksum is accepted when value matches
        result = migrate_route_code('N01-001.002#004')
        self.assertEqual(result['checksum'], 4)
        self.assertEqual(result['route_id'], 'N01')

    def test_malformed_forms(self):
        for code in ('N01-001.002', 'N01-001.02#4', 'N1-001.002#4',
                     'N01-001..002#4', ' N01-001.002#4 x', ''):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    migrate_route_code(code)
        with self.assertRaises(ValueError):
            migrate_route_code(123)

    def test_order_preserved(self):
        result = migrate_route_code(make('K', 9, [300, 20, 7]))
        self.assertEqual(result['stops'], ['300', '020', '007'])
        self.assertEqual(result['stop_count'], 3)
""",
    )

    # -------------------------------------------------------------
    # E migration-06 microgrid: device config migration with power units
    # -------------------------------------------------------------
    add_task(
        'E', 4, 'microgrid_config',
        'Migrate legacy microgrid device configuration to schema v2',
        r"""
A microgrid operator is migrating legacy device config dicts in
`microgrid_config.py`. Implement `migrate_microgrid_config(data)` returning
schema v2.

Legacy input dict requires exactly keys `site`, `devices`, `grid`, `islanding`:
- `site`: strip and uppercase; must match `MG-\d{2}` -> output `site_id`.
- `devices`: non-empty list of dicts with exact keys `id`, `label`, `kind`,
  `rating`, `unit`, `priority`:
  - `id`: strip and uppercase; must match `[A-Z][0-9]{1,3}`; unique ids.
  - `label`: collapse whitespace and strip; non-empty (case preserved).
  - `kind`: strip and lowercase mapping `batt` -> `battery`, `pv` -> `solar`,
    `load` -> `load`, `gen` -> `generator`; unknown raises `ValueError`.
  - `rating`: positive finite decimal (int, float, or string; booleans
    invalid). `unit` is case-insensitive `w` or `kw`. Convert to integer
    watts (`kw * 1000`), requiring an exact whole number of watts, 1..100000000
    inclusive -> output `rating_w`.
  - `priority`: int or digit-only string (booleans invalid), integer 1..10;
    priorities must be unique across devices. Sort output devices by
    priority ascending.
- `grid`: dict with exact keys `limit`, `unit`; same positive decimal and
  `w`/`kw` conversion rules as `rating`; output `{"import_limit_w": int}`.
- `islanding`: strip and lowercase mapping `auto` -> `automatic`,
  `manual` -> `manual`, `off` -> `disabled`; unknown raises `ValueError`.
- Unknown keys at top level, device level, or grid level raise `ValueError`;
  missing keys raise `ValueError`.

Output:
```
{
  "schema_version": 2,
  "site_id": str,
  "devices": [
    {"device_id": str, "label": str, "kind": str,
     "rating_w": int, "priority": int}
  ],
  "grid": {"import_limit_w": int},
  "islanding": str
}
```
""",
        'microgrid_config.py',
        r"""
import re
from decimal import Decimal, InvalidOperation

_SITE_RE = re.compile(r'MG-\d{2}')
_ID_RE = re.compile(r'[A-Z][0-9]{1,3}')
_KINDS = {'batt': 'battery', 'pv': 'solar', 'load': 'load', 'gen': 'generator'}
_ISLANDING = {'auto': 'automatic', 'manual': 'manual', 'off': 'disabled'}


def _to_watts(value, unit, label):
    if isinstance(value, bool):
        raise ValueError('invalid ' + label)
    if not isinstance(value, (int, float, str)):
        raise ValueError('invalid ' + label)
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError('invalid ' + label)
    if not number.is_finite() or number <= 0:
        raise ValueError(label + ' must be positive and finite')
    if not isinstance(unit, str):
        raise ValueError('unit must be a string')
    unit_key = unit.strip().lower()
    if unit_key == 'w':
        factor = Decimal(1)
    elif unit_key == 'kw':
        factor = Decimal(1000)
    else:
        raise ValueError('invalid power unit: ' + unit)
    watts = number * factor
    if watts != watts.to_integral_value():
        raise ValueError(label + ' must convert to whole watts')
    result = int(watts)
    if result < 1 or result > 100000000:
        raise ValueError(label + ' out of range')
    return result


def _parse_priority(value):
    if isinstance(value, bool):
        raise ValueError('invalid priority')
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid priority')
    if number < 1 or number > 10:
        raise ValueError('priority out of range')
    return number


def migrate_microgrid_config(data):
    if not isinstance(data, dict):
        raise ValueError('data must be a dict')
    if set(data) != {'site', 'devices', 'grid', 'islanding'}:
        raise ValueError('invalid top-level keys')
    site_raw = data['site']
    if not isinstance(site_raw, str):
        raise ValueError('site must be a string')
    site_id = site_raw.strip().upper()
    if not _SITE_RE.fullmatch(site_id):
        raise ValueError('invalid site: ' + site_raw)
    devices_raw = data['devices']
    if not isinstance(devices_raw, list) or not devices_raw:
        raise ValueError('devices must be a non-empty list')
    devices = []
    seen_ids = set()
    seen_priorities = set()
    for device in devices_raw:
        if not isinstance(device, dict):
            raise ValueError('device must be a dict')
        if set(device) != {'id', 'label', 'kind', 'rating', 'unit', 'priority'}:
            raise ValueError('invalid device keys')
        id_raw = device['id']
        if not isinstance(id_raw, str):
            raise ValueError('id must be a string')
        device_id = id_raw.strip().upper()
        if not _ID_RE.fullmatch(device_id):
            raise ValueError('invalid device id: ' + id_raw)
        if device_id in seen_ids:
            raise ValueError('duplicate device id: ' + device_id)
        seen_ids.add(device_id)
        label_raw = device['label']
        if not isinstance(label_raw, str):
            raise ValueError('label must be a string')
        label = ' '.join(label_raw.split())
        if not label:
            raise ValueError('empty label')
        kind_raw = device['kind']
        if not isinstance(kind_raw, str):
            raise ValueError('kind must be a string')
        kind_key = kind_raw.strip().lower()
        if kind_key not in _KINDS:
            raise ValueError('unknown kind: ' + kind_raw)
        rating_w = _to_watts(device['rating'], device['unit'], 'rating')
        priority = _parse_priority(device['priority'])
        if priority in seen_priorities:
            raise ValueError('duplicate priority: %d' % priority)
        seen_priorities.add(priority)
        devices.append({
            'device_id': device_id,
            'label': label,
            'kind': _KINDS[kind_key],
            'rating_w': rating_w,
            'priority': priority,
        })
    devices.sort(key=lambda item: item['priority'])
    grid = data['grid']
    if not isinstance(grid, dict) or set(grid) != {'limit', 'unit'}:
        raise ValueError('invalid grid object')
    import_limit_w = _to_watts(grid['limit'], grid['unit'], 'import_limit')
    islanding_raw = data['islanding']
    if not isinstance(islanding_raw, str):
        raise ValueError('islanding must be a string')
    islanding_key = islanding_raw.strip().lower()
    if islanding_key not in _ISLANDING:
        raise ValueError('invalid islanding: ' + islanding_raw)
    return {
        'schema_version': 2,
        'site_id': site_id,
        'devices': devices,
        'grid': {'import_limit_w': import_limit_w},
        'islanding': _ISLANDING[islanding_key],
    }
""",
        r"""
# Legacy microgrid config migrator is not implemented yet.

def migrate_microgrid_config(data):
    raise NotImplementedError('microgrid config migration not implemented')
""",
        r"""
import unittest
from microgrid_config import migrate_microgrid_config


class MicrogridConfigVisibleTests(unittest.TestCase):
    def test_basic_configuration(self):
        legacy = {
            'site': 'mg-01',
            'devices': [
                {'id': 'd1', 'label': ' Battery ', 'kind': 'batt',
                 'rating': '5', 'unit': 'kw', 'priority': '1'},
                {'id': 'd2', 'label': 'Load', 'kind': 'load',
                 'rating': '500', 'unit': 'w', 'priority': '2'},
            ],
            'grid': {'limit': '25', 'unit': 'kw'},
            'islanding': 'auto',
        }
        self.assertEqual(
            migrate_microgrid_config(legacy),
            {
                'schema_version': 2,
                'site_id': 'MG-01',
                'devices': [
                    {'device_id': 'D1', 'label': 'Battery', 'kind': 'battery',
                     'rating_w': 5000, 'priority': 1},
                    {'device_id': 'D2', 'label': 'Load', 'kind': 'load',
                     'rating_w': 500, 'priority': 2},
                ],
                'grid': {'import_limit_w': 25000},
                'islanding': 'automatic',
            },
        )

    def test_duplicate_priority_rejected(self):
        legacy = {
            'site': 'MG-01',
            'devices': [
                {'id': 'D1', 'label': 'A', 'kind': 'batt', 'rating': '1',
                 'unit': 'kw', 'priority': 1},
                {'id': 'D2', 'label': 'B', 'kind': 'load', 'rating': '1',
                 'unit': 'kw', 'priority': 1},
            ],
            'grid': {'limit': '1', 'unit': 'kw'},
            'islanding': 'auto',
        }
        with self.assertRaises(ValueError):
            migrate_microgrid_config(legacy)

    def test_bad_kind_rejected(self):
        legacy = {
            'site': 'MG-01',
            'devices': [{'id': 'D1', 'label': 'A', 'kind': 'wind', 'rating': '1',
                         'unit': 'kw', 'priority': 1}],
            'grid': {'limit': '1', 'unit': 'kw'},
            'islanding': 'auto',
        }
        with self.assertRaises(ValueError):
            migrate_microgrid_config(legacy)
""",
        r"""
import unittest
from microgrid_config import migrate_microgrid_config


def device(**updates):
    base = {'id': 'D1', 'label': 'Unit', 'kind': 'batt', 'rating': '1',
            'unit': 'kw', 'priority': 1}
    base.update(updates)
    return base


def cfg(devices=None, **updates):
    data = {
        'site': 'MG-02',
        'devices': devices if devices is not None else [device()],
        'grid': {'limit': '10', 'unit': 'kw'},
        'islanding': 'auto',
    }
    data.update(updates)
    return data


class MicrogridConfigHiddenTests(unittest.TestCase):
    def test_units_conversion_and_priority_sorting(self):
        data = cfg(devices=[
            device(id='d3', rating='0.001', unit='KW', priority='3', kind='PV'),
            device(id='d1', rating='500', unit='W', priority=1, kind='GEN'),
            device(id='d2', rating='4.5', unit='kw', priority=2),
        ], grid={'limit': '0.5', 'unit': 'kw'}, islanding='OFF')
        result = migrate_microgrid_config(data)
        self.assertEqual([d['device_id'] for d in result['devices']], ['D1', 'D2', 'D3'])
        self.assertEqual([d['rating_w'] for d in result['devices']], [500, 4500, 1])
        self.assertEqual([d['kind'] for d in result['devices']], ['generator', 'battery', 'solar'])
        self.assertEqual(result['grid']['import_limit_w'], 500)
        self.assertEqual(result['islanding'], 'disabled')
        for rating, unit in (('1.2345', 'kw'), ('0.0005', 'kw'), ('0', 'w'),
                             ('-1', 'w'), (True, 'w'), ('1', 'mw')):
            with self.subTest(rating=rating, unit=unit):
                with self.assertRaises(ValueError):
                    migrate_microgrid_config(cfg(devices=[device(rating=rating, unit=unit)]))

    def test_duplicates_and_bounds(self):
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(devices=[device(id='d1'), device(id='D1', priority=2)]))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(devices=[device(priority=1), device(id='D2', priority='01')]))
        for priority in (0, 11, True, 'x'):
            with self.subTest(priority=priority):
                with self.assertRaises(ValueError):
                    migrate_microgrid_config(cfg(devices=[device(priority=priority)]))
        for site in ('MG-1', 'MG-123', 'XX-01'):
            with self.subTest(site=site):
                with self.assertRaises(ValueError):
                    migrate_microgrid_config(cfg(site=site))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(devices=[]))

    def test_unknown_and_missing_keys(self):
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(extra=1))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(devices=[device(extra=1)]))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(grid={'limit': '1', 'unit': 'kw', 'extra': 1}))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(devices=[device(label='   ')]))
        with self.assertRaises(ValueError):
            migrate_microgrid_config(cfg(islanding='maybe'))
        missing = cfg()
        del missing['grid']
        with self.assertRaises(ValueError):
            migrate_microgrid_config(missing)

    def test_site_and_label_normalization(self):
        result = migrate_microgrid_config(cfg(
            site=' mg-99 ', devices=[device(label='  Big   Unit ')]))
        self.assertEqual(result['site_id'], 'MG-99')
        self.assertEqual(result['devices'][0]['label'], 'Big Unit')
""",
    )

    # -------------------------------------------------------------
    # E migration-07 production: step DAG migration
    # -------------------------------------------------------------
    add_task(
        'E', 5, 'process_dag',
        'Migrate legacy production process steps to a validated DAG',
        r"""
A production team is migrating legacy process step definitions in
`process_dag.py`. Implement `migrate_process(data)` returning schema v2.

Legacy input dict has exactly keys `line` and `steps`:
- `line`: strip and uppercase; must match `[A-Z]\d{1,2}` with the number
  1..99; output uppercase letter plus zero-padded 2-digit number (e.g.
  `l2` -> `L02`; `L0` invalid).
- `steps`: non-empty list of dicts with exact keys `name`, `minutes`, `after`:
  - `name`: strip and lowercase; must match `[a-z][a-z0-9_]*`; unique names.
  - `minutes`: int, float, or decimal string (booleans invalid), finite and
    > 0, at most 600. Convert to seconds = minutes * 60; the result must be an
    exact whole integer number of seconds and 1..36000 inclusive ->
    `duration_seconds` int.
  - `after`: `None` or a string. Empty/whitespace string means no
    dependencies. Otherwise split on `,`, strip each item; empty items (e.g.
    trailing comma) raise `ValueError`. Normalize each dependency lowercase;
    duplicates within one `after` list raise `ValueError`. Each dependency
    must name an existing step, and a step may not depend on itself.
- Dependencies must form a DAG (any cycle raises `ValueError`).

Output:
- `steps`: sorted by `id` ascending, each
  `{"id": str, "duration_seconds": int, "dependencies": [str, ...]}`
  with `dependencies` sorted ascending.
- `order`: deterministic topological order computed by Kahn's algorithm,
  always choosing the lexicographically smallest currently available step
  (all dependencies already placed).
- `total_duration_seconds`: sum of all step durations.

Return:
```
{
  "schema_version": 2,
  "line": str,
  "steps": [...],
  "order": [step_id, ...],
  "total_duration_seconds": int
}
```
Malformed input or cycles raise `ValueError`.
""",
        'process_dag.py',
        r"""
import re
from decimal import Decimal, InvalidOperation

_LINE_RE = re.compile(r'([A-Z])(\d{1,2})')
_NAME_RE = re.compile(r'[a-z][a-z0-9_]*')


def _line(raw):
    if not isinstance(raw, str):
        raise ValueError('line must be a string')
    text = raw.strip().upper()
    match = _LINE_RE.fullmatch(text)
    if not match:
        raise ValueError('invalid line: ' + raw)
    number = int(match.group(2))
    if number < 1 or number > 99:
        raise ValueError('line number out of range')
    return '%s%02d' % (match.group(1), number)


def _seconds(value):
    if isinstance(value, bool):
        raise ValueError('invalid minutes')
    if not isinstance(value, (int, float, str)):
        raise ValueError('invalid minutes')
    try:
        minutes = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError('invalid minutes')
    if not minutes.is_finite() or minutes <= 0 or minutes > 600:
        raise ValueError('minutes out of range')
    seconds = minutes * Decimal(60)
    if seconds != seconds.to_integral_value():
        raise ValueError('minutes must convert to whole seconds')
    result = int(seconds)
    if result < 1 or result > 36000:
        raise ValueError('duration out of range')
    return result


def _name(raw):
    if not isinstance(raw, str):
        raise ValueError('step name must be a string')
    name = raw.strip().lower()
    if not _NAME_RE.fullmatch(name):
        raise ValueError('invalid step name: ' + raw)
    return name


def migrate_process(data):
    if not isinstance(data, dict) or set(data) != {'line', 'steps'}:
        raise ValueError('invalid top-level keys')
    line = _line(data['line'])
    steps_raw = data['steps']
    if not isinstance(steps_raw, list) or not steps_raw:
        raise ValueError('steps must be a non-empty list')
    parsed = []
    seen = set()
    for step in steps_raw:
        if not isinstance(step, dict) or set(step) != {'name', 'minutes', 'after'}:
            raise ValueError('invalid step object')
        name = _name(step['name'])
        if name in seen:
            raise ValueError('duplicate step: ' + name)
        seen.add(name)
        duration = _seconds(step['minutes'])
        after_raw = step['after']
        dependencies = []
        if after_raw is not None:
            if not isinstance(after_raw, str):
                raise ValueError('after must be a string or None')
            if after_raw.strip():
                seen_deps = set()
                for item in after_raw.split(','):
                    dep_text = item.strip().lower()
                    if not dep_text:
                        raise ValueError('empty dependency entry')
                    if not _NAME_RE.fullmatch(dep_text):
                        raise ValueError('invalid dependency name: ' + item)
                    if dep_text in seen_deps:
                        raise ValueError('duplicate dependency: ' + dep_text)
                    if dep_text == name:
                        raise ValueError('step cannot depend on itself')
                    seen_deps.add(dep_text)
                    dependencies.append(dep_text)
        parsed.append({'id': name, 'duration_seconds': duration,
                       'dependencies': dependencies})
    all_ids = {item['id'] for item in parsed}
    for item in parsed:
        for dep in item['dependencies']:
            if dep not in all_ids:
                raise ValueError('unknown dependency: ' + dep)
        item['dependencies'].sort()
    remaining = {item['id']: set(item['dependencies']) for item in parsed}
    order = []
    while remaining:
        ready = sorted(node for node, deps in remaining.items() if not deps)
        if not ready:
            raise ValueError('dependency cycle detected')
        pick = ready[0]
        order.append(pick)
        del remaining[pick]
        for deps in remaining.values():
            deps.discard(pick)
    steps = sorted(parsed, key=lambda item: item['id'])
    return {
        'schema_version': 2,
        'line': line,
        'steps': steps,
        'order': order,
        'total_duration_seconds': sum(item['duration_seconds'] for item in steps),
    }
""",
        r"""
# Legacy production process DAG migrator is not implemented yet.

def migrate_process(data):
    raise NotImplementedError('process DAG migration not implemented')
""",
        r"""
import unittest
from process_dag import migrate_process


class ProcessDagVisibleTests(unittest.TestCase):
    def test_basic_dag(self):
        legacy = {
            'line': 'l2',
            'steps': [
                {'name': 'prep', 'minutes': '5', 'after': ''},
                {'name': 'mix', 'minutes': '8', 'after': 'prep'},
                {'name': 'bake', 'minutes': '12.5', 'after': 'mix'},
            ],
        }
        self.assertEqual(
            migrate_process(legacy),
            {
                'schema_version': 2,
                'line': 'L02',
                'steps': [
                    {'id': 'bake', 'duration_seconds': 750, 'dependencies': ['mix']},
                    {'id': 'mix', 'duration_seconds': 480, 'dependencies': ['prep']},
                    {'id': 'prep', 'duration_seconds': 300, 'dependencies': []},
                ],
                'order': ['prep', 'mix', 'bake'],
                'total_duration_seconds': 1530,
            },
        )

    def test_cycle_rejected(self):
        legacy = {
            'line': 'L1',
            'steps': [
                {'name': 'a', 'minutes': 1, 'after': 'b'},
                {'name': 'b', 'minutes': 1, 'after': 'a'},
            ],
        }
        with self.assertRaises(ValueError):
            migrate_process(legacy)

    def test_unknown_dependency_rejected(self):
        legacy = {
            'line': 'L1',
            'steps': [{'name': 'a', 'minutes': 1, 'after': 'missing'}],
        }
        with self.assertRaises(ValueError):
            migrate_process(legacy)
""",
        r"""
import unittest
from process_dag import migrate_process


def step(name, minutes=1, after=''):
    return {'name': name, 'minutes': minutes, 'after': after}


class ProcessDagHiddenTests(unittest.TestCase):
    def test_lexicographic_kahn_order_and_sorting(self):
        legacy = {
            'line': 'L9',
            'steps': [
                step('d'),
                step('c'),
                step('b', after='c'),
                step('a'),
            ],
        }
        result = migrate_process(legacy)
        self.assertEqual(result['order'], ['a', 'c', 'b', 'd'])
        self.assertEqual([s['id'] for s in result['steps']], ['a', 'b', 'c', 'd'])
        self.assertEqual(result['line'], 'L09')
        self.assertEqual(result['total_duration_seconds'], 240)
        self.assertEqual(result['steps'][1]['dependencies'], ['c'])

    def test_multiple_dependencies_sorted(self):
        legacy = {'line': 'L3', 'steps': [
            step('z', after=' b , a '),
            step('a'),
            step('b'),
        ]}
        result = migrate_process(legacy)
        z = [s for s in result['steps'] if s['id'] == 'z'][0]
        self.assertEqual(z['dependencies'], ['a', 'b'])
        self.assertEqual(result['order'], ['a', 'b', 'z'])

    def test_duration_conversion_and_bounds(self):
        result = migrate_process({'line': 'L1', 'steps': [
            step('a', '0.05'), step('b', '12.5')]})
        by_id = {s['id']: s for s in result['steps']}
        self.assertEqual(by_id['a']['duration_seconds'], 3)
        self.assertEqual(by_id['b']['duration_seconds'], 750)
        for minutes in ('0.01', 0, -1, 601, 'nan', True, 'x'):
            with self.subTest(minutes=minutes):
                with self.assertRaises(ValueError):
                    migrate_process({'line': 'L1', 'steps': [step('a', minutes)]})

    def test_dependency_errors(self):
        bad_cases = [
            [step('a', after='a')],
            [step('a', after='b'), step('b', after='c'), step('c', after='a')],
            [step('a', after='missing')],
            [step('a', after='b, b'), step('b')],
            [step('a', after='b,')],
            [step('a', after=',b')],
            [step('a', after='bad dep')],
            [step('Mix'), step('mix')],
            [step('1bad')],
            [step('a', after=42)],
        ]
        for steps in bad_cases:
            with self.subTest(steps=steps):
                with self.assertRaises(ValueError):
                    migrate_process({'line': 'L1', 'steps': steps})

    def test_structure_and_line_validation(self):
        for line in ('L0', 'L100', '1A', '', 'AB'):
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    migrate_process({'line': line, 'steps': [step('a')]})
        with self.assertRaises(ValueError):
            migrate_process({'line': 'L1', 'steps': []})
        with self.assertRaises(ValueError):
            migrate_process({'line': 'L1', 'steps': [step('a')], 'extra': 1})
        with self.assertRaises(ValueError):
            migrate_process({'line': 'L1', 'steps': [
                {'name': 'a', 'minutes': 1, 'after': '', 'extra': 1}]})
""",
    )

    # -------------------------------------------------------------
    # E migration-08 university: academic calendar migration
    # -------------------------------------------------------------
    add_task(
        'E', 6, 'academic_calendar',
        'Migrate legacy university academic calendars with week breakdowns',
        r"""
A university registrar is migrating legacy academic calendar records in
`academic_calendar.py`. Implement `migrate_calendar(records)` returning
canonical term calendars.

Each input record is a dict requiring keys `term`, `start`, `end`; optional
key `holidays` defaults to `[]` (extra keys ignored):
- `term`: strip and uppercase; must match `(\d{4})(SP|SU|FA)` with year
  2000..2100. Map `SP` -> `spring`, `SU` -> `summer`, `FA` -> `fall`.
  Output term string `"YYYY-season"` (e.g. `"2024-fall"`). Duplicate terms
  raise `ValueError`.
- `start`, `end`: strict `YYYY-MM-DD`, real dates, years 2000..2100.
  Require `end > start` and `(end - start).days <= 200`.
- `holidays`: list of strict `YYYY-MM-DD` dates; each must fall within
  `start..end` inclusive; duplicates raise `ValueError`.
- Instructional days are Monday-Friday dates that are not in `holidays`.
- Weeks are 7-day blocks anchored at `start`: week 1 is `start..start+6`,
  week 2 is `start+7..start+13`, and so on, with the final week's end clipped
  to `end`. Only blocks whose start is <= `end` are included. For each week
  output `{"week": n, "start": str, "end": str, "instructional_days": int}`
  for the weekday non-holiday days in that clipped block.
- `instructional_days` at the term level is the total number of weekday
  non-holiday days in `start..end`.
- Output `holidays` sorted ascending as ISO date strings.

Return records sorted by `(start, term)`, each with keys `term`, `start`,
`end`, `instructional_days` (int), `weeks` (list), `holidays` (list).
Malformed input raises `ValueError`.
""",
        'academic_calendar.py',
        r"""
import re
from datetime import date, timedelta

_TERM_RE = re.compile(r'(\d{4})(SP|SU|FA)')
_DATE_RE = re.compile(r'(\d{4})-(\d{2})-(\d{2})')
_SEASONS = {'SP': 'spring', 'SU': 'summer', 'FA': 'fall'}


def _parse_date(raw, label):
    if not isinstance(raw, str):
        raise ValueError(label + ' must be a string')
    match = _DATE_RE.fullmatch(raw.strip())
    if not match:
        raise ValueError('invalid ' + label + ' date: ' + raw)
    year, month, day = (int(part) for part in match.groups())
    if year < 2000 or year > 2100:
        raise ValueError(label + ' year out of range')
    try:
        return date(year, month, day)
    except ValueError:
        raise ValueError('invalid ' + label + ' date: ' + raw)


def _iso(value):
    return '%04d-%02d-%02d' % (value.year, value.month, value.day)


def _instructional_count(start, end, holiday_set):
    count = 0
    current = start
    while current <= end:
        if current.weekday() < 5 and current not in holiday_set:
            count += 1
        current += timedelta(days=1)
    return count


def migrate_calendar(records):
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    output = []
    seen_terms = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError('record must be a dict')
        for key in ('term', 'start', 'end'):
            if key not in record:
                raise ValueError('missing field: ' + key)
        term_raw = record['term']
        if not isinstance(term_raw, str):
            raise ValueError('term must be a string')
        match = _TERM_RE.fullmatch(term_raw.strip().upper())
        if not match:
            raise ValueError('invalid term: ' + term_raw)
        year = int(match.group(1))
        if year < 2000 or year > 2100:
            raise ValueError('term year out of range')
        season = _SEASONS[match.group(2)]
        term = '%04d-%s' % (year, season)
        if term in seen_terms:
            raise ValueError('duplicate term: ' + term)
        seen_terms.add(term)
        start = _parse_date(record['start'], 'start')
        end = _parse_date(record['end'], 'end')
        if end <= start:
            raise ValueError('end must be after start')
        if (end - start).days > 200:
            raise ValueError('term span too long')
        holidays_raw = record.get('holidays', [])
        if holidays_raw is None:
            holidays_raw = []
        if not isinstance(holidays_raw, list):
            raise ValueError('holidays must be a list')
        holidays = []
        holiday_set = set()
        for raw in holidays_raw:
            holiday = _parse_date(raw, 'holiday')
            if holiday < start or holiday > end:
                raise ValueError('holiday outside term')
            if holiday in holiday_set:
                raise ValueError('duplicate holiday')
            holiday_set.add(holiday)
            holidays.append(holiday)
        holidays.sort()
        weeks = []
        week_number = 1
        block_start = start
        while block_start <= end:
            block_end = min(block_start + timedelta(days=6), end)
            weeks.append({
                'week': week_number,
                'start': _iso(block_start),
                'end': _iso(block_end),
                'instructional_days': _instructional_count(
                    block_start, block_end, holiday_set),
            })
            week_number += 1
            block_start += timedelta(days=7)
        total = _instructional_count(start, end, holiday_set)
        output.append({
            'term': term,
            'start': _iso(start),
            'end': _iso(end),
            'instructional_days': total,
            'weeks': weeks,
            'holidays': [_iso(value) for value in holidays],
        })
    output.sort(key=lambda row: (row['start'], row['term']))
    return output
""",
        r"""
# Legacy academic calendar migrator is not implemented yet.

def migrate_calendar(records):
    raise NotImplementedError('academic calendar migration not implemented')
""",
        r"""
import unittest
from academic_calendar import migrate_calendar


class AcademicCalendarVisibleTests(unittest.TestCase):
    def test_basic_term(self):
        records = [{
            'term': '2024fa',
            'start': '2024-08-26',
            'end': '2024-09-06',
            'holidays': ['2024-09-02'],
        }]
        result = migrate_calendar(records)
        self.assertEqual(len(result), 1)
        term = result[0]
        self.assertEqual(term['term'], '2024-fall')
        self.assertEqual(term['instructional_days'], 9)
        self.assertEqual(term['holidays'], ['2024-09-02'])
        self.assertEqual(len(term['weeks']), 2)
        self.assertEqual(term['weeks'][0], {
            'week': 1, 'start': '2024-08-26', 'end': '2024-09-01',
            'instructional_days': 5,
        })
        self.assertEqual(term['weeks'][1]['instructional_days'], 4)

    def test_duplicate_term_rejected(self):
        base = {'term': '2024FA', 'start': '2024-08-26', 'end': '2024-09-06'}
        with self.assertRaises(ValueError):
            migrate_calendar([base, dict(base, term='2024fa')])

    def test_holiday_outside_term_rejected(self):
        record = {'term': '2024FA', 'start': '2024-08-26',
                  'end': '2024-09-06', 'holidays': ['2024-09-07']}
        with self.assertRaises(ValueError):
            migrate_calendar([record])
""",
        r"""
import unittest
from academic_calendar import migrate_calendar


def rec(**updates):
    base = {'term': '2024FA', 'start': '2024-08-26',
            'end': '2024-09-06', 'holidays': []}
    base.update(updates)
    return base


class AcademicCalendarHiddenTests(unittest.TestCase):
    def test_partial_weeks_and_weekend_holiday(self):
        result = migrate_calendar([rec(
            term='2024SP', start='2024-09-01', end='2024-09-09',
            holidays=['2024-09-07'])])[0]
        self.assertEqual(result['term'], '2024-spring')
        self.assertEqual(len(result['weeks']), 2)
        self.assertEqual(result['weeks'][0]['end'], '2024-09-07')
        self.assertEqual(result['weeks'][0]['instructional_days'], 5)
        self.assertEqual(result['weeks'][1], {
            'week': 2, 'start': '2024-09-08', 'end': '2024-09-09',
            'instructional_days': 1,
        })
        self.assertEqual(result['instructional_days'], 6)

    def test_weekday_holiday_reduces_counts(self):
        result = migrate_calendar([rec(
            term='2024SU', start='2024-06-03', end='2024-06-16',
            holidays=['2024-06-05', '2024-06-12'])])[0]
        self.assertEqual(result['weeks'][0]['instructional_days'], 4)
        self.assertEqual(result['weeks'][1]['instructional_days'], 4)
        self.assertEqual(result['instructional_days'], 8)

    def test_validation_errors(self):
        cases = [
            rec(term='2024WI'), rec(term='FA2024'), rec(term='1999FA'),
            rec(start='2024-02-30'), rec(end='2024-08-26'),
            rec(start='2024-01-01', end='2024-07-25'),
            rec(holidays=['2024-09-07']),
            rec(holidays=['2024-08-26', '2024-08-26']),
            rec(holidays='2024-08-26'),
        ]
        for record in cases:
            with self.subTest(record=record):
                with self.assertRaises(ValueError):
                    migrate_calendar([record])
        with self.assertRaises(ValueError):
            migrate_calendar([rec(term='2024FA'), rec(term='2024FA', start='2024-09-10', end='2024-09-20')])

    def test_sorting_and_default_holidays(self):
        rows = migrate_calendar([
            rec(term='2024FA', start='2024-08-26', end='2024-09-06'),
            rec(term='2024SP', start='2024-01-08', end='2024-01-19'),
        ])
        self.assertEqual([r['term'] for r in rows], ['2024-spring', '2024-fall'])
        self.assertEqual(rows[0]['holidays'], [])
        no_key = {'term': '2024SU', 'start': '2024-06-03', 'end': '2024-06-14'}
        self.assertEqual(migrate_calendar([no_key])[0]['instructional_days'], 10)
""",
    )

    # -------------------------------------------------------------
    # E task3-migration-config credit: legacy scoring rules
    # -------------------------------------------------------------
    add_task(
        'E', 7, 'credit_rules',
        'Migrate legacy credit scoring configuration to normalized schema v2',
        r"""
A credit bureau is migrating legacy scoring config dicts in `credit_rules.py`.
Implement `migrate_credit_config(config)` returning schema v2.

Legacy input dict: required keys `model`, `version`, `base_score`, `bands`;
optional key `overrides` defaults to `[]`. Unknown top-level keys raise
`ValueError`.
- `version`: must be actual int 1 (booleans invalid), otherwise `ValueError`.
- `model`: strip and lowercase; must match `[a-z0-9][a-z0-9-]{2,31}`.
- `base_score`: int or digit-only string (booleans invalid), 0..850.
- `bands`: non-empty list of dicts with exact keys `min`, `max`, `decision`:
  - `min`, `max`: int or digit-only string (booleans invalid), each 0..850.
  - `decision`: strip and lowercase, one of `approve`, `review`, `decline`.
  - After sorting bands by `min`, they must cover 0..850 contiguously with no
    gaps or overlap: first `min == 0`, each next `min == previous max + 1`,
    each `min <= max`, and final `max == 850`. Output bands sorted ascending
    with ints.
- `overrides`: list of dicts. Each override must have keys `field`, `decision`,
  `reason`, and exactly one legacy operator key from:
  `equals`, `not_equals`, `lt`, `lte`, `gt`, `gte`.
  No other keys are allowed. Operator mapping to output:
  `equals` -> `eq`, `not_equals` -> `ne`, and `lt`/`lte`/`gt`/`gte` keep
  their names.
  - `field`: strip and lowercase, one of `bankruptcy`, `delinquencies`,
    `utilization`, `income`.
  - The operator key's value is parsed by field:
    - `bankruptcy`: bool, or case-insensitive string `yes/true/1` -> True,
      `no/false/0` -> False.
    - `delinquencies`: int or digit-only string, 0..20 -> int.
    - `utilization`: decimal ratio 0..1 with at most 4 fractional digits
      (string, int, or float; booleans invalid); convert exactly to basis
      points = ratio * 10000 (0..10000 int), rejecting non-integer results.
    - `income`: int or digit-only string, 0..1000000000 -> int.
  - `decision`: strip and lowercase, one of `approve`, `review`, `decline`.
  - `reason`: non-empty string; strip and preserve text/case.
  - Duplicate `(field, mapped operator)` conditions raise `ValueError`.
  - Output overrides sorted by `(field, operator)`, each with keys `field`,
    `operator`, `value`, `decision`, `reason`.

Output:
```
{
  "schema_version": 2,
  "model": str,
  "base_score": int,
  "bands": [{"min": int, "max": int, "decision": str}],
  "overrides": [{"field": str, "operator": str, "value": bool|int,
                 "decision": str, "reason": str}]
}
```
Malformed input raises `ValueError`.
""",
        'credit_rules.py',
        r"""
import re
from decimal import Decimal, InvalidOperation

_MODEL_RE = re.compile(r'[a-z0-9][a-z0-9-]{2,31}')
_OPERATORS = {
    'equals': 'eq',
    'not_equals': 'ne',
    'lt': 'lt',
    'lte': 'lte',
    'gt': 'gt',
    'gte': 'gte',
}
_FIELDS = {'bankruptcy', 'delinquencies', 'utilization', 'income'}
_DECISIONS = {'approve', 'review', 'decline'}


def _int_in_range(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError('invalid ' + label)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r'\d+', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError('invalid ' + label)
    if number < low or number > high:
        raise ValueError(label + ' out of range')
    return number


def _bool_value(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ('yes', 'true', '1'):
            return True
        if lowered in ('no', 'false', '0'):
            return False
    raise ValueError('invalid bankruptcy value')


def _util_bps(value):
    if isinstance(value, bool):
        raise ValueError('invalid utilization')
    if not isinstance(value, (int, float, str)):
        raise ValueError('invalid utilization')
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError('invalid utilization')
    if not number.is_finite() or number < 0 or number > 1:
        raise ValueError('utilization out of range')
    bps = number * Decimal(10000)
    if bps != bps.to_integral_value():
        raise ValueError('utilization has too many decimals')
    return int(bps)


def _parse_override(override):
    if not isinstance(override, dict):
        raise ValueError('override must be a dict')
    op_keys = [key for key in override if key in _OPERATORS]
    if len(op_keys) != 1:
        raise ValueError('override requires exactly one operator key')
    op_key = op_keys[0]
    if set(override) != {'field', 'decision', 'reason', op_key}:
        raise ValueError('invalid override keys')
    field_raw = override['field']
    if not isinstance(field_raw, str):
        raise ValueError('field must be a string')
    field = field_raw.strip().lower()
    if field not in _FIELDS:
        raise ValueError('unknown override field: ' + field_raw)
    raw_value = override[op_key]
    if field == 'bankruptcy':
        value = _bool_value(raw_value)
    elif field == 'delinquencies':
        value = _int_in_range(raw_value, 0, 20, 'delinquencies')
    elif field == 'utilization':
        value = _util_bps(raw_value)
    else:
        value = _int_in_range(raw_value, 0, 1000000000, 'income')
    decision_raw = override['decision']
    if not isinstance(decision_raw, str):
        raise ValueError('decision must be a string')
    decision = decision_raw.strip().lower()
    if decision not in _DECISIONS:
        raise ValueError('invalid override decision: ' + decision_raw)
    reason_raw = override['reason']
    if not isinstance(reason_raw, str):
        raise ValueError('reason must be a string')
    reason = reason_raw.strip()
    if not reason:
        raise ValueError('reason must be non-empty')
    return {
        'field': field,
        'operator': _OPERATORS[op_key],
        'value': value,
        'decision': decision,
        'reason': reason,
    }


def migrate_credit_config(config):
    if not isinstance(config, dict):
        raise ValueError('config must be a dict')
    allowed_top = {'model', 'version', 'base_score', 'bands', 'overrides'}
    if set(config) - allowed_top:
        raise ValueError('unknown top-level keys')
    for required in ('model', 'version', 'base_score', 'bands'):
        if required not in config:
            raise ValueError('missing key: ' + required)
    version = config['version']
    if isinstance(version, bool) or version != 1 or not isinstance(version, int):
        raise ValueError('unsupported version')
    model_raw = config['model']
    if not isinstance(model_raw, str):
        raise ValueError('model must be a string')
    model = model_raw.strip().lower()
    if not _MODEL_RE.fullmatch(model):
        raise ValueError('invalid model: ' + model_raw)
    base_score = _int_in_range(config['base_score'], 0, 850, 'base_score')
    bands_raw = config['bands']
    if not isinstance(bands_raw, list) or not bands_raw:
        raise ValueError('bands must be a non-empty list')
    bands = []
    for band in bands_raw:
        if not isinstance(band, dict) or set(band) != {'min', 'max', 'decision'}:
            raise ValueError('invalid band object')
        minimum = _int_in_range(band['min'], 0, 850, 'band min')
        maximum = _int_in_range(band['max'], 0, 850, 'band max')
        if minimum > maximum:
            raise ValueError('band min exceeds max')
        decision_raw = band['decision']
        if not isinstance(decision_raw, str):
            raise ValueError('decision must be a string')
        decision = decision_raw.strip().lower()
        if decision not in _DECISIONS:
            raise ValueError('invalid band decision: ' + decision_raw)
        bands.append({'min': minimum, 'max': maximum, 'decision': decision})
    bands.sort(key=lambda item: item['min'])
    if bands[0]['min'] != 0:
        raise ValueError('bands must start at 0')
    expected_min = 0
    for band in bands:
        if band['min'] != expected_min:
            raise ValueError('bands must be contiguous')
        expected_min = band['max'] + 1
    if bands[-1]['max'] != 850:
        raise ValueError('bands must cover through 850')

    overrides_raw = config.get('overrides', [])
    if not isinstance(overrides_raw, list):
        raise ValueError('overrides must be a list')
    overrides = []
    seen_conditions = set()
    for raw in overrides_raw:
        override = _parse_override(raw)
        key = (override['field'], override['operator'])
        if key in seen_conditions:
            raise ValueError('duplicate override condition')
        seen_conditions.add(key)
        overrides.append(override)
    overrides.sort(key=lambda item: (item['field'], item['operator']))
    return {
        'schema_version': 2,
        'model': model,
        'base_score': base_score,
        'bands': bands,
        'overrides': overrides,
    }
""",
        r"""
# Legacy credit scoring config migrator is not implemented yet.

def migrate_credit_config(config):
    raise NotImplementedError('credit rule migration not implemented')
""",
        r"""
import unittest
from credit_rules import migrate_credit_config


class CreditRulesVisibleTests(unittest.TestCase):
    def test_basic_migration(self):
        legacy = {
            'model': 'Scorecard-V1',
            'version': 1,
            'base_score': '600',
            'bands': [
                {'min': '0', 'max': '579', 'decision': 'DECLINE'},
                {'min': '580', 'max': '719', 'decision': 'review'},
                {'min': '720', 'max': '850', 'decision': 'approve'},
            ],
            'overrides': [
                {'field': 'bankruptcy', 'equals': 'yes',
                 'decision': 'decline', 'reason': 'BK'},
            ],
        }
        self.assertEqual(
            migrate_credit_config(legacy),
            {
                'schema_version': 2,
                'model': 'scorecard-v1',
                'base_score': 600,
                'bands': [
                    {'min': 0, 'max': 579, 'decision': 'decline'},
                    {'min': 580, 'max': 719, 'decision': 'review'},
                    {'min': 720, 'max': 850, 'decision': 'approve'},
                ],
                'overrides': [
                    {'field': 'bankruptcy', 'operator': 'eq', 'value': True,
                     'decision': 'decline', 'reason': 'BK'},
                ],
            },
        )

    def test_gap_in_bands_rejected(self):
        legacy = {
            'model': 'score-v1', 'version': 1, 'base_score': 600,
            'bands': [
                {'min': '0', 'max': '579', 'decision': 'decline'},
                {'min': '581', 'max': '850', 'decision': 'approve'},
            ],
        }
        with self.assertRaises(ValueError):
            migrate_credit_config(legacy)

    def test_unknown_field_rejected(self):
        legacy = {
            'model': 'score-v1', 'version': 1, 'base_score': 600,
            'bands': [{'min': '0', 'max': '850', 'decision': 'review'}],
            'overrides': [{'field': 'age', 'lt': '18', 'decision': 'decline',
                           'reason': 'minors'}],
        }
        with self.assertRaises(ValueError):
            migrate_credit_config(legacy)
""",
        r"""
import unittest
from credit_rules import migrate_credit_config


def base(**updates):
    data = {
        'model': 'score-v1',
        'version': 1,
        'base_score': 600,
        'bands': [
            {'min': '0', 'max': '579', 'decision': 'decline'},
            {'min': '580', 'max': '719', 'decision': 'review'},
            {'min': '720', 'max': '850', 'decision': 'approve'},
        ],
        'overrides': [],
    }
    data.update(updates)
    return data


class CreditRulesHiddenTests(unittest.TestCase):
    def test_operator_mapping_and_value_types(self):
        overrides = [
            {'field': 'delinquencies', 'not_equals': '3', 'decision': 'review', 'reason': 'd'},
            {'field': 'utilization', 'lte': '0.75', 'decision': 'decline', 'reason': 'u'},
            {'field': 'income', 'gt': '50000', 'decision': 'approve', 'reason': 'i'},
            {'field': 'bankruptcy', 'equals': 'TRUE', 'decision': 'decline', 'reason': 'b'},
            {'field': 'income', 'gte': 0, 'decision': 'review', 'reason': 'i0'},
            {'field': 'utilization', 'lt': '0.1234', 'decision': 'review', 'reason': 'u0'},
            {'field': 'delinquencies', 'equals': 0, 'decision': 'approve', 'reason': 'd0'},
        ]
        result = migrate_credit_config(base(overrides=overrides))
        by_key = {(o['field'], o['operator']): o for o in result['overrides']}
        self.assertEqual(by_key[('delinquencies', 'ne')]['value'], 3)
        self.assertEqual(by_key[('utilization', 'lte')]['value'], 7500)
        self.assertEqual(by_key[('income', 'gt')]['value'], 50000)
        self.assertIs(by_key[('bankruptcy', 'eq')]['value'], True)
        self.assertEqual(by_key[('utilization', 'lt')]['value'], 1234)
        self.assertEqual(by_key[('delinquencies', 'eq')]['value'], 0)
        self.assertEqual(
            [(o['field'], o['operator']) for o in result['overrides']],
            [('bankruptcy', 'eq'), ('delinquencies', 'eq'),
             ('delinquencies', 'ne'), ('income', 'gt'), ('income', 'gte'),
             ('utilization', 'lt'), ('utilization', 'lte')],
        )

    def test_value_validation(self):
        bad_overrides = [
            {'field': 'utilization', 'lt': '0.12345', 'decision': 'decline', 'reason': 'x'},
            {'field': 'utilization', 'lt': '1.1', 'decision': 'decline', 'reason': 'x'},
            {'field': 'utilization', 'lt': '-0.1', 'decision': 'decline', 'reason': 'x'},
            {'field': 'utilization', 'lt': True, 'decision': 'decline', 'reason': 'x'},
            {'field': 'income', 'gt': '-1', 'decision': 'decline', 'reason': 'x'},
            {'field': 'income', 'gt': 1000000001, 'decision': 'decline', 'reason': 'x'},
            {'field': 'delinquencies', 'gt': 21, 'decision': 'decline', 'reason': 'x'},
            {'field': 'bankruptcy', 'eq': 'maybe', 'decision': 'decline', 'reason': 'x'},
        ]
        for override in bad_overrides:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    migrate_credit_config(base(overrides=[override]))

    def test_band_continuity_and_bounds(self):
        unsorted = base(bands=[
            {'min': '720', 'max': '850', 'decision': 'approve'},
            {'min': '0', 'max': '579', 'decision': 'decline'},
            {'min': '580', 'max': '719', 'decision': 'review'},
        ])
        result = migrate_credit_config(unsorted)
        self.assertEqual([b['min'] for b in result['bands']], [0, 580, 720])
        bad_bands = [
            [{'min': 0, 'max': 579, 'decision': 'decline'},
             {'min': 581, 'max': 850, 'decision': 'approve'}],
            [{'min': 0, 'max': 600, 'decision': 'decline'},
             {'min': 600, 'max': 850, 'decision': 'approve'}],
            [{'min': 1, 'max': 850, 'decision': 'approve'}],
            [{'min': 0, 'max': 800, 'decision': 'decline'}],
            [{'min': 0, 'max': 400, 'decision': 'decline'},
             {'min': 401, 'max': 850, 'decision': 'approve'},
             {'min': 500, 'max': 600, 'decision': 'review'}],
        ]
        for bands in bad_bands:
            with self.subTest(bands=bands):
                with self.assertRaises(ValueError):
                    migrate_credit_config(base(bands=bands))
        for score in (851, -1, True):
            with self.subTest(score=score):
                with self.assertRaises(ValueError):
                    migrate_credit_config(base(base_score=score))

    def test_structure_duplicates_and_unknowns(self):
        duplicate = [
            {'field': 'income', 'lt': '10', 'decision': 'review', 'reason': 'a'},
            {'field': 'income', 'lt': '20', 'decision': 'decline', 'reason': 'b'},
        ]
        with self.assertRaises(ValueError):
            migrate_credit_config(base(overrides=duplicate))
        bad_overrides = [
            {'field': 'income', 'lt': '10', 'decision': 'review'},
            {'field': 'income', 'lt': '10', 'decision': 'review', 'reason': '  '},
            {'field': 'income', 'lt': '10', 'decision': 'maybe', 'reason': 'x'},
            {'field': 'income', 'lt': '10', 'lte': '20', 'decision': 'review', 'reason': 'x'},
            {'field': 'income', 'eq': '10', 'decision': 'review', 'reason': 'x'},
            {'field': 'unknown', 'lt': '10', 'decision': 'review', 'reason': 'x'},
            {'field': 'income', 'lt': '10', 'decision': 'review', 'reason': 'x', 'extra': 1},
        ]
        for override in bad_overrides:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    migrate_credit_config(base(overrides=[override]))
        with self.assertRaises(ValueError):
            migrate_credit_config(base(extra=1))
        with self.assertRaises(ValueError):
            migrate_credit_config(base(version=2))
        with self.assertRaises(ValueError):
            migrate_credit_config(base(version=True))
        with self.assertRaises(ValueError):
            migrate_credit_config(base(model='ab'))
        no_overrides = base()
        del no_overrides['overrides']
        self.assertEqual(migrate_credit_config(no_overrides)['overrides'], [])
""",
    )


if __name__ == '__main__':
    bank_b()
    bank_c()
    bank_d()
    bank_e()
    print('generated all tasks')
