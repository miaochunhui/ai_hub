#!/usr/bin/env python3
"""Generate 4 banks (B, C, D, E) x 8 data-processing tasks for AIHub 30m."""
import sys
import textwrap

sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

CATEGORY = 'data-processing'
TASK_IDS = TASKS[CATEGORY]


def clean(s):
    return textwrap.dedent(s).strip() + '\n'


def make_stub(funcs, summary):
    lines = ['"""' + summary + '"""', '']
    for sig in funcs:
        name = sig.split('(', 1)[0]
        lines.append('def ' + sig + ':')
        lines.append('    raise NotImplementedError("implement ' + name + '")')
        lines.append('')
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def add_task(bank, idx, module, title, context, contract, reference_code,
             funcs, summary, visible_tests, hidden_tests):
    task_id = TASK_IDS[idx]
    assert THEMES[bank][idx]
    contract = clean(contract)
    prompt = (
        'Implement the missing feature in ' + module + '.py in the current Python repository '
        '(standard library only).\n\n'
        'Context: ' + context + '\n\n'
        'Contract:\n' + contract
    )
    readme = (
        '# ' + title + '\n\n' + context + '\n\n'
        '## Contract\n\n' + contract
    )
    fixture_code = make_stub(funcs, summary)
    visible_name = 'test_' + module + '.py'
    hidden_name = 'test_' + module + '_hidden.py'
    repo_files = {
        'README.md': readme,
        module + '.py': fixture_code,
        'tests/' + visible_name: clean(visible_tests),
    }
    reference_changes = {
        module + '.py': clean(reference_code),
    }
    hidden = {
        hidden_name: hidden_preamble() + '\n' + clean(hidden_tests),
    }
    return emit(bank, CATEGORY, task_id, title, prompt, repo_files,
                reference_changes, hidden)


# ============================================================================
# BANK B tasks (inventory, clinic, library, transit, energy, factory, school, banking)
# ============================================================================


def build_bank_b():
    entries = []

    # ------------------------------------------------------------------
    # B-02 inventory: FEFO lot allocation
    # ------------------------------------------------------------------
    ref = r'''
import datetime


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def _date_or_none(value, field):
    if value is None:
        return None
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        d = datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return d


def allocate_lots(lots, requests):
    lot_list = []
    seen_lots = set()
    for rec in lots:
        if not isinstance(rec, dict) and not hasattr(rec, 'get'):
            raise ValueError('lots must be mappings')
        try:
            lot_id = _text(rec['lot_id'], 'lot_id')
            sku = _text(rec['sku'], 'sku')
            quantity = _int(rec['quantity'], 'quantity')
        except (KeyError, TypeError):
            raise ValueError('malformed lot')
        if quantity < 0:
            raise ValueError('negative quantity')
        expires = _date_or_none(rec.get('expires'), 'expires')
        if lot_id in seen_lots:
            raise ValueError('duplicate lot_id')
        seen_lots.add(lot_id)
        lot_list.append({'lot_id': lot_id, 'sku': sku,
                         'quantity': quantity, 'expires': expires})

    req_list = []
    seen_reqs = set()
    for rec in requests:
        if not isinstance(rec, dict) and not hasattr(rec, 'get'):
            raise ValueError('requests must be mappings')
        try:
            request_id = _text(rec['request_id'], 'request_id')
            sku = _text(rec['sku'], 'sku')
            quantity = _int(rec['quantity'], 'quantity')
        except (KeyError, TypeError):
            raise ValueError('malformed request')
        if quantity <= 0:
            raise ValueError('non-positive request quantity')
        if request_id in seen_reqs:
            raise ValueError('duplicate request_id')
        seen_reqs.add(request_id)
        req_list.append({'request_id': request_id, 'sku': sku,
                         'quantity': quantity})

    by_sku = {}
    for lot in lot_list:
        by_sku.setdefault(lot['sku'], []).append(lot)
    for sku in by_sku:
        by_sku[sku].sort(key=lambda x: (
            x['expires'] is None,
            x['expires'] or datetime.date.max,
            x['lot_id'],
        ))

    result = []
    for req in req_list:
        remaining = req['quantity']
        for lot in by_sku.get(req['sku'], []):
            if remaining <= 0:
                break
            if lot['quantity'] <= 0:
                continue
            take = min(remaining, lot['quantity'])
            result.append({
                'request_id': req['request_id'],
                'lot_id': lot['lot_id'],
                'quantity': take,
            })
            lot['quantity'] -= take
            remaining -= take
    return result
'''
    contract = r'''
- `allocate_lots(lots, requests)` accepts two iterables of mappings. Strings used as identifiers (`lot_id`, `sku`, `request_id`) are stripped; they must be non-empty after stripping. Extra keys are ignored and input objects are not mutated.
- Each lot mapping requires `lot_id` (unique across lots), `sku`, and `quantity` (int, bool excluded, >= 0). Optional `expires` is `None` or a valid `YYYY-MM-DD` date string; a missing key counts as `None`. A duplicate `lot_id` or any malformed lot raises `ValueError`.
- Each request mapping requires `request_id` (unique across requests), `sku`, and `quantity` (int, bool excluded, > 0). Any malformed request raises `ValueError`. All lots and all requests are validated before allocation.
- For each request in input order, consume that SKU's remaining lots in FEFO order: earliest `expires` first, lots with `expires is None` after all dated lots, ties broken by `lot_id` lexicographically. A lot may serve multiple requests until exhausted.
- Return a list of dicts in request order: `{"request_id": str, "lot_id": str, "quantity": int}`. Emit only positive allocations; do not emit entries for unfulfilled remainders. Empty input returns `[]`.
- Malformed values include non-mapping records, missing required keys, booleans for integer fields, wrong types, invalid dates and duplicate identifiers.
'''
    visible = r'''
import unittest
from lots import allocate_lots


class AllocateLotsTests(unittest.TestCase):
    def test_fefo_basic(self):
        lots = [
            {'lot_id': 'L2', 'sku': 'A', 'quantity': 5, 'expires': '2026-05-01'},
            {'lot_id': 'L1', 'sku': 'A', 'quantity': 3, 'expires': '2026-01-01'},
        ]
        reqs = [{'request_id': 'R1', 'sku': 'A', 'quantity': 6}]
        self.assertEqual(allocate_lots(lots, reqs), [
            {'request_id': 'R1', 'lot_id': 'L1', 'quantity': 3},
            {'request_id': 'R1', 'lot_id': 'L2', 'quantity': 3},
        ])

    def test_none_expiry_is_last_and_tie_uses_lot_id(self):
        lots = [
            {'lot_id': 'B', 'sku': 'S', 'quantity': 5, 'expires': None},
            {'lot_id': 'Z', 'sku': 'S', 'quantity': 5, 'expires': '2026-02-02'},
            {'lot_id': 'A', 'sku': 'S', 'quantity': 5, 'expires': '2026-02-02'},
        ]
        reqs = [{'request_id': 'R', 'sku': 'S', 'quantity': 8}]
        self.assertEqual(allocate_lots(lots, reqs), [
            {'request_id': 'R', 'lot_id': 'A', 'quantity': 5},
            {'request_id': 'R', 'lot_id': 'Z', 'quantity': 3},
        ])

    def test_requests_share_lots_and_unfulfilled_omitted(self):
        lots = [{'lot_id': 'L', 'sku': 'K', 'quantity': 4}]
        reqs = [
            {'request_id': 'R1', 'sku': 'K', 'quantity': 3},
            {'request_id': 'R2', 'sku': 'K', 'quantity': 3},
            {'request_id': 'R3', 'sku': 'X', 'quantity': 1},
        ]
        self.assertEqual(allocate_lots(lots, reqs), [
            {'request_id': 'R1', 'lot_id': 'L', 'quantity': 3},
            {'request_id': 'R2', 'lot_id': 'L', 'quantity': 1},
        ])

    def test_validation(self):
        with self.assertRaises(ValueError):
            allocate_lots([{'lot_id': 'L', 'sku': 'A', 'quantity': True}], [])
        with self.assertRaises(ValueError):
            allocate_lots([{'lot_id': 'L', 'sku': 'A', 'quantity': 1}],
                          [{'request_id': 'R', 'sku': 'A', 'quantity': 1.5}])
        with self.assertRaises(ValueError):
            allocate_lots([
                {'lot_id': 'L', 'sku': 'A', 'quantity': 1, 'expires': '2026-02-30'}
            ], [])
        with self.assertRaises(ValueError):
            allocate_lots([], [
                {'request_id': 'R', 'sku': 'A', 'quantity': 1},
                {'request_id': 'R', 'sku': 'B', 'quantity': 1},
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from lots import allocate_lots


class HiddenAllocateLotsTests(unittest.TestCase):
    def test_validates_all_requests_even_when_unused(self):
        lots = [{'lot_id': 'L', 'sku': 'A', 'quantity': 10}]
        reqs = [
            {'request_id': 'R1', 'sku': 'A', 'quantity': 1},
            {'request_id': 'R2', 'sku': 'A', 'quantity': 0},
        ]
        with self.assertRaises(ValueError):
            allocate_lots(lots, reqs)

    def test_zero_quantity_lot_skipped_and_whitespace_stripped(self):
        lots = [
            {'lot_id': ' L0 ', 'sku': ' A ', 'quantity': 0, 'expires': '2020-01-01'},
            {'lot_id': ' L1 ', 'sku': ' A ', 'quantity': 2, 'expires': '2027-12-31'},
        ]
        reqs = [{'request_id': ' R ', 'sku': 'A', 'quantity': 2}]
        self.assertEqual(allocate_lots(lots, reqs), [
            {'request_id': 'R', 'lot_id': 'L1', 'quantity': 2},
        ])

    def test_duplicate_lot_id_and_request_id(self):
        base_lot = {'lot_id': 'L', 'sku': 'A', 'quantity': 1}
        with self.assertRaises(ValueError):
            allocate_lots([base_lot, dict(base_lot)], [])
        with self.assertRaises(ValueError):
            allocate_lots([], [
                {'request_id': 'R', 'sku': 'A', 'quantity': 1},
                {'request_id': 'R', 'sku': 'A', 'quantity': 1},
            ])

    def test_sku_isolation_and_expiry_parsing(self):
        lots = [
            {'lot_id': 'L1', 'sku': 'A', 'quantity': 5},
            {'lot_id': 'L2', 'sku': 'B', 'quantity': 5, 'expires': '2024-02-29'},
            {'lot_id': 'L3', 'sku': 'B', 'quantity': 5, 'expires': '2024-03-01'},
        ]
        reqs = [
            {'request_id': 'R1', 'sku': 'B', 'quantity': 6},
            {'request_id': 'R2', 'sku': 'A', 'quantity': 2},
        ]
        self.assertEqual(allocate_lots(lots, reqs), [
            {'request_id': 'R1', 'lot_id': 'L2', 'quantity': 5},
            {'request_id': 'R1', 'lot_id': 'L3', 'quantity': 1},
            {'request_id': 'R2', 'lot_id': 'L1', 'quantity': 2},
        ])
        with self.assertRaises(ValueError):
            allocate_lots([{'lot_id': 'L', 'sku': 'A', 'quantity': 1,
                            'expires': '2024-02-30'}], [])

    def test_bool_quantity_and_duplicate_expiry_key_validation(self):
        with self.assertRaises(ValueError):
            allocate_lots([], [{'request_id': 'R', 'sku': 'A', 'quantity': False}])
        with self.assertRaises(ValueError):
            allocate_lots([{'lot_id': '', 'sku': 'A', 'quantity': 1}], [])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 0, 'lots', 'Inventory FEFO lot allocation',
        'An inventory service allocates stock requests across warehouse lots using first-expired-first-out rules.',
        contract, ref, ['allocate_lots(lots, requests)'],
        'FEFO lot allocation for warehouse inventory requests.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-03 clinic: triage priority
    # ------------------------------------------------------------------
    ref = r'''
import math


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('invalid ' + field)
    return value


def triage_priority(patients):
    records = []
    seen = set()
    for rec in patients:
        if not hasattr(rec, 'get'):
            raise ValueError('patients must be mappings')
        try:
            pid = _text(rec['patient_id'], 'patient_id')
            age = _int(rec['age'], 'age', 0, 120)
            temp = _number(rec['temperature'], 'temperature')
            systolic = _int(rec['systolic'], 'systolic', 60, 250)
            diastolic = _int(rec['diastolic'], 'diastolic', 30, 150)
            pain = _int(rec['pain'], 'pain', 0, 10)
        except (KeyError, TypeError):
            raise ValueError('malformed patient')
        if temp < 30.0 or temp > 45.0:
            raise ValueError('temperature out of range')
        if systolic <= diastolic:
            raise ValueError('systolic must exceed diastolic')
        arrived = _int(rec.get('arrived', 0), 'arrived', 0, None)
        if pid in seen:
            raise ValueError('duplicate patient_id')
        seen.add(pid)
        score = 2 * pain
        if temp >= 39.0:
            score += 10
        elif temp >= 38.0:
            score += 5
        if systolic >= 160 or diastolic >= 100:
            score += 5
        if age >= 65:
            score += 3
        if score >= 15:
            category = 'urgent'
        elif score >= 8:
            category = 'soon'
        else:
            category = 'routine'
        records.append({
            'patient_id': pid,
            'score': score,
            'category': category,
            'arrived': arrived,
        })
    rank = {'urgent': 0, 'soon': 1, 'routine': 2}
    records.sort(key=lambda r: (rank[r['category']], -r['score'],
                                r['arrived'], r['patient_id']))
    return [{'patient_id': r['patient_id'], 'score': r['score'],
             'category': r['category']} for r in records]
'''
    contract = r'''
- `triage_priority(patients)` accepts an iterable of mappings. Identifier strings are stripped and must be non-empty after stripping. Extra keys are ignored and inputs are not mutated.
- Required fields per mapping: `patient_id` (unique non-empty str), `age` (int, bool excluded, 0..120), `temperature` (finite int/float, bool excluded, 30.0..45.0 inclusive), `systolic` (int, bool excluded, 60..250), `diastolic` (int, bool excluded, 30..150), `pain` (int, bool excluded, 0..10). Optional `arrived` is an int (bool excluded) >= 0, default 0. `systolic` must be strictly greater than `diastolic`. Any malformed record, duplicate `patient_id` or other invalid value raises `ValueError`.
- Compute integer `score = 2 * pain + T + B + A`, where `T` is 10 if temperature >= 39.0, else 5 if temperature >= 38.0, else 0; `B` is 5 if systolic >= 160 or diastolic >= 100, else 0; `A` is 3 if age >= 65, else 0.
- Map score to category: `"urgent"` if score >= 15, `"soon"` if score >= 8, otherwise `"routine"`.
- Return a list of dicts sorted by category (urgent, then soon, then routine), then descending score, then ascending `arrived`, then ascending `patient_id`: `{"patient_id": str, "score": int, "category": str}`. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from triage import triage_priority


