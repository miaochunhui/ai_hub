import sys, textwrap
sys.path.insert(0, '/tmp')
from bank_common import emit, TASKS, THEMES, hidden_preamble

CATEGORY = 'config-migration'
TASK_IDS = TASKS[CATEGORY]


def clean(s):
    return textwrap.dedent(s).strip() + '\n'


def add(bank, task_id, title, prompt, module, buggy, fixed, visible_test, hidden_test, extra_repo=None):
    repo_files = {
        f'{module}.py': clean(buggy),
        f'tests/test_{module}.py': clean(visible_test),
    }
    if extra_repo:
        repo_files.update({k: clean(v) for k, v in extra_repo.items()})
    reference_changes = {f'{module}.py': clean(fixed)}
    hidden_tests = {f'test_{module}_hidden.py': hidden_preamble() + '\n' + clean(hidden_test)}
    entry = emit(bank, CATEGORY, task_id, title, prompt, repo_files, reference_changes, hidden_tests)
    return entry


BANK_B = []

# ---------------------------------------------------------------------------
# B: config-migration-02 | inventory | INI -> JSON
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-02',
    title='Inventory settings: migrate legacy INI to typed JSON',
    prompt=r'''
Migrate the inventory service configuration from a small INI dialect to a JSON-compatible Python dictionary.

Implement `convert_ini(text, env=None)` in `inventory_ini.py`.
- `text` is an INI string. Lines are stripped. Blank lines and lines whose first non-space character is `#` or `;` are comments. Inline comments are NOT stripped (they are part of the value).
- Sections are declared as `[name]`. Key/value lines before the first section belong to the section `"default"`. Section and key names preserve case.
- A non-comment, non-section line must contain `=`; the first `=` separates key and value. Key and value are stripped. Reopening a section is allowed and merges into it. A duplicate key within the same section raises `ValueError`. A line without `=` or an empty key or empty section name raises `ValueError`.
- Interpolation: `$$` produces a literal `$`. `${NAME}` (name matching `[A-Za-z_][A-Za-z0-9_]*`) expands from `env` (use `os.environ` when `env is None`) BEFORE type coercion. A missing variable, malformed placeholder, or unterminated placeholder raises `ValueError`. Expansion is single-pass (expanded values are not expanded again).
- After interpolation, trim the value. If it is enclosed in matching single or double quotes, unquote it and apply backslash unescaping for `\\`, `\"`, `\'`, `\n`, `\r`, `\t`; the result is always a string (no type coercion).
- Unquoted values are coerced: case-insensitive `true`/`yes`/`on` -> `True`; `false`/`no`/`off` -> `False`; `null`/`none` -> `None`; integer regex `^[+-]?\d+$` -> `int`; decimal/scientific float -> `float`; otherwise the string itself. Empty unquoted value is `""`.
- Unquoted values of the form `[...]` are lists. Split the interior on commas that are not inside quotes; trim each item and parse each item with the same unquoted/quoted coercion. `[]` is an empty list. An empty item inside a non-empty list (e.g. `[a,,b]`) raises `ValueError`. Unterminated list or quotes raise `ValueError`.
- Return a dict of `section -> {key: value}`. Return `{}` for an empty input. Do not mutate `env`.

Example: `[stock]\nports = ${PORTS}\ntags = [aisle-1, "bin, b"]\n` with `env={"PORTS": "8080 8081"}` gives `{"stock": {"ports": "8080 8081", "tags": ["aisle-1", "bin, b"]}}`; with `env={"PORTS": "8080"}` the port value is integer `8080`.
''',
    module='inventory_ini',
    buggy=r'''
import os

def convert_ini(text, env=None):
    env = os.environ if env is None else env
    result = {}
    section = 'default'
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in '#;':
            continue
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1].strip()
            result.setdefault(section, {})
            continue
        if '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if key and value[:1] not in ('"', "'") and value[:1] != '[':
            if value.lower() in ('true', 'false'):
                value = value.lower() == 'true'
        result.setdefault(section, {})[key] = value
    return result
''',
    fixed=r'''
import os
import re

_INT_RE = re.compile(r'^[+-]?\d+$')
_FLOAT_RE = re.compile(r'^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)$')
_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _expand(text, env):
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '$':
            if i + 1 < n and text[i + 1] == '$':
                out.append('$')
                i += 2
                continue
            if i + 1 < n and text[i + 1] == '{':
                end = text.find('}', i + 2)
                if end == -1:
                    raise ValueError('unterminated placeholder')
                name = text[i + 2:end]
                if not _NAME_RE.match(name):
                    raise ValueError('invalid placeholder: ' + name)
                if name not in env:
                    raise ValueError('missing variable: ' + name)
                val = env[name]
                if not isinstance(val, str):
                    raise ValueError('environment value must be str')
                out.append(val)
                i = end + 1
                continue
        out.append(ch)
        i += 1
    return ''.join(out)


def _unescape_quoted(s):
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '\\':
            if i + 1 >= len(s):
                raise ValueError('trailing backslash in quoted value')
            nxt = s[i + 1]
            mapping = {'\\': '\\', '"': '"', "'": "'", 'n': '\n', 'r': '\r', 't': '\t'}
            if nxt not in mapping:
                raise ValueError('invalid escape: \\' + nxt)
            out.append(mapping[nxt])
            i += 2
        else:
            out.append(ch)
            i += 1
    return ''.join(out)


def _split_list(inner):
    items = []
    buf = []
    quote = None
    i = 0
    while i < len(inner):
        ch = inner[i]
        if quote:
            buf.append(ch)
            if ch == '\\' and i + 1 < len(inner):
                buf.append(inner[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
        else:
            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
            elif ch == ',':
                items.append(''.join(buf))
                buf = []
            else:
                buf.append(ch)
            i += 1
    if quote:
        raise ValueError('unterminated quote in list')
    items.append(''.join(buf))
    return items


def _parse_unquoted(v):
    low = v.lower()
    if low in ('true', 'yes', 'on'):
        return True
    if low in ('false', 'no', 'off'):
        return False
    if low in ('null', 'none'):
        return None
    if _INT_RE.match(v):
        return int(v)
    if _FLOAT_RE.match(v):
        return float(v)
    return v


def _parse_value(raw):
    v = raw.strip()
    if v.startswith('['):
        if not v.endswith(']'):
            raise ValueError('unterminated list')
        inner = v[1:-1].strip()
        if inner == '':
            return []
        items = _split_list(inner)
        parsed = []
        for item in items:
            item = item.strip()
            if item == '':
                raise ValueError('empty list item')
            parsed.append(_parse_scalar(item))
        return parsed
    return _parse_scalar(v)


def _parse_scalar(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        return _unescape_quoted(v[1:-1])
    if v[:1] in ('"', "'"):
        raise ValueError('unterminated quote')
    return _parse_unquoted(v)


def convert_ini(text, env=None):
    env = os.environ if env is None else env
    result = {}
    section = 'default'
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in '#;':
            continue
        if line.startswith('['):
            if not line.endswith(']'):
                raise ValueError('malformed section header')
            name = line[1:-1].strip()
            if not name:
                raise ValueError('empty section name')
            section = name
            result.setdefault(section, {})
            continue
        if '=' not in line:
            raise ValueError('expected key=value: ' + line)
        key, value = line.split('=', 1)
        key = key.strip()
        if not key:
            raise ValueError('empty key')
        value = _expand(value.strip(), env)
        parsed = _parse_value(value)
        bucket = result.setdefault(section, {})
        if key in bucket:
            raise ValueError('duplicate key: ' + key)
        bucket[key] = parsed
    return result
''',
    visible_test=r'''
import unittest
from inventory_ini import convert_ini

class TestInventoryIni(unittest.TestCase):
    def test_types_and_sections(self):
        text = """
        # stock settings
        owner = warehouse
        [stock]
        ports = [8080, 8081]
        enabled = yes
        ratio = 0.25
        label = "bin, b"
        empty = null
        """
        out = convert_ini(text, env={})
        self.assertEqual(out['default'], {'owner': 'warehouse'})
        self.assertEqual(out['stock']['ports'], [8080, 8081])
        self.assertIs(out['stock']['enabled'], True)
        self.assertEqual(out['stock']['ratio'], 0.25)
        self.assertEqual(out['stock']['label'], 'bin, b')
        self.assertIs(out['stock']['empty'], None)

    def test_interpolation_before_type(self):
        out = convert_ini('[stock]\nport = ${PORT}\n', env={'PORT': '5432'})
        self.assertEqual(out['stock']['port'], 5432)

    def test_quoted_number_stays_string(self):
        out = convert_ini('[stock]\ncode = "007"\nname = \'aisle 3\'\n', env={})
        self.assertEqual(out['stock']['code'], '007')
        self.assertEqual(out['stock']['name'], 'aisle 3')

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            convert_ini('[stock]\na = 1\na = 2\n', env={})
''',
    hidden_test=r'''
import unittest
from inventory_ini import convert_ini

class TestInventoryIniHidden(unittest.TestCase):
    def test_dollar_escape_and_no_reexpansion(self):
        out = convert_ini('[stock]\nprice = $$5\nraw = $${HOME}\nvia = ${X}\n',
                          env={'HOME': '/nope', 'X': '${Y}', 'Y': 'bad'})
        self.assertEqual(out['stock']['price'], '$5')
        self.assertEqual(out['stock']['raw'], '${HOME}')
        self.assertEqual(out['stock']['via'], '${Y}')

    def test_missing_or_bad_placeholder(self):
        for text in ('[a]\nx = ${MISSING}\n', '[a]\nx = ${bad-name}\n', '[a]\nx = ${UNCLOSED\n'):
            with self.assertRaises(ValueError):
                convert_ini(text, env={})

    def test_boolean_aliases_and_negative_numbers(self):
        out = convert_ini('[a]\na = off\nb = NO\nc = -12\nd = .5\ne = 1e3\n', env={})
        self.assertIs(out['a']['a'], False)
        self.assertIs(out['a']['b'], False)
        self.assertEqual(out['a']['c'], -12)
        self.assertEqual(out['a']['d'], 0.5)
        self.assertEqual(out['a']['e'], 1000.0)

    def test_list_quotes_and_errors(self):
        out = convert_ini('[a]\nl = [on, "two words", \'3\']\nempty = []\n', env={})
        self.assertEqual(out['a']['l'], [True, 'two words', '3'])
        self.assertEqual(out['a']['empty'], [])
        for text in ('[a]\nl = [x,,y]\n', '[a]\nl = [x, "y]\n', '[a]\nl = [x\n'):
            with self.assertRaises(ValueError):
                convert_ini(text, env={})

    def test_escapes_comments_and_reopen_section(self):
        text = '[a]\nmsg = "line1\\nline2\\t\\\\end"\n; comment\n[a]\nnum = "12"\n'
        out = convert_ini(text, env={})
        self.assertEqual(out['a']['msg'], 'line1\nline2\t\\end')
        self.assertEqual(out['a']['num'], '12')
        self.assertEqual(convert_ini('', env={}), {})

    def test_inline_comment_is_value_and_malformed_lines(self):
        out = convert_ini('[a]\ncolor = red # not a comment\n', env={})
        self.assertEqual(out['a']['color'], 'red # not a comment')
        with self.assertRaises(ValueError):
            convert_ini('just text\n', env={})
        with self.assertRaises(ValueError):
            convert_ini('[a]\n = 1\n', env={})
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-03 | clinic | JSON -> INI serializer
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-03',
    title='Clinic settings: export nested JSON config to sorted INI',
    prompt=r'''
The clinic administration tool stores settings as JSON but the legacy device loader still reads INI files.
Implement `config_to_ini(config)` in `clinic_ini.py`.

- `config` must be a dict; each top-level value must be a dict (a section). A non-dict top-level config or non-dict section value raises `ValueError`.
- Section names and key path components must be strings matching `^[A-Za-z_][A-Za-z0-9_-]*$` after splitting dots. Keys inside a section may contain dots; nested dicts inside a section are flattened using `.` between components. A flattened key must consist of valid components separated by single dots (no leading/trailing/double dots). If two entries flatten to the same key, raise `ValueError`.
- Sections are emitted sorted lexicographically by section name; keys inside each section are sorted lexicographically by flattened key.
- Format: each section starts with `[section]` on its own line, followed by `key=value` lines with no spaces around `=`. Separate sections by one blank line. If there is at least one section, the result ends with a single `\n`; an empty config returns `""`. An empty section emits only its header.
- Value formatting:
  - `bool` -> `true` or `false` (check before `int`).
  - `None` -> `null`.
  - `int` -> decimal.
  - `float` -> `repr(value)`; NaN and infinity raise `ValueError`.
  - `str` -> always double-quoted; escape `\` as `\\`, `"` as `\"`, newline as `\n`, carriage return as `\r`, tab as `\t`.
  - `list` -> `[item, item, ...]` (comma + single space). List items must be scalar values (`bool`, `None`, `int`, `float`, `str`); strings inside lists are quoted with the same escaping. Empty list -> `[]`. Nested lists/dicts in a list raise `ValueError`.
  - Any other value type (including nested dict that was not flattened, sets, etc.) raises `ValueError`.

Do not mutate the input.
''',
    module='clinic_ini',
    buggy=r'''
def config_to_ini(config):
    lines = []
    for section in sorted(config):
        lines.append('[' + section + ']')
        body = config[section]
        for key in sorted(body):
            lines.append(key + '=' + str(body[key]))
        lines.append('')
    return '\n'.join(lines).rstrip() + ('\n' if lines else '')
''',
    fixed=r'''
import math
import re

_COMP_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_-]*$')


def _validate_components(name, allow_dots):
    if not isinstance(name, str) or not name:
        raise ValueError('invalid name')
    parts = name.split('.') if allow_dots else [name]
    for p in parts:
        if not _COMP_RE.match(p):
            raise ValueError('invalid name component: ' + repr(name))


def _quote(s):
    return '"' + (s.replace('\\', '\\\\').replace('"', '\\"')
                   .replace('\n', '\\n').replace('\r', '\\r')
                   .replace('\t', '\\t')) + '"'


def _scalar(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if v is None:
        return 'null'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError('non-finite float')
        return repr(v)
    if isinstance(v, str):
        return _quote(v)
    raise ValueError('unsupported value type: ' + type(v).__name__)


def _value(v):
    if isinstance(v, list):
        return '[' + ', '.join(_scalar(x) for x in v) + ']'
    if isinstance(v, dict):
        raise ValueError('nested dict in value')
    return _scalar(v)


def _flatten(mapping, prefix='', out=None):
    if out is None:
        out = {}
    for key, val in mapping.items():
        if not isinstance(key, str):
            raise ValueError('key must be str')
        full = prefix + '.' + key if prefix else key
        _validate_components(full, True)
        if isinstance(val, dict):
            _flatten(val, full, out)
        else:
            if full in out:
                raise ValueError('duplicate flattened key: ' + full)
            out[full] = val
    return out


def config_to_ini(config):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    sections = []
    for section in sorted(config):
        _validate_components(section, False)
        body = config[section]
        if not isinstance(body, dict):
            raise ValueError('section must be dict')
        flat = _flatten(body)
        lines = ['[' + section + ']']
        for key in sorted(flat):
            lines.append(key + '=' + _value(flat[key]))
        sections.append('\n'.join(lines))
    if not sections:
        return ''
    return '\n\n'.join(sections) + '\n'
''',
    visible_test=r'''
import unittest
from clinic_ini import config_to_ini

class TestClinicIni(unittest.TestCase):
    def test_basic_sections_sorted(self):
        cfg = {
            'rooms': {'count': 12, 'active': True},
            'alerts': {'channel': 'pager', 'retry': None},
        }
        self.assertEqual(
            config_to_ini(cfg),
            '[alerts]\nchannel="pager"\nretry=null\n\n[rooms]\nactive=true\ncount=12\n',
        )

    def test_nested_flatten_and_list(self):
        cfg = {'db': {'primary': {'host': 'db1', 'port': 5432}, 'tags': ['a', 2, True]}}
        self.assertEqual(
            config_to_ini(cfg),
            '[db]\nprimary.host="db1"\nprimary.port=5432\ntags=["a", 2, true]\n',
        )

    def test_string_escapes(self):
        cfg = {'ui': {'banner': 'line1\n"quoted"\\end'}}
        self.assertEqual(config_to_ini(cfg), '[ui]\nbanner="line1\\n\\"quoted\\"\\\\end"\n')

    def test_invalid_section(self):
        with self.assertRaises(ValueError):
            config_to_ini({'bad section': {'a': 1}})
''',
    hidden_test=r'''
import math
import unittest
from clinic_ini import config_to_ini

class TestClinicIniHidden(unittest.TestCase):
    def test_empty_config_and_empty_section(self):
        self.assertEqual(config_to_ini({}), '')
        self.assertEqual(config_to_ini({'empty': {}}), '[empty]\n')
        self.assertEqual(config_to_ini({'a': {}, 'b': {}}), '[a]\n\n[b]\n')

    def test_flatten_collision(self):
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'a.b': 1, 'a': {'b': 2}}})
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'a..b': 1}})
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'a': {'-bad': 1}}})

    def test_bad_values_and_nested_list(self):
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'x': [1, [2]]}})
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'x': float('inf')}})
        with self.assertRaises(ValueError):
            config_to_ini({'s': {'x': float('nan')}})
        self.assertEqual(config_to_ini({'s': {'x': []}}), '[s]\nx=[]\n')

    def test_special_strings_look_typed_but_quoted(self):
        cfg = {'s': {'a': 'true', 'b': '12', 'c': '', 'd': 'tab\there'}}
        self.assertEqual(
            config_to_ini(cfg),
            '[s]\na="true"\nb="12"\nc=""\nd="tab\\there"\n',
        )

    def test_float_and_negative(self):
        self.assertEqual(config_to_ini({'s': {'x': 1.5, 'y': -7}}), '[s]\nx=1.5\ny=-7\n')

    def test_non_dict_root_or_section(self):
        with self.assertRaises(ValueError):
            config_to_ini([])
        with self.assertRaises(ValueError):
            config_to_ini({'s': 3})
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-04 | library | flat dotted/bracket paths -> nested
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-04',
    title='Library catalog: expand dotted and indexed keys into nested JSON',
    prompt=r'''
Library migration tooling exports catalog settings as a flat map of path -> value.
Implement `expand_config(flat)` in `library_expand.py`.

- `flat` must be a dict; otherwise raise `ValueError`. Return `{}` for `{}`.
- Keys are non-empty path strings. They are parsed into tokens:
  - Unescaped `.` separates segments.
  - `\.` is a literal dot inside a segment; `\\` is a literal backslash. Any other backslash escape raises `ValueError`. A trailing backslash raises `ValueError`.
  - A segment may have a name followed by zero or more `[N]` index suffixes, where `N` is a non-negative decimal integer with no leading zeros except `0` (`[0]`, `[12]`). At least one character of name is required before the first bracket in each segment. Names may contain arbitrary non-dot non-bracket characters (including spaces and dashes) after escapes.
  - Empty segments (`a..b`, leading dot, trailing dot), empty keys, negative indices, non-numeric brackets, and unmatched brackets raise `ValueError`.
- Build nested dicts for names and lists for indexed tokens. Lists must be contiguous: an index `N` may target an existing index (`N < len(list)`) or append when `N == len(list)`; `N > len(list)` raises `ValueError` (no sparse holes).
- Conflicts raise `ValueError`: assigning a scalar where a dict/list already exists, traversing through a scalar, or traversing a list as a dict / dict as a list. Also two input keys that resolve to the same path conflict.
- Values are deep-copied into the result, so mutating the result must not mutate the input and vice versa. Input values are not type-coerced.

Example: `{"shelves[0].code": "A1", "shelves[0].tags[1]": "new", "a\\.b": 5}` ->
`{"shelves": [{"code": "A1", "tags": [..., "new"]}]}` (the sparse `tags[1]` alone would raise; it is valid only if `tags[0]` is also provided).
''',
    module='library_expand',
    buggy=r'''
import copy

def expand_config(flat):
    if not isinstance(flat, dict):
        raise ValueError('flat must be dict')
    out = {}
    for key, value in flat.items():
        cur = out
        parts = key.split('.')
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = copy.deepcopy(value)
    return out
''',
    fixed=r'''
import copy


def _parse_key(key):
    if not isinstance(key, str) or key == '':
        raise ValueError('invalid key')
    tokens = []
    i = 0
    n = len(key)
    while True:
        # parse a name (possibly escaped) up to '.', '[' or end
        name = []
        while i < n and key[i] not in '.[':
            if key[i] == '\\':
                if i + 1 >= n:
                    raise ValueError('trailing backslash')
                nxt = key[i + 1]
                if nxt not in ('.', '\\'):
                    raise ValueError('invalid escape')
                name.append(nxt)
                i += 2
            else:
                name.append(key[i])
                i += 1
        if not name:
            raise ValueError('empty path segment')
        tokens.append(('key', ''.join(name)))
        # parse bracket suffixes
        while i < n and key[i] == '[':
            end = key.find(']', i + 1)
            if end == -1:
                raise ValueError('unmatched bracket')
            idx_text = key[i + 1:end]
            if not idx_text.isdigit() or (len(idx_text) > 1 and idx_text[0] == '0'):
                raise ValueError('invalid index')
            tokens.append(('idx', int(idx_text)))
            i = end + 1
        if i == n:
            break
        if key[i] != '.':
            raise ValueError('unexpected character')
        i += 1
        if i == n:
            raise ValueError('trailing dot')
    return tokens


def _insert(container, tokens, value):
    tok = tokens[0]
    last = len(tokens) == 1
    if tok[0] == 'key':
        if not isinstance(container, dict):
            raise ValueError('conflict: expected list')
        name = tok[1]
        if last:
            if name in container:
                raise ValueError('conflict at ' + name)
            container[name] = copy.deepcopy(value)
            return
        nxt = tokens[1]
        expected = list if nxt[0] == 'idx' else dict
        if name in container:
            child = container[name]
            if not isinstance(child, expected):
                raise ValueError('conflict at ' + name)
        else:
            child = [] if expected is list else {}
            container[name] = child
        _insert(child, tokens[1:], value)
        return
    # index token
    if not isinstance(container, list):
        raise ValueError('conflict: expected dict')
    idx = tok[1]
    if last:
        if idx < len(container):
            raise ValueError('conflict at index')
        if idx > len(container):
            raise ValueError('sparse index')
        container.append(copy.deepcopy(value))
        return
    nxt = tokens[1]
    expected = list if nxt[0] == 'idx' else dict
    if idx < len(container):
        child = container[idx]
        if not isinstance(child, expected):
            raise ValueError('conflict at index')
        _insert(child, tokens[1:], value)
    elif idx == len(container):
        child = [] if expected is list else {}
        container.append(child)
        _insert(child, tokens[1:], value)
    else:
        raise ValueError('sparse index')


def expand_config(flat):
    if not isinstance(flat, dict):
        raise ValueError('flat must be dict')
    root = {}
    for key, value in flat.items():
        tokens = _parse_key(key)
        _insert(root, tokens, value)
    return root
''',
    visible_test=r'''
import unittest
from library_expand import expand_config

class TestLibraryExpand(unittest.TestCase):
    def test_nested_and_lists(self):
        flat = {
            'shelves[0].code': 'A1',
            'shelves[0].tags[0]': 'old',
            'shelves[0].tags[1]': 'new',
            'shelves[1].code': 'B2',
            'name': 'main',
        }
        out = expand_config(flat)
        self.assertEqual(out['shelves'], [
            {'code': 'A1', 'tags': ['old', 'new']},
            {'code': 'B2'},
        ])
        self.assertEqual(out['name'], 'main')

    def test_conflict_scalar_then_object(self):
        with self.assertRaises(ValueError):
            expand_config({'a': 1, 'a.b': 2})
        with self.assertRaises(ValueError):
            expand_config({'a.b': 2, 'a': 1})

    def test_invalid_path(self):
        for key in ('', 'a..b', '.a', 'a.', 'a[-1]', 'a[x]', 'a[0', 'a[01]'):
            with self.assertRaises(ValueError):
                expand_config({key: 1})
''',
    hidden_test=r'''
import unittest
from library_expand import expand_config

class TestLibraryExpandHidden(unittest.TestCase):
    def test_escaped_dot_and_backslash(self):
        out = expand_config({'a\\.b.c': 1, 'x\\\\y': 2})
        self.assertEqual(out, {'a.b': {'c': 1}, 'x\\y': 2})
        for key in ('a\\q', 'a\\'):
            with self.assertRaises(ValueError):
                expand_config({key: 1})

    def test_sparse_and_out_of_order(self):
        with self.assertRaises(ValueError):
            expand_config({'a[1]': 1})
        out = expand_config({'a[0]': 'x', 'a[1]': 'y', 'a[2][0]': 'z'})
        self.assertEqual(out, {'a': ['x', 'y', ['z']]})

    def test_mixed_container_conflict(self):
        with self.assertRaises(ValueError):
            expand_config({'a[0]': 1, 'a.b': 2})
        with self.assertRaises(ValueError):
            expand_config({'a.b': 1, 'a[0]': 2})

    def test_deep_copy_isolation(self):
        payload = {'k': [1, 2]}
        flat = {'a': payload}
        out = expand_config(flat)
        out['a']['k'].append(3)
        self.assertEqual(payload, {'k': [1, 2]})
        self.assertEqual(expand_config({}), {})
        self.assertEqual(expand_config({'m[0][0]': 9}), {'m': [[9]]})
        with self.assertRaises(ValueError):
            expand_config({'m[0][1]': 9})
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-05 | transit | profile inheritance resolver
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-05',
    title='Transit profiles: resolve inherited configuration profiles',
    prompt=r'''
Transit schedule configuration uses named profiles that inherit from other profiles.
Implement `resolve_profile(profiles, name)` in `transit_profiles.py`.

- `profiles` is a dict mapping profile name -> profile entry. Each entry must be a dict containing only optional keys `extends` and `config`; any other key raises `ValueError`.
- `extends` may be absent/`None` (no parents), a single profile-name string, or a list of profile-name strings. Anything else raises `ValueError`.
- `config` is a dict (default `{}`). Non-dict `config`, non-dict entry, missing named profile, or unknown parent profile raises `ValueError`.
- Parents are resolved first and merged in the order listed, then the profile's own `config` is merged on top (later wins). A cycle (including self-inheritance) raises `ValueError`. A diamond is allowed.
- `_merge(base, override)` semantics:
  - Both dicts: deep merge recursively.
  - `override` is `None`: deletes the key from the merged dict (at any nesting level); if the key did not exist it is a no-op.
  - `override` is a dict whose ONLY key is `"$append"`: its value must be a list, otherwise `ValueError`; the result is the base list (or `[]` when base is missing) followed by a deep copy of the appended list. If base exists and is not a list, raise `ValueError`. A dict containing `"$append"` plus other keys raises `ValueError`.
  - Otherwise `override` replaces `base` (lists and scalars replace, not concatenate). Nested `None` values inside newly introduced dicts are omitted (treated as deletions with nothing to delete).
- Return a deep copy; never mutate `profiles`.
- Resolved result is a dict (root config); `None` override cannot remove the root itself.

Example: `base={"a":1,"b":{"x":1},"tags":["x"]}`, child extends base with `{"b":{"y":2,"x":null},"tags":{"$append":["y"]}}` resolves to `{"a":1,"b":{"y":2},"tags":["x","y"]}`.
''',
    module='transit_profiles',
    buggy=r'''
import copy

def resolve_profile(profiles, name):
    entry = profiles.get(name)
    if not isinstance(entry, dict):
        raise ValueError('unknown profile')
    result = {}
    ext = entry.get('extends')
    if isinstance(ext, str):
        parent = profiles.get(ext, {})
        result.update(copy.deepcopy(parent.get('config', {})))
    result.update(copy.deepcopy(entry.get('config', {})))
    return result
''',
    fixed=r'''
import copy

_MISSING = object()


def _merge(base, override):
    if override is None:
        return _MISSING
    if isinstance(override, dict):
        if '$append' in override:
            if len(override) != 1:
                raise ValueError('$append must be the only key')
            arg = override['$append']
            if not isinstance(arg, list):
                raise ValueError('$append value must be a list')
            if base is _MISSING:
                base_list = []
            elif isinstance(base, list):
                base_list = base
            else:
                raise ValueError('$append requires a list base')
            return copy.deepcopy(base_list) + copy.deepcopy(arg)
        result = copy.deepcopy(base) if isinstance(base, dict) else {}
        for key, val in override.items():
            if val is None:
                result.pop(key, None)
            else:
                child_base = result[key] if key in result else _MISSING
                merged = _merge(child_base, val)
                if merged is _MISSING:
                    result.pop(key, None)
                else:
                    result[key] = merged
        return result
    return copy.deepcopy(override)


def resolve_profile(profiles, name):
    if not isinstance(profiles, dict):
        raise ValueError('profiles must be dict')
    if not isinstance(name, str) or name not in profiles:
        raise ValueError('unknown profile: ' + str(name))
    cache = {}
    stack = []

    def build(profile_name):
        if profile_name in stack:
            raise ValueError('profile cycle: ' + profile_name)
        if profile_name in cache:
            return copy.deepcopy(cache[profile_name])
        if not isinstance(profile_name, str) or profile_name not in profiles:
            raise ValueError('unknown profile: ' + str(profile_name))
        entry = profiles[profile_name]
        if not isinstance(entry, dict):
            raise ValueError('profile entry must be dict')
        extra = set(entry) - {'extends', 'config'}
        if extra:
            raise ValueError('unknown profile keys: ' + ', '.join(sorted(extra)))
        ext = entry.get('extends')
        if ext is None:
            parents = []
        elif isinstance(ext, str):
            parents = [ext]
        elif isinstance(ext, list) and all(isinstance(x, str) for x in ext):
            parents = list(ext)
        else:
            raise ValueError('invalid extends')
        conf = entry.get('config', {})
        if not isinstance(conf, dict):
            raise ValueError('config must be dict')
        stack.append(profile_name)
        merged = {}
        try:
            for p in parents:
                if p in stack:
                    raise ValueError('profile cycle: ' + p)
                pconf = build(p)
                m = _merge(merged, pconf)
                merged = {} if m is _MISSING else m
            own = _merge(merged, conf)
            result = {} if own is _MISSING else own
        finally:
            stack.pop()
        cache[profile_name] = result
        return copy.deepcopy(result)

    return build(name)
''',
    visible_test=r'''
import unittest
from transit_profiles import resolve_profile

class TestTransitProfiles(unittest.TestCase):
    def test_child_overrides_and_deletes(self):
        profiles = {
            'base': {'config': {'host': 'h', 'retries': 2, 'net': {'tls': False, 'port': 80}}},
            'fast': {'extends': 'base', 'config': {'retries': 5, 'net': {'port': None, 'tls': True}}},
        }
        out = resolve_profile(profiles, 'fast')
        self.assertEqual(out, {'host': 'h', 'retries': 5, 'net': {'tls': True}})

    def test_append_list(self):
        profiles = {
            'base': {'config': {'stops': ['a']}},
            'more': {'extends': 'base', 'config': {'stops': {'$append': ['b', 'c']}}},
        }
        self.assertEqual(resolve_profile(profiles, 'more'), {'stops': ['a', 'b', 'c']})

    def test_cycle_detected(self):
        profiles = {
            'a': {'extends': 'b', 'config': {}},
            'b': {'extends': 'a', 'config': {}},
        }
        with self.assertRaises(ValueError):
            resolve_profile(profiles, 'a')
''',
    hidden_test=r'''
import unittest
from transit_profiles import resolve_profile

