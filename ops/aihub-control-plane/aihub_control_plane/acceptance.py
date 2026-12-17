"""AIHub control-plane P1 acceptance evaluator (stdlib-only).

Evaluates structured acceptance criteria against a contract ``HarnessResult``:

* selectors are small JSONPath-like expressions into ``HarnessResult.output``
  (``text``, ``$.result.items[0].score``, ``$['key']``) and/or required
  artifact ids from ``HarnessResult.artifacts``;
* operators cover equality (``eq``/``ne``), numeric thresholds
  (``gt``/``gte``/``lt``/``lte``), presence (``exists``/``not_exists``),
  membership (``in``/``not_in``) and containment
  (``contains``/``not_contains``) over typed JSON values;
* every required criterion must pass, and required artifacts must be present
  (artifact-dependent criteria fail closed, matching P0 adapters that emit
  ``artifacts == ()``);
* ``status == succeeded`` with a failed required criterion yields
  ``acceptance_failed`` (a task failure, not a harness failure); ``failed``
  and ``cancelled`` results map to ``harness_failed`` / ``cancelled``;
* evaluation is deterministic and replayable: evidence is content-addressed
  by SHA-256 over canonical JSON, and ``AcceptanceEvaluator`` stores exactly
  one verdict per ``(task_id, run_id, evaluator_version)``.

This module imports only the standard library, ``harness_contract`` and
``aihub_control_plane.schemas``; it never imports provider SDKs or adapters.
"""
from __future__ import annotations

import json
import math
import re
import sys
import threading
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from harness_contract import HarnessResult
except ModuleNotFoundError:  # pragma: no cover - exercised when run outside repo layout
    _CONTRACT_DIR = Path(__file__).resolve().parents[2] / "aihub-harness-contract"
    if str(_CONTRACT_DIR) not in sys.path:
        sys.path.insert(0, str(_CONTRACT_DIR))
    from harness_contract import HarnessResult  # noqa: E402

from .schemas import SchemaError, canonical_json, compute_fingerprint

ACCEPTANCE_EVIDENCE_VERSION = "aihub.acceptance.v1"
ACCEPTANCE_EVALUATOR_NAME = "aihub.acceptance.evaluator"
ACCEPTANCE_EVALUATOR_VERSION = "aihub.acceptance.evaluator.v1"
CRITERION_EVALUATOR_NAME = "structured_predicate"
CRITERION_EVALUATOR_VERSION = "structured_predicate.v1"

VERDICT_ACCEPTED = "accepted"
VERDICT_ACCEPTANCE_FAILED = "acceptance_failed"
VERDICT_HARNESS_FAILED = "harness_failed"
VERDICT_CANCELLED = "cancelled"
ACCEPTANCE_VERDICTS = (
    VERDICT_ACCEPTED,
    VERDICT_ACCEPTANCE_FAILED,
    VERDICT_HARNESS_FAILED,
    VERDICT_CANCELLED,
)

HARNESS_STATUSES = ("succeeded", "failed", "cancelled")

ACCEPTANCE_OPERATORS = (
    "eq",
    "ne",
    "gt",
    "gte",
    "lt",
    "lte",
    "exists",
    "not_exists",
    "in",
    "not_in",
    "contains",
    "not_contains",
)

_OPERATOR_ALIASES: dict[str, str] = {
    "eq": "eq",
    "equals": "eq",
    "==": "eq",
    "ne": "ne",
    "not_equals": "ne",
    "neq": "ne",
    "!=": "ne",
    "gt": "gt",
    ">": "gt",
    "gte": "gte",
    ">=": "gte",
    "ge": "gte",
    "lt": "lt",
    "<": "lt",
    "lte": "lte",
    "<=": "lte",
    "le": "lte",
    "exists": "exists",
    "present": "exists",
    "not_exists": "not_exists",
    "absent": "not_exists",
    "not_present": "not_exists",
    "in": "in",
    "not_in": "not_in",
    "nin": "not_in",
    "contains": "contains",
    "includes": "contains",
    "not_contains": "not_contains",
    "excludes": "not_contains",
}

_FINGERPRINT_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
_UNSET = object()

_CRITERION_KEYS = frozenset(
    {
        "criterion_id",
        "id",
        "selector",
        "path",
        "json_path",
        "operator",
        "op",
        "predicate",
        "expected",
        "value",
        "threshold",
        "operand",
        "required",
        "artifact_ids",
        "artifacts",
        "required_artifacts",
        "artifact_id",
        "evaluator",
        "evaluator_name",
        "evaluator_version",
    }
)
_PREDICATE_KEYS = frozenset(
    {
        "operator",
        "op",
        "expected",
        "value",
        "threshold",
        "operand",
        "selector",
        "path",
        "json_path",
    }
)


class AcceptanceError(ValueError):
    """Base class for acceptance-evaluation errors."""


class AcceptanceCriteriaError(AcceptanceError):
    """Raised when criteria are malformed, free-text-only or unsupported."""


class AcceptanceEvaluationError(AcceptanceError):
    """Raised when the HarnessResult cannot be evaluated (for example non-JSON)."""


class AcceptanceConflictError(AcceptanceError):
    """Raised when one replay key is reused with different criteria/result."""


def normalize_operator(operator: object) -> str:
    """Return the canonical operator name, rejecting unknown operators."""
    if not isinstance(operator, str) or not operator.strip():
        raise AcceptanceCriteriaError("operator must be a non-empty string")
    canonical = _OPERATOR_ALIASES.get(operator.strip().lower())
    if canonical is None:
        raise AcceptanceCriteriaError(
            f"unsupported operator {operator!r}; expected one of {ACCEPTANCE_OPERATORS}"
        )
    return canonical


def _clone_json_value(
    name: str,
    value: Any,
    *,
    error_cls: type[Exception] = AcceptanceCriteriaError,
) -> Any:
    try:
        return json.loads(canonical_json(value))
    except (SchemaError, TypeError, ValueError, RecursionError) as exc:
        raise error_cls(f"{name} must be JSON-serializable: {exc}") from exc


def _is_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(value, int):
        return True
    return math.isfinite(value)


def _require_text(name: str, value: object, *, error_cls: type[Exception]) -> str:
    if not isinstance(value, str) or not value.strip():
        raise error_cls(f"{name} must be a non-empty string")
    return value