class TriageTests(unittest.TestCase):
    def test_basic_scores_and_order(self):
        patients = [
            {'patient_id': 'p3', 'age': 30, 'temperature': 37.0,
             'systolic': 120, 'diastolic': 80, 'pain': 1},
            {'patient_id': 'p1', 'age': 70, 'temperature': 39.2,
             'systolic': 165, 'diastolic': 95, 'pain': 8},
            {'patient_id': 'p2', 'age': 40, 'temperature': 38.2,
             'systolic': 130, 'diastolic': 85, 'pain': 4},
        ]
        out = triage_priority(patients)
        self.assertEqual([r['patient_id'] for r in out], ['p1', 'p2', 'p3'])
        self.assertEqual(out[0], {'patient_id': 'p1', 'score': 34, 'category': 'urgent'})
        self.assertEqual(out[1], {'patient_id': 'p2', 'score': 13, 'category': 'soon'})
        self.assertEqual(out[2], {'patient_id': 'p3', 'score': 2, 'category': 'routine'})

    def test_ties_use_arrived_then_patient_id(self):
        base = {'age': 50, 'temperature': 37.0, 'systolic': 120, 'diastolic': 80, 'pain': 5}
        patients = [
            dict(base, patient_id='b', arrived=10),
            dict(base, patient_id='a', arrived=10),
            dict(base, patient_id='c', arrived=5),
        ]
        self.assertEqual([r['patient_id'] for r in triage_priority(patients)],
                         ['c', 'a', 'b'])

    def test_validation(self):
        bad = dict(patient_id='p', age=30, temperature=37.0,
                   systolic=100, diastolic=100, pain=2)
        with self.assertRaises(ValueError):
            triage_priority([bad])
        bad_temp = dict(patient_id='p', age=30, temperature=True,
                        systolic=120, diastolic=80, pain=2)
        with self.assertRaises(ValueError):
            triage_priority([bad_temp])
        with self.assertRaises(ValueError):
            triage_priority([
                dict(bad, patient_id='p', systolic=120),
                dict(bad, patient_id='p', systolic=120),
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from triage import triage_priority


class HiddenTriageTests(unittest.TestCase):
    def test_category_score_boundaries(self):
        # score exactly 8 => soon; score exactly 15 => urgent
        p_soon = {'patient_id': 's', 'age': 30, 'temperature': 38.0,
                  'systolic': 120, 'diastolic': 80, 'pain': 1.5}
        # pain must be int; build 8 via temp=5 + pain 2*? 2*? Use age 65 +3 and temp 38 +5 = 8
        p_soon = {'patient_id': 's', 'age': 65, 'temperature': 38.0,
                  'systolic': 120, 'diastolic': 80, 'pain': 0}
        p_urgent = {'patient_id': 'u', 'age': 65, 'temperature': 39.0,
                    'systolic': 120, 'diastolic': 80, 'pain': 1}
        out = triage_priority([p_soon, p_urgent])
        by_id = {r['patient_id']: r for r in out}
        self.assertEqual(by_id['u'], {'patient_id': 'u', 'score': 15, 'category': 'urgent'})
        self.assertEqual(by_id['s'], {'patient_id': 's', 'score': 8, 'category': 'soon'})
        self.assertEqual([r['patient_id'] for r in out], ['u', 's'])

    def test_blood_pressure_and_age_thresholds(self):
        patients = [
            {'patient_id': 'a', 'age': 64, 'temperature': 37.9,
             'systolic': 159, 'diastolic': 99, 'pain': 0},
            {'patient_id': 'b', 'age': 65, 'temperature': 37.9,
             'systolic': 159, 'diastolic': 100, 'pain': 0},
        ]
        out = triage_priority(patients)
        by_id = {r['patient_id']: r for r in out}
        self.assertEqual(by_id['a'], {'patient_id': 'a', 'score': 0, 'category': 'routine'})
        self.assertEqual(by_id['b'], {'patient_id': 'b', 'score': 8, 'category': 'soon'})
        self.assertEqual([r['patient_id'] for r in out], ['b', 'a'])

    def test_boolean_and_out_of_range_fields(self):
        good = {'patient_id': 'p', 'age': 30, 'temperature': 37.0,
                'systolic': 120, 'diastolic': 80, 'pain': 2}
        with self.assertRaises(ValueError):
            triage_priority([dict(good, pain=True)])
        with self.assertRaises(ValueError):
            triage_priority([dict(good, arrived=-1)])
        with self.assertRaises(ValueError):
            triage_priority([dict(good, temperature=45.1)])
        with self.assertRaises(ValueError):
            triage_priority([dict(good, patient_id='   ')])

    def test_default_arrived_and_not_mutated(self):
        patients = [
            {'patient_id': 'x', 'age': 20, 'temperature': 36.5,
             'systolic': 110, 'diastolic': 70, 'pain': 3},
        ]
        snapshot = dict(patients[0])
        out = triage_priority(patients)
        self.assertEqual(out[0]['score'], 6)
        self.assertEqual(patients[0], snapshot)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 1, 'triage', 'Clinic triage priority scoring',
        'A clinic intake tool ranks arriving patients by a deterministic triage score.',
        contract, ref, ['triage_priority(patients)'],
        'Deterministic triage scoring and ordering for clinic patients.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-04 library: loan due dates and fines
    # ------------------------------------------------------------------
    ref = r'''
import datetime


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _date_text(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)


def loan_status(loans, as_of, holidays=()):
    as_of_date = _date_text(as_of, 'as_of')
    if isinstance(holidays, str):
        raise ValueError('holidays must be iterable of dates')
    closed = set()
    for h in holidays:
        closed.add(_date_text(h, 'holiday'))
    out = []
    for rec in loans:
        if not hasattr(rec, 'get'):
            raise ValueError('loans must be mappings')
        try:
            card = _text(rec['card'], 'card')
            title = _text(rec['title'], 'title')
            checked_out = _date_text(rec['checked_out'], 'checked_out')
            loan_days = _int(rec['loan_days'], 'loan_days', 1, 365)
        except (KeyError, TypeError):
            raise ValueError('malformed loan')
        renewals = _int(rec.get('renewals', 0), 'renewals', 0, 5)
        due = checked_out + datetime.timedelta(days=loan_days + 14 * renewals)
        while due.weekday() >= 5 or due in closed:
            due += datetime.timedelta(days=1)
        days_overdue = (as_of_date - due).days if as_of_date > due else 0
        fine_cents = min(days_overdue * 25, 1000)
        out.append({
            'card': card,
            'title': title,
            'due_date': due.isoformat(),
            'days_overdue': days_overdue,
            'fine_cents': fine_cents,
            '_checked_out': checked_out,
        })
    out.sort(key=lambda r: (r['card'], r['title'], r['_checked_out']))
    for r in out:
        del r['_checked_out']
    return out
'''
    contract = r'''
- `loan_status(loans, as_of, holidays=())` accepts an iterable of loan mappings, an `as_of` date string and an iterable of holiday date strings. Strings used as identifiers are stripped and must be non-empty. `as_of` and every holiday must be valid `YYYY-MM-DD` dates; a bare string for `holidays` or any invalid date raises `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each loan mapping requires `card` (non-empty str), `title` (non-empty str), `checked_out` (valid `YYYY-MM-DD`), `loan_days` (int, bool excluded, 1..365). Optional `renewals` is an int (bool excluded) 0..5, default 0. Malformed loans raise `ValueError`.
- Due date: start with `checked_out + loan_days + 14 * renewals` calendar days, then advance one day at a time while the date is Saturday, Sunday, or listed in `holidays`. The library is always closed on weekends.
- `days_overdue` is `(as_of - due).days` when `as_of` is strictly after the final due date, otherwise 0 (calendar days; the due date itself is not overdue).
- `fine_cents` = `min(days_overdue * 25, 1000)` (25 cents per overdue calendar day, capped at 1000 cents).
- Return a list of dicts sorted by `card`, then `title`, then `checked_out`: `{"card": str, "title": str, "due_date": str, "days_overdue": int, "fine_cents": int}`. Empty loans returns `[]` after validating `as_of` and `holidays`.
'''
    visible = r'''
import unittest
from loans import loan_status


class LoanStatusTests(unittest.TestCase):
    def test_weekend_shift_and_fine(self):
        loans = [{'card': 'c1', 'title': 'T', 'checked_out': '2026-01-05', 'loan_days': 5}]
        # 2026-01-10 is Saturday, due moves to Monday 2026-01-12
        out = loan_status(loans, '2026-01-14')
        self.assertEqual(out, [{
            'card': 'c1', 'title': 'T', 'due_date': '2026-01-12',
            'days_overdue': 2, 'fine_cents': 50,
        }])

    def test_holiday_chain_and_renewals(self):
        loans = [{'card': 'c', 'title': 'T', 'checked_out': '2026-03-02',
                  'loan_days': 1, 'renewals': 1}]
        # base due 2026-03-17, holiday 03-17 and 03-18 -> 03-19
        out = loan_status(loans, '2026-03-19', ['2026-03-17', '2026-03-18'])
        self.assertEqual(out[0]['due_date'], '2026-03-19')
        self.assertEqual(out[0]['days_overdue'], 0)

    def test_fine_cap(self):
        loans = [{'card': 'c', 'title': 'T', 'checked_out': '2026-01-01', 'loan_days': 1}]
        out = loan_status(loans, '2026-06-01')
        self.assertEqual(out[0]['fine_cents'], 1000)

    def test_validation(self):
        with self.assertRaises(ValueError):
            loan_status([], '2026-02-30')
        with self.assertRaises(ValueError):
            loan_status([{'card': 'c', 'title': 'T', 'checked_out': '2026-01-01',
                          'loan_days': 366}], '2026-02-01')
        with self.assertRaises(ValueError):
            loan_status([], '2026-02-01', '2026-02-02')


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from loans import loan_status


class HiddenLoanStatusTests(unittest.TestCase):
    def test_as_of_on_due_date_is_not_overdue_and_leap_day(self):
        loans = [{'card': ' c ', 'title': ' Book ', 'checked_out': '2024-02-28',
                  'loan_days': 1}]
        # 2024-02-29 Thursday holiday, 2024-03-01 Friday holiday -> weekend -> 2024-03-04 Monday
        out = loan_status(loans, '2024-03-01', ['2024-02-29', '2024-03-01'])
        self.assertEqual(out[0]['due_date'], '2024-03-04')
        out2 = loan_status(loans, '2024-03-04', ['2024-02-29', '2024-03-01'])
        self.assertEqual(out2[0]['days_overdue'], 0)
        self.assertEqual(out2[0]['fine_cents'], 0)
        self.assertEqual(out2[0]['card'], 'c')

    def test_sorting_by_card_title_checked_out(self):
        loans = [
            {'card': 'b', 'title': 'X', 'checked_out': '2026-01-02', 'loan_days': 1},
            {'card': 'a', 'title': 'Z', 'checked_out': '2026-01-02', 'loan_days': 1},
            {'card': 'a', 'title': 'A', 'checked_out': '2026-01-05', 'loan_days': 1},
            {'card': 'a', 'title': 'A', 'checked_out': '2026-01-01', 'loan_days': 1},
        ]
        out = loan_status(loans, '2026-01-02')
        self.assertEqual([(r['card'], r['title']) for r in out],
                         [('a', 'A'), ('a', 'A'), ('a', 'Z'), ('b', 'X')])

    def test_bool_and_bad_holiday(self):
        with self.assertRaises(ValueError):
            loan_status([{'card': 'c', 'title': 'T', 'checked_out': '2026-01-01',
                          'loan_days': True}], '2026-01-02')
        with self.assertRaises(ValueError):
            loan_status([], '2026-01-02', ['not-a-date'])

    def test_overdue_weekend_days_count_as_calendar_days(self):
        # due Monday 2026-01-12, as_of next Monday 2026-01-19 => 7 days
        loans = [{'card': 'c', 'title': 'T', 'checked_out': '2026-01-05',
                  'loan_days': 7}]
        out = loan_status(loans, '2026-01-19')
        self.assertEqual(out[0]['due_date'], '2026-01-12')
        self.assertEqual(out[0]['days_overdue'], 7)
        self.assertEqual(out[0]['fine_cents'], 175)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 2, 'loans', 'Library loan due dates and fines',
        'A library circulation desk computes due dates around closed days and overdue fines.',
        contract, ref, ['loan_status(loans, as_of, holidays=())'],
        'Library loan due-date rolling and fine calculation.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-05 transit: transfer options
    # ------------------------------------------------------------------
    ref = r'''
def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _time(value, field):
    s = _text(value, field)
    if len(s) != 5 or s[2] != ':':
        raise ValueError('invalid ' + field)
    hh, mm = s[:2], s[3:]
    if not hh.isdigit() or not mm.isdigit():
        raise ValueError('invalid ' + field)
    h, m = int(hh), int(mm)
    if h > 23 or m > 59:
        raise ValueError('invalid ' + field)
    return h * 60 + m


def _fmt(minutes):
    return f'{minutes // 60:02d}:{minutes % 60:02d}'


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def transfer_options(arrivals, departures, min_transfer=5, max_wait=120):
    min_transfer = _int(min_transfer, 'min_transfer', 0, None)
    max_wait = _int(max_wait, 'max_wait', 1, None)
    if max_wait < min_transfer:
        raise ValueError('max_wait must be >= min_transfer')
    arr_list = []
    seen_a = set()
    for rec in arrivals:
        if not hasattr(rec, 'get'):
            raise ValueError('arrivals must be mappings')
        try:
            trip = _text(rec['trip_id'], 'trip_id')
            station = _text(rec['station'], 'station')
            minute = _time(rec['time'], 'time')
        except (KeyError, TypeError):
            raise ValueError('malformed arrival')
        if trip in seen_a:
            raise ValueError('duplicate arrival trip_id')
        seen_a.add(trip)
        arr_list.append({'trip_id': trip, 'station': station, 'minute': minute})
    dep_list = []
    seen_d = set()
    for rec in departures:
        if not hasattr(rec, 'get'):
            raise ValueError('departures must be mappings')
        try:
            trip = _text(rec['trip_id'], 'trip_id')
            station = _text(rec['station'], 'station')
            minute = _time(rec['time'], 'time')
        except (KeyError, TypeError):
            raise ValueError('malformed departure')
        if trip in seen_d:
            raise ValueError('duplicate departure trip_id')
        seen_d.add(trip)
        dep_list.append({'trip_id': trip, 'station': station, 'minute': minute})
    arr_list.sort(key=lambda r: (r['minute'], r['trip_id']))
    dep_list.sort(key=lambda r: (r['minute'], r['trip_id']))
    result = []
    for arr in arr_list:
        options = []
        for dep in dep_list:
            if dep['station'] != arr['station']:
                continue
            if dep['trip_id'] == arr['trip_id']:
                continue
            wait = dep['minute'] - arr['minute']
            if min_transfer <= wait <= max_wait:
                options.append(dep)
        result.append({
            'trip_id': arr['trip_id'],
            'station': arr['station'],
            'arrival': _fmt(arr['minute']),
            'departure_count': len(options),
            'earliest_departure': _fmt(options[0]['minute']) if options else None,
            'options': [d['trip_id'] for d in options],
        })
    return result
'''
    contract = r'''
- `transfer_options(arrivals, departures, min_transfer=5, max_wait=120)` accepts two iterables of mappings plus integer parameters. `min_transfer` must be an int (bool excluded) >= 0; `max_wait` must be an int (bool excluded) > 0 and >= `min_transfer`; otherwise `ValueError`. Strings are stripped and must be non-empty after stripping.
- Each arrival mapping requires `trip_id` (unique within arrivals), `station`, and `time` (`"HH:MM"`, 00:00 through 23:59). Each departure mapping requires `trip_id` (unique within departures), `station`, and `time` in the same format. Malformed times (including 24:00), missing fields, duplicate trip ids within either input, or non-mapping records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- A departure is a valid option for an arrival when it is at the same `station`, has a different `trip_id`, and `wait = departure_minutes - arrival_minutes` satisfies `min_transfer <= wait <= max_wait`. Times are same-day minutes; no midnight wrap.
- Return one dict per arrival sorted by arrival time ascending, then arrival `trip_id` ascending: `{"trip_id": str, "station": str, "arrival": "HH:MM", "departure_count": int, "earliest_departure": str or None, "options": [departure trip ids sorted by departure time then trip_id]}`. For no valid departures, `departure_count` is 0, `earliest_departure` is `None`, `options` is `[]`. Empty arrivals returns `[]` after validating parameters and departures.
'''
    visible = r'''
import unittest
from transfers import transfer_options


class TransferTests(unittest.TestCase):
    def test_basic_options_and_filters(self):
        arrivals = [
            {'trip_id': 'A1', 'station': 'S', 'time': '10:00'},
            {'trip_id': 'A2', 'station': 'S', 'time': '09:00'},
        ]
        departures = [
            {'trip_id': 'A1', 'station': 'S', 'time': '10:10'},
            {'trip_id': 'D1', 'station': 'S', 'time': '10:04'},
            {'trip_id': 'D2', 'station': 'S', 'time': '10:05'},
            {'trip_id': 'D3', 'station': 'S', 'time': '12:01'},
            {'trip_id': 'D4', 'station': 'T', 'time': '10:06'},
        ]
        out = transfer_options(arrivals, departures)
        self.assertEqual(out[0]['trip_id'], 'A2')
        self.assertEqual(out[0]['options'], ['D1', 'D2', 'A1'])
        self.assertEqual(out[0]['earliest_departure'], '10:04')
        self.assertEqual(out[0]['departure_count'], 3)
        self.assertEqual(out[1]['trip_id'], 'A1')
        self.assertEqual(out[1]['options'], ['D2'])
        self.assertEqual(out[1]['earliest_departure'], '10:05')

    def test_same_trip_excluded_and_tie_sort(self):
        arrivals = [{'trip_id': 'X', 'station': 'P', 'time': '08:00'}]
        departures = [
            {'trip_id': 'B', 'station': 'P', 'time': '08:10'},
            {'trip_id': 'A', 'station': 'P', 'time': '08:10'},
        ]
        out = transfer_options(arrivals, departures, min_transfer=0, max_wait=10)
        self.assertEqual(out[0]['options'], ['A', 'B'])
        self.assertEqual(out[0]['earliest_departure'], '08:10')

    def test_no_options_and_validation(self):
        out = transfer_options(
            [{'trip_id': 'A', 'station': 'S', 'time': '10:00'}], [])
        self.assertEqual(out[0], {
            'trip_id': 'A', 'station': 'S', 'arrival': '10:00',
            'departure_count': 0, 'earliest_departure': None, 'options': [],
        })
        with self.assertRaises(ValueError):
            transfer_options([], [], min_transfer=10, max_wait=5)
        with self.assertRaises(ValueError):
            transfer_options([{'trip_id': 'A', 'station': 'S', 'time': '24:00'}], [])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from transfers import transfer_options


class HiddenTransferTests(unittest.TestCase):
    def test_boundary_wait_equality(self):
        arrivals = [{'trip_id': 'A', 'station': 'S', 'time': '07:30'}]
        departures = [
            {'trip_id': 'early', 'station': 'S', 'time': '07:34'},
            {'trip_id': 'minok', 'station': 'S', 'time': '07:35'},
            {'trip_id': 'maxok', 'station': 'S', 'time': '09:30'},
            {'trip_id': 'late', 'station': 'S', 'time': '09:31'},
        ]
        out = transfer_options(arrivals, departures, 5, 120)
        self.assertEqual(out[0]['options'], ['minok', 'maxok'])

    def test_sorting_arrivals_by_time_then_id(self):
        arrivals = [
            {'trip_id': 'B', 'station': 'S', 'time': '08:00'},
            {'trip_id': 'A', 'station': 'S', 'time': '08:00'},
            {'trip_id': 'C', 'station': 'S', 'time': '07:00'},
        ]
        out = transfer_options(arrivals, [])
        self.assertEqual([r['trip_id'] for r in out], ['C', 'A', 'B'])

    def test_station_isolation_and_bool_params(self):
        arrivals = [{'trip_id': 'A', 'station': 'X', 'time': '08:00'}]
        departures = [{'trip_id': 'D', 'station': 'x', 'time': '08:05'}]
        out = transfer_options(arrivals, departures)
        self.assertEqual(out[0]['options'], [])
        with self.assertRaises(ValueError):
            transfer_options([], [], min_transfer=True)
        with self.assertRaises(ValueError):
            transfer_options([], [], max_wait=0)

    def test_malformed_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            transfer_options([{'trip_id': 'A', 'station': '', 'time': '08:00'}], [])
        with self.assertRaises(ValueError):
            transfer_options([], [
                {'trip_id': 'D', 'station': 'S', 'time': '08:00'},
                {'trip_id': ' D ', 'station': 'S', 'time': '08:05'},
            ])
        with self.assertRaises(ValueError):
            transfer_options([{'trip_id': 'A', 'station': 'S', 'time': '8:00'}], [])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 3, 'transfers', 'Transit transfer connection options',
        'A transit information desk computes feasible same-station transfer options between arriving and departing trips.',
        contract, ref, ['transfer_options(arrivals, departures, min_transfer=5, max_wait=120)'],
        'Feasible transit transfer options between arrivals and departures.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-06 energy: meter interval load summary
    # ------------------------------------------------------------------
    ref = r'''
import math


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    if v < 0:
        raise ValueError('invalid ' + field)
    return v


def _time(value, field):
    s = _text(value, field)
    if len(s) != 5 or s[2] != ':':
        raise ValueError('invalid ' + field)
    if not s[:2].isdigit() or not s[3:].isdigit():
        raise ValueError('invalid ' + field)
    h, m = int(s[:2]), int(s[3:])
    if h > 23 or m > 59:
        raise ValueError('invalid ' + field)
    return h * 60 + m


def _fmt(minutes):
    return f'{minutes // 60:02d}:{minutes % 60:02d}'


def load_summary(readings, interval_minutes=15):
    interval_minutes = _int(interval_minutes, 'interval_minutes', 1, 1440)
    by_meter = {}
    for rec in readings:
        if not hasattr(rec, 'get'):
            raise ValueError('readings must be mappings')
        try:
            meter = _text(rec['meter_id'], 'meter_id')
            start = _time(rec['start'], 'start')
            kwh = _num(rec['kwh'], 'kwh')
        except (KeyError, TypeError):
            raise ValueError('malformed reading')
        if start + interval_minutes > 1440:
            raise ValueError('interval crosses midnight')
        by_meter.setdefault(meter, []).append((start, kwh))
    out = []
    for meter in sorted(by_meter):
        events = sorted(by_meter[meter], key=lambda x: x[0])
        for i in range(1, len(events)):
            if events[i][0] < events[i - 1][0] + interval_minutes:
                raise ValueError('overlapping intervals')
        total = sum(k for _, k in events)
        max_kwh = max(k for _, k in events)
        peak_start = next(s for s, k in events if k == max_kwh)
        span = events[-1][0] + interval_minutes - events[0][0]
        coverage = (len(events) * interval_minutes) / span
        out.append({
            'meter_id': meter,
            'intervals': len(events),
            'total_kwh': round(total, 3),
            'peak_start': _fmt(peak_start),
            'peak_kwh': round(max_kwh, 3),
            'span_minutes': span,
            'coverage_ratio': round(coverage, 3),
        })
    return out
'''
    contract = r'''
- `load_summary(readings, interval_minutes=15)` accepts an iterable of meter readings. `interval_minutes` must be an int (bool excluded) from 1 to 1440 inclusive; otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each reading mapping requires `meter_id`, `start` (`"HH:MM"` in 00:00..23:59) and `kwh` (finite int/float, bool excluded, >= 0). The reading covers `[start, start + interval_minutes)`; `start + interval_minutes` must be <= 1440 (no midnight crossing), else `ValueError`. Extra keys are ignored and inputs are not mutated.
- For each meter, readings are sorted by start minute. Their intervals must not overlap: each next start must be >= previous start + `interval_minutes`; duplicate starts or overlaps raise `ValueError`. Gaps are allowed.
- Return one dict per meter sorted by `meter_id`: `{"meter_id": str, "intervals": int, "total_kwh": float, "peak_start": "HH:MM", "peak_kwh": float, "span_minutes": int, "coverage_ratio": float}`.
  - `total_kwh` is the sum rounded to 3 decimals; `peak_kwh` is the maximum reading rounded to 3 decimals; `peak_start` is the earliest start attaining the maximum.
  - `span_minutes` = `(last_start + interval_minutes) - first_start`.
  - `coverage_ratio` = `intervals * interval_minutes / span_minutes`, rounded to 3 decimals.
- Empty readings returns `[]`. Empty input still validates `interval_minutes`.
'''
    visible = r'''
import unittest
from meter import load_summary


class MeterTests(unittest.TestCase):
    def test_basic_and_gap_coverage(self):
        readings = [
            {'meter_id': 'm1', 'start': '00:15', 'kwh': 2.5},
            {'meter_id': 'm1', 'start': '00:00', 'kwh': 1.0},
            {'meter_id': 'm1', 'start': '01:00', 'kwh': 2.5},
        ]
        out = load_summary(readings, 15)
        self.assertEqual(out, [{
            'meter_id': 'm1', 'intervals': 3, 'total_kwh': 6.0,
            'peak_start': '00:15', 'peak_kwh': 2.5,
            'span_minutes': 75, 'coverage_ratio': 0.6,
        }])

    def test_multiple_meters_sorted(self):
        readings = [
            {'meter_id': 'b', 'start': '00:00', 'kwh': 0},
            {'meter_id': 'a', 'start': '00:00', 'kwh': 0},
        ]
        out = load_summary(readings, 30)
        self.assertEqual([r['meter_id'] for r in out], ['a', 'b'])

    def test_overlap_and_bad_interval(self):
        with self.assertRaises(ValueError):
            load_summary([
                {'meter_id': 'm', 'start': '00:00', 'kwh': 1},
                {'meter_id': 'm', 'start': '00:10', 'kwh': 1},
            ], 15)
        with self.assertRaises(ValueError):
            load_summary([], 0)
        with self.assertRaises(ValueError):
            load_summary([{'meter_id': 'm', 'start': '00:00', 'kwh': 1}], 1441)
        with self.assertRaises(ValueError):
            load_summary([{'meter_id': 'm', 'start': '23:50', 'kwh': 1}], 15)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from meter import load_summary


class HiddenMeterTests(unittest.TestCase):
    def test_peak_tie_earliest_after_unsorted_input(self):
        readings = [
            {'meter_id': 'm', 'start': '00:30', 'kwh': 4},
            {'meter_id': 'm', 'start': '00:00', 'kwh': 4},
            {'meter_id': 'm', 'start': '00:15', 'kwh': 1},
        ]
        out = load_summary(readings, 15)
        self.assertEqual(out[0]['peak_start'], '00:00')
        self.assertEqual(out[0]['peak_kwh'], 4.0)
        self.assertEqual(out[0]['coverage_ratio'], 1.0)

    def test_adjacent_intervals_allowed_and_zero_peak(self):
        readings = [
            {'meter_id': 'm', 'start': '10:00', 'kwh': 0},
            {'meter_id': 'm', 'start': '10:15', 'kwh': 0},
        ]
        out = load_summary(readings, 15)
        self.assertEqual(out[0]['peak_start'], '10:00')
        self.assertEqual(out[0]['total_kwh'], 0.0)

    def test_bool_and_negative_values(self):
        with self.assertRaises(ValueError):
            load_summary([{'meter_id': 'm', 'start': '00:00', 'kwh': -1}], 15)
        with self.assertRaises(ValueError):
            load_summary([], True)
        with self.assertRaises(ValueError):
            load_summary([{'meter_id': 'm', 'start': '00:00', 'kwh': True}], 15)

    def test_duplicate_start_and_rounding(self):
        with self.assertRaises(ValueError):
            load_summary([
                {'meter_id': 'm', 'start': '00:00', 'kwh': 1},
                {'meter_id': 'm', 'start': '00:00', 'kwh': 2},
            ], 15)
        readings = [
            {'meter_id': 'm', 'start': '00:00', 'kwh': 1.23456},
            {'meter_id': 'm', 'start': '00:15', 'kwh': 2.34567},
            {'meter_id': 'm', 'start': '00:45', 'kwh': 0.00004},
        ]
        out = load_summary(readings, 15)
        self.assertEqual(out[0]['total_kwh'], round(1.23456 + 2.34567 + 0.00004, 3))
        self.assertEqual(out[0]['coverage_ratio'], round(45 / 60, 3))


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 4, 'meter', 'Energy meter interval load summary',
        'An energy monitoring pipeline validates fixed-length meter intervals and summarizes load per meter.',
        contract, ref, ['load_summary(readings, interval_minutes=15)'],
        'Fixed-interval meter load summary with overlap detection.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-07 factory: BOM explosion
    # ------------------------------------------------------------------
    ref = r'''
def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def explode_bom(components, root, required=1):
    root = _text(root, 'root')
    required = _int(required, 'required')
    if required <= 0:
        raise ValueError('required must be positive')
    adjacency = {}
    for rec in components:
        if not hasattr(rec, 'get'):
            raise ValueError('components must be mappings')
        try:
            parent = _text(rec['parent'], 'parent')
            child = _text(rec['child'], 'child')
            quantity = _int(rec['quantity'], 'quantity')
        except (KeyError, TypeError):
            raise ValueError('malformed component')
        if quantity <= 0:
            raise ValueError('quantity must be positive')
        edges = adjacency.setdefault(parent, {})
        if child in edges:
            raise ValueError('duplicate component edge')
        if child == parent:
            raise ValueError('cycle in BOM')
        edges[child] = quantity
    memo = {}
    visiting = set()

    def expand(node):
        if node in visiting:
            raise ValueError('cycle in BOM')
        if node in memo:
            return memo[node]
        visiting.add(node)
        totals = {}
        for child, qty in adjacency.get(node, {}).items():
            totals[child] = totals.get(child, 0) + qty
            for desc, dqty in expand(child).items():
                totals[desc] = totals.get(desc, 0) + qty * dqty
        visiting.remove(node)
        memo[node] = totals
        return totals

    unit = expand(root)
    return {key: unit[key] * required for key in sorted(unit)}
'''
    contract = r'''
- `explode_bom(components, root, required=1)` accepts an iterable of component mappings, a `root` part name and a positive integer `required`. Strings are stripped and must be non-empty. `required` must be an int (bool excluded) > 0; otherwise `ValueError`.
- Each component mapping requires `parent`, `child` (non-empty strings) and `quantity` (int, bool excluded, > 0). `(parent, child)` pairs must be unique; duplicate pairs and self-edges (`parent == child`) raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- A component edge `parent -> child` with `quantity` means one unit of `parent` requires `quantity` units of `child`. Requirements multiply along paths; if a component is reachable through multiple paths or parents, its total required quantity is the sum of all contributions. Include every reachable descendant, including intermediate assemblies that themselves have children. Exclude `root` itself.
- If any cycle is reachable from `root`, raise `ValueError`. Cycles in parts of the graph unreachable from `root` are ignored.
- Return a dict mapping each required descendant name to its total integer quantity for `required` units of `root`, with keys in sorted order. If `root` has no children (or `components` is empty), return `{}`. Unreachable components are not included.
'''
    visible = r'''
import unittest
from bom import explode_bom


class BomTests(unittest.TestCase):
    def test_simple_tree_and_multiplier(self):
        comps = [
            {'parent': 'bike', 'child': 'wheel', 'quantity': 2},
            {'parent': 'wheel', 'child': 'spoke', 'quantity': 3},
            {'parent': 'bike', 'child': 'frame', 'quantity': 1},
        ]
        self.assertEqual(explode_bom(comps, 'bike'), {
            'frame': 1, 'spoke': 6, 'wheel': 2,
        })
        self.assertEqual(explode_bom(comps, 'bike', 4), {
            'frame': 4, 'spoke': 24, 'wheel': 8,
        })

    def test_shared_subassembly_sums(self):
        comps = [
            {'parent': 'top', 'child': 'left', 'quantity': 1},
            {'parent': 'top', 'child': 'right', 'quantity': 1},
            {'parent': 'left', 'child': 'screw', 'quantity': 2},
            {'parent': 'right', 'child': 'screw', 'quantity': 3},
        ]
        self.assertEqual(explode_bom(comps, 'top'),
                         {'left': 1, 'right': 1, 'screw': 5})

    def test_reachable_cycle_raises(self):
        comps = [
            {'parent': 'a', 'child': 'b', 'quantity': 1},
            {'parent': 'b', 'child': 'a', 'quantity': 1},
        ]
        with self.assertRaises(ValueError):
            explode_bom(comps, 'a')
        with self.assertRaises(ValueError):
            explode_bom([{'parent': 'x', 'child': 'x', 'quantity': 1}], 'x')

    def test_duplicates_and_validation(self):
        with self.assertRaises(ValueError):
            explode_bom([
                {'parent': 'a', 'child': 'b', 'quantity': 1},
                {'parent': 'a', 'child': 'b', 'quantity': 2},
            ], 'a')
        with self.assertRaises(ValueError):
            explode_bom([], 'root', 0)
        with self.assertRaises(ValueError):
            explode_bom([{'parent': 'a', 'child': 'b', 'quantity': True}], 'a')


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from bom import explode_bom


class HiddenBomTests(unittest.TestCase):
    def test_unreachable_cycle_ignored(self):
        comps = [
            {'parent': 'root', 'child': 'part', 'quantity': 2},
            {'parent': 'x', 'child': 'y', 'quantity': 1},
            {'parent': 'y', 'child': 'x', 'quantity': 1},
        ]
        self.assertEqual(explode_bom(comps, 'root'), {'part': 2})

    def test_diamond_multiplicity(self):
        comps = [
            {'parent': 'p', 'child': 'a', 'quantity': 2},
            {'parent': 'p', 'child': 'b', 'quantity': 3},
            {'parent': 'a', 'child': 'd', 'quantity': 5},
            {'parent': 'b', 'child': 'd', 'quantity': 7},
            {'parent': 'b', 'child': 'c', 'quantity': 1},
        ]
        # d = 2*5 + 3*7 = 31; c = 3
        self.assertEqual(explode_bom(comps, 'p', 3),
                         {'a': 6, 'b': 9, 'c': 9, 'd': 93})

    def test_root_without_children_and_whitespace(self):
        comps = [{'parent': ' A ', 'child': ' B ', 'quantity': 2}]
        self.assertEqual(explode_bom(comps, 'A'), {'B': 2})
        self.assertEqual(explode_bom(comps, 'nope'), {})
        self.assertEqual(explode_bom([], 'nope'), {})

    def test_bool_required_and_malformed_edges(self):
        with self.assertRaises(ValueError):
            explode_bom([], 'root', True)
        with self.assertRaises(ValueError):
            explode_bom([{'parent': '', 'child': 'b', 'quantity': 1}], 'b')
        with self.assertRaises(ValueError):
            explode_bom([{'parent': 'a', 'child': 'b', 'quantity': 0}], 'a')


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 5, 'bom', 'Factory bill-of-materials explosion',
        'A factory planning tool explodes a bill of materials into total descendant quantities with cycle detection.',
        contract, ref, ['explode_bom(components, root, required=1)'],
        'Recursive bill-of-materials explosion with shared subassemblies.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B-08 school: attendance report
    # ------------------------------------------------------------------
    ref = r'''
import datetime
import math


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def attendance_report(records, min_rate=0.9):
    min_rate = _num(min_rate, 'min_rate')
    if min_rate < 0.0 or min_rate > 1.0:
        raise ValueError('min_rate out of range')
    statuses = {'present', 'absent', 'excused', 'late'}
    seen = set()
    counts = {}
    for rec in records:
        if not hasattr(rec, 'get'):
            raise ValueError('records must be mappings')
        try:
            student = _text(rec['student'], 'student')
            day = _date(rec['date'], 'date')
            status = _text(rec['status'], 'status')
        except (KeyError, TypeError):
            raise ValueError('malformed record')
        if status not in statuses:
            raise ValueError('invalid status')
        key = (student, day)
        if key in seen:
            raise ValueError('duplicate attendance record')
        seen.add(key)
        bucket = counts.setdefault(student, {
            'present': 0, 'absent': 0, 'late': 0, 'excused': 0})
        bucket[status] += 1
    out = []
    for student in sorted(counts):
        c = counts[student]
        counted = c['present'] + c['absent'] + c['late']
        if counted == 0:
            rate = None
            below = False
        else:
            rate = round((c['present'] + 0.5 * c['late']) / counted, 4)
            below = rate < min_rate
        out.append({
            'student': student,
            'present': c['present'],
            'absent': c['absent'],
            'late': c['late'],
            'excused': c['excused'],
            'rate': rate,
            'below_threshold': below,
        })
    return out
'''
    contract = r'''
- `attendance_report(records, min_rate=0.9)` accepts an iterable of attendance mappings and a finite numeric threshold `min_rate` in 0.0..1.0 (bool excluded); otherwise `ValueError`. Strings are stripped and must be non-empty after stripping.
- Each record mapping requires `student`, `date` (valid `YYYY-MM-DD`) and `status` in `{"present", "absent", "excused", "late"}`. Duplicate `(student, date)` pairs, invalid dates, unknown statuses and malformed records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- For each student count each status. `excused` records are excluded from the denominator. Let `counted = present + absent + late`.
  - If `counted == 0`, `rate` is `None` and `below_threshold` is `False`.
  - Otherwise `rate = round((present + 0.5 * late) / counted, 4)` and `below_threshold` is `rate < min_rate` using the rounded rate.
- Return a list of dicts sorted by `student`: `{"student": str, "present": int, "absent": int, "late": int, "excused": int, "rate": float or None, "below_threshold": bool}`. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from attendance import attendance_report


class AttendanceTests(unittest.TestCase):
    def test_rates_and_excused_exclusion(self):
        records = [
            {'student': 'ann', 'date': '2026-01-01', 'status': 'present'},
            {'student': 'ann', 'date': '2026-01-02', 'status': 'late'},
            {'student': 'ann', 'date': '2026-01-03', 'status': 'excused'},
            {'student': 'bob', 'date': '2026-01-01', 'status': 'absent'},
            {'student': 'bob', 'date': '2026-01-02', 'status': 'excused'},
        ]
        out = attendance_report(records, 0.75)
        self.assertEqual(out[0]['student'], 'ann')
        self.assertEqual(out[0]['present'], 1)
        self.assertEqual(out[0]['late'], 1)
        self.assertEqual(out[0]['excused'], 1)
        self.assertEqual(out[0]['rate'], 0.75)
        self.assertFalse(out[0]['below_threshold'])
        self.assertEqual(out[1]['rate'], 0.0)
        self.assertTrue(out[1]['below_threshold'])

    def test_all_excused_none_rate(self):
        out = attendance_report([
            {'student': 's', 'date': '2026-02-01', 'status': 'excused'},
        ])
        self.assertIsNone(out[0]['rate'])
        self.assertFalse(out[0]['below_threshold'])

    def test_duplicate_and_invalid(self):
        with self.assertRaises(ValueError):
            attendance_report([
                {'student': 's', 'date': '2026-02-01', 'status': 'present'},
                {'student': 's', 'date': '2026-02-01', 'status': 'absent'},
            ])
        with self.assertRaises(ValueError):
            attendance_report([
                {'student': 's', 'date': '2026-02-01', 'status': 'tardy'},
            ])
        with self.assertRaises(ValueError):
            attendance_report([], min_rate=True)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from attendance import attendance_report


class HiddenAttendanceTests(unittest.TestCase):
    def test_rounding_to_four_decimals(self):
        records = [
            {'student': 's', 'date': '2026-01-01', 'status': 'present'},
            {'student': 's', 'date': '2026-01-02', 'status': 'absent'},
            {'student': 's', 'date': '2026-01-03', 'status': 'absent'},
        ]
        out = attendance_report(records)
        self.assertEqual(out[0]['rate'], 0.3333)
        self.assertTrue(out[0]['below_threshold'])

    def test_threshold_uses_rounded_rate(self):
        # 2 present, 1 late => 2.5 / 3 = 0.833333... -> 0.8333
        records = [
            {'student': 's', 'date': '2026-01-01', 'status': 'present'},
            {'student': 's', 'date': '2026-01-02', 'status': 'present'},
            {'student': 's', 'date': '2026-01-03', 'status': 'late'},
        ]
        out = attendance_report(records, 0.8333)
        self.assertFalse(out[0]['below_threshold'])
        out2 = attendance_report(records, 0.83331)
        self.assertTrue(out2[0]['below_threshold'])

    def test_sorting_and_bool_status_fields(self):
        records = [
            {'student': 'z', 'date': '2026-01-01', 'status': 'present'},
            {'student': 'a', 'date': '2026-01-02', 'status': 'absent'},
        ]
        out = attendance_report(records)
        self.assertEqual([r['student'] for r in out], ['a', 'z'])
        self.assertEqual(out[0]['present'], 0)
        self.assertEqual(out[1]['absent'], 0)

    def test_bad_date_and_min_rate_range(self):
        with self.assertRaises(ValueError):
            attendance_report([
                {'student': 's', 'date': '2026-13-01', 'status': 'present'},
            ])
        with self.assertRaises(ValueError):
            attendance_report([], 1.1)
        with self.assertRaises(ValueError):
            attendance_report([], -0.1)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 6, 'attendance', 'School attendance rate report',
        'A school reporting script computes per-student attendance rates with excused absences excluded.',
        contract, ref, ['attendance_report(records, min_rate=0.9)'],
        'Per-student attendance rate report with excused absences and late credit.',
        visible, hidden))

    # ------------------------------------------------------------------
    # B gradebook banking: overdraft ledger
    # ------------------------------------------------------------------
    ref = r'''
import datetime
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def post_transactions(opening, transactions, overdraft_fee=35.0):
    if not isinstance(opening, Mapping):
        raise ValueError('opening must be a mapping')
    fee = _num(overdraft_fee, 'overdraft_fee')
    if fee < 0:
        raise ValueError('overdraft_fee must be non-negative')
    balances = {}
    for raw_acc, raw_val in opening.items():
        acc = _text(raw_acc, 'account')
        if acc in balances:
            raise ValueError('duplicate account after normalization')
        balances[acc] = _num(raw_val, 'opening balance')
    txn_list = []
    seen_ids = set()
    for idx, rec in enumerate(transactions):
        if not hasattr(rec, 'get'):
            raise ValueError('transactions must be mappings')
        try:
            txn_id = _text(rec['txn_id'], 'txn_id')
            day = _date(rec['date'], 'date')
            account = _text(rec['account'], 'account')
            amount = _num(rec['amount'], 'amount')
        except (KeyError, TypeError):
            raise ValueError('malformed transaction')
        if amount == 0.0:
            raise ValueError('amount must be nonzero')
        if txn_id in seen_ids:
            raise ValueError('duplicate txn_id')
        seen_ids.add(txn_id)
        if account not in balances:
            raise ValueError('unknown account')
        txn_list.append((day, idx, txn_id, account, amount))
    txn_list.sort(key=lambda x: (x[0], x[1]))
    counts = {acc: 0 for acc in balances}
    fees = {acc: 0.0 for acc in balances}
    for day, idx, txn_id, account, amount in txn_list:
        balance = balances[account]
        new_balance = round(balance + amount, 2)
        if amount < 0 and new_balance < 0.0:
            new_balance = round(new_balance - fee, 2)
            counts[account] += 1
            fees[account] += fee
        balances[account] = new_balance
    return [{
        'account': acc,
        'balance': round(balances[acc], 2),
        'overdraft_count': counts[acc],
        'fees': round(fees[acc], 2),
    } for acc in sorted(balances)]
'''
    contract = r'''
- `post_transactions(opening, transactions, overdraft_fee=35.0)` accepts `opening` (a `collections.abc.Mapping` from account names to finite numbers), an iterable of transaction mappings, and a finite numeric `overdraft_fee` >= 0 (bool excluded). Strings are stripped and must be non-empty; normalized opening account names must be unique. Extra keys are ignored and inputs are not mutated. Any malformed input raises `ValueError`.
- `opening` values may be negative. Each transaction mapping requires `txn_id` (unique non-empty str across all transactions), `date` (valid `YYYY-MM-DD`), `account` (must exist in `opening` after stripping), and `amount` (finite int/float, bool excluded, nonzero; positive credits, negative debits).
- Validate all inputs before posting. Apply transactions in chronological order by `date`, preserving input order for equal dates. After each transaction round the new balance to 2 decimals with Python's `round()`.
- Overdraft rule: if a transaction has `amount < 0` and the rounded balance after applying it would be strictly below 0, subtract `overdraft_fee` from that balance immediately (rounded to 2 decimals), increment that account's `overdraft_count`, and add the fee to that account's `fees`. Credit transactions (`amount > 0`) never trigger an overdraft fee.
- Return a list of dicts sorted by account, including every account from `opening` even if it has no transactions: `{"account": str, "balance": float, "overdraft_count": int, "fees": float}` where `balance` and `fees` are rounded to 2 decimals. Empty transactions returns each opening account with its rounded opening balance and zero counts.
'''
    visible = r'''
import unittest
from ledger import post_transactions


class LedgerTests(unittest.TestCase):
    def test_basic_and_overdraft(self):
        opening = {'checking': 100}
        txns = [
            {'txn_id': 't1', 'date': '2026-01-02', 'account': 'checking', 'amount': -150},
            {'txn_id': 't2', 'date': '2026-01-03', 'account': 'checking', 'amount': 200},
        ]
        out = post_transactions(opening, txns, 35)
        self.assertEqual(out, [{
            'account': 'checking', 'balance': 115.0,
            'overdraft_count': 1, 'fees': 35.0,
        }])

    def test_date_sorting_and_stable_ties(self):
        opening = {'a': 0}
        txns = [
            {'txn_id': 't2', 'date': '2026-01-02', 'account': 'a', 'amount': -10},
            {'txn_id': 't1', 'date': '2026-01-01', 'account': 'a', 'amount': 50},
            {'txn_id': 't3', 'date': '2026-01-02', 'account': 'a', 'amount': 5},
        ]
        out = post_transactions(opening, txns, 10)
        # day 1 -> 50; day 2 t2 -> 40; day 2 t3 -> 45
        self.assertEqual(out[0]['balance'], 45.0)
        self.assertEqual(out[0]['overdraft_count'], 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            post_transactions({'a': 1}, [
                {'txn_id': 't', 'date': '2026-01-01', 'account': 'missing', 'amount': 1},
            ])
        with self.assertRaises(ValueError):
            post_transactions({'a': 1}, [
                {'txn_id': 't', 'date': '2026-01-01', 'account': 'a', 'amount': 0},
            ])
        with self.assertRaises(ValueError):
            post_transactions({'a': 1}, [], -1)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from ledger import post_transactions


class HiddenLedgerTests(unittest.TestCase):
    def test_credit_never_triggers_fee_when_negative(self):
        opening = {'a': -50}
        txns = [
            {'txn_id': 't1', 'date': '2026-01-01', 'account': 'a', 'amount': 10},
        ]
        out = post_transactions(opening, txns, 25)
        self.assertEqual(out[0], {
            'account': 'a', 'balance': -40.0,
            'overdraft_count': 0, 'fees': 0.0,
        })

    def test_multiple_overdrafts_and_zero_fee_still_counts(self):
        opening = {'a': 0}
        txns = [
            {'txn_id': 't1', 'date': '2026-01-01', 'account': 'a', 'amount': -1},
            {'txn_id': 't2', 'date': '2026-01-02', 'account': 'a', 'amount': 10},
            {'txn_id': 't3', 'date': '2026-01-03', 'account': 'a', 'amount': -20},
        ]
        out = post_transactions(opening, txns, 0)
        # t1: -1; t2: 9; t3: -11
        self.assertEqual(out[0]['overdraft_count'], 2)
        self.assertEqual(out[0]['fees'], 0.0)
        self.assertEqual(out[0]['balance'], -11.0)

    def test_normalization_duplicate_accounts_and_txns(self):
        with self.assertRaises(ValueError):
            post_transactions({'a': 1, ' a ': 2}, [])
        with self.assertRaises(ValueError):
            post_transactions({'a': 1}, [
                {'txn_id': 't', 'date': '2026-01-01', 'account': 'a', 'amount': 1},
                {'txn_id': ' t ', 'date': '2026-01-02', 'account': 'a', 'amount': 2},
            ])
        out = post_transactions({' a ': 1.005}, [])
        self.assertEqual(out[0]['account'], 'a')
        self.assertEqual(out[0]['balance'], round(1.005, 2))

    def test_bool_amount_and_negative_opening(self):
        with self.assertRaises(ValueError):
            post_transactions({'a': 1}, [
                {'txn_id': 't', 'date': '2026-01-01', 'account': 'a', 'amount': True},
            ])
        out = post_transactions({'a': -10}, [], 5)
        self.assertEqual(out[0]['balance'], -10.0)
        self.assertEqual(out[0]['overdraft_count'], 0)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'B', 7, 'ledger', 'Banking transaction ledger with overdraft fees',
        'A banking ledger posts dated transactions and applies overdraft fees on negative debit outcomes.',
        contract, ref, ['post_transactions(opening, transactions, overdraft_fee=35.0)'],
        'Chronological account posting with overdraft fee tracking.',
        visible, hidden))

    return entries

# ============================================================================
# BANK C tasks (logistics, hospital, museum, railway, solar, warehouse, campus, insurance)
# ============================================================================


def build_bank_c():
    entries = []

    # ------------------------------------------------------------------
    # C-02 logistics: first-fit decreasing packing
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def pack_shipments(items, capacity):
    capacity = _int(capacity, 'capacity')
    if capacity <= 0:
        raise ValueError('capacity must be positive')
    parsed = []
    seen = set()
    for rec in items:
        if not isinstance(rec, Mapping):
            raise ValueError('items must be mappings')
        try:
            item_id = _text(rec['item_id'], 'item_id')
            weight = _int(rec['weight'], 'weight')
        except (KeyError, TypeError):
            raise ValueError('malformed item')
        if weight <= 0 or weight > capacity:
            raise ValueError('weight out of range')
        if item_id in seen:
            raise ValueError('duplicate item_id')
        seen.add(item_id)
        parsed.append({'item_id': item_id, 'weight': weight})
    parsed.sort(key=lambda x: (-x['weight'], x['item_id']))
    bins = []
    for item in parsed:
        placed = False
        for b in bins:
            if b['load'] + item['weight'] <= capacity:
                b['load'] += item['weight']
                b['items'].append(item['item_id'])
                placed = True
                break
        if not placed:
            bins.append({'load': item['weight'], 'items': [item['item_id']]})
    result = []
    for idx, b in enumerate(bins, 1):
        result.append({
            'bin': idx,
            'items': sorted(b['items']),
            'load': b['load'],
            'remaining': capacity - b['load'],
        })
    return result
'''
    contract = r'''
- `pack_shipments(items, capacity)` accepts an iterable of item mappings and an integer `capacity` > 0 (bool excluded). Strings are stripped and must be non-empty after stripping. Any malformed item, duplicate `item_id`, weight <= 0, weight > capacity or invalid capacity raises `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each item mapping requires `item_id` (unique non-empty str) and `weight` (int, bool excluded, > 0 and <= capacity).
- Use first-fit decreasing: sort items by weight descending, breaking ties by `item_id` lexicographically ascending. For each item, place it in the lowest-numbered existing bin where `load + weight <= capacity`; if no existing bin fits, open a new bin at the end. Bins are numbered from 1 in creation order.
- Return a list of bin dicts ordered by bin number: `{"bin": int, "items": [item_ids sorted lexicographically], "load": int, "remaining": int}`. Empty input returns `[]` after validating `capacity`.
'''
    visible = r'''
import unittest
from packing import pack_shipments


class PackingTests(unittest.TestCase):
    def test_first_fit_decreasing(self):
        items = [
            {'item_id': 'a', 'weight': 6},
            {'item_id': 'b', 'weight': 4},
            {'item_id': 'c', 'weight': 4},
            {'item_id': 'd', 'weight': 2},
            {'item_id': 'e', 'weight': 2},
        ]
        self.assertEqual(pack_shipments(items, 10), [
            {'bin': 1, 'items': ['a', 'b'], 'load': 10, 'remaining': 0},
            {'bin': 2, 'items': ['c', 'd', 'e'], 'load': 8, 'remaining': 2},
        ])

    def test_weight_tie_uses_id(self):
        items = [
            {'item_id': 'x2', 'weight': 3},
            {'item_id': 'x1', 'weight': 3},
            {'item_id': 'heavy', 'weight': 5},
        ]
        out = pack_shipments(items, 8)
        self.assertEqual(out[0]['items'], ['heavy', 'x1'])
        self.assertEqual(out[1]['items'], ['x2'])

    def test_validation(self):
        with self.assertRaises(ValueError):
            pack_shipments([{'item_id': 'a', 'weight': 11}], 10)
        with self.assertRaises(ValueError):
            pack_shipments([], 0)
        with self.assertRaises(ValueError):
            pack_shipments([
                {'item_id': 'a', 'weight': 1},
                {'item_id': 'a', 'weight': 2},
            ], 10)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from packing import pack_shipments


class HiddenPackingTests(unittest.TestCase):
    def test_exact_fit_and_capacity_one(self):
        items = [{'item_id': str(i), 'weight': 1} for i in range(4)]
        out = pack_shipments(items, 1)
        self.assertEqual(len(out), 4)
        self.assertEqual([b['remaining'] for b in out], [0, 0, 0, 0])
        out2 = pack_shipments([
            {'item_id': 'a', 'weight': 5},
            {'item_id': 'b', 'weight': 5},
        ], 10)
        self.assertEqual(len(out2), 1)
        self.assertEqual(out2[0]['items'], ['a', 'b'])

    def test_whitespace_and_bool_weight(self):
        out = pack_shipments([{'item_id': ' a ', 'weight': 2}], 3)
        self.assertEqual(out[0]['items'], ['a'])
        with self.assertRaises(ValueError):
            pack_shipments([{'item_id': 'a', 'weight': True}], 3)
        with self.assertRaises(ValueError):
            pack_shipments([], True)

    def test_empty_and_input_not_mutated(self):
        self.assertEqual(pack_shipments([], 5), [])
        items = [
            {'item_id': 'b', 'weight': 2},
            {'item_id': 'a', 'weight': 3},
        ]
        snap = [dict(x) for x in items]
        pack_shipments(items, 5)
        self.assertEqual(items, snap)

    def test_bin_order_and_sorted_items(self):
        items = [
            {'item_id': 'z', 'weight': 4},
            {'item_id': 'y', 'weight': 4},
            {'item_id': 'x', 'weight': 4},
            {'item_id': 'a', 'weight': 2},
        ]
        out = pack_shipments(items, 6)
        self.assertEqual([b['bin'] for b in out], [1, 2, 3])
        self.assertEqual(out[0]['items'], ['a', 'x'])
        self.assertEqual(out[1]['items'], ['y'])
        self.assertEqual(out[2]['items'], ['z'])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 0, 'packing', 'Logistics shipment first-fit packing',
        'A logistics planner packs shipment items into capacity-limited bins with first-fit decreasing heuristics.',
        contract, ref, ['pack_shipments(items, capacity)'],
        'First-fit decreasing shipment bin packing.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-03 hospital: abnormal vitals episodes
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if value < lo or value > hi:
        raise ValueError('invalid ' + field)
    return value


def _num(value, field, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v < lo or v > hi:
        raise ValueError('invalid ' + field)
    return v


def abnormal_episodes(observations, gap_minutes=10):
    if isinstance(gap_minutes, bool) or not isinstance(gap_minutes, int) or gap_minutes < 1:
        raise ValueError('invalid gap_minutes')
    seen = set()
    by_patient = {}
    for rec in observations:
        if not isinstance(rec, Mapping):
            raise ValueError('observations must be mappings')
        try:
            patient = _text(rec['patient'], 'patient')
            minute = _int(rec['minute'], 'minute', 0, 1439)
            hr = _int(rec['hr'], 'hr', 30, 220)
            spo2 = _int(rec['spo2'], 'spo2', 50, 100)
            temp = _num(rec['temp'], 'temp', 34.0, 43.0)
        except (KeyError, TypeError):
            raise ValueError('malformed observation')
        key = (patient, minute)
        if key in seen:
            raise ValueError('duplicate observation')
        seen.add(key)
        by_patient.setdefault(patient, []).append({
            'minute': minute, 'hr': hr, 'spo2': spo2, 'temp': temp})
    episodes = []
    for patient in sorted(by_patient):
        obs = sorted(by_patient[patient], key=lambda x: x['minute'])
        current = None
        prev_abnormal_minute = None
        for item in obs:
            abnormal = (item['hr'] > 120 or item['hr'] < 50 or
                        item['spo2'] < 90 or item['temp'] >= 38.0)
            if not abnormal:
                continue
            if current is None or item['minute'] - prev_abnormal_minute > gap_minutes:
                if current is not None:
                    episodes.append(current)
                current = {
                    'patient': patient,
                    'start': item['minute'],
                    'end': item['minute'],
                    'count': 1,
                    'max_hr': item['hr'],
                    'min_spo2': item['spo2'],
                }
            else:
                current['end'] = item['minute']
                current['count'] += 1
                current['max_hr'] = max(current['max_hr'], item['hr'])
                current['min_spo2'] = min(current['min_spo2'], item['spo2'])
            prev_abnormal_minute = item['minute']
        if current is not None:
            episodes.append(current)
    return episodes
'''
    contract = r'''
- `abnormal_episodes(observations, gap_minutes=10)` accepts an iterable of observation mappings and an integer `gap_minutes` >= 1 (bool excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each observation mapping requires `patient`, `minute` (int, bool excluded, 0..1439), `hr` (int, bool excluded, 30..220), `spo2` (int, bool excluded, 50..100), and `temp` (finite int/float, bool excluded, 34.0..43.0 inclusive). Duplicate `(patient, minute)` pairs or any malformed record raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- An observation is abnormal when `hr > 120 or hr < 50 or spo2 < 90 or temp >= 38.0`.
- For each patient, sort observations by minute. An abnormal observation starts a new episode if there is no current episode or if its minute minus the previous abnormal observation's minute is strictly greater than `gap_minutes`; otherwise it extends the current episode. Normal observations never start or break episodes.
- Return a list of episode dicts sorted by `patient`, then `start` minute: `{"patient": str, "start": int, "end": int, "count": int, "max_hr": int, "min_spo2": int}`, where `start`/`end` are the first/last abnormal minute, `count` counts abnormal observations, and `max_hr`/`min_spo2` summarize them. Patients with no abnormal observations are omitted. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from vitals import abnormal_episodes


class VitalsTests(unittest.TestCase):
    def test_basic_episodes(self):
        obs = [
            {'patient': 'p', 'minute': 0, 'hr': 130, 'spo2': 95, 'temp': 37.0},
            {'patient': 'p', 'minute': 5, 'hr': 70, 'spo2': 95, 'temp': 37.0},
            {'patient': 'p', 'minute': 8, 'hr': 45, 'spo2': 92, 'temp': 37.0},
            {'patient': 'p', 'minute': 30, 'hr': 80, 'spo2': 85, 'temp': 37.0},
        ]
        out = abnormal_episodes(obs, 10)
        self.assertEqual(out, [
            {'patient': 'p', 'start': 0, 'end': 8, 'count': 2,
             'max_hr': 130, 'min_spo2': 92},
            {'patient': 'p', 'start': 30, 'end': 30, 'count': 1,
             'max_hr': 80, 'min_spo2': 85},
        ])

    def test_temp_boundary_abnormal(self):
        out = abnormal_episodes([
            {'patient': 'p', 'minute': 0, 'hr': 70, 'spo2': 99, 'temp': 38.0},
            {'patient': 'p', 'minute': 1, 'hr': 70, 'spo2': 99, 'temp': 37.99},
        ], 5)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['count'], 1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            abnormal_episodes([
                {'patient': 'p', 'minute': 0, 'hr': 70, 'spo2': 99, 'temp': 37.0},
                {'patient': 'p', 'minute': 0, 'hr': 71, 'spo2': 99, 'temp': 37.0},
            ])
        with self.assertRaises(ValueError):
            abnormal_episodes([], 0)
        with self.assertRaises(ValueError):
            abnormal_episodes([
                {'patient': 'p', 'minute': True, 'hr': 70, 'spo2': 99, 'temp': 37.0},
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from vitals import abnormal_episodes


class HiddenVitalsTests(unittest.TestCase):
    def test_gap_boundary_equality_and_normal_interleaving(self):
        obs = [
            {'patient': 'p', 'minute': 0, 'hr': 130, 'spo2': 95, 'temp': 37.0},
            {'patient': 'p', 'minute': 5, 'hr': 70, 'spo2': 99, 'temp': 37.0},
            {'patient': 'p', 'minute': 10, 'hr': 130, 'spo2': 95, 'temp': 37.0},
            {'patient': 'p', 'minute': 21, 'hr': 130, 'spo2': 95, 'temp': 37.0},
        ]
        out = abnormal_episodes(obs, 10)
        self.assertEqual([(e['start'], e['end'], e['count']) for e in out],
                         [(0, 10, 2), (21, 21, 1)])

    def test_multiple_patients_sorted_and_unsorted_input(self):
        obs = [
            {'patient': 'b', 'minute': 5, 'hr': 70, 'spo2': 89, 'temp': 37.0},
            {'patient': 'a', 'minute': 9, 'hr': 49, 'spo2': 99, 'temp': 37.0},
            {'patient': 'a', 'minute': 1, 'hr': 121, 'spo2': 99, 'temp': 37.0},
        ]
        out = abnormal_episodes(obs, 20)
        self.assertEqual([(e['patient'], e['start'], e['end']) for e in out],
                         [('a', 1, 9), ('b', 5, 5)])

    def test_summary_extremes(self):
        obs = [
            {'patient': 'p', 'minute': 0, 'hr': 121, 'spo2': 95, 'temp': 38.5},
            {'patient': 'p', 'minute': 1, 'hr': 200, 'spo2': 80, 'temp': 37.0},
        ]
        out = abnormal_episodes(obs, 10)
        self.assertEqual(out[0]['max_hr'], 200)
        self.assertEqual(out[0]['min_spo2'], 80)
        self.assertEqual(out[0]['count'], 2)

    def test_bool_fields_and_invalid_ranges(self):
        good = {'patient': 'p', 'minute': 0, 'hr': 70, 'spo2': 99, 'temp': 37.0}
        with self.assertRaises(ValueError):
            abnormal_episodes([dict(good, temp=True)])
        with self.assertRaises(ValueError):
            abnormal_episodes([dict(good, spo2=49)])
        with self.assertRaises(ValueError):
            abnormal_episodes([], True)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 1, 'vitals', 'Hospital abnormal vitals episodes',
        'A hospital monitoring system groups abnormal vital-sign observations into episodes by time gap.',
        contract, ref, ['abnormal_episodes(observations, gap_minutes=10)'],
        'Abnormal vital-sign episode grouping per patient.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-04 museum: provenance chain validation
    # ------------------------------------------------------------------
    ref = r'''
import datetime
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def trace_ownership(events):
    seen = set()
    by_object = {}
    for rec in events:
        if not isinstance(rec, Mapping):
            raise ValueError('events must be mappings')
        try:
            obj = _text(rec['object_id'], 'object_id')
            day = _date(rec['date'], 'date')
            owner = _text(rec['owner'], 'owner')
            prev = rec.get('previous')
            if prev is not None:
                prev = _text(prev, 'previous')
        except (KeyError, TypeError):
            raise ValueError('malformed event')
        key = (obj, day)
        if key in seen:
            raise ValueError('duplicate event date for object')
        seen.add(key)
        by_object.setdefault(obj, []).append({
            'date': day, 'owner': owner, 'previous': prev})
    out = []
    for obj in sorted(by_object):
        chain = sorted(by_object[obj], key=lambda x: x['date'])
        broken_at = None
        for i in range(1, len(chain)):
            if chain[i]['previous'] != chain[i - 1]['owner']:
                broken_at = chain[i]['date']
                break
        out.append({
            'object_id': obj,
            'current_owner': chain[-1]['owner'],
            'transfers': len(chain),
            'status': 'broken' if broken_at is not None else 'ok',
            'broken_at': broken_at,
        })
    return out
'''
    contract = r'''
- `trace_ownership(events)` accepts an iterable of provenance event mappings. Strings are stripped and must be non-empty where required. Invalid dates, duplicate `(object_id, date)` pairs, invalid `previous` values or malformed records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each event mapping requires `object_id` (non-empty str), `date` (valid `YYYY-MM-DD`), `owner` (non-empty str), and optional `previous` (missing or `None` means unknown previous owner; otherwise a non-empty str).
- For each object, sort its events by date ascending. The first event never breaks the chain, regardless of its `previous` value. For each subsequent event, `previous` must equal the immediately preceding event's `owner`; otherwise the chain is broken at the first such event's date.
- Return a list of dicts sorted by `object_id`: `{"object_id": str, "current_owner": last event owner, "transfers": number of events, "status": "ok" or "broken", "broken_at": date string of first break or None}`. `current_owner` is always the last event's owner, even when the chain is broken. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from provenance import trace_ownership


class ProvenanceTests(unittest.TestCase):
    def test_valid_and_broken_chains(self):
        events = [
            {'object_id': 'vase', 'date': '2020-01-01', 'owner': 'A', 'previous': None},
            {'object_id': 'vase', 'date': '2021-01-01', 'owner': 'B', 'previous': 'A'},
            {'object_id': 'lamp', 'date': '2020-01-01', 'owner': 'X', 'previous': None},
            {'object_id': 'lamp', 'date': '2021-01-01', 'owner': 'Y', 'previous': 'Z'},
            {'object_id': 'lamp', 'date': '2022-01-01', 'owner': 'W', 'previous': 'Y'},
        ]
        out = trace_ownership(events)
        by_id = {r['object_id']: r for r in out}
        self.assertEqual(by_id['vase'], {
            'object_id': 'vase', 'current_owner': 'B', 'transfers': 2,
            'status': 'ok', 'broken_at': None,
        })
        self.assertEqual(by_id['lamp'], {
            'object_id': 'lamp', 'current_owner': 'W', 'transfers': 3,
            'status': 'broken', 'broken_at': '2021-01-01',
        })

    def test_unsorted_input(self):
        events = [
            {'object_id': 'o', 'date': '2022-05-01', 'owner': 'C', 'previous': 'B'},
            {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A'},
            {'object_id': 'o', 'date': '2021-05-01', 'owner': 'B', 'previous': 'A'},
        ]
        self.assertEqual(trace_ownership(events)[0]['status'], 'ok')

    def test_validation(self):
        with self.assertRaises(ValueError):
            trace_ownership([
                {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A'},
                {'object_id': 'o', 'date': '2020-01-01', 'owner': 'B'},
            ])
        with self.assertRaises(ValueError):
            trace_ownership([
                {'object_id': 'o', 'date': '2020-02-30', 'owner': 'A'},
            ])
        with self.assertRaises(ValueError):
            trace_ownership([
                {'object_id': 'o', 'date': '2020-01-01', 'owner': ' ', 'previous': None},
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from provenance import trace_ownership


class HiddenProvenanceTests(unittest.TestCase):
    def test_first_event_previous_is_ignored(self):
        events = [
            {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A', 'previous': 'Someone'},
        ]
        out = trace_ownership(events)
        self.assertEqual(out[0]['status'], 'ok')
        self.assertIsNone(out[0]['broken_at'])

    def test_multiple_breaks_reports_first_and_keeps_last_owner(self):
        events = [
            {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A'},
            {'object_id': 'o', 'date': '2021-01-01', 'owner': 'B', 'previous': 'X'},
            {'object_id': 'o', 'date': '2022-01-01', 'owner': 'C', 'previous': 'X'},
        ]
        out = trace_ownership(events)[0]
        self.assertEqual(out['broken_at'], '2021-01-01')
        self.assertEqual(out['current_owner'], 'C')
        self.assertEqual(out['transfers'], 3)

    def test_previous_none_on_later_event_breaks(self):
        events = [
            {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A'},
            {'object_id': 'o', 'date': '2021-01-01', 'owner': 'B', 'previous': None},
        ]
        self.assertEqual(trace_ownership(events)[0]['status'], 'broken')

    def test_invalid_previous_type_and_sorting(self):
        with self.assertRaises(ValueError):
            trace_ownership([
                {'object_id': 'o', 'date': '2020-01-01', 'owner': 'A', 'previous': 5},
            ])
        events = [
            {'object_id': 'b', 'date': '2020-01-01', 'owner': 'X'},
            {'object_id': 'a', 'date': '2020-01-01', 'owner': 'Y'},
        ]
        self.assertEqual([r['object_id'] for r in trace_ownership(events)], ['a', 'b'])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 2, 'provenance', 'Museum artifact provenance chain audit',
        'A museum catalog checks chronological ownership chains for artifacts and flags broken provenance.',
        contract, ref, ['trace_ownership(events)'],
        'Artifact ownership chain validation and break reporting.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-05 railway: platform assignment
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _time(value, field):
    s = _text(value, field)
    if len(s) != 5 or s[2] != ':':
        raise ValueError('invalid ' + field)
    if not s[:2].isdigit() or not s[3:].isdigit():
        raise ValueError('invalid ' + field)
    h, m = int(s[:2]), int(s[3:])
    if h > 23 or m > 59:
        raise ValueError('invalid ' + field)
    return h * 60 + m


def _fmt(minutes):
    return '%02d:%02d' % (minutes // 60, minutes % 60)


def assign_platforms(services, platform_count, turnaround=5):
    platform_count = _int(platform_count, 'platform_count', 1, None)
    turnaround = _int(turnaround, 'turnaround', 0, None)
    parsed = []
    seen = set()
    for rec in services:
        if not isinstance(rec, Mapping):
            raise ValueError('services must be mappings')
        try:
            name = _text(rec['service'], 'service')
            arrival = _time(rec['arrival'], 'arrival')
            departure = _time(rec['departure'], 'departure')
        except (KeyError, TypeError):
            raise ValueError('malformed service')
        if name in seen:
            raise ValueError('duplicate service')
        seen.add(name)
        if arrival >= departure:
            raise ValueError('arrival must precede departure')
        if departure + turnaround > 1440:
            raise ValueError('release crosses midnight')
        pref = rec.get('preferred')
        if pref is not None:
            pref = _int(pref, 'preferred', 1, platform_count)
        parsed.append({
            'service': name, 'arrival': arrival, 'departure': departure,
            'preferred': pref,
        })
    parsed.sort(key=lambda x: (x['arrival'], x['service']))
    release = {p: 0 for p in range(1, platform_count + 1)}
    assigned = {}
    for item in parsed:
        free = [p for p in range(1, platform_count + 1)
                if release[p] <= item['arrival']]
        if not free:
            raise ValueError('insufficient platforms')
        pref = item['preferred']
        chosen = pref if pref in free else free[0]
        out_release = item['departure'] + turnaround
        release[chosen] = out_release
        assigned[item['service']] = {
            'service': item['service'],
            'platform': chosen,
            'arrival': _fmt(item['arrival']),
            'release': _fmt(out_release),
        }
    return [assigned[name] for name in sorted(assigned)]
'''
    contract = r'''
- `assign_platforms(services, platform_count, turnaround=5)` accepts an iterable of service mappings, an int `platform_count` >= 1 and an int `turnaround` >= 0 (booleans excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each service mapping requires `service` (unique non-empty str), `arrival` and `departure` (`"HH:MM"` strings, same day, with `arrival < departure`) and optional `preferred` (missing/`None`, or int 1..`platform_count`, bool excluded). `departure + turnaround` must be <= 1440 (minutes from midnight), else `ValueError`. Malformed records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- A platform occupied by a service is unavailable until `departure + turnaround` (half-open interval: a service arriving exactly at the previous release time may use that platform).
- Process services sorted by arrival time ascending, breaking ties by `service` lexicographically ascending. For each service, consider platforms whose release time <= arrival; if `preferred` is free use it, otherwise use the lowest-numbered free platform. If no platform is free, raise `ValueError`.
- Return a list of dicts sorted by `service`: `{"service": str, "platform": int, "arrival": "HH:MM", "release": "HH:MM"}`, where `release = departure + turnaround` formatted as `HH:MM` (using `"24:00"` when the release minute is 1440). Empty services returns `[]` after validating parameters.
'''
    visible = r'''
import unittest
from platforms import assign_platforms


class PlatformTests(unittest.TestCase):
    def test_basic_assignment_and_turnaround(self):
        services = [
            {'service': 'A', 'arrival': '08:00', 'departure': '08:30'},
            {'service': 'B', 'arrival': '08:30', 'departure': '09:00'},
            {'service': 'C', 'arrival': '08:40', 'departure': '09:10', 'preferred': 1},
        ]
        out = assign_platforms(services, 2, 5)
        self.assertEqual([(r['service'], r['platform']) for r in out],
                         [('A', 1), ('B', 2), ('C', 1)])
        self.assertEqual(out[0]['release'], '08:35')

    def test_preferred_fallback_and_insufficient(self):
        services = [
            {'service': 'A', 'arrival': '08:00', 'departure': '09:00'},
            {'service': 'B', 'arrival': '08:10', 'departure': '09:00', 'preferred': 1},
        ]
        out = assign_platforms(services, 2, 0)
        self.assertEqual(out[1]['platform'], 2)
        with self.assertRaises(ValueError):
            assign_platforms(services, 1, 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            assign_platforms([
                {'service': 'A', 'arrival': '09:00', 'departure': '08:00'},
            ], 1)
        with self.assertRaises(ValueError):
            assign_platforms([
                {'service': 'A', 'arrival': '08:00', 'departure': '09:00', 'preferred': 3},
            ], 2)
        with self.assertRaises(ValueError):
            assign_platforms([], 0)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from platforms import assign_platforms


class HiddenPlatformTests(unittest.TestCase):
    def test_preference_fallback_to_lowest_free(self):
        services = [
            {'service': 's1', 'arrival': '08:00', 'departure': '09:00'},
            {'service': 's2', 'arrival': '08:00', 'departure': '09:00'},
            {'service': 's3', 'arrival': '10:00', 'departure': '11:00', 'preferred': 2},
            {'service': 's4', 'arrival': '10:00', 'departure': '11:00', 'preferred': 1},
        ]
        out = assign_platforms(services, 3, 0)
        by_name = {r['service']: r for r in out}
        self.assertEqual(by_name['s1']['platform'], 1)
        self.assertEqual(by_name['s2']['platform'], 2)
        self.assertEqual(by_name['s3']['platform'], 2)
        self.assertEqual(by_name['s4']['platform'], 1)

    def test_arrival_tie_sorted_by_service(self):
        services = [
            {'service': 'B', 'arrival': '08:00', 'departure': '09:00'},
            {'service': 'A', 'arrival': '08:00', 'departure': '09:00'},
        ]
        out = assign_platforms(services, 2, 0)
        by_name = {r['service']: r['platform'] for r in out}
        self.assertEqual(by_name, {'A': 1, 'B': 2})

    def test_release_2400_and_adjacent_ok(self):
        services = [
            {'service': 'late', 'arrival': '23:00', 'departure': '23:50'},
        ]
        out = assign_platforms(services, 1, 10)
        self.assertEqual(out[0]['release'], '24:00')
        services2 = [
            {'service': 'A', 'arrival': '08:00', 'departure': '08:30'},
            {'service': 'B', 'arrival': '08:35', 'departure': '09:00'},
        ]
        out2 = assign_platforms(services2, 1, 5)
        self.assertEqual([r['platform'] for r in out2], [1, 1])

    def test_bool_params_and_cross_midnight_release(self):
        with self.assertRaises(ValueError):
            assign_platforms([], True)
        with self.assertRaises(ValueError):
            assign_platforms([], 1, -1)
        with self.assertRaises(ValueError):
            assign_platforms([
                {'service': 'A', 'arrival': '23:00', 'departure': '23:55'},
            ], 1, 10)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 3, 'platforms', 'Railway platform assignment with turnarounds',
        'A railway station planner assigns arriving services to platforms while respecting turnaround times and preferences.',
        contract, ref, ['assign_platforms(services, platform_count, turnaround=5)'],
        'Greedy platform assignment for railway services with turnaround.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-06 solar: daily yield aggregation
    # ------------------------------------------------------------------
    ref = r'''
import datetime
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _num_positive(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError('invalid ' + field)
    return v


def _num_nonneg(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError('invalid ' + field)
    return v


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def aggregate_yield(readings, panel_count, panel_kw):
    panel_count = _int(panel_count, 'panel_count', 1, None)
    panel_kw = _num_positive(panel_kw, 'panel_kw')
    seen = set()
    by_day = {}
    for rec in readings:
        if not isinstance(rec, Mapping):
            raise ValueError('readings must be mappings')
        try:
            day = _date(rec['day'], 'day')
            hour = _int(rec['hour'], 'hour', 0, 23)
            kwh = _num_nonneg(rec['kwh'], 'kwh')
        except (KeyError, TypeError):
            raise ValueError('malformed reading')
        key = (day, hour)
        if key in seen:
            raise ValueError('duplicate day/hour')
        seen.add(key)
        by_day.setdefault(day, []).append((hour, kwh))
    out = []
    for day in sorted(by_day):
        rows = sorted(by_day[day], key=lambda x: x[0])
        total = sum(k for _, k in rows)
        peak_val = max(k for _, k in rows)
        peak_hour = next(h for h, k in rows if k == peak_val)
        hours = len(rows)
        cf = total / (panel_count * panel_kw * hours)
        out.append({
            'day': day,
            'hours': hours,
            'total_kwh': round(total, 3),
            'peak_hour': peak_hour,
            'peak_kwh': round(peak_val, 3),
            'capacity_factor': round(cf, 4),
        })
    return out
'''
    contract = r'''
- `aggregate_yield(readings, panel_count, panel_kw)` accepts an iterable of hourly readings, int `panel_count` > 0 and finite numeric `panel_kw` > 0 (booleans excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each reading mapping requires `day` (valid `YYYY-MM-DD`), `hour` (int, bool excluded, 0..23) and `kwh` (finite int/float, bool excluded, >= 0). Duplicate `(day, hour)` pairs or malformed records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- Group readings by day. Return one dict per day sorted by day: `{"day": str, "hours": int, "total_kwh": float, "peak_hour": int, "peak_kwh": float, "capacity_factor": float}`.
  - `hours` is the number of readings that day; `total_kwh` is the raw sum rounded to 3 decimals; `peak_kwh` is the raw maximum rounded to 3 decimals and `peak_hour` is the earliest hour attaining it.
  - `capacity_factor` = raw total kWh / (`panel_count * panel_kw * hours`), rounded to 4 decimals.
- Empty readings returns `[]` after validating `panel_count` and `panel_kw`.
'''
    visible = r'''
import unittest
from solar_yield import aggregate_yield


class SolarYieldTests(unittest.TestCase):
    def test_daily_aggregation_and_peak_tie(self):
        readings = [
            {'day': '2026-06-01', 'hour': 10, 'kwh': 1.0},
            {'day': '2026-06-01', 'hour': 11, 'kwh': 3.0},
            {'day': '2026-06-01', 'hour': 12, 'kwh': 3.0},
            {'day': '2026-06-02', 'hour': 9, 'kwh': 2.0},
        ]
        out = aggregate_yield(readings, 2, 1.0)
        self.assertEqual(out[0], {
            'day': '2026-06-01', 'hours': 3, 'total_kwh': 7.0,
            'peak_hour': 11, 'peak_kwh': 3.0,
            'capacity_factor': round(7 / (2 * 1.0 * 3), 4),
        })
        self.assertEqual(out[1]['day'], '2026-06-02')
        self.assertEqual(out[1]['capacity_factor'], 1.0)

    def test_duplicate_and_validation(self):
        with self.assertRaises(ValueError):
            aggregate_yield([
                {'day': '2026-06-01', 'hour': 10, 'kwh': 1.0},
                {'day': '2026-06-01', 'hour': 10, 'kwh': 2.0},
            ], 1, 1.0)
        with self.assertRaises(ValueError):
            aggregate_yield([], 0, 1.0)
        with self.assertRaises(ValueError):
            aggregate_yield([
                {'day': '2026-06-01', 'hour': 24, 'kwh': 1.0},
            ], 1, 1.0)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from solar_yield import aggregate_yield


class HiddenSolarYieldTests(unittest.TestCase):
    def test_unsorted_readings_and_zero_kwh(self):
        readings = [
            {'day': '2026-06-01', 'hour': 12, 'kwh': 0},
            {'day': '2026-06-01', 'hour': 8, 'kwh': 0},
        ]
        out = aggregate_yield(readings, 1, 2.0)
        self.assertEqual(out[0]['peak_hour'], 8)
        self.assertEqual(out[0]['total_kwh'], 0.0)
        self.assertEqual(out[0]['capacity_factor'], 0.0)

    def test_rounding_uses_raw_values(self):
        readings = [
            {'day': '2026-06-01', 'hour': 0, 'kwh': 0.33333},
            {'day': '2026-06-01', 'hour': 1, 'kwh': 0.66667},
        ]
        out = aggregate_yield(readings, 3, 0.5)
        self.assertEqual(out[0]['total_kwh'], 1.0)
        self.assertEqual(out[0]['capacity_factor'], round(1.0 / (3 * 0.5 * 2), 4))

    def test_bool_and_invalid_panel_values(self):
        reading = {'day': '2026-06-01', 'hour': 0, 'kwh': 1}
        with self.assertRaises(ValueError):
            aggregate_yield([dict(reading, kwh=True)], 1, 1.0)
        with self.assertRaises(ValueError):
            aggregate_yield([], True, 1.0)
        with self.assertRaises(ValueError):
            aggregate_yield([], 1, 0)

    def test_sorting_multiple_days_and_whitespace(self):
        readings = [
            {'day': ' 2026-06-02 ', 'hour': 1, 'kwh': 1},
            {'day': '2026-06-01', 'hour': 2, 'kwh': 1},
        ]
        out = aggregate_yield(readings, 1, 1.0)
        self.assertEqual([r['day'] for r in out], ['2026-06-01', '2026-06-02'])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 4, 'solar_yield', 'Solar array daily yield aggregation',
        'A solar operations pipeline aggregates hourly inverter readings into daily yield and capacity factor summaries.',
        contract, ref, ['aggregate_yield(readings, panel_count, panel_kw)'],
        'Daily solar yield aggregation with peak and capacity factor.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-07 warehouse: pick route planning
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _loc(value, field):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError('invalid ' + field)
    return (_int(value[0], field, 1, None), _int(value[1], field, 1, None))


def plan_picks(orders, locations, start=(1, 1)):
    start = _loc(start, 'start')
    if not isinstance(locations, Mapping):
        raise ValueError('locations must be a mapping')
    loc_map = {}
    for raw_sku, raw_loc in locations.items():
        sku = _text(raw_sku, 'sku')
        if sku in loc_map:
            raise ValueError('duplicate sku after normalization')
        loc_map[sku] = _loc(raw_loc, 'location')
    grouped = {}
    for rec in orders:
        if not isinstance(rec, Mapping):
            raise ValueError('orders must be mappings')
        try:
            order_id = _text(rec['order_id'], 'order_id')
            sku = _text(rec['sku'], 'sku')
            qty = _int(rec['quantity'], 'quantity')
        except (KeyError, TypeError):
            raise ValueError('malformed order line')
        if qty <= 0:
            raise ValueError('quantity must be positive')
        if sku not in loc_map:
            raise ValueError('unknown sku')
        bucket = grouped.setdefault(order_id, {})
        bucket[sku] = bucket.get(sku, 0) + qty
    result = []
    for order_id in sorted(grouped):
        items = grouped[order_id]
        by_loc = {}
        for sku, qty in items.items():
            by_loc.setdefault(loc_map[sku], []).append(sku)
        route = []
        locs = sorted(by_loc)
        for loc in locs:
            route.extend(sorted(by_loc[loc]))
        if locs:
            distance = abs(start[0] - locs[0][0]) + abs(start[1] - locs[0][1])
            for i in range(1, len(locs)):
                distance += abs(locs[i][0] - locs[i - 1][0]) + abs(locs[i][1] - locs[i - 1][1])
        else:
            distance = 0
        result.append({
            'order_id': order_id,
            'route': route,
            'stops': len(locs),
            'total_qty': sum(items.values()),
            'distance': distance,
        })
    return result
'''
    contract = r'''
- `plan_picks(orders, locations, start=(1, 1))` accepts an iterable of order-line mappings, a mapping `locations` from SKU to a two-item list/tuple of positive ints `(aisle, bay)`, and a `start` location in the same format; booleans are excluded everywhere. Strings are stripped and must be non-empty; normalized location keys must be unique. Any malformed input raises `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each order line mapping requires `order_id`, `sku` (must exist in `locations`) and `quantity` (int > 0). Lines with the same `(order_id, sku)` are merged by summing quantities.
- For each order, group its SKUs by location. Visit unique locations in ascending `(aisle, bay)` order; within the same location list SKUs in lexicographic order. `route` is the resulting list of SKUs, `stops` is the number of unique locations, and `total_qty` is the summed quantity across all lines. `distance` is the Manhattan distance from `start` to the first visited location plus Manhattan distances between consecutive unique locations (no return trip).
- Return a list of order dicts sorted by `order_id`: `{"order_id": str, "route": [sku, ...], "stops": int, "total_qty": int, "distance": int}`. Empty orders returns `[]` after validating `locations` and `start`.
'''
    visible = r'''
import unittest
from picking import plan_picks


class PickingTests(unittest.TestCase):
    def test_merge_route_and_distance(self):
        locations = {
            'A': (1, 1), 'B': (1, 2), 'C': (2, 1),
        }
        orders = [
            {'order_id': 'o1', 'sku': 'A', 'quantity': 2},
            {'order_id': 'o1', 'sku': 'B', 'quantity': 1},
            {'order_id': 'o1', 'sku': 'A', 'quantity': 3},
            {'order_id': 'o2', 'sku': 'C', 'quantity': 4},
        ]
        out = plan_picks(orders, locations, (1, 1))
        self.assertEqual(out[0], {
            'order_id': 'o1', 'route': ['A', 'B'], 'stops': 2,
            'total_qty': 6, 'distance': 1,
        })
        self.assertEqual(out[1], {
            'order_id': 'o2', 'route': ['C'], 'stops': 1,
            'total_qty': 4, 'distance': 1,
        })

    def test_same_location_sorted_skus(self):
        locations = {'z': (1, 1), 'a': (1, 1)}
        orders = [
            {'order_id': 'o', 'sku': 'z', 'quantity': 1},
            {'order_id': 'o', 'sku': 'a', 'quantity': 1},
        ]
        out = plan_picks(orders, locations, (5, 5))
        self.assertEqual(out[0]['route'], ['a', 'z'])
        self.assertEqual(out[0]['stops'], 1)
        self.assertEqual(out[0]['distance'], 8)

    def test_validation(self):
        with self.assertRaises(ValueError):
            plan_picks([{'order_id': 'o', 'sku': 'X', 'quantity': 1}], {'A': (1, 1)})
        with self.assertRaises(ValueError):
            plan_picks([], {'A': (0, 1)})
        with self.assertRaises(ValueError):
            plan_picks([], {}, (True, 1))


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from picking import plan_picks


class HiddenPickingTests(unittest.TestCase):
    def test_unsorted_orders_and_multiple_locations(self):
        locations = {'d': (2, 2), 'c': (1, 3), 'b': (1, 2), 'a': (1, 1)}
        orders = [
            {'order_id': 'B', 'sku': 'd', 'quantity': 1},
            {'order_id': 'A', 'sku': 'c', 'quantity': 2},
            {'order_id': 'A', 'sku': 'a', 'quantity': 1},
            {'order_id': 'A', 'sku': 'b', 'quantity': 3},
        ]
        out = plan_picks(orders, locations, (1, 1))
        self.assertEqual([r['order_id'] for r in out], ['A', 'B'])
        self.assertEqual(out[0]['route'], ['a', 'b', 'c'])
        self.assertEqual(out[0]['distance'], 2)
        self.assertEqual(out[0]['total_qty'], 6)
        self.assertEqual(out[1]['distance'], 2)

    def test_same_location_counts_one_stop_and_route_tie(self):
        locs = {'b': (1, 1), 'a': (1, 1), 'c': (2, 2)}
        orders = [
            {'order_id': 'o', 'sku': 'c', 'quantity': 1},
            {'order_id': 'o', 'sku': 'b', 'quantity': 1},
            {'order_id': 'o', 'sku': 'a', 'quantity': 1},
        ]
        out = plan_picks(orders, locs, (1, 1))
        self.assertEqual(out[0]['route'], ['a', 'b', 'c'])
        self.assertEqual(out[0]['stops'], 2)
        self.assertEqual(out[0]['distance'], 2)

    def test_whitespace_and_bool_quantity(self):
        out = plan_picks(
            [{'order_id': ' o ', 'sku': ' s ', 'quantity': 2}],
            {' s ': (1, 1)}, (1, 1))
        self.assertEqual(out[0]['order_id'], 'o')
        self.assertEqual(out[0]['route'], ['s'])
        with self.assertRaises(ValueError):
            plan_picks([{'order_id': 'o', 'sku': 's', 'quantity': True}],
                       {'s': (1, 1)})

    def test_duplicate_normalized_locations_and_empty(self):
        with self.assertRaises(ValueError):
            plan_picks([], {'a': (1, 1), ' a ': (1, 2)})
        self.assertEqual(plan_picks([], {'a': (1, 1)}, (1, 1)), [])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 5, 'picking', 'Warehouse pick route planning',
        'A warehouse order system groups order lines by SKU location and computes deterministic pick routes.',
        contract, ref, ['plan_picks(orders, locations, start=(1, 1))'],
        'Warehouse pick route aggregation and Manhattan distance.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C-08 campus: prerequisite course planning
    # ------------------------------------------------------------------
    ref = r'''
import heapq
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def plan_courses(prerequisites, completed, target):
    if not isinstance(prerequisites, Mapping):
        raise ValueError('prerequisites must be a mapping')
    graph = {}
    for raw_course, raw_pre in prerequisites.items():
        course = _text(raw_course, 'course')
        if course in graph:
            raise ValueError('duplicate course after normalization')
        if not isinstance(raw_pre, (list, tuple, set, frozenset)):
            raise ValueError('prerequisites must be a collection')
        cleaned = []
        for item in raw_pre:
            cleaned.append(_text(item, 'prerequisite'))
        graph[course] = sorted(set(cleaned))
    for course, pres in graph.items():
        for p in pres:
            if p not in graph:
                raise ValueError('unknown prerequisite')
    target = _text(target, 'target')
    if target not in graph:
        raise ValueError('unknown target')
    if isinstance(completed, str):
        raise ValueError('completed must be an iterable of course names')
    done = set()
    for item in completed:
        name = _text(item, 'completed')
        if name not in graph:
            raise ValueError('unknown completed course')
        done.add(name)
    state = {}

    def visit(node):
        if state.get(node) == 1:
            raise ValueError('cycle in prerequisites')
        if state.get(node) == 2:
            return
        state[node] = 1
        for p in graph[node]:
            visit(p)
        state[node] = 2

    for c in graph:
        visit(c)
    needed = set()
    stack = [target]
    while stack:
        cur = stack.pop()
        if cur in done or cur in needed:
            continue
        needed.add(cur)
        for p in graph[cur]:
            if p not in done and p not in needed:
                stack.append(p)
    if not needed:
        return []
    dependents = {c: [] for c in needed}
    unmet = {}
    for c in needed:
        deps = [p for p in graph[c] if p in needed]
        unmet[c] = len(deps)
        for p in deps:
            dependents[p].append(c)
    heap = [c for c in needed if unmet[c] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        cur = heapq.heappop(heap)
        order.append(cur)
        for dep in dependents[cur]:
            unmet[dep] -= 1
            if unmet[dep] == 0:
                heapq.heappush(heap, dep)
    if len(order) != len(needed):
        raise ValueError('cycle in prerequisites')
    return order
'''
    contract = r'''
- `plan_courses(prerequisites, completed, target)` accepts a mapping from course names to prerequisite collections, an iterable of completed course names, and a target course name. Course names are stripped and must be non-empty. Extra keys/values are not relevant.
- `prerequisites` keys and all prerequisite names must be non-empty strings; each value must be a list, tuple, set or frozenset (bare strings are rejected) of course names. Duplicate prerequisite entries within a course are deduplicated. Every prerequisite must exist as a key in `prerequisites`. Normalized keys must be unique. Any unknown target/completed course, malformed value or duplicate normalized key raises `ValueError`.
- If the full prerequisite graph contains any cycle (even in a part not reachable from `target`), raise `ValueError`. `completed` may contain duplicates; each completed course must exist in `prerequisites`.
- Compute the transitive prerequisite closure of `target`, excluding already completed courses. Return a valid prerequisite-first ordering of those remaining courses using lexicographic tie-breaking: repeatedly take the lexicographically smallest remaining course whose unmet prerequisites are all already placed or completed. If `target` is already completed, return `[]`.
- Return a list of course name strings. Empty `prerequisites` is invalid because `target` must be a key.
'''
    visible = r'''
import unittest
from prereqs import plan_courses


class PrereqTests(unittest.TestCase):
    def test_chain_and_completed(self):
        pre = {'intro': [], 'algebra': ['intro'], 'calculus': ['algebra']}
        self.assertEqual(plan_courses(pre, [], 'calculus'),
                         ['intro', 'algebra', 'calculus'])
        self.assertEqual(plan_courses(pre, ['intro', 'algebra'], 'calculus'),
                         ['calculus'])
        self.assertEqual(plan_courses(pre, ['calculus'], 'calculus'), [])

    def test_lexicographic_tie_break(self):
        pre = {'a': [], 'b': [], 'c': ['a', 'b']}
        self.assertEqual(plan_courses(pre, [], 'c'), ['a', 'b', 'c'])
        pre2 = {'z': [], 'm': [], 'root': ['z', 'm']}
        self.assertEqual(plan_courses(pre2, [], 'root'), ['m', 'z', 'root'])

    def test_cycle_and_unknowns(self):
        with self.assertRaises(ValueError):
            plan_courses({'a': ['b'], 'b': ['a']}, [], 'a')
        with self.assertRaises(ValueError):
            plan_courses({'a': []}, [], 'missing')
        with self.assertRaises(ValueError):
            plan_courses({'a': ['missing']}, [], 'a')
        with self.assertRaises(ValueError):
            plan_courses({'a': 'not-a-list'}, [], 'a')


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from prereqs import plan_courses


class HiddenPrereqTests(unittest.TestCase):
    def test_unreachable_cycle_still_rejected(self):
        pre = {'a': [], 'x': ['y'], 'y': ['x']}
        with self.assertRaises(ValueError):
            plan_courses(pre, [], 'a')

    def test_duplicate_prereqs_and_whitespace(self):
        pre = {' intro ': [], 'calc': [' intro ', 'intro']}
        self.assertEqual(plan_courses(pre, [], ' calc '), ['intro', 'calc'])

    def test_unknown_completed_and_string_completed(self):
        with self.assertRaises(ValueError):
            plan_courses({'a': []}, ['b'], 'a')
        with self.assertRaises(ValueError):
            plan_courses({'a': []}, 'a', 'a')

    def test_completed_skips_intermediate_but_includes_dependents(self):
        pre = {'a': [], 'b': ['a'], 'c': ['b'], 'd': ['a']}
        self.assertEqual(plan_courses(pre, ['a'], 'c'), ['b', 'c'])
        self.assertEqual(plan_courses(pre, ['a'], 'd'), ['d'])

    def test_duplicate_normalized_keys(self):
        with self.assertRaises(ValueError):
            plan_courses({'a': [], ' a ': []}, [], 'a')


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 6, 'prereqs', 'Campus prerequisite course planning',
        'A campus advising tool plans the remaining courses needed for a target course using prerequisite ordering.',
        contract, ref, ['plan_courses(prerequisites, completed, target)'],
        'Prerequisite closure and lexicographic topological planning.',
        visible, hidden))

    # ------------------------------------------------------------------
    # C gradebook insurance: claims deductible and coinsurance
    # ------------------------------------------------------------------
    ref = r'''
import datetime
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _num(value, field, lo=None, strict_lo=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    if lo is not None:
        if strict_lo:
            if v <= lo:
                raise ValueError('invalid ' + field)
        elif v < lo:
            raise ValueError('invalid ' + field)
    return v


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def process_claims(claims, policies):
    if not isinstance(policies, Mapping):
        raise ValueError('policies must be a mapping')
    pol = {}
    for raw_id, raw_info in policies.items():
        pid = _text(raw_id, 'policy_id')
        if pid in pol:
            raise ValueError('duplicate policy_id after normalization')
        if not isinstance(raw_info, Mapping):
            raise ValueError('policy details must be mappings')
        try:
            ded = _num(raw_info['deductible'], 'deductible', 0.0)
            rate = _num(raw_info['coinsurance_rate'], 'coinsurance_rate', 0.0)
        except (KeyError, TypeError):
            raise ValueError('malformed policy')
        if rate > 1.0:
            raise ValueError('coinsurance_rate out of range')
        pol[pid] = {'deductible': ded, 'coinsurance_rate': rate}
    parsed = []
    seen = set()
    for rec in claims:
        if not isinstance(rec, Mapping):
            raise ValueError('claims must be mappings')
        try:
            cid = _text(rec['claim_id'], 'claim_id')
            pid = _text(rec['policy_id'], 'policy_id')
            day = _date(rec['date'], 'date')
            amount = _num(rec['amount'], 'amount', 0.0, True)
        except (KeyError, TypeError):
            raise ValueError('malformed claim')
        if cid in seen:
            raise ValueError('duplicate claim_id')
        seen.add(cid)
        if pid not in pol:
            raise ValueError('unknown policy')
        parsed.append({'claim_id': cid, 'policy_id': pid,
                       'date': day, 'amount': amount})
    groups = {}
    for c in parsed:
        key = (c['policy_id'], c['date'][:4])
        groups.setdefault(key, []).append(c)
    rows = []
    for key in groups:
        info = pol[key[0]]
        remaining = info['deductible']
        items = sorted(groups[key], key=lambda x: (x['date'], x['claim_id']))
        for c in items:
            ded_paid = min(remaining, c['amount'])
            remaining -= ded_paid
            eligible = c['amount'] - ded_paid
            insurer = round(eligible * (1.0 - info['coinsurance_rate']), 2)
            member = round(c['amount'] - insurer, 2)
            rows.append({
                'claim_id': c['claim_id'],
                'policy_id': c['policy_id'],
                'deductible_paid': round(ded_paid, 2),
                'insurer_pays': insurer,
                'member_pays': member,
            })
    rows.sort(key=lambda x: x['claim_id'])
    return rows
'''
    contract = r'''
- `process_claims(claims, policies)` accepts an iterable of claim mappings and a mapping `policies` from policy id to policy details. Strings are stripped and must be non-empty; normalized policy ids must be unique. Booleans are rejected for numeric fields. Any malformed input raises `ValueError` and no inputs are mutated.
- Each policy mapping requires `deductible` (finite number >= 0) and `coinsurance_rate` (finite number 0..1 inclusive). Each claim mapping requires `claim_id` (unique non-empty str), `policy_id` (must exist in `policies`), `date` (valid `YYYY-MM-DD`), and `amount` (finite number > 0). Extra keys are ignored.
- Process claims per policy and per calendar year (calendar year taken from `date[:4]`) independently; each policy-year starts with a fresh remaining deductible. Within a policy-year, sort claims by `date` ascending, then `claim_id` lexicographically ascending.
- For each claim in that order: `deductible_paid = min(remaining_deductible, amount)`; subtract it from the remaining deductible (not below 0); `eligible = amount - deductible_paid`; `insurer_pays = round(eligible * (1 - coinsurance_rate), 2)`; `member_pays = round(amount - insurer_pays, 2)`. Monetary outputs are computed with float arithmetic and rounded to 2 decimals with Python's `round()`.
- Return a list of dicts sorted by `claim_id`: `{"claim_id": str, "policy_id": str, "deductible_paid": float, "insurer_pays": float, "member_pays": float}`. Empty claims returns `[]` after validating `policies`.
'''
    visible = r'''
import unittest
from claims import process_claims


class ClaimsTests(unittest.TestCase):
    def test_deductible_then_coinsurance(self):
        policies = {'P1': {'deductible': 200, 'coinsurance_rate': 0.2}}
        claims = [
            {'claim_id': 'c2', 'policy_id': 'P1', 'date': '2026-02-01', 'amount': 150},
            {'claim_id': 'c1', 'policy_id': 'P1', 'date': '2026-01-01', 'amount': 300},
        ]
        out = process_claims(claims, policies)
        self.assertEqual(out, [
            {'claim_id': 'c1', 'policy_id': 'P1', 'deductible_paid': 200.0,
             'insurer_pays': 80.0, 'member_pays': 220.0},
            {'claim_id': 'c2', 'policy_id': 'P1', 'deductible_paid': 0.0,
             'insurer_pays': 120.0, 'member_pays': 30.0},
        ])

    def test_year_resets_deductible(self):
        policies = {'P': {'deductible': 100, 'coinsurance_rate': 0.5}}
        claims = [
            {'claim_id': 'a', 'policy_id': 'P', 'date': '2026-12-31', 'amount': 100},
            {'claim_id': 'b', 'policy_id': 'P', 'date': '2027-01-01', 'amount': 100},
        ]
        out = process_claims(claims, policies)
        self.assertEqual([r['deductible_paid'] for r in out], [100.0, 100.0])
        self.assertEqual([r['insurer_pays'] for r in out], [0.0, 0.0])

    def test_validation(self):
        policies = {'P': {'deductible': 100, 'coinsurance_rate': 0.5}}
        with self.assertRaises(ValueError):
            process_claims([
                {'claim_id': 'c', 'policy_id': 'X', 'date': '2026-01-01', 'amount': 10},
            ], policies)
        with self.assertRaises(ValueError):
            process_claims([], {'P': {'deductible': -1, 'coinsurance_rate': 0.5}})
        with self.assertRaises(ValueError):
            process_claims([
                {'claim_id': 'c', 'policy_id': 'P', 'date': '2026-01-01', 'amount': 0},
            ], policies)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from claims import process_claims


class HiddenClaimsTests(unittest.TestCase):
    def test_claim_below_deductible_then_remainder(self):
        policies = {'P': {'deductible': 500, 'coinsurance_rate': 0.1}}
        claims = [
            {'claim_id': 'a', 'policy_id': 'P', 'date': '2026-01-01', 'amount': 200},
            {'claim_id': 'b', 'policy_id': 'P', 'date': '2026-01-02', 'amount': 400},
        ]
        out = process_claims(claims, policies)
        self.assertEqual(out[0], {'claim_id': 'a', 'policy_id': 'P',
                                  'deductible_paid': 200.0, 'insurer_pays': 0.0,
                                  'member_pays': 200.0})
        self.assertEqual(out[1]['deductible_paid'], 300.0)
        self.assertEqual(out[1]['insurer_pays'], 90.0)
        self.assertEqual(out[1]['member_pays'], 310.0)

    def test_same_date_tie_uses_claim_id_for_deductible_order(self):
        policies = {'P': {'deductible': 100, 'coinsurance_rate': 0.0}}
        claims = [
            {'claim_id': 'z', 'policy_id': 'P', 'date': '2026-01-01', 'amount': 100},
            {'claim_id': 'a', 'policy_id': 'P', 'date': '2026-01-01', 'amount': 100},
        ]
        out = process_claims(claims, policies)
        by_id = {r['claim_id']: r for r in out}
        self.assertEqual(by_id['a']['deductible_paid'], 100.0)
        self.assertEqual(by_id['z']['deductible_paid'], 0.0)
        self.assertEqual(by_id['z']['insurer_pays'], 100.0)

    def test_rates_zero_and_one(self):
        policies = {
            'z': {'deductible': 0, 'coinsurance_rate': 0.0},
            'o': {'deductible': 0, 'coinsurance_rate': 1.0},
        }
        claims = [
            {'claim_id': 'a', 'policy_id': 'z', 'date': '2026-01-01', 'amount': 50},
            {'claim_id': 'b', 'policy_id': 'o', 'date': '2026-01-01', 'amount': 50},
        ]
        out = process_claims(claims, policies)
        self.assertEqual(out[0]['insurer_pays'], 50.0)
        self.assertEqual(out[1]['insurer_pays'], 0.0)

    def test_bool_and_duplicate_claim(self):
        policies = {'P': {'deductible': 0, 'coinsurance_rate': 0.5}}
        with self.assertRaises(ValueError):
            process_claims([{'claim_id': 'c', 'policy_id': 'P',
                             'date': '2026-01-01', 'amount': True}], policies)
        with self.assertRaises(ValueError):
            process_claims([
                {'claim_id': 'c', 'policy_id': 'P', 'date': '2026-01-01', 'amount': 10},
                {'claim_id': ' c ', 'policy_id': 'P', 'date': '2026-01-02', 'amount': 10},
            ], policies)
        with self.assertRaises(ValueError):
            process_claims([], {'P': {'deductible': True, 'coinsurance_rate': 0.5}})


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'C', 7, 'claims', 'Insurance claims deductible and coinsurance',
        'An insurance adjudication engine applies annual deductibles and coinsurance to claims per policy.',
        contract, ref, ['process_claims(claims, policies)'],
        'Per-policy annual deductible and coinsurance claim processing.',
        visible, hidden))

    return entries