class TestTransitProfilesHidden(unittest.TestCase):
    def test_multiple_parents_and_own_order(self):
        profiles = {
            'p1': {'config': {'a': 1, 'x': {'k': 1}, 'lst': [1]}},
            'p2': {'config': {'a': 2, 'x': {'j': 2}, 'lst': [2]}},
            'child': {'extends': ['p1', 'p2'], 'config': {'a': 3, 'x': {'k': 9}}},
        }
        out = resolve_profile(profiles, 'child')
        self.assertEqual(out, {'a': 3, 'x': {'k': 9, 'j': 2}, 'lst': [2]})

    def test_diamond_not_cycle(self):
        profiles = {
            'root': {'config': {'v': 1, 'n': {'a': 1}}},
            'l': {'extends': 'root', 'config': {'n': {'b': 2}}},
            'r': {'extends': 'root', 'config': {'n': {'c': 3}}},
            'top': {'extends': ['l', 'r'], 'config': {'v': 9}},
        }
        out = resolve_profile(profiles, 'top')
        self.assertEqual(out, {'v': 9, 'n': {'a': 1, 'b': 2, 'c': 3}})

    def test_invalid_append_and_new_null(self):
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'config': {'x': {'$append': 3}}}}, 'a')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'config': {'x': 1}},
                             'b': {'extends': 'a', 'config': {'x': {'$append': [2]}}}}, 'b')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'config': {'x': {'$append': [], 'y': 1}}}}, 'a')
        out = resolve_profile({'a': {'config': {'new': {'keep': 1, 'gone': None}, 'lone': None}}}, 'a')
        self.assertEqual(out, {'new': {'keep': 1}})

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            resolve_profile({}, 'missing')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'config': {}, 'bogus': 1}}, 'a')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'extends': 5, 'config': {}}}, 'a')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'extends': 'a', 'config': {}}}, 'a')
        with self.assertRaises(ValueError):
            resolve_profile({'a': {'extends': 'missing', 'config': {}}}, 'a')

    def test_deep_copy_no_mutation(self):
        profiles = {'base': {'config': {'m': {'x': [1]}}},
                    'c': {'extends': 'base', 'config': {'m': {'x': {'$append': [2]}}}}}
        out = resolve_profile(profiles, 'c')
        out['m']['x'].append(3)
        self.assertEqual(profiles['base']['config']['m']['x'], [1])
        self.assertEqual(profiles['c']['config']['m']['x']['$append'], [2])
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-06 | energy | placeholder interpolation engine
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-06',
    title='Energy templates: recursive placeholder rendering with defaults and cycle checks',
    prompt=r'''
Energy controller configs contain `${...}` placeholders.
Implement `render_config(config, env)` in `energy_templates.py`.

- Recursively process `config`: dicts and lists produce new containers with the same shape; dict keys are never expanded; non-string scalars (`int`, `float`, `bool`, `None`) are returned unchanged; strings are expanded. Do not mutate input containers.
- Placeholder syntax in strings:
  - `$$` -> a literal `$`. It consumes both dollars, so `$${X}` becomes `${X}` and is not expanded; `$$${X}` becomes `$` followed by the expanded value of `X`.
  - `${NAME}` and `${NAME:-DEFAULT}` where `NAME` matches `[A-Za-z_][A-Za-z0-9_]*`. DEFAULT may be empty and may contain nested placeholders and text; it extends to the matching `}` (braces of nested `${...}` are balanced). A `}` without a matching `${` is just an ordinary character.
  - An unterminated `${`, empty name, or invalid name (bad characters before `:-`/`}`) raises `ValueError`.
  - A single `$` not followed by `$` or `{` is left as a literal `$` (e.g. `$5`).
- Resolution:
  - `env` is a mapping of str -> str (default to `os.environ` when `None`; non-string env values raise `ValueError`). Lookups see only `env`.
  - `${NAME}`: if `NAME` is absent from `env`, raise `ValueError` mentioning the name. If present and non-empty, expand its value recursively (so env values may reference other variables). If present and empty, substitute `""`.
  - `${NAME:-DEFAULT}`: if `NAME` is absent or its env value is empty, expand `DEFAULT`; otherwise expand the env value recursively.
  - Placeholder resolution is recursive through env values and defaults. A reference cycle (e.g. `A` -> `${B}` -> `${A}`, or a default that references its own missing variable) raises `ValueError`. Track the active resolution stack by variable name.
- Return the rendered structure. A string containing only placeholders may still produce a string result (no type coercion).

Example: `render_config({"host": "${HOST:-localhost}", "port": "${PORT}"}, {"PORT": "8080"})` -> `{"host": "localhost", "port": "8080"}`.
''',
    module='energy_templates',
    buggy=r'''
import copy

def render_config(config, env):
    if isinstance(config, dict):
        return {k: render_config(v, env) for k, v in config.items()}
    if isinstance(config, list):
        return [render_config(v, env) for v in config]
    if isinstance(config, str):
        out = config
        for key, value in env.items():
            out = out.replace('${' + key + '}', str(value))
        return out
    return copy.deepcopy(config)
''',
    fixed=r'''
import copy
import os
import re

_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _find_close(s, start):
    # start points just after '${'; return index of matching '}'
    depth = 1
    i = start
    while i < len(s):
        if s[i] == '$' and i + 1 < len(s) and s[i + 1] == '{':
            depth += 1
            i += 2
            continue
        if s[i] == '}':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError('unterminated placeholder')


def _expand(s, env, stack):
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch != '$':
            out.append(ch)
            i += 1
            continue
        if i + 1 < n and s[i + 1] == '$':
            out.append('$')
            i += 2
            continue
        if i + 1 < n and s[i + 1] == '{':
            end = _find_close(s, i + 2)
            body = s[i + 2:end]
            if ':-' in body:
                name, default = body.split(':-', 1)
            else:
                name, default = body, None
            if not _NAME_RE.match(name):
                raise ValueError('invalid placeholder name: ' + repr(name))
            if name in stack:
                raise ValueError('placeholder cycle at ' + name)
            if name in env:
                val = env[name]
                if not isinstance(val, str):
                    raise ValueError('environment value must be str: ' + name)
                if val == '' and default is not None:
                    rendered = _expand(default, env, stack + (name,))
                else:
                    rendered = _expand(val, env, stack + (name,))
            else:
                if default is None:
                    raise ValueError('undefined variable: ' + name)
                rendered = _expand(default, env, stack + (name,))
            out.append(rendered)
            i = end + 1
            continue
        out.append('$')
        i += 1
    return ''.join(out)


def render_config(config, env=None):
    env = os.environ if env is None else env
    if not isinstance(env, dict) and not hasattr(env, 'get'):
        raise ValueError('env must be a mapping')
    for k, v in env.items():
        if not isinstance(k, str) or not isinstance(v, str):
            raise ValueError('env must map str to str')

    def walk(node):
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        if isinstance(node, str):
            return _expand(node, env, ())
        return copy.deepcopy(node)

    return walk(config)
''',
    visible_test=r'''
import unittest
from energy_templates import render_config

class TestEnergyTemplates(unittest.TestCase):
    def test_basic_and_defaults(self):
        cfg = {'host': '${HOST:-localhost}', 'port': '${PORT}', 'nested': ['${MODE}', 5]}
        out = render_config(cfg, {'PORT': '8080', 'MODE': 'eco'})
        self.assertEqual(out, {'host': 'localhost', 'port': '8080', 'nested': ['eco', 5]})

    def test_empty_uses_default(self):
        out = render_config({'x': '${A:-fallback}'}, {'A': ''})
        self.assertEqual(out, {'x': 'fallback'})

    def test_escape(self):
        out = render_config({'a': '$${PORT}', 'b': '$$5'}, {'PORT': '1'})
        self.assertEqual(out, {'a': '${PORT}', 'b': '$5'})

    def test_missing_raises(self):
        with self.assertRaises(ValueError):
            render_config({'x': '${NOPE}'}, {})
''',
    hidden_test=r'''
import unittest
from energy_templates import render_config

class TestEnergyTemplatesHidden(unittest.TestCase):
    def test_recursive_env_and_cycle(self):
        out = render_config({'u': '${SCHEME}://${HOST}'},
                            {'SCHEME': 'grid', 'HOST': '${NODE}', 'NODE': 'n1'})
        self.assertEqual(out, {'u': 'grid://n1'})
        with self.assertRaises(ValueError):
            render_config({'x': '${A}'}, {'A': '${B}', 'B': '${A}'})
        with self.assertRaises(ValueError):
            render_config({'x': '${A:-${A}}'}, {})

    def test_nested_defaults(self):
        out = render_config({'x': '${A:-${B:-deep}}', 'y': '${A:-b${C}}'},
                            {'C': 'ok'})
        self.assertEqual(out, {'x': 'deep', 'y': 'bok'})

    def test_malformed(self):
        for text in ('${', '${}', '${bad-name}', '${A', '${1A}'):
            with self.assertRaises(ValueError):
                render_config({'x': text}, {})

    def test_escape_combinations_and_lone_dollar(self):
        out = render_config({'a': '$$${X}', 'b': '$$$$', 'c': 'cost $5'},
                            {'X': 'v'})
        self.assertEqual(out, {'a': '$v', 'b': '$$', 'c': 'cost $5'})

    def test_non_strings_and_no_mutation(self):
        original = {'a': True, 'b': None, 'c': 1.5, 'd': ['${X}', 2]}
        out = render_config(original, {'X': 'y'})
        self.assertEqual(out, {'a': True, 'b': None, 'c': 1.5, 'd': ['y', 2]})
        out['d'].append('z')
        self.assertEqual(original['d'], ['${X}', 2])

    def test_empty_without_default(self):
        self.assertEqual(render_config({'x': '[${A}]'}, {'A': ''}), {'x': '[]'})
        with self.assertRaises(ValueError):
            render_config({'x': '${A}'}, {'A': 5})
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-07 | factory | versioned schema upgrade chain
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-07',
    title='Factory controller: upgrade v1/v2 configs to validated v3 schema',
    prompt=r'''
Factory controller configurations have evolved through versions 1, 2, and 3.
Implement `upgrade_config(doc)` in `factory_schema.py`.

- `doc` must be a dict. `version` is optional and defaults to `1`; it must be an `int` (not `bool`) in {1, 2, 3}, otherwise raise `ValueError`. Input must not be mutated.
- Upgrade chain:
  - v1 -> v2:
    - Move legacy top-level `host` and `port` into `network.host` and `network.port`. `network` must be a dict if present. If both a legacy key and its destination key exist, raise `ValueError`. Remove the legacy keys.
    - Move legacy `mode` into `runtime.mode`, mapping `dev`->`development`, `prod`->`production`, `staging`->`staging`, `test`->`test` (case-sensitive). Unknown mode raises `ValueError`. If `runtime` exists it must be a dict. Conflict with existing `runtime.mode` raises `ValueError`. If `mode` is absent, set `runtime.mode` to `production` unless it already exists.
    - Legacy `debug` must be a bool; if present and `log_level` already exists, raise `ValueError`. Set `log_level` to `debug` when true else `info` (if neither `debug` nor `log_level` is present, default `info`). Remove `debug`.
    - Set `version` to 2.
  - v2 -> v3:
    - Move `log_level` (default `info` when missing) into `logging.level`. `logging` must be a dict if present; conflict with existing `logging.level` raises `ValueError`; invalid level (not in `debug`, `info`, `warning`, `error`) raises `ValueError`. Remove `log_level`.
    - Legacy `retries` must be an `int` (not `bool`) in 0..10. If `retries` is present and `retry` already exists, raise `ValueError`. If `retry` is absent, create `retry = {"count": retries_or_3, "backoff": "exponential"}`. Remove `retries`. If `retry` already exists, leave it for validation.
    - Set `version` to 3.
- After upgrading (or when input is already v3), validate v3 and return a deep copy:
  - `network`: dict with non-empty string `host` and `port` int (not bool) in 1..65535.
  - `runtime`: dict with `mode` in {`development`, `production`, `staging`, `test`}.
  - `logging`: dict with `level` in {`debug`, `info`, `warning`, `error`}.
  - `retry`: dict with `count` int (not bool) in 0..10 and `backoff` in {`fixed`, `linear`, `exponential`}.
  - `version` must equal 3.
- Extra unknown keys are preserved in the output. Validation failures raise `ValueError`.

Example: `{"version":1,"host":"h","port":8080,"mode":"dev","debug":true,"retries":2}` -> `{"version":3,"network":{"host":"h","port":8080},"runtime":{"mode":"development"},"logging":{"level":"debug"},"retry":{"count":2,"backoff":"exponential"}}`.
''',
    module='factory_schema',
    buggy=r'''
import copy

def upgrade_config(doc):
    if not isinstance(doc, dict):
        raise ValueError('doc must be dict')
    out = copy.deepcopy(doc)
    out['version'] = 3
    if 'host' in out and 'port' in out:
        out['network'] = {'host': out.pop('host'), 'port': out.pop('port')}
    return out
''',
    fixed=r'''
import copy

_MODES_V1 = {'dev': 'development', 'prod': 'production', 'staging': 'staging', 'test': 'test'}
_MODES = {'development', 'production', 'staging', 'test'}
_LEVELS = {'debug', 'info', 'warning', 'error'}
_BACKOFFS = {'fixed', 'linear', 'exponential'}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _v1_to_v2(d):
    network = d.get('network', {})
    if not isinstance(network, dict):
        raise ValueError('network must be dict')
    for key in ('host', 'port'):
        if key in d:
            if key in network:
                raise ValueError('conflict for network.' + key)
            network[key] = d.pop(key)
    d['network'] = network

    runtime = d.get('runtime', {})
    if not isinstance(runtime, dict):
        raise ValueError('runtime must be dict')
    if 'mode' in d:
        if 'mode' in runtime:
            raise ValueError('conflict for runtime.mode')
        raw_mode = d.pop('mode')
        if raw_mode not in _MODES_V1:
            raise ValueError('invalid mode')
        runtime['mode'] = _MODES_V1[raw_mode]
    else:
        runtime.setdefault('mode', 'production')
    d['runtime'] = runtime

    if 'debug' in d:
        debug = d.pop('debug')
        if not isinstance(debug, bool):
            raise ValueError('debug must be bool')
        if 'log_level' in d:
            raise ValueError('conflict: debug and log_level')
        d['log_level'] = 'debug' if debug else 'info'
    else:
        d.setdefault('log_level', 'info')
    d['version'] = 2


def _v2_to_v3(d):
    logging_cfg = d.get('logging', {})
    if not isinstance(logging_cfg, dict):
        raise ValueError('logging must be dict')
    level = d.pop('log_level', 'info')
    if level not in _LEVELS:
        raise ValueError('invalid log_level')
    if 'level' in logging_cfg:
        raise ValueError('conflict for logging.level')
    logging_cfg['level'] = level
    d['logging'] = logging_cfg

    if 'retries' in d:
        if 'retry' in d:
            raise ValueError('conflict: retries and retry')
        retries = d.pop('retries')
        if not _is_int(retries) or not (0 <= retries <= 10):
            raise ValueError('invalid retries')
        d['retry'] = {'count': retries, 'backoff': 'exponential'}
    else:
        d.setdefault('retry', {'count': 3, 'backoff': 'exponential'})
    d['version'] = 3


def _validate_v3(d):
    if d.get('version') != 3:
        raise ValueError('bad version')
    net = d.get('network')
    if not isinstance(net, dict):
        raise ValueError('network must be dict')
    if not isinstance(net.get('host'), str) or not net.get('host'):
        raise ValueError('invalid host')
    port = net.get('port')
    if not _is_int(port) or not (1 <= port <= 65535):
        raise ValueError('invalid port')
    runtime = d.get('runtime')
    if not isinstance(runtime, dict) or runtime.get('mode') not in _MODES:
        raise ValueError('invalid runtime.mode')
    logging_cfg = d.get('logging')
    if not isinstance(logging_cfg, dict) or logging_cfg.get('level') not in _LEVELS:
        raise ValueError('invalid logging.level')
    retry = d.get('retry')
    if not isinstance(retry, dict):
        raise ValueError('retry must be dict')
    count = retry.get('count')
    if not _is_int(count) or not (0 <= count <= 10):
        raise ValueError('invalid retry.count')
    if retry.get('backoff') not in _BACKOFFS:
        raise ValueError('invalid retry.backoff')
    return d


def upgrade_config(doc):
    if not isinstance(doc, dict):
        raise ValueError('doc must be dict')
    d = copy.deepcopy(doc)
    ver = d.get('version', 1)
    if not _is_int(ver) or ver not in (1, 2, 3):
        raise ValueError('unsupported version')
    if ver == 1:
        _v1_to_v2(d)
        ver = 2
    if ver == 2:
        _v2_to_v3(d)
        ver = 3
    return _validate_v3(d)
''',
    visible_test=r'''
import unittest
from factory_schema import upgrade_config

class TestFactorySchema(unittest.TestCase):
    def test_v1_full_chain(self):
        doc = {'version': 1, 'host': 'plc1', 'port': 502, 'mode': 'dev',
               'debug': True, 'retries': 2, 'site': 'line-a'}
        out = upgrade_config(doc)
        self.assertEqual(out, {
            'version': 3,
            'network': {'host': 'plc1', 'port': 502},
            'runtime': {'mode': 'development'},
            'logging': {'level': 'debug'},
            'retry': {'count': 2, 'backoff': 'exponential'},
            'site': 'line-a',
        })

    def test_v2_to_v3(self):
        doc = {'version': 2, 'network': {'host': 'h', 'port': 80},
               'runtime': {'mode': 'staging'}, 'log_level': 'warning', 'retries': 0}
        out = upgrade_config(doc)
        self.assertEqual(out['version'], 3)
        self.assertEqual(out['logging'], {'level': 'warning'})
        self.assertEqual(out['retry'], {'count': 0, 'backoff': 'exponential'})

    def test_v3_noop(self):
        doc = {'version': 3, 'network': {'host': 'h', 'port': 443},
               'runtime': {'mode': 'production'}, 'logging': {'level': 'info'},
               'retry': {'count': 3, 'backoff': 'linear'}}
        self.assertEqual(upgrade_config(doc), doc)

    def test_reject_future_version(self):
        with self.assertRaises(ValueError):
            upgrade_config({'version': 4})
''',
    hidden_test=r'''
import unittest
from factory_schema import upgrade_config

class TestFactorySchemaHidden(unittest.TestCase):
    def test_defaults_for_missing_optional_v1_fields(self):
        out = upgrade_config({'version': 1, 'host': 'h', 'port': 1})
        self.assertEqual(out['runtime'], {'mode': 'production'})
        self.assertEqual(out['logging'], {'level': 'info'})
        self.assertEqual(out['retry'], {'count': 3, 'backoff': 'exponential'})

    def test_conflicts(self):
        bad = [
            {'version': 1, 'host': 'a', 'port': 1, 'network': {'host': 'b'}},
            {'version': 1, 'host': 'a', 'port': 1, 'network': {'port': 2}},
            {'version': 1, 'host': 'a', 'port': 1, 'mode': 'dev',
             'runtime': {'mode': 'staging'}},
            {'version': 1, 'host': 'a', 'port': 1, 'debug': True, 'log_level': 'info'},
            {'version': 2, 'network': {'host': 'a', 'port': 1},
             'runtime': {'mode': 'test'}, 'log_level': 'info',
             'logging': {'level': 'debug'}},
            {'version': 2, 'network': {'host': 'a', 'port': 1},
             'runtime': {'mode': 'test'}, 'retries': 1,
             'retry': {'count': 1, 'backoff': 'fixed'}},
        ]
        for doc in bad:
            with self.assertRaises(ValueError):
                upgrade_config(doc)

    def test_invalid_versions_and_modes(self):
        for v in (0, 4, True, '2'):
            with self.assertRaises(ValueError):
                upgrade_config({'version': v, 'host': 'h', 'port': 1})
        for mode in ('develop', 'DEV', 3):
            with self.assertRaises(ValueError):
                upgrade_config({'version': 1, 'host': 'h', 'port': 1, 'mode': mode})

    def test_validation_bounds(self):
        base = {'version': 3, 'network': {'host': 'h', 'port': 80},
                'runtime': {'mode': 'test'}, 'logging': {'level': 'info'},
                'retry': {'count': 1, 'backoff': 'fixed'}}
        for mutate in (
            lambda d: d['network'].__setitem__('port', 0),
            lambda d: d['network'].__setitem__('port', 65536),
            lambda d: d['network'].__setitem__('port', True),
            lambda d: d['retry'].__setitem__('count', 11),
            lambda d: d['retry'].__setitem__('count', False),
            lambda d: d['retry'].__setitem__('backoff', 'random'),
            lambda d: d.clear(),
        ):
            import copy
            doc = copy.deepcopy(base)
            mutate(doc)
            with self.assertRaises(ValueError):
                upgrade_config(doc)

    def test_no_mutation_and_bool_retries_rejected(self):
        doc = {'version': 1, 'host': 'h', 'port': 80, 'retries': True}
        with self.assertRaises(ValueError):
            upgrade_config(doc)
        self.assertEqual(doc, {'version': 1, 'host': 'h', 'port': 80, 'retries': True})
        orig = {'version': 2, 'network': {'host': 'h', 'port': 80},
                'runtime': {'mode': 'test'}, 'log_level': 'info'}
        snapshot = repr(orig)
        upgrade_config(orig)
        self.assertEqual(repr(orig), snapshot)
''',
))

# ---------------------------------------------------------------------------
# B: config-migration-08 | school | environment variable overrides
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='config-migration-08',
    title='School portal: apply prefixed environment overrides with typed values',
    prompt=r'''
School portal deployment overrides JSON configuration through environment variables.
Implement `apply_overrides(config, env, prefix="SCHOOL_")` in `school_overrides.py`.

- `config` must be a dict; `env` must be a mapping of string keys to string values; `prefix` must be a string. Violations raise `ValueError`.
- Only keys in `env` starting with `prefix` (case-sensitive) are applied; all others are ignored. Process matching keys in lexicographic sorted order for deterministic conflict handling.
- The suffix after `prefix` must be non-empty. Convert it to lowercase and split on double underscore `__` into path segments. Every segment must be non-empty and match `^[a-z0-9_]+$`; otherwise raise `ValueError`.
- Value decoding (raw env value is a string):
  - `@str:<rest>` -> literal string `<rest>` (may be empty, contains no further decoding).
  - `@json:<rest>` -> parse `<rest>` with `json.loads`; invalid JSON raises `ValueError`.
  - Otherwise, try `json.loads(value)`: if it succeeds, use the decoded value (bool, int, float, null, list, dict, or quoted string); if it fails, use the raw string unchanged (including empty string).
- Apply segments as nested dict keys: create intermediate dicts as needed. If an intermediate value already exists and is not a dict, raise `ValueError`. Assigning a later override at a path whose ancestor is already a scalar raises `ValueError` (sorted processing means conflicts are deterministic).
- Deep-copy existing config and decoded values; never mutate `config` or `env`. Overrides may add new keys and replace existing scalar values. Return the resulting dict.

Example: with `prefix="SCHOOL_"`, `SCHOOL_DB__PORT="5432"` sets `db.port` to int 5432, and `SCHOOL_LABELS="[\\"a\\", \\"b\\"]"` sets `labels` to a list.
''',
    module='school_overrides',
    buggy=r'''
import copy

def apply_overrides(config, env, prefix="SCHOOL_"):
    out = copy.deepcopy(config)
    for key, value in env.items():
        if key.startswith(prefix):
            out[key[len(prefix):]] = value
    return out
''',
    fixed=r'''
import copy
import json
import re

_SEG_RE = re.compile(r'^[a-z0-9_]+$')


def _decode(raw):
    if raw.startswith('@str:'):
        return raw[5:]
    if raw.startswith('@json:'):
        try:
            return json.loads(raw[6:])
        except Exception as exc:
            raise ValueError('invalid @json value') from exc
    try:
        return json.loads(raw)
    except Exception:
        return raw


def apply_overrides(config, env, prefix="SCHOOL_"):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(prefix, str):
        raise ValueError('prefix must be str')
    if not hasattr(env, 'items'):
        raise ValueError('env must be mapping')
    for k, v in env.items():
        if not isinstance(k, str) or not isinstance(v, str):
            raise ValueError('env must map str to str')
    out = copy.deepcopy(config)
    for key in sorted(env):
        if not key.startswith(prefix):
            continue
        suffix = key[len(prefix):]
        if not suffix:
            raise ValueError('empty override suffix')
        parts = suffix.lower().split('__')
        for part in parts:
            if not part or not _SEG_RE.match(part):
                raise ValueError('invalid path segment: ' + repr(part))
        value = _decode(env[key])
        cur = out
        for seg in parts[:-1]:
            if seg not in cur:
                cur[seg] = {}
            elif not isinstance(cur[seg], dict):
                raise ValueError('override conflicts at ' + seg)
            cur = cur[seg]
        cur[parts[-1]] = copy.deepcopy(value)
    return out
''',
    visible_test=r'''
import unittest
from school_overrides import apply_overrides

class TestSchoolOverrides(unittest.TestCase):
    def test_nested_and_types(self):
        cfg = {'db': {'host': 'old', 'port': 1}, 'debug': False}
        env = {
            'SCHOOL_DB__PORT': '5432',
            'SCHOOL_DEBUG': 'true',
            'SCHOOL_TAGS': '["a", "b"]',
            'OTHER_DB__PORT': '9999',
        }
        out = apply_overrides(cfg, env)
        self.assertEqual(out, {
            'db': {'host': 'old', 'port': 5432},
            'debug': True,
            'tags': ['a', 'b'],
        })

    def test_raw_string_fallback(self):
        out = apply_overrides({}, {'SCHOOL_NAME': 'springfield high'})
        self.assertEqual(out, {'name': 'springfield high'})

    def test_conflict(self):
        with self.assertRaises(ValueError):
            apply_overrides({'db': 'flat'}, {'SCHOOL_DB__HOST': 'h'})
''',
    hidden_test=r'''
import unittest
from school_overrides import apply_overrides

class TestSchoolOverridesHidden(unittest.TestCase):
    def test_tags(self):
        out = apply_overrides({}, {
            'SCHOOL_CODE': '@str:123',
            'SCHOOL_BLOB': '@json:{"a": [1, 2]}',
            'SCHOOL_EMPTY': '',
            'SCHOOL_QUOTED': '"  spaced  "',
            'SCHOOL_NULL': 'null',
            'SCHOOL_FLOAT': '1.5',
        })
        self.assertEqual(out['code'], '123')
        self.assertEqual(out['blob'], {'a': [1, 2]})
        self.assertEqual(out['empty'], '')
        self.assertEqual(out['quoted'], '  spaced  ')
        self.assertIsNone(out['null'])
        self.assertEqual(out['float'], 1.5)

    def test_bad_json_tag_and_suffixes(self):
        with self.assertRaises(ValueError):
            apply_overrides({}, {'SCHOOL_X': '@json:{bad'})
        for key in ('SCHOOL_', 'SCHOOL___X', 'SCHOOL_X__', 'SCHOOL_A__B-C'):
            with self.assertRaises(ValueError):
                apply_overrides({}, {key: '1'})

    def test_custom_prefix_and_case(self):
        out = apply_overrides({'a': 1}, {'APP_MAX_RETRIES': '4', 'app_x': '2'}, prefix='APP_')
        self.assertEqual(out, {'a': 1, 'max_retries': 4})
        self.assertEqual(apply_overrides({'a': 1}, {'SCHOOLA': '2'}, prefix='SCHOOL_'), {'a': 1})

    def test_sorted_conflict_and_deep_copy(self):
        with self.assertRaises(ValueError):
            apply_overrides({}, {'SCHOOL_A__B': '1', 'SCHOOL_A': '2'})
        with self.assertRaises(ValueError):
            apply_overrides({}, {'SCHOOL_A': '2', 'SCHOOL_A__B': '1'})
        cfg = {'db': {'host': 'h'}}
        out = apply_overrides(cfg, {'SCHOOL_DB__HOST': 'new'})
        self.assertEqual(cfg['db']['host'], 'h')
        self.assertEqual(out['db']['host'], 'new')

    def test_non_mapping_and_non_string_env(self):
        with self.assertRaises(ValueError):
            apply_overrides([], {})
        with self.assertRaises(ValueError):
            apply_overrides({}, {'SCHOOL_A': 5})
''',
))

# ---------------------------------------------------------------------------
# B: json-to-env | banking | JSON -> env-file text
# ---------------------------------------------------------------------------
BANK_B.append(add(
    bank='B', task_id='json-to-env',
    title='Banking ledger: render JSON config as a Docker-style env file',
    prompt=r'''
Banking deployment tooling renders JSON settings into a flat env-file consumed by the container runtime.
Implement `render_env_file(config, prefix="BANK_")` in `banking_envfile.py`.