def _require_fingerprint(name: str, value: object, *, error_cls: type[Exception]) -> str:
    if not isinstance(value, str) or _FINGERPRINT_PATTERN.fullmatch(value) is None:
        raise error_cls(f"{name} must be a sha256:<64 lowercase hex> digest")
    return value


def _text_tuple(
    name: str,
    value: object,
    *,
    error_cls: type[Exception],
    allow_empty: bool = True,
    unique: bool = True,
) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise error_cls(f"{name} must be a list or tuple of strings")
    items = tuple(value)
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise error_cls(f"{name} entries must be non-empty strings")
    if unique and len(set(items)) != len(items):
        raise error_cls(f"{name} must not contain duplicates")
    if not allow_empty and not items:
        raise error_cls(f"{name} must not be empty")
    return items


def _coerce_artifact_ids(
    value: Any,
    *,
    label: str,
    error_cls: type[Exception] = AcceptanceCriteriaError,
) -> tuple[str, ...]:
    if value is _UNSET:
        return ()
    if isinstance(value, str):
        value = [value]
    return _text_tuple(label, value, error_cls=error_cls)


def _coerce_required_artifacts(value: Any) -> tuple[str, ...]:
    if value is None or value is _UNSET:
        return ()
    return _coerce_artifact_ids(
        value, label="required_artifacts", error_cls=AcceptanceCriteriaError
    )


def _merge_artifacts(
    first: tuple[str, ...], second: tuple[str, ...]
) -> tuple[str, ...]:
    seen: set[str] = set()
    merged: list[str] = []
    for item in (*first, *second):
        if item not in seen:
            seen.add(item)
            merged.append(item)
    return tuple(merged)


def parse_json_path(path: str) -> tuple[str | int, ...]:
    """Parse a small JSONPath-like selector into keys and list indexes.

    Supported forms: ``text``, ``a.b[0].c``, ``$.a.b``, ``$['weird-key']``,
    ``$["key"]``. Wildcards, filters and negative indexes are rejected; the
    selector is a concrete path into ``HarnessResult.output``.
    """
    if not isinstance(path, str) or not path.strip():
        raise AcceptanceCriteriaError("selector must be a non-empty JSON path string")
    text = path.strip()
    if text == "$":
        return ()
    rest = text
    if rest.startswith("$"):
        rest = rest[1:]
        if not rest or rest[0] not in ".[":
            raise AcceptanceCriteriaError(
                f"invalid JSON path {path!r}: expected '.' or '[' after '$'"
            )
    tokens: list[str | int] = []
    i = 0
    n = len(rest)
    while i < n:
        ch = rest[i]
        if ch == ".":
            i += 1
            if i >= n or rest[i] in ".[]":
                raise AcceptanceCriteriaError(f"invalid JSON path {path!r}: empty segment")
            start = i
            while i < n and rest[i] not in ".[]":
                i += 1
            tokens.append(rest[start:i])
        elif ch == "[":
            j = i + 1
            while j < n and rest[j] != "]":
                if rest[j] in "'\"":
                    quote = rest[j]
                    j += 1
                    closed = False
                    while j < n:
                        if rest[j] == "\\":
                            j += 2
                        elif rest[j] == quote:
                            j += 1
                            closed = True
                            break
                        else:
                            j += 1
                    if not closed:
                        raise AcceptanceCriteriaError(
                            f"invalid JSON path {path!r}: unterminated quoted key"
                        )
                else:
                    j += 1
            if j >= n or rest[j] != "]":
                raise AcceptanceCriteriaError(
                    f"invalid JSON path {path!r}: missing closing ']'"
                )
            inner = rest[i + 1 : j].strip()
            if not inner:
                raise AcceptanceCriteriaError(f"invalid JSON path {path!r}: empty brackets")
            if inner[0] in "'\"":
                try:
                    key = json.loads(inner) if inner[0] == '"' else _parse_single_quoted(inner)
                except (ValueError, SyntaxError) as exc:
                    raise AcceptanceCriteriaError(
                        f"invalid JSON path {path!r}: bad quoted key {inner!r}"
                    ) from exc
                if not isinstance(key, str):
                    raise AcceptanceCriteriaError(
                        f"invalid JSON path {path!r}: bracket key must be a string"
                    )
                tokens.append(key)
            elif inner.isdigit():
                tokens.append(int(inner))
            else:
                raise AcceptanceCriteriaError(
                    f"invalid JSON path {path!r}: bracket content must be an index or quoted key"
                )
            i = j + 1
        else:
            if tokens:
                raise AcceptanceCriteriaError(
                    f"invalid JSON path {path!r}: expected '.' or '[' between segments"
                )
            start = i
            while i < n and rest[i] not in ".[]":
                i += 1
            key = rest[start:i]
            if not key:
                raise AcceptanceCriteriaError(f"invalid JSON path {path!r}: empty segment")
            tokens.append(key)
    return tuple(tokens)


def _parse_single_quoted(literal: str) -> str:
    """Parse a single-quoted JSON-path key without eval."""
    if len(literal) < 2 or literal[0] != "'" or literal[-1] != "'":
        raise ValueError("not a single-quoted literal")
    chars: list[str] = []
    i = 1
    end = len(literal) - 1
    while i < end:
        ch = literal[i]
        if ch == "\\":
            i += 1
            if i >= end:
                raise ValueError("dangling escape")
            chars.append(literal[i])
        elif ch == "'":
            raise ValueError("unescaped quote")
        else:
            chars.append(ch)
        i += 1
    return "".join(chars)


def resolve_json_path(output: Mapping[str, Any], selector: str) -> tuple[bool, Any]:
    """Resolve ``selector`` against ``output``.

    Returns ``(present, value)``; a missing intermediate key or an out-of-range
    index returns ``(False, None)``. A present ``None`` value returns
    ``(True, None)``.
    """
    if not isinstance(output, Mapping):
        raise AcceptanceEvaluationError("output must be a mapping/JSON object")
    tokens = parse_json_path(selector)
    current: Any = output
    for token in tokens:
        if isinstance(token, str):
            if isinstance(current, Mapping) and token in current:
                current = current[token]
            else:
                return False, None
        else:
            if isinstance(current, list) and 0 <= token < len(current):
                current = current[token]
            else:
                return False, None
    return True, current


def _json_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        if set(left.keys()) != set(right.keys()):
            return False
        return all(_json_equal(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right)
        )
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    if left is None or right is None:
        return left is None and right is None
    return False