# ============================================================================
# BANK D tasks (retail, pharmacy, archive, shipping, utility, assembly, academy, treasury)
# ============================================================================


def build_bank_d():
    entries = []

    # ------------------------------------------------------------------
    # D-02 retail: basket promotions
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    return value


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def price_basket(items, catalog, promotions):
    if not isinstance(catalog, Mapping):
        raise ValueError('catalog must be a mapping')
    prices = {}
    for raw_sku, raw_price in catalog.items():
        sku = _text(raw_sku, 'sku')
        if sku in prices:
            raise ValueError('duplicate sku after normalization')
        price = _num(raw_price, 'price')
        if price <= 0:
            raise ValueError('price must be positive')
        prices[sku] = price
    promo_by_sku = {}
    seen_codes = set()
    for rec in promotions:
        if not isinstance(rec, Mapping):
            raise ValueError('promotions must be mappings')
        try:
            code = _text(rec['code'], 'code')
            sku = _text(rec['sku'], 'sku')
            kind = _text(rec['kind'], 'kind')
            raw_val = rec['value']
        except (KeyError, TypeError):
            raise ValueError('malformed promotion')
        if code in seen_codes:
            raise ValueError('duplicate promo code')
        seen_codes.add(code)
        if sku not in prices:
            raise ValueError('promotion sku not in catalog')
        if kind == 'percent':
            val = _num(raw_val, 'value')
            if val <= 0 or val > 100:
                raise ValueError('percent value out of range')
        elif kind == 'bogo':
            val = _int(raw_val, 'value', 1)
        elif kind == 'fixed':
            val = _num(raw_val, 'value')
            if val <= 0:
                raise ValueError('fixed value must be positive')
        else:
            raise ValueError('unknown promo kind')
        promo_by_sku.setdefault(sku, []).append({
            'code': code, 'kind': kind, 'value': val})
    qty_by_sku = {}
    for rec in items:
        if not isinstance(rec, Mapping):
            raise ValueError('items must be mappings')
        try:
            sku = _text(rec['sku'], 'sku')
            qty = _int(rec['quantity'], 'quantity')
        except (KeyError, TypeError):
            raise ValueError('malformed item')
        if qty <= 0:
            raise ValueError('quantity must be positive')
        if sku not in prices:
            raise ValueError('unknown sku')
        qty_by_sku[sku] = qty_by_sku.get(sku, 0) + qty
    lines = []
    for sku in sorted(qty_by_sku):
        qty = qty_by_sku[sku]
        price = prices[sku]
        subtotal = round(price * qty, 2)
        best_discount = None
        best_code = None
        for promo in promo_by_sku.get(sku, []):
            if promo['kind'] == 'percent':
                disc = round(price * qty * promo['value'] / 100.0, 2)
            elif promo['kind'] == 'bogo':
                n = promo['value']
                free = (qty // (2 * n)) * n
                disc = round(price * free, 2)
            else:
                disc = round(min(promo['value'], price) * qty, 2)
            disc = min(disc, subtotal)
            if (best_discount is None or disc > best_discount or
                    (disc == best_discount and promo['code'] < best_code)):
                best_discount = disc
                best_code = promo['code']
        if best_discount is None:
            best_discount = 0.0
        line_total = round(subtotal - best_discount, 2)
        lines.append({
            'sku': sku,
            'qty': qty,
            'unit_price': round(price, 2),
            'line_subtotal': subtotal,
            'discount': best_discount,
            'code': best_code,
            'line_total': line_total,
        })
    subtotal_total = round(sum(l['line_subtotal'] for l in lines), 2)
    discount_total = round(sum(l['discount'] for l in lines), 2)
    total = round(sum(l['line_total'] for l in lines), 2)
    return {
        'lines': lines,
        'subtotal': subtotal_total,
        'discount_total': discount_total,
        'total': total,
    }
'''
    contract = r'''
- `price_basket(items, catalog, promotions)` accepts an iterable of item mappings, a mapping `catalog` from SKU to finite positive unit price, and an iterable of promotion mappings. Strings are stripped and must be non-empty; normalized catalog keys must be unique. Booleans are rejected for numeric and integer fields. Any malformed input raises `ValueError` and inputs are not mutated.
- Each item mapping requires `sku` (must exist in `catalog`) and `quantity` (int > 0). Lines with the same `sku` are merged by summing quantities. Extra keys are ignored.
- Each promotion mapping requires `code` (unique non-empty str), `sku` (must exist in `catalog`), `kind` in `{"percent", "bogo", "fixed"}`, and `value`:
  - `percent`: finite number > 0 and <= 100 (percentage off).
  - `bogo`: int (bool excluded) >= 1, meaning buy N get N free for group size `2N`.
  - `fixed`: finite number > 0, a per-unit discount capped at the unit price.
- Lines are processed in ascending SKU order. `line_subtotal = round(unit_price * qty, 2)`. Calculate each applicable promotion's discount:
  - percent: `round(unit_price * qty * value / 100.0, 2)`
  - bogo: `free = (qty // (2 * value)) * value`; `round(unit_price * free, 2)`
  - fixed: `round(min(value, unit_price) * qty, 2)`
  Cap every discount at `line_subtotal`. Choose the promotion giving the largest discount; break ties by lexicographically smallest `code`. If no promotion applies, discount is `0.0` and `code` is `None`. `line_total = round(line_subtotal - discount, 2)`.
- Return dict `{"lines": [...], "subtotal": float, "discount_total": float, "total": float}` where lines are sorted by SKU with `{"sku", "qty", "unit_price", "line_subtotal", "discount", "code", "line_total"}`, and totals are rounded sums of the line values to 2 decimals. Empty items returns zero totals and `lines: []` after validating catalog and promotions.
'''
    visible = r'''
import unittest
from promotions import price_basket


class PromotionTests(unittest.TestCase):
    def test_best_promotion_per_sku(self):
        catalog = {'A': 10, 'B': 4}
        promos = [
            {'code': 'P25', 'sku': 'A', 'kind': 'percent', 'value': 25},
            {'code': 'F2', 'sku': 'A', 'kind': 'fixed', 'value': 2},
            {'code': 'BOGO', 'sku': 'B', 'kind': 'bogo', 'value': 1},
            {'code': 'F15', 'sku': 'B', 'kind': 'fixed', 'value': 1.5},
        ]
        items = [
            {'sku': 'A', 'quantity': 1},
            {'sku': 'A', 'quantity': 1},
            {'sku': 'B', 'quantity': 3},
        ]
        out = price_basket(items, catalog, promos)
        self.assertEqual(out['lines'][0]['qty'], 2)
        self.assertEqual(out['lines'][0]['code'], 'P25')
        self.assertEqual(out['lines'][0]['discount'], 5.0)
        self.assertEqual(out['lines'][1]['code'], 'F15')
        self.assertEqual(out['lines'][1]['discount'], 4.5)
        self.assertEqual(out['subtotal'], 32.0)
        self.assertEqual(out['discount_total'], 9.5)
        self.assertEqual(out['total'], 22.5)

    def test_bogo_calculation(self):
        catalog = {'X': 3}
        promos = [{'code': 'B', 'sku': 'X', 'kind': 'bogo', 'value': 1}]
        out = price_basket([{'sku': 'X', 'quantity': 5}], catalog, promos)
        # 5 units: two groups of 2, 2 free -> 6 discount
        self.assertEqual(out['lines'][0]['discount'], 6.0)
        self.assertEqual(out['total'], 9.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            price_basket([{'sku': 'X', 'quantity': 1}], {'A': 2}, [])
        with self.assertRaises(ValueError):
            price_basket([{'sku': 'A', 'quantity': True}], {'A': 2}, [])
        with self.assertRaises(ValueError):
            price_basket([], {'A': 2}, [
                {'code': 'C', 'sku': 'A', 'kind': 'bogo', 'value': 1.5}])
        with self.assertRaises(ValueError):
            price_basket([], {'A': 2}, [
                {'code': 'C', 'sku': 'Z', 'kind': 'percent', 'value': 10}])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from promotions import price_basket


class HiddenPromotionTests(unittest.TestCase):
    def test_fixed_discount_capped_at_unit_price(self):
        out = price_basket(
            [{'sku': 'A', 'quantity': 2}], {'A': 5},
            [{'code': 'F', 'sku': 'A', 'kind': 'fixed', 'value': 8}])
        self.assertEqual(out['lines'][0]['discount'], 10.0)
        self.assertEqual(out['lines'][0]['line_total'], 0.0)
        self.assertEqual(out['total'], 0.0)

    def test_promotion_tie_lexicographic_code(self):
        promos = [
            {'code': 'Z', 'sku': 'A', 'kind': 'fixed', 'value': 1},
            {'code': 'A', 'sku': 'A', 'kind': 'percent', 'value': 20},
        ]
        out = price_basket([{'sku': 'A', 'quantity': 2}], {'A': 5}, promos)
        self.assertEqual(out['lines'][0]['discount'], 2.0)
        self.assertEqual(out['lines'][0]['code'], 'A')

    def test_no_promotions_and_percent_100(self):
        out = price_basket([{'sku': 'A', 'quantity': 1}], {'A': 2}, [])
        self.assertEqual(out['lines'][0]['code'], None)
        self.assertEqual(out['lines'][0]['discount'], 0.0)
        out2 = price_basket(
            [{'sku': 'A', 'quantity': 3}], {'A': 2},
            [{'code': 'ALL', 'sku': 'A', 'kind': 'percent', 'value': 100}])
        self.assertEqual(out2['lines'][0]['discount'], 6.0)
        self.assertEqual(out2['total'], 0.0)

    def test_bogo_even_and_odd_and_validation(self):
        promos = [{'code': 'B', 'sku': 'A', 'kind': 'bogo', 'value': 2}]
        # buy 2 get 2 free, qty 6 -> one group of 4, 2 free
        out = price_basket([{'sku': 'A', 'quantity': 6}], {'A': 10}, promos)
        self.assertEqual(out['lines'][0]['discount'], 20.0)
        with self.assertRaises(ValueError):
            price_basket([{'sku': 'A', 'quantity': 1}], {'A': 10}, [
                {'code': 'B', 'sku': 'A', 'kind': 'bogo', 'value': True}])
        with self.assertRaises(ValueError):
            price_basket([], {'A': 10}, [
                {'code': 'P', 'sku': 'A', 'kind': 'percent', 'value': 101}])
        with self.assertRaises(ValueError):
            price_basket([], {'A': 10}, [
                {'code': 'P', 'sku': 'A', 'kind': 'weird', 'value': 1}])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 0, 'promotions', 'Retail basket promotion pricing',
        'A retail pricing engine merges basket lines and applies the best catalog promotion per SKU.',
        contract, ref, ['price_basket(items, catalog, promotions)'],
        'Retail basket pricing with percent, bogo and fixed promotions.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-03 pharmacy: drug interaction alerts
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if value < lo or value > hi:
        raise ValueError('invalid ' + field)
    return value


def _positive(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError('invalid ' + field)
    return v


def audit_prescriptions(prescriptions, interactions):
    rx_list = []
    seen_rx = set()
    for rec in prescriptions:
        if not isinstance(rec, Mapping):
            raise ValueError('prescriptions must be mappings')
        try:
            rx_id = _text(rec['rx_id'], 'rx_id')
            patient = _text(rec['patient'], 'patient')
            drug = _text(rec['drug'], 'drug')
            _positive(rec['dose_mg'], 'dose_mg')
            _int(rec['days_supply'], 'days_supply', 1, 90)
            _int(rec['refills'], 'refills', 0, 11)
        except (KeyError, TypeError):
            raise ValueError('malformed prescription')
        if rx_id in seen_rx:
            raise ValueError('duplicate rx_id')
        seen_rx.add(rx_id)
        rx_list.append({'patient': patient, 'drug': drug})
    rules = []
    seen_pairs = set()
    for rec in interactions:
        if not isinstance(rec, Mapping):
            raise ValueError('interactions must be mappings')
        try:
            drugs = rec['drugs']
            severity = _text(rec['severity'], 'severity')
        except (KeyError, TypeError):
            raise ValueError('malformed interaction')
        if not isinstance(drugs, (list, tuple)) or len(drugs) != 2:
            raise ValueError('drugs must have two entries')
        a = _text(drugs[0], 'drug')
        b = _text(drugs[1], 'drug')
        if a == b:
            raise ValueError('interaction drugs must differ')
        if severity not in ('moderate', 'severe'):
            raise ValueError('invalid severity')
        pair = tuple(sorted((a, b)))
        if pair in seen_pairs:
            raise ValueError('duplicate interaction pair')
        seen_pairs.add(pair)
        rules.append({'pair': pair, 'severity': severity})
    patient_drugs = {}
    for item in rx_list:
        patient_drugs.setdefault(item['patient'], set()).add(item['drug'])
    alerts = []
    severe = 0
    moderate = 0
    for patient in sorted(patient_drugs):
        drugs = patient_drugs[patient]
        for rule in rules:
            a, b = rule['pair']
            if a in drugs and b in drugs:
                alerts.append({
                    'patient': patient,
                    'drugs': [a, b],
                    'severity': rule['severity'],
                })
                if rule['severity'] == 'severe':
                    severe += 1
                else:
                    moderate += 1
    rank = {'severe': 0, 'moderate': 1}
    alerts.sort(key=lambda x: (x['patient'], rank[x['severity']],
                               x['drugs'][0], x['drugs'][1]))
    return {
        'alerts': alerts,
        'summary': {
            'patients': len(patient_drugs),
            'prescriptions': len(rx_list),
            'severe': severe,
            'moderate': moderate,
        },
    }
'''
    contract = r'''
- `audit_prescriptions(prescriptions, interactions)` accepts an iterable of prescription mappings and an iterable of interaction-rule mappings. Strings are stripped and must be non-empty. Booleans are rejected for numeric/int fields. Any malformed input raises `ValueError` and inputs are not mutated.
- Each prescription mapping requires `rx_id` (unique non-empty str), `patient`, `drug`, `dose_mg` (finite number > 0), `days_supply` (int, bool excluded, 1..90), and `refills` (int, bool excluded, 0..11). Extra keys are ignored.
- Each interaction mapping requires `drugs` (list or tuple of exactly two distinct non-empty strings, not a bare string) and `severity` in `{"moderate", "severe"}`. The pair is unordered; duplicate pairs (even reversed) raise `ValueError`.
- For each patient, collect the distinct drugs prescribed across all their prescriptions. Emit one alert for every interaction rule whose two drugs are both present for that patient (multiple prescriptions of the same drug never duplicate an alert).
- Return dict `{"alerts": [...], "summary": {"patients": int, "prescriptions": int, "severe": int, "moderate": int}}`. Each alert is `{"patient": str, "drugs": [lexicographically sorted pair], "severity": str}`. Alerts are sorted by `patient`, then severity (`severe` before `moderate`), then drug pair lexicographically. `patients` counts distinct patients in the prescriptions, `prescriptions` counts valid prescription records, and `severe`/`moderate` count alerts by severity. Empty prescriptions returns empty alerts and zero summary counts after validating interactions.
'''
    visible = r'''
import unittest
from interactions import audit_prescriptions


class InteractionTests(unittest.TestCase):
    def test_alerts_and_summary(self):
        rx = [
            {'rx_id': 'r1', 'patient': 'p1', 'drug': 'A', 'dose_mg': 10,
             'days_supply': 30, 'refills': 1},
            {'rx_id': 'r2', 'patient': 'p1', 'drug': 'B', 'dose_mg': 5,
             'days_supply': 10, 'refills': 0},
            {'rx_id': 'r3', 'patient': 'p1', 'drug': 'A', 'dose_mg': 20,
             'days_supply': 30, 'refills': 0},
            {'rx_id': 'r4', 'patient': 'p2', 'drug': 'C', 'dose_mg': 1,
             'days_supply': 7, 'refills': 0},
        ]
        rules = [
            {'drugs': ['B', 'A'], 'severity': 'severe'},
            {'drugs': ['B', 'C'], 'severity': 'moderate'},
        ]
        out = audit_prescriptions(rx, rules)
        self.assertEqual(out['alerts'], [
            {'patient': 'p1', 'drugs': ['A', 'B'], 'severity': 'severe'},
        ])
        self.assertEqual(out['summary'], {
            'patients': 2, 'prescriptions': 4, 'severe': 1, 'moderate': 0,
        })

    def test_alert_sorting(self):
        rx = [
            {'rx_id': 'r1', 'patient': 'p', 'drug': 'C', 'dose_mg': 1,
             'days_supply': 1, 'refills': 0},
            {'rx_id': 'r2', 'patient': 'p', 'drug': 'D', 'dose_mg': 1,
             'days_supply': 1, 'refills': 0},
            {'rx_id': 'r3', 'patient': 'p', 'drug': 'A', 'dose_mg': 1,
             'days_supply': 1, 'refills': 0},
            {'rx_id': 'r4', 'patient': 'p', 'drug': 'B', 'dose_mg': 1,
             'days_supply': 1, 'refills': 0},
        ]
        rules = [
            {'drugs': ['A', 'B'], 'severity': 'moderate'},
            {'drugs': ['C', 'D'], 'severity': 'severe'},
            {'drugs': ['D', 'A'], 'severity': 'severe'},
        ]
        out = audit_prescriptions(rx, rules)
        self.assertEqual([(a['drugs'], a['severity']) for a in out['alerts']], [
            (['A', 'D'], 'severe'), (['C', 'D'], 'severe'),
            (['A', 'B'], 'moderate'),
        ])

    def test_validation(self):
        rx = [{'rx_id': 'r', 'patient': 'p', 'drug': 'A', 'dose_mg': 1,
               'days_supply': 1, 'refills': 0}]
        with self.assertRaises(ValueError):
            audit_prescriptions(rx, [{'drugs': ['A', 'A'], 'severity': 'severe'}])
        with self.assertRaises(ValueError):
            audit_prescriptions(rx, [
                {'drugs': ['A', 'B'], 'severity': 'severe'},
                {'drugs': ['B', 'A'], 'severity': 'moderate'},
            ])
        with self.assertRaises(ValueError):
            audit_prescriptions([
                {'rx_id': 'r', 'patient': 'p', 'drug': 'A', 'dose_mg': True,
                 'days_supply': 1, 'refills': 0},
            ], [])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from interactions import audit_prescriptions


class HiddenInteractionTests(unittest.TestCase):
    def test_multiple_patients_and_no_rule_match(self):
        rx = [
            {'rx_id': '1', 'patient': 'b', 'drug': 'X', 'dose_mg': 1,
             'days_supply': 5, 'refills': 0},
            {'rx_id': '2', 'patient': 'a', 'drug': 'X', 'dose_mg': 1,
             'days_supply': 5, 'refills': 0},
            {'rx_id': '3', 'patient': 'a', 'drug': 'Y', 'dose_mg': 1,
             'days_supply': 5, 'refills': 0},
        ]
        rules = [{'drugs': ['X', 'Y'], 'severity': 'moderate'}]
        out = audit_prescriptions(rx, rules)
        self.assertEqual(len(out['alerts']), 1)
        self.assertEqual(out['alerts'][0]['patient'], 'a')
        self.assertEqual(out['summary']['patients'], 2)
        self.assertEqual(out['summary']['moderate'], 1)

    def test_empty_prescriptions_with_rules(self):
        out = audit_prescriptions([], [
            {'drugs': ['A', 'B'], 'severity': 'severe'}])
        self.assertEqual(out, {
            'alerts': [],
            'summary': {'patients': 0, 'prescriptions': 0,
                        'severe': 0, 'moderate': 0},
        })

    def test_bool_and_invalid_fields(self):
        good = {'rx_id': 'r', 'patient': 'p', 'drug': 'A', 'dose_mg': 1,
                'days_supply': 1, 'refills': 0}
        with self.assertRaises(ValueError):
            audit_prescriptions([dict(good, refills=True)], [])
        with self.assertRaises(ValueError):
            audit_prescriptions([dict(good, days_supply=91)], [])
        with self.assertRaises(ValueError):
            audit_prescriptions([dict(good, dose_mg=0)], [])
        with self.assertRaises(ValueError):
            audit_prescriptions([], [{'drugs': 'AB', 'severity': 'severe'}])
        with self.assertRaises(ValueError):
            audit_prescriptions([], [{'drugs': ['A', 'B'], 'severity': 'mild'}])

    def test_duplicate_ids_and_input_not_mutated(self):
        good = {'rx_id': 'r', 'patient': 'p', 'drug': 'A', 'dose_mg': 1,
                'days_supply': 1, 'refills': 0}
        with self.assertRaises(ValueError):
            audit_prescriptions([good, dict(good)], [])
        rules = [{'drugs': ['A', 'B'], 'severity': 'severe'}]
        snapshot = [dict(r) for r in rules]
        audit_prescriptions([good], rules)
        self.assertEqual(rules, snapshot)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 1, 'interactions', 'Pharmacy drug interaction audit',
        'A pharmacy system audits prescriptions against pairwise drug interaction rules and reports alerts.',
        contract, ref, ['audit_prescriptions(prescriptions, interactions)'],
        'Patient drug interaction alerting and summary counts.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-04 archive: versioned document dedupe
    # ------------------------------------------------------------------
    ref = r'''
import datetime
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def _date(value, field):
    s = _text(value, field)
    if len(s) != 10 or s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ' + field)
    try:
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def latest_versions(documents):
    seen = set()
    by_doc = {}
    for rec in documents:
        if not isinstance(rec, Mapping):
            raise ValueError('documents must be mappings')
        try:
            doc_id = _text(rec['doc_id'], 'doc_id')
            version = _int(rec['version'], 'version')
            created = _date(rec['created'], 'created')
            checksum = _text(rec['checksum'], 'checksum')
        except (KeyError, TypeError):
            raise ValueError('malformed document')
        if version < 1:
            raise ValueError('version must be positive')
        key = (doc_id, version)
        if key in seen:
            raise ValueError('duplicate doc version')
        seen.add(key)
        by_doc.setdefault(doc_id, []).append({
            'version': version, 'created': created, 'checksum': checksum,
        })
    out = []
    for doc_id in sorted(by_doc):
        versions = sorted(by_doc[doc_id], key=lambda x: x['version'])
        for i in range(1, len(versions)):
            if versions[i]['created'] <= versions[i - 1]['created']:
                raise ValueError('created must increase with version')
        latest = versions[-1]
        out.append({
            'doc_id': doc_id,
            'version': latest['version'],
            'created': latest['created'],
            'checksum': latest['checksum'],
            'versions': [v['version'] for v in versions],
            'superseded': [v['version'] for v in versions[:-1]],
        })
    return out
'''
    contract = r'''
- `latest_versions(documents)` accepts an iterable of document mappings. Strings are stripped and must be non-empty where required. Any malformed record, invalid date, duplicate `(doc_id, version)` or version/date ordering violation raises `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each document mapping requires `doc_id` (non-empty str), `version` (int, bool excluded, >= 1), `created` (valid `YYYY-MM-DD`), and `checksum` (non-empty str).
- Duplicate `(doc_id, version)` pairs are always invalid. For each `doc_id`, when versions are sorted ascending, `created` dates must be strictly increasing with version; equal or decreasing dates raise `ValueError`.
- Return one dict per `doc_id` sorted by `doc_id`: `{"doc_id": str, "version": latest version, "created": latest created date string, "checksum": latest checksum, "versions": [all version ints sorted ascending], "superseded": [all versions except the latest, sorted ascending]}`. `latest` is the maximum version. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from versions import latest_versions


class VersionsTests(unittest.TestCase):
    def test_latest_and_superseded(self):
        docs = [
            {'doc_id': 'b', 'version': 1, 'created': '2026-01-01', 'checksum': 'h1'},
            {'doc_id': 'a', 'version': 2, 'created': '2026-02-01', 'checksum': 'a2'},
            {'doc_id': 'b', 'version': 2, 'created': '2026-02-01', 'checksum': 'h2'},
            {'doc_id': 'a', 'version': 1, 'created': '2026-01-01', 'checksum': 'a1'},
            {'doc_id': 'b', 'version': 3, 'created': '2026-03-01', 'checksum': 'h3'},
        ]
        out = latest_versions(docs)
        self.assertEqual(out[0], {
            'doc_id': 'a', 'version': 2, 'created': '2026-02-01',
            'checksum': 'a2', 'versions': [1, 2], 'superseded': [1],
        })
        self.assertEqual(out[1]['version'], 3)
        self.assertEqual(out[1]['versions'], [1, 2, 3])
        self.assertEqual(out[1]['superseded'], [1, 2])

    def test_chronology_violation(self):
        with self.assertRaises(ValueError):
            latest_versions([
                {'doc_id': 'd', 'version': 1, 'created': '2026-02-01', 'checksum': 'a'},
                {'doc_id': 'd', 'version': 2, 'created': '2026-02-01', 'checksum': 'b'},
            ])
        with self.assertRaises(ValueError):
            latest_versions([
                {'doc_id': 'd', 'version': 1, 'created': '2026-03-01', 'checksum': 'a'},
                {'doc_id': 'd', 'version': 2, 'created': '2026-02-01', 'checksum': 'b'},
            ])

    def test_validation(self):
        base = {'doc_id': 'd', 'version': 1, 'created': '2026-01-01', 'checksum': 'c'}
        with self.assertRaises(ValueError):
            latest_versions([base, dict(base)])
        with self.assertRaises(ValueError):
            latest_versions([dict(base, version=True)])
        with self.assertRaises(ValueError):
            latest_versions([dict(base, created='2026-02-30')])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from versions import latest_versions


class HiddenVersionsTests(unittest.TestCase):
    def test_single_version_and_sorting(self):
        docs = [
            {'doc_id': 'z', 'version': 1, 'created': '2026-01-01', 'checksum': 'z'},
            {'doc_id': 'a', 'version': 4, 'created': '2026-01-04', 'checksum': 'a'},
        ]
        out = latest_versions(docs)
        self.assertEqual([r['doc_id'] for r in out], ['a', 'z'])
        self.assertEqual(out[0]['superseded'], [])
        self.assertEqual(out[1]['superseded'], [])

    def test_unsorted_versions_and_whitespace(self):
        docs = [
            {'doc_id': ' d ', 'version': 3, 'created': '2026-01-03', 'checksum': ' c3 '},
            {'doc_id': 'd', 'version': 1, 'created': '2026-01-01', 'checksum': 'c1'},
            {'doc_id': 'd', 'version': 2, 'created': '2026-01-02', 'checksum': 'c2'},
        ]
        out = latest_versions(docs)
        self.assertEqual(out[0]['checksum'], 'c3')
        self.assertEqual(out[0]['versions'], [1, 2, 3])

    def test_boolean_and_zero_version(self):
        base = {'doc_id': 'd', 'version': 1, 'created': '2026-01-01', 'checksum': 'c'}
        with self.assertRaises(ValueError):
            latest_versions([dict(base, version=0)])
        with self.assertRaises(ValueError):
            latest_versions([dict(base, doc_id='')])
        with self.assertRaises(ValueError):
            latest_versions([dict(base, checksum=5)])

    def test_input_not_mutated(self):
        docs = [
            {'doc_id': 'd', 'version': 1, 'created': '2026-01-01', 'checksum': 'c'},
        ]
        snap = [dict(x) for x in docs]
        latest_versions(docs)
        self.assertEqual(docs, snap)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 2, 'versions', 'Archive document version dedupe',
        'A digital archive consolidates document versions and keeps the latest checksum with chronological validation.',
        contract, ref, ['latest_versions(documents)'],
        'Document version consolidation with chronology validation.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-05 shipping: tracking event state machine
    # ------------------------------------------------------------------
    ref = r'''
import datetime
import re
from collections.abc import Mapping


TS_RE = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$')
STATUSES = {
    'label_created', 'picked_up', 'in_transit',
    'out_for_delivery', 'delivered', 'exception',
}
TRANSITIONS = {
    'label_created': {'picked_up', 'exception'},
    'picked_up': {'in_transit', 'exception'},
    'in_transit': {'in_transit', 'out_for_delivery', 'delivered', 'exception'},
    'out_for_delivery': {'delivered', 'exception'},
    'exception': {'in_transit', 'delivered'},
    'delivered': set(),
}


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _timestamp(value, field):
    s = _text(value, field)
    if not TS_RE.match(s):
        raise ValueError('invalid ' + field)
    try:
        datetime.datetime.fromisoformat(s)
    except ValueError:
        raise ValueError('invalid ' + field)
    return s


def latest_status(events):
    seen = set()
    by_tracking = {}
    for rec in events:
        if not isinstance(rec, Mapping):
            raise ValueError('events must be mappings')
        try:
            tid = _text(rec['tracking_id'], 'tracking_id')
            ts = _timestamp(rec['timestamp'], 'timestamp')
            status = _text(rec['status'], 'status')
        except (KeyError, TypeError):
            raise ValueError('malformed event')
        if status not in STATUSES:
            raise ValueError('invalid status')
        if 'location' in rec and rec['location'] is not None:
            _text(rec['location'], 'location')
        key = (tid, ts)
        if key in seen:
            raise ValueError('duplicate tracking timestamp')
        seen.add(key)
        by_tracking.setdefault(tid, []).append({
            'timestamp': ts, 'status': status})
    out = []
    for tid in sorted(by_tracking):
        chain = sorted(by_tracking[tid], key=lambda x: x['timestamp'])
        if chain[0]['status'] != 'label_created':
            raise ValueError('first status must be label_created')
        for i in range(1, len(chain)):
            prev_status = chain[i - 1]['status']
            if chain[i]['status'] not in TRANSITIONS[prev_status]:
                raise ValueError('invalid status transition')
        exceptions = sum(1 for e in chain if e['status'] == 'exception')
        out.append({
            'tracking_id': tid,
            'status': chain[-1]['status'],
            'timestamp': chain[-1]['timestamp'],
            'events': len(chain),
            'exceptions': exceptions,
        })
    return out
'''
    contract = r'''
- `latest_status(events)` accepts an iterable of tracking-event mappings. Strings are stripped and must be non-empty; a `location`, if present and not `None`, must be a non-empty string. Extra keys are ignored and inputs are not mutated.
- Each event mapping requires `tracking_id` (non-empty str), `timestamp` (strictly `YYYY-MM-DDTHH:MM:SS`, valid calendar date and time), and `status` in `{"label_created", "picked_up", "in_transit", "out_for_delivery", "delivered", "exception"}`. Duplicate `(tracking_id, timestamp)` pairs or malformed events raise `ValueError`.
- Group events by `tracking_id` and sort by timestamp ascending. The first event's status must be `"label_created"`, else `ValueError`. Each subsequent event must follow an allowed transition from the previous status:
  - `label_created` -> `picked_up` or `exception`
  - `picked_up` -> `in_transit` or `exception`
  - `in_transit` -> `in_transit`, `out_for_delivery`, `delivered` or `exception`
  - `out_for_delivery` -> `delivered` or `exception`
  - `exception` -> `in_transit` or `delivered`
  - `delivered` -> no further events allowed
  Any disallowed transition raises `ValueError`.
- Return a list of dicts sorted by `tracking_id`: `{"tracking_id": str, "status": last event status, "timestamp": last event timestamp, "events": count int, "exceptions": number of exception events int}`. Empty input returns `[]`.
'''
    visible = r'''
import unittest
from tracking import latest_status


class TrackingTests(unittest.TestCase):
    def test_valid_progression_unsorted(self):
        events = [
            {'tracking_id': 'T1', 'timestamp': '2026-01-01T10:00:00', 'status': 'in_transit'},
            {'tracking_id': 'T1', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
            {'tracking_id': 'T1', 'timestamp': '2026-01-01T09:00:00', 'status': 'picked_up'},
            {'tracking_id': 'T1', 'timestamp': '2026-01-02T10:00:00', 'status': 'delivered'},
        ]
        out = latest_status(events)
        self.assertEqual(out, [{
            'tracking_id': 'T1', 'status': 'delivered',
            'timestamp': '2026-01-02T10:00:00', 'events': 4, 'exceptions': 0,
        }])

    def test_invalid_transition_and_start(self):
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T09:00:00', 'status': 'picked_up'},
            ])
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T09:00:00', 'status': 'delivered'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T10:00:00', 'status': 'in_transit'},
            ])

    def test_duplicate_timestamp_and_bad_timestamp(self):
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'exception'},
            ])
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01 08:00:00', 'status': 'label_created'},
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from tracking import latest_status