- `config` must be a dict. `prefix` must be a string that is either empty or matches `^[A-Z][A-Z0-9_]*_$`; otherwise `ValueError`.
- Nested dicts are flattened with `__` between path components. Each raw component must be a non-empty string. Normalize each component to an env segment by replacing every run of characters outside `[A-Za-z0-9]` with `_`, stripping leading/trailing `_`, and upper-casing; an empty result raises `ValueError`. Empty nested dicts contribute no variables.
- The final variable name is `prefix + "__".join(normalized_components)`. If two different paths normalize to the same variable name, raise `ValueError`.
- Value encoding (no quoting; the file format takes the text after `=` literally):
  - `None` -> omit the variable entirely.
  - `bool` -> `true` / `false`.
  - `int` -> decimal string.
  - `float` -> `repr(value)`; NaN/infinity raise `ValueError`.
  - `str` -> the string itself; a string containing `\n`, `\r`, or NUL raises `ValueError`. Empty string is allowed (line ends with `=`).
  - `list` -> comma-separated elements. Elements must be scalar (`str`, `int`, `float`, `bool`, `None`; nested list/dict raises `ValueError`). Encode each element like a scalar (`None` -> empty item), then escape `\` as `\\` and `,` as `\,`. Empty list -> empty value. Newline/CR checks apply to element strings too.
  - Any other value type raises `ValueError`.
- Emit one line `KEY=value\n` per variable, sorted lexicographically by full variable name. Return `""` when there are no variables. Do not mutate input.

Example: `render_env_file({"db": {"host": "db1", "tags": ["a,b", "c\\d"]}, "debug": False})` ->
`BANK_DB__HOST=db1\nBANK_DB__TAGS=a\\,b,c\\\\d\nBANK_DEBUG=false\n`.
''',
    module='banking_envfile',
    buggy=r'''
import json

def render_env_file(config, prefix="BANK_"):
    out = {}
    def walk(node, path):
        for key, value in node.items():
            p = path + [str(key)]
            if isinstance(value, dict):
                walk(value, p)
            else:
                out[prefix + '__'.join(p).upper()] = str(value)
    walk(config, [])
    return ''.join(f'{k}={v}\n' for k, v in sorted(out.items()))
''',
    fixed=r'''
import math
import re

_PREFIX_RE = re.compile(r'^(?:[A-Z][A-Z0-9_]*_)?$')


def _norm_seg(seg):
    if not isinstance(seg, str) or not seg:
        raise ValueError('key component must be non-empty str')
    out = re.sub(r'[^A-Za-z0-9]+', '_', seg).strip('_').upper()
    if not out:
        raise ValueError('empty normalized key component')
    return out


def _check_str(s):
    if any(c in s for c in ('\n', '\r', '\x00')):
        raise ValueError('newline or NUL in value')


def _scalar(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError('non-finite float')
        return repr(v)
    if isinstance(v, str):
        _check_str(v)
        return v
    raise ValueError('unsupported value type')


def _encode(v):
    if isinstance(v, list):
        parts = []
        for item in v:
            if isinstance(item, (dict, list)):
                raise ValueError('nested container in list')
            s = _scalar(item)
            s = s.replace('\\', '\\\\').replace(',', '\\,')
            parts.append(s)
        return ','.join(parts)
    if isinstance(v, dict):
        raise ValueError('nested dict passed as leaf')
    return _scalar(v)


def render_env_file(config, prefix="BANK_"):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(prefix, str) or not _PREFIX_RE.match(prefix):
        raise ValueError('invalid prefix')
    values = {}

    def walk(node, comps):
        for key, value in node.items():
            norm = _norm_seg(key)
            new_comps = comps + [norm]
            if isinstance(value, dict):
                walk(value, new_comps)
            else:
                if value is None:
                    continue
                name = prefix + '__'.join(new_comps)
                if name in values:
                    raise ValueError('variable collision: ' + name)
                values[name] = _encode(value)

    walk(config, [])
    return ''.join(f'{k}={values[k]}\n' for k in sorted(values))
''',
    visible_test=r'''
import unittest
from banking_envfile import render_env_file

class TestBankingEnvFile(unittest.TestCase):
    def test_basic_flatten_and_types(self):
        cfg = {'db': {'host': 'db1', 'port': 5432}, 'debug': False, 'ratio': 1.5, 'nothing': None}
        self.assertEqual(
            render_env_file(cfg),
            'BANK_DB__HOST=db1\nBANK_DB__PORT=5432\nBANK_DEBUG=false\nBANK_RATIO=1.5\n',
        )

    def test_list_escaping(self):
        cfg = {'db': {'tags': ['a,b', 'c\\d', None, True]}}
        self.assertEqual(
            render_env_file(cfg),
            'BANK_DB__TAGS=a\\,b,c\\\\d,,true\n',
        )

    def test_custom_prefix_and_empty(self):
        self.assertEqual(render_env_file({'x': 1}, prefix=''), 'X=1\n')
        self.assertEqual(render_env_file({}), '')

    def test_invalid_prefix(self):
        with self.assertRaises(ValueError):
            render_env_file({}, prefix='bank_')
''',
    hidden_test=r'''
import unittest
from banking_envfile import render_env_file

class TestBankingEnvFileHidden(unittest.TestCase):
    def test_key_normalization_and_collision(self):
        cfg = {'max-retries': 3, 'db': {'read-replica': 'r1'}}
        self.assertEqual(
            render_env_file(cfg, prefix='LEDGER_'),
            'LEDGER_DB__READ_REPLICA=r1\nLEDGER_MAX_RETRIES=3\n',
        )
        with self.assertRaises(ValueError):
            render_env_file({'a-b': 1, 'a_b': 2})
        with self.assertRaises(ValueError):
            render_env_file({'---': 1})

    def test_newline_and_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            render_env_file({'a': 'line1\nline2'})
        with self.assertRaises(ValueError):
            render_env_file({'a': ['ok', 'bad\r']})
        with self.assertRaises(ValueError):
            render_env_file({'a': float('inf')})
        with self.assertRaises(ValueError):
            render_env_file({'a': float('nan')})

    def test_nested_containers_in_list_and_other_types(self):
        with self.assertRaises(ValueError):
            render_env_file({'a': [1, [2]]})
        with self.assertRaises(ValueError):
            render_env_file({'a': [{'x': 1}]})
        with self.assertRaises(ValueError):
            render_env_file({'a': {1: 'x'}})
        with self.assertRaises(ValueError):
            render_env_file({'a': (1, 2)})

    def test_empty_list_empty_dict_and_empty_string(self):
        cfg = {'a': [], 'b': {}, 'c': {'d': {}}, 'e': ''}
        self.assertEqual(render_env_file(cfg, prefix=''), 'A=\nE=\n')

    def test_no_mutation_and_sorting(self):
        cfg = {'z': 1, 'a': {'b': [2, 3]}}
        snapshot = {'z': 1, 'a': {'b': [2, 3]}}
        out = render_env_file(cfg, prefix='')
        self.assertEqual(out, 'A__B=2,3\nZ=1\n')
        self.assertEqual(cfg, snapshot)
''',
))

BANK_C = []

# ---------------------------------------------------------------------------
# C: config-migration-02 | logistics | unit normalization
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-02',
    title='Logistics limits: normalize duration and byte-size settings',
    prompt=r'''
Logistics scheduling config contains human-readable durations and byte sizes.
Implement `normalize_limits(config)` in `logistics_limits.py`.

- `config` must be a dict; else raise `ValueError`. Do not mutate input.
- Return a deep copy where optional top-level `timeouts` and `sizes` dicts are normalized; all other top-level keys are preserved unchanged. If `timeouts` or `sizes` is present but not a dict, raise `ValueError`.
- `timeouts` values:
  - Strings are duration specs made of one or more `<number><unit>` tokens with optional whitespace anywhere (e.g. `"1h30m"`, `"2d 4h"`, `"500ms"`), units case-insensitive: `ms` (0.001 s), `s`, `m` (60 s), `h` (3600 s), `d` (86400 s). Number is a non-negative integer or decimal. No other text, a missing unit, or negative numbers raise `ValueError`. Return the total as a float number of seconds (zero allowed).
  - Numeric `int`/`float` values (not `bool`) are accepted as seconds; must be finite and >= 0; return as `float`. `bool`, NaN, infinity, negative numbers, or other types raise `ValueError`.
- `sizes` values:
  - Strings are `<number><unit>` with optional whitespace, units case-insensitive: `b` (1), `kb` (1000), `mb` (1000^2), `gb` (1000^3), `tb` (1000^4), `kib` (1024), `mib` (1024^2), `gib` (1024^3), `tib` (1024^4). Number is non-negative integer or decimal. Compute with exact decimal arithmetic; the result must be a whole number of bytes (otherwise raise `ValueError`), and return it as `int`. Negative, malformed, missing/unknown units raise `ValueError`.
  - Numeric `int`/`float` (not `bool`) are accepted as bytes, must be finite, >= 0, and integral; return as `int`. Non-integral floats, `bool`, NaN/inf, negatives, or other types raise `ValueError`.
- Normalized `timeouts` and `sizes` dicts preserve all keys they contain (keys are not otherwise validated).

Example: `{"timeouts": {"deadline": "1h30m"}, "sizes": {"pallet": "1.5KiB", "max": 2048}, "carrier": "rail"}` -> `{"timeouts": {"deadline": 5400.0}, "sizes": {"pallet": 1536, "max": 2048}, "carrier": "rail"}`.
''',
    module='logistics_limits',
    buggy=r'''
import copy

def normalize_limits(config):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    out = copy.deepcopy(config)
    if 'timeouts' in out:
        out['timeouts'] = {k: int(v) for k, v in out['timeouts'].items()}
    if 'sizes' in out:
        out['sizes'] = {k: int(v) for k, v in out['sizes'].items()}
    return out
''',
    fixed=r'''
import copy
import math
import re
from decimal import Decimal, InvalidOperation

_DUR_RE = re.compile(r'(\d+(?:\.\d+)?)(ms|s|m|h|d)', re.IGNORECASE)
_DUR_FACTORS = {'ms': Decimal('0.001'), 's': Decimal(1), 'm': Decimal(60),
                'h': Decimal(3600), 'd': Decimal(86400)}
_SIZE_RE = re.compile(r'^(\d+(?:\.\d+)?)\s*([a-z]+)$', re.IGNORECASE)
_SIZE_FACTORS = {
    'b': Decimal(1), 'kb': Decimal(1000) ** 1, 'mb': Decimal(1000) ** 2,
    'gb': Decimal(1000) ** 3, 'tb': Decimal(1000) ** 4,
    'kib': Decimal(1024) ** 1, 'mib': Decimal(1024) ** 2,
    'gib': Decimal(1024) ** 3, 'tib': Decimal(1024) ** 4,
}


def _number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError('not a number')
    if isinstance(v, float) and not math.isfinite(v):
        raise ValueError('non-finite number')
    if v < 0:
        raise ValueError('negative number')
    return v


def _duration(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(_number(v))
    if not isinstance(v, str):
        raise ValueError('bad duration type')
    s = re.sub(r'\s+', '', v).lower()
    if not s:
        raise ValueError('empty duration')
    total = Decimal(0)
    pos = 0
    for m in _DUR_RE.finditer(s):
        if m.start() != pos:
            raise ValueError('bad duration syntax')
        total += Decimal(m.group(1)) * _DUR_FACTORS[m.group(2)]
        pos = m.end()
    if pos != len(s):
        raise ValueError('bad duration syntax')
    return float(total)


def _size(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        val = _number(v)
        if isinstance(val, float):
            if not val.is_integer():
                raise ValueError('non-integral bytes')
            return int(val)
        return int(val)
    if not isinstance(v, str):
        raise ValueError('bad size type')
    m = _SIZE_RE.match(v.strip())
    if not m:
        raise ValueError('bad size syntax')
    unit = m.group(2).lower()
    if unit not in _SIZE_FACTORS:
        raise ValueError('unknown size unit')
    try:
        total = Decimal(m.group(1)) * _SIZE_FACTORS[unit]
    except InvalidOperation as exc:
        raise ValueError('bad numeric size') from exc
    if total < 0 or total != total.to_integral_value():
        raise ValueError('size must be a whole number of bytes')
    return int(total)


def normalize_limits(config):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    out = copy.deepcopy(config)
    if 'timeouts' in config:
        t = config['timeouts']
        if not isinstance(t, dict):
            raise ValueError('timeouts must be dict')
        out['timeouts'] = {k: _duration(v) for k, v in t.items()}
    if 'sizes' in config:
        s = config['sizes']
        if not isinstance(s, dict):
            raise ValueError('sizes must be dict')
        out['sizes'] = {k: _size(v) for k, v in s.items()}
    return out
''',
    visible_test=r'''
import unittest
from logistics_limits import normalize_limits

class TestLogisticsLimits(unittest.TestCase):
    def test_basic_units(self):
        cfg = {'timeouts': {'deadline': '1h30m', 'idle': 45}, 'sizes': {'pallet': '2KB', 'buf': '1MiB'}, 'route': ['a']}
        out = normalize_limits(cfg)
        self.assertEqual(out['timeouts'], {'deadline': 5400.0, 'idle': 45.0})
        self.assertEqual(out['sizes'], {'pallet': 2000, 'buf': 1048576})
        self.assertEqual(out['route'], ['a'])

    def test_compound_and_fractional_exact(self):
        out = normalize_limits({'timeouts': {'x': '500ms'}, 'sizes': {'y': '1.5KiB'}})
        self.assertEqual(out['timeouts']['x'], 0.5)
        self.assertEqual(out['sizes']['y'], 1536)

    def test_invalid_units(self):
        with self.assertRaises(ValueError):
            normalize_limits({'timeouts': {'x': '30'}})
        with self.assertRaises(ValueError):
            normalize_limits({'sizes': {'x': '1.5B'}})

    def test_input_not_mutated(self):
        cfg = {'timeouts': {'x': '1h'}}
        normalize_limits(cfg)
        self.assertEqual(cfg, {'timeouts': {'x': '1h'}})
''',
    hidden_test=r'''
import unittest
from logistics_limits import normalize_limits

class TestLogisticsLimitsHidden(unittest.TestCase):
    def test_duration_whitespace_case_and_sum(self):
        out = normalize_limits({'timeouts': {'a': '2d 4H', 'b': '30M10s', 'c': '0ms'}})
        self.assertEqual(out['timeouts'], {'a': 187200.0, 'b': 1810.0, 'c': 0.0})

    def test_duration_errors(self):
        for bad in ('-5s', '5', '1h-2m', 'abc', '', True, -1, float('nan'), float('inf'), []):
            with self.assertRaises(ValueError):
                normalize_limits({'timeouts': {'x': bad}})

    def test_size_binary_decimal_and_numeric(self):
        out = normalize_limits({'sizes': {'a': '1.1kb', 'b': '2 GiB', 'c': 1.0, 'd': 7}})
        self.assertEqual(out['sizes'], {'a': 1100, 'b': 2147483648, 'c': 1, 'd': 7})

    def test_size_errors(self):
        for bad in ('0.1b', '-1KB', '1XB', '10', '', True, 1.2, -3, float('nan'), {}):
            with self.assertRaises(ValueError):
                normalize_limits({'sizes': {'x': bad}})

    def test_container_types_and_deep_copy(self):
        with self.assertRaises(ValueError):
            normalize_limits({'timeouts': []})
        with self.assertRaises(ValueError):
            normalize_limits([])
        cfg = {'sizes': {'x': '1KB'}, 'nested': {'k': [1]}}
        out = normalize_limits(cfg)
        out['nested']['k'].append(2)
        self.assertEqual(cfg['nested']['k'], [1])
        self.assertEqual(normalize_limits({'other': '1h'}), {'other': '1h'})
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-03 | hospital | alias and deprecation migration
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-03',
    title='Hospital records: migrate deprecated dotted config aliases',
    prompt=r'''
Hospital configuration uses deprecated dotted keys that must be moved to new paths.
Implement `migrate_aliases(config, aliases)` in `hospital_aliases.py`.

- `config` must be a dict; `aliases` must be a dict mapping old dotted path strings to new dotted path strings. Violations raise `ValueError`.
- A dotted path is one or more non-empty segments separated by `.`; each segment must match `^[A-Za-z0-9_-]+$`. Old and new paths must differ.
- Validation (raise `ValueError`):
  - An old path may not be a proper prefix of another old path or of any new path, and no new path may be a proper prefix of an old path. Siblings may share prefixes on either side.
  - Two aliases may not have the same new path.
  - A new path may not equal any old path (including across aliases).
- Migration is based on the original config (not on keys created during this call):
  - For each alias sorted lexicographically by old path: if the old path is absent (intermediate missing or non-dict), skip it silently. If present, remove the value at the old path and prune ancestor dicts that become empty (never remove the root). Record warning string `"deprecated key <old> -> <new>"`.
  - If the new path already exists in the original config, or an intermediate component of the new path is a non-dict, raise `ValueError`.
  - Insert the moved value (scalar, list, or whole subtree) at the new path, creating intermediate dicts as needed. Preserve values deep-copied from input.
- Return `(migrated_config, warnings)`, where warnings is a list in the processing order (sorted by old path). Do not mutate `config` or `aliases`.

Example: `migrate_aliases({"db": {"user": "u"}, "host": "h"}, {"host": "net.host"})` -> `({"db": {"user": "u"}, "net": {"host": "h"}}, ["deprecated key host -> net.host"])`.
''',
    module='hospital_aliases',
    buggy=r'''
import copy

def migrate_aliases(config, aliases):
    out = copy.deepcopy(config)
    warnings = []
    for old, new in aliases.items():
        parts = old.split('.')
        cur = out
        for p in parts[:-1]:
            cur = cur.get(p, {})
        if parts[-1] in cur:
            val = cur.pop(parts[-1])
            out[new] = val
            warnings.append('deprecated key %s -> %s' % (old, new))
    return out, warnings
''',
    fixed=r'''
import copy
import re

_SEG_RE = re.compile(r'^[A-Za-z0-9_-]+$')


def _parse_path(path, label):
    if not isinstance(path, str) or not path:
        raise ValueError('invalid ' + label)
    segs = path.split('.')
    for s in segs:
        if not s or not _SEG_RE.match(s):
            raise ValueError('invalid ' + label + ': ' + repr(path))
    return segs


def _is_prefix(a, b):
    return len(a) < len(b) and b[:len(a)] == a


def _get(container, segs):
    cur = container
    for s in segs:
        if not isinstance(cur, dict) or s not in cur:
            return False, None
        cur = cur[s]
    return True, cur


def _remove(container, segs):
    parents = []
    cur = container
    for s in segs[:-1]:
        parents.append((cur, s))
        cur = cur[s]
    del cur[segs[-1]]
    for parent, key in reversed(parents):
        if key in parent and isinstance(parent[key], dict) and not parent[key]:
            del parent[key]
        else:
            break


def _set(container, segs, value):
    cur = container
    for s in segs[:-1]:
        if s not in cur:
            cur[s] = {}
        elif not isinstance(cur[s], dict):
            raise ValueError('target conflict at ' + s)
        cur = cur[s]
    last = segs[-1]
    if last in cur:
        raise ValueError('target exists: ' + '.'.join(segs))
    cur[last] = copy.deepcopy(value)


def migrate_aliases(config, aliases):
    if not isinstance(config, dict) or not isinstance(aliases, dict):
        raise ValueError('config and aliases must be dicts')
    parsed = []
    for old, new in aliases.items():
        if not isinstance(old, str) or not isinstance(new, str):
            raise ValueError('alias paths must be strings')
        oseg = _parse_path(old, 'old path')
        nseg = _parse_path(new, 'new path')
        if oseg == nseg:
            raise ValueError('old and new paths equal')
        parsed.append((old, new, oseg, nseg))
    for i, (old, new, oseg, nseg) in enumerate(parsed):
        for j, (old2, new2, oseg2, nseg2) in enumerate(parsed):
            if i != j:
                if _is_prefix(oseg, oseg2) or _is_prefix(oseg2, oseg):
                    raise ValueError('overlapping old paths')
            if _is_prefix(oseg, nseg2) or _is_prefix(nseg2, oseg):
                raise ValueError('old/new path overlap')
            if i < j and nseg == nseg2:
                raise ValueError('duplicate new path')
            if nseg == oseg2:
                raise ValueError('new path equals old path')
    out = copy.deepcopy(config)
    warnings = []
    for old, new, oseg, nseg in sorted(parsed, key=lambda x: x[0]):
        exists, value = _get(config, oseg)
        if not exists:
            continue
        target_exists, _ = _get(config, nseg)
        if target_exists:
            raise ValueError('target already exists: ' + new)
        _remove(out, oseg)
        _set(out, nseg, value)
        warnings.append('deprecated key %s -> %s' % (old, new))
    return out, warnings
''',
    visible_test=r'''
import unittest
from hospital_aliases import migrate_aliases

class TestHospitalAliases(unittest.TestCase):
    def test_basic_move_and_warning(self):
        cfg = {'host': 'h1', 'db': {'user': 'u'}}
        out, warnings = migrate_aliases(cfg, {'host': 'net.host'})
        self.assertEqual(out, {'net': {'host': 'h1'}, 'db': {'user': 'u'}})
        self.assertEqual(warnings, ['deprecated key host -> net.host'])

    def test_missing_old_is_skipped(self):
        out, warnings = migrate_aliases({'a': 1}, {'x.y': 'z'})
        self.assertEqual(out, {'a': 1})
        self.assertEqual(warnings, [])

    def test_prune_empty_parent(self):
        cfg = {'old': {'deep': {'k': 1}}, 'keep': {'v': 2}}
        out, warnings = migrate_aliases(cfg, {'old.deep.k': 'new.k'})
        self.assertEqual(out, {'keep': {'v': 2}, 'new': {'k': 1}})
        self.assertEqual(len(warnings), 1)

    def test_target_exists_conflict(self):
        with self.assertRaises(ValueError):
            migrate_aliases({'a': 1, 'b': 2}, {'a': 'b'})
''',
    hidden_test=r'''
import unittest
from hospital_aliases import migrate_aliases

class TestHospitalAliasesHidden(unittest.TestCase):
    def test_overlap_and_duplicate_validation(self):
        bad_aliases = [
            {'a': 'b', 'a.c': 'd'},
            {'a': 'a.b'},
            {'a.b': 'a'},
            {'a': 'x', 'b': 'x'},
            {'a': 'b', 'b': 'c'},
            {'a..b': 'c'},
            {'a': 'bad path'},
            {'a': 'a'},
        ]
        for aliases in bad_aliases:
            with self.assertRaises(ValueError):
                migrate_aliases({'other': 1}, aliases)

    def test_siblings_and_subtree_move(self):
        cfg = {'old': {'a': 1, 'b': 2}, 'keep': 0}
        out, warnings = migrate_aliases(cfg, {'old.a': 'new.a', 'old.b': 'new.b'})
        self.assertEqual(out, {'new': {'a': 1, 'b': 2}, 'keep': 0})
        self.assertEqual(warnings, ['deprecated key old.a -> new.a', 'deprecated key old.b -> new.b'])
        out, warnings = migrate_aliases({'sub': {'x': [1, 2]}}, {'sub': 'moved'})
        self.assertEqual(out, {'moved': {'x': [1, 2]}})
        self.assertEqual(warnings, ['deprecated key sub -> moved'])

    def test_intermediate_scalar_target_conflict(self):
        with self.assertRaises(ValueError):
            migrate_aliases({'a': 1, 'b': 'scalar'}, {'a': 'b.c'})
        # old missing but target scalar: skip still applies
        out, warnings = migrate_aliases({'b': 'scalar'}, {'a': 'b.c'})
        self.assertEqual(out, {'b': 'scalar'})
        self.assertEqual(warnings, [])

    def test_sorted_warnings_and_no_mutation(self):
        cfg = {'z': 1, 'a': 2, 'nest': {'x': 3}}
        snapshot = {'z': 1, 'a': 2, 'nest': {'x': 3}}
        out, warnings = migrate_aliases(cfg, {'z': 'zb', 'nest.x': 'nx', 'a': 'aa'})
        self.assertEqual(warnings, [
            'deprecated key a -> aa',
            'deprecated key nest.x -> nx',
            'deprecated key z -> zb',
        ])
        self.assertEqual(out, {'zb': 1, 'aa': 2, 'nx': 3})
        self.assertEqual(cfg, snapshot)
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-04 | museum | XML config -> JSON structure
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-04',
    title='Museum catalog: convert XML configuration to JSON-compatible dicts',
    prompt=r'''
Museum exhibit metadata is stored in XML; the new catalog API consumes JSON-compatible Python structures.
Implement `xml_to_config(xml_text, list_tags=())` in `museum_xml.py`.

- Parse `xml_text` with the standard library XML parser. Malformed XML or non-string input raises `ValueError`.
- Return `{root_tag: converted_root}`. Conversion of an element `e`:
  - Start with a dict of `e.attrib` (attribute names and values kept as strings, not stripped), plus `"#text"` set to `e.text.strip()` when the stripped text is non-empty.
  - If `e` has no child elements: return the attribute dict (with optional `#text`) if it has attributes or `#text`; otherwise return the stripped text string when non-empty; otherwise return `None`.
  - If `e` has child elements: convert children in document order. Repeated sibling tags become a list of their converted values in order. Non-repeated tags map to a single converted value. Store these under the tag name in the element dict alongside attributes and optional `#text`. Tail text after child elements is ignored.
- `list_tags` is an iterable of tag names for which the converted value is always a list, even for a single occurrence. This applies to elements anywhere in the tree, including the root (so the root result value is wrapped in a list) and to repeated tags (repeated tags are already a list). Accept any iterable of tag-name strings; duplicate names are ignored.
- Empty elements with no attributes become `None`; whitespace-only text is treated as empty. Numeric-looking text stays a string.

Example: `<config host="h1"><port>8080</port><tag>a</tag><tag>b</tag></config>` -> `{"config": {"host": "h1", "port": "8080", "tag": ["a", "b"]}}`.
''',
    module='museum_xml',
    buggy=r'''
import xml.etree.ElementTree as ET

def xml_to_config(xml_text, list_tags=()):
    root = ET.fromstring(xml_text)
    out = {}
    for child in root:
        out[child.tag] = (child.text or '').strip()
    return {root.tag: out}
''',
    fixed=r'''
import xml.etree.ElementTree as ET


def xml_to_config(xml_text, list_tags=()):
    if not isinstance(xml_text, str):
        raise ValueError('xml_text must be str')
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError('malformed xml') from exc
    force_list = set(list_tags)

    def convert(elem):
        attrs = dict(elem.attrib)
        text = (elem.text or '').strip()
        children = list(elem)
        if not children:
            if attrs:
                node = attrs
                if text:
                    node['#text'] = text
                return node
            return text if text else None
        node = dict(attrs)
        if text:
            node['#text'] = text
        groups = {}
        for child in children:
            val = convert(child)
            tag = child.tag
            if tag in groups:
                if not isinstance(groups[tag], list):
                    groups[tag] = [groups[tag]]
                groups[tag].append(val)
            elif tag in force_list:
                groups[tag] = [val]
            else:
                groups[tag] = val
        node.update(groups)
        return node

    value = convert(root)
    if root.tag in force_list and not isinstance(value, list):
        value = [value]
    return {root.tag: value}
''',
    visible_test=r'''
import unittest
from museum_xml import xml_to_config

class TestMuseumXml(unittest.TestCase):
    def test_children_and_repeats(self):
        xml = '<exhibit id="e1"><title>Wings</title><room>A</room><room>B</room></exhibit>'
        self.assertEqual(xml_to_config(xml), {
            'exhibit': {'id': 'e1', 'title': 'Wings', 'room': ['A', 'B']}
        })

    def test_attributes_text_and_empty(self):
        xml = '<root><item code="7"> hello </item><empty>  </empty><flag on="yes"/></root>'
        self.assertEqual(xml_to_config(xml), {
            'root': {'item': {'code': '7', '#text': 'hello'}, 'empty': None, 'flag': {'on': 'yes'}}
        })

    def test_malformed(self):
        with self.assertRaises(ValueError):
            xml_to_config('<root><a></root>')
''',
    hidden_test=r'''
import unittest
from museum_xml import xml_to_config

class TestMuseumXmlHidden(unittest.TestCase):
    def test_force_list_single_and_nested(self):
        xml = '<root><item><name>a</name></item><tag>x</tag></root>'
        self.assertEqual(xml_to_config(xml, list_tags=('item', 'tag')), {
            'root': {'item': [{'name': 'a'}], 'tag': ['x']}
        })
        self.assertEqual(xml_to_config('<tag>a</tag>', list_tags={'tag'}), {'tag': ['a']})

    def test_mixed_text_and_attrs(self):
        xml = '<root lang="en">intro<item>1</item>tail<item>2</item></root>'
        self.assertEqual(xml_to_config(xml), {
            'root': {'lang': 'en', '#text': 'intro', 'item': ['1', '2']}
        })

    def test_whitespace_none_and_numbers_strings(self):
        xml = '<root><a>  </a><b>123</b><c/><d x="1"> </d></root>'
        self.assertEqual(xml_to_config(xml), {
            'root': {'a': None, 'b': '123', 'c': None, 'd': {'x': '1'}}
        })

    def test_deep_repeat_and_list_tags_repeated(self):
        xml = '<root><group><n>1</n><n>2</n></group><group><n>3</n></group></root>'
        out = xml_to_config(xml, list_tags=('group',))
        self.assertEqual(out, {'root': {'group': [
            {'n': ['1', '2']}, {'n': '3'}
        ]}})
        xml2 = '<root><t>a</t><t>b</t></root>'
        self.assertEqual(xml_to_config(xml2, list_tags=('t',)), {'root': {'t': ['a', 'b']}})

    def test_non_string_and_bad_xml(self):
        with self.assertRaises(ValueError):
            xml_to_config(b'<root/>')
        with self.assertRaises(ValueError):
            xml_to_config('not xml')
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-05 | railway | block config parser
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-05',
    title='Railway routes: parse legacy route blocks into JSON config',
    prompt=r'''
Railway routing config uses a small block format that must be converted to JSON.
Implement `parse_routes(text)` in `railway_routes.py`.

- Lines are stripped. Blank lines and lines whose first non-space character is `#` are ignored. Inline comments are not stripped.
- Top-level format: `route <name> {` on one line (flexible whitespace between tokens, nothing else after `{`). Route names match `[A-Za-z0-9_.-]+`. A duplicate route name raises `ValueError`.
- Blocks are closed by a line containing only `}`. Nested blocks and any content outside `route ... {` / `}` blocks raise `ValueError`. An unclosed block at end of input raises `ValueError`.
- Inside a block each line must be `key = value` (first `=` separates; whitespace around key/value trimmed). Keys match `[A-Za-z_][A-Za-z0-9_.-]*`. Empty key/value or duplicate key within the same route raises `ValueError`.
- Value parsing:
  - Double-quoted string `"..."` with escapes `\`, `"`, `
`, `
`, `	`; unknown escapes or unterminated quotes raise `ValueError`.
  - List `[ ... ]`: comma-separated scalar values (same scalar syntax: quoted string, bool, number, null, or bare string). Nested lists are not allowed. Empty list `[]` is valid. Empty items, trailing commas, missing `]`, or nested lists raise `ValueError`.
  - `true` -> `True`, `false` -> `False`, `null` -> `None` (exact lowercase).
  - Integer regex `^[+-]?\d+$` -> `int`; decimal/scientific float -> `float`.
  - Any other non-empty text is a bare string.
- Return `{route_name: {key: value}}` in file order. Do not include braces/comments.

Example: `route api {\n  upstream = "http://r1:8080"\n  tags = [fast, "a,b"]\n  retries = 2\n}` -> `{"api": {"upstream": "http://r1:8080", "tags": ["fast", "a,b"], "retries": 2}}`.
''',
    module='railway_routes',
    buggy=r'''
import re

def parse_routes(text):
    out = {}
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('route ') and line.endswith('{'):
            cur = line.split()[1]
            out[cur] = {}
        elif line == '}':
            cur = None
        elif cur and '=' in line:
            k, v = line.split('=', 1)
            out[cur][k.strip()] = v.strip()
    return out
''',
    fixed=r'''
import re

_ROUTE_RE = re.compile(r'^route\s+([A-Za-z0-9_.-]+)\s*\{\s*$')
_KEY_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_.-]*$')
_INT_RE = re.compile(r'^[+-]?\d+$')
_FLOAT_RE = re.compile(r'^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)$')


def _parse_quoted_at(s, i):
    # s[i] == '"'; return (value, next_index)
    out = []
    i += 1
    n = len(s)
    escapes = {'\\': '\\', '"': '"', 'n': '\n', 'r': '\r', 't': '\t'}
    while i < n:
        ch = s[i]
        if ch == '"':
            return ''.join(out), i + 1
        if ch == '\\':
            if i + 1 >= n:
                raise ValueError('bad escape')
            nxt = s[i + 1]
            if nxt not in escapes:
                raise ValueError('unknown escape')
            out.append(escapes[nxt])
            i += 2
        else:
            out.append(ch)
            i += 1
    raise ValueError('unterminated quote')


def _parse_scalar(v):
    if v == '':
        raise ValueError('empty value')
    if v.startswith('"'):
        val, end = _parse_quoted_at(v, 0)
        if end != len(v):
            raise ValueError('trailing text after quote')
        return val
    if v == 'true':
        return True
    if v == 'false':
        return False
    if v == 'null':
        return None
    if _INT_RE.match(v):
        return int(v)
    if _FLOAT_RE.match(v):
        return float(v)
    if v.startswith('['):
        raise ValueError('nested list not allowed')
    return v


def _parse_list(inner):
    if inner.strip() == '':
        return []
    items = []
    i = 0
    n = len(inner)
    while i <= n:
        while i < n and inner[i].isspace():
            i += 1
        if i >= n:
            raise ValueError('empty list item')
        if inner[i] == '"':
            val, i = _parse_quoted_at(inner, i)
            while i < n and inner[i].isspace():
                i += 1
            if i < n and inner[i] != ',':
                raise ValueError('bad list syntax')
            items.append(val)
        else:
            start = i
            while i < n and inner[i] != ',':
                if inner[i] == '[' or inner[i] == ']':
                    raise ValueError('nested or bad list')
                i += 1
            token = inner[start:i].strip()
            if token == '':
                raise ValueError('empty list item')
            items.append(_parse_scalar(token))
        if i >= n:
            break
        # inner[i] == ','
        i += 1
        if i >= n or inner[i:].strip() == '':
            raise ValueError('trailing comma')
    return items


def _parse_value(raw):
    v = raw.strip()
    if v == '':
        raise ValueError('empty value')
    if v.startswith('['):
        if not v.endswith(']'):
            raise ValueError('unterminated list')
        return _parse_list(v[1:-1])
    return _parse_scalar(v)


def parse_routes(text):
    if not isinstance(text, str):
        raise ValueError('text must be str')
    routes = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if current is None:
            m = _ROUTE_RE.match(line)
            if not m:
                raise ValueError('expected route block: ' + line)
            name = m.group(1)
            if name in routes:
                raise ValueError('duplicate route: ' + name)
            routes[name] = {}
            current = routes[name]
            continue
        if line == '}':
            current = None
            continue
        if '{' in line or '}' in line or line.startswith('route '):
            raise ValueError('unexpected block syntax')
        if '=' not in line:
            raise ValueError('expected key = value')
        key, raw_val = line.split('=', 1)
        key = key.strip()
        if not key or not _KEY_RE.match(key):
            raise ValueError('invalid key')
        if key in current:
            raise ValueError('duplicate key: ' + key)
        current[key] = _parse_value(raw_val)
    if current is not None:
        raise ValueError('unclosed route block')
    return routes
''',
    visible_test=r'''
import unittest
from railway_routes import parse_routes

class TestRailwayRoutes(unittest.TestCase):
    def test_basic_block(self):
        text = """
        # routes
        route api {
          upstream = "http://r1:8080"
          retries = 2
          tags = [fast, "a,b", 3]
          debug = true
        }
        route static {
          root = /var/www
        }
        """
        self.assertEqual(parse_routes(text), {
            'api': {'upstream': 'http://r1:8080', 'retries': 2,
                    'tags': ['fast', 'a,b', 3], 'debug': True},
            'static': {'root': '/var/www'},
        })

    def test_duplicate_route_or_key(self):
        with self.assertRaises(ValueError):
            parse_routes('route a {\n x = 1\n}\nroute a {\n y = 2\n}')
        with self.assertRaises(ValueError):
            parse_routes('route a {\n x = 1\n x = 2\n}')

    def test_unclosed_and_stray(self):
        with self.assertRaises(ValueError):
            parse_routes('route a {\n x = 1')
        with self.assertRaises(ValueError):
            parse_routes('x = 1')
''',
    hidden_test=r'''
import unittest
from railway_routes import parse_routes

class TestRailwayRoutesHidden(unittest.TestCase):
    def test_escapes_and_lists(self):
        text = 'route a {\n msg = "line1\\n\\\"q\\\"\\\\"\n l = []\n m = [null, false, -2, 1.5, "x,y"]\n}'
        out = parse_routes(text)
        self.assertEqual(out['a']['msg'], 'line1\n"q"\\')
        self.assertEqual(out['a']['l'], [])
        self.assertEqual(out['a']['m'], [None, False, -2, 1.5, 'x,y'])

    def test_quoted_comma_and_bad_escapes(self):
        self.assertEqual(parse_routes('route a {\n s = "a,b"\n}')['a']['s'], 'a,b')
        for text in ('route a {\n s = "bad\\q"\n}', 'route a {\n s = "open\n}',
                     'route a {\n s = "x" extra\n}'):
            with self.assertRaises(ValueError):
                parse_routes(text)

    def test_bad_lists(self):
        for val in ('[a,]', '[a,,b]', '[[1]]', '[a', '[a b]extra]'):
            with self.assertRaises(ValueError):
                parse_routes('route a {\n x = ' + val + '\n}')

    def test_structure_errors(self):
        bad = [
            'route a {\nroute b {\n}',
            'route a {\n}\n}',
            'route a { x = 1\n}',
            'route a {\n bad key = 1\n}',
            'route a {\n = 1\n}',
            'route a b {\n}',
            'route a {\n x = 1\n y\n}',
        ]
        for text in bad:
            with self.assertRaises(ValueError):
                parse_routes(text)

    def test_scalars_and_comments(self):
        text = '\n# c\nroute r-1.a {\n a = true\n b = FALSE\n c = null\n d = .5\n e = 1e2\n f = x=y\n}'
        out = parse_routes(text)['r-1.a']
        self.assertIs(out['a'], True)
        self.assertEqual(out['b'], 'FALSE')
        self.assertIsNone(out['c'])
        self.assertEqual(out['d'], 0.5)
        self.assertEqual(out['e'], 100.0)
        self.assertEqual(out['f'], 'x=y')
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-06 | solar | endpoint spec parser
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-06',
    title='Solar monitoring: parse legacy endpoint specs into structured config',
    prompt=r'''