def _take_alias(
    data: Mapping[str, Any],
    label: str,
    aliases: tuple[str, ...],
    default: Any = _UNSET,
) -> Any:
    present = [name for name in aliases if name in data]
    if len(present) > 1:
        raise AcceptanceCriteriaError(
            f"criterion field {label!r} specified multiple times via {present}"
        )
    if not present:
        return default
    return data[present[0]]


def _flatten_predicate(raw: dict[str, Any]) -> None:
    predicate = raw.pop("predicate", _UNSET)
    if predicate is _UNSET:
        return
    if isinstance(predicate, str):
        if any(key in raw for key in ("operator", "op")):
            raise AcceptanceCriteriaError(
                "criterion specifies both predicate and operator"
            )
        raw["operator"] = predicate
        return
    if not isinstance(predicate, Mapping):
        raise AcceptanceCriteriaError(
            "predicate must be an operator string or mapping"
        )
    if not predicate:
        raise AcceptanceCriteriaError("predicate mapping must not be empty")
    nested = dict(predicate)
    unknown = sorted(set(nested) - _PREDICATE_KEYS)
    if unknown:
        rendered = ", ".join(repr(key) for key in unknown)
        raise AcceptanceCriteriaError(f"predicate: unknown field(s): {rendered}")
    groups = (
        ("operator", ("operator", "op")),
        ("expected", ("expected", "value", "threshold", "operand")),
        ("selector", ("selector", "path", "json_path")),
    )
    for canonical, aliases in groups:
        value = _take_alias(nested, canonical, aliases)
        if value is _UNSET:
            continue
        if any(key in raw for key in aliases):
            raise AcceptanceCriteriaError(
                f"criterion specifies both predicate.{aliases[0]} and a top-level value"
            )
        raw[canonical] = value


@dataclass(frozen=True)
class AcceptanceCriterion:
    """One structured acceptance predicate.

    A criterion must select a JSON path in ``HarnessResult.output``, at least
    one artifact id in ``HarnessResult.artifacts``, or both. Artifact ids are
    checked for presence only; contents are never read from a live workspace.
    """

    criterion_id: str
    selector: str | None = None
    operator: str = "exists"
    expected: Any = _UNSET
    required: bool = True
    artifact_ids: tuple[str, ...] = ()
    evaluator_name: str = CRITERION_EVALUATOR_NAME
    evaluator_version: str = CRITERION_EVALUATOR_VERSION

    def __post_init__(self) -> None:
        if not isinstance(self.criterion_id, str) or not self.criterion_id.strip():
            raise AcceptanceCriteriaError("criterion_id must be a non-empty string")
        if not isinstance(self.required, bool):
            raise AcceptanceCriteriaError("required must be a bool")
        _require_text("evaluator_name", self.evaluator_name, error_cls=AcceptanceCriteriaError)
        _require_text(
            "evaluator_version", self.evaluator_version, error_cls=AcceptanceCriteriaError
        )
        operator = normalize_operator(self.operator)
        object.__setattr__(self, "operator", operator)

        selector = self.selector
        if selector is not None:
            if not isinstance(selector, str) or not selector.strip():
                raise AcceptanceCriteriaError(
                    "selector must be a non-empty JSON path string or None"
                )
            selector = selector.strip()
            parse_json_path(selector)
            object.__setattr__(self, "selector", selector)

        artifact_ids = _coerce_artifact_ids(
            self.artifact_ids, label="artifact_ids", error_cls=AcceptanceCriteriaError
        )
        object.__setattr__(self, "artifact_ids", artifact_ids)

        if self.expected is not _UNSET:
            if selector is None:
                raise AcceptanceCriteriaError(
                    "artifact-only criterion must not carry a predicate value"
                )
            if operator in ("exists", "not_exists"):
                raise AcceptanceCriteriaError(
                    f"operator {operator!r} does not take an expected value"
                )
            expected = _clone_json_value("expected", self.expected)
            if operator in ("gt", "gte", "lt", "lte") and not _is_number(expected):
                raise AcceptanceCriteriaError(
                    "threshold operators require a finite numeric expected value"
                )
            if operator in ("in", "not_in") and not isinstance(expected, list):
                raise AcceptanceCriteriaError(
                    "'in'/'not_in' operators require a list expected value"
                )
            object.__setattr__(self, "expected", expected)
        else:
            if operator not in ("exists", "not_exists"):
                raise AcceptanceCriteriaError(
                    f"operator {operator!r} requires an expected value"
                )

        if selector is None and not artifact_ids:
            raise AcceptanceCriteriaError(
                "criterion must select a JSON path and/or at least one artifact id"
            )
        if selector is None and operator != "exists":
            raise AcceptanceCriteriaError(
                "artifact-only criterion only supports operator 'exists'"
            )

    @property
    def path(self) -> str | None:
        """Alias for ``selector`` (JSON path into HarnessResult.output)."""
        return self.selector

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "criterion_id": self.criterion_id,
            "selector": self.selector,
            "operator": self.operator,
            "required": self.required,
            "artifact_ids": list(self.artifact_ids),
            "evaluator_name": self.evaluator_name,
            "evaluator_version": self.evaluator_version,
        }
        if self.expected is not _UNSET:
            data["expected"] = _clone_json_value("expected", self.expected)
        return data

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "AcceptanceCriterion":
        """Build a criterion from a JSON-style mapping (strict keys/aliases).

        Canonical keys: ``criterion_id``, ``selector``, ``operator``,
        ``expected`` (alias ``threshold``/``value``), ``required``,
        ``artifact_ids`` and optional ``evaluator_name``/``evaluator_version``.
        Free-text criteria (plain strings) are rejected by ``parse_criteria``.
        """
        if not isinstance(data, Mapping):
            raise AcceptanceCriteriaError("criterion must be a mapping")
        raw = dict(data)
        unknown = sorted(set(raw) - _CRITERION_KEYS)
        if unknown:
            rendered = ", ".join(repr(key) for key in unknown)
            raise AcceptanceCriteriaError(f"criterion: unknown field(s): {rendered}")
        _flatten_predicate(raw)
        unknown = sorted(set(raw) - _CRITERION_KEYS)
        if unknown:  # pragma: no cover - flatten only inserts allowed keys
            rendered = ", ".join(repr(key) for key in unknown)
            raise AcceptanceCriteriaError(f"criterion: unknown field(s): {rendered}")

        criterion_id = _take_alias(raw, "criterion_id", ("criterion_id", "id"))
        if criterion_id is _UNSET:
            raise AcceptanceCriteriaError("criterion_id is required")
        selector = _take_alias(
            raw, "selector", ("selector", "path", "json_path"), default=None
        )
        operator = _take_alias(raw, "operator", ("operator", "op"))
        expected = _take_alias(
            raw,
            "expected",
            ("expected", "value", "threshold", "operand"),
        )
        required = raw.get("required", True)
        artifact_value = _take_alias(
            raw,
            "artifact_ids",
            ("artifact_ids", "artifacts", "required_artifacts", "artifact_id"),
            default=_UNSET,
        )
        artifact_ids = _coerce_artifact_ids(
            artifact_value, label="artifact_ids", error_cls=AcceptanceCriteriaError
        )

        evaluator = raw.get("evaluator", _UNSET)
        evaluator_name = _take_alias(raw, "evaluator_name", ("evaluator_name",))
        evaluator_version = _take_alias(
            raw, "evaluator_version", ("evaluator_version",)
        )
        if evaluator is not _UNSET:
            if evaluator_name is not _UNSET or evaluator_version is not _UNSET:
                raise AcceptanceCriteriaError(
                    "specify either evaluator or evaluator_name/evaluator_version, not both"
                )
            if isinstance(evaluator, str):
                evaluator_name = evaluator
            elif isinstance(evaluator, Mapping):
                nested = dict(evaluator)
                unknown = sorted(set(nested) - {"name", "version"})
                if unknown:
                    rendered = ", ".join(repr(key) for key in unknown)
                    raise AcceptanceCriteriaError(
                        f"evaluator: unknown field(s): {rendered}"
                    )
                evaluator_name = nested.get("name", _UNSET)
                evaluator_version = nested.get("version", _UNSET)
            else:
                raise AcceptanceCriteriaError(
                    "evaluator must be a string or mapping with name/version"
                )
        if evaluator_name is _UNSET:
            evaluator_name = CRITERION_EVALUATOR_NAME
        if evaluator_version is _UNSET:
            evaluator_version = CRITERION_EVALUATOR_VERSION

        if operator is _UNSET:
            if expected is not _UNSET:
                raise AcceptanceCriteriaError(
                    "criterion operator is required when expected/threshold is provided"
                )
            operator = "exists"
        return cls(
            criterion_id=criterion_id,
            selector=selector,
            operator=operator,
            expected=expected,
            required=required,
            artifact_ids=artifact_ids,
            evaluator_name=evaluator_name,
            evaluator_version=evaluator_version,
        )

    from_dict = from_mapping