class HiddenTrackingTests(unittest.TestCase):
    def test_repeated_in_transit_and_exception_recovery(self):
        events = [
            {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T09:00:00', 'status': 'picked_up'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T10:00:00', 'status': 'in_transit'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T11:00:00', 'status': 'in_transit'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T12:00:00', 'status': 'exception'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T13:00:00', 'status': 'in_transit'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T14:00:00', 'status': 'delivered'},
        ]
        out = latest_status(events)
        self.assertEqual(out[0]['events'], 7)
        self.assertEqual(out[0]['exceptions'], 1)
        self.assertEqual(out[0]['status'], 'delivered')

    def test_multiple_tracking_ids_sorted(self):
        events = [
            {'tracking_id': 'b', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
            {'tracking_id': 'a', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
        ]
        out = latest_status(events)
        self.assertEqual([r['tracking_id'] for r in out], ['a', 'b'])

    def test_invalid_timestamp_unknown_status_location(self):
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-02-30T08:00:00', 'status': 'label_created'},
            ])
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'lost'},
            ])
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00',
                 'status': 'label_created', 'location': 5},
            ])

    def test_delivered_terminal_and_exception_to_delivered(self):
        with self.assertRaises(ValueError):
            latest_status([
                {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T09:00:00', 'status': 'exception'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T10:00:00', 'status': 'delivered'},
                {'tracking_id': 'T', 'timestamp': '2026-01-01T11:00:00', 'status': 'exception'},
            ])
        out = latest_status([
            {'tracking_id': 'T', 'timestamp': '2026-01-01T08:00:00', 'status': 'label_created'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T09:00:00', 'status': 'exception'},
            {'tracking_id': 'T', 'timestamp': '2026-01-01T10:00:00', 'status': 'delivered'},
        ])
        self.assertEqual(out[0]['status'], 'delivered')


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 3, 'tracking', 'Shipping tracking status state machine',
        'A shipping tracker validates chronological parcel scan events against a delivery status state machine.',
        contract, ref, ['latest_status(events)'],
        'Tracking event validation and latest status summary.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-06 utility: tiered billing
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def calculate_bills(accounts, tariffs):
    if not isinstance(tariffs, Mapping):
        raise ValueError('tariffs must be a mapping')
    plans = {}
    for raw_plan, raw_info in tariffs.items():
        plan = _text(raw_plan, 'plan')
        if plan in plans:
            raise ValueError('duplicate plan after normalization')
        if not isinstance(raw_info, Mapping):
            raise ValueError('tariff must be a mapping')
        try:
            raw_tiers = raw_info['tiers']
            fixed = _num(raw_info['fixed'], 'fixed')
            tax_rate = _num(raw_info['tax_rate'], 'tax_rate')
        except (KeyError, TypeError):
            raise ValueError('malformed tariff')
        if fixed < 0 or tax_rate < 0 or tax_rate > 1:
            raise ValueError('tariff value out of range')
        if not isinstance(raw_tiers, (list, tuple)) or not raw_tiers:
            raise ValueError('tiers must be a non-empty list')
        tiers = []
        prev_limit = 0.0
        for i, raw_tier in enumerate(raw_tiers):
            if not isinstance(raw_tier, Mapping):
                raise ValueError('tier must be a mapping')
            try:
                raw_limit = raw_tier['up_to']
                rate = _num(raw_tier['rate'], 'rate')
            except (KeyError, TypeError):
                raise ValueError('malformed tier')
            if rate < 0:
                raise ValueError('negative rate')
            is_last = (i == len(raw_tiers) - 1)
            if is_last:
                if raw_limit is not None:
                    raise ValueError('last tier up_to must be None')
                limit = None
            else:
                limit = _num(raw_limit, 'up_to')
                if limit <= 0 or limit <= prev_limit:
                    raise ValueError('tier limits must be strictly increasing')
                prev_limit = limit
            tiers.append({'limit': limit, 'rate': rate})
        plans[plan] = {'tiers': tiers, 'fixed': fixed, 'tax_rate': tax_rate}
    parsed = []
    seen = set()
    for rec in accounts:
        if not isinstance(rec, Mapping):
            raise ValueError('accounts must be mappings')
        try:
            account = _text(rec['account'], 'account')
            plan = _text(rec['plan'], 'plan')
            usage = _num(rec['usage'], 'usage')
            days = _int(rec['days'], 'days', 1, 31)
        except (KeyError, TypeError):
            raise ValueError('malformed account')
        if account in seen:
            raise ValueError('duplicate account')
        seen.add(account)
        if usage < 0:
            raise ValueError('usage must be non-negative')
        if plan not in plans:
            raise ValueError('unknown plan')
        parsed.append({'account': account, 'plan': plan,
                       'usage': usage, 'days': days})
    out = []
    for item in parsed:
        tariff = plans[item['plan']]
        usage = item['usage']
        prev = 0.0
        energy_raw = 0.0
        for tier in tariff['tiers']:
            limit = tier['limit']
            upper = usage if limit is None else min(usage, limit)
            units = max(0.0, upper - prev)
            energy_raw += units * tier['rate']
            if limit is not None:
                prev = limit
            else:
                break
        energy = round(energy_raw, 2)
        fixed_charge = round(tariff['fixed'] * item['days'] / 30.0, 2)
        tax = round((energy + fixed_charge) * tariff['tax_rate'], 2)
        total = round(energy + fixed_charge + tax, 2)
        out.append({
            'account': item['account'],
            'plan': item['plan'],
            'energy_charge': energy,
            'fixed_charge': fixed_charge,
            'tax': tax,
            'total': total,
        })
    out.sort(key=lambda r: r['account'])
    return out
'''
    contract = r'''
- `calculate_bills(accounts, tariffs)` accepts an iterable of account usage mappings and a mapping `tariffs` from plan id to plan details. Strings are stripped and must be non-empty; normalized plan keys must be unique. Booleans are rejected for numeric/int fields. Any malformed input raises `ValueError` and inputs are not mutated.
- Each tariff mapping requires `tiers` (non-empty list/tuple of mappings), `fixed` (finite number >= 0) and `tax_rate` (finite number 0..1 inclusive). Each tier mapping requires `up_to` and `rate` (finite number >= 0). All tiers except the last must have `up_to` as a finite number > 0, strictly increasing across tiers; the last tier must have `up_to` equal to `None`. `up_to` is a cumulative upper bound in usage units.
- Each account mapping requires `account` (unique non-empty str), `plan` (must exist in `tariffs`), `usage` (finite number >= 0) and `days` (int, bool excluded, 1..31). Extra keys are ignored.
- Energy charge: walk tiers in order; tier units are the amount of `usage` falling between the previous cumulative limit (starting at 0) and this tier's limit (or `usage` for the unbounded last tier); multiply by `rate` and sum. `energy_charge = round(raw_sum, 2)`.
- `fixed_charge = round(fixed * days / 30.0, 2)`. `tax = round((energy_charge + fixed_charge) * tax_rate, 2)` using the rounded charges. `total = round(energy_charge + fixed_charge + tax, 2)`.
- Return a list of dicts sorted by `account`: `{"account": str, "plan": str, "energy_charge": float, "fixed_charge": float, "tax": float, "total": float}`. Empty accounts returns `[]` after validating `tariffs`.
'''
    visible = r'''
import unittest
from billing import calculate_bills


class BillingTests(unittest.TestCase):
    def test_tiered_energy_prorated_fixed_and_tax(self):
        tariffs = {
            'P': {
                'tiers': [
                    {'up_to': 100, 'rate': 0.1},
                    {'up_to': 300, 'rate': 0.2},
                    {'up_to': None, 'rate': 0.3},
                ],
                'fixed': 30,
                'tax_rate': 0.1,
            },
        }
        accounts = [
            {'account': 'a', 'plan': 'P', 'usage': 350, 'days': 15},
            {'account': 'b', 'plan': 'P', 'usage': 100, 'days': 30},
        ]
        out = calculate_bills(accounts, tariffs)
        self.assertEqual(out[0], {
            'account': 'a', 'plan': 'P', 'energy_charge': 65.0,
            'fixed_charge': 15.0, 'tax': 8.0, 'total': 88.0,
        })
        self.assertEqual(out[1], {
            'account': 'b', 'plan': 'P', 'energy_charge': 10.0,
            'fixed_charge': 30.0, 'tax': 4.0, 'total': 44.0,
        })

    def test_validation(self):
        tariffs = {'P': {'tiers': [{'up_to': None, 'rate': 1}],
                         'fixed': 0, 'tax_rate': 0}}
        with self.assertRaises(ValueError):
            calculate_bills([{'account': 'a', 'plan': 'X', 'usage': 1, 'days': 1}], tariffs)
        with self.assertRaises(ValueError):
            calculate_bills([], {'P': {
                'tiers': [{'up_to': 10, 'rate': 1}], 'fixed': 0, 'tax_rate': 0}})
        with self.assertRaises(ValueError):
            calculate_bills([], {'P': {
                'tiers': [{'up_to': 100, 'rate': 1}, {'up_to': 100, 'rate': 2},
                          {'up_to': None, 'rate': 3}],
                'fixed': 0, 'tax_rate': 0}})


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from billing import calculate_bills


class HiddenBillingTests(unittest.TestCase):
    def test_zero_usage_and_boundary(self):
        tariffs = {
            'P': {
                'tiers': [{'up_to': 10, 'rate': 2}, {'up_to': None, 'rate': 5}],
                'fixed': 30, 'tax_rate': 0,
            },
        }
        accounts = [
            {'account': 'z', 'plan': 'P', 'usage': 0, 'days': 1},
            {'account': 'a', 'plan': 'P', 'usage': 10, 'days': 30},
            {'account': 'm', 'plan': 'P', 'usage': 10.5, 'days': 30},
        ]
        out = calculate_bills(accounts, tariffs)
        self.assertEqual([r['account'] for r in out], ['a', 'm', 'z'])
        self.assertEqual(out[0]['energy_charge'], 20.0)
        self.assertEqual(out[1]['energy_charge'], 22.5)
        self.assertEqual(out[2]['energy_charge'], 0.0)
        self.assertEqual(out[2]['fixed_charge'], 1.0)
        self.assertEqual(out[2]['total'], 1.0)

    def test_tax_one_and_zero_rate(self):
        tariffs = {
            'T': {'tiers': [{'up_to': None, 'rate': 0}],
                  'fixed': 10, 'tax_rate': 1},
        }
        out = calculate_bills(
            [{'account': 'a', 'plan': 'T', 'usage': 100, 'days': 30}], tariffs)
        self.assertEqual(out[0]['energy_charge'], 0.0)
        self.assertEqual(out[0]['fixed_charge'], 10.0)
        self.assertEqual(out[0]['tax'], 10.0)
        self.assertEqual(out[0]['total'], 20.0)

    def test_duplicate_account_and_bool_usage(self):
        tariffs = {'P': {'tiers': [{'up_to': None, 'rate': 1}],
                         'fixed': 0, 'tax_rate': 0}}
        with self.assertRaises(ValueError):
            calculate_bills([
                {'account': 'a', 'plan': 'P', 'usage': 1, 'days': 1},
                {'account': ' a ', 'plan': 'P', 'usage': 2, 'days': 1},
            ], tariffs)
        with self.assertRaises(ValueError):
            calculate_bills(
                [{'account': 'a', 'plan': 'P', 'usage': True, 'days': 1}], tariffs)
        with self.assertRaises(ValueError):
            calculate_bills(
                [{'account': 'a', 'plan': 'P', 'usage': -1, 'days': 1}], tariffs)

    def test_malformed_tiers_and_rates(self):
        with self.assertRaises(ValueError):
            calculate_bills([], {'P': {
                'tiers': [{'up_to': None, 'rate': 1}, {'up_to': 10, 'rate': 2}],
                'fixed': 0, 'tax_rate': 0}})
        with self.assertRaises(ValueError):
            calculate_bills([], {'P': {
                'tiers': [{'up_to': 10, 'rate': 1}, {'up_to': None, 'rate': 2}],
                'fixed': 0, 'tax_rate': 1.1}})
        with self.assertRaises(ValueError):
            calculate_bills([], {'P': {
                'tiers': [{'up_to': None, 'rate': -1}],
                'fixed': 0, 'tax_rate': 0}})


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 4, 'billing', 'Utility tiered billing with proration',
        'A utility billing engine computes tiered energy charges, prorated fixed fees and tax per account.',
        contract, ref, ['calculate_bills(accounts, tariffs)'],
        'Tiered utility billing with prorated fixed charge and tax.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-07 assembly: Pareto defect analysis
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def pareto_defects(defects, total_units=None):
    if total_units is not None:
        total_units = _int(total_units, 'total_units')
        if total_units < 0:
            raise ValueError('total_units must be non-negative')
    by_code = {}
    total_defects = 0
    for rec in defects:
        if not isinstance(rec, Mapping):
            raise ValueError('defects must be mappings')
        try:
            station = _text(rec['station'], 'station')
            code = _text(rec['code'], 'code')
            count = _int(rec['count'], 'count')
        except (KeyError, TypeError):
            raise ValueError('malformed defect')
        if count <= 0:
            raise ValueError('count must be positive')
        total_defects += count
        bucket = by_code.setdefault(code, {'count': 0, 'stations': set()})
        bucket['count'] += count
        bucket['stations'].add(station)
    if total_units is None:
        total_units = total_defects
    elif total_units < total_defects:
        raise ValueError('total_units smaller than total defects')
    entries = sorted(by_code.items(), key=lambda kv: (-kv[1]['count'], kv[0]))
    items = []
    cumulative = 0
    for code, info in entries:
        cumulative += info['count']
        if total_units > 0:
            share = round(info['count'] / total_units * 100.0, 2)
            cum_pct = round(cumulative / total_units * 100.0, 2)
        else:
            share = 0.0
            cum_pct = 0.0
        items.append({
            'code': code,
            'count': info['count'],
            'stations': sorted(info['stations']),
            'share_pct': share,
            'cumulative_pct': cum_pct,
        })
    return {
        'total_defects': total_defects,
        'total_units': total_units,
        'items': items,
    }
'''
    contract = r'''
- `pareto_defects(defects, total_units=None)` accepts an iterable of defect mappings and optional int `total_units` (bool excluded) >= 0. Strings are stripped and must be non-empty. Any malformed input or `total_units < sum(defect counts)` raises `ValueError`. Inputs are not mutated.
- Each defect mapping requires `station`, `code` (non-empty strings) and `count` (int, bool excluded, > 0). Extra keys are ignored. Counts are aggregated by `code`; duplicate `(station, code)` records simply add to the code total, and the set of stations for a code is deduplicated and sorted lexicographically.
- `total_defects` is the sum of all input counts. If `total_units` is `None`, use `total_defects`; otherwise validate it is an int >= `total_defects`. Empty defects with `total_units=None` gives `total_units=0`; with an explicit `total_units` that value is preserved.
- Order codes by total count descending, breaking ties by `code` lexicographically ascending. For each code compute:
  - `share_pct = round(count / total_units * 100, 2)`
  - `cumulative_pct = round(cumulative_count / total_units * 100, 2)` where `cumulative_count` includes the current and all earlier codes.
  If `total_units == 0`, both percentages are `0.0`.
- Return dict `{"total_defects": int, "total_units": int, "items": [{"code": str, "count": int, "stations": [sorted strs], "share_pct": float, "cumulative_pct": float}, ...]}`. Empty defects returns `items: []`.
'''
    visible = r'''
import unittest
from quality import pareto_defects


class ParetoTests(unittest.TestCase):
    def test_aggregation_and_ordering(self):
        defects = [
            {'station': 's1', 'code': 'A', 'count': 3},
            {'station': 's2', 'code': 'A', 'count': 2},
            {'station': 's1', 'code': 'B', 'count': 4},
        ]
        out = pareto_defects(defects, 100)
        self.assertEqual(out['total_defects'], 9)
        self.assertEqual(out['total_units'], 100)
        self.assertEqual(out['items'][0], {
            'code': 'A', 'count': 5, 'stations': ['s1', 's2'],
            'share_pct': 5.0, 'cumulative_pct': 5.0,
        })
        self.assertEqual(out['items'][1]['code'], 'B')
        self.assertEqual(out['items'][1]['cumulative_pct'], 9.0)

    def test_tie_uses_code_and_default_total(self):
        defects = [
            {'station': 's', 'code': 'Z', 'count': 2},
            {'station': 's', 'code': 'A', 'count': 2},
        ]
        out = pareto_defects(defects)
        self.assertEqual([i['code'] for i in out['items']], ['A', 'Z'])
        self.assertEqual(out['total_units'], 4)
        self.assertEqual(out['items'][0]['share_pct'], 50.0)
        self.assertEqual(out['items'][1]['cumulative_pct'], 100.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            pareto_defects([{'station': 's', 'code': 'A', 'count': 5}], 4)
        with self.assertRaises(ValueError):
            pareto_defects([{'station': 's', 'code': 'A', 'count': True}], None)
        with self.assertRaises(ValueError):
            pareto_defects([{'station': ' ', 'code': 'A', 'count': 1}], None)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from quality import pareto_defects


class HiddenParetoTests(unittest.TestCase):
    def test_duplicate_station_code_sums(self):
        defects = [
            {'station': 's', 'code': 'A', 'count': 2},
            {'station': 's', 'code': 'A', 'count': 3},
        ]
        out = pareto_defects(defects)
        self.assertEqual(out['items'][0]['count'], 5)
        self.assertEqual(out['items'][0]['stations'], ['s'])

    def test_rounding_and_cumulative_with_provided_units(self):
        defects = [
            {'station': 's', 'code': 'A', 'count': 1},
            {'station': 's', 'code': 'B', 'count': 2},
        ]
        out = pareto_defects(defects, 3)
        self.assertEqual(out['items'][0]['code'], 'B')
        self.assertEqual(out['items'][0]['share_pct'], 66.67)
        self.assertEqual(out['items'][1]['cumulative_pct'], 100.0)
        out2 = pareto_defects(defects, 7)
        self.assertEqual(out2['items'][0]['share_pct'], round(2 / 7 * 100, 2))
        self.assertEqual(out2['items'][1]['cumulative_pct'], round(3 / 7 * 100, 2))

    def test_empty_with_and_without_total_units(self):
        self.assertEqual(pareto_defects([]), {
            'total_defects': 0, 'total_units': 0, 'items': [],
        })
        self.assertEqual(pareto_defects([], 10), {
            'total_defects': 0, 'total_units': 10, 'items': [],
        })

    def test_bool_total_and_negative_total_and_zero_count(self):
        with self.assertRaises(ValueError):
            pareto_defects([], True)
        with self.assertRaises(ValueError):
            pareto_defects([], -1)
        with self.assertRaises(ValueError):
            pareto_defects([{'station': 's', 'code': 'A', 'count': 0}], None)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 5, 'quality', 'Assembly Pareto defect analysis',
        'An assembly quality dashboard aggregates defect codes by station and builds a Pareto summary.',
        contract, ref, ['pareto_defects(defects, total_units=None)'],
        'Pareto defect aggregation with shares and cumulative percentages.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D-08 academy: waitlist seat assignment
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def assign_seats(applications, capacities):
    if not isinstance(capacities, Mapping):
        raise ValueError('capacities must be a mapping')
    caps = {}
    for raw_course, raw_cap in capacities.items():
        course = _text(raw_course, 'course')
        if course in caps:
            raise ValueError('duplicate course after normalization')
        caps[course] = _int(raw_cap, 'capacity', 0, None)
    parsed = []
    seen = set()
    for rec in applications:
        if not isinstance(rec, Mapping):
            raise ValueError('applications must be mappings')
        try:
            app_id = _text(rec['app_id'], 'app_id')
            course = _text(rec['course'], 'course')
            priority = _int(rec['priority'], 'priority', 0, 10)
            submitted = _int(rec['submitted'], 'submitted', 0, None)
        except (KeyError, TypeError):
            raise ValueError('malformed application')
        if app_id in seen:
            raise ValueError('duplicate app_id')
        seen.add(app_id)
        if course not in caps:
            raise ValueError('unknown course')
        parsed.append({'app_id': app_id, 'course': course,
                       'priority': priority, 'submitted': submitted})
    by_course = {}
    for app in parsed:
        by_course.setdefault(app['course'], []).append(app)
    rows = {}
    for course, apps in by_course.items():
        apps.sort(key=lambda a: (-a['priority'], a['submitted'], a['app_id']))
        for idx, app in enumerate(apps):
            if idx < caps[course]:
                status = 'enrolled'
                position = None
            else:
                status = 'waitlisted'
                position = idx - caps[course] + 1
            rows[app['app_id']] = {
                'app_id': app['app_id'],
                'course': course,
                'status': status,
                'position': position,
            }
    return [rows[app_id] for app_id in sorted(rows)]
'''
    contract = r'''
- `assign_seats(applications, capacities)` accepts an iterable of application mappings and a mapping `capacities` from course name to int capacity >= 0 (bool excluded). Strings are stripped and must be non-empty; normalized course keys must be unique. Booleans are rejected for integer fields. Any malformed input raises `ValueError` and inputs are not mutated.
- Each application mapping requires `app_id` (unique non-empty str), `course` (must exist in `capacities`), `priority` (int, bool excluded, 0..10) and `submitted` (int, bool excluded, >= 0). Extra keys are ignored.
- For each course, sort its applications by priority descending, then `submitted` ascending, then `app_id` lexicographically ascending. The first `capacity` applications for that course are `"enrolled"` with `position` `None`; the rest are `"waitlisted"` with consecutive 1-based positions in that sorted order.
- Return a list of dicts sorted by `app_id`: `{"app_id": str, "course": str, "status": "enrolled" or "waitlisted", "position": int or None}`. Empty applications returns `[]` after validating `capacities`.
'''
    visible = r'''
import unittest
from waitlist import assign_seats


class WaitlistTests(unittest.TestCase):
    def test_allocation_and_waitlist_positions(self):
        capacities = {'math': 2, 'art': 0}
        apps = [
            {'app_id': 'a1', 'course': 'math', 'priority': 5, 'submitted': 10},
            {'app_id': 'a2', 'course': 'math', 'priority': 7, 'submitted': 5},
            {'app_id': 'a3', 'course': 'math', 'priority': 7, 'submitted': 6},
            {'app_id': 'a4', 'course': 'math', 'priority': 1, 'submitted': 0},
            {'app_id': 'a5', 'course': 'art', 'priority': 10, 'submitted': 0},
        ]
        out = assign_seats(apps, capacities)
        by_id = {r['app_id']: r for r in out}
        self.assertEqual(by_id['a2'], {'app_id': 'a2', 'course': 'math',
                                       'status': 'enrolled', 'position': None})
        self.assertEqual(by_id['a3']['status'], 'enrolled')
        self.assertEqual(by_id['a1']['position'], 1)
        self.assertEqual(by_id['a4']['position'], 2)
        self.assertEqual(by_id['a5']['status'], 'waitlisted')
        self.assertEqual(by_id['a5']['position'], 1)
        self.assertEqual([r['app_id'] for r in out], ['a1', 'a2', 'a3', 'a4', 'a5'])

    def test_validation(self):
        with self.assertRaises(ValueError):
            assign_seats([{'app_id': 'a', 'course': 'X', 'priority': 1, 'submitted': 0}],
                         {'math': 1})
        with self.assertRaises(ValueError):
            assign_seats([{'app_id': 'a', 'course': 'm', 'priority': 11, 'submitted': 0}],
                         {'m': 1})
        with self.assertRaises(ValueError):
            assign_seats([], {'m': -1})


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from waitlist import assign_seats


class HiddenWaitlistTests(unittest.TestCase):
    def test_tie_breaks_by_submitted_then_app_id(self):
        caps = {'c': 1}
        apps = [
            {'app_id': 'z', 'course': 'c', 'priority': 5, 'submitted': 1},
            {'app_id': 'a', 'course': 'c', 'priority': 5, 'submitted': 2},
            {'app_id': 'm', 'course': 'c', 'priority': 5, 'submitted': 1},
        ]
        out = assign_seats(apps, caps)
        by_id = {r['app_id']: r for r in out}
        self.assertEqual(by_id['m']['status'], 'enrolled')
        self.assertEqual(by_id['z']['position'], 1)
        self.assertEqual(by_id['a']['position'], 2)

    def test_priority_outweighs_submitted(self):
        caps = {'c': 1}
        apps = [
            {'app_id': 'early', 'course': 'c', 'priority': 1, 'submitted': 0},
            {'app_id': 'late', 'course': 'c', 'priority': 2, 'submitted': 99},
        ]
        by_id = {r['app_id']: r for r in assign_seats(apps, caps)}
        self.assertEqual(by_id['late']['status'], 'enrolled')
        self.assertEqual(by_id['early']['position'], 1)

    def test_bool_submitted_and_duplicate_app(self):
        caps = {'c': 1}
        with self.assertRaises(ValueError):
            assign_seats([{'app_id': 'a', 'course': 'c', 'priority': 1,
                           'submitted': True}], caps)
        with self.assertRaises(ValueError):
            assign_seats([
                {'app_id': 'a', 'course': 'c', 'priority': 1, 'submitted': 0},
                {'app_id': ' a ', 'course': 'c', 'priority': 2, 'submitted': 0},
            ], caps)

    def test_input_not_mutated(self):
        caps = {'c': 1}
        apps = [
            {'app_id': 'b', 'course': 'c', 'priority': 1, 'submitted': 0},
            {'app_id': 'a', 'course': 'c', 'priority': 2, 'submitted': 0},
        ]
        snap = [dict(a) for a in apps]
        assign_seats(apps, caps)
        self.assertEqual(apps, snap)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 6, 'waitlist', 'Academy course waitlist assignment',
        'An academy registrar assigns seats and waitlist positions per course by priority and submission order.',
        contract, ref, ['assign_seats(applications, capacities)'],
        'Course seat allocation with priority waitlist ordering.',
        visible, hidden))

    # ------------------------------------------------------------------
    # D gradebook treasury: loan amortization schedule
    # ------------------------------------------------------------------
    ref = r'''
import math


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def _int(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    return value


def amortize(principal, annual_rate, months, extra=0):
    principal = _num(principal, 'principal')
    annual_rate = _num(annual_rate, 'annual_rate')
    months = _int(months, 'months')
    extra = _num(extra, 'extra')
    if principal <= 0:
        raise ValueError('principal must be positive')
    if annual_rate < 0 or annual_rate > 1:
        raise ValueError('annual_rate out of range')
    if months < 1 or months > 600:
        raise ValueError('months out of range')
    if extra < 0:
        raise ValueError('extra must be non-negative')
    r = annual_rate / 12.0
    if r == 0:
        base = round(principal / months, 2)
    else:
        growth = (1.0 + r) ** months
        base = round(principal * r * growth / (growth - 1.0), 2)
    balance = principal
    rows = []
    for month in range(1, months + 1):
        if balance <= 0:
            break
        interest = round(balance * r, 2)
        principal_part = round(base - interest + extra, 2)
        if principal_part < 0:
            principal_part = 0.0
        if principal_part >= balance:
            principal_part = round(balance, 2)
            payment = round(principal_part + interest, 2)
            balance = 0.0
        else:
            payment = round(principal_part + interest, 2)
            balance = round(balance - principal_part, 2)
        if month == months and balance > 0:
            principal_part = round(principal_part + balance, 2)
            payment = round(principal_part + interest, 2)
            balance = 0.0
        rows.append({
            'month': month,
            'payment': payment,
            'interest': interest,
            'principal': principal_part,
            'balance': balance,
        })
    return rows
'''
    contract = r'''
- `amortize(principal, annual_rate, months, extra=0)` computes a monthly amortization schedule. All numeric inputs reject booleans; all numbers must be finite. `principal` > 0, `annual_rate` 0..1 inclusive (decimal annual rate, e.g. 0.06), `months` int 1..600, `extra` >= 0; otherwise `ValueError`.
- Monthly rate `r = annual_rate / 12`. Base payment:
  - If `r == 0`: `base = round(principal / months, 2)`.
  - Else: `base = round(principal * r * (1 + r)**months / ((1 + r)**months - 1), 2)`.
- Starting `balance = float(principal)`, process months 1, 2, ... (at most `months` rows):
  - `interest = round(balance * r, 2)`.
  - `principal_part = round(base - interest + extra, 2)` (if negative, use 0.0).
  - If `principal_part >= balance`, set `principal_part = round(balance, 2)`, `payment = round(principal_part + interest, 2)`, `balance = 0.0`.
  - Otherwise `payment = round(principal_part + interest, 2)`, `balance = round(balance - principal_part, 2)`.
  - On the final allowed month (`month == months`), if `balance > 0` after the normal payment step, add that remaining balance to `principal_part` (`principal_part = round(principal_part + balance, 2)`), recompute `payment = round(principal_part + interest, 2)`, and set `balance = 0.0`.
  - If the balance reaches 0 earlier (e.g. due to `extra`), stop and return fewer rows.
- Each row is `{"month": int, "payment": float, "interest": float, "principal": float, "balance": float}` with all monetary values rounded to 2 decimals. Return the list of rows in month order. Before the first month, validate all parameters.
'''
    visible = r'''
import unittest
from amortization import amortize


class AmortizationTests(unittest.TestCase):
    def test_zero_interest(self):
        rows = amortize(1200, 0, 12)
        self.assertEqual(len(rows), 12)
        self.assertEqual(rows[0], {
            'month': 1, 'payment': 100.0, 'interest': 0.0,
            'principal': 100.0, 'balance': 1100.0,
        })
        self.assertEqual(rows[-1]['balance'], 0.0)

    def test_interest_loan_properties(self):
        rows = amortize(10000, 0.06, 12)
        self.assertEqual(len(rows), 12)
        self.assertEqual(rows[-1]['balance'], 0.0)
        self.assertAlmostEqual(sum(r['principal'] for r in rows), 10000.0, places=2)
        self.assertEqual(rows[0]['interest'], round(10000 * 0.06 / 12, 2))

    def test_extra_pays_off_early(self):
        rows = amortize(1000, 0, 10, extra=200)
        self.assertLess(len(rows), 10)
        self.assertEqual(rows[-1]['balance'], 0.0)
        self.assertAlmostEqual(sum(r['principal'] for r in rows), 1000.0, places=2)

    def test_validation(self):
        with self.assertRaises(ValueError):
            amortize(1000, 0.05, 0)
        with self.assertRaises(ValueError):
            amortize(1000, 1.2, 12)
        with self.assertRaises(ValueError):
            amortize(-5, 0.05, 12)
        with self.assertRaises(ValueError):
            amortize(1000, 0.05, True)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from amortization import amortize


class HiddenAmortizationTests(unittest.TestCase):
    def test_final_month_adjustment_with_rounding(self):
        rows = amortize(100, 0.12, 6)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[-1]['month'], 6)
        self.assertEqual(rows[-1]['balance'], 0.0)
        self.assertAlmostEqual(sum(r['principal'] for r in rows), 100.0, places=2)
        for row in rows:
            self.assertEqual(row['payment'], round(row['principal'] + row['interest'], 2))
            self.assertEqual(row['interest'], round(rows[row['month'] - 2]['balance'] * 0.01, 2)
                             if row['month'] > 1 else round(100 * 0.01, 2))

    def test_one_month_and_extra_zero(self):
        rows = amortize(500, 0.05, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['interest'], round(500 * 0.05 / 12, 2))
        self.assertEqual(rows[0]['payment'], round(500 + rows[0]['interest'], 2))
        self.assertEqual(rows[0]['balance'], 0.0)
        self.assertEqual(amortize(100, 0.05, 12)[-1]['balance'], 0.0)

    def test_bool_extra_and_extra_negative(self):
        with self.assertRaises(ValueError):
            amortize(100, 0.05, 12, extra=True)
        with self.assertRaises(ValueError):
            amortize(100, 0.05, 12, extra=-1)

    def test_months_limit_and_interest_rounding(self):
        rows = amortize(1000, 0.03, 24, extra=10)
        self.assertLessEqual(len(rows), 24)
        self.assertEqual(rows[-1]['balance'], 0.0)
        for row in rows:
            self.assertEqual(row['payment'], round(row['principal'] + row['interest'], 2))
            self.assertGreaterEqual(row['interest'], 0.0)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'D', 7, 'amortization', 'Treasury loan amortization schedule',
        'A treasury planning tool projects monthly loan amortization with interest, extra payments and rounding adjustments.',
        contract, ref, ['amortize(principal, annual_rate, months, extra=0)'],
        'Monthly loan amortization schedule with rounding and extra payments.',
        visible, hidden))

    return entries

# ============================================================================
# BANK E tasks (warehouse, laboratory, catalog, courier, microgrid, production, university, credit)
# ============================================================================


def build_bank_e():
    entries = []

    # ------------------------------------------------------------------
    # E-02 warehouse: cycle count reconciliation
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    return value


def reconcile_counts(records, tolerance=0):
    tolerance = _int(tolerance, 'tolerance', 0)
    seen = set()
    items = []
    for rec in records:
        if not isinstance(rec, Mapping):
            raise ValueError('records must be mappings')
        try:
            sku = _text(rec['sku'], 'sku')
            location = _text(rec['location'], 'location')
            expected = _int(rec['expected'], 'expected', 0)
            counted = _int(rec['counted'], 'counted', 0)
        except (KeyError, TypeError):
            raise ValueError('malformed count record')
        key = (sku, location)
        if key in seen:
            raise ValueError('duplicate sku/location')
        seen.add(key)
        variance = counted - expected
        if abs(variance) <= tolerance:
            status = 'ok'
        elif variance > 0:
            status = 'over'
        else:
            status = 'short'
        items.append({
            'sku': sku,
            'location': location,
            'expected': expected,
            'counted': counted,
            'variance': variance,
            'status': status,
        })
    items.sort(key=lambda r: (r['sku'], r['location']))
    summary = {
        'ok': 0, 'over': 0, 'short': 0,
        'net_variance': 0, 'total_shortage': 0, 'total_overage': 0,
    }
    for item in items:
        summary[item['status']] += 1
        summary['net_variance'] += item['variance']
        if item['status'] == 'short':
            summary['total_shortage'] += -item['variance']
        elif item['status'] == 'over':
            summary['total_overage'] += item['variance']
    return {'items': items, 'summary': summary}
'''
    contract = r'''
- `reconcile_counts(records, tolerance=0)` accepts an iterable of count records and an int `tolerance` >= 0 (bool excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each record mapping requires `sku`, `location` (non-empty strings), `expected` and `counted` (ints, bool excluded, >= 0). Duplicate normalized `(sku, location)` pairs or malformed records raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- For each record `variance = counted - expected`. Status is `"ok"` when `abs(variance) <= tolerance`, `"over"` when `variance > tolerance`, and `"short"` when `variance < -tolerance`.
- Return dict `{"items": [...], "summary": {...}}`:
  - `items` sorted by `(sku, location)` with `{"sku", "location", "expected", "counted", "variance", "status"}`.
  - `summary` has `ok`, `over`, `short` (counts by status), `net_variance` (sum of all variances), `total_shortage` (sum of `-variance` for `short` items only), `total_overage` (sum of `variance` for `over` items only).
- Empty records returns empty `items` and all-zero summary after validating `tolerance`.
'''
    visible = r'''
import unittest
from counts import reconcile_counts


class CountsTests(unittest.TestCase):
    def test_statuses_and_summary(self):
        records = [
            {'sku': 'A', 'location': 'L1', 'expected': 10, 'counted': 10},
            {'sku': 'B', 'location': 'L1', 'expected': 5, 'counted': 7},
            {'sku': 'C', 'location': 'L2', 'expected': 8, 'counted': 6},
        ]
        out = reconcile_counts(records)
        self.assertEqual(out['items'][0]['status'], 'ok')
        self.assertEqual(out['items'][1]['status'], 'over')
        self.assertEqual(out['items'][2]['status'], 'short')
        self.assertEqual(out['summary'], {
            'ok': 1, 'over': 1, 'short': 1,
            'net_variance': 0, 'total_shortage': 2, 'total_overage': 2,
        })

    def test_tolerance_absorbs_variance(self):
        records = [
            {'sku': 'B', 'location': 'L', 'expected': 5, 'counted': 7},
            {'sku': 'C', 'location': 'L', 'expected': 8, 'counted': 6},
        ]
        out = reconcile_counts(records, 2)
        self.assertEqual([i['status'] for i in out['items']], ['ok', 'ok'])
        self.assertEqual(out['summary']['net_variance'], 0)
        self.assertEqual(out['summary']['total_shortage'], 0)
        self.assertEqual(out['summary']['total_overage'], 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            reconcile_counts([
                {'sku': 'A', 'location': 'L', 'expected': 1, 'counted': 1},
                {'sku': ' A ', 'location': 'L', 'expected': 1, 'counted': 1},
            ])
        with self.assertRaises(ValueError):
            reconcile_counts([
                {'sku': 'A', 'location': 'L', 'expected': -1, 'counted': 0},
            ])
        with self.assertRaises(ValueError):
            reconcile_counts([], True)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from counts import reconcile_counts


class HiddenCountsTests(unittest.TestCase):
    def test_tolerance_boundary_and_ok_variance_in_net(self):
        records = [
            {'sku': 'A', 'location': 'L', 'expected': 10, 'counted': 12},
            {'sku': 'B', 'location': 'L', 'expected': 10, 'counted': 13},
        ]
        out = reconcile_counts(records, 2)
        by_sku = {i['sku']: i for i in out['items']}
        self.assertEqual(by_sku['A']['status'], 'ok')
        self.assertEqual(by_sku['B']['status'], 'over')
        self.assertEqual(out['summary']['net_variance'], 5)
        self.assertEqual(out['summary']['total_overage'], 3)

    def test_sorting_and_bool_counts(self):
        records = [
            {'sku': 'B', 'location': 'L1', 'expected': 1, 'counted': 1},
            {'sku': 'A', 'location': 'L2', 'expected': 1, 'counted': 1},
            {'sku': 'A', 'location': 'L1', 'expected': 1, 'counted': 1},
        ]
        out = reconcile_counts(records)
        self.assertEqual([(i['sku'], i['location']) for i in out['items']],
                         [('A', 'L1'), ('A', 'L2'), ('B', 'L1')])
        with self.assertRaises(ValueError):
            reconcile_counts([
                {'sku': 'A', 'location': 'L', 'expected': True, 'counted': 1},
            ])
        with self.assertRaises(ValueError):
            reconcile_counts([], -1)

    def test_empty_and_whitespace(self):
        self.assertEqual(reconcile_counts([]), {
            'items': [],
            'summary': {'ok': 0, 'over': 0, 'short': 0,
                        'net_variance': 0, 'total_shortage': 0,
                        'total_overage': 0},
        })
        out = reconcile_counts([
            {'sku': ' A ', 'location': ' L ', 'expected': 2, 'counted': 1},
        ])
        self.assertEqual(out['items'][0]['sku'], 'A')
        self.assertEqual(out['items'][0]['variance'], -1)
        self.assertEqual(out['items'][0]['status'], 'short')

    def test_input_not_mutated(self):
        records = [{'sku': 'A', 'location': 'L', 'expected': 1, 'counted': 2}]
        snap = [dict(r) for r in records]
        reconcile_counts(records)
        self.assertEqual(records, snap)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 0, 'counts', 'Warehouse cycle count reconciliation',
        'A warehouse cycle-count tool compares expected and counted stock and summarizes shortages and overages.',
        contract, ref, ['reconcile_counts(records, tolerance=0)'],
        'Warehouse cycle count variance and summary reconciliation.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-03 laboratory: serial dilution plan
    # ------------------------------------------------------------------
    ref = r'''