Solar monitoring endpoints are stored as URL-style spec strings.
Implement `parse_endpoint(spec)` in `solar_endpoints.py`.

- `spec` must be a string; strip surrounding whitespace and reject empty strings or any internal whitespace with `ValueError`.
- Syntax: `<scheme>://<authority>[<path>][?<query>][#<fragment>]`. `scheme` matches `[A-Za-z][A-Za-z0-9+.-]*` and is returned lowercased. Missing `://` or invalid scheme raises `ValueError`.
- Authority is `[userinfo@]hostport` (split at the last `@` if present). `userinfo` is `username[:password]`; username/password are percent-decoded with `urllib.parse.unquote` (do not convert `+` to space). An empty username when `@` is present raises `ValueError`; password may be empty and is then `""`; missing colon means password is `None`.
- `hostport`:
  - Hyphenated host without brackets, or IPv6 literal in brackets `[::1]`. Bracketed form returns host without brackets. Unbracketed host with more than one `:` or stray brackets raises `ValueError`. Host must be non-empty.
  - Port after `:` must be all digits and in 1..65535, else `ValueError`. An explicit `:` with empty port raises `ValueError`. If no port is given, use default ports: `http` 80, `https` 443, `postgres` 5432, `redis` 6379, `amqp` 5672, `amqps` 5671, `ssh` 22; unknown schemes get `None`.
- Path is everything from the first `/` after the authority up to `?`/`#`, including that slash, percent-decoded; empty if absent. Fragment is `None` if there is no `#`, otherwise the percent-decoded text after `#` (may be empty).
- Query: split on `&` (ignore empty segments); each segment splits on the first `=` into key/value (no `=` means value `""`, and an empty key is allowed), percent-decode both with `unquote`, and group repeated keys into a list in order. Empty query (`?` or absent) gives `{}`.
- Return dict keys exactly: `scheme`, `username`, `password`, `host`, `port`, `path`, `query`, `fragment`.

Example: `parse_endpoint("HTTPS://u:p%2F1@[2001:db8::1]:8443/a%20b?x=1&x=2&y#frag")` -> scheme `https`, username `u`, password `p/1`, host `2001:db8::1`, port 8443, path `/a b`, query `{"x": ["1", "2"], "y": [""]}`, fragment `frag`.
''',
    module='solar_endpoints',
    buggy=r'''
from urllib.parse import urlparse

def parse_endpoint(spec):
    u = urlparse(spec)
    return {
        'scheme': u.scheme,
        'username': u.username,
        'password': u.password,
        'host': u.hostname,
        'port': u.port,
        'path': u.path,
        'query': dict(u.query_params()) if hasattr(u, 'query_params') else {},
        'fragment': u.fragment or None,
    }
''',
    fixed=r'''
import re
from urllib.parse import unquote

_SCHEME_RE = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*$')
_DEFAULT_PORTS = {'http': 80, 'https': 443, 'postgres': 5432, 'redis': 6379,
                  'amqp': 5672, 'amqps': 5671, 'ssh': 22}


def parse_endpoint(spec):
    if not isinstance(spec, str):
        raise ValueError('spec must be str')
    s = spec.strip()
    if not s or any(c.isspace() for c in s):
        raise ValueError('invalid whitespace')
    if '://' not in s:
        raise ValueError('missing scheme separator')
    scheme, rest = s.split('://', 1)
    if not _SCHEME_RE.match(scheme):
        raise ValueError('invalid scheme')
    scheme_low = scheme.lower()

    if '#' in rest:
        before, frag_raw = rest.split('#', 1)
        fragment = unquote(frag_raw)
    else:
        before, fragment = rest, None
    if '?' in before:
        before_q, query_raw = before.split('?', 1)
    else:
        before_q, query_raw = before, ''
    if '/' in before_q:
        authority, path_raw = before_q.split('/', 1)
        path_raw = '/' + path_raw
    else:
        authority, path_raw = before_q, ''
    path = unquote(path_raw)

    if not authority:
        raise ValueError('missing host')
    username = password = None
    if '@' in authority:
        userinfo, hostport = authority.rsplit('@', 1)
        if ':' in userinfo:
            user_raw, pass_raw = userinfo.split(':', 1)
            username = unquote(user_raw)
            password = unquote(pass_raw)
        else:
            username = unquote(userinfo)
        if not username:
            raise ValueError('empty username')
    else:
        hostport = authority

    if not hostport:
        raise ValueError('missing host')
    if hostport.startswith('['):
        end = hostport.find(']')
        if end == -1:
            raise ValueError('bad ipv6 host')
        host = hostport[1:end]
        tail = hostport[end + 1:]
        if not host:
            raise ValueError('empty host')
        if tail == '':
            port_text = None
        elif tail.startswith(':'):
            port_text = tail[1:]
            if port_text == '':
                raise ValueError('empty port')
        else:
            raise ValueError('bad ipv6 tail')
    else:
        if '[' in hostport or ']' in hostport:
            raise ValueError('stray bracket')
        if hostport.count(':') > 1:
            raise ValueError('unbracketed ipv6')
        if ':' in hostport:
            host, port_text = hostport.split(':', 1)
            if port_text == '':
                raise ValueError('empty port')
        else:
            host, port_text = hostport, None
        if not host:
            raise ValueError('empty host')

    if port_text is None:
        port = _DEFAULT_PORTS.get(scheme_low)
    else:
        if not port_text.isdigit():
            raise ValueError('bad port')
        port = int(port_text)
        if not (1 <= port <= 65535):
            raise ValueError('port out of range')

    query = {}
    if query_raw:
        for pair in query_raw.split('&'):
            if pair == '':
                continue
            if '=' in pair:
                k, v = pair.split('=', 1)
            else:
                k, v = pair, ''
            k = unquote(k)
            v = unquote(v)
            query.setdefault(k, []).append(v)

    return {
        'scheme': scheme_low,
        'username': username,
        'password': password,
        'host': host,
        'port': port,
        'path': path,
        'query': query,
        'fragment': fragment,
    }
''',
    visible_test=r'''
import unittest
from solar_endpoints import parse_endpoint

class TestSolarEndpoints(unittest.TestCase):
    def test_http_with_auth_and_query(self):
        out = parse_endpoint('http://user:p%40ss@host.local:8080/api?x=1&y=2#top')
        self.assertEqual(out, {
            'scheme': 'http', 'username': 'user', 'password': 'p@ss',
            'host': 'host.local', 'port': 8080, 'path': '/api',
            'query': {'x': ['1'], 'y': ['2']}, 'fragment': 'top',
        })

    def test_default_port_and_no_userinfo(self):
        out = parse_endpoint('https://api.example')
        self.assertEqual(out['port'], 443)
        self.assertIsNone(out['username'])
        self.assertIsNone(out['password'])
        self.assertEqual(out['path'], '')
        self.assertEqual(out['query'], {})
        self.assertIsNone(out['fragment'])

    def test_ipv6(self):
        out = parse_endpoint('tcp://[2001:db8::1]:9000')
        self.assertEqual(out['host'], '2001:db8::1')
        self.assertEqual(out['port'], 9000)
        self.assertIsNone(parse_endpoint('tcp://h')['port'])

    def test_errors(self):
        for spec in ('', 'http://', 'http://host:99999', 'http://host:abc', '//host'):
            with self.assertRaises(ValueError):
                parse_endpoint(spec)
''',
    hidden_test=r'''
import unittest
from solar_endpoints import parse_endpoint

class TestSolarEndpointsHidden(unittest.TestCase):
    def test_repeated_query_and_plus_and_blank(self):
        out = parse_endpoint('http://h?a=1&a=2&b&&c=&d=a+b&e=%26')
        self.assertEqual(out['query'], {
            'a': ['1', '2'], 'b': [''], 'c': [''], 'd': ['a+b'], 'e': ['&']
        })
        self.assertEqual(parse_endpoint('http://h?')['query'], {})
        self.assertEqual(parse_endpoint('http://h?=x')['query'], {'': ['x']})

    def test_userinfo_edge_cases(self):
        out = parse_endpoint('redis://user:@h')
        self.assertEqual(out['username'], 'user')
        self.assertEqual(out['password'], '')
        self.assertEqual(out['port'], 6379)
        with self.assertRaises(ValueError):
            parse_endpoint('redis://@h')
        out = parse_endpoint('redis://u%2F:p%3A1@h/p%20q#f%23g')
        self.assertEqual(out['username'], 'u/')
        self.assertEqual(out['password'], 'p:1')
        self.assertEqual(out['path'], '/p q')
        self.assertEqual(out['fragment'], 'f#g')

    def test_invalid_specs(self):
        bad = [
            'http://u@', 'http://@h', 'http://h:', 'http://[::1',
            'http://::1', 'http://h:0', 'http://h:65536', '1http://h',
            'http://h has space', 'http://h/a b', 'http://h:80x',
        ]
        for spec in bad:
            with self.assertRaises(ValueError):
                parse_endpoint(spec)

    def test_unknown_scheme_uppercase_and_brackets(self):
        out = parse_endpoint('AMQP://H:5672/vhost')
        self.assertEqual(out['scheme'], 'amqp')
        self.assertEqual(out['host'], 'H')
        self.assertEqual(out['port'], 5672)
        self.assertIsNone(parse_endpoint('custom://h')['port'])
        self.assertEqual(parse_endpoint('ssh://[::1]/')['path'], '/')
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-07 | warehouse | CSV table config -> nested JSON
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-07',
    title='Warehouse tables: convert typed CSV config rows into nested JSON',
    prompt=r'''
Warehouse settings are exported as a CSV table of dotted keys, values, and optional types.
Implement `load_csv_config(text)` in `warehouse_tableconfig.py`.

- Parse `text` with the standard library `csv` module (quoted fields may contain commas and newlines). Ignore completely blank physical lines/rows (a row with no cells, or one cell that is empty after stripping).
- The first non-blank row is the header. After stripping whitespace from each header cell, it must be exactly `["key", "value"]` or `["key", "value", "type"]`; otherwise raise `ValueError`.
- Each following non-blank row must have the same number of cells as the header; otherwise raise `ValueError`. `key` is stripped. `value` is stripped of leading/trailing whitespace for all types. `type` (when present) is stripped; empty or `auto` means auto; allowed values are `auto`, `string`, `int`, `float`, `bool`, `json`; anything else raises `ValueError`.
- Key must be a dotted path of one or more non-empty segments separated by `.`, each matching `^[A-Za-z0-9_-]+$`; otherwise `ValueError`.
- Value conversion:
  - `string`: the stripped string as-is.
  - `int`: regex `^[+-]?\d+$` -> `int`; otherwise `ValueError`.
  - `float`: parse decimal/scientific float, finite only; empty or invalid or NaN/inf raises `ValueError`.
  - `bool`: case-insensitive `true`/`false` only; otherwise `ValueError`.
  - `json`: `json.loads`; invalid JSON raises `ValueError` (any JSON value allowed).
  - `auto`: empty -> `""`; case-insensitive `true`/`false` -> bool; case-insensitive `null` -> `None`; integer regex -> `int`; decimal/scientific float (finite) -> `float`; otherwise the stripped string.
- Build a nested dict from dotted keys. If two rows resolve to the same path, or one path is a prefix of another (scalar vs dict conflict in either order), raise `ValueError`.
- Return the nested dict. Do not mutate external state.

Example: rows `a.b,1,int` and `a.c,"x,y",string` produce `{"a": {"b": 1, "c": "x,y"}}`.
''',
    module='warehouse_tableconfig',
    buggy=r'''
import csv
import io

def load_csv_config(text):
    rows = list(csv.reader(io.StringIO(text)))
    header = rows[0]
    out = {}
    for row in rows[1:]:
        if not row:
            continue
        key, value = row[0], row[1]
        cur = out
        parts = key.split('.')
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = value
    return out
''',
    fixed=r'''
import csv
import io
import json
import math
import re

_SEG_RE = re.compile(r'^[A-Za-z0-9_-]+$')
_INT_RE = re.compile(r'^[+-]?\d+$')
_FLOAT_RE = re.compile(r'^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)$')


def _path(key):
    if not isinstance(key, str) or key == '':
        raise ValueError('empty key')
    parts = key.split('.')
    for p in parts:
        if not p or not _SEG_RE.match(p):
            raise ValueError('invalid key segment')
    return parts


def _convert(raw, typ, row_no):
    v = raw.strip()
    if typ in ('', 'auto'):
        if v == '':
            return ''
        low = v.lower()
        if low == 'true':
            return True
        if low == 'false':
            return False
        if low == 'null':
            return None
        if _INT_RE.match(v):
            return int(v)
        if _FLOAT_RE.match(v):
            f = float(v)
            if not math.isfinite(f):
                raise ValueError('non-finite float')
            return f
        return v
    if typ == 'string':
        return v
    if typ == 'int':
        if not _INT_RE.match(v):
            raise ValueError('invalid int')
        return int(v)
    if typ == 'float':
        if not _FLOAT_RE.match(v):
            raise ValueError('invalid float')
        f = float(v)
        if not math.isfinite(f):
            raise ValueError('non-finite float')
        return f
    if typ == 'bool':
        low = v.lower()
        if low == 'true':
            return True
        if low == 'false':
            return False
        raise ValueError('invalid bool')
    if typ == 'json':
        try:
            return json.loads(v)
        except Exception as exc:
            raise ValueError('invalid json') from exc
    raise ValueError('invalid type: ' + typ)


def _insert(root, parts, value):
    cur = root
    for seg in parts[:-1]:
        if seg not in cur:
            cur[seg] = {}
        elif not isinstance(cur[seg], dict):
            raise ValueError('path conflict')
        cur = cur[seg]
    last = parts[-1]
    if last in cur:
        raise ValueError('duplicate key')
    cur[last] = value


def load_csv_config(text):
    if not isinstance(text, str):
        raise ValueError('text must be str')
    rows = list(csv.reader(io.StringIO(text)))
    cleaned = []
    for row in rows:
        if not row or (len(row) == 1 and row[0].strip() == ''):
            continue
        cleaned.append(row)
    if not cleaned:
        raise ValueError('missing header')
    header = [c.strip() for c in cleaned[0]]
    if header not in (['key', 'value'], ['key', 'value', 'type']):
        raise ValueError('bad header')
    has_type = len(header) == 3
    root = {}
    for row_no, row in enumerate(cleaned[1:], start=2):
        if len(row) != len(header):
            raise ValueError('bad column count at row %d' % row_no)
        key = row[0].strip()
        typ = row[2].strip() if has_type else 'auto'
        if typ not in ('', 'auto', 'string', 'int', 'float', 'bool', 'json'):
            raise ValueError('bad type at row %d' % row_no)
        parts = _path(key)
        value = _convert(row[1], typ, row_no)
        _insert(root, parts, value)
    return root
''',
    visible_test=r'''
import unittest
from warehouse_tableconfig import load_csv_config

class TestWarehouseTableConfig(unittest.TestCase):
    def test_basic_typed_rows(self):
        text = 'key,value,type\na.b,1,int\na.c,"x,y",string\nflag,true,bool\n'
        self.assertEqual(load_csv_config(text), {
            'a': {'b': 1, 'c': 'x,y'}, 'flag': True
        })

    def test_two_column_auto(self):
        text = 'key,value\nx.y,42\nx.z,null\nname, bin 7 \n'
        self.assertEqual(load_csv_config(text), {
            'x': {'y': 42, 'z': None}, 'name': 'bin 7'
        })

    def test_bad_header_and_conflict(self):
        with self.assertRaises(ValueError):
            load_csv_config('a,b\nx,1\n')
        with self.assertRaises(ValueError):
            load_csv_config('key,value\na,1\na.b,2\n')
        with self.assertRaises(ValueError):
            load_csv_config('key,value\na.b,2\na,1\n')
''',
    hidden_test=r'''
import unittest
from warehouse_tableconfig import load_csv_config

class TestWarehouseTableConfigHidden(unittest.TestCase):
    def test_csv_quoted_comma_newline_and_spaces(self):
        text = 'key,value\nnote,"line1\nline2, end"\n'
        self.assertEqual(load_csv_config(text), {'note': 'line1\nline2, end'})
        text2 = 'key,value,type\na,"  raw  ",string\n'
        self.assertEqual(load_csv_config(text2), {'a': 'raw'})

    def test_explicit_types(self):
        text = ('key,value,type\n'
                'a,-12,int\nb,1.25,float\nc,FALSE,bool\n'
                'd,"[1, 2]",json\ne,{"k": 1},json\nf,true,string\n')
        self.assertEqual(load_csv_config(text), {
            'a': -12, 'b': 1.25, 'c': False, 'd': [1, 2],
            'e': {'k': 1}, 'f': 'true',
        })

    def test_conversion_errors(self):
        bad_rows = [
            'key,value,type\na,x,int\n',
            'key,value,type\na,1,bool\n',
            'key,value,type\na,2,bool\n',
            'key,value,type\na,{bad,json\n',
            'key,value,type\na,inf,float\n',
            'key,value,type\na,1,wat\n',
            'key,value,type\na,1\n',
        ]
        for text in bad_rows:
            with self.assertRaises(ValueError):
                load_csv_config(text)

    def test_auto_edge_cases(self):
        text = ('key,value\n'
                'a,TRUE\nb,Null\nc,-0\nd,.5\ne,1e2\nf,0x10\ng,\n')
        self.assertEqual(load_csv_config(text), {
            'a': True, 'b': None, 'c': 0, 'd': 0.5, 'e': 100.0,
            'f': '0x10', 'g': '',
        })

    def test_blank_rows_and_bad_keys(self):
        text = '\nkey,value\n\na,1\n\n\nb,2\n'
        self.assertEqual(load_csv_config(text), {'a': 1, 'b': 2})
        for key in ('', 'a..b', '.a', 'a.', 'a b', 'a[0]'):
            with self.assertRaises(ValueError):
                load_csv_config('key,value\n' + key + ',1\n')
        with self.assertRaises(ValueError):
            load_csv_config('')
''',
))

# ---------------------------------------------------------------------------
# C: config-migration-08 | campus | layered merge with provenance
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='config-migration-08',
    title='Campus systems: deep-merge config layers and track value provenance',
    prompt=r'''
Campus IT merges configuration layers (defaults, site, environment, etc.) and needs to audit which layer supplied every final leaf.
Implement `merge_layers(layers)` in `campus_layers.py`.

- `layers` is a sequence of `(layer_name, mapping)` pairs ordered from lowest to highest precedence. Each item must be a 2-item tuple/list; `layer_name` must be a string; `mapping` must be a dict. Otherwise raise `ValueError`.
- Mapping keys must be non-empty strings and must not contain `.`; validate recursively for nested dicts; otherwise `ValueError`. Do not mutate input.
- Merge each layer in order into a new nested dict:
  - For each key in a layer mapping:
    - If value is `None`: delete the key from the merged result (and any provenance for that path and descendants); missing key is a no-op.
    - If value is a dict: if the merged key already holds a dict, merge into it recursively; if it is absent or holds a non-dict, replace it with a new dict and merge the layer's dict into that. An empty dict produces/keeps an empty dict at that key.
    - Otherwise (scalar or list): replace the value with a deep copy; lists replace, never concatenate.
- Return `(merged, provenance)` where `provenance` is a dict mapping the dotted path of every final leaf (a scalar or list, not a dict) to the name of the layer that last set it. Deleted keys have no provenance entry; empty dicts have no leaf/provenance entry. Dotted paths join keys with `.` (keys contain no dots by validation).
- `merge_layers([])` -> `({}, {})`.

Example: `layers=[("base", {"db": {"host": "h1", "port": 1}, "tags": ["a"]}), ("prod", {"db": {"port": 2, "host": None}, "tags": ["b"]})]` -> `({"db": {"port": 2}, "tags": ["b"]}, {"db.port": "prod", "tags": "prod"})`.
''',
    module='campus_layers',
    buggy=r'''
import copy

def merge_layers(layers):
    merged = {}
    prov = {}
    for name, mapping in layers:
        merged.update(copy.deepcopy(mapping))
    return merged, prov
''',
    fixed=r'''
import copy


def _check_mapping(mapping):
    if not isinstance(mapping, dict):
        raise ValueError('mapping must be dict')
    for key, val in mapping.items():
        if not isinstance(key, str) or not key or '.' in key:
            raise ValueError('invalid key: ' + repr(key))
        if isinstance(val, dict):
            _check_mapping(val)


def _remove_prefix(prov, dotted):
    prefix = dotted + '.'
    for p in list(prov):
        if p == dotted or p.startswith(prefix):
            del prov[p]


def _apply(container, mapping, prov, path, layer):
    for key, val in mapping.items():
        child_path = path + [key]
        dotted = '.'.join(child_path)
        if val is None:
            container.pop(key, None)
            _remove_prefix(prov, dotted)
        elif isinstance(val, dict):
            if not (key in container and isinstance(container[key], dict)):
                container.pop(key, None)
                _remove_prefix(prov, dotted)
                container[key] = {}
            _apply(container[key], val, prov, child_path, layer)
        else:
            container[key] = copy.deepcopy(val)
            _remove_prefix(prov, dotted)
            prov[dotted] = layer


def merge_layers(layers):
    merged = {}
    prov = {}
    try:
        items = list(layers)
    except TypeError as exc:
        raise ValueError('layers must be a sequence') from exc
    for item in items:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError('layer must be (name, mapping)')
        name, mapping = item
        if not isinstance(name, str):
            raise ValueError('layer name must be str')
        _check_mapping(mapping)
        _apply(merged, mapping, prov, [], name)
    return merged, prov
''',
    visible_test=r'''
import unittest
from campus_layers import merge_layers

class TestCampusLayers(unittest.TestCase):
    def test_deep_merge_and_provenance(self):
        layers = [
            ('base', {'db': {'host': 'h1', 'port': 1}, 'tags': ['a']}),
            ('prod', {'db': {'port': 2, 'host': None}, 'tags': ['b']}),
        ]
        merged, prov = merge_layers(layers)
        self.assertEqual(merged, {'db': {'port': 2}, 'tags': ['b']})
        self.assertEqual(prov, {'db.port': 'prod', 'tags': 'prod'})

    def test_scalar_replaced_by_dict_and_back(self):
        merged, prov = merge_layers([
            ('a', {'x': 1}),
            ('b', {'x': {'y': 2}}),
            ('c', {'x': 'flat'}),
        ])
        self.assertEqual(merged, {'x': 'flat'})
        self.assertEqual(prov, {'x': 'c'})

    def test_no_mutation_and_empty(self):
        src = {'a': {'b': 1}}
        merged, prov = merge_layers([('x', src)])
        merged['a']['b'] = 9
        self.assertEqual(src, {'a': {'b': 1}})
        self.assertEqual(merge_layers([]), ({}, {}))
''',
    hidden_test=r'''
import unittest
from campus_layers import merge_layers

class TestCampusLayersHidden(unittest.TestCase):
    def test_delete_removes_subtree_provenance(self):
        merged, prov = merge_layers([
            ('base', {'a': {'b': 1, 'c': {'d': 2}}, 'z': 3}),
            ('top', {'a': None}),
        ])
        self.assertEqual(merged, {'z': 3})
        self.assertEqual(prov, {'z': 'base'})

    def test_dict_to_scalar_and_scalar_to_dict_provenance(self):
        merged, prov = merge_layers([
            ('a', {'x': {'y': 1}, 'z': 2}),
            ('b', {'x': 5}),
            ('c', {'x': {'w': 6}}),
        ])
        self.assertEqual(merged, {'x': {'w': 6}, 'z': 2})
        self.assertEqual(prov, {'x.w': 'c', 'z': 'a'})

    def test_empty_dict_and_empty_layer(self):
        merged, prov = merge_layers([('base', {'a': {'b': 1}}), ('empty', {})])
        self.assertEqual(merged, {'a': {'b': 1}})
        self.assertEqual(prov, {'a.b': 'base'})
        merged, prov = merge_layers([('a', {'x': {}})])
        self.assertEqual(merged, {'x': {}})
        self.assertEqual(prov, {})

    def test_validation(self):
        for layers in (
            [('a', {})],
            [('a', []), ('b', {'x': 1})],
            None,
            [('a', {'x': 1}, 'extra')],
            [(1, {'x': 1})],
            [('a', {'bad.key': 1})],
            [('a', {'x': {'bad.key': 1}})],
        ):
            if layers == [('a', {})]:
                self.assertEqual(merge_layers(layers), ({}, {}))
                continue
            with self.assertRaises(ValueError):
                merge_layers(layers)

    def test_nested_provenance_all_leaves(self):
        layers = [
            ('l1', {'a': {'b': 1, 'c': [1, 2]}, 'd': True}),
            ('l2', {'a': {'b': 9}}),
        ]
        merged, prov = merge_layers(layers)
        self.assertEqual(merged, {'a': {'b': 9, 'c': [1, 2]}, 'd': True})
        self.assertEqual(prov, {'a.b': 'l2', 'a.c': 'l1', 'd': 'l1'})
''',
))

# ---------------------------------------------------------------------------
# C: json-to-env | insurance | JSON -> shell export env lines
# ---------------------------------------------------------------------------
BANK_C.append(add(
    bank='C', task_id='json-to-env',
    title='Insurance policies: emit JSON config as shell-quoted env lines',
    prompt=r'''
Insurance deployment scripts consume environment variables rendered from JSON config.
Implement `emit_env(config, prefix="INS_", export=False, sort=True)` in `insurance_jsonenv.py`.

- `config` must be a dict. `prefix` must be a string that is either empty or matches `^[A-Z][A-Z0-9_]*_$`; otherwise `ValueError`.
- Nested dicts flatten using `__`. Each raw key component must be a non-empty string. Normalize components to env segments: replace every run of characters outside `[A-Za-z0-9]` with `_`, strip leading/trailing `_`, uppercase; empty result raises `ValueError`. Empty dicts are serialized as a leaf value `"{}"` (JSON) rather than recursed. Collisions of final variable names raise `ValueError`.
- Value stringification:
  - `None` -> omit the variable.
  - `bool` -> `true` / `false`.
  - `int` -> decimal; `float` -> `repr(value)`; non-finite floats raise `ValueError`.
  - `str` -> itself.
  - `list` or non-empty dict (including dicts nested in lists) -> compact JSON (`separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False`); sort object keys for these JSON values? No: preserve input key order inside JSON values. Reject non-finite floats via `allow_nan=False`; conversion failures raise `ValueError`.
  - Other types raise `ValueError`.
- Shell rendering per value: if the string is non-empty and every character is in `[A-Za-z0-9_@%+=:,./-]`, emit it unquoted. Otherwise wrap in single quotes and replace every `'` with `'\''` (close quote, escaped quote, reopen quote). Empty string renders as `''`.
- Each line is `[export ]KEY=rendered`. With `sort=True` sort by variable name; with `sort=False` use depth-first traversal order of the input dict (dict insertion order). Return `""` if no variables. When non-empty, join lines with `\n` and end with a trailing `\n`.
- Do not mutate input.

Example: `emit_env({"api": {"token": "it's ok", "ratio": 1.5, "flags": [1, 2]}}, export=True)` -> `export INS_API__FLAGS='[1,2]'\nexport INS_API__RATIO=1.5\nexport INS_API__TOKEN='it'\\''s ok'\n`.
''',
    module='insurance_jsonenv',
    buggy=r'''
import json

def emit_env(config, prefix='INS_', export=False, sort=True):
    out = {}
    def walk(node, comps):
        for k, v in node.items():
            c = comps + [str(k).upper()]
            if isinstance(v, dict):
                walk(v, c)
            else:
                out[prefix + '__'.join(c)] = str(v)
    walk(config, [])
    lines = []
    for k in sorted(out):
        lines.append(k + '=' + out[k])
    return ('\n'.join(lines) + '\n') if lines else ''
''',
    fixed=r'''
import json
import math
import re

_PREFIX_RE = re.compile(r'^(?:[A-Z][A-Z0-9_]*_)?$')
_SAFE_RE = re.compile(r'^[A-Za-z0-9_@%+=:,./-]+$')


def _norm(seg):
    if not isinstance(seg, str) or not seg:
        raise ValueError('key must be non-empty str')
    out = re.sub(r'[^A-Za-z0-9]+', '_', seg).strip('_').upper()
    if not out:
        raise ValueError('empty normalized key')
    return out


def _stringify(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError('non-finite float')
        return repr(v)
    if isinstance(v, str):
        return v
    if isinstance(v, (list, dict)):
        try:
            return json.dumps(v, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError('json value error') from exc
    raise ValueError('unsupported type')


def _shell(val):
    if val and _SAFE_RE.match(val):
        return val
    return "'" + val.replace("'", "'\\''") + "'"


def emit_env(config, prefix='INS_', export=False, sort=True):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(prefix, str) or not _PREFIX_RE.match(prefix):
        raise ValueError('invalid prefix')
    entries = []
    seen = set()

    def walk(node, comps):
        for key, val in node.items():
            ncomps = comps + [_norm(key)]
            if val is None:
                continue
            if isinstance(val, dict) and val:
                walk(val, ncomps)
                continue
            name = prefix + '__'.join(ncomps)
            if name in seen:
                raise ValueError('variable collision: ' + name)
            seen.add(name)
            entries.append((name, _stringify(val)))

    walk(config, [])
    if sort:
        entries.sort(key=lambda kv: kv[0])
    pieces = []
    for name, val in entries:
        pieces.append(('export ' if export else '') + name + '=' + _shell(val))
    if not pieces:
        return ''
    return '\n'.join(pieces) + '\n'
''',
    visible_test=r'''
import unittest
from insurance_jsonenv import emit_env

class TestInsuranceJsonEnv(unittest.TestCase):
    def test_basic_flatten_and_quote(self):
        cfg = {'api': {'host': 'h1', 'ratio': 1.5}, 'empty': None, 'mode': 'on'}
        self.assertEqual(
            emit_env(cfg),
            'INS_API__HOST=h1\nINS_API__RATIO=1.5\nINS_MODE=on\n',
        )

    def test_unquoted_vs_quoted_and_export(self):
        cfg = {'a': 'hello world', 'b': 'plain/value:1', 'c': 'it\'s'}
        self.assertEqual(
            emit_env(cfg, prefix='APP_', export=True, sort=True),
            "export APP_A='hello world'\nexport APP_B=plain/value:1\nexport APP_C='it'\\''s'\n",
        )

    def test_lists_json_and_collision(self):
        cfg = {'l': [1, 'a'], 'd': {}}
        self.assertEqual(emit_env(cfg, prefix=''), "D='{}'\nL='[1,\"a\"]'\n")
        with self.assertRaises(ValueError):
            emit_env({'a-b': 1, 'a_b': 2})
''',
    hidden_test=r'''
import unittest
from insurance_jsonenv import emit_env

class TestInsuranceJsonEnvHidden(unittest.TestCase):
    def test_empty_string_and_special_chars(self):
        cfg = {'a': '', 'b': 'x\ny', 'c': 'tab\there', 'd': 'ok_1', 'e': 'a=b'}
        self.assertEqual(emit_env(cfg, prefix=''), "A=''\nB='x\ny'\nC='tab\there'\nD=ok_1\nE=a=b\n")

    def test_numbers_bool_and_null(self):
        cfg = {'i': -2, 'f': 1.0, 't': True, 'f2': False, 'n': None}
        self.assertEqual(emit_env(cfg, prefix=''), 'F=1.0\nF2=false\nI=-2\nT=true\n')

    def test_nested_json_preserves_order_and_rejects_bad(self):
        cfg = {'x': [{'b': 1, 'a': 2}], 'y': [{'k': None}]}
        self.assertEqual(emit_env(cfg, prefix=''), "X='[{\"b\":1,\"a\":2}]'\nY='[{\"k\":null}]'\n")
        with self.assertRaises(ValueError):
            emit_env({'x': [float('nan')]}, prefix='')
        with self.assertRaises(ValueError):
            emit_env({'x': {1, 2}}, prefix='')

    def test_sort_false_preserves_order_and_prefix_errors(self):
        cfg = {'z': 1, 'a': {'m': 2, 'b': 3}}
        self.assertEqual(
            emit_env(cfg, prefix='', sort=False),
            'Z=1\nA__M=2\nA__B=3\n',
        )
        for prefix in ('bad_', 'Ins_', '1X_'):
            with self.assertRaises(ValueError):
                emit_env({}, prefix=prefix)

    def test_key_normalization_errors_and_no_mutation(self):
        with self.assertRaises(ValueError):
            emit_env({'---': 1})
        with self.assertRaises(ValueError):
            emit_env({'a-b': 1, 'a b': 2})
        cfg = {'a': {'b': [1]}}
        emit_env(cfg, prefix='')
        self.assertEqual(cfg, {'a': {'b': [1]}})
''',
))