def parse_criteria(
    criteria: Iterable[AcceptanceCriterion | Mapping[str, Any]],
) -> tuple[AcceptanceCriterion, ...]:
    """Validate, normalize and sort structured criteria by ``criterion_id``."""
    if criteria is None or isinstance(criteria, (str, bytes, Mapping)):
        raise AcceptanceCriteriaError(
            "criteria must be an iterable of structured predicates"
        )
    try:
        items = list(criteria)
    except TypeError as exc:
        raise AcceptanceCriteriaError(
            "criteria must be an iterable of structured predicates"
        ) from exc
    if not items:
        raise AcceptanceCriteriaError("at least one acceptance criterion is required")
    parsed: list[AcceptanceCriterion] = []
    for index, item in enumerate(items):
        if isinstance(item, AcceptanceCriterion):
            parsed.append(item)
        elif isinstance(item, Mapping):
            parsed.append(AcceptanceCriterion.from_mapping(item))
        else:
            raise AcceptanceCriteriaError(
                f"criterion[{index}] must be a structured predicate mapping; "
                f"free-text criteria are not supported (got {type(item).__name__})"
            )
    ids = [criterion.criterion_id for criterion in parsed]
    if len(set(ids)) != len(ids):
        raise AcceptanceCriteriaError("criteria must not contain duplicate criterion_id values")
    if not any(criterion.required for criterion in parsed):
        raise AcceptanceCriteriaError("at least one acceptance criterion must be required")
    parsed.sort(key=lambda criterion: criterion.criterion_id)
    return tuple(parsed)


def _criteria_digest(parsed: tuple[AcceptanceCriterion, ...]) -> str:
    return compute_fingerprint(
        {"criteria": [criterion.to_dict() for criterion in parsed]}
    )


def criteria_digest(criteria: Iterable[AcceptanceCriterion | Mapping[str, Any]]) -> str:
    """Return a deterministic digest over normalized criteria."""
    return _criteria_digest(parse_criteria(criteria))


def _coerce_result_artifacts(result: HarnessResult) -> tuple[str, ...]:
    artifacts = getattr(result, "artifacts", ())
    if isinstance(artifacts, (str, bytes)):
        raise AcceptanceEvaluationError("HarnessResult.artifacts must be a sequence of strings")
    try:
        items = tuple(artifacts)
    except TypeError as exc:
        raise AcceptanceEvaluationError(
            "HarnessResult.artifacts must be a sequence of strings"
        ) from exc
    for item in items:
        if not isinstance(item, str) or not item:
            raise AcceptanceEvaluationError(
                "HarnessResult.artifacts entries must be non-empty strings"
            )
    return items


def _clone_result_output(result: HarnessResult) -> dict[str, Any]:
    output = getattr(result, "output", None)
    if not isinstance(output, Mapping):
        raise AcceptanceEvaluationError("HarnessResult.output must be a mapping")
    try:
        cloned = json.loads(canonical_json(output))
    except (SchemaError, TypeError, ValueError, RecursionError) as exc:
        raise AcceptanceEvaluationError(
            f"HarnessResult.output must be JSON-serializable: {exc}"
        ) from exc
    if not isinstance(cloned, dict):  # pragma: no cover - canonical_json guarantees dict
        raise AcceptanceEvaluationError("HarnessResult.output must be a JSON object")
    return cloned