import math


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def _int(value, field, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if value < lo or value > hi:
        raise ValueError('invalid ' + field)
    return value


def serial_dilution(stock, factor, steps, final_volume_ml):
    stock = _num(stock, 'stock')
    factor = _num(factor, 'factor')
    steps = _int(steps, 'steps', 1, 20)
    final_volume_ml = _num(final_volume_ml, 'final_volume_ml')
    if stock <= 0:
        raise ValueError('stock must be positive')
    if factor <= 1:
        raise ValueError('factor must be greater than 1')
    if final_volume_ml <= 0:
        raise ValueError('final_volume_ml must be positive')
    transfer = round(final_volume_ml / factor, 3)
    diluent = round(final_volume_ml - transfer, 3)
    out = []
    for step in range(1, steps + 1):
        out.append({
            'step': step,
            'concentration': round(stock / (factor ** step), 4),
            'transfer_ml': transfer,
            'diluent_ml': diluent,
        })
    return out
'''
    contract = r'''
- `serial_dilution(stock, factor, steps, final_volume_ml)` returns a deterministic serial dilution plan. All numeric inputs reject booleans and must be finite. `stock` > 0, `factor` > 1, `steps` int 1..20, `final_volume_ml` > 0; otherwise `ValueError`.
- For each step index `i` from 1 through `steps` inclusive, emit one dict with:
  - `step`: `i` (int)
  - `concentration`: `round(stock / (factor ** i), 4)` (4 decimal places, raw formula not chained rounding)
  - `transfer_ml`: `round(final_volume_ml / factor, 3)` (same for every step)
  - `diluent_ml`: `round(final_volume_ml - transfer_ml, 3)` where `transfer_ml` is the already-rounded transfer volume
- Return the list in ascending step order. Validate all parameters before producing rows.
'''
    visible = r'''
import unittest
from dilution import serial_dilution


class DilutionTests(unittest.TestCase):
    def test_tenfold_series(self):
        rows = serial_dilution(100, 10, 3, 10)
        self.assertEqual(rows, [
            {'step': 1, 'concentration': 10.0, 'transfer_ml': 1.0, 'diluent_ml': 9.0},
            {'step': 2, 'concentration': 1.0, 'transfer_ml': 1.0, 'diluent_ml': 9.0},
            {'step': 3, 'concentration': 0.1, 'transfer_ml': 1.0, 'diluent_ml': 9.0},
        ])

    def test_validation(self):
        with self.assertRaises(ValueError):
            serial_dilution(100, 1, 3, 10)
        with self.assertRaises(ValueError):
            serial_dilution(100, 2, 21, 10)
        with self.assertRaises(ValueError):
            serial_dilution(0, 2, 3, 10)
        with self.assertRaises(ValueError):
            serial_dilution(100, 2, True, 10)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from dilution import serial_dilution


class HiddenDilutionTests(unittest.TestCase):
    def test_non_integer_factor_and_rounding(self):
        rows = serial_dilution(10, 2.5, 2, 5)
        self.assertEqual(rows[0]['concentration'], round(10 / 2.5, 4))
        self.assertEqual(rows[1]['concentration'], round(10 / 6.25, 4))
        transfer = round(5 / 2.5, 3)
        self.assertEqual(rows[0]['transfer_ml'], transfer)
        self.assertEqual(rows[0]['diluent_ml'], round(5 - transfer, 3))

    def test_boundary_steps_and_volume_conservation(self):
        rows = serial_dilution(1, 3, 1, 10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['step'], 1)
        self.assertEqual(round(rows[0]['transfer_ml'] + rows[0]['diluent_ml'], 3), 10.0)
        rows20 = serial_dilution(1, 2, 20, 10)
        self.assertEqual(len(rows20), 20)
        self.assertEqual(rows20[-1]['step'], 20)

    def test_bool_and_range_validation(self):
        with self.assertRaises(ValueError):
            serial_dilution(True, 2, 1, 10)
        with self.assertRaises(ValueError):
            serial_dilution(10, 2, 1, 0)
        with self.assertRaises(ValueError):
            serial_dilution(10, 2, 0, 10)
        with self.assertRaises(ValueError):
            serial_dilution(10, 2, 1, True)

    def test_factor_just_above_one(self):
        rows = serial_dilution(100, 1.1, 2, 10)
        self.assertEqual(rows[0]['concentration'], round(100 / 1.1, 4))
        self.assertEqual(rows[1]['concentration'], round(100 / 1.21, 4))


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 1, 'dilution', 'Laboratory serial dilution plan',
        'A laboratory protocol builder computes concentration and transfer volumes for a serial dilution series.',
        contract, ref, ['serial_dilution(stock, factor, steps, final_volume_ml)'],
        'Serial dilution concentration and transfer volume plan.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-04 catalog: product inverted index
    # ------------------------------------------------------------------
    ref = r'''
import re
from collections.abc import Mapping

TOKEN_RE = re.compile(r'[a-z0-9]+')


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def build_index(products, stopwords=()):
    if isinstance(stopwords, str):
        raise ValueError('stopwords must be an iterable of strings')
    stop = set()
    for word in stopwords:
        stop.add(_text(word, 'stopword').lower())
    postings = {}
    seen_ids = set()
    for rec in products:
        if not isinstance(rec, Mapping):
            raise ValueError('products must be mappings')
        try:
            pid = _text(rec['id'], 'id')
            title = _text(rec['title'], 'title')
        except (KeyError, TypeError):
            raise ValueError('malformed product')
        if pid in seen_ids:
            raise ValueError('duplicate product id')
        seen_ids.add(pid)
        raw_tags = rec.get('tags', [])
        if not isinstance(raw_tags, (list, tuple)):
            raise ValueError('tags must be a list or tuple')
        tags = []
        for tag in raw_tags:
            tags.append(_text(tag, 'tag'))
        texts = [title] + tags
        tokens = set()
        for text in texts:
            for token in TOKEN_RE.findall(text.lower()):
                if token not in stop:
                    tokens.add(token)
        for token in tokens:
            postings.setdefault(token, set()).add(pid)
    return {token: sorted(postings[token]) for token in sorted(postings)}
'''
    contract = r'''
- `build_index(products, stopwords=())` accepts an iterable of product mappings and an iterable of stopword strings (a bare string is rejected). Stopwords are stripped, lowercased and must be non-empty; non-string stopwords raise `ValueError`. Inputs are not mutated.
- Each product mapping requires `id` (unique non-empty str) and `title` (non-empty str), and optional `tags` (missing means empty; if present must be a list/tuple of non-empty strings). Extra keys are ignored. Strings are stripped and normalized identifiers must be unique.
- Build the searchable text from the product `title` and every tag. Tokenize each text by lowercasing and extracting all maximal ASCII alphanumeric runs matching `[a-z0-9]+`. Exclude tokens present in the normalized stopword set. Deduplicate tokens within a product.
- Return a dict mapping each token (keys in sorted order) to the sorted list of product ids containing that token. Empty products returns `{}` after validating `stopwords`.
'''
    visible = r'''
import unittest
from catalog_index import build_index


class CatalogIndexTests(unittest.TestCase):
    def test_tokens_case_punctuation_and_stopwords(self):
        products = [
            {'id': 'p1', 'title': 'Red Apple!', 'tags': ['Fruit', 'fresh']},
            {'id': 'p2', 'title': 'Green apple'},
        ]
        out = build_index(products, ['green'])
        self.assertEqual(out, {
            'apple': ['p1', 'p2'],
            'fresh': ['p1'],
            'fruit': ['p1'],
            'red': ['p1'],
        })

    def test_dedupes_tokens_within_product(self):
        products = [
            {'id': 'p', 'title': 'tea tea', 'tags': ['Tea', 'teapot']},
        ]
        out = build_index(products)
        self.assertEqual(out['tea'], ['p'])
        self.assertEqual(out['teapot'], ['p'])

    def test_validation(self):
        with self.assertRaises(ValueError):
            build_index([
                {'id': 'p', 'title': 'a'},
                {'id': ' p ', 'title': 'b'},
            ])
        with self.assertRaises(ValueError):
            build_index([{'id': 'p', 'title': 'a', 'tags': 'not-a-list'}])
        with self.assertRaises(ValueError):
            build_index([], 'stop')


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from catalog_index import build_index


class HiddenCatalogIndexTests(unittest.TestCase):
    def test_sorted_keys_and_ids_and_numeric_tokens(self):
        products = [
            {'id': 'z', 'title': 'Model 2026'},
            {'id': 'a', 'title': '2026 model'},
        ]
        out = build_index(products)
        self.assertEqual(list(out.keys()), ['2026', 'model'])
        self.assertEqual(out['2026'], ['a', 'z'])
        self.assertEqual(out['model'], ['a', 'z'])

    def test_whitespace_stopwords_and_empty_tags(self):
        products = [
            {'id': ' p ', 'title': 'The Blue Box', 'tags': []},
        ]
        out = build_index(products, [' THE '])
        self.assertEqual(out, {'blue': ['p'], 'box': ['p']})

    def test_tag_validation_and_empty_product_fields(self):
        with self.assertRaises(ValueError):
            build_index([{'id': 'p', 'title': 'a', 'tags': ['ok', ' ']}])
        with self.assertRaises(ValueError):
            build_index([{'id': 'p', 'title': 5}])
        with self.assertRaises(ValueError):
            build_index([], ['valid', 5])
        self.assertEqual(build_index([]), {})

    def test_input_not_mutated(self):
        products = [
            {'id': 'p', 'title': 'A B', 'tags': ['C']},
        ]
        snap = [dict(p, tags=list(p.get('tags', []))) for p in products]
        build_index(products)
        self.assertEqual(products, snap)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 2, 'catalog_index', 'Catalog product search index',
        'A catalog search builder tokenizes product titles and tags into an inverted index with stopwords.',
        contract, ref, ['build_index(products, stopwords=())'],
        'Inverted token index for catalog products with stopword filtering.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-05 courier: route time window planning
    # ------------------------------------------------------------------
    ref = r'''
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    return value


def plan_route(stops, start_minute=0):
    start_minute = _int(start_minute, 'start_minute', 0)
    seen = set()
    parsed = []
    for rec in stops:
        if not isinstance(rec, Mapping):
            raise ValueError('stops must be mappings')
        try:
            stop_id = _text(rec['stop_id'], 'stop_id')
            travel_min = _int(rec['travel_min'], 'travel_min', 0)
            service_min = _int(rec['service_min'], 'service_min', 0)
            window_start = _int(rec['window_start'], 'window_start', 0)
            window_end = _int(rec['window_end'], 'window_end', 0)
        except (KeyError, TypeError):
            raise ValueError('malformed stop')
        if stop_id in seen:
            raise ValueError('duplicate stop_id')
        seen.add(stop_id)
        if window_end < window_start:
            raise ValueError('window_end before window_start')
        parsed.append({
            'stop_id': stop_id,
            'travel_min': travel_min,
            'service_min': service_min,
            'window_start': window_start,
            'window_end': window_end,
        })
    current = start_minute
    total_wait = 0
    total_late = 0
    rows = []
    for stop in parsed:
        arrival = current + stop['travel_min']
        if arrival < stop['window_start']:
            wait = stop['window_start'] - arrival
            service_start = stop['window_start']
        else:
            wait = 0
            service_start = arrival
        late = max(0, arrival - stop['window_end'])
        departure = service_start + stop['service_min']
        current = departure
        total_wait += wait
        total_late += late
        rows.append({
            'stop_id': stop['stop_id'],
            'arrival': arrival,
            'service_start': service_start,
            'departure': departure,
            'wait': wait,
            'late': late,
        })
    return {
        'stops': rows,
        'finish': current,
        'total_wait': total_wait,
        'total_late': total_late,
    }
'''
    contract = r'''
- `plan_route(stops, start_minute=0)` accepts an iterable of stop mappings in route order and an int `start_minute` >= 0 (bool excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each stop mapping requires `stop_id` (unique non-empty str), `travel_min` (int, bool excluded, >= 0), `service_min` (int, bool excluded, >= 0), `window_start` (int, bool excluded, >= 0) and `window_end` (int, bool excluded, >= `window_start`). Malformed stops raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- Process stops strictly in input order. Starting `current = start_minute`, for each stop:
  - `arrival = current + travel_min`.
  - If `arrival < window_start`, `wait = window_start - arrival` and `service_start = window_start`; otherwise `wait = 0` and `service_start = arrival`.
  - `late = max(0, arrival - window_end)`.
  - `departure = service_start + service_min`, then `current = departure`.
- Return dict `{"stops": [...], "finish": int, "total_wait": int, "total_late": int}` where each stop row is `{"stop_id": str, "arrival": int, "service_start": int, "departure": int, "wait": int, "late": int}`. `finish` is the final departure (or `start_minute` if empty), and totals sum the stop waits and lateness. Empty stops returns empty rows and zero totals after validating `start_minute`.
'''
    visible = r'''
import unittest
from routes import plan_route


class RoutesTests(unittest.TestCase):
    def test_wait_and_late(self):
        stops = [
            {'stop_id': 'A', 'travel_min': 10, 'service_min': 5,
             'window_start': 20, 'window_end': 30},
            {'stop_id': 'B', 'travel_min': 10, 'service_min': 5,
             'window_start': 0, 'window_end': 30},
        ]
        out = plan_route(stops, 0)
        self.assertEqual(out['stops'][0], {
            'stop_id': 'A', 'arrival': 10, 'service_start': 20,
            'departure': 25, 'wait': 10, 'late': 0,
        })
        self.assertEqual(out['stops'][1], {
            'stop_id': 'B', 'arrival': 35, 'service_start': 35,
            'departure': 40, 'wait': 0, 'late': 5,
        })
        self.assertEqual(out['finish'], 40)
        self.assertEqual(out['total_wait'], 10)
        self.assertEqual(out['total_late'], 5)

    def test_empty_and_validation(self):
        self.assertEqual(plan_route([], 15), {
            'stops': [], 'finish': 15, 'total_wait': 0, 'total_late': 0,
        })
        with self.assertRaises(ValueError):
            plan_route([
                {'stop_id': 'A', 'travel_min': 0, 'service_min': 0,
                 'window_start': 10, 'window_end': 5},
            ])
        with self.assertRaises(ValueError):
            plan_route([
                {'stop_id': 'A', 'travel_min': 0, 'service_min': 0,
                 'window_start': 0, 'window_end': 1},
                {'stop_id': ' A ', 'travel_min': 0, 'service_min': 0,
                 'window_start': 0, 'window_end': 1},
            ])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from routes import plan_route


class HiddenRoutesTests(unittest.TestCase):
    def test_window_boundary_equality(self):
        stops = [
            {'stop_id': 'A', 'travel_min': 10, 'service_min': 0,
             'window_start': 10, 'window_end': 10},
            {'stop_id': 'B', 'travel_min': 5, 'service_min': 0,
             'window_start': 0, 'window_end': 15},
        ]
        out = plan_route(stops, 0)
        self.assertEqual(out['stops'][0]['wait'], 0)
        self.assertEqual(out['stops'][0]['late'], 0)
        self.assertEqual(out['stops'][1]['late'], 0)
        self.assertEqual(out['total_late'], 0)

    def test_input_order_preserved_not_sorted(self):
        stops = [
            {'stop_id': 'z', 'travel_min': 1, 'service_min': 2,
             'window_start': 0, 'window_end': 100},
            {'stop_id': 'a', 'travel_min': 1, 'service_min': 2,
             'window_start': 0, 'window_end': 100},
        ]
        out = plan_route(stops, 0)
        self.assertEqual([s['stop_id'] for s in out['stops']], ['z', 'a'])
        self.assertEqual(out['finish'], 6)

    def test_late_still_adds_service_time(self):
        stops = [
            {'stop_id': 'A', 'travel_min': 0, 'service_min': 6,
             'window_start': 0, 'window_end': 5},
        ]
        out = plan_route(stops, 10)
        self.assertEqual(out['stops'][0]['late'], 5)
        self.assertEqual(out['stops'][0]['departure'], 16)

    def test_bool_and_negative_fields(self):
        good = {'stop_id': 'A', 'travel_min': 0, 'service_min': 0,
                'window_start': 0, 'window_end': 0}
        with self.assertRaises(ValueError):
            plan_route([dict(good, travel_min=True)])
        with self.assertRaises(ValueError):
            plan_route([dict(good, service_min=-1)])
        with self.assertRaises(ValueError):
            plan_route([], -1)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 3, 'routes', 'Courier route time-window planning',
        'A courier route planner simulates travel, waiting, service and lateness against delivery windows.',
        contract, ref, ['plan_route(stops, start_minute=0)'],
        'Sequential courier route timing with windows and lateness.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-06 microgrid: battery dispatch simulation
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _num(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError('invalid ' + field)
    return v


def simulate_dispatch(intervals, battery):
    if not isinstance(battery, Mapping):
        raise ValueError('battery must be a mapping')
    try:
        capacity = _num(battery['capacity'], 'capacity')
        initial = _num(battery['initial'], 'initial')
        efficiency = _num(battery['efficiency'], 'efficiency')
    except (KeyError, TypeError):
        raise ValueError('malformed battery')
    if capacity <= 0:
        raise ValueError('capacity must be positive')
    if initial < 0 or initial > capacity:
        raise ValueError('initial out of range')
    if efficiency <= 0 or efficiency > 1:
        raise ValueError('efficiency out of range')
    parsed = []
    for rec in intervals:
        if not isinstance(rec, Mapping):
            raise ValueError('intervals must be mappings')
        try:
            load = _num(rec['load'], 'load')
            generation = _num(rec['generation'], 'generation')
        except (KeyError, TypeError):
            raise ValueError('malformed interval')
        if load < 0 or generation < 0:
            raise ValueError('negative load or generation')
        parsed.append({'load': load, 'generation': generation})
    level = float(initial)
    total_import = 0.0
    total_export = 0.0
    rows = []
    for index, item in enumerate(parsed):
        net = item['generation'] - item['load']
        if net >= 0:
            room = max(0.0, capacity - level)
            charge_input = min(net, room / efficiency)
            level = min(capacity, level + charge_input * efficiency)
            export = max(0.0, net - charge_input)
            grid_import = 0.0
            dispatched = 0.0
        else:
            deficit = -net
            available = level * efficiency
            dispatched = min(deficit, available)
            level = max(0.0, level - dispatched / efficiency)
            grid_import = max(0.0, deficit - dispatched)
            export = 0.0
        total_import += grid_import
        total_export += export
        rows.append({
            'index': index,
            'level': round(level, 4),
            'grid_import': round(grid_import, 4),
            'grid_export': round(export, 4),
            'dispatched': round(dispatched, 4),
        })
    return {
        'intervals': rows,
        'final_level': round(level, 4),
        'total_import': round(total_import, 4),
        'total_export': round(total_export, 4),
    }
'''
    contract = r'''
- `simulate_dispatch(intervals, battery)` accepts an iterable of interval mappings and a `battery` mapping with `capacity` (finite number > 0), `initial` (finite number 0..capacity inclusive) and `efficiency` (finite number strictly > 0 and <= 1). All numbers reject booleans; malformed inputs raise `ValueError`. Extra keys are ignored and inputs are not mutated.
- Each interval mapping requires `load` and `generation` (finite int/float, bool excluded, >= 0), in chronological order. For each interval with `net = generation - load`:
  - If `net >= 0`: `room = max(0, capacity - level)`; `charge_input = min(net, room / efficiency)`; `level = min(capacity, level + charge_input * efficiency)`; `grid_export = max(0, net - charge_input)`; `grid_import = 0`; `dispatched = 0`.
  - If `net < 0`: `deficit = -net`; `available = level * efficiency`; `dispatched = min(deficit, available)`; `level = max(0, level - dispatched / efficiency)`; `grid_import = max(0, deficit - dispatched)`; `grid_export = 0`.
- Simulation state uses full float precision; output values are rounded to 4 decimals with Python's `round()`.
- Return dict `{"intervals": [...], "final_level": float, "total_import": float, "total_export": float}`. Each interval row is `{"index": int (0-based), "level": float, "grid_import": float, "grid_export": float, "dispatched": float}`. `total_import` and `total_export` sum the raw grid flows across intervals before rounding. Empty intervals returns empty rows with `final_level = round(initial, 4)` and zero totals after validating `battery`.
'''
    visible = r'''
import unittest
from dispatch import simulate_dispatch


class DispatchTests(unittest.TestCase):
    def test_charge_discharge_cycle(self):
        battery = {'capacity': 10, 'initial': 5, 'efficiency': 1.0}
        intervals = [
            {'load': 4, 'generation': 10},
            {'load': 8, 'generation': 0},
            {'load': 10, 'generation': 0},
            {'load': 0, 'generation': 5},
        ]
        out = simulate_dispatch(intervals, battery)
        self.assertEqual(out['intervals'], [
            {'index': 0, 'level': 10.0, 'grid_import': 0.0, 'grid_export': 1.0, 'dispatched': 0.0},
            {'index': 1, 'level': 2.0, 'grid_import': 0.0, 'grid_export': 0.0, 'dispatched': 8.0},
            {'index': 2, 'level': 0.0, 'grid_import': 8.0, 'grid_export': 0.0, 'dispatched': 2.0},
            {'index': 3, 'level': 5.0, 'grid_import': 0.0, 'grid_export': 0.0, 'dispatched': 0.0},
        ])
        self.assertEqual(out['final_level'], 5.0)
        self.assertEqual(out['total_import'], 8.0)
        self.assertEqual(out['total_export'], 1.0)

    def test_validation(self):
        battery = {'capacity': 10, 'initial': 5, 'efficiency': 1.0}
        with self.assertRaises(ValueError):
            simulate_dispatch([], dict(battery, initial=11))
        with self.assertRaises(ValueError):
            simulate_dispatch([], dict(battery, efficiency=0))
        with self.assertRaises(ValueError):
            simulate_dispatch([{'load': -1, 'generation': 0}], battery)
        with self.assertRaises(ValueError):
            simulate_dispatch([{'load': True, 'generation': 0}], battery)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from dispatch import simulate_dispatch


class HiddenDispatchTests(unittest.TestCase):
    def test_efficiency_loss_charge_and_discharge(self):
        battery = {'capacity': 4, 'initial': 0, 'efficiency': 0.5}
        intervals = [
            {'load': 0, 'generation': 2},
            {'load': 2, 'generation': 0},
        ]
        out = simulate_dispatch(intervals, battery)
        self.assertEqual(out['intervals'][0]['level'], 1.0)
        self.assertEqual(out['intervals'][0]['grid_export'], 0.0)
        self.assertEqual(out['intervals'][1]['dispatched'], 0.5)
        self.assertEqual(out['intervals'][1]['level'], 0.0)
        self.assertEqual(out['intervals'][1]['grid_import'], 1.5)
        self.assertEqual(out['total_import'], 1.5)
        self.assertEqual(out['total_export'], 0.0)

    def test_full_battery_exports_and_net_zero_noop(self):
        battery = {'capacity': 2, 'initial': 2, 'efficiency': 1.0}
        out = simulate_dispatch([
            {'load': 0, 'generation': 3},
            {'load': 5, 'generation': 5},
        ], battery)
        self.assertEqual(out['intervals'][0]['grid_export'], 3.0)
        self.assertEqual(out['intervals'][0]['level'], 2.0)
        self.assertEqual(out['intervals'][1]['grid_import'], 0.0)
        self.assertEqual(out['intervals'][1]['grid_export'], 0.0)
        self.assertEqual(out['intervals'][1]['level'], 2.0)

    def test_empty_intervals_and_bool_battery(self):
        battery = {'capacity': 3, 'initial': 1.5, 'efficiency': 1.0}
        out = simulate_dispatch([], battery)
        self.assertEqual(out, {
            'intervals': [], 'final_level': 1.5,
            'total_import': 0.0, 'total_export': 0.0,
        })
        with self.assertRaises(ValueError):
            simulate_dispatch([], {'capacity': 3, 'initial': 1, 'efficiency': True})
        with self.assertRaises(ValueError):
            simulate_dispatch([], {'capacity': 3, 'initial': -1, 'efficiency': 1})

    def test_input_not_mutated(self):
        battery = {'capacity': 5, 'initial': 0, 'efficiency': 1.0}
        intervals = [{'load': 1, 'generation': 2}]
        snap_b = dict(battery)
        snap_i = [dict(x) for x in intervals]
        simulate_dispatch(intervals, battery)
        self.assertEqual(battery, snap_b)
        self.assertEqual(intervals, snap_i)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 4, 'dispatch', 'Microgrid battery dispatch simulation',
        'A microgrid controller simulates charging, discharging and grid import/export across intervals with battery efficiency.',
        contract, ref, ['simulate_dispatch(intervals, battery)'],
        'Interval battery dispatch simulation with efficiency and grid flows.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-05 production: OEE calculation
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _int(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError('invalid ' + field)
    if lo is not None and value < lo:
        raise ValueError('invalid ' + field)
    if hi is not None and value > hi:
        raise ValueError('invalid ' + field)
    return value


def _num_positive(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v <= 0:
        raise ValueError('invalid ' + field)
    return v


def machine_oee(runs):
    seen = set()
    by_machine = {}
    for rec in runs:
        if not isinstance(rec, Mapping):
            raise ValueError('runs must be mappings')
        try:
            run_id = _text(rec['run_id'], 'run_id')
            machine = _text(rec['machine'], 'machine')
            planned = _int(rec['planned_minutes'], 'planned_minutes', 1, None)
            downtime = _int(rec['downtime_minutes'], 'downtime_minutes', 0, None)
            produced = _int(rec['produced'], 'produced', 0, None)
            good = _int(rec['good'], 'good', 0, None)
            ideal_rate = _num_positive(rec['ideal_rate'], 'ideal_rate')
        except (KeyError, TypeError):
            raise ValueError('malformed run')
        if run_id in seen:
            raise ValueError('duplicate run_id')
        seen.add(run_id)
        if downtime >= planned:
            raise ValueError('downtime must be less than planned_minutes')
        if good > produced:
            raise ValueError('good cannot exceed produced')
        bucket = by_machine.setdefault(machine, {
            'planned': 0, 'downtime': 0, 'produced': 0, 'good': 0,
            'expected': 0.0,
        })
        bucket['planned'] += planned
        bucket['downtime'] += downtime
        bucket['produced'] += produced
        bucket['good'] += good
        bucket['expected'] += (planned - downtime) * ideal_rate
    out = []
    for machine in sorted(by_machine):
        b = by_machine[machine]
        run_time = b['planned'] - b['downtime']
        availability = run_time / b['planned']
        performance = b['produced'] / b['expected'] if b['expected'] > 0 else 0.0
        quality = b['good'] / b['produced'] if b['produced'] > 0 else 0.0
        oee = availability * performance * quality
        out.append({
            'machine': machine,
            'availability': round(availability, 4),
            'performance': round(performance, 4),
            'quality': round(quality, 4),
            'oee': round(oee, 4),
            'good_units': b['good'],
        })
    return out
'''
    contract = r'''
- `machine_oee(runs)` accepts an iterable of production run mappings. Strings are stripped and must be non-empty; normalized `run_id` values must be unique. Booleans are rejected for numeric/int fields and all numbers must be finite. Any malformed input raises `ValueError` and inputs are not mutated.
- Each run mapping requires `run_id` (unique non-empty str), `machine` (non-empty str), `planned_minutes` (int > 0), `downtime_minutes` (int >= 0 and strictly less than `planned_minutes`), `produced` (int >= 0), `good` (int 0..produced), and `ideal_rate` (finite number > 0, units per minute). Extra keys are ignored.
- Aggregate per machine across all its runs:
  - `planned = sum(planned_minutes)`, `downtime = sum(downtime_minutes)`, `run_time = planned - downtime`.
  - `total_produced = sum(produced)`, `total_good = sum(good)`.
  - `expected = sum((planned_minutes - downtime_minutes) * ideal_rate)` using raw run values.
  - `availability = run_time / planned`; `performance = total_produced / expected` (0.0 if expected is 0); `quality = total_good / total_produced` (0.0 if total_produced is 0); `oee = availability * performance * quality`.
- Return a list of dicts sorted by `machine`: `{"machine": str, "availability": float, "performance": float, "quality": float, "oee": float, "good_units": int}` where the four ratios are computed from raw values and rounded to 4 decimals; `good_units` is total good units. Empty runs returns `[]`.
'''
    visible = r'''
import unittest
from oee import machine_oee


class OeeTests(unittest.TestCase):
    def test_single_run(self):
        runs = [
            {'run_id': 'r1', 'machine': 'm', 'planned_minutes': 100,
             'downtime_minutes': 10, 'produced': 150, 'good': 135,
             'ideal_rate': 2},
        ]
        out = machine_oee(runs)
        self.assertEqual(out, [{
            'machine': 'm', 'availability': 0.9, 'performance': 0.8333,
            'quality': 0.9, 'oee': 0.675, 'good_units': 135,
        }])

    def test_multiple_runs_aggregate(self):
        runs = [
            {'run_id': 'r1', 'machine': 'A', 'planned_minutes': 100,
             'downtime_minutes': 10, 'produced': 150, 'good': 135,
             'ideal_rate': 2},
            {'run_id': 'r2', 'machine': 'A', 'planned_minutes': 50,
             'downtime_minutes': 0, 'produced': 40, 'good': 40,
             'ideal_rate': 1},
        ]
        out = machine_oee(runs)
        expected_perf = round(190 / 230, 4)
        expected_avail = round(140 / 150, 4)
        expected_quality = round(175 / 190, 4)
        expected_oee = round((140 / 150) * (190 / 230) * (175 / 190), 4)
        self.assertEqual(out[0], {
            'machine': 'A', 'availability': expected_avail,
            'performance': expected_perf, 'quality': expected_quality,
            'oee': expected_oee, 'good_units': 175,
        })

    def test_validation(self):
        base = {'run_id': 'r', 'machine': 'm', 'planned_minutes': 10,
                'downtime_minutes': 1, 'produced': 5, 'good': 5,
                'ideal_rate': 1}
        with self.assertRaises(ValueError):
            machine_oee([dict(base, good=6)])
        with self.assertRaises(ValueError):
            machine_oee([dict(base, downtime_minutes=10)])
        with self.assertRaises(ValueError):
            machine_oee([dict(base, ideal_rate=True)])


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from oee import machine_oee


class HiddenOeeTests(unittest.TestCase):
    def test_perfect_run(self):
        runs = [
            {'run_id': 'r', 'machine': 'm', 'planned_minutes': 10,
             'downtime_minutes': 0, 'produced': 10, 'good': 10,
             'ideal_rate': 1},
        ]
        out = machine_oee(runs)
        self.assertEqual(out[0], {
            'machine': 'm', 'availability': 1.0, 'performance': 1.0,
            'quality': 1.0, 'oee': 1.0, 'good_units': 10,
        })

    def test_zero_produced_quality_zero(self):
        runs = [
            {'run_id': 'r', 'machine': 'm', 'planned_minutes': 10,
             'downtime_minutes': 0, 'produced': 0, 'good': 0,
             'ideal_rate': 1},
        ]
        out = machine_oee(runs)
        self.assertEqual(out[0]['performance'], 0.0)
        self.assertEqual(out[0]['quality'], 0.0)
        self.assertEqual(out[0]['oee'], 0.0)

    def test_multiple_machines_sorted_and_whitespace(self):
        runs = [
            {'run_id': 'r2', 'machine': ' b ', 'planned_minutes': 10,
             'downtime_minutes': 0, 'produced': 10, 'good': 10, 'ideal_rate': 1},
            {'run_id': ' r1 ', 'machine': 'a', 'planned_minutes': 10,
             'downtime_minutes': 0, 'produced': 10, 'good': 10, 'ideal_rate': 1},
        ]
        out = machine_oee(runs)
        self.assertEqual([r['machine'] for r in out], ['a', 'b'])
        self.assertEqual(out[0]['oee'], 1.0)

    def test_duplicate_run_and_bool_fields(self):
        base = {'run_id': 'r', 'machine': 'm', 'planned_minutes': 10,
                'downtime_minutes': 0, 'produced': 1, 'good': 1,
                'ideal_rate': 1}
        with self.assertRaises(ValueError):
            machine_oee([base, dict(base)])
        with self.assertRaises(ValueError):
            machine_oee([dict(base, planned_minutes=True)])
        with self.assertRaises(ValueError):
            machine_oee([dict(base, good=2)])
        self.assertEqual(machine_oee([]), [])


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 5, 'oee', 'Production machine OEE metrics',
        'A production analytics job aggregates run data per machine into availability, performance, quality and OEE.',
        contract, ref, ['machine_oee(runs)'],
        'Machine OEE aggregation across production runs.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E-06 university: exam score curving
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _num(value, field, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v < lo or v > hi:
        raise ValueError('invalid ' + field)
    return v


def curve_scores(records, method='linear', target_mean=75.0):
    if method not in ('linear', 'zscore'):
        raise ValueError('invalid method')
    target = _num(target_mean, 'target_mean', 0.0, 100.0)
    seen = set()
    parsed = []
    for rec in records:
        if not isinstance(rec, Mapping):
            raise ValueError('records must be mappings')
        try:
            student = _text(rec['student'], 'student')
            score = _num(rec['score'], 'score', 0.0, 100.0)
        except (KeyError, TypeError):
            raise ValueError('malformed record')
        if student in seen:
            raise ValueError('duplicate student')
        seen.add(student)
        parsed.append({'student': student, 'score': score})
    if not parsed:
        return []
    n = len(parsed)
    mean = sum(item['score'] for item in parsed) / n
    variance = sum((item['score'] - mean) ** 2 for item in parsed) / n
    sd = math.sqrt(variance)
    out = []
    for item in sorted(parsed, key=lambda x: x['student']):
        if method == 'linear':
            raw = item['score'] + (target - mean)
        else:
            if sd == 0:
                raw = target
            else:
                raw = (item['score'] - mean) / sd * 10.0 + target
        clamped = min(100.0, max(0.0, raw))
        out.append({
            'student': item['student'],
            'original': round(item['score'], 2),
            'curved': round(clamped, 2),
        })
    return out
'''
    contract = r'''
- `curve_scores(records, method="linear", target_mean=75.0)` accepts an iterable of student score mappings, `method` in `{"linear", "zscore"}` and finite numeric `target_mean` 0..100 inclusive (bool excluded); otherwise `ValueError`. Strings are stripped and must be non-empty.
- Each record mapping requires `student` (unique non-empty str) and `score` (finite int/float, bool excluded, 0..100 inclusive). Malformed records or duplicate students raise `ValueError`. Extra keys are ignored and inputs are not mutated. Empty records returns `[]` after validating `method` and `target_mean`.
- Compute the population mean and population standard deviation (`sqrt(mean((score - mean)^2))`) from raw scores.
  - `linear`: `raw = score + (target_mean - mean)`.
  - `zscore`: if standard deviation is 0, `raw = target_mean`; otherwise `raw = (score - mean) / sd * 10.0 + target_mean`.
  - Clamp raw value to `[0, 100]` and round to 2 decimals with Python's `round()` for `curved`.
- Return a list of dicts sorted by `student`: `{"student": str, "original": round(score, 2), "curved": float}`.
'''
    visible = r'''
import unittest
from curving import curve_scores


class CurvingTests(unittest.TestCase):
    def test_linear_shift(self):
        records = [
            {'student': 'b', 'score': 80},
            {'student': 'a', 'score': 60},
        ]
        out = curve_scores(records, 'linear', 75)
        self.assertEqual(out, [
            {'student': 'a', 'original': 60.0, 'curved': 65.0},
            {'student': 'b', 'original': 80.0, 'curved': 85.0},
        ])

    def test_zscore_three_scores(self):
        records = [
            {'student': 'a', 'score': 60},
            {'student': 'b', 'score': 70},
            {'student': 'c', 'score': 80},
        ]
        out = curve_scores(records, 'zscore', 50)
        sd = (200 / 3) ** 0.5
        expected = [
            round((60 - 70) / sd * 10 + 50, 2),
            round(50.0, 2),
            round((80 - 70) / sd * 10 + 50, 2),
        ]
        self.assertEqual([r['curved'] for r in out], expected)

    def test_constant_scores_and_clamp(self):
        out = curve_scores([
            {'student': 'a', 'score': 70},
            {'student': 'b', 'score': 70},
        ], 'zscore', 60)
        self.assertEqual([r['curved'] for r in out], [60.0, 60.0])
        out2 = curve_scores([
            {'student': 'a', 'score': 0},
            {'student': 'b', 'score': 100},
        ], 'linear', 100)
        self.assertEqual([r['curved'] for r in out2], [50.0, 100.0])

    def test_validation(self):
        with self.assertRaises(ValueError):
            curve_scores([], 'median')
        with self.assertRaises(ValueError):
            curve_scores([{'student': 'a', 'score': 101}])
        with self.assertRaises(ValueError):
            curve_scores([{'student': 'a', 'score': True}])
        with self.assertRaises(ValueError):
            curve_scores([{'student': 'a', 'score': 50}], 'linear', True)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from curving import curve_scores


class HiddenCurvingTests(unittest.TestCase):
    def test_linear_when_mean_equals_target(self):
        records = [
            {'student': 'a', 'score': 40},
            {'student': 'b', 'score': 60},
        ]
        out = curve_scores(records, 'linear', 50)
        self.assertEqual([r['curved'] for r in out], [40.0, 60.0])

    def test_zscore_clamps_high_and_low(self):
        records = [
            {'student': 'low', 'score': 0},
            {'student': 'high', 'score': 100},
        ]
        out = curve_scores(records, 'zscore', 95)
        by_id = {r['student']: r for r in out}
        self.assertEqual(by_id['low']['curved'], 85.0)
        self.assertEqual(by_id['high']['curved'], 100.0)

    def test_sorting_rounding_and_input_not_mutated(self):
        records = [
            {'student': ' z ', 'score': 55.556},
            {'student': 'a', 'score': 60},
        ]
        snap = [dict(r) for r in records]
        out = curve_scores(records, 'linear', 75)
        self.assertEqual([r['student'] for r in out], ['a', 'z'])
        self.assertEqual(out[1]['original'], round(55.556, 2))
        self.assertEqual(records, snap)
        self.assertEqual(curve_scores([]), [])

    def test_duplicate_student_and_target_range(self):
        with self.assertRaises(ValueError):
            curve_scores([
                {'student': 'a', 'score': 50},
                {'student': ' a ', 'score': 60},
            ])
        with self.assertRaises(ValueError):
            curve_scores([], 'linear', 100.1)
        with self.assertRaises(ValueError):
            curve_scores([], 'linear', -0.1)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 6, 'curving', 'University exam score curving',
        'A university grading tool curves exam scores with linear shifting or z-score scaling and clamping.',
        contract, ref, ['curve_scores(records, method="linear", target_mean=75.0)'],
        'Exam score curving with linear and z-score methods.',
        visible, hidden))

    # ------------------------------------------------------------------
    # E gradebook credit: payment allocation across cards
    # ------------------------------------------------------------------
    ref = r'''
import math
from collections.abc import Mapping


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('invalid ' + field)
    return value.strip()


def _num_nonneg(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid ' + field)
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError('invalid ' + field)
    return v


def allocate_payment(cards, amount, strategy='avalanche'):
    if strategy not in ('avalanche', 'snowball'):
        raise ValueError('invalid strategy')
    amount = _num_nonneg(amount, 'amount')
    seen = set()
    parsed = []
    for rec in cards:
        if not isinstance(rec, Mapping):
            raise ValueError('cards must be mappings')
        try:
            card = _text(rec['card'], 'card')
            balance = _num_nonneg(rec['balance'], 'balance')
            apr = _num_nonneg(rec['apr'], 'apr')
        except (KeyError, TypeError):
            raise ValueError('malformed card')
        if card in seen:
            raise ValueError('duplicate card')
        seen.add(card)
        parsed.append({'card': card, 'balance': balance, 'apr': apr})
    if strategy == 'avalanche':
        ordered = sorted(parsed, key=lambda c: (-c['apr'], c['card']))
    else:
        ordered = sorted(parsed, key=lambda c: (c['balance'], c['card']))
    remaining = amount
    allocations = {}
    for item in ordered:
        pay_raw = min(remaining, item['balance'])
        remaining -= pay_raw
        rem_raw = item['balance'] - pay_raw
        payment = round(pay_raw, 2)
        rem_bal = round(rem_raw, 2)
        if rem_bal == 0:
            rem_bal = 0.0
        allocations[item['card']] = {
            'card': item['card'],
            'payment': payment,
            'remaining_balance': rem_bal,
            'paid_off': rem_bal == 0.0,
        }
    return {
        'allocations': [allocations[c] for c in sorted(allocations)],
        'unapplied': round(remaining, 2),
    }
'''
    contract = r'''
- `allocate_payment(cards, amount, strategy="avalanche")` accepts an iterable of credit-card mappings, a finite numeric payment `amount` >= 0 and `strategy` in `{"avalanche", "snowball"}`; booleans are rejected and invalid values raise `ValueError`. Strings are stripped and must be non-empty; normalized card names must be unique. Inputs are not mutated.
- Each card mapping requires `card` (non-empty str), `balance` (finite number >= 0) and `apr` (finite number >= 0). Extra keys are ignored.
- Order cards for payment:
  - `avalanche`: descending `apr`, tie by `card` lexicographically ascending.
  - `snowball`: ascending `balance`, tie by `card` lexicographically ascending.
- Walk cards in that order with `remaining = float(amount)`: `pay_raw = min(remaining, balance)`, subtract from remaining, and record `payment = round(pay_raw, 2)`, `remaining_balance = round(balance - pay_raw, 2)` (normalize `-0.0`/near-zero rounded value to `0.0`), and `paid_off = (remaining_balance == 0.0)`. Remaining payment carries to the next card.
- Return dict `{"allocations": [...], "unapplied": round(remaining, 2)}` where allocations include every card sorted by `card` ascending, each `{"card": str, "payment": float, "remaining_balance": float, "paid_off": bool}`. Empty cards returns empty allocations and `unapplied = round(amount, 2)` after validating parameters.
'''
    visible = r'''
import unittest
from credit import allocate_payment


class CreditTests(unittest.TestCase):
    def test_avalanche_vs_snowball(self):
        cards = [
            {'card': 'A', 'balance': 1000, 'apr': 0.2},
            {'card': 'B', 'balance': 500, 'apr': 0.1},
            {'card': 'C', 'balance': 200, 'apr': 0.2},
        ]
        av = allocate_payment(cards, 800, 'avalanche')
        by_id = {r['card']: r for r in av['allocations']}
        self.assertEqual(by_id['A']['payment'], 800.0)
        self.assertEqual(by_id['A']['remaining_balance'], 200.0)
        self.assertEqual(by_id['B']['payment'], 0.0)
        self.assertEqual(by_id['C']['payment'], 0.0)
        self.assertEqual(av['unapplied'], 0.0)

        sb = allocate_payment(cards, 800, 'snowball')
        by_id = {r['card']: r for r in sb['allocations']}
        self.assertEqual(by_id['C']['payment'], 200.0)
        self.assertTrue(by_id['C']['paid_off'])
        self.assertEqual(by_id['B']['payment'], 500.0)
        self.assertTrue(by_id['B']['paid_off'])
        self.assertEqual(by_id['A']['payment'], 100.0)
        self.assertEqual(by_id['A']['remaining_balance'], 900.0)

    def test_unapplied_payment(self):
        cards = [
            {'card': 'A', 'balance': 100, 'apr': 0.1},
            {'card': 'B', 'balance': 200, 'apr': 0.2},
        ]
        out = allocate_payment(cards, 1000, 'avalanche')
        self.assertEqual(out['unapplied'], 700.0)
        self.assertTrue(all(r['paid_off'] for r in out['allocations']))

    def test_validation(self):
        cards = [{'card': 'A', 'balance': 100, 'apr': 0.1}]
        with self.assertRaises(ValueError):
            allocate_payment(cards, -1)
        with self.assertRaises(ValueError):
            allocate_payment(cards, 10, 'random')
        with self.assertRaises(ValueError):
            allocate_payment([{'card': 'A', 'balance': True, 'apr': 0.1}], 10)


if __name__ == '__main__':
    unittest.main()
'''
    hidden = r'''
from credit import allocate_payment


class HiddenCreditTests(unittest.TestCase):
    def test_tie_break_by_card_name(self):
        cards = [
            {'card': 'B', 'balance': 100, 'apr': 0.1},
            {'card': 'A', 'balance': 100, 'apr': 0.1},
        ]
        out = allocate_payment(cards, 150, 'avalanche')
        by_id = {r['card']: r for r in out['allocations']}
        self.assertEqual(by_id['A']['payment'], 100.0)
        self.assertTrue(by_id['A']['paid_off'])
        self.assertEqual(by_id['B']['payment'], 50.0)
        self.assertFalse(by_id['B']['paid_off'])

    def test_zero_amount_and_zero_balance(self):
        cards = [
            {'card': 'Z', 'balance': 0, 'apr': 0.5},
            {'card': 'A', 'balance': 50, 'apr': 0.1},
        ]
        out = allocate_payment(cards, 0, 'avalanche')
        by_id = {r['card']: r for r in out['allocations']}
        self.assertEqual(by_id['Z']['payment'], 0.0)
        self.assertTrue(by_id['Z']['paid_off'])
        self.assertFalse(by_id['A']['paid_off'])
        self.assertEqual(out['unapplied'], 0.0)

    def test_empty_cards_and_sort_output(self):
        self.assertEqual(allocate_payment([], 25.5, 'snowball'), {
            'allocations': [], 'unapplied': 25.5,
        })
        cards = [
            {'card': 'z', 'balance': 10, 'apr': 1},
            {'card': 'a', 'balance': 10, 'apr': 2},
        ]
        out = allocate_payment(cards, 5, 'avalanche')
        self.assertEqual([r['card'] for r in out['allocations']], ['a', 'z'])

    def test_duplicate_card_and_bool_amount(self):
        cards = [
            {'card': 'A', 'balance': 10, 'apr': 1},
            {'card': ' A ', 'balance': 20, 'apr': 2},
        ]
        with self.assertRaises(ValueError):
            allocate_payment(cards, 5)
        with self.assertRaises(ValueError):
            allocate_payment([], True)
        with self.assertRaises(ValueError):
            allocate_payment([{'card': 'A', 'balance': 10, 'apr': -1}], 5)


if __name__ == '__main__':
    unittest.main()
'''
    entries.append(add_task(
        'E', 7, 'credit', 'Credit card payment allocation',
        'A credit planning tool allocates a lump-sum payment across cards using avalanche or snowball ordering.',
        contract, ref, ['allocate_payment(cards, amount, strategy="avalanche")'],
        'Credit card payment allocation with avalanche and snowball ordering.',
        visible, hidden))

    return entries


def main():
    entries = []
    entries.extend(build_bank_b())
    entries.extend(build_bank_c())
    entries.extend(build_bank_d())
    entries.extend(build_bank_e())
    print('generated', len(entries), 'tasks for', CATEGORY)


if __name__ == '__main__':
    main()