BANK_D = []

# ---------------------------------------------------------------------------
# D: config-migration-02 | retail | CLI flags -> nested config
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-02',
    title='Retail POS: convert legacy CLI flags into structured config',
    prompt=r'''
Retail store tooling accepts legacy command-line flags that must be converted into nested JSON configuration.
Implement `parse_cli(argv)` in `retail_cli.py`.

- `argv` must be a list or tuple of strings (otherwise `ValueError`). Do not mutate it.
- Token forms (processed left to right):
  - `--path=value`: explicit inline value, which may be empty (`--name=` gives `""`).
  - `--path value`: consumes the next token as value if that next token exists and does NOT start with `--`. If the next token starts with `--` or there is no next token, the flag value is boolean `True`.
  - `--no-path`: sets `path` to boolean `False` and never consumes a following token. It may not contain `=`.
  - Anything else (single-dash flags, positional arguments, `--` alone, empty token) raises `ValueError`.
- Path syntax: dot-separated non-empty segments, each matching `^[A-Za-z_][A-Za-z0-9_-]*$`. Invalid paths raise `ValueError`.
- Value coercion for tokens consumed as values:
  - exact `true` -> `True`, `false` -> `False`, `null` -> `None`.
  - integer regex `^[+-]?\d+$` -> `int`; decimal/scientific float regex -> `float`.
  - If the value starts with `{` or `[`, parse it as JSON via `json.loads`; invalid JSON raises `ValueError`.
  - Otherwise the raw string unchanged (including empty).
- Build nested dicts. Duplicate assignment to the same path, or any prefix conflict (setting a scalar where a dict already exists, or setting a nested path under an existing non-dict), raises `ValueError`.
- Return the nested dict; empty argv returns `{}`.

Example: `parse_cli(["--db.host", "db1", "--db.port=5432", "--debug", "--no-cache", "--tags", "[\"a\",\"b\"]"])` -> `{"db": {"host": "db1", "port": 5432}, "debug": True, "cache": False, "tags": ["a", "b"]}`.
''',
    module='retail_cli',
    buggy=r'''
import copy

def parse_cli(argv):
    out = {}
    for token in argv:
        if token.startswith('--'):
            if '=' in token:
                k, v = token[2:].split('=', 1)
            else:
                k, v = token[2:], ''
            out[k] = v
    return out
''',
    fixed=r'''
import json
import re

_SEG_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_-]*$')
_INT_RE = re.compile(r'^[+-]?\d+$')
_FLOAT_RE = re.compile(r'^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)$')


def _parse_path(path):
    if not isinstance(path, str) or not path:
        raise ValueError('empty path')
    parts = path.split('.')
    for p in parts:
        if not p or not _SEG_RE.match(p):
            raise ValueError('invalid path segment')
    return parts


def _coerce(raw):
    if raw == 'true':
        return True
    if raw == 'false':
        return False
    if raw == 'null':
        return None
    if _INT_RE.match(raw):
        return int(raw)
    if _FLOAT_RE.match(raw):
        return float(raw)
    if raw[:1] in ('{', '['):
        try:
            return json.loads(raw)
        except Exception as exc:
            raise ValueError('invalid json value') from exc
    return raw


def _set(root, parts, value):
    cur = root
    for seg in parts[:-1]:
        if seg not in cur:
            cur[seg] = {}
        elif not isinstance(cur[seg], dict):
            raise ValueError('path conflict at ' + seg)
        cur = cur[seg]
    last = parts[-1]
    if last in cur:
        raise ValueError('duplicate or conflicting path')
    cur[last] = value


def parse_cli(argv):
    if not isinstance(argv, (list, tuple)):
        raise ValueError('argv must be list or tuple')
    root = {}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if not isinstance(tok, str) or not tok.startswith('--') or tok == '--':
            raise ValueError('invalid token: ' + repr(tok))
        body = tok[2:]
        if body.startswith('no-'):
            if '=' in body:
                raise ValueError('--no- flag may not have a value')
            parts = _parse_path(body[3:])
            value = False
        elif '=' in body:
            key, raw = body.split('=', 1)
            parts = _parse_path(key)
            value = _coerce(raw)
        else:
            parts = _parse_path(body)
            if i + 1 < len(argv) and isinstance(argv[i + 1], str) and not argv[i + 1].startswith('--'):
                i += 1
                value = _coerce(argv[i])
            else:
                if i + 1 < len(argv) and not isinstance(argv[i + 1], str):
                    raise ValueError('argv must contain strings')
                value = True
        _set(root, parts, value)
        i += 1
    return root
''',
    visible_test=r'''
import unittest
from retail_cli import parse_cli

class TestRetailCli(unittest.TestCase):
    def test_equals_space_bool_and_no_flag(self):
        out = parse_cli(['--db.host', 'db1', '--db.port=5432', '--debug', '--no-cache'])
        self.assertEqual(out, {'db': {'host': 'db1', 'port': 5432}, 'debug': True, 'cache': False})

    def test_json_and_types(self):
        out = parse_cli(['--tags', '["a", "b"]', '--ratio=.5', '--quiet=false', '--x', '--y', '1'])
        self.assertEqual(out, {'tags': ['a', 'b'], 'ratio': 0.5, 'quiet': False, 'x': True, 'y': 1})

    def test_conflicts(self):
        with self.assertRaises(ValueError):
            parse_cli(['--a=1', '--a=2'])
        with self.assertRaises(ValueError):
            parse_cli(['--a=1', '--a.b=2'])
        with self.assertRaises(ValueError):
            parse_cli(['--a.b=2', '--a=1'])
''',
    hidden_test=r'''
import unittest
from retail_cli import parse_cli

class TestRetailCliHidden(unittest.TestCase):
    def test_inline_empty_and_json_values(self):
        out = parse_cli(['--name=', '--obj={"k": [1, 2]}', '--neg=-2', '--null=null'])
        self.assertEqual(out, {'name': '', 'obj': {'k': [1, 2]}, 'neg': -2, 'null': None})
        with self.assertRaises(ValueError):
            parse_cli(['--bad={oops'])

    def test_bool_before_next_flag_and_negative_value(self):
        out = parse_cli(['--flag', '--count', '-5', '--other', '--no-x'])
        self.assertEqual(out, {'flag': True, 'count': -5, 'other': True, 'x': False})

    def test_invalid_tokens_and_paths(self):
        bad = [
            ['x'], ['-x=1'], ['--'], [''], ['--no-a=1'],
            ['--.a=1'], ['--a..b=1'], ['--bad key=1'],
            ['--a', 5], ['--a', '1', 'extra'],
        ]
        for argv in bad:
            with self.assertRaises(ValueError):
                parse_cli(argv)
        with self.assertRaises(ValueError):
            parse_cli('--a=1')

    def test_values_that_look_numeric_and_quoted(self):
        out = parse_cli(['--a=1e3', '--b=01', '--c=hello world', '--d=NaN', '--e', 'true'])
        self.assertEqual(out, {'a': 1000.0, 'b': 1, 'c': 'hello world', 'd': 'NaN', 'e': True})
        self.assertEqual(parse_cli([]), {})
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-03 | pharmacy | secret reference resolver
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-03',
    title='Pharmacy vault: resolve secret references in config safely',
    prompt=r'''
Pharmacy service configs embed secret references that must be resolved before startup.
Implement `resolve_secrets(config, base_dir, env=None)` in `pharmacy_secrets.py`.

- Recursively walk `config` (dict, list, str, or other scalars) and return a transformed deep copy; dict keys and non-string scalars are unchanged; input containers are not mutated. `env` defaults to `os.environ` when `None` and must provide string values.
- Only strings that START with one of these known prefixes are secret references; all other strings (including `http://...`) are left untouched:
  - `env:NAME`: `NAME` must match `[A-Za-z_][A-Za-z0-9_]*`; look up in `env`; missing key or non-string value raises `ValueError`. Empty env value is allowed.
  - `file:REL`: `REL` is a non-empty relative path resolved inside `base_dir`. Reject absolute paths, paths escaping `base_dir` after normalization/symlink resolution (including `..` escapes), missing files, directories, non-UTF-8 files with `ValueError`. Read UTF-8 text and remove a single trailing newline (`\r\n` or `\n`) if present; preserve all other whitespace.
  - `literal:TEXT`: returns `TEXT` verbatim (may be empty; may contain colons or look like another ref).
  - `vault:...`: explicitly unsupported, always raises `ValueError`.
- Resolution is single-pass: resolved env/file values are NOT scanned again for references.
- `config` may be a root scalar, list, or dict; return the same shape with strings replaced.

Example: `resolve_secrets({"token": "env:API_TOKEN", "cert": "file:certs/tls.pem", "plain": "literal:env:NOT_A_REF"}, base_dir, {"API_TOKEN": "s3cr3t"})` resolves `token` to `s3cr3t`, `cert` to file contents without one trailing newline, and `plain` to the literal string `env:NOT_A_REF`.
''',
    module='pharmacy_secrets',
    buggy=r'''
import copy

def resolve_secrets(config, base_dir, env=None):
    out = copy.deepcopy(config)
    if isinstance(out, dict):
        for k, v in out.items():
            if isinstance(v, str) and v.startswith('literal:'):
                out[k] = v[8:]
    return out
''',
    fixed=r'''
import copy
import os
import re
from pathlib import Path

_ENV_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _resolve_file(rel, base_resolved):
    if not rel:
        raise ValueError('empty file path')
    p = Path(rel)
    if p.is_absolute():
        raise ValueError('absolute file path not allowed')
    try:
        target = (base_resolved / p).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError('invalid file path') from exc
    try:
        target.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError('file path escapes base_dir') from exc
    if not target.is_file():
        raise ValueError('secret file not found')
    try:
        text = target.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError('cannot read secret file') from exc
    if text.endswith('\r\n'):
        text = text[:-2]
    elif text.endswith('\n'):
        text = text[:-1]
    return text


def _resolve_str(s, base_resolved, env):
    if s.startswith('env:'):
        name = s[4:]
        if not _ENV_NAME_RE.match(name):
            raise ValueError('invalid env reference: ' + s)
        if name not in env or not isinstance(env[name], str):
            raise ValueError('missing or invalid env secret: ' + name)
        return env[name]
    if s.startswith('file:'):
        return _resolve_file(s[5:], base_resolved)
    if s.startswith('literal:'):
        return s[8:]
    if s.startswith('vault:'):
        raise ValueError('vault references are not supported')
    return s


def resolve_secrets(config, base_dir, env=None):
    env = os.environ if env is None else env
    if not hasattr(env, 'get'):
        raise ValueError('env must be mapping')
    try:
        base_resolved = Path(base_dir).resolve()
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError('invalid base_dir') from exc

    def walk(node):
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        if isinstance(node, str):
            return _resolve_str(node, base_resolved, env)
        return copy.deepcopy(node)

    return walk(config)
''',
    visible_test=r'''
import os
import tempfile
import unittest
from pharmacy_secrets import resolve_secrets

class TestPharmacySecrets(unittest.TestCase):
    def test_env_literal_and_nested(self):
        cfg = {'db': {'user': 'env:DB_USER', 'plain': 'literal:env:X', 'url': 'http://h'},
               'list': ['env:DB_USER', 5]}
        out = resolve_secrets(cfg, '.', {'DB_USER': 'pharm'})
        self.assertEqual(out, {
            'db': {'user': 'pharm', 'plain': 'env:X', 'url': 'http://h'},
            'list': ['pharm', 5],
        })

    def test_file_ref(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'secrets'))
            with open(os.path.join(d, 'secrets', 'key.txt'), 'w', encoding='utf-8') as f:
                f.write('  abc\n')
            out = resolve_secrets({'k': 'file:secrets/key.txt'}, d, {})
            self.assertEqual(out, {'k': '  abc'})

    def test_missing_and_unsupported(self):
        with self.assertRaises(ValueError):
            resolve_secrets({'x': 'env:NOPE'}, '.', {})
        with self.assertRaises(ValueError):
            resolve_secrets({'x': 'vault:abc'}, '.', {})
''',
    hidden_test=r'''
import os
import tempfile
import unittest
from pharmacy_secrets import resolve_secrets

class TestPharmacySecretsHidden(unittest.TestCase):
    def test_single_pass_and_literal(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'f'), 'w', encoding='utf-8') as fh:
                fh.write('env:OTHER\n')
            out = resolve_secrets({
                'a': 'env:A', 'b': 'literal:', 'c': 'literal:file:f',
                'd': 'file:f', 'e': 'file:./f',
            }, d, {'A': 'env:B', 'B': 'nope'})
            self.assertEqual(out['a'], 'env:B')
            self.assertEqual(out['b'], '')
            self.assertEqual(out['c'], 'file:f')
            self.assertEqual(out['d'], 'env:OTHER')
            self.assertEqual(out['e'], 'env:OTHER')

    def test_path_traversal_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'sub'))
            with open(os.path.join(d, 'sub', 'ok'), 'w', encoding='utf-8') as fh:
                fh.write('ok')
            self.assertEqual(resolve_secrets({'x': 'file:sub/../sub/ok'}, d, {})['x'], 'ok')
            for ref in ('file:../outside', 'file:/etc/passwd', 'file:missing', 'file:sub'):
                with self.assertRaises(ValueError):
                    resolve_secrets({'x': ref}, d, {})
            self.assertEqual(resolve_secrets('plain', d, {}), 'plain')
            self.assertEqual(resolve_secrets(['x', 'literal:y'], d, {}), ['x', 'y'])

    def test_env_validation_and_newline_variants(self):
        with self.assertRaises(ValueError):
            resolve_secrets({'x': 'env:bad name'}, '.', {'bad name': 'v'})
        with self.assertRaises(ValueError):
            resolve_secrets({'x': 'env:A'}, '.', {'A': 5})
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'crlf'), 'wb') as fh:
                fh.write(b'line\r\n')
            with open(os.path.join(d, 'multi'), 'wb') as fh:
                fh.write(b'a\n\n')
            out = resolve_secrets({'a': 'file:crlf', 'b': 'file:multi'}, d, {})
            self.assertEqual(out, {'a': 'line', 'b': 'a\n'})

    def test_no_mutation_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            outside = os.path.join(other, 'secret')
            with open(outside, 'w', encoding='utf-8') as fh:
                fh.write('x')
            os.symlink(outside, os.path.join(d, 'link'))
            with self.assertRaises(ValueError):
                resolve_secrets({'x': 'file:link'}, d, {})
            cfg = {'x': 'env:A', 'nested': ['literal:z']}
            snapshot = {'x': 'env:A', 'nested': ['literal:z']}
            out = resolve_secrets(cfg, d, {'A': 'v'})
            self.assertEqual(out, {'x': 'v', 'nested': ['z']})
            self.assertEqual(cfg, snapshot)
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-04 | archive | config diff report
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-04',
    title='Archive index: compute structured diff between two configs',
    prompt=r'''
Archive migration tooling needs a structured diff between old and new JSON config documents.
Implement `diff_configs(old, new)` in `archive_diff.py`.

- Both `old` and `new` must be dicts; otherwise raise `ValueError`. All dict keys anywhere in either document must be strings; otherwise `ValueError`. Do not mutate inputs.
- Compare recursively only when both values at a key are dicts. Otherwise record a change:
  - Key present only in `old`: record `{"path": path, "kind": "removed", "old": value}`.
  - Key present only in `new`: record `{"path": path, "kind": "added", "new": value}`.
  - Both present and both are dicts: recurse (no record for the dict itself).
  - Both present, types differ (`type(a) is not type(b)`, so `bool` vs `int` counts, as do `int` vs `float`, `dict` vs `list`, etc.): record `{"path": path, "kind": "type_changed", "old": value_a, "new": value_b, "old_type": name_a, "new_type": name_b}`.
  - Same type, not both dicts, and values differ (`!=`): record `{"path": path, "kind": "changed", "old": value_a, "new": value_b}`.
  - Same type and equal (including equal lists/scalars): no record.
- Type names are `"none"`, `"bool"`, `"int"`, `"float"`, `"str"`, `"list"`, `"dict"` (in that check order: None, bool, int, float, str, list, dict); any other type name may be its `type.__name__` but JSON-like configs are expected.
- `path` joins dict keys with `.` starting at the root (no leading dot). Lists are leaves: different lists are one `changed` record, not element-wise diffs.
- Copy values in records (deep copy) so mutating a record cannot mutate inputs. Return records sorted by `(path, kind)`.

Example: `diff_configs({"a": {"x": 1}}, {"a": {"x": True, "y": 2}})` returns an `added` record for `a.y` and a `type_changed` record for `a.x` (`bool` vs `int`).
''',
    module='archive_diff',
    buggy=r'''
import copy

def diff_configs(old, new):
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise ValueError('configs must be dicts')
    out = []
    for key in sorted(set(old) | set(new)):
        if key not in new:
            out.append({'path': key, 'kind': 'removed', 'old': copy.deepcopy(old[key])})
        elif key not in old:
            out.append({'path': key, 'kind': 'added', 'new': copy.deepcopy(new[key])})
        elif old[key] != new[key]:
            out.append({'path': key, 'kind': 'changed', 'old': copy.deepcopy(old[key]), 'new': copy.deepcopy(new[key])})
    return out
''',
    fixed=r'''
import copy


def _type_name(v):
    if v is None:
        return 'none'
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, int):
        return 'int'
    if isinstance(v, float):
        return 'float'
    if isinstance(v, str):
        return 'str'
    if isinstance(v, list):
        return 'list'
    if isinstance(v, dict):
        return 'dict'
    return type(v).__name__


def _check_keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if not isinstance(k, str):
                raise ValueError('non-string dict key')
            _check_keys(v)
    elif isinstance(node, list):
        for item in node:
            _check_keys(item)


def diff_configs(old, new):
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise ValueError('configs must be dicts')
    _check_keys(old)
    _check_keys(new)
    records = []

    def walk(a, b, path):
        for key in sorted(set(a) | set(b)):
            p = path + '.' + key if path else key
            if key not in b:
                records.append({'path': p, 'kind': 'removed', 'old': copy.deepcopy(a[key])})
            elif key not in a:
                records.append({'path': p, 'kind': 'added', 'new': copy.deepcopy(b[key])})
            else:
                va, vb = a[key], b[key]
                if isinstance(va, dict) and isinstance(vb, dict):
                    walk(va, vb, p)
                elif type(va) is not type(vb):
                    records.append({
                        'path': p, 'kind': 'type_changed',
                        'old': copy.deepcopy(va), 'new': copy.deepcopy(vb),
                        'old_type': _type_name(va), 'new_type': _type_name(vb),
                    })
                elif va != vb:
                    records.append({'path': p, 'kind': 'changed',
                                    'old': copy.deepcopy(va), 'new': copy.deepcopy(vb)})

    walk(old, new, '')
    records.sort(key=lambda r: (r['path'], r['kind']))
    return records
''',
    visible_test=r'''
import unittest
from archive_diff import diff_configs

class TestArchiveDiff(unittest.TestCase):
    def test_nested_add_remove_change(self):
        old = {'db': {'host': 'a', 'port': 1}, 'drop': 1}
        new = {'db': {'host': 'b', 'port': 1}, 'add': 2}
        out = diff_configs(old, new)
        self.assertEqual(out, [
            {'path': 'add', 'kind': 'added', 'new': 2},
            {'path': 'db.host', 'kind': 'changed', 'old': 'a', 'new': 'b'},
            {'path': 'drop', 'kind': 'removed', 'old': 1},
        ])

    def test_list_is_leaf(self):
        out = diff_configs({'x': [1, 2]}, {'x': [1, 3]})
        self.assertEqual(out, [{'path': 'x', 'kind': 'changed', 'old': [1, 2], 'new': [1, 3]}])

    def test_root_validation(self):
        with self.assertRaises(ValueError):
            diff_configs([], {})
''',
    hidden_test=r'''
import unittest
from archive_diff import diff_configs

class TestArchiveDiffHidden(unittest.TestCase):
    def test_type_changes_bool_int_float_dict(self):
        old = {'a': 1, 'b': 1, 'c': {'x': 1}, 'd': True}
        new = {'a': True, 'b': 1.0, 'c': [1], 'd': 'true'}
        out = diff_configs(old, new)
        self.assertEqual(out, [
            {'path': 'a', 'kind': 'type_changed', 'old': 1, 'new': True, 'old_type': 'int', 'new_type': 'bool'},
            {'path': 'b', 'kind': 'type_changed', 'old': 1, 'new': 1.0, 'old_type': 'int', 'new_type': 'float'},
            {'path': 'c', 'kind': 'type_changed', 'old': {'x': 1}, 'new': [1], 'old_type': 'dict', 'new_type': 'list'},
            {'path': 'd', 'kind': 'type_changed', 'old': True, 'new': 'true', 'old_type': 'bool', 'new_type': 'str'},
        ])

    def test_nested_removed_dict_and_empty(self):
        out = diff_configs({'a': {'b': {'c': 1}}}, {'a': {}})
        self.assertEqual(out, [{'path': 'a.b', 'kind': 'removed', 'old': {'c': 1}}])
        self.assertEqual(diff_configs({}, {}), [])
        self.assertEqual(diff_configs({}, {'x': None}), [{'path': 'x', 'kind': 'added', 'new': None}])

    def test_sorted_and_equal_values(self):
        old = {'z': 1, 'a': {'b': 1, 'a': 1}, 'same': [1]}
        new = {'z': 2, 'a': {'b': 2, 'a': 2}, 'same': [1]}
        out = diff_configs(old, new)
        self.assertEqual([r['path'] for r in out], ['a.a', 'a.b', 'z'])
        self.assertNotIn('same', [r['path'] for r in out])

    def test_non_string_keys_and_deep_copy(self):
        with self.assertRaises(ValueError):
            diff_configs({1: 'a'}, {})
        with self.assertRaises(ValueError):
            diff_configs({'a': {1: 'x'}}, {'a': {}})
        old = {'a': {'b': [1]}}
        new = {'a': {'b': [2]}}
        out = diff_configs(old, new)
        out[0]['old'].append(9)
        out[0]['new'].append(8)
        self.assertEqual(old, {'a': {'b': [1]}})
        self.assertEqual(new, {'a': {'b': [2]}})
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-05 | shipping | wildcard namespace remapping
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-05',
    title='Shipping network: remap config leaf paths with wildcard rules',
    prompt=r'''
Shipping network config is being renamed with wildcard path rules.
Implement `remap_config(config, rules)` in `shipping_remap.py`.

- `config` must be a dict; `rules` must be a list or tuple of rule dicts. Each rule must be a dict with exactly the keys `from` and `to`, both non-empty strings; otherwise `ValueError`.
- Paths are dot-separated segments matching `^[A-Za-z0-9_-]+$`, except that a `from` pattern segment may also be a single `*` wildcard matching exactly one segment. Replacement (`to`) segments must be literal segments matching the regex or a whole-segment placeholder `$N` where `N` is 1-based and refers to the N-th `*` in that rule's `from` pattern. No other placeholder or wildcard is allowed in `to`; `$0` or `$N` beyond the wildcard count raises `ValueError`. Validate all rules even if `config` is empty.
- Input config keys must be non-empty strings without `.` (validate recursively); otherwise `ValueError`. Lists and scalars are leaves. Empty dicts are leaves with value `{}`; non-empty dicts are traversed to produce dotted leaf paths.
- For every input leaf path, scan rules in order and apply the FIRST rule whose pattern has the same number of segments and each pattern segment is either `*` or equal to the leaf segment. Captured wildcard segments fill `$N` placeholders in `to`. If no rule matches, the leaf keeps its original path. Rules are applied in a single pass (new paths are not re-matched).
- Rebuild a nested dict from all target leaf paths with deep-copied values (iterate input leaves in sorted path order for determinism). If two leaves target the same path, or one target path is a prefix of another target path, raise `ValueError`.
- Do not mutate `config` or `rules`.

Example: `remap_config({"legacy": {"eu": {"host": "h"}}}, [{"from": "legacy.*.host", "to": "net.$1.addr"}])` -> `{"net": {"eu": {"addr": "h"}}}`.
''',
    module='shipping_remap',
    buggy=r'''
import copy

def remap_config(config, rules):
    out = copy.deepcopy(config)
    for rule in rules:
        old = rule['from'].split('.')
        new = rule['to'].split('.')
        if old == new:
            continue
        cur = out
        for seg in old[:-1]:
            if not isinstance(cur, dict) or seg not in cur:
                break
            cur = cur[seg]
        else:
            if old[-1] in cur:
                val = cur.pop(old[-1])
                target = out
                for seg in new[:-1]:
                    target = target.setdefault(seg, {})
                target[new[-1]] = val
    return out
''',
    fixed=r'''
import copy
import re

_SEG_RE = re.compile(r'^[A-Za-z0-9_-]+$')
_PH_RE = re.compile(r'^\$(\d+)$')


def _parse_pattern(text):
    if not isinstance(text, str) or not text:
        raise ValueError('empty pattern')
    parts = text.split('.')
    for p in parts:
        if p != '*' and not _SEG_RE.match(p):
            raise ValueError('bad pattern segment: ' + repr(p))
    return parts


def _parse_template(text, wildcards):
    if not isinstance(text, str) or not text:
        raise ValueError('empty template')
    parts = text.split('.')
    parsed = []
    for p in parts:
        m = _PH_RE.match(p)
        if m:
            n = int(m.group(1))
            if n < 1 or n > wildcards:
                raise ValueError('bad placeholder: ' + p)
            parsed.append(('ref', n - 1))
        else:
            if not _SEG_RE.match(p):
                raise ValueError('bad target segment: ' + repr(p))
            parsed.append(('lit', p))
    return parsed


def _flatten(node, path, out):
    if not isinstance(node, dict):
        raise ValueError('expected dict')
    if not node:
        if path:
            out.append((path, {}))
        return
    for key, val in node.items():
        if not isinstance(key, str) or not key or '.' in key:
            raise ValueError('invalid config key: ' + repr(key))
        if isinstance(val, dict) and val:
            _flatten(val, path + [key], out)
        else:
            out.append((path + [key], val))


def remap_config(config, rules):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(rules, (list, tuple)):
        raise ValueError('rules must be list or tuple')
    parsed_rules = []
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {'from', 'to'}:
            raise ValueError('rule must have from and to')
        pattern = _parse_pattern(rule['from'])
        wc = sum(1 for p in pattern if p == '*')
        template = _parse_template(rule['to'], wc)
        parsed_rules.append((pattern, template))

    leaves = []
    if config:
        _flatten(config, [], leaves)
    else:
        # still validate rules already done; empty config has no leaves
        pass
    targets = {}
    for segments, value in sorted(leaves, key=lambda item: '.'.join(item[0])):
        dest = None
        for pattern, template in parsed_rules:
            if len(pattern) != len(segments):
                continue
            captures = []
            matched = True
            for pseg, sseg in zip(pattern, segments):
                if pseg == '*':
                    captures.append(sseg)
                elif pseg != sseg:
                    matched = False
                    break
            if matched:
                dest = []
                for kind, val in template:
                    if kind == 'lit':
                        dest.append(val)
                    else:
                        dest.append(captures[val])
                break
        if dest is None:
            dest = list(segments)
        dotted = '.'.join(dest)
        if dotted in targets:
            raise ValueError('target collision: ' + dotted)
        targets[dotted] = copy.deepcopy(value)

    dest_paths = sorted(targets)
    for i, p in enumerate(dest_paths):
        prefix = p + '.'
        # binary search not necessary for small configs; check next path
        if i + 1 < len(dest_paths) and dest_paths[i + 1].startswith(prefix):
            raise ValueError('target path prefix conflict')

    out = {}
    for dotted in dest_paths:
        segs = dotted.split('.')
        cur = out
        for seg in segs[:-1]:
            cur = cur.setdefault(seg, {})
        cur[segs[-1]] = targets[dotted]
    return out
''',
    visible_test=r'''
import unittest
from shipping_remap import remap_config