def result_fingerprint(result: HarnessResult) -> str:
    """Return a deterministic digest over the complete HarnessResult content."""
    if not isinstance(result, HarnessResult):
        raise AcceptanceEvaluationError("result must be a harness_contract.HarnessResult")
    _require_text(
        "task_id", getattr(result, "task_id", None), error_cls=AcceptanceEvaluationError
    )
    _require_text(
        "run_id", getattr(result, "run_id", None), error_cls=AcceptanceEvaluationError
    )
    if result.status not in HARNESS_STATUSES:
        raise AcceptanceEvaluationError(
            f"unsupported HarnessResult.status {result.status!r}"
        )
    error = result.error
    if error is not None and not isinstance(error, str):
        raise AcceptanceEvaluationError("HarnessResult.error must be a string or None")
    return compute_fingerprint(
        {
            "task_id": result.task_id,
            "run_id": result.run_id,
            "status": result.status,
            "output": _clone_result_output(result),
            "artifacts": list(_coerce_result_artifacts(result)),
            "error": error,
        }
    )


def _apply_operator(
    operator: str,
    actual_present: bool,
    actual: Any,
    expected: Any,
) -> tuple[bool, str]:
    if operator == "exists":
        if actual_present and actual is not None:
            return True, "ok"
        return False, "missing_field"
    if operator == "not_exists":
        if (not actual_present) or actual is None:
            return True, "ok"
        return False, "value_present"
    if not actual_present:
        return False, "missing_field"
    if operator in ("eq", "ne"):
        equal = _json_equal(actual, expected)
        passed = equal if operator == "eq" else not equal
        return passed, "ok" if passed else "value_mismatch"
    if operator in ("gt", "gte", "lt", "lte"):
        if not _is_number(actual) or not _is_number(expected):
            return False, "type_mismatch"
        if operator == "gt":
            passed = actual > expected
        elif operator == "gte":
            passed = actual >= expected
        elif operator == "lt":
            passed = actual < expected
        else:
            passed = actual <= expected
        return passed, "ok" if passed else "value_mismatch"
    if operator in ("in", "not_in"):
        contained = any(_json_equal(actual, item) for item in expected)
        passed = contained if operator == "in" else not contained
        return passed, "ok" if passed else "value_mismatch"
    if operator in ("contains", "not_contains"):
        if isinstance(actual, str):
            if not isinstance(expected, str):
                return False, "type_mismatch"
            contained = expected in actual
        elif isinstance(actual, list):
            contained = any(_json_equal(item, expected) for item in actual)
        elif isinstance(actual, Mapping):
            if not isinstance(expected, str):
                return False, "type_mismatch"
            contained = expected in actual
        else:
            return False, "type_mismatch"
        passed = contained if operator == "contains" else not contained
        return passed, "ok" if passed else "value_mismatch"
    raise AcceptanceCriteriaError(f"unsupported operator {operator!r}")


@dataclass(frozen=True)
class CriterionEvaluation:
    """Deterministic record of one criterion's evaluation."""

    criterion_id: str
    evaluator_name: str
    evaluator_version: str
    required: bool
    passed: bool
    operator: str
    selector: str | None
    expected: Any = None
    expected_provided: bool = False
    actual: Any = None
    actual_present: bool = False
    artifact_ids: tuple[str, ...] = ()
    missing_artifacts: tuple[str, ...] = ()
    reason: str = "ok"

    def __post_init__(self) -> None:
        _require_text("criterion_id", self.criterion_id, error_cls=AcceptanceError)
        _require_text(
            "evaluator_name", self.evaluator_name, error_cls=AcceptanceError
        )
        _require_text(
            "evaluator_version", self.evaluator_version, error_cls=AcceptanceError
        )
        for name in ("required", "passed", "expected_provided", "actual_present"):
            if not isinstance(getattr(self, name), bool):
                raise AcceptanceError(f"{name} must be a bool")
        try:
            operator = normalize_operator(self.operator)
        except AcceptanceCriteriaError as exc:
            raise AcceptanceError(str(exc)) from exc
        object.__setattr__(self, "operator", operator)
        selector = self.selector
        if selector is not None:
            if not isinstance(selector, str) or not selector.strip():
                raise AcceptanceError("selector must be a non-empty string or None")
            try:
                parse_json_path(selector)
            except AcceptanceCriteriaError as exc:
                raise AcceptanceError(str(exc)) from exc
        artifact_ids = _coerce_artifact_ids(
            self.artifact_ids, label="artifact_ids", error_cls=AcceptanceError
        )
        missing_artifacts = _coerce_artifact_ids(
            self.missing_artifacts,
            label="missing_artifacts",
            error_cls=AcceptanceError,
        )
        if not set(missing_artifacts).issubset(set(artifact_ids)):
            raise AcceptanceError(
                "missing_artifacts must be a subset of artifact_ids"
            )
        object.__setattr__(self, "artifact_ids", artifact_ids)
        object.__setattr__(self, "missing_artifacts", missing_artifacts)
        if selector is None and not artifact_ids:
            raise AcceptanceError(
                "criterion evaluation must reference a selector and/or artifact ids"
            )
        if self.expected_provided:
            expected = _clone_json_value(
                "expected", self.expected, error_cls=AcceptanceError
            )
            object.__setattr__(self, "expected", expected)
        elif self.expected is not None:
            raise AcceptanceError("expected must be None when expected_provided is False")
        if self.actual_present:
            actual = _clone_json_value("actual", self.actual, error_cls=AcceptanceError)
            object.__setattr__(self, "actual", actual)
        elif self.actual is not None:
            raise AcceptanceError("actual must be None when actual_present is False")
        _require_text("reason", self.reason, error_cls=AcceptanceError)
        if self.passed and self.reason != "ok":
            raise AcceptanceError("a passed criterion must have reason 'ok'")
        if not self.passed and self.reason == "ok":
            raise AcceptanceError("a failed criterion must record a failure reason")

    def to_dict(self) -> dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "evaluator_name": self.evaluator_name,
            "evaluator_version": self.evaluator_version,
            "required": self.required,
            "passed": self.passed,
            "operator": self.operator,
            "selector": self.selector,
            "expected": _clone_json_value(
                "expected", self.expected, error_cls=AcceptanceError
            )
            if self.expected_provided
            else None,
            "expected_provided": self.expected_provided,
            "actual": _clone_json_value(
                "actual", self.actual, error_cls=AcceptanceError
            )
            if self.actual_present
            else None,
            "actual_present": self.actual_present,
            "artifact_ids": list(self.artifact_ids),
            "missing_artifacts": list(self.missing_artifacts),
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CriterionEvaluation":
        if not isinstance(data, Mapping):
            raise AcceptanceError("CriterionEvaluation requires a mapping")
        keys = {
            "criterion_id",
            "evaluator_name",
            "evaluator_version",
            "required",
            "passed",
            "operator",
            "selector",
            "expected",
            "expected_provided",
            "actual",
            "actual_present",
            "artifact_ids",
            "missing_artifacts",
            "reason",
        }
        unknown = sorted(set(data) - keys)
        if unknown:
            raise AcceptanceError(
                f"CriterionEvaluation: unknown field(s): {', '.join(map(repr, unknown))}"
            )
        missing = sorted(keys - set(data))
        if missing:
            raise AcceptanceError(
                f"CriterionEvaluation: missing field(s): {', '.join(map(repr, missing))}"
            )
        return cls(
            criterion_id=data["criterion_id"],
            evaluator_name=data["evaluator_name"],
            evaluator_version=data["evaluator_version"],
            required=data["required"],
            passed=data["passed"],
            operator=data["operator"],
            selector=data["selector"],
            expected=data["expected"],
            expected_provided=data["expected_provided"],
            actual=data["actual"],
            actual_present=data["actual_present"],
            artifact_ids=data["artifact_ids"],
            missing_artifacts=data["missing_artifacts"],
            reason=data["reason"],
        )