class TestShippingRemap(unittest.TestCase):
    def test_wildcard_and_literal(self):
        cfg = {'legacy': {'eu': {'host': 'h1', 'port': 80}}, 'keep': {'x': 1}}
        rules = [{'from': 'legacy.*.host', 'to': 'net.$1.addr'}]
        self.assertEqual(remap_config(cfg, rules), {
            'net': {'eu': {'addr': 'h1'}},
            'legacy': {'eu': {'port': 80}},
            'keep': {'x': 1},
        })

    def test_rule_order_first_match(self):
        cfg = {'a': {'b': 1}}
        rules = [
            {'from': 'a.*', 'to': 'x.$1'},
            {'from': 'a.b', 'to': 'y'},
        ]
        self.assertEqual(remap_config(cfg, rules), {'x': {'b': 1}})

    def test_conflict(self):
        with self.assertRaises(ValueError):
            remap_config({'a': 1, 'b': 2}, [{'from': 'a', 'to': 'z'}, {'from': 'b', 'to': 'z'}])
''',
    hidden_test=r'''
import unittest
from shipping_remap import remap_config

class TestShippingRemapHidden(unittest.TestCase):
    def test_multiple_wildcards_and_repeated_ref(self):
        cfg = {'old': {'eu': {'west': {'host': 'h', 'port': 1}}}}
        rules = [{'from': 'old.*.*.host', 'to': 'n.$2.$1.h'},
                 {'from': 'old.*.*.port', 'to': 'n.$1.$1.port'}]
        self.assertEqual(remap_config(cfg, rules), {
            'n': {'west': {'eu': {'h': 'h'}}, 'eu': {'eu': {'port': 1}}}
        })

    def test_prefix_and_collision_conflicts(self):
        with self.assertRaises(ValueError):
            remap_config({'a': 1, 'b': 2}, [{'from': 'a', 'to': 'x'}, {'from': 'b', 'to': 'x.y'}])
        with self.assertRaises(ValueError):
            remap_config({'a': {'b': 1}, 'c': 2}, [{'from': 'c', 'to': 'a'}])
        with self.assertRaises(ValueError):
            remap_config({'a': {'b': 1, 'c': 2}}, [{'from': 'a.b', 'to': 'a'}])

    def test_rule_validation(self):
        bad_rules = [
            [{'from': 'a', 'to': '$0'}],
            [{'from': 'a.*', 'to': '$2'}],
            [{'from': 'a', 'to': 'x.*'}],
            [{'from': 'a..b', 'to': 'c'}],
            [{'from': 'a', 'to': 'b', 'extra': 1}],
            [{'from': 'a'}],
            [{'from': 'a', 'to': 'b c'}],
        ]
        for rules in bad_rules:
            with self.assertRaises(ValueError):
                remap_config({}, rules)
        with self.assertRaises(ValueError):
            remap_config({'a': 1}, 'not-a-list')

    def test_empty_config_and_rule_order(self):
        self.assertEqual(remap_config({}, [{'from': 'a', 'to': 'b'}]), {})
        cfg = {'a': {'b': 1, 'c': 2}}
        rules = [{'from': 'a.*', 'to': 'x.$1'}, {'from': 'a.b', 'to': 'ignored'}]
        self.assertEqual(remap_config(cfg, rules), {'x': {'b': 1, 'c': 2}})

    def test_no_mutation_and_key_validation(self):
        cfg = {'a': {'b': [1]}}
        snapshot = {'a': {'b': [1]}}
        out = remap_config(cfg, [{'from': 'a.b', 'to': 'x'}])
        self.assertEqual(out, {'x': [1]})
        out['x'].append(2)
        self.assertEqual(cfg, snapshot)
        with self.assertRaises(ValueError):
            remap_config({'bad.key': 1}, [])
        with self.assertRaises(ValueError):
            remap_config({'a': {'': 1}}, [])
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-06 | utility | feature flag migration
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-06',
    title='Utility feature flags: migrate legacy flag map to v2 rollout schema',
    prompt=r'''
Utility feature flags must migrate from a legacy map to a normalized v2 schema.
Implement `migrate_flags(legacy)` in `utility_flags.py`.

- `legacy` must be a dict containing only optional keys `flags` and `disabled`; any unknown top-level key raises `ValueError`.
- `flags` (default `{}`) must be a dict mapping non-empty string flag names to legacy definitions. `disabled` (default `[]`) must be a list of unique non-empty strings. Duplicates in `disabled`, or a name appearing in both `flags` and `disabled`, raise `ValueError`.
- Legacy flag definitions accepted:
  - bool: enabled state directly; rollout percent is 100 if enabled else 0; allow/deny empty.
  - string `"on"`/`"off"` case-insensitive: same as bool; any other string raises `ValueError`.
  - dict with only keys among `enabled`, `percent`, `allow`, `deny` (unknown key raises `ValueError`):
    - `enabled` must be bool (default `False`).
    - `percent` if present must be int (not bool) in 0..100; default is 100 when enabled else 0. If `enabled` is false and explicit `percent` is not 0, raise `ValueError`.
    - `allow` / `deny` default `[]`; each must be a list of non-empty strings. Remove duplicates within each list preserving first occurrence. A tenant in both allow and deny raises `ValueError`.
  - Any other value type raises `ValueError`.
- Output: `{"version": 2, "features": {...}}` where each flag (including names only in `disabled`) maps to:
  `{"state": "on" or "off", "rollout": {"percent": int, "allow": [...], "deny": [...]}}`.
  Names only in `disabled` become state `off`, percent 0, empty allow/deny. Feature keys in output are sorted lexicographically.
- Do not mutate `legacy`.

Example: `migrate_flags({"flags": {"beta": {"enabled": True, "percent": 25, "allow": ["t1", "t1"]}, "old": "off"}, "disabled": ["legacy"]})` creates `beta` on/25/allow `["t1"]`, `old` off/0, `legacy` off/0.
''',
    module='utility_flags',
    buggy=r'''
import copy

def migrate_flags(legacy):
    flags = legacy.get('flags', {})
    features = {}
    for name, value in flags.items():
        if isinstance(value, bool):
            features[name] = {'state': 'on' if value else 'off'}
    return {'version': 2, 'features': features}
''',
    fixed=r'''
import copy


def _tenant_list(raw, label):
    if not isinstance(raw, list):
        raise ValueError(label + ' must be list')
    out = []
    seen = set()
    for item in raw:
        if not isinstance(item, str) or not item:
            raise ValueError('invalid tenant in ' + label)
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def migrate_flags(legacy):
    if not isinstance(legacy, dict):
        raise ValueError('legacy must be dict')
    if set(legacy) - {'flags', 'disabled'}:
        raise ValueError('unknown top-level keys')
    flags = legacy.get('flags', {})
    if not isinstance(flags, dict):
        raise ValueError('flags must be dict')
    disabled = legacy.get('disabled', [])
    if not isinstance(disabled, list):
        raise ValueError('disabled must be list')
    disabled_seen = set()
    for name in disabled:
        if not isinstance(name, str) or not name:
            raise ValueError('invalid disabled name')
        if name in disabled_seen:
            raise ValueError('duplicate disabled name')
        disabled_seen.add(name)
    for name in flags:
        if not isinstance(name, str) or not name:
            raise ValueError('invalid flag name')
        if name in disabled_seen:
            raise ValueError('flag both enabled and disabled')

    features = {}
    for name, raw in flags.items():
        allow = []
        deny = []
        if isinstance(raw, bool):
            enabled = raw
            percent = 100 if enabled else 0
        elif isinstance(raw, str):
            low = raw.lower()
            if low == 'on':
                enabled = True
            elif low == 'off':
                enabled = False
            else:
                raise ValueError('invalid flag string')
            percent = 100 if enabled else 0
        elif isinstance(raw, dict):
            if set(raw) - {'enabled', 'percent', 'allow', 'deny'}:
                raise ValueError('unknown flag keys')
            enabled = raw.get('enabled', False)
            if not isinstance(enabled, bool):
                raise ValueError('enabled must be bool')
            if 'percent' in raw:
                percent = raw['percent']
                if isinstance(percent, bool) or not isinstance(percent, int) or not (0 <= percent <= 100):
                    raise ValueError('invalid percent')
                if not enabled and percent != 0:
                    raise ValueError('disabled flag with nonzero percent')
            else:
                percent = 100 if enabled else 0
            allow = _tenant_list(raw.get('allow', []), 'allow')
            deny = _tenant_list(raw.get('deny', []), 'deny')
            if set(allow) & set(deny):
                raise ValueError('tenant in allow and deny')
        else:
            raise ValueError('invalid flag value type')
        features[name] = {
            'state': 'on' if enabled else 'off',
            'rollout': {'percent': percent, 'allow': allow, 'deny': deny},
        }

    for name in disabled_seen:
        features[name] = {
            'state': 'off',
            'rollout': {'percent': 0, 'allow': [], 'deny': []},
        }

    return {'version': 2, 'features': {k: features[k] for k in sorted(features)}}
''',
    visible_test=r'''
import unittest
from utility_flags import migrate_flags

class TestUtilityFlags(unittest.TestCase):
    def test_bool_and_dict(self):
        legacy = {'flags': {
            'new_ui': True,
            'old': False,
            'beta': {'enabled': True, 'percent': 25, 'allow': ['t1'], 'deny': ['t2']},
        }}
        out = migrate_flags(legacy)
        self.assertEqual(out['version'], 2)
        self.assertEqual(list(out['features']), ['beta', 'new_ui', 'old'])
        self.assertEqual(out['features']['new_ui'], {
            'state': 'on', 'rollout': {'percent': 100, 'allow': [], 'deny': []}
        })
        self.assertEqual(out['features']['beta']['rollout'], {
            'percent': 25, 'allow': ['t1'], 'deny': ['t2']
        })

    def test_disabled_list_and_strings(self):
        out = migrate_flags({'flags': {'a': 'ON', 'b': 'off'}, 'disabled': ['c']})
        self.assertEqual(out['features']['a']['state'], 'on')
        self.assertEqual(out['features']['b']['state'], 'off')
        self.assertEqual(out['features']['c'], {
            'state': 'off', 'rollout': {'percent': 0, 'allow': [], 'deny': []}
        })

    def test_validation(self):
        with self.assertRaises(ValueError):
            migrate_flags({'flags': {'a': {'enabled': False, 'percent': 10}}})
        with self.assertRaises(ValueError):
            migrate_flags({'flags': {'a': True}, 'disabled': ['a']})
''',
    hidden_test=r'''
import unittest
from utility_flags import migrate_flags

class TestUtilityFlagsHidden(unittest.TestCase):
    def test_defaults_dedup_and_sorting(self):
        out = migrate_flags({'flags': {
            'z': {'enabled': True, 'allow': ['t1', 't1', 't2']},
            'a': {'enabled': False},
            'm': 'On',
        }})
        self.assertEqual(list(out['features']), ['a', 'm', 'z'])
        self.assertEqual(out['features']['z']['rollout'], {'percent': 100, 'allow': ['t1', 't2'], 'deny': []})
        self.assertEqual(out['features']['a']['rollout']['percent'], 0)
        self.assertEqual(out['features']['m']['state'], 'on')
        self.assertEqual(migrate_flags({}), {'version': 2, 'features': {}})

    def test_validation_cases(self):
        bad = [
            {'flags': {'a': {'enabled': True, 'percent': True}}},
            {'flags': {'a': {'enabled': True, 'percent': 101}}},
            {'flags': {'a': {'enabled': True, 'percent': -1}}},
            {'flags': {'a': {'enabled': False, 'percent': 1}}},
            {'flags': {'a': {'enabled': 'yes'}}},
            {'flags': {'a': {'enabled': True, 'other': 1}}},
            {'flags': {'a': {'enabled': True, 'allow': ['t'], 'deny': ['t']}}},
            {'flags': {'a': {'enabled': True, 'allow': ['']}}},
            {'flags': {'a': {'enabled': True, 'allow': 't'}}},
            {'flags': {'a': 'maybe'}},
            {'flags': {'a': 1}},
            {'flags': {'a': True}, 'disabled': ['a']},
            {'flags': {}, 'disabled': ['a', 'a']},
            {'flags': {}, 'extra': 1},
            {'flags': []},
            {'disabled': ['']},
        ]
        for legacy in bad:
            with self.assertRaises(ValueError):
                migrate_flags(legacy)

    def test_no_mutation(self):
        legacy = {'flags': {'a': {'enabled': True, 'allow': ['t']}}, 'disabled': ['b']}
        snapshot = {'flags': {'a': {'enabled': True, 'allow': ['t']}}, 'disabled': ['b']}
        out = migrate_flags(legacy)
        out['features']['a']['rollout']['allow'].append('x')
        self.assertEqual(legacy, snapshot)
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-07 | assembly | include expansion and merge
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-07',
    title='Assembly line: resolve JSON config includes with cycle and path checks',
    prompt=r'''
Assembly line configuration supports JSON `include` directives that must be expanded and merged.
Implement `load_with_includes(entry_path, files)` in `assembly_includes.py`.

- `files` maps relative POSIX paths (strings) to file contents (JSON strings). Keys must be non-empty relative paths; normalize with `posixpath.normpath`, reject absolute paths or paths escaping above root (`..`), and reject duplicate keys that normalize to the same path with `ValueError`. Entry path is normalized the same way; non-string/empty paths raise `ValueError`.
- Each referenced file must exist in `files`; content must be a string; parse with `json.loads` and require the result to be a dict; invalid JSON/non-dict raises `ValueError`.
- An optional `include` key in a file's JSON object is a non-empty string or a list of non-empty strings; other types raise `ValueError`. Each include path is resolved relative to the directory of the current file using `posixpath.join(dirname(current), include)` then `normpath`; absolute include paths or paths escaping above root raise `ValueError`. Missing files raise `ValueError`.
- Recursively resolve includes (nested includes work). A cycle, including a file including itself, raises `ValueError`. A diamond (same file included through two paths sequentially) is allowed. Cache fully resolved files.
- Merge semantics when combining dicts: deep-merge nested dicts; lists and scalars replace; a `None` value deletes the key from the lower-precedence merged dict (no-op if absent); `None` inside a newly introduced dict is omitted. Includes are merged in listed order (later include wins), then the current file's own keys override the included result. The `include` key itself is never present in the result.
- Return the resolved dict. Do not mutate `files`.

Example files: `app.json` = `{"include":"base.json","db":{"port":2}}`, `base.json` = `{"db":{"host":"h","port":1},"tags":["a"]}` -> `{"db":{"host":"h","port":2},"tags":["a"]}`.
''',
    module='assembly_includes',
    buggy=r'''
import copy
import json

def load_with_includes(entry_path, files):
    data = json.loads(files[entry_path])
    if not isinstance(data, dict):
        raise ValueError('config must be object')
    data.pop('include', None)
    return copy.deepcopy(data)
''',
    fixed=r'''
import copy
import json
import posixpath


def _normalize(path):
    if not isinstance(path, str) or not path:
        raise ValueError('invalid path')
    if path.startswith('/') or path.startswith('\\'):
        raise ValueError('absolute path not allowed')
    norm = posixpath.normpath(path)
    if norm in ('.', '..') or norm.startswith('../') or norm.startswith('/'):
        raise ValueError('path escapes root')
    return norm


def _merge(base, override):
    result = copy.deepcopy(base) if isinstance(base, dict) else {}
    for key, val in override.items():
        if val is None:
            result[key] = None
        elif isinstance(val, dict):
            child = result.get(key)
            if not isinstance(child, dict):
                child = {}
            result[key] = _merge(child, val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def _clean(node):
    if isinstance(node, dict):
        return {k: _clean(v) for k, v in node.items() if v is not None}
    if isinstance(node, list):
        return [_clean(v) for v in node]
    return copy.deepcopy(node)


def load_with_includes(entry_path, files):
    if not hasattr(files, 'items'):
        raise ValueError('files must be mapping')
    normalized = {}
    for path, content in files.items():
        norm = _normalize(path)
        if norm in normalized:
            raise ValueError('duplicate normalized file path')
        if not isinstance(content, str):
            raise ValueError('file content must be str')
        normalized[norm] = content
    entry = _normalize(entry_path)
    cache = {}
    stack = []

    def resolve(path):
        if path in stack:
            raise ValueError('include cycle: ' + path)
        if path in cache:
            return copy.deepcopy(cache[path])
        if path not in normalized:
            raise ValueError('missing file: ' + path)
        try:
            data = json.loads(normalized[path])
        except Exception as exc:
            raise ValueError('invalid json: ' + path) from exc
        if not isinstance(data, dict):
            raise ValueError('config must be a JSON object')
        include = data.pop('include', None)
        includes = []
        if include is None:
            includes = []
        elif isinstance(include, str):
            if not include:
                raise ValueError('empty include')
            includes = [include]
        elif isinstance(include, list):
            for item in include:
                if not isinstance(item, str) or not item:
                    raise ValueError('invalid include item')
            includes = include
        else:
            raise ValueError('invalid include type')
        stack.append(path)
        try:
            merged = {}
            base_dir = posixpath.dirname(path)
            for inc in includes:
                if inc.startswith('/') or inc.startswith('\\'):
                    raise ValueError('absolute include')
                inc_path_raw = posixpath.join(base_dir, inc) if base_dir else inc
                inc_path = _normalize(inc_path_raw)
                merged = _merge(merged, resolve(inc_path))
            merged = _merge(merged, data)
        finally:
            stack.pop()
        cache[path] = merged
        return copy.deepcopy(merged)

    return _clean(resolve(entry))
''',
    visible_test=r'''
import json
import unittest
from assembly_includes import load_with_includes

class TestAssemblyIncludes(unittest.TestCase):
    def test_include_and_override(self):
        files = {
            'app.json': json.dumps({'include': 'base.json', 'db': {'port': 2}}),
            'base.json': json.dumps({'db': {'host': 'h', 'port': 1}, 'tags': ['a']}),
        }
        self.assertEqual(load_with_includes('app.json', files), {
            'db': {'host': 'h', 'port': 2}, 'tags': ['a']
        })

    def test_nested_relative_include(self):
        files = {
            'conf/app.json': json.dumps({'include': ['../common.json', 'local.json']}),
            'common.json': json.dumps({'a': 1, 'b': {'x': 1}}),
            'conf/local.json': json.dumps({'b': {'y': 2}}),
        }
        self.assertEqual(load_with_includes('conf/app.json', files), {
            'a': 1, 'b': {'x': 1, 'y': 2}
        })

    def test_cycle_and_escape(self):
        files = {'a.json': json.dumps({'include': 'b.json'}),
                 'b.json': json.dumps({'include': 'a.json'})}
        with self.assertRaises(ValueError):
            load_with_includes('a.json', files)
        with self.assertRaises(ValueError):
            load_with_includes('a.json', {'a.json': json.dumps({'include': '../x.json'})})
''',
    hidden_test=r'''
import json
import unittest
from assembly_includes import load_with_includes

class TestAssemblyIncludesHidden(unittest.TestCase):
    def test_null_delete_and_list_replace(self):
        files = {
            'a.json': json.dumps({'include': ['b.json', 'c.json'], 'keep': 1}),
            'b.json': json.dumps({'x': 1, 'y': 2, 'lst': [1], 'nested': {'a': 1, 'b': 2}}),
            'c.json': json.dumps({'x': None, 'lst': [2], 'nested': {'b': None, 'c': 3}}),
        }
        self.assertEqual(load_with_includes('a.json', files), {
            'keep': 1, 'y': 2, 'lst': [2], 'nested': {'a': 1, 'c': 3}
        })

    def test_diamond_allowed_and_cached(self):
        files = {
            'top.json': json.dumps({'include': ['l.json', 'r.json']}),
            'l.json': json.dumps({'include': 'base.json', 'l': 1}),
            'r.json': json.dumps({'include': 'base.json', 'r': 2}),
            'base.json': json.dumps({'base': {'v': 0}}),
        }
        self.assertEqual(load_with_includes('top.json', files), {
            'base': {'v': 0}, 'l': 1, 'r': 2
        })
        self.assertEqual(
            load_with_includes('a.json', {'a.json': json.dumps({'include': [], 'x': 1})}),
            {'x': 1},
        )

    def test_errors(self):
        cases = [
            ('a.json', {'a.json': 'not json'}),
            ('a.json', {'a.json': '[]'}),
            ('a.json', {'a.json': json.dumps({'include': 5})}),
            ('a.json', {'a.json': json.dumps({'include': [5]})}),
            ('a.json', {'a.json': json.dumps({'include': 'missing.json'})}),
            ('a.json', {'a.json': json.dumps({'include': '/abs.json'})}),
            ('../a.json', {'a.json': '{}'}),
            ('a.json', {'./a.json': '{}', 'a.json': '{}'}),
            ('a.json', {'a.json': 5}),
        ]
        for entry, files in cases:
            with self.assertRaises(ValueError):
                load_with_includes(entry, files)

    def test_self_cycle_and_missing_entry(self):
        with self.assertRaises(ValueError):
            load_with_includes('a.json', {'a.json': json.dumps({'include': 'a.json'})})
        with self.assertRaises(ValueError):
            load_with_includes('missing.json', {'a.json': '{}'})

    def test_no_mutation_and_own_null(self):
        files = {
            'a.json': json.dumps({'include': 'b.json', 'x': None}),
            'b.json': json.dumps({'x': 1, 'y': 2}),
        }
        snapshot = dict(files)
        out = load_with_includes('a.json', files)
        self.assertEqual(out, {'y': 2})
        self.assertEqual(files, snapshot)
        out['y'] = 99
        self.assertEqual(json.loads(files['b.json'])['y'], 2)
''',
))

# ---------------------------------------------------------------------------
# D: config-migration-08 | academy | rate/quota spec normalizer
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='config-migration-08',
    title='Academy API: normalize human-readable rate limit specs',
    prompt=r'''
Academy API gateway config stores rate limits as human-readable strings.
Implement `normalize_rates(rates)` in `academy_rates.py`.

- `rates` must be a dict mapping non-empty string names to spec strings; otherwise raise `ValueError`. Return a new dict sorted lexicographically by name; no input mutation.
- Each spec is stripped and internal whitespace collapsed to single spaces, then matched case-insensitively against:
  `<limit>/<window>` or `<limit> per <window>`, optionally followed by ` burst <n>` (with at least one space before `burst` and before the number).
  - `<limit>` is a positive decimal integer (no sign; must be >= 1).
  - `<window>` is either `<amount> <unit>` / `<amount><unit>` (e.g. `15m`, `15 minutes`, `1 hour`) or just `<unit>` meaning amount 1 (e.g. `min`, `hour`). `<amount>` is a positive decimal integer (>= 1).
  - Units case-insensitive: `s`, `sec`, `secs`, `second`, `seconds` -> 1 second; `m`, `min`, `mins`, `minute`, `minutes` -> 60; `h`, `hr`, `hrs`, `hour`, `hours` -> 3600; `d`, `day`, `days` -> 86400. Unknown units or malformed specs raise `ValueError`.
  - Optional `burst` is a positive integer satisfying `1 <= burst <= limit`; without it, `burst` defaults to `limit`. Invalid burst raises `ValueError`.
- Each value in the returned dict is `{"limit": int, "window_seconds": int, "burst": int}` where `window_seconds = amount * unit_seconds`.
- An empty `rates` dict returns `{}`. Specs must be strings; non-string values raise `ValueError`.

Example: `normalize_rates({"api": "120/min", "login": "5 per 15 minutes burst 3"})` -> `{"api": {"limit": 120, "window_seconds": 60, "burst": 120}, "login": {"limit": 5, "window_seconds": 900, "burst": 3}}`.
''',
    module='academy_rates',
    buggy=r'''
import re

def normalize_rates(rates):
    out = {}
    for name, spec in rates.items():
        count, unit = spec.split('/')
        seconds = {'s': 1, 'm': 60, 'h': 3600}.get(unit, 0)
        out[name] = {'limit': int(count), 'window_seconds': seconds}
    return out
''',
    fixed=r'''
import re

_UNITS = {
    's': 1, 'sec': 1, 'secs': 1, 'second': 1, 'seconds': 1,
    'm': 60, 'min': 60, 'mins': 60, 'minute': 60, 'minutes': 60,
    'h': 3600, 'hr': 3600, 'hrs': 3600, 'hour': 3600, 'hours': 3600,
    'd': 86400, 'day': 86400, 'days': 86400,
}
_SPEC_RE = re.compile(
    r'^(\d+)\s*(?:/|per\b)\s*(?:(\d+)\s*([A-Za-z]+)|([A-Za-z]+))'
    r'(?:\s+burst\s+(\d+))?$', re.IGNORECASE)


def _parse_spec(spec):
    if not isinstance(spec, str):
        raise ValueError('spec must be str')
    s = ' '.join(spec.strip().split())
    if not s:
        raise ValueError('empty spec')
    m = _SPEC_RE.match(s)
    if not m:
        raise ValueError('malformed spec: ' + repr(spec))
    limit = int(m.group(1))
    if limit < 1:
        raise ValueError('limit must be positive')
    if m.group(2) is not None:
        amount = int(m.group(2))
        unit = m.group(3).lower()
    else:
        amount = 1
        unit = m.group(4).lower()
    if amount < 1 or unit not in _UNITS:
        raise ValueError('invalid window')
    if m.group(5) is not None:
        burst = int(m.group(5))
    else:
        burst = limit
    if burst < 1 or burst > limit:
        raise ValueError('invalid burst')
    return {'limit': limit, 'window_seconds': amount * _UNITS[unit], 'burst': burst}


def normalize_rates(rates):
    if not isinstance(rates, dict):
        raise ValueError('rates must be dict')
    out = {}
    for name in rates:
        if not isinstance(name, str) or not name:
            raise ValueError('invalid rate name')
    for name in sorted(rates):
        out[name] = _parse_spec(rates[name])
    return out
''',
    visible_test=r'''
import unittest
from academy_rates import normalize_rates

class TestAcademyRates(unittest.TestCase):
    def test_basic_units_and_burst(self):
        out = normalize_rates({'api': '120/min', 'export': '10/hour burst 3'})
        self.assertEqual(out, {
            'api': {'limit': 120, 'window_seconds': 60, 'burst': 120},
            'export': {'limit': 10, 'window_seconds': 3600, 'burst': 3},
        })

    def test_per_form_and_sorting(self):
        out = normalize_rates({'b': '5 per 15 minutes', 'a': '3/d'})
        self.assertEqual(list(out), ['a', 'b'])
        self.assertEqual(out['b'], {'limit': 5, 'window_seconds': 900, 'burst': 5})
        self.assertEqual(out['a']['window_seconds'], 86400)

    def test_errors(self):
        for spec in ('10', '0/min', '10/wat', '10/min burst 20', '10/min burst 0'):
            with self.assertRaises(ValueError):
                normalize_rates({'x': spec})
''',
    hidden_test=r'''
import unittest
from academy_rates import normalize_rates

class TestAcademyRatesHidden(unittest.TestCase):
    def test_window_forms_and_case_whitespace(self):
        out = normalize_rates({'a': '  60 / Secs ', 'b': '2 PER 15M', 'c': '4 per 2 hrs',
                               'd': '9/2hrs', 'e': '1/day'})
        self.assertEqual(out['a'], {'limit': 60, 'window_seconds': 1, 'burst': 60})
        self.assertEqual(out['b'], {'limit': 2, 'window_seconds': 900, 'burst': 2})
        self.assertEqual(out['c'], {'limit': 4, 'window_seconds': 7200, 'burst': 4})
        self.assertEqual(out['d'], {'limit': 9, 'window_seconds': 7200, 'burst': 9})
        self.assertEqual(out['e']['window_seconds'], 86400)

    def test_malformed_specs(self):
        bad = [
            '', '10', '/min', '10/', '10 per', '10 per min extra',
            '10/min burst', '10/min burst -1', '10/min burst 11',
            '10/min burst 0', '-5/min', '1.5/min', '10/0s', '10 per 0 min',
            '10 per 15', '10 per 15 fortnights', '10foo/min',
        ]
        for spec in bad:
            with self.assertRaises(ValueError):
                normalize_rates({'x': spec})

    def test_burst_bounds_and_empty(self):
        out = normalize_rates({'a': '10/min burst 1', 'b': '1/s burst 1'})
        self.assertEqual(out['a']['burst'], 1)
        self.assertEqual(out['b'], {'limit': 1, 'window_seconds': 1, 'burst': 1})
        self.assertEqual(normalize_rates({}), {})
        with self.assertRaises(ValueError):
            normalize_rates({'': '1/s'})
        with self.assertRaises(ValueError):
            normalize_rates({'a': 5})
        with self.assertRaises(ValueError):
            normalize_rates([])

    def test_no_mutation(self):
        rates = {'z': '5/min', 'a': '1/s'}
        out = normalize_rates(rates)
        self.assertEqual(rates, {'z': '5/min', 'a': '1/s'})
        out['a']['limit'] = 99
        self.assertEqual(normalize_rates(rates)['a']['limit'], 1)
''',
))

# ---------------------------------------------------------------------------
# D: json-to-env | treasury | JSON profile config -> env mapping
# ---------------------------------------------------------------------------
BANK_D.append(add(
    bank='D', task_id='json-to-env',
    title='Treasury service: render profile-based JSON config as an env mapping',
    prompt=r'''
Treasury service configs are JSON documents with defaults and named profiles; they must become an environment mapping.
Implement `build_env(config, profile=None, prefix="TREASURY_")` in `treasury_jsonenv.py`.

- `config` must be a dict containing only optional keys `defaults` and `profiles` (unknown top-level keys raise `ValueError`). `defaults` must be a dict if present (default `{}`). `profiles` must be a dict if present (default `{}`) mapping non-empty strings to dicts; otherwise `ValueError`.
- `profile` may be `None` (no profile overrides) or a string name that must exist in `profiles`; otherwise `ValueError`. Non-dict profile value raises `ValueError`.
- Compute effective config by deep-merging `defaults` then the selected profile overrides:
  - dicts merge recursively; lists/scalars replace; a `None` value deletes the key from the lower layer (no-op if absent); `None` inside a newly introduced dict is omitted.
- Flatten the effective config into environment variables:
  - Nested non-empty dicts recurse using `__` between components; empty dicts contribute no variables. Key components must be non-empty strings; normalize each component to uppercase replacing every run of non-alphanumeric characters with `_` and stripping leading/trailing `_`; empty normalized component raises `ValueError`.
  - `prefix` must be a string that is empty or matches `^[A-Z][A-Z0-9_]*_$`; else `ValueError`. Final key = prefix + joined normalized components; collisions raise `ValueError`.
- Value stringification: `bool` -> `"1"`/`"0"` (check before int); `int` -> decimal; `float` -> `repr(value)` with non-finite values raising `ValueError`; `str` -> itself; `list` -> compact JSON (`separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False`; invalid/non-JSON-serializable raises `ValueError`). `None` leaves are omitted. Other value types raise `ValueError`.
- Return a dict mapping env variable name -> string value with keys inserted in lexicographic order. Do not mutate `config`.

Example: `build_env({"defaults": {"db": {"host": "h"}}, "profiles": {"prod": {"db": {"port": 5432}, "debug": False}}}, profile="prod")` -> `{"TREASURY_DB__HOST": "h", "TREASURY_DB__PORT": "5432", "TREASURY_DEBUG": "0"}`.
''',
    module='treasury_jsonenv',
    buggy=r'''
import copy
import json

def build_env(config, profile=None, prefix='TREASURY_'):
    defaults = config.get('defaults', {})
    out = {}
    def walk(node, comps):
        for k, v in node.items():
            c = comps + [str(k).upper()]
            if isinstance(v, dict):
                walk(v, c)
            elif v is not None:
                out[prefix + '__'.join(c)] = str(v)
    walk(defaults, [])
    return out
''',
    fixed=r'''
import copy
import json
import math
import re

_PREFIX_RE = re.compile(r'^(?:[A-Z][A-Z0-9_]*_)?$')


def _merge(base, override):
    result = copy.deepcopy(base) if isinstance(base, dict) else {}
    for key, val in override.items():
        if val is None:
            result.pop(key, None)
        elif isinstance(val, dict):
            child = result.get(key)
            if not isinstance(child, dict):
                child = {}
            result[key] = _merge(child, val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def _norm(seg):
    if not isinstance(seg, str) or not seg:
        raise ValueError('key must be non-empty str')
    out = re.sub(r'[^A-Za-z0-9]+', '_', seg).strip('_').upper()
    if not out:
        raise ValueError('empty normalized key')
    return out


def _stringify(v):
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError('non-finite float')
        return repr(v)
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        try:
            return json.dumps(v, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError('json list error') from exc
    raise ValueError('unsupported value type')


def build_env(config, profile=None, prefix='TREASURY_'):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if set(config) - {'defaults', 'profiles'}:
        raise ValueError('unknown top-level keys')
    if not isinstance(prefix, str) or not _PREFIX_RE.match(prefix):
        raise ValueError('invalid prefix')
    defaults = config.get('defaults', {})
    if not isinstance(defaults, dict):
        raise ValueError('defaults must be dict')
    profiles = config.get('profiles', {})
    if not isinstance(profiles, dict):
        raise ValueError('profiles must be dict')
    for name, body in profiles.items():
        if not isinstance(name, str) or not name or not isinstance(body, dict):
            raise ValueError('invalid profile')
    if profile is None:
        effective = _merge({}, defaults)
    else:
        if not isinstance(profile, str) or profile not in profiles:
            raise ValueError('unknown profile')
        effective = _merge(_merge({}, defaults), profiles[profile])

    values = {}
    seen = set()

    def walk(node, comps):
        for key, val in node.items():
            ncomps = comps + [_norm(key)]
            if isinstance(val, dict):
                if val:
                    walk(val, ncomps)
                continue
            if val is None:
                continue
            name = prefix + '__'.join(ncomps)
            if name in seen:
                raise ValueError('variable collision: ' + name)
            seen.add(name)
            values[name] = _stringify(val)

    walk(effective, [])
    return {k: values[k] for k in sorted(values)}
''',
    visible_test=r'''
import unittest
from treasury_jsonenv import build_env

class TestTreasuryJsonEnv(unittest.TestCase):
    def test_defaults_and_profile(self):
        cfg = {
            'defaults': {'db': {'host': 'h', 'port': 1}, 'debug': False},
            'profiles': {'prod': {'db': {'port': 5432}, 'debug': False}},
        }
        out = build_env(cfg, profile='prod')
        self.assertEqual(out, {
            'TREASURY_DB__HOST': 'h',
            'TREASURY_DB__PORT': '5432',
            'TREASURY_DEBUG': '0',
        })

    def test_no_profile_and_types(self):
        cfg = {'defaults': {'flag': True, 'n': 5, 'lst': [1, 'a'], 'gone': None}}
        out = build_env(cfg, prefix='APP_')
        self.assertEqual(out, {
            'APP_FLAG': '1', 'APP_N': '5', 'APP_LST': '[1,"a"]'
        })

    def test_errors(self):
        with self.assertRaises(ValueError):
            build_env({'defaults': {}}, profile='missing')
        with self.assertRaises(ValueError):
            build_env({'other': {}})
''',
    hidden_test=r'''
import unittest
from treasury_jsonenv import build_env

class TestTreasuryJsonEnvHidden(unittest.TestCase):
    def test_profile_null_delete_and_list_replace(self):
        cfg = {
            'defaults': {'a': {'x': 1, 'y': 2}, 'lst': [1], 'kill': 1},
            'profiles': {'p': {'a': {'y': None, 'z': 3}, 'lst': [2], 'kill': None}},
        }
        self.assertEqual(build_env(cfg, profile='p', prefix=''), {
            'A__X': '1', 'A__Z': '3', 'LST': '[2]'
        })
        self.assertEqual(build_env(cfg, profile=None, prefix='')['KILL'], '1')

    def test_key_normalization_collision_and_empty_dict(self):
        cfg = {'defaults': {'max-retries': 3, 'db': {'read-replica': 'r1'}, 'empty': {}}}
        self.assertEqual(build_env(cfg, prefix=''), {
            'DB__READ_REPLICA': 'r1', 'MAX_RETRIES': '3'
        })
        with self.assertRaises(ValueError):
            build_env({'defaults': {'a-b': 1, 'a_b': 2}}, prefix='')
        with self.assertRaises(ValueError):
            build_env({'defaults': {'---': 1}}, prefix='')
        with self.assertRaises(ValueError):
            build_env({'defaults': {1: 'x'}}, prefix='')

    def test_validation_and_value_errors(self):
        bad_configs = [
            [], {'defaults': []}, {'profiles': []}, {'profiles': {'': {}}},
            {'profiles': {'p': 5}}, {'defaults': {}, 'profiles': {}, 'extra': 1},
        ]
        for cfg in bad_configs:
            with self.assertRaises(ValueError):
                build_env(cfg)
        with self.assertRaises(ValueError):
            build_env({'profiles': {}}, profile=5)
        with self.assertRaises(ValueError):
            build_env({'defaults': {'x': float('inf')}}, prefix='')
        with self.assertRaises(ValueError):
            build_env({'defaults': {'x': [float('nan')]}}, prefix='')
        with self.assertRaises(ValueError):
            build_env({'defaults': {'x': {1, 2}}}, prefix='')
        with self.assertRaises(ValueError):
            build_env({'defaults': {'x': 1}}, prefix='bad_')

    def test_sorted_no_mutation_and_floats(self):
        cfg = {'defaults': {'z': 1.0, 'a': {'b': [1, None]}}, 'profiles': {}}
        snapshot = {'defaults': {'z': 1.0, 'a': {'b': [1, None]}}, 'profiles': {}}
        out = build_env(cfg, prefix='')
        self.assertEqual(list(out), ['A__B', 'Z'])
        self.assertEqual(out['A__B'], '[1,null]')
        self.assertEqual(out['Z'], '1.0')
        self.assertEqual(cfg, snapshot)
''',
))

BANK_E = []

# ---------------------------------------------------------------------------
# E: config-migration-02 | warehouse | TOML -> JSON
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-02',
    title='Warehouse settings: migrate TOML config to JSON-compatible dicts',
    prompt=r'''
Warehouse tooling is moving from TOML configuration files to JSON.
Implement `load_toml_config(text)` in `warehouse_toml.py`.

- `text` must be a string; otherwise raise `ValueError`. Parse with the standard library `tomllib`; TOML syntax errors raise `ValueError`.
- Convert the parsed document recursively into JSON-compatible Python values:
  - dict -> new dict with the same string keys and converted values.
  - list -> new list with converted elements.
  - `str`, `bool`, `int` -> unchanged.
  - `float` -> unchanged if finite; `nan`, `inf`, `-inf` raise `ValueError`.
  - `datetime.datetime`, `datetime.date`, `datetime.time` (TOML dates/times/datetimes) -> ISO-8601 string using the object's `isoformat()` (check `datetime` before `date`, since `datetime` is a subclass of `date`).
  - Any other parsed type raises `ValueError`.
- Return the converted dict. An empty TOML document returns `{}`.

Example: `load_toml_config('when = 2024-01-02T03:04:05Z\n[db]\nport = 5432\n')` -> `{"when": "2024-01-02T03:04:05+00:00", "db": {"port": 5432}}`.
''',
    module='warehouse_toml',
    buggy=r'''
import tomllib

def load_toml_config(text):
    if not isinstance(text, str):
        raise ValueError('text must be str')
    return tomllib.loads(text)
''',
    fixed=r'''
import datetime
import math
import tomllib


def _convert(node):
    if isinstance(node, dict):
        return {k: _convert(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_convert(v) for v in node]
    if isinstance(node, (str, bool, int)):
        return node
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError('non-finite float in TOML')
        return node
    if isinstance(node, (datetime.datetime, datetime.date, datetime.time)):
        return node.isoformat()
    raise ValueError('unsupported TOML value type: ' + type(node).__name__)


def load_toml_config(text):
    if not isinstance(text, str):
        raise ValueError('text must be str')
    try:
        parsed = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, ValueError) as exc:
        raise ValueError('invalid TOML') from exc
    return _convert(parsed)
''',
    visible_test=r'''
import unittest
from warehouse_toml import load_toml_config

class TestWarehouseToml(unittest.TestCase):
    def test_basic_tables_arrays_and_dates(self):
        text = """
        title = "bay 7"
        active = true
        when = 2024-01-02T03:04:05Z
        day = 2024-05-06
        [db]
        port = 5432
        ratio = 1.5
        tags = ["a", "b"]
        [[shelf]]
        code = "A1"
        [[shelf]]
        code = "B2"
        """
        out = load_toml_config(text)
        self.assertEqual(out['title'], 'bay 7')
        self.assertIs(out['active'], True)
        self.assertEqual(out['when'], '2024-01-02T03:04:05+00:00')
        self.assertEqual(out['day'], '2024-05-06')
        self.assertEqual(out['db'], {'port': 5432, 'ratio': 1.5, 'tags': ['a', 'b']})
        self.assertEqual(out['shelf'], [{'code': 'A1'}, {'code': 'B2'}])

    def test_invalid_toml_and_empty(self):
        with self.assertRaises(ValueError):
            load_toml_config('x = [1,')
        self.assertEqual(load_toml_config(''), {})
''',
    hidden_test=r'''
import unittest
from warehouse_toml import load_toml_config

class TestWarehouseTomlHidden(unittest.TestCase):
    def test_datetime_variants_and_time(self):
        text = ('a = 2024-01-02T03:04:05\n'
                'b = 2024-01-02T03:04:05.123456+05:30\n'
                'c = 03:04:05\n'
                'd = 1979-05-27T07:32:00\n')
        out = load_toml_config(text)
        self.assertEqual(out['a'], '2024-01-02T03:04:05')
        self.assertEqual(out['b'], '2024-01-02T03:04:05.123456+05:30')
        self.assertEqual(out['c'], '03:04:05')
        self.assertEqual(out['d'], '1979-05-27T07:32:00')

    def test_nested_tables_arrays_of_tables_and_unicode(self):
        text = """
        [a.b]
        c = "héllo"
        [[items]]
        n = 1
        [items.meta]
        ok = true
        [[items]]
        n = 2
        """
        self.assertEqual(load_toml_config(text), {
            'a': {'b': {'c': 'héllo'}},
            'items': [{'n': 1, 'meta': {'ok': True}}, {'n': 2}],
        })

    def test_nonfinite_rejected(self):
        for text in ('x = nan\n', 'x = inf\n', 'x = -inf\n'):
            with self.assertRaises(ValueError):
                load_toml_config(text)

    def test_bad_inputs(self):
        for bad in (b'x = 1', None, 5, '[[[bad'):
            with self.assertRaises(ValueError):
                load_toml_config(bad)

    def test_int_bool_float_and_dotted_keys(self):
        out = load_toml_config('a.b = 1\nx = false\ny = -2.5\n')
        self.assertEqual(out, {'a': {'b': 1}, 'x': False, 'y': -2.5})
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-03 | laboratory | schema validation + defaults
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-03',
    title='Laboratory configs: validate against a schema and apply defaults',
    prompt=r'''
Laboratory instrument configs must be validated against a JSON-schema-like rule map with defaults applied.
Implement `apply_schema(config, schema)` in `lab_schema.py`.

- `config` must be a dict; `schema` must be a dict mapping field names (strings) to field spec dicts; otherwise `ValueError`.
- Field spec allowed keys: `type`, `required`, `default`, `enum`, `min`, `max`, `min_length`, `max_length`, `properties`, `items`. Unknown keys or invalid schema structure raise `ValueError`. `type` is required and must be one of `string`, `integer`, `number`, `boolean`, `list`, `object`.
  - `required` must be bool (default `False`).
  - `default` may be any value.
  - `enum` must be a non-empty list.
  - `min`/`max` must be int/float (not bool), finite, and are only allowed when `type` is `integer` or `number`; they are inclusive bounds.
  - `min_length`/`max_length` must be non-negative ints (not bool), inclusive, and are only allowed when `type` is `string` or `list`.
  - `properties` is only allowed for `object` and must be a dict mapping field names to nested field specs.
  - `items` is only allowed for `list` and must be a field spec dict (same rules minus `required`/`default`? `required` and `default` are allowed in the schema but ignored for item validation).
- Processing an object mapping against a properties map:
  - Unknown keys (not in the properties map) are allowed and preserved as deep copies.
  - For each field in the schema: if missing and `default` is present, insert a deep copy of the default then validate it; if missing, required true, and no default, raise `ValueError`; if missing and not required, omit it from the result.
  - Validate present values by type:
    - `string`: must be `str`; length bounds on characters.
    - `integer`: must be `int` and not `bool`; min/max bounds.
    - `number`: must be `int`/`float` and not `bool`, finite; min/max bounds; value preserved.
    - `boolean`: must be `bool`.
    - `list`: must be `list`; length bounds; if `items` present, validate each element with that item spec (recursively).
    - `object`: must be `dict`; if `properties` present, process it recursively as a nested schema (defaults applied, unknown keys preserved); `properties` absent means any dict keys/values allowed.
  - `enum` if present: value must have the same type as and equal one of the enum entries; otherwise `ValueError`.
- Validate the entire schema structure (including nested specs) even for fields absent from config, raising `ValueError` on malformed specs.
- Do not mutate `config` or `schema`. Return the normalized deep-copied dict.

Example: schema `{"port": {"type": "integer", "required": True, "min": 1}, "mode": {"type": "string", "default": "auto", "enum": ["auto", "manual"]}}` with config `{"port": 502}` -> `{"port": 502, "mode": "auto"}`.
''',
    module='lab_schema',
    buggy=r'''
import copy

def apply_schema(config, schema):
    if not isinstance(config, dict) or not isinstance(schema, dict):
        raise ValueError('config and schema must be dicts')
    out = copy.deepcopy(config)
    for name, spec in schema.items():
        if name not in out and 'default' in spec:
            out[name] = copy.deepcopy(spec['default'])
    return out
''',
    fixed=r'''
import copy
import math

_TYPES = {'string', 'integer', 'number', 'boolean', 'list', 'object'}
_SPEC_KEYS = {'type', 'required', 'default', 'enum', 'min', 'max',
              'min_length', 'max_length', 'properties', 'items'}


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _check_spec(spec):
    if not isinstance(spec, dict):
        raise ValueError('field spec must be dict')
    if set(spec) - _SPEC_KEYS:
        raise ValueError('unknown spec keys')
    typ = spec.get('type')
    if typ not in _TYPES:
        raise ValueError('invalid or missing type')
    if 'required' in spec and not isinstance(spec['required'], bool):
        raise ValueError('required must be bool')
    if 'enum' in spec:
        enum = spec['enum']
        if not isinstance(enum, list) or not enum:
            raise ValueError('enum must be non-empty list')
    for bound in ('min', 'max'):
        if bound in spec:
            val = spec[bound]
            if not _is_number(val) or not math.isfinite(val):
                raise ValueError('invalid ' + bound)
            if typ not in ('integer', 'number'):
                raise ValueError(bound + ' only valid for numbers')
    for bound in ('min_length', 'max_length'):
        if bound in spec:
            val = spec[bound]
            if not _is_int(val) or val < 0:
                raise ValueError('invalid ' + bound)
            if typ not in ('string', 'list'):
                raise ValueError(bound + ' only valid for string/list')
    if 'properties' in spec:
        if typ != 'object' or not isinstance(spec['properties'], dict):
            raise ValueError('invalid properties')
        for name, child in spec['properties'].items():
            if not isinstance(name, str):
                raise ValueError('property name must be str')
            _check_spec(child)
    if 'items' in spec:
        if typ != 'list':
            raise ValueError('items only valid for list')
        _check_spec(spec['items'])


def _enum_match(value, enum):
    for entry in enum:
        if type(entry) is type(value) and entry == value:
            return True
    return False


def _validate_value(value, spec):
    typ = spec['type']
    if typ == 'string':
        if not isinstance(value, str):
            raise ValueError('expected string')
        if 'min_length' in spec and len(value) < spec['min_length']:
            raise ValueError('string too short')
        if 'max_length' in spec and len(value) > spec['max_length']:
            raise ValueError('string too long')
    elif typ == 'integer':
        if not _is_int(value):
            raise ValueError('expected integer')
        if 'min' in spec and value < spec['min']:
            raise ValueError('integer below min')
        if 'max' in spec and value > spec['max']:
            raise ValueError('integer above max')
    elif typ == 'number':
        if not _is_number(value) or not math.isfinite(value):
            raise ValueError('expected finite number')
        if 'min' in spec and value < spec['min']:
            raise ValueError('number below min')
        if 'max' in spec and value > spec['max']:
            raise ValueError('number above max')
    elif typ == 'boolean':
        if not isinstance(value, bool):
            raise ValueError('expected boolean')
    elif typ == 'list':
        if not isinstance(value, list):
            raise ValueError('expected list')
        if 'min_length' in spec and len(value) < spec['min_length']:
            raise ValueError('list too short')
        if 'max_length' in spec and len(value) > spec['max_length']:
            raise ValueError('list too long')
        if 'items' in spec:
            value = [_validate_value(item, spec['items']) for item in value]
        else:
            value = copy.deepcopy(value)
    elif typ == 'object':
        if not isinstance(value, dict):
            raise ValueError('expected object')
        if 'properties' in spec:
            value = _apply_properties(value, spec['properties'])
        else:
            value = copy.deepcopy(value)
    else:
        raise ValueError('unknown type')
    if 'enum' in spec and not _enum_match(value, spec['enum']):
        raise ValueError('value not in enum')
    return value


def _apply_properties(config, properties):
    out = {}
    for key, value in config.items():
        if not isinstance(key, str):
            raise ValueError('config key must be str')
        if key not in properties:
            out[key] = copy.deepcopy(value)
    for name, spec in properties.items():
        if name in config:
            out[name] = _validate_value(config[name], spec)
        elif 'default' in spec:
            out[name] = _validate_value(copy.deepcopy(spec['default']), spec)
        elif spec.get('required', False):
            raise ValueError('missing required field: ' + name)
    return out


def apply_schema(config, schema):
    if not isinstance(config, dict) or not isinstance(schema, dict):
        raise ValueError('config and schema must be dicts')
    for name, spec in schema.items():
        if not isinstance(name, str):
            raise ValueError('schema field name must be str')
        _check_spec(spec)
    return _apply_properties(config, schema)
''',
    visible_test=r'''
import unittest
from lab_schema import apply_schema

class TestLabSchema(unittest.TestCase):
    def test_defaults_and_required(self):
        schema = {
            'port': {'type': 'integer', 'required': True, 'min': 1, 'max': 65535},
            'mode': {'type': 'string', 'default': 'auto', 'enum': ['auto', 'manual']},
        }
        self.assertEqual(apply_schema({'port': 502, 'extra': [1]}, schema),
                         {'port': 502, 'mode': 'auto', 'extra': [1]})
        with self.assertRaises(ValueError):
            apply_schema({'mode': 'auto'}, schema)

    def test_nested_object_and_list_items(self):
        schema = {
            'db': {'type': 'object', 'required': True, 'properties': {
                'host': {'type': 'string', 'required': True},
                'port': {'type': 'integer', 'default': 5432},
            }},
            'tags': {'type': 'list', 'items': {'type': 'string'}, 'min_length': 1},
        }
        out = apply_schema({'db': {'host': 'h'}, 'tags': ['a']}, schema)
        self.assertEqual(out, {'db': {'host': 'h', 'port': 5432}, 'tags': ['a']})
        with self.assertRaises(ValueError):
            apply_schema({'db': {'host': 'h'}, 'tags': [1]}, schema)

    def test_bounds_enum_and_types(self):
        schema = {'n': {'type': 'integer', 'min': 1, 'max': 3},
                  'x': {'type': 'number'}, 'b': {'type': 'boolean'}}
        with self.assertRaises(ValueError):
            apply_schema({'n': 0}, schema)
        with self.assertRaises(ValueError):
            apply_schema({'b': 1}, schema)
''',
    hidden_test=r'''
import math
import unittest
from lab_schema import apply_schema

class TestLabSchemaHidden(unittest.TestCase):
    def test_number_nan_inf_and_bool_int_distinction(self):
        schema = {'x': {'type': 'number'}, 'i': {'type': 'integer'}}
        for bad in (math.nan, math.inf, -math.inf, True):
            with self.assertRaises(ValueError):
                apply_schema({'x': bad}, schema)
        with self.assertRaises(ValueError):
            apply_schema({'i': True}, schema)
        self.assertEqual(apply_schema({'x': 2}, schema), {'x': 2})

    def test_enum_type_sensitive_and_string_lengths(self):
        schema = {'a': {'type': 'string', 'enum': ['1', 'x'], 'min_length': 1, 'max_length': 2}}
        self.assertEqual(apply_schema({'a': 'x'}, schema), {'a': 'x'})
        for val in ('12', '1a', ''):
            with self.assertRaises(ValueError):
                apply_schema({'a': val}, schema)
        schema2 = {'a': {'type': 'integer', 'enum': [1]}}
        with self.assertRaises(ValueError):
            apply_schema({'a': True}, schema2)

    def test_invalid_schema_even_if_field_absent(self):
        bad_specs = [
            {'type': 'wat'},
            {'type': 'integer', 'min': True},
            {'type': 'integer', 'min': math.inf},
            {'type': 'string', 'min': 1},
            {'type': 'integer', 'min_length': 1},
            {'type': 'list', 'items': []},
            {'type': 'object', 'properties': []},
            {'type': 'string', 'enum': []},
            {'type': 'string', 'bogus': 1},
            {},
        ]
        for spec in bad_specs:
            with self.assertRaises(ValueError):
                apply_schema({}, {'absent': spec})

    def test_unknown_keys_preserved_and_nested_defaults(self):
        schema = {'db': {'type': 'object', 'properties': {
            'host': {'type': 'string', 'default': 'localhost'},
            'opts': {'type': 'object', 'properties': {'tls': {'type': 'boolean', 'default': False}}},
        }}}
        out = apply_schema({'db': {'extra': {'k': 1}, 'opts': {}}}, schema)
        self.assertEqual(out, {'db': {'extra': {'k': 1}, 'host': 'localhost', 'opts': {'tls': False}}})

    def test_default_is_validated_and_no_mutation(self):
        with self.assertRaises(ValueError):
            apply_schema({}, {'x': {'type': 'integer', 'default': 'bad'}})
        cfg = {'a': {'b': [1]}}
        schema = {'a': {'type': 'object'}}
        out = apply_schema(cfg, schema)
        out['a']['b'].append(2)
        self.assertEqual(cfg, {'a': {'b': [1]}})

    def test_list_any_items_and_lengths(self):
        schema = {'l': {'type': 'list', 'max_length': 2}}
        self.assertEqual(apply_schema({'l': [1, {'a': 2}]}, schema), {'l': [1, {'a': 2}]})
        with self.assertRaises(ValueError):
            apply_schema({'l': [1, 2, 3]}, schema)
        with self.assertRaises(ValueError):
            apply_schema([], {})
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-04 | catalog | nested -> flat dotted map
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-04',
    title='Catalog index: flatten nested config into escaped dotted keys',
    prompt=r'''
Catalog search indexes need a flat map of dotted keys to leaf values.
Implement `flatten_config(config, sep=".")` in `catalog_flatten.py`.

- `config` must be a dict; `sep` must be a non-empty string; otherwise `ValueError`.
- All mapping keys anywhere must be non-empty strings; otherwise `ValueError`.
- Traverse nested dicts depth-first in dict insertion order. Non-empty dicts recurse; leaves are scalars, lists, `None`, or empty dicts (an empty dict is a leaf value `{}`). An empty root config returns `{}`.
- Build each flat key from path components joined by `sep`. Escape each component before joining: first replace every `\` with `\\`, then replace every occurrence of `sep` with `\` followed by `sep`. Thus a literal separator inside a key is distinguishable from a path separator.
- Values are deep-copied. If two leaves somehow produce the same flat key, raise `ValueError`.
- Do not mutate `config`.

Example with default sep: `flatten_config({"a": {"b": 1, "c.d": [2]}, "x": {}})` -> `{"a.b": 1, "a.c\\.d": [2], "x": {}}`. With `sep="::"`, key `"a::b"` becomes `"a\\::b"`.
''',
    module='catalog_flatten',
    buggy=r'''
import copy

def flatten_config(config, sep='.'):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    out = {}
    for key, value in config.items():
        if isinstance(value, dict):
            for child_key, child_val in value.items():
                out[str(key) + sep + str(child_key)] = copy.deepcopy(child_val)
        else:
            out[str(key)] = copy.deepcopy(value)
    return out
''',
    fixed=r'''
import copy


def _escape(component, sep):
    return component.replace('\\', '\\\\').replace(sep, '\\' + sep)


def flatten_config(config, sep='.'):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(sep, str) or not sep:
        raise ValueError('sep must be non-empty str')
    out = {}

    def walk(node, prefix):
        for key, value in node.items():
            if not isinstance(key, str) or not key:
                raise ValueError('keys must be non-empty strings')
            component = _escape(key, sep)
            path = component if prefix == '' else prefix + sep + component
            if isinstance(value, dict) and value:
                walk(value, path)
            else:
                if path in out:
                    raise ValueError('duplicate flattened key: ' + path)
                out[path] = copy.deepcopy(value)

    walk(config, '')
    return out
''',
    visible_test=r'''
import unittest
from catalog_flatten import flatten_config

class TestCatalogFlatten(unittest.TestCase):
    def test_nested_and_lists(self):
        cfg = {'a': {'b': {'c': 1}, 'l': [1, 2]}, 'x': None, 'empty': {}}
        self.assertEqual(flatten_config(cfg), {
            'a.b.c': 1, 'a.l': [1, 2], 'x': None, 'empty': {}
        })

    def test_custom_separator(self):
        cfg = {'a': {'b': 1}}
        self.assertEqual(flatten_config(cfg, sep='::'), {'a::b': 1})

    def test_validation(self):
        with self.assertRaises(ValueError):
            flatten_config([], '.')
        with self.assertRaises(ValueError):
            flatten_config({'a': 1}, '')
        with self.assertRaises(ValueError):
            flatten_config({'': 1}, '.')
''',
    hidden_test=r'''
import unittest
from catalog_flatten import flatten_config

class TestCatalogFlattenHidden(unittest.TestCase):
    def test_escaping_dot_and_backslash(self):
        cfg = {'a.b': {'c\\d': 1}, 'x': {'y.z': 2}}
        self.assertEqual(flatten_config(cfg), {
            'a\\.b.c\\\\d': 1,
            'x.y\\.z': 2,
        })

    def test_escaping_multichar_sep(self):
        cfg = {'a::b': {'c': 1}, 'p\\q': 2}
        self.assertEqual(flatten_config(cfg, sep='::'), {
            'a\\::b::c': 1,
            'p\\\\q': 2,
        })

    def test_empty_config_root_and_deep_copy(self):
        self.assertEqual(flatten_config({}), {})
        payload = [1]
        cfg = {'a': payload}
        out = flatten_config(cfg)
        out['a'].append(2)
        self.assertEqual(payload, [1])

    def test_key_validation_nested(self):
        with self.assertRaises(ValueError):
            flatten_config({'a': {1: 2}}, '.')
        with self.assertRaises(ValueError):
            flatten_config({'a': {'': 1}}, '.')
        with self.assertRaises(ValueError):
            flatten_config({}, 5)

    def test_depth_and_order(self):
        cfg = {'z': {'a': 1, 'b': 2}, 'a': 3}
        out = flatten_config(cfg)
        self.assertEqual(list(out.items()), [('z.a', 1), ('z.b', 2), ('a', 3)])
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-05 | courier | schedule window parser
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-05',
    title='Courier dispatch: parse legacy delivery window schedules',
    prompt=r'''
Courier dispatch windows are stored as compact day/time strings.
Implement `parse_schedule(spec)` in `courier_schedule.py`.

- `spec` must be a non-empty string. Split on commas into window entries; each entry stripped must be non-empty, otherwise `ValueError`.
- Each window entry must have exactly two whitespace-separated tokens: `<days>` and `<start>-<end>`; extra or missing tokens raise `ValueError`.
- `<days>` is either a single day name or a range `A-B` (exactly one hyphen). Day names are case-insensitive and accept `mon`/`monday`, `tue`/`tues`/`tuesday`, `wed`/`wednesday`, `thu`/`thur`/`thurs`/`thursday`, `fri`/`friday`, `sat`/`saturday`, `sun`/`sunday`. Days map Monday=0 through Sunday=6.
  - A single day yields `[d]`.
  - A range yields all days from A to B inclusive; ranges may wrap past Sunday (e.g. `Fri-Mon` -> `[4, 5, 6, 0]`). If A == B the result is `[A]`. Duplicate/invalid day names raise `ValueError`.
- `<start>-<end>`: times are exactly `HH:MM` with two digits for hour and minute, 24-hour clock. Start accepts hours `00`..`23`, end accepts `00`..`23` plus the special `24:00` meaning minute 1440. Minutes must be `00`..`59`. End minutes must be strictly greater than start minutes (otherwise `ValueError`).
- Return a list of dicts in spec order: `{"days": [ints], "start_min": int, "end_min": int}`. Overlapping windows are allowed and kept as written.

Example: `parse_schedule("Mon-Fri 09:00-17:30, Sat 10:00-24:00")` -> `[{"days": [0, 1, 2, 3, 4], "start_min": 540, "end_min": 1050}, {"days": [5], "start_min": 600, "end_min": 1440}]`.
''',
    module='courier_schedule',
    buggy=r'''
import re

def parse_schedule(spec):
    out = []
    days = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
    for part in spec.split(','):
        day_tok, time_tok = part.strip().split()
        d = days[day_tok.lower()[:3]]
        start, end = time_tok.split('-')
        sh, sm = start.split(':')
        eh, em = end.split(':')
        out.append({'days': [d], 'start_min': int(sh) * 60 + int(sm), 'end_min': int(eh) * 60 + int(em)})
    return out
''',
    fixed=r'''
import re

_DAYS = {
    'mon': 0, 'monday': 0,
    'tue': 1, 'tues': 1, 'tuesday': 1,
    'wed': 2, 'wednesday': 2,
    'thu': 3, 'thur': 3, 'thurs': 3, 'thursday': 3,
    'fri': 4, 'friday': 4,
    'sat': 5, 'saturday': 5,
    'sun': 6, 'sunday': 6,
}
_TIME_RE = re.compile(r'^([01]\d|2[0-3]):([0-5]\d)$')


def _parse_days(token):
    if not token:
        raise ValueError('empty days')
    if '-' in token:
        parts = token.split('-')
        if len(parts) != 2:
            raise ValueError('bad day range')
        a_raw, b_raw = parts
        a = _DAYS.get(a_raw.lower())
        b = _DAYS.get(b_raw.lower())
        if a is None or b is None:
            raise ValueError('bad day name')
        if a == b:
            return [a]
        if a < b:
            return list(range(a, b + 1))
        return list(range(a, 7)) + list(range(0, b + 1))
    d = _DAYS.get(token.lower())
    if d is None:
        raise ValueError('bad day name')
    return [d]


def _parse_time(token, allow_24):
    if allow_24 and token == '24:00':
        return 1440
    m = _TIME_RE.match(token)
    if not m:
        raise ValueError('bad time: ' + repr(token))
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_schedule(spec):
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError('spec must be non-empty str')
    windows = []
    for raw in spec.split(','):
        part = raw.strip()
        if not part:
            raise ValueError('empty window')
        fields = part.split()
        if len(fields) != 2:
            raise ValueError('window must have two tokens')
        days_token, time_token = fields
        days = _parse_days(days_token)
        if time_token.count('-') != 1:
            raise ValueError('bad time range')
        start_raw, end_raw = time_token.split('-')
        start = _parse_time(start_raw, allow_24=False)
        end = _parse_time(end_raw, allow_24=True)
        if end <= start:
            raise ValueError('end must be after start')
        windows.append({'days': days, 'start_min': start, 'end_min': end})
    return windows
''',
    visible_test=r'''
import unittest
from courier_schedule import parse_schedule

class TestCourierSchedule(unittest.TestCase):
    def test_single_range_and_multiple(self):
        out = parse_schedule('Mon-Fri 09:00-17:30, Sat 10:00-24:00')
        self.assertEqual(out, [
            {'days': [0, 1, 2, 3, 4], 'start_min': 540, 'end_min': 1050},
            {'days': [5], 'start_min': 600, 'end_min': 1440},
        ])

    def test_single_day(self):
        self.assertEqual(parse_schedule('sun 00:00-01:00'), [
            {'days': [6], 'start_min': 0, 'end_min': 60}
        ])

    def test_invalid(self):
        for spec in ('', 'Funday 09:00-10:00', 'Mon 10:00-09:00', 'Mon 24:00-24:00'):
            with self.assertRaises(ValueError):
                parse_schedule(spec)
''',
    hidden_test=r'''
import unittest
from courier_schedule import parse_schedule

class TestCourierScheduleHidden(unittest.TestCase):
    def test_wrap_range_aliases_and_case(self):
        out = parse_schedule('Fri-Mon 08:00-09:00, Wednesday 05:30-06:45, Tues 23:00-24:00')
        self.assertEqual(out[0]['days'], [4, 5, 6, 0])
        self.assertEqual(out[1], {'days': [2], 'start_min': 330, 'end_min': 405})
        self.assertEqual(out[2], {'days': [1], 'start_min': 1380, 'end_min': 1440})
        self.assertEqual(parse_schedule('Mon-Mon 00:00-00:01')[0]['days'], [0])

    def test_invalid_times_and_structure(self):
        bad = [
            'Mon', 'Mon 9:00-10:00', 'Mon 09:60-10:00', 'Mon 09:00-24:01',
            'Mon 24:00-24:00', 'Mon 10:00-10:00', 'Mon 10:00-09:59',
            'Mon 09:00-17:00 extra', 'Mon 09:00-17:00,', ',Mon 09:00-10:00',
            'Mon-Tue-Wed 09:00-10:00', 'Mon- 09:00-10:00', 'Mon 0900-1000',
            'Mon 09:00-17:00-18:00', 'Mon 09:00 10:00', 'Funday 09:00-10:00',
        ]
        for spec in bad:
            with self.assertRaises(ValueError):
                parse_schedule(spec)
        for spec in (None, [], 5):
            with self.assertRaises(ValueError):
                parse_schedule(spec)

    def test_overlaps_preserved_and_order(self):
        out = parse_schedule('Mon 09:00-12:00, Mon 09:00-12:00')
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0], out[1])
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-06 | microgrid | config redaction
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-06',
    title='Microgrid diagnostics: redact sensitive config keys before export',
    prompt=r'''
Microgrid diagnostic exports must redact sensitive configuration values.
Implement `redact_config(config, patterns, mask="***")` in `microgrid_redact.py`.

- `config` may be any nested structure of dicts, lists, and scalars. `patterns` must be a list or tuple of non-empty strings; `mask` must be a string (may be empty); otherwise raise `ValueError`.
- Recursively copy `config`. For every dict encountered:
  - Keys must be strings; non-string dict keys raise `ValueError`.
  - If a key matches ANY pattern (case-insensitive glob matching using `fnmatch.fnmatchcase(key.lower(), pattern.lower())`), replace that key's entire value with `mask` (even if the value is a dict or list); do NOT recurse into the replaced value.
  - Otherwise keep the key and recursively process its value: dicts recurse, lists recurse element-wise (dicts inside lists are processed), other values are deep-copied.
- An empty `patterns` list returns an unchanged deep copy.
- Do not mutate `config` or `patterns`.

Example: `redact_config({"db": {"password": "p", "host": "h"}, "tokens": [{"api_token": "t1"}]}, ["*pass*", "*token*"], mask="<redacted>")` -> `{"db": {"password": "<redacted>", "host": "h"}, "tokens": [{"api_token": "<redacted>"}]}`.
''',
    module='microgrid_redact',
    buggy=r'''
import copy

def redact_config(config, patterns, mask='***'):
    out = copy.deepcopy(config)
    if isinstance(out, dict):
        for key in list(out):
            if key in patterns:
                out[key] = mask
    return out
''',
    fixed=r'''
import copy
import fnmatch


def redact_config(config, patterns, mask='***'):
    if not isinstance(patterns, (list, tuple)):
        raise ValueError('patterns must be list or tuple')
    lowered = []
    for pat in patterns:
        if not isinstance(pat, str) or not pat:
            raise ValueError('patterns must be non-empty strings')
        lowered.append(pat.lower())
    if not isinstance(mask, str):
        raise ValueError('mask must be str')

    def matches(key):
        low = key.lower()
        return any(fnmatch.fnmatchcase(low, pat) for pat in lowered)

    def walk(node):
        if isinstance(node, dict):
            out = {}
            for key, value in node.items():
                if not isinstance(key, str):
                    raise ValueError('dict keys must be strings')
                if matches(key):
                    out[key] = mask
                else:
                    out[key] = walk(value)
            return out
        if isinstance(node, list):
            return [walk(item) for item in node]
        return copy.deepcopy(node)

    return walk(config)
''',
    visible_test=r'''
import unittest
from microgrid_redact import redact_config

class TestMicrogridRedact(unittest.TestCase):
    def test_nested_and_case_insensitive(self):
        cfg = {'db': {'password': 'p', 'host': 'h'}, 'API_TOKEN': 't'}
        self.assertEqual(
            redact_config(cfg, ['*pass*', '*token*'], mask='X'),
            {'db': {'password': 'X', 'host': 'h'}, 'API_TOKEN': 'X'},
        )

    def test_list_nested_dicts(self):
        cfg = {'items': [{'secret': 1, 'ok': 2}, 'plain']}
        self.assertEqual(
            redact_config(cfg, ['sec?et']),
            {'items': [{'secret': '***', 'ok': 2}, 'plain']},
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            redact_config({}, 'not-list')
        with self.assertRaises(ValueError):
            redact_config({}, [''])
        with self.assertRaises(ValueError):
            redact_config({1: 'x'}, ['*'])
''',
    hidden_test=r'''
import unittest
from microgrid_redact import redact_config

class TestMicrogridRedactHidden(unittest.TestCase):
    def test_matched_subtree_not_recursed(self):
        cfg = {'auth': {'password': 'p', 'token': 't'}, 'ok': 1}
        out = redact_config(cfg, ['AUTH'], mask='M')
        self.assertEqual(out, {'auth': 'M', 'ok': 1})

    def test_fnmatch_wildcards_and_digit_class(self):
        cfg = {'key1': 'a', 'key2': 'b', 'keyx': 'c', 'other': 'd'}
        out = redact_config(cfg, ['key[0-9]'], mask='')
        self.assertEqual(out, {'key1': '', 'key2': '', 'keyx': 'c', 'other': 'd'})

    def test_empty_patterns_and_deep_copy(self):
        cfg = {'a': {'b': [1, {'c': 2}]}}
        out = redact_config(cfg, [])
        self.assertEqual(out, cfg)
        out['a']['b'][1]['c'] = 9
        self.assertEqual(cfg, {'a': {'b': [1, {'c': 2}]}})

    def test_other_pattern_and_mask_errors(self):
        for patterns in (None, {'a'}, ['a', ''], [1]):
            with self.assertRaises(ValueError):
                redact_config({}, patterns)
        with self.assertRaises(ValueError):
            redact_config({}, ['a'], mask=None)
        with self.assertRaises(ValueError):
            redact_config({'b': {1: 2}}, ['a'])

    def test_nested_lists_and_scalars(self):
        cfg = {'x': [[{'Token': 1}], 2], 'y': True, 'z': None}
        self.assertEqual(redact_config(cfg, ['token']), {
            'x': [[{'Token': '***'}], 2], 'y': True, 'z': None
        })
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-07 | production | canonical JSON rendering
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-07',
    title='Production pipeline: render deterministic canonical JSON configs',
    prompt=r'''
Production config snapshots must be rendered deterministically for hashing and diffs.
Implement `canonical_dump(obj)` in `production_canon.py`.

- Accept nested values consisting only of: dict with string keys, list, str, bool, int, float, `None`. Reject any other type (tuple, set, bytes, custom objects, non-string dict keys) with `ValueError`.
- Reject non-finite floats (`nan`, `inf`, `-inf`) anywhere with `ValueError`.
- Render JSON with:
  - dict keys sorted lexicographically recursively (including dicts nested inside lists),
  - list order preserved,
  - 2-space indentation,
  - non-ASCII characters preserved literally (`ensure_ascii=False`),
  - standard Python `json.dumps` formatting for indentation/separators (`indent=2`, `separators` default with `: ` after colons), no NaN/Infinity tokens (`allow_nan=False`).
- Append exactly one trailing `\n` to the JSON text. Empty containers render as `{}` / `[]` (not expanded with newlines).
- Do not mutate `obj`.

Example: `canonical_dump({"b": 1, "a": {"z": True, "y": "é"}})` -> `'{\n  "a": {\n    "y": "é",\n    "z": true\n  },\n  "b": 1\n}\n'`.
''',
    module='production_canon',
    buggy=r'''
import json

def canonical_dump(obj):
    return json.dumps(obj)
''',
    fixed=r'''
import json
import math


def _validate(node):
    if node is None or isinstance(node, (str, bool, int)):
        return
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError('non-finite float')
        return
    if isinstance(node, list):
        for item in node:
            _validate(item)
        return
    if isinstance(node, dict):
        for key, value in node.items():
            if not isinstance(key, str):
                raise ValueError('dict keys must be strings')
            _validate(value)
        return
    raise ValueError('unsupported type: ' + type(node).__name__)


def canonical_dump(obj):
    _validate(obj)
    try:
        text = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True,
                          allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError('cannot render json') from exc
    return text + '\n'
''',
    visible_test=r'''
import unittest
from production_canon import canonical_dump

class TestProductionCanon(unittest.TestCase):
    def test_sorted_pretty_and_unicode(self):
        obj = {'b': 1, 'a': {'z': True, 'y': 'é'}}
        self.assertEqual(canonical_dump(obj),
                         '{\n  "a": {\n    "y": "é",\n    "z": true\n  },\n  "b": 1\n}\n')

    def test_lists_and_empty_containers(self):
        obj = {'l': [{'b': 1, 'a': 2}], 'e': {}, 'f': []}
        self.assertEqual(
            canonical_dump(obj),
            '{\n  "e": {},\n  "f": [],\n  "l": [\n    {\n      "a": 2,\n      "b": 1\n    }\n  ]\n}\n',
        )

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            canonical_dump({'x': float('nan')})
''',
    hidden_test=r'''
import math
import unittest
from production_canon import canonical_dump

class TestProductionCanonHidden(unittest.TestCase):
    def test_scalars_and_trailing_newline(self):
        self.assertEqual(canonical_dump(None), 'null\n')
        self.assertEqual(canonical_dump(True), 'true\n')
        self.assertEqual(canonical_dump(1.5), '1.5\n')
        self.assertEqual(canonical_dump([]), '[]\n')
        self.assertEqual(canonical_dump({}), '{}\n')

    def test_reject_unsupported_types_and_keys(self):
        bad = [
            (1, 2), {1: 'a'}, {'a': {2: 'b'}}, {1, 2}, b'bytes',
            {'x': (1, 2)}, {'x': math.inf}, {'x': -math.inf}, {'x': math.nan},
        ]
        for obj in bad:
            with self.assertRaises(ValueError):
                canonical_dump(obj)

    def test_nested_list_dict_sorting_and_unicode(self):
        obj = {'z': [{'b': 2, 'a': 1}, 'é'], 'a': {'k': None}}
        text = canonical_dump(obj)
        self.assertTrue(text.endswith('}\n'))
        self.assertIn('"a": 1', text)
        self.assertIn('"é"', text)
        self.assertLess(text.index('"a": 1'), text.index('"b": 2'))
        self.assertLess(text.index('"a": {'), text.index('"z": ['))

    def test_no_mutation(self):
        obj = {'b': {'d': 1, 'c': 2}, 'a': [3]}
        snapshot = {'b': {'d': 1, 'c': 2}, 'a': [3]}
        canonical_dump(obj)
        self.assertEqual(obj, snapshot)
''',
))

# ---------------------------------------------------------------------------
# E: config-migration-08 | university | JSON patch operations
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='config-migration-08',
    title='University registry: apply JSON patch operations to config documents',
    prompt=r'''
University registry configs are updated with lists of patch operations.
Implement `apply_patch(config, ops)` in `university_patch.py`.

- `config` must be a dict; `ops` must be a list or tuple of operation dicts; otherwise `ValueError`. Return a deep copy with all operations applied sequentially; never mutate `config`. Any error raises `ValueError`.
- Path syntax: non-empty dot-separated segments. Each segment is a key name matching `^[A-Za-z_][A-Za-z0-9_-]*$` optionally followed by one or more `[N]` index suffixes where `N` is a non-negative integer with no leading zeros except `0`. Brackets cannot start a segment; names before brackets are required. Examples: `a.b[0].c`, `items[1]`, `m[0][1]`. Invalid paths raise `ValueError`.
- Operations are dicts with `op` and `path`, plus required fields below. Unknown/missing/extra keys or unknown `op` raise `ValueError`:
  - `add` (`value` required): parent of `path` must already exist. If final target is a dict key: set it (replace if existing). If final target is a list index: index must be in `0..len`; insert value at that index (shifting right). Otherwise `ValueError`.
  - `remove`: target must exist; remove dict key or list index (shifting left); else `ValueError`.
  - `replace` (`value` required): target must exist; replace dict key value or list element value; else `ValueError`.
  - `move` (`from` required): source path must exist. If source and destination paths are identical, validate existence and do nothing. If source path is a proper prefix of destination path (tokens), raise `ValueError`. Otherwise remove the source value (shifting lists) and then `add` it at `path` using the post-removal document (parent of destination must exist).
  - `copy` (`from` required): source path must exist; deep-copy its value and `add` it at `path` (parent must exist).
  - `test` (`value` required): target must exist and be JSON-equal to `value`: same type for each compared value (bool vs int distinct, int vs float distinct) and recursive equality for lists/dicts; otherwise `ValueError`.
- Values inserted by operations are deep-copied. `ops = []` returns a deep copy of `config`.

Example: `apply_patch({"a": [1]}, [{"op": "add", "path": "a[1]", "value": 2}, {"op": "test", "path": "a", "value": [1, 2]}])` -> `{"a": [1, 2]}`.
''',
    module='university_patch',
    buggy=r'''
import copy

def apply_patch(config, ops):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    out = copy.deepcopy(config)
    for op in ops:
        parts = op['path'].split('.')
        cur = out
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        if op['op'] in ('add', 'replace'):
            cur[parts[-1]] = op['value']
        elif op['op'] == 'remove':
            cur.pop(parts[-1], None)
    return out
''',
    fixed=r'''
import copy
import re

_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_-]*$')


def _parse_path(path):
    if not isinstance(path, str) or not path:
        raise ValueError('invalid path')
    tokens = []
    for segment in path.split('.'):
        if not segment:
            raise ValueError('empty path segment')
        i = 0
        n = len(segment)
        # read key name up to first '['
        start = 0
        while i < n and segment[i] != '[':
            i += 1
        name = segment[start:i]
        if not _NAME_RE.match(name):
            raise ValueError('invalid key segment')
        tokens.append(('key', name))
        while i < n and segment[i] == '[':
            end = segment.find(']', i + 1)
            if end == -1:
                raise ValueError('unmatched bracket')
            idx_text = segment[i + 1:end]
            if not idx_text.isdigit() or (len(idx_text) > 1 and idx_text[0] == '0'):
                raise ValueError('invalid index')
            tokens.append(('idx', int(idx_text)))
            i = end + 1
        if i != n:
            raise ValueError('unexpected path characters')
    return tokens


def _is_prefix(a, b):
    return len(a) < len(b) and b[:len(a)] == a


def _parent(root, tokens):
    cur = root
    for kind, val in tokens[:-1]:
        if kind == 'key':
            if not isinstance(cur, dict) or val not in cur:
                raise ValueError('missing parent path')
            cur = cur[val]
        else:
            if not isinstance(cur, list) or val >= len(cur):
                raise ValueError('missing parent index')
            cur = cur[val]
    return cur


def _get(root, tokens):
    parent = _parent(root, tokens)
    kind, val = tokens[-1]
    if kind == 'key':
        if not isinstance(parent, dict) or val not in parent:
            raise ValueError('missing key')
        return parent[val]
    if not isinstance(parent, list) or val >= len(parent):
        raise ValueError('missing index')
    return parent[val]


def _add(root, tokens, value):
    parent = _parent(root, tokens)
    kind, val = tokens[-1]
    if kind == 'key':
        if not isinstance(parent, dict):
            raise ValueError('cannot add key to list')
        parent[val] = copy.deepcopy(value)
    else:
        if not isinstance(parent, list):
            raise ValueError('cannot add index to dict')
        if val < 0 or val > len(parent):
            raise ValueError('index out of range')
        parent.insert(val, copy.deepcopy(value))


def _remove(root, tokens):
    parent = _parent(root, tokens)
    kind, val = tokens[-1]
    if kind == 'key':
        if not isinstance(parent, dict) or val not in parent:
            raise ValueError('missing key')
        return parent.pop(val)
    if not isinstance(parent, list) or val >= len(parent):
        raise ValueError('missing index')
    return parent.pop(val)


def _replace(root, tokens, value):
    parent = _parent(root, tokens)
    kind, val = tokens[-1]
    if kind == 'key':
        if not isinstance(parent, dict) or val not in parent:
            raise ValueError('missing key')
        parent[val] = copy.deepcopy(value)
    else:
        if not isinstance(parent, list) or val >= len(parent):
            raise ValueError('missing index')
        parent[val] = copy.deepcopy(value)


def _json_equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return (set(a) == set(b) and all(_json_equal(a[k], b[k]) for k in a))
    return a == b


def apply_patch(config, ops):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(ops, (list, tuple)):
        raise ValueError('ops must be list or tuple')
    out = copy.deepcopy(config)
    for op in ops:
        if not isinstance(op, dict):
            raise ValueError('operation must be dict')
        name = op.get('op')
        if name in ('add', 'replace', 'test'):
            if set(op) != {'op', 'path', 'value'}:
                raise ValueError('bad operation keys')
        elif name in ('remove',):
            if set(op) != {'op', 'path'}:
                raise ValueError('bad operation keys')
        elif name in ('move', 'copy'):
            if set(op) != {'op', 'path', 'from'}:
                raise ValueError('bad operation keys')
        else:
            raise ValueError('unknown op')
        path = _parse_path(op['path'])
        if name == 'add':
            _add(out, path, op['value'])
        elif name == 'remove':
            _remove(out, path)
        elif name == 'replace':
            _replace(out, path, op['value'])
        elif name == 'test':
            actual = _get(out, path)
            if not _json_equal(actual, op['value']):
                raise ValueError('test failed')
        elif name == 'move':
            src = _parse_path(op['from'])
            value = _get(out, src)
            if src == path:
                continue
            if _is_prefix(src, path):
                raise ValueError('cannot move into descendant')
            _remove(out, src)
            _add(out, path, value)
        elif name == 'copy':
            src = _parse_path(op['from'])
            value = _get(out, src)
            _add(out, path, value)
    return out
''',
    visible_test=r'''
import unittest
from university_patch import apply_patch

class TestUniversityPatch(unittest.TestCase):
    def test_add_replace_remove_and_list(self):
        cfg = {'a': [1], 'b': {'c': 1}}
        ops = [
            {'op': 'add', 'path': 'a[1]', 'value': 2},
            {'op': 'replace', 'path': 'b.c', 'value': 3},
            {'op': 'remove', 'path': 'a[0]'},
            {'op': 'add', 'path': 'b.d', 'value': {'x': 1}},
        ]
        self.assertEqual(apply_patch(cfg, ops), {'a': [2], 'b': {'c': 3, 'd': {'x': 1}}})
        self.assertEqual(cfg, {'a': [1], 'b': {'c': 1}})

    def test_test_move_copy(self):
        cfg = {'a': {'x': 1}, 'l': [1, 2]}
        ops = [
            {'op': 'test', 'path': 'a', 'value': {'x': 1}},
            {'op': 'copy', 'from': 'a', 'path': 'b'},
            {'op': 'move', 'from': 'l[0]', 'path': 'l[1]'},
        ]
        self.assertEqual(apply_patch(cfg, ops), {'a': {'x': 1}, 'b': {'x': 1}, 'l': [2, 1]})

    def test_errors(self):
        with self.assertRaises(ValueError):
            apply_patch({'a': 1}, [{'op': 'test', 'path': 'a', 'value': 2}])
        with self.assertRaises(ValueError):
            apply_patch({'a': 1}, [{'op': 'remove', 'path': 'missing'}])
''',
    hidden_test=r'''
import unittest
from university_patch import apply_patch

class TestUniversityPatchHidden(unittest.TestCase):
    def test_path_brackets_and_insert_shift(self):
        cfg = {'m': [[1, 2]], 'a': {'b': [{'c': 1}]}}
        ops = [
            {'op': 'replace', 'path': 'm[0][1]', 'value': 9},
            {'op': 'add', 'path': 'a.b[0].d', 'value': 2},
            {'op': 'add', 'path': 'a.b[0]', 'value': {'c': 0}},
        ]
        self.assertEqual(apply_patch(cfg, ops), {
            'm': [[1, 9]],
            'a': {'b': [{'c': 0}, {'c': 1, 'd': 2}]},
        })

    def test_test_strict_types_and_containers(self):
        cfg = {'a': True, 'b': 1, 'l': [1, {'x': 2}], 'd': {'k': 1}}
        good = [{'op': 'test', 'path': 'l', 'value': [1, {'x': 2}]},
                {'op': 'test', 'path': 'd', 'value': {'k': 1}}]
        self.assertEqual(apply_patch(cfg, good), cfg)
        bad_values = [
            ({'path': 'a', 'value': 1}),
            ({'path': 'b', 'value': 1.0}),
            ({'path': 'l', 'value': [1, {'x': 2.0}]}),
            ({'path': 'd', 'value': {'k': 1, 'extra': 0}}),
        ]
        for item in bad_values:
            op = {'op': 'test', **item}
            with self.assertRaises(ValueError):
                apply_patch(cfg, [op])

    def test_move_copy_and_errors(self):
        cfg = {'a': {'b': 1}, 'l': [1, 2, 3]}
        out = apply_patch(cfg, [
            {'op': 'move', 'from': 'a.b', 'path': 'l[0]'},
            {'op': 'copy', 'from': 'l', 'path': 'x'},
        ])
        self.assertEqual(out, {'a': {}, 'l': [1, 1, 2, 3], 'x': [1, 1, 2, 3]})
        bad_ops = [
            [{'op': 'move', 'from': 'a', 'path': 'a.b.c'}],
            [{'op': 'move', 'from': 'missing', 'path': 'z'}],
            [{'op': 'copy', 'from': 'missing', 'path': 'z'}],
            [{'op': 'add', 'path': 'missing.x', 'value': 1}],
            [{'op': 'add', 'path': 'l[5]', 'value': 1}],
            [{'op': 'remove', 'path': 'l[5]'}],
            [{'op': 'replace', 'path': 'q', 'value': 1}],
            [{'op': 'bogus', 'path': 'a'}],
            [{'op': 'add', 'path': 'z', 'value': 1, 'extra': 1}],
            [{'op': 'add', 'path': '', 'value': 1}],
            [{'op': 'add', 'path': 'a..b', 'value': 1}],
            [{'op': 'add', 'path': 'a[01]', 'value': 1}],
            [{'op': 'add', 'path': '[0]', 'value': 1}],
        ]
        for ops in bad_ops:
            with self.assertRaises(ValueError):
                apply_patch(cfg, ops)

    def test_same_move_noop_and_no_mutation_on_error(self):
        cfg = {'a': {'b': [1]}}
        self.assertEqual(apply_patch(cfg, [{'op': 'move', 'from': 'a.b', 'path': 'a.b'}]), cfg)
        with self.assertRaises(ValueError):
            apply_patch(cfg, [{'op': 'replace', 'path': 'a.b[0]', 'value': 2},
                              {'op': 'remove', 'path': 'nope'}])
        self.assertEqual(cfg, {'a': {'b': [1]}})
        with self.assertRaises(ValueError):
            apply_patch([], [])
        with self.assertRaises(ValueError):
            apply_patch({}, {})
''',
))

# ---------------------------------------------------------------------------
# E: json-to-env | credit | JSON -> systemd EnvironmentFile text
# ---------------------------------------------------------------------------
BANK_E.append(add(
    bank='E', task_id='json-to-env',
    title='Credit service: render JSON config as a systemd EnvironmentFile',
    prompt=r'''
Credit service deployment renders JSON config into a systemd `EnvironmentFile` with indexed list variables.
Implement `render_envfile(config, prefix="CREDIT_")` in `credit_envfile.py`.

- `config` must be a dict. `prefix` must be a string that is either empty or matches `^[A-Z][A-Z0-9_]*_$`; otherwise `ValueError`.
- Nested non-empty dicts flatten using `__` between path components; empty dicts contribute no variables. Key components must be non-empty strings. Normalize each component: replace every run of characters outside `[A-Za-z0-9]` with `_`, strip leading/trailing `_`, uppercase; empty result raises `ValueError`. Normalized collisions that produce the same variable name raise `ValueError`.
- Values:
  - `None` leaf -> omit the variable.
  - `str` -> itself. `int` -> decimal. `bool` -> `true`/`false` (check before int). `float` -> `repr(value)`; non-finite raises `ValueError`. Any other non-list type raises `ValueError`.
  - `list` -> expand to indexed variables: element `i` (0-based) becomes a separate variable whose base key is the normal flattened key plus `_<i>` (e.g. `db.tags` -> `PREFIX_DB__TAGS_0`, `PREFIX_DB__TAGS_1`). Elements must be non-null scalars (`str`, `int`, `float`, `bool`); nested lists/dicts or `None` elements raise `ValueError`. An empty list contributes no variables. Indexed expansion happens after joining path components, so collisions with another literal key (e.g. `tags_0`) raise `ValueError`.
- Every emitted line is `KEY="<escaped>"` with double quotes always present. Escape the value string: `\` -> `\\`, `"` -> `\"`, newline -> `\n`, carriage return -> `\r`, tab -> `\t`. Empty string renders `KEY=""`. No `export` prefix.
- Emit lines sorted lexicographically by final variable name; join with `\n` and end with a trailing `\n` when non-empty. Return `""` when no variables. Do not mutate `config`.

Example: `render_envfile({"db": {"host": "h", "tags": ["a", "b"]}, "msg": "x\ny"})` -> lines sorted: `CREDIT_DB__HOST="h"`, `CREDIT_DB__TAGS_0="a"`, `CREDIT_DB__TAGS_1="b"`, `CREDIT_MSG="x\\ny"` (rendered with `\n` escaped).
''',
    module='credit_envfile',
    buggy=r'''
import copy

def render_envfile(config, prefix='CREDIT_'):
    out = {}
    def walk(node, comps):
        for key, value in node.items():
            c = comps + [str(key).upper()]
            if isinstance(value, dict):
                walk(value, c)
            elif value is not None:
                out[prefix + '__'.join(c)] = str(value)
    walk(config, [])
    return ''.join(f'{k}="{v}"\n' for k, v in sorted(out.items()))
''',
    fixed=r'''
import copy
import math
import re

_PREFIX_RE = re.compile(r'^(?:[A-Z][A-Z0-9_]*_)?$')


def _norm(seg):
    if not isinstance(seg, str) or not seg:
        raise ValueError('key must be non-empty str')
    out = re.sub(r'[^A-Za-z0-9]+', '_', seg).strip('_').upper()
    if not out:
        raise ValueError('empty normalized key')
    return out


def _scalar(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError('non-finite float')
        return repr(v)
    if isinstance(v, str):
        return v
    raise ValueError('unsupported scalar type')


def _escape(s):
    return (s.replace('\\', '\\\\').replace('"', '\\"')
             .replace('\n', '\\n').replace('\r', '\\r')
             .replace('\t', '\\t'))


def render_envfile(config, prefix='CREDIT_'):
    if not isinstance(config, dict):
        raise ValueError('config must be dict')
    if not isinstance(prefix, str) or not _PREFIX_RE.match(prefix):
        raise ValueError('invalid prefix')
    values = {}

    def emit(key, val):
        if key in values:
            raise ValueError('variable collision: ' + key)
        values[key] = val

    def walk(node, comps):
        for key, value in node.items():
            ncomps = comps + [_norm(key)]
            base = prefix + '__'.join(ncomps)
            if isinstance(value, dict):
                if value:
                    walk(value, ncomps)
            elif isinstance(value, list):
                for idx, item in enumerate(value):
                    if item is None or isinstance(item, (dict, list)):
                        raise ValueError('invalid list element')
                    emit(base + '_' + str(idx), _scalar(item))
            elif value is None:
                continue
            else:
                emit(base, _scalar(value))

    walk(config, [])
    lines = []
    for key in sorted(values):
        lines.append(key + '="' + _escape(values[key]) + '"')
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'
''',
    visible_test=r'''
import unittest
from credit_envfile import render_envfile

class TestCreditEnvfile(unittest.TestCase):
    def test_flatten_lists_and_types(self):
        cfg = {'db': {'host': 'h', 'port': 5432, 'tags': ['a', 'b']},
               'debug': True, 'gone': None}
        self.assertEqual(
            render_envfile(cfg),
            'CREDIT_DB__HOST="h"\nCREDIT_DB__PORT="5432"\nCREDIT_DB__TAGS_0="a"\nCREDIT_DB__TAGS_1="b"\nCREDIT_DEBUG="true"\n',
        )

    def test_escaping_and_empty_string(self):
        cfg = {'msg': 'line1\n"q"\\end\t', 'empty': ''}
        self.assertEqual(
            render_envfile(cfg, prefix='APP_'),
            'APP_EMPTY=""\nAPP_MSG="line1\\n\\"q\\"\\\\end\\t"\n',
        )

    def test_validation(self):
        with self.assertRaises(ValueError):
            render_envfile({}, prefix='bad_')
        with self.assertRaises(ValueError):
            render_envfile({'a': [None]}, prefix='')
''',
    hidden_test=r'''
import unittest
from credit_envfile import render_envfile

class TestCreditEnvfileHidden(unittest.TestCase):
    def test_list_index_collision_and_empty_list(self):
        with self.assertRaises(ValueError):
            render_envfile({'tags': ['a'], 'tags_0': 'b'}, prefix='')
        self.assertEqual(render_envfile({'a': [], 'b': {}, 'c': None}, prefix=''), '')
        self.assertEqual(render_envfile({'l': [1, -2, False, 1.5, 'x']}, prefix=''),
                         'L_0="1"\nL_1="-2"\nL_2="false"\nL_3="1.5"\nL_4="x"\n')

    def test_nested_lists_rejected_and_float(self):
        for value in ([1, [2]], [1, {'x': 2}], [1, None], (1, 2), float('inf'), float('nan'), {1, 2}):
            with self.assertRaises(ValueError):
                render_envfile({'x': value}, prefix='')

    def test_key_normalization_and_errors(self):
        cfg = {'max-retries': 3, 'db': {'read-replica': 'r'}}
        self.assertEqual(
            render_envfile(cfg, prefix='P_'),
            'P_DB__READ_REPLICA="r"\nP_MAX_RETRIES="3"\n',
        )
        with self.assertRaises(ValueError):
            render_envfile({'a-b': 1, 'a_b': 2}, prefix='')
        with self.assertRaises(ValueError):
            render_envfile({'---': 1}, prefix='')
        for prefix in ('bad_', '1X_', 'A-b_'):
            with self.assertRaises(ValueError):
                render_envfile({}, prefix=prefix)
        with self.assertRaises(ValueError):
            render_envfile([], prefix='')

    def test_no_mutation_and_crlf(self):
        cfg = {'a': {'b': ['x']}}
        snapshot = {'a': {'b': ['x']}}
        out = render_envfile(cfg, prefix='')
        self.assertEqual(out, 'A__B_0="x"\n')
        self.assertEqual(cfg, snapshot)
        self.assertEqual(render_envfile({'x': 'a\rb'}, prefix=''), 'X="a\\rb"\n')
''',
))


def main():
    entries = BANK_B + BANK_C + BANK_D + BANK_E
    print('generated', len(entries), 'tasks')


if __name__ == '__main__':
    main()