def _evaluate_criterion(
    criterion: AcceptanceCriterion,
    output: Mapping[str, Any],
    artifacts: tuple[str, ...],
) -> CriterionEvaluation:
    reasons: list[str] = []
    actual_present = False
    actual: Any = None
    if criterion.selector is not None:
        actual_present, value = resolve_json_path(output, criterion.selector)
        actual = value if actual_present else None
        passed, reason = _apply_operator(
            criterion.operator, actual_present, actual, criterion.expected
        )
        if not passed:
            reasons.append(reason)
    missing_artifacts = tuple(
        artifact for artifact in criterion.artifact_ids if artifact not in artifacts
    )
    if missing_artifacts:
        reasons.append("missing_artifact")
    passed = not reasons
    return CriterionEvaluation(
        criterion_id=criterion.criterion_id,
        evaluator_name=criterion.evaluator_name,
        evaluator_version=criterion.evaluator_version,
        required=criterion.required,
        passed=passed,
        operator=criterion.operator,
        selector=criterion.selector,
        expected=criterion.expected if criterion.expected is not _UNSET else None,
        expected_provided=criterion.expected is not _UNSET,
        actual=actual,
        actual_present=actual_present,
        artifact_ids=criterion.artifact_ids,
        missing_artifacts=missing_artifacts,
        reason="ok" if passed else ",".join(reasons),
    )


@dataclass(frozen=True)
class AcceptanceVerdict:
    """Acceptance verdict plus deterministic, JSON-serializable evidence."""

    task_id: str
    run_id: str
    harness_status: str
    verdict: str
    accepted: bool
    evaluator_name: str
    evaluator_version: str
    result_digest: str
    criteria_digest: str
    criteria: tuple[CriterionEvaluation, ...]
    required_artifacts: tuple[str, ...] = ()
    missing_artifacts: tuple[str, ...] = ()
    failed_criteria: tuple[str, ...] = ()
    harness_error: str | None = None
    evidence_id: str = ""
    schema_version: str = ACCEPTANCE_EVIDENCE_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != ACCEPTANCE_EVIDENCE_VERSION:
            raise AcceptanceError(
                f"unsupported acceptance evidence schema_version "
                f"{self.schema_version!r}; expected {ACCEPTANCE_EVIDENCE_VERSION!r}"
            )
        _require_text("task_id", self.task_id, error_cls=AcceptanceError)
        _require_text("run_id", self.run_id, error_cls=AcceptanceError)
        _require_text("evaluator_name", self.evaluator_name, error_cls=AcceptanceError)
        _require_text(
            "evaluator_version", self.evaluator_version, error_cls=AcceptanceError
        )
        if self.harness_status not in HARNESS_STATUSES:
            raise AcceptanceError(
                f"unsupported harness_status {self.harness_status!r}"
            )
        if self.verdict not in ACCEPTANCE_VERDICTS:
            raise AcceptanceError(f"unsupported verdict {self.verdict!r}")
        if not isinstance(self.accepted, bool):
            raise AcceptanceError("accepted must be a bool")
        _require_fingerprint(
            "result_digest", self.result_digest, error_cls=AcceptanceError
        )
        _require_fingerprint(
            "criteria_digest", self.criteria_digest, error_cls=AcceptanceError
        )
        if self.harness_error is not None and not isinstance(self.harness_error, str):
            raise AcceptanceError("harness_error must be a string or None")

        if isinstance(self.criteria, (str, bytes)) or not isinstance(
            self.criteria, (list, tuple)
        ):
            raise AcceptanceError("criteria must be a tuple of CriterionEvaluation")
        criteria = tuple(self.criteria)
        if not criteria:
            raise AcceptanceError("acceptance evidence must contain criteria evaluations")
        for evaluation in criteria:
            if not isinstance(evaluation, CriterionEvaluation):
                raise AcceptanceError(
                    "criteria entries must be CriterionEvaluation instances"
                )
        ids = [evaluation.criterion_id for evaluation in criteria]
        if len(set(ids)) != len(ids):
            raise AcceptanceError("criteria must not contain duplicate criterion_id values")
        if ids != sorted(ids):
            raise AcceptanceError("criteria must be sorted by criterion_id")
        object.__setattr__(self, "criteria", criteria)

        required_artifacts = _text_tuple(
            "required_artifacts", self.required_artifacts, error_cls=AcceptanceError
        )
        missing_artifacts = _text_tuple(
            "missing_artifacts", self.missing_artifacts, error_cls=AcceptanceError
        )
        if not set(missing_artifacts).issubset(set(required_artifacts)):
            raise AcceptanceError(
                "missing_artifacts must be a subset of required_artifacts"
            )
        object.__setattr__(self, "required_artifacts", required_artifacts)
        object.__setattr__(self, "missing_artifacts", missing_artifacts)

        failed = tuple(
            evaluation.criterion_id
            for evaluation in criteria
            if evaluation.required and not evaluation.passed
        )
        failed_criteria = _text_tuple(
            "failed_criteria", self.failed_criteria, error_cls=AcceptanceError
        )
        if failed_criteria != failed:
            raise AcceptanceError(
                "failed_criteria must list exactly the failed required criteria in order"
            )
        object.__setattr__(self, "failed_criteria", failed_criteria)

        if self.harness_status == "succeeded":
            expected_verdict = (
                VERDICT_ACCEPTED
                if (not failed and not missing_artifacts)
                else VERDICT_ACCEPTANCE_FAILED
            )
        elif self.harness_status == "failed":
            expected_verdict = VERDICT_HARNESS_FAILED
        else:
            expected_verdict = VERDICT_CANCELLED
        if self.verdict != expected_verdict:
            raise AcceptanceError(
                f"verdict {self.verdict!r} is inconsistent with harness_status "
                f"{self.harness_status!r}, failed criteria and missing artifacts; "
                f"expected {expected_verdict!r}"
            )
        if self.accepted != (self.verdict == VERDICT_ACCEPTED):
            raise AcceptanceError("accepted must be true exactly when verdict is 'accepted'")

        computed = compute_fingerprint(self._payload())
        if not isinstance(self.evidence_id, str):
            raise AcceptanceError("evidence_id must be a string")
        if self.evidence_id and self.evidence_id != computed:
            raise AcceptanceError(
                f"evidence_id mismatch: expected {computed}, got {self.evidence_id}"
            )
        object.__setattr__(self, "evidence_id", computed)

    def _payload(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "task_id": self.task_id,
            "run_id": self.run_id,
            "harness_status": self.harness_status,
            "verdict": self.verdict,
            "accepted": self.accepted,
            "evaluator_name": self.evaluator_name,
            "evaluator_version": self.evaluator_version,
            "result_digest": self.result_digest,
            "criteria_digest": self.criteria_digest,
            "criteria": [evaluation.to_dict() for evaluation in self.criteria],
            "required_artifacts": list(self.required_artifacts),
            "missing_artifacts": list(self.missing_artifacts),
            "failed_criteria": list(self.failed_criteria),
            "harness_error": self.harness_error,
        }

    @property
    def fingerprint(self) -> str:
        return self.evidence_id

    @property
    def evidence(self) -> dict[str, Any]:
        """The verdict's evidence record (same as ``to_dict()``)."""
        return self.to_dict()

    @property
    def replay_key(self) -> tuple[str, str, str]:
        """Idempotency key ``(task_id, run_id, evaluator_version)``."""
        return (self.task_id, self.run_id, self.evaluator_version)

    def to_dict(self) -> dict[str, Any]:
        data = self._payload()
        data["evidence_id"] = self.evidence_id
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AcceptanceVerdict":
        if not isinstance(data, Mapping):
            raise AcceptanceError("AcceptanceVerdict requires a mapping")
        keys = {
            "evidence_id",
            "schema_version",
            "task_id",
            "run_id",
            "harness_status",
            "verdict",
            "accepted",
            "evaluator_name",
            "evaluator_version",
            "result_digest",
            "criteria_digest",
            "criteria",
            "required_artifacts",
            "missing_artifacts",
            "failed_criteria",
            "harness_error",
        }
        unknown = sorted(set(data) - keys)
        if unknown:
            raise AcceptanceError(
                f"AcceptanceVerdict: unknown field(s): {', '.join(map(repr, unknown))}"
            )
        missing = sorted(keys - set(data))
        if missing:
            raise AcceptanceError(
                f"AcceptanceVerdict: missing field(s): {', '.join(map(repr, missing))}"
            )
        raw_criteria = data["criteria"]
        if isinstance(raw_criteria, (str, bytes)) or not isinstance(
            raw_criteria, (list, tuple)
        ):
            raise AcceptanceError("criteria must be a list of criterion evaluations")
        criteria = tuple(
            CriterionEvaluation.from_dict(item) for item in raw_criteria
        )
        return cls(
            task_id=data["task_id"],
            run_id=data["run_id"],
            harness_status=data["harness_status"],
            verdict=data["verdict"],
            accepted=data["accepted"],
            evaluator_name=data["evaluator_name"],
            evaluator_version=data["evaluator_version"],
            result_digest=data["result_digest"],
            criteria_digest=data["criteria_digest"],
            criteria=criteria,
            required_artifacts=data["required_artifacts"],
            missing_artifacts=data["missing_artifacts"],
            failed_criteria=data["failed_criteria"],
            harness_error=data["harness_error"],
            evidence_id=data["evidence_id"],
            schema_version=data["schema_version"],
        )


def _evaluate_parsed(
    result: HarnessResult,
    parsed: tuple[AcceptanceCriterion, ...],
    *,
    evaluator_name: str,
    evaluator_version: str,
    required_artifacts: tuple[str, ...],
    result_digest: str,
    criteria_digest: str,
) -> AcceptanceVerdict:
    output = _clone_result_output(result)
    artifacts = _coerce_result_artifacts(result)
    missing_global = tuple(
        artifact for artifact in required_artifacts if artifact not in artifacts
    )
    evaluations = tuple(
        _evaluate_criterion(criterion, output, artifacts) for criterion in parsed
    )
    failed_required = tuple(
        evaluation.criterion_id
        for evaluation in evaluations
        if evaluation.required and not evaluation.passed
    )
    if result.status == "succeeded":
        if failed_required or missing_global:
            verdict = VERDICT_ACCEPTANCE_FAILED
        else:
            verdict = VERDICT_ACCEPTED
    elif result.status == "failed":
        verdict = VERDICT_HARNESS_FAILED
    elif result.status == "cancelled":
        verdict = VERDICT_CANCELLED
    else:  # pragma: no cover - guarded by result_fingerprint/contract
        raise AcceptanceEvaluationError(
            f"unsupported HarnessResult.status {result.status!r}"
        )
    return AcceptanceVerdict(
        task_id=result.task_id,
        run_id=result.run_id,
        harness_status=result.status,
        verdict=verdict,
        accepted=verdict == VERDICT_ACCEPTED,
        evaluator_name=evaluator_name,
        evaluator_version=evaluator_version,
        result_digest=result_digest,
        criteria_digest=criteria_digest,
        criteria=evaluations,
        required_artifacts=required_artifacts,
        missing_artifacts=missing_global,
        failed_criteria=failed_required,
        harness_error=result.error,
    )


def evaluate_acceptance(
    result: HarnessResult,
    criteria: Iterable[AcceptanceCriterion | Mapping[str, Any]],
    *,
    evaluator_name: str = ACCEPTANCE_EVALUATOR_NAME,
    evaluator_version: str = ACCEPTANCE_EVALUATOR_VERSION,
    required_artifacts: Iterable[str] | str | None = (),
) -> AcceptanceVerdict:
    """Evaluate ``criteria`` against ``result`` and return a verdict/evidence.

    Required artifacts (global and per-criterion) must be present in
    ``result.artifacts``; missing artifacts fail closed with verdict
    ``acceptance_failed`` (when the harness succeeded). Missing output fields
    fail the affected criterion; they are never treated as passing.
    """
    parsed = parse_criteria(criteria)
    if not isinstance(result, HarnessResult):
        raise AcceptanceEvaluationError("result must be a harness_contract.HarnessResult")
    _require_text("evaluator_name", evaluator_name, error_cls=AcceptanceCriteriaError)
    _require_text(
        "evaluator_version", evaluator_version, error_cls=AcceptanceCriteriaError
    )
    effective_artifacts = _coerce_required_artifacts(required_artifacts)
    result_digest = result_fingerprint(result)
    criteria_digest = _criteria_digest(parsed)
    return _evaluate_parsed(
        result,
        parsed,
        evaluator_name=evaluator_name,
        evaluator_version=evaluator_version,
        required_artifacts=effective_artifacts,
        result_digest=result_digest,
        criteria_digest=criteria_digest,
    )


@dataclass(frozen=True)
class _StoredEvaluation:
    request_digest: str
    verdict: AcceptanceVerdict


class AcceptanceEvaluator:
    """Idempotent acceptance evaluator with in-memory evidence records.

    The store key is ``(task_id, run_id, evaluator_version)``. Re-evaluating
    the same result and criteria returns the original verdict and creates no
    second record; reusing the key with a different result, criteria, required
    artifacts or evaluator name raises ``AcceptanceConflictError`` (fail closed).
    """

    def __init__(
        self,
        *,
        evaluator_name: str = ACCEPTANCE_EVALUATOR_NAME,
        evaluator_version: str = ACCEPTANCE_EVALUATOR_VERSION,
        required_artifacts: Iterable[str] | str | None = (),
    ) -> None:
        self.evaluator_name = _require_text(
            "evaluator_name", evaluator_name, error_cls=AcceptanceCriteriaError
        )
        self.evaluator_version = _require_text(
            "evaluator_version", evaluator_version, error_cls=AcceptanceCriteriaError
        )
        self.required_artifacts = _coerce_required_artifacts(required_artifacts)
        self._records: dict[tuple[str, str, str], _StoredEvaluation] = {}
        self._order: list[tuple[str, str, str]] = []
        self._lock = threading.RLock()

    @property
    def records(self) -> tuple[AcceptanceVerdict, ...]:
        with self._lock:
            return tuple(self._records[key].verdict for key in self._order)

    def export_evidence(self) -> list[dict[str, Any]]:
        """Return stored evidence records in insertion order (JSON-ready)."""
        return [verdict.to_dict() for verdict in self.records]

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)

    def get_verdict(
        self,
        task_id: str,
        run_id: str,
        evaluator_version: str | None = None,
    ) -> AcceptanceVerdict | None:
        version = self.evaluator_version if evaluator_version is None else evaluator_version
        with self._lock:
            stored = self._records.get((task_id, run_id, version))
        return None if stored is None else stored.verdict

    def evaluate(
        self,
        result: HarnessResult,
        criteria: Iterable[AcceptanceCriterion | Mapping[str, Any]],
        *,
        required_artifacts: Iterable[str] | str | None = None,
    ) -> AcceptanceVerdict:
        parsed = parse_criteria(criteria)
        if not isinstance(result, HarnessResult):
            raise AcceptanceEvaluationError(
                "result must be a harness_contract.HarnessResult"
            )
        extra_artifacts = (
            ()
            if required_artifacts is None
            else _coerce_required_artifacts(required_artifacts)
        )
        effective_artifacts = _merge_artifacts(
            self.required_artifacts, extra_artifacts
        )
        result_digest = result_fingerprint(result)
        criteria_digest = _criteria_digest(parsed)
        request_digest = compute_fingerprint(
            {
                "task_id": result.task_id,
                "run_id": result.run_id,
                "result_digest": result_digest,
                "criteria_digest": criteria_digest,
                "required_artifacts": list(effective_artifacts),
                "evaluator_name": self.evaluator_name,
                "evaluator_version": self.evaluator_version,
            }
        )
        key = (result.task_id, result.run_id, self.evaluator_version)
        with self._lock:
            existing = self._records.get(key)
            if existing is not None:
                if existing.request_digest != request_digest:
                    raise AcceptanceConflictError(
                        f"acceptance replay key {key!r} was already evaluated with "
                        f"different result/criteria/artifacts/evaluator settings"
                    )
                return existing.verdict
            verdict = _evaluate_parsed(
                result,
                parsed,
                evaluator_name=self.evaluator_name,
                evaluator_version=self.evaluator_version,
                required_artifacts=effective_artifacts,
                result_digest=result_digest,
                criteria_digest=criteria_digest,
            )
            self._records[key] = _StoredEvaluation(
                request_digest=request_digest, verdict=verdict
            )
            self._order.append(key)
            return verdict


# Convenience aliases used by control-plane integration code.
evaluate_criteria = evaluate_acceptance
compute_criteria_digest = criteria_digest
compute_result_digest = result_fingerprint

__all__ = [
    "ACCEPTANCE_EVALUATOR_NAME",
    "ACCEPTANCE_EVALUATOR_VERSION",
    "ACCEPTANCE_EVIDENCE_VERSION",
    "ACCEPTANCE_OPERATORS",
    "ACCEPTANCE_VERDICTS",
    "CRITERION_EVALUATOR_NAME",
    "CRITERION_EVALUATOR_VERSION",
    "VERDICT_ACCEPTANCE_FAILED",
    "VERDICT_ACCEPTED",
    "VERDICT_CANCELLED",
    "VERDICT_HARNESS_FAILED",
    "AcceptanceConflictError",
    "AcceptanceCriteriaError",
    "AcceptanceCriterion",
    "AcceptanceError",
    "AcceptanceEvaluationError",
    "AcceptanceEvaluator",
    "AcceptanceVerdict",
    "CriterionEvaluation",
    "compute_criteria_digest",
    "compute_result_digest",
    "criteria_digest",
    "evaluate_acceptance",
    "evaluate_criteria",
    "normalize_operator",
    "parse_criteria",
    "parse_json_path",
    "resolve_json_path",
    "result_fingerprint",
]
