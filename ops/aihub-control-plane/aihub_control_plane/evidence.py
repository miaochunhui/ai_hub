"""AIHub control-plane append-only evidence sink and local OTel-compatible tracing (stdlib-only).

This module implements the P1 ``EvidenceSink`` SPI: a deterministic, append-only
evidence store for the P1 control-plane records (``ScheduleDecision``,
``PlanEvidence``, contract-shaped ``RunEvent``/``HarnessResult``,
``BudgetLedger`` entries, ``ResourceLease`` entries and ``ApprovalEvent``
entries), with:

* idempotent append deduplicated by per-kind deterministic keys;
* fail-closed per-run event ingest cursors (``last_seq``, gap/duplicate/
  non-monotonic detection);
* best-effort secret scrubbing of env-like values and credential-shaped text
  before anything is retained or exported;
* deterministic in-memory/JSON/JSONL export and optional local JSONL file
  persistence;
* OTel-compatible trace metadata (hex ``trace_id``/``span_id``/
  ``parent_span_id``, W3C ``trace_state``/``trace_flags``) and a tiny local
  ``Span``/``Tracer``/``SpanExporter`` layer recording JSON spans without any
  external network or ``opentelemetry`` dependency.

Dedupe keys (tuple, first element is the kind): ``schedule_decision`` uses
``(kind, decision_id, policy_version, estimator_version)``; ``plan_evidence``
uses ``(kind, evidence_id, plan_id, plan_version, replan_round, policy_version,
estimator_version)``; ``run_event`` uses ``(kind, run_id, seq)``;
``harness_result`` uses ``(kind, task_id, run_id)``; ``budget_ledger`` uses
``(kind, task_id, ledger_id, "snapshot", updated_at)`` or, when ``attempt`` or
``run_id`` is supplied, ``(kind, task_id, ledger_id, "settlement", attempt,
run_id)``; ``resource_lease`` uses ``(kind, lease_id)``; ``approval_event``
uses ``(kind, approval_id, seq)``; ``evaluation`` uses
``(kind, task_id, run_id, evaluator_version)``. Every appender also accepts an
explicit ``dedupe_key`` override. Replaying the same key with identical
(scrubbed) content is an idempotent no-op; replaying it with different content
raises ``DuplicateEvidenceConflict``.

Only the Python standard library and the sibling ``.schemas`` module are
imported. ``RunEvent`` and ``HarnessResult`` are accepted duck-typed (objects
with the harness_contract fields or mappings) so this module never needs to
import provider adapters or SDKs. No credentials are read, generated or
persisted; scrubbing is defense in depth, not a guarantee that arbitrary
unknown secret formats are removed. Callers must still keep credentials out of
task inputs/events/results.
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import math
import os
import pathlib
import re
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Callable

from .schemas import (
    ApprovalAuditError,
    ApprovalEvent,
    BudgetLedger,
    LeaseFencingError,
    PlanEvidence,
    ResourceLease,
    ScheduleDecision,
    SchemaError,
    canonical_json,
    compute_fingerprint,
)

EVIDENCE_ENVELOPE_VERSION = "aihub.evidence.v1"
TRACER_VERSION = "aihub.tracer.v1"
DEFAULT_SERVICE_NAME = "aihub-control-plane"
EVIDENCE_KINDS = (
    "schedule_decision",
    "plan_evidence",
    "run_event",
    "harness_result",
    "budget_ledger",
    "resource_lease",
    "approval_event",
    "evaluation",
)
RUN_EVENT_KINDS = (
    "started",
    "progress",
    "approval_required",
    "artifact",
    "completed",
    "failed",
    "cancelled",
)
HARNESS_RESULT_STATUSES = ("succeeded", "failed", "cancelled")
SPAN_KINDS = ("internal", "server", "client", "producer", "consumer")
SPAN_STATUS_CODES = ("UNSET", "OK", "ERROR")
TRACE_ID_HEX_LEN = 32
SPAN_ID_HEX_LEN = 16
TRACE_FLAGS_HEX_LEN = 2
MAX_TRACE_STATE_LENGTH = 512


class EvidenceError(ValueError):
    """Base class for every evidence-sink error."""


class EvidenceValidationError(EvidenceError):
    """Raised when a record, payload, key, trace or span is invalid."""


class DuplicateEvidenceConflict(EvidenceError):
    """Raised when one dedupe key is replayed with different content."""


class EvidenceCursorError(EvidenceError):
    """Base class for fail-closed event cursor failures."""


class EventGapError(EvidenceCursorError):
    """Raised when a run event skips one or more sequence numbers."""


class NonMonotonicEventError(EvidenceCursorError):
    """Raised when an unseen run event regresses at or below last_seq."""


class EvidencePersistenceError(EvidenceError):
    """Raised when a JSONL evidence file cannot be loaded or safely appended."""


class TraceContextError(EvidenceError):
    """Raised when trace/span metadata is not OTel/W3C compatible."""


_MISSING = object()


def _require_text(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceValidationError(f"{name} must be a non-empty string")
    return value


def _require_int(name: str, value: object, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise EvidenceValidationError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise EvidenceValidationError(f"{name} must be >= {minimum}")
    return value


# ---------------------------------------------------------------------------
# Secret scrubbing (defense in depth; never a substitute for not storing secrets)
# ---------------------------------------------------------------------------

_REDACTED = "[REDACTED]"
_SECRET_KEY_PATTERN = re.compile(
    r"(?:^|[_.\-])(?:"
    r"secret|secrets|password|passwd|pwd|token|"
    r"api[_.\-]?key|apikey|access[_.\-]?key|private[_.\-]?key|"
    r"client[_.\-]?secret|credential|credentials|auth|authorization|"
    r"bearer|cookie|session[_.\-]?id|passphrase|signature"
    r")(?:$|[_.\-])"
)
_SECRET_ENV_TOKENS = frozenset(
    {
        "key",
        "apikey",
        "token",
        "secret",
        "secrets",
        "password",
        "passwd",
        "credential",
        "credentials",
        "auth",
        "authorization",
        "passphrase",
        "cookie",
    }
)
_NON_SECRET_KEY_NAMES = frozenset(
    {
        "fencing_token",
        "lease_fencing_token",
        "token_count",
        "max_tokens",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "input_tokens",
        "output_tokens",
        "token_budget",
    }
)
_PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_AUTHORIZATION_HEADER_PATTERN = re.compile(
    r"(?i)(\b(?:authorization|proxy-authorization)\s*[:=]\s*)(?:bearer|basic)\s+[A-Za-z0-9._~+/=-]{4,}"
)
_BEARER_TOKEN_PATTERN = re.compile(
    r"(?i)\b(bearer)\s+(?=[A-Za-z0-9._~+/=-]{6,})(?=[A-Za-z0-9._~+/=-]*[0-9._~+/=-])[A-Za-z0-9._~+/=-]+"
)
_ASSIGNMENT_SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|secret[_-]?key|password|passwd|pwd|secret|token)\b(\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)
_PREFIX_TOKEN_PATTERNS = (
    re.compile(r"\b(?:sk|rk)-[A-Za-z0-9_\-]{8,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bASIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"),
)
_URL_CREDENTIALS_PATTERN = re.compile(r"(://[^/\s:@]+:)([^/\s@]+)(@)")


def _redact_authorization(match: re.Match[str]) -> str:
    return match.group(1) + _REDACTED


def _redact_bearer(match: re.Match[str]) -> str:
    return match.group(1) + " " + _REDACTED


def _redact_assignment(match: re.Match[str]) -> str:
    return match.group(1) + match.group(2) + _REDACTED


def _redact_url_credentials(match: re.Match[str]) -> str:
    return match.group(1) + _REDACTED + match.group(3)


def _normalize_key_name(key: str) -> str:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key)
    return re.sub(r"[^a-z0-9]+", "_", spaced.lower()).strip("_")


def _is_secret_key(key: str) -> bool:
    # Explicit allowlist for non-credential numeric/identifier fields whose
    # names happen to contain a secret-like word (for example the lease
    # fencing token, which is an authorization token but not a secret value
    # and must remain an integer in evidence).
    if _normalize_key_name(key) in _NON_SECRET_KEY_NAMES:
        return False
    return _SECRET_KEY_PATTERN.search(_normalize_key_name(key)) is not None


def _is_secret_env_name(name: str) -> bool:
    tokens = _normalize_key_name(name).split("_")
    return any(token in _SECRET_ENV_TOKENS for token in tokens)


class SecretScrubber:
    """Best-effort redaction of env-like secret values and credential text."""

    def __init__(
        self,
        *,
        environ: Mapping[str, str] | None = None,
        extra_secret_values: Iterable[str] = (),
        min_secret_length: int = 6,
    ) -> None:
        if (
            isinstance(min_secret_length, bool)
            or not isinstance(min_secret_length, int)
            or min_secret_length < 1
        ):
            raise EvidenceValidationError("min_secret_length must be a positive integer")
        values: set[str] = set()
        if isinstance(extra_secret_values, (str, bytes)):
            raise EvidenceValidationError("extra_secret_values must be an iterable of strings")
        for value in extra_secret_values:
            if not isinstance(value, str):
                raise EvidenceValidationError("extra_secret_values must contain strings")
            values.add(value)
        source: Mapping[str, str] = os.environ if environ is None else environ
        if not isinstance(source, Mapping):
            raise EvidenceValidationError("environ must be a mapping")
        for name, value in source.items():
            if (
                isinstance(name, str)
                and isinstance(value, str)
                and _is_secret_env_name(name)
            ):
                values.add(value)
        self.min_secret_length = min_secret_length
        self._values = tuple(
            sorted(
                (
                    value
                    for value in values
                    if value.strip() and len(value) >= min_secret_length
                ),
                key=lambda item: (-len(item), item),
            )
        )

    def __repr__(self) -> str:
        return f"SecretScrubber(secret_values={len(self._values)})"

    def scrub_text(self, text: str) -> str:
        if not isinstance(text, str):
            raise EvidenceValidationError("text must be a string")
        if not text:
            return text
        result = text
        for secret in self._values:
            if secret in result:
                result = result.replace(secret, _REDACTED)
        result = _PRIVATE_KEY_PATTERN.sub(_REDACTED + " PRIVATE KEY", result)
        result = _AUTHORIZATION_HEADER_PATTERN.sub(_redact_authorization, result)
        result = _BEARER_TOKEN_PATTERN.sub(_redact_bearer, result)
        result = _ASSIGNMENT_SECRET_PATTERN.sub(_redact_assignment, result)
        result = _URL_CREDENTIALS_PATTERN.sub(_redact_url_credentials, result)
        for pattern in _PREFIX_TOKEN_PATTERNS:
            result = pattern.sub(_REDACTED, result)
        return result

    def scrub(self, value: Any) -> Any:
        if value is None or isinstance(value, bool):
            return value
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not math.isfinite(value):
                raise EvidenceValidationError("payload numbers must be finite")
            return value
        if isinstance(value, str):
            return self.scrub_text(value)
        if isinstance(value, Mapping):
            cleaned: dict[str, Any] = {}
            for key, item in value.items():
                if not isinstance(key, str):
                    raise EvidenceValidationError("mapping keys must be strings")
                if _is_secret_key(key):
                    cleaned[key] = _REDACTED
                else:
                    cleaned[key] = self.scrub(item)
            return cleaned
        if isinstance(value, (list, tuple)):
            return [self.scrub(item) for item in value]
        raise EvidenceValidationError(
            f"value must be JSON-serializable; got {type(value).__name__}"
        )


# ---------------------------------------------------------------------------
# OTel-compatible trace metadata and deterministic identifiers
# ---------------------------------------------------------------------------

_TRACE_STATE_KEY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_\-*/]*(?:@[a-z][a-z0-9_\-*/]*)?$")


def _validate_hex(
    name: str, value: object, length: int, *, allow_zero: bool
) -> str:
    if (
        not isinstance(value, str)
        or len(value) != length
        or any(ch not in "0123456789abcdef" for ch in value)
    ):
        raise TraceContextError(
            f"{name} must be {length} lowercase hex characters"
        )
    if not allow_zero and value == "0" * length:
        raise TraceContextError(f"{name} must not be all zeros")
    return value


def _normalize_trace_state(value: object) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise TraceContextError("trace_state must be a string")
    if value == "":
        return ""
    if len(value) > MAX_TRACE_STATE_LENGTH:
        raise TraceContextError("trace_state is too long")
    members: list[str] = []
    for raw_member in value.split(","):
        member = raw_member.strip()
        if not member or "=" not in member:
            raise TraceContextError("trace_state must be comma-separated key=value members")
        key, _, state_value = member.partition("=")
        if not _TRACE_STATE_KEY_PATTERN.fullmatch(key):
            raise TraceContextError(f"invalid trace_state key {key!r}")
        if not state_value or len(state_value) > 256:
            raise TraceContextError("trace_state values must be 1..256 characters")
        for ch in state_value:
            code = ord(ch)
            if code < 0x21 or code > 0x7E or ch in ",=":
                raise TraceContextError("trace_state value contains invalid characters")
        members.append(f"{key}={state_value}")
    normalized = ",".join(members)
    if len(normalized) > MAX_TRACE_STATE_LENGTH:
        raise TraceContextError("trace_state is too long")
    return normalized


@dataclass(frozen=True)
class TraceContext:
    """OTel/W3C-compatible trace metadata; IDs are lowercase hex strings."""

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    trace_state: str = ""
    trace_flags: str = "01"

    def __post_init__(self) -> None:
        trace_id = _validate_hex(
            "trace_id", self.trace_id, TRACE_ID_HEX_LEN, allow_zero=False
        )
        span_id = _validate_hex(
            "span_id", self.span_id, SPAN_ID_HEX_LEN, allow_zero=False
        )
        parent = self.parent_span_id
        if parent is not None:
            parent = _validate_hex(
                "parent_span_id", parent, SPAN_ID_HEX_LEN, allow_zero=False
            )
            if parent == span_id:
                raise TraceContextError("parent_span_id must differ from span_id")
        flags = "01" if self.trace_flags is None else self.trace_flags
        object.__setattr__(self, "trace_id", trace_id)
        object.__setattr__(self, "span_id", span_id)
        object.__setattr__(self, "parent_span_id", parent)
        object.__setattr__(self, "trace_state", _normalize_trace_state(self.trace_state))
        object.__setattr__(
            self,
            "trace_flags",
            _validate_hex(
                "trace_flags", flags, TRACE_FLAGS_HEX_LEN, allow_zero=True
            ),
        )

    def to_traceparent(self) -> str:
        return f"00-{self.trace_id}-{self.span_id}-{self.trace_flags}"

    @classmethod
    def from_traceparent(
        cls, traceparent: str, *, trace_state: str = ""
    ) -> "TraceContext":
        if not isinstance(traceparent, str):
            raise TraceContextError("traceparent must be a string")
        parts = traceparent.strip().split("-")
        if len(parts) != 4:
            raise TraceContextError("traceparent must have 4 dash-separated fields")
        version, trace_id, span_id, flags = parts
        if version != "00":
            raise TraceContextError("only traceparent version 00 is supported")
        return cls(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=None,
            trace_state=trace_state,
            trace_flags=flags,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "trace_state": self.trace_state,
            "trace_flags": self.trace_flags,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TraceContext":
        if not isinstance(data, Mapping):
            raise TraceContextError("trace context must be a mapping")
        allowed = {
            "trace_id",
            "span_id",
            "parent_span_id",
            "trace_state",
            "trace_flags",
        }
        unknown = sorted(key for key in data if key not in allowed)
        if unknown:
            raise TraceContextError(f"unknown trace context field(s): {unknown}")
        if "trace_id" not in data or "span_id" not in data:
            raise TraceContextError("trace context requires trace_id and span_id")
        return cls(
            trace_id=data["trace_id"],
            span_id=data["span_id"],
            parent_span_id=data.get("parent_span_id"),
            trace_state=data.get("trace_state", ""),
            trace_flags=data.get("trace_flags", "01"),
        )

    def child(
        self,
        span_id: str,
        *,
        trace_state: str | None = None,
        trace_flags: str | None = None,
    ) -> "TraceContext":
        return TraceContext(
            trace_id=self.trace_id,
            span_id=span_id,
            parent_span_id=self.span_id,
            trace_state=self.trace_state if trace_state is None else trace_state,
            trace_flags=self.trace_flags if trace_flags is None else trace_flags,
        )


def _deterministic_hex(domain: str, parts: tuple[str | int, ...], length: int) -> str:
    if not parts:
        raise TraceContextError("at least one deterministic seed part is required")
    hasher = hashlib.sha256()
    hasher.update(domain.encode("utf-8"))
    hasher.update(b"\x00")
    for part in parts:
        if isinstance(part, bool) or not isinstance(part, (str, int)):
            raise TraceContextError("seed parts must be strings or integers")
        text = str(part)
        if not text:
            raise TraceContextError("seed parts must not be empty")
        hasher.update(text.encode("utf-8"))
        hasher.update(b"\x1f")
    digest = hasher.hexdigest()[:length]
    if digest == "0" * length:
        digest = digest[:-1] + "1"
    return digest


def deterministic_trace_id(*parts: str | int) -> str:
    """Return a deterministic, non-zero 32-hex-character OTel trace_id."""
    return _deterministic_hex("aihub.trace.id.v1", parts, TRACE_ID_HEX_LEN)


def deterministic_span_id(*parts: str | int) -> str:
    """Return a deterministic, non-zero 16-hex-character OTel span_id."""
    return _deterministic_hex("aihub.span.id.v1", parts, SPAN_ID_HEX_LEN)


def _read_clock_ns(clock: Callable[[], Any]) -> int:
    value = clock()
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvidenceValidationError("clock must return an integer nanosecond timestamp")
    if isinstance(value, float) and not math.isfinite(value):
        raise EvidenceValidationError("clock must return a finite timestamp")
    timestamp = int(value)
    if timestamp < 0:
        raise EvidenceValidationError("clock must return a non-negative timestamp")
    return timestamp


class Span:
    """One locally recorded OTel-compatible span; usable as a context manager."""

    def __init__(
        self,
        name: str,
        context: TraceContext,
        *,
        kind: str = "internal",
        start_time_unix_nano: int,
        service_name: str = DEFAULT_SERVICE_NAME,
        scrubber: SecretScrubber | None = None,
        clock: Callable[[], Any] | None = None,
        tracer: "Tracer | None" = None,
        attributes: Mapping[str, Any] | None = None,
    ) -> None:
        if not isinstance(context, TraceContext):
            raise EvidenceValidationError("Span context must be a TraceContext")
        _require_text("span name", name)
        if kind not in SPAN_KINDS:
            raise EvidenceValidationError(f"kind must be one of {SPAN_KINDS}")
        _require_text("service_name", service_name)
        _require_int("start_time_unix_nano", start_time_unix_nano, minimum=0)
        self._scrubber = scrubber if scrubber is not None else SecretScrubber()
        self._clock: Callable[[], Any] = clock if clock is not None else time.time_ns
        self.name = self._scrubber.scrub_text(name)
        self.context = context
        self.kind = kind
        self.service_name = service_name
        self.start_time_unix_nano = start_time_unix_nano
        self.end_time_unix_nano: int | None = None
        self._tracer = tracer
        self._attributes: dict[str, Any] = {}
        self._events: list[dict[str, Any]] = []
        self._status_code = "UNSET"
        self._status_message = ""
        self._ended = False
        self._exported = False
        self._ctx_token: contextvars.Token | None = None
        if attributes is not None:
            if not isinstance(attributes, Mapping):
                raise EvidenceValidationError("span attributes must be a mapping")
            for key, value in attributes.items():
                self.set_attribute(key, value)

    @property
    def is_recording(self) -> bool:
        return not self._ended

    @property
    def is_ended(self) -> bool:
        return self._ended

    @property
    def status(self) -> dict[str, str]:
        return {"code": self._status_code, "message": self._status_message}

    def set_attribute(self, key: str, value: Any) -> None:
        if self._ended:
            return
        _require_text("attribute key", key)
        if _is_secret_key(key):
            self._attributes[key] = _REDACTED
            return
        self._attributes[key] = self._scrubber.scrub(value)

    def add_event(
        self,
        name: str,
        attributes: Mapping[str, Any] | None = None,
        *,
        time_unix_nano: int | None = None,
    ) -> None:
        if self._ended:
            return
        _require_text("event name", name)
        if time_unix_nano is None:
            event_time = _read_clock_ns(self._clock)
        else:
            event_time = _require_int("time_unix_nano", time_unix_nano, minimum=0)
        safe_attributes: dict[str, Any] = {}
        if attributes is not None:
            if not isinstance(attributes, Mapping):
                raise EvidenceValidationError("event attributes must be a mapping")
            for key, value in attributes.items():
                _require_text("event attribute key", key)
                if _is_secret_key(key):
                    safe_attributes[key] = _REDACTED
                else:
                    safe_attributes[key] = self._scrubber.scrub(value)
        self._events.append(
            {
                "name": self._scrubber.scrub_text(name),
                "time_unix_nano": event_time,
                "attributes": safe_attributes,
            }
        )

    def set_status(self, code: str, message: str = "") -> None:
        if self._ended:
            return
        if code not in SPAN_STATUS_CODES:
            raise EvidenceValidationError(f"status code must be one of {SPAN_STATUS_CODES}")
        if not isinstance(message, str):
            raise EvidenceValidationError("status message must be a string")
        self._status_code = code
        self._status_message = self._scrubber.scrub_text(message)

    def end(self, end_time_unix_nano: int | None = None) -> "Span":
        if self._ended:
            return self
        if end_time_unix_nano is None:
            end_time = _read_clock_ns(self._clock)
        else:
            end_time = _require_int(
                "end_time_unix_nano", end_time_unix_nano, minimum=0
            )
        if end_time < self.start_time_unix_nano:
            raise EvidenceValidationError("span end time must not precede start time")
        self.end_time_unix_nano = end_time
        self._ended = True
        if self._tracer is not None:
            self._tracer._on_span_end(self)
        return self

    def __enter__(self) -> "Span":
        if self._ended:
            raise EvidenceValidationError("cannot enter an ended span")
        if self._tracer is not None:
            if self._ctx_token is not None:
                raise EvidenceValidationError("span is already active")
            self._ctx_token = self._tracer._push_span(self)
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        try:
            if exc_type is not None:
                self.set_status("ERROR", f"{exc_type.__name__}: {exc}")
        finally:
            try:
                self.end()
            finally:
                if self._tracer is not None and self._ctx_token is not None:
                    token = self._ctx_token
                    self._ctx_token = None
                    self._tracer._pop_span(token)
        return False

    def to_dict(self) -> dict[str, Any]:
        scrub = self._scrubber.scrub
        return {
            "name": self._scrubber.scrub_text(self.name),
            "kind": self.kind,
            "service_name": self.service_name,
            "trace_id": self.context.trace_id,
            "span_id": self.context.span_id,
            "parent_span_id": self.context.parent_span_id,
            "trace_state": self.context.trace_state,
            "trace_flags": self.context.trace_flags,
            "start_time_unix_nano": self.start_time_unix_nano,
            "end_time_unix_nano": self.end_time_unix_nano,
            "attributes": scrub(self._attributes),
            "events": [
                {
                    "name": event["name"],
                    "time_unix_nano": event["time_unix_nano"],
                    "attributes": scrub(event["attributes"]),
                }
                for event in self._events
            ],
            "status": {
                "code": self._status_code,
                "message": self._scrubber.scrub_text(self._status_message),
            },
        }


def _validate_span_mapping(data: Mapping[str, Any]) -> None:
    if not isinstance(data, Mapping):
        raise EvidenceValidationError("span must be a mapping")
    for field_name in ("name", "trace_id", "span_id", "start_time_unix_nano"):
        if field_name not in data:
            raise EvidenceValidationError(
                f"span mapping missing required field {field_name!r}"
            )
    _require_text("span name", data["name"])
    TraceContext(
        trace_id=data["trace_id"],
        span_id=data["span_id"],
        parent_span_id=data.get("parent_span_id"),
        trace_state=data.get("trace_state", ""),
        trace_flags=data.get("trace_flags", "01"),
    )
    kind = data.get("kind", "internal")
    if kind not in SPAN_KINDS:
        raise EvidenceValidationError(f"kind must be one of {SPAN_KINDS}")
    start = _require_int(
        "start_time_unix_nano", data["start_time_unix_nano"], minimum=0
    )
    end = data.get("end_time_unix_nano")
    if end is not None:
        _require_int("end_time_unix_nano", end, minimum=0)
        if end < start:
            raise EvidenceValidationError("span end time must not precede start time")
    if "attributes" in data and not isinstance(data["attributes"], Mapping):
        raise EvidenceValidationError("span attributes must be a mapping")
    events = data.get("events", [])
    if not isinstance(events, (list, tuple)):
        raise EvidenceValidationError("span events must be a list")
    for event in events:
        if not isinstance(event, Mapping):
            raise EvidenceValidationError("span events must be mappings")
        _require_text("event name", event.get("name"))
        _require_int("event time_unix_nano", event.get("time_unix_nano"), minimum=0)
        if "attributes" in event and not isinstance(event["attributes"], Mapping):
            raise EvidenceValidationError("event attributes must be a mapping")
    status = data.get("status", {"code": "UNSET", "message": ""})
    if not isinstance(status, Mapping):
        raise EvidenceValidationError("span status must be a mapping")
    if status.get("code", "UNSET") not in SPAN_STATUS_CODES:
        raise EvidenceValidationError(f"status code must be one of {SPAN_STATUS_CODES}")
    if not isinstance(status.get("message", ""), str):
        raise EvidenceValidationError("status message must be a string")
    _require_text("service_name", data.get("service_name", DEFAULT_SERVICE_NAME))


def _coerce_exported_span(
    span: "Span | Mapping[str, Any]", scrubber: SecretScrubber
) -> dict[str, Any]:
    if isinstance(span, Span):
        raw: Any = span.to_dict()
    elif isinstance(span, Mapping):
        raw = dict(span)
    else:
        raise EvidenceValidationError("exporter accepts a Span or a span mapping")
    safe = scrubber.scrub(raw)
    if not isinstance(safe, dict):
        raise EvidenceValidationError("span must serialize to a JSON object")
    _validate_span_mapping(safe)
    return safe


class SpanExporter(ABC):
    """Tiny local exporter interface: receives scrubbed JSON span mappings."""

    @abstractmethod
    def export(self, span: "Span | Mapping[str, Any]") -> None:
        ...

    def export_batch(self, spans: Iterable["Span | Mapping[str, Any]"]) -> None:
        for span in spans:
            self.export(span)


class InMemorySpanExporter(SpanExporter):
    """Records scrubbed JSON spans in memory (the default local exporter)."""

    def __init__(self, *, scrubber: SecretScrubber | None = None) -> None:
        self._scrubber = scrubber if scrubber is not None else SecretScrubber()
        self._spans: list[dict[str, Any]] = []
        self._lock = threading.RLock()

    def export(self, span: "Span | Mapping[str, Any]") -> None:
        safe = _coerce_exported_span(span, self._scrubber)
        with self._lock:
            self._spans.append(safe)

    @property
    def spans(self) -> list[dict[str, Any]]:
        with self._lock:
            return [json.loads(canonical_json(item)) for item in self._spans]

    def clear(self) -> None:
        with self._lock:
            self._spans.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._spans)


class JsonlSpanExporter(SpanExporter):
    """Appends scrubbed JSON spans as local JSONL lines (no network)."""

    def __init__(
        self,
        path: str | os.PathLike[str],
        *,
        scrubber: SecretScrubber | None = None,
    ) -> None:
        if isinstance(path, os.PathLike):
            self.path = pathlib.Path(path)
        elif isinstance(path, str) and path.strip():
            self.path = pathlib.Path(path)
        else:
            raise EvidenceValidationError("path must be a non-empty filesystem path")
        self._scrubber = scrubber if scrubber is not None else SecretScrubber()
        self._lock = threading.RLock()

    def export(self, span: "Span | Mapping[str, Any]") -> None:
        safe = _coerce_exported_span(span, self._scrubber)
        line = canonical_json(safe)
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(line)
                    handle.write("\n")
            except OSError as exc:
                raise EvidencePersistenceError(
                    f"cannot write span JSONL {self.path}: {exc}"
                ) from exc


class NullSpanExporter(SpanExporter):
    """Drops spans (useful tests/disabled tracing)."""

    def export(self, span: "Span | Mapping[str, Any]") -> None:
        return None


class Tracer:
    """Deterministic local tracer producing OTel-compatible JSON spans."""

    def __init__(
        self,
        exporter: SpanExporter | None = None,
        *,
        service_name: str = DEFAULT_SERVICE_NAME,
        scrubber: SecretScrubber | None = None,
        clock: Callable[[], Any] | None = None,
    ) -> None:
        _require_text("service_name", service_name)
        self.service_name = service_name
        self.scrubber = scrubber if scrubber is not None else SecretScrubber()
        if clock is not None and not callable(clock):
            raise EvidenceValidationError("clock must be callable")
        self.clock: Callable[[], Any] = clock if clock is not None else time.time_ns
        if exporter is None:
            exporter = InMemorySpanExporter(scrubber=self.scrubber)
        if not callable(getattr(exporter, "export", None)):
            raise EvidenceValidationError("exporter must expose an export(span) method")
        self.exporter = exporter
        self._span_counter = 0
        self._trace_counter = 0
        self._counter_lock = threading.Lock()
        self._current: contextvars.ContextVar[tuple[Span, ...]] = contextvars.ContextVar(
            f"aihub_tracer_spans_{id(self)}", default=()
        )

    def _next_span_seq(self) -> int:
        with self._counter_lock:
            self._span_counter += 1
            return self._span_counter

    def _next_trace_seq(self) -> int:
        with self._counter_lock:
            self._trace_counter += 1
            return self._trace_counter

    def start_span(
        self,
        name: str,
        *,
        parent: TraceContext | Span | Mapping[str, Any] | None = None,
        kind: str = "internal",
        attributes: Mapping[str, Any] | None = None,
        seed: str | None = None,
        trace_state: str | None = None,
        trace_flags: str | None = None,
    ) -> Span:
        _require_text("span name", name)
        if kind not in SPAN_KINDS:
            raise EvidenceValidationError(f"kind must be one of {SPAN_KINDS}")
        if seed is not None:
            _require_text("seed", seed)
        if attributes is not None and not isinstance(attributes, Mapping):
            raise EvidenceValidationError("span attributes must be a mapping")
        resolved_parent: TraceContext | None
        if parent is None:
            current = self._current.get()
            resolved_parent = current[-1].context if current else None
        elif isinstance(parent, Span):
            resolved_parent = parent.context
        elif isinstance(parent, TraceContext):
            resolved_parent = parent
        elif isinstance(parent, Mapping):
            resolved_parent = TraceContext.from_dict(parent)
        else:
            raise TraceContextError(
                "parent must be a TraceContext, Span, mapping, or None"
            )
        span_seq = self._next_span_seq()
        if resolved_parent is None:
            if seed is not None:
                trace_id = deterministic_trace_id("aihub.root.trace", seed)
                span_id = deterministic_span_id(trace_id, "root", name, seed)
            else:
                trace_seq = self._next_trace_seq()
                trace_id = deterministic_trace_id(
                    "aihub.root.trace", self.service_name, trace_seq, name
                )
                span_id = deterministic_span_id(
                    trace_id, "root", name, span_seq
                )
            context = TraceContext(
                trace_id=trace_id,
                span_id=span_id,
                parent_span_id=None,
                trace_state="" if trace_state is None else trace_state,
                trace_flags="01" if trace_flags is None else trace_flags,
            )
        else:
            trace_id = resolved_parent.trace_id
            if seed is not None:
                span_id = deterministic_span_id(
                    trace_id, resolved_parent.span_id, name, seed
                )
            else:
                span_id = deterministic_span_id(
                    trace_id, resolved_parent.span_id, name, span_seq
                )
            context = TraceContext(
                trace_id=trace_id,
                span_id=span_id,
                parent_span_id=resolved_parent.span_id,
                trace_state=(
                    resolved_parent.trace_state if trace_state is None else trace_state
                ),
                trace_flags=(
                    resolved_parent.trace_flags if trace_flags is None else trace_flags
                ),
            )
        return Span(
            name,
            context,
            kind=kind,
            start_time_unix_nano=_read_clock_ns(self.clock),
            service_name=self.service_name,
            scrubber=self.scrubber,
            clock=self.clock,
            tracer=self,
            attributes=attributes,
        )

    def start_as_current_span(self, name: str, **kwargs: Any) -> Span:
        """Return a Span; use it as a context manager to make it current."""
        return self.start_span(name, **kwargs)

    def current_span(self) -> Span | None:
        current = self._current.get()
        return current[-1] if current else None

    def current_context(self) -> TraceContext | None:
        span = self.current_span()
        return span.context if span is not None else None

    def _push_span(self, span: Span) -> contextvars.Token:
        current = self._current.get()
        return self._current.set(current + (span,))

    def _pop_span(self, token: contextvars.Token) -> None:
        self._current.reset(token)

    def _on_span_end(self, span: Span) -> None:
        if span._exported:
            return
        span._exported = True
        self.exporter.export(span.to_dict())

    @property
    def spans(self) -> list[dict[str, Any]]:
        recorded = getattr(self.exporter, "spans", None)
        if recorded is None:
            raise EvidenceValidationError("exporter does not expose recorded spans")
        return list(recorded)


# ---------------------------------------------------------------------------
# Evidence entries and sink
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EvidenceEntry:
    """One immutable appended evidence entry; payload is stored as canonical JSON."""

    envelope_version: str
    sequence: int
    kind: str
    key: tuple[str | int, ...]
    payload_json: str
    fingerprint: str
    trace: TraceContext | None = None

    @property
    def payload(self) -> dict[str, Any]:
        return json.loads(self.payload_json)

    @property
    def trace_id(self) -> str | None:
        return self.trace.trace_id if self.trace is not None else None

    @property
    def span_id(self) -> str | None:
        return self.trace.span_id if self.trace is not None else None

    @property
    def parent_span_id(self) -> str | None:
        return self.trace.parent_span_id if self.trace is not None else None

    @property
    def trace_state(self) -> str | None:
        return self.trace.trace_state if self.trace is not None else None

    def to_dict(self) -> dict[str, Any]:
        trace = self.trace
        return {
            "envelope_version": self.envelope_version,
            "sequence": self.sequence,
            "kind": self.kind,
            "key": list(self.key),
            "payload": self.payload,
            "fingerprint": self.fingerprint,
            "trace_id": trace.trace_id if trace is not None else None,
            "span_id": trace.span_id if trace is not None else None,
            "parent_span_id": trace.parent_span_id if trace is not None else None,
            "trace_state": trace.trace_state if trace is not None else None,
            "trace_flags": trace.trace_flags if trace is not None else None,
        }


@dataclass(frozen=True)
class AppendResult:
    """Outcome of one append attempt (``appended=False`` is an idempotent duplicate)."""

    entry: EvidenceEntry
    appended: bool

    @property
    def duplicate(self) -> bool:
        return not self.appended

    @property
    def sequence(self) -> int:
        return self.entry.sequence


@dataclass(frozen=True)
class EventCursor:
    """Per-run event ingest cursor; ``last_seq == -1`` means no events ingested."""

    run_id: str
    last_seq: int = -1

    def __post_init__(self) -> None:
        _require_text("run_id", self.run_id)
        if (
            isinstance(self.last_seq, bool)
            or not isinstance(self.last_seq, int)
            or self.last_seq < -1
        ):
            raise EvidenceValidationError("last_seq must be an integer >= -1")

    @property
    def next_seq(self) -> int:
        return self.last_seq + 1

    @property
    def has_events(self) -> bool:
        return self.last_seq >= 0


def _validate_key(key: Any) -> tuple[str | int, ...]:
    if isinstance(key, str):
        parts: tuple[Any, ...] = (key,)
    elif isinstance(key, (tuple, list)):
        parts = tuple(key)
    else:
        raise EvidenceValidationError(
            "dedupe key must be a string or a tuple/list of strings/integers"
        )
    if not parts:
        raise EvidenceValidationError("dedupe key must not be empty")
    for part in parts:
        if isinstance(part, bool) or not isinstance(part, (str, int)):
            raise EvidenceValidationError("dedupe key parts must be strings or integers")
        if isinstance(part, str) and not part.strip():
            raise EvidenceValidationError("dedupe key string parts must be non-empty")
    return parts


def _entry_fingerprint(
    kind: str, key: tuple[str | int, ...], payload: Mapping[str, Any]
) -> str:
    return compute_fingerprint(
        {
            "envelope_version": EVIDENCE_ENVELOPE_VERSION,
            "kind": kind,
            "key": list(key),
            "payload": payload,
        }
    )


def _coerce_trace_context(
    trace: TraceContext | Span | Mapping[str, Any] | None,
) -> TraceContext | None:
    if trace is None:
        return None
    if isinstance(trace, TraceContext):
        return trace
    if isinstance(trace, Span):
        return trace.context
    if isinstance(trace, Mapping):
        return TraceContext.from_dict(trace)
    raise EvidenceValidationError(
        "trace must be a TraceContext, Span, mapping, or None"
    )


_ENVELOPE_RESERVED_FIELDS = (
    "task_id",
    "harness_id",
    "idempotency_key",
    "lease_id",
    "fencing_token",
    "attempt",
    "run_id",
)


def _build_envelope(
    *,
    metadata: Mapping[str, Any] | None = None,
    task_id: str | None = None,
    harness_id: str | None = None,
    idempotency_key: str | None = None,
    lease_id: str | None = None,
    fencing_token: int | None = None,
    attempt: int | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    envelope: dict[str, Any] = {}
    if metadata is not None:
        if not isinstance(metadata, Mapping):
            raise EvidenceValidationError("metadata must be a mapping")
        for key, value in metadata.items():
            if not isinstance(key, str) or not key.strip():
                raise EvidenceValidationError("metadata keys must be non-empty strings")
            if key in _ENVELOPE_RESERVED_FIELDS:
                raise EvidenceValidationError(
                    f"metadata must not override reserved envelope field {key!r}"
                )
            envelope[key] = value
    for field_name, value in (
        ("task_id", task_id),
        ("harness_id", harness_id),
        ("idempotency_key", idempotency_key),
        ("lease_id", lease_id),
        ("run_id", run_id),
    ):
        if value is not None:
            envelope[field_name] = _require_text(field_name, value)
    if fencing_token is not None:
        envelope["fencing_token"] = _require_int(
            "fencing_token", fencing_token, minimum=1
        )
    if attempt is not None:
        envelope["attempt"] = _require_int("attempt", attempt, minimum=0)
    return envelope


def _attach_envelope(
    payload: dict[str, Any], envelope: Mapping[str, Any]
) -> dict[str, Any]:
    if envelope:
        payload["envelope"] = dict(envelope)
    return payload


def _strip_envelope(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if key != "envelope"}


_RUN_EVENT_FIELDS = ("run_id", "seq", "kind", "payload")
_HARNESS_RESULT_FIELDS = (
    "task_id",
    "run_id",
    "status",
    "output",
    "artifacts",
    "error",
)


def _normalize_run_event(event: Any) -> dict[str, Any]:
    if isinstance(event, Mapping):
        for key in event:
            if not isinstance(key, str):
                raise EvidenceValidationError("RunEvent mapping keys must be strings")
        unknown = sorted(set(event) - set(_RUN_EVENT_FIELDS))
        if unknown:
            raise EvidenceValidationError(
                f"RunEvent mapping has unknown field(s): {unknown}"
            )
        run_id = event.get("run_id", _MISSING)
        seq = event.get("seq", _MISSING)
        kind = event.get("kind", _MISSING)
        payload = event.get("payload", {})
    else:
        if isinstance(event, (str, bytes, int, float, bool)) or event is None:
            raise EvidenceValidationError("RunEvent must be an object or mapping")
        run_id = getattr(event, "run_id", _MISSING)
        seq = getattr(event, "seq", _MISSING)
        kind = getattr(event, "kind", _MISSING)
        payload = getattr(event, "payload", {})
    for field_name, value in (("run_id", run_id), ("seq", seq), ("kind", kind)):
        if value is _MISSING:
            raise EvidenceValidationError(
                f"RunEvent is missing required field {field_name!r}"
            )
    _require_text("run_id", run_id)
    _require_int("seq", seq, minimum=0)
    if kind not in RUN_EVENT_KINDS:
        raise EvidenceValidationError(
            f"RunEvent kind must be one of {RUN_EVENT_KINDS}; got {kind!r}"
        )
    if not isinstance(payload, Mapping):
        raise EvidenceValidationError("RunEvent payload must be a mapping")
    return {"run_id": run_id, "seq": seq, "kind": kind, "payload": payload}


def _normalize_harness_result(result: Any) -> dict[str, Any]:
    if isinstance(result, Mapping):
        for key in result:
            if not isinstance(key, str):
                raise EvidenceValidationError("HarnessResult mapping keys must be strings")
        unknown = sorted(set(result) - set(_HARNESS_RESULT_FIELDS))
        if unknown:
            raise EvidenceValidationError(
                f"HarnessResult mapping has unknown field(s): {unknown}"
            )
        task_id = result.get("task_id", _MISSING)
        run_id = result.get("run_id", _MISSING)
        status = result.get("status", _MISSING)
        output = result.get("output", {})
        artifacts = result.get("artifacts", ())
        error = result.get("error")
    else:
        if isinstance(result, (str, bytes, int, float, bool)) or result is None:
            raise EvidenceValidationError("HarnessResult must be an object or mapping")
        task_id = getattr(result, "task_id", _MISSING)
        run_id = getattr(result, "run_id", _MISSING)
        status = getattr(result, "status", _MISSING)
        output = getattr(result, "output", {})
        artifacts = getattr(result, "artifacts", ())
        error = getattr(result, "error", None)
    for field_name, value in (
        ("task_id", task_id),
        ("run_id", run_id),
        ("status", status),
    ):
        if value is _MISSING:
            raise EvidenceValidationError(
                f"HarnessResult is missing required field {field_name!r}"
            )
    _require_text("task_id", task_id)
    _require_text("run_id", run_id)
    if status not in HARNESS_RESULT_STATUSES:
        raise EvidenceValidationError(
            f"HarnessResult status must be one of {HARNESS_RESULT_STATUSES}; got {status!r}"
        )
    if not isinstance(output, Mapping):
        raise EvidenceValidationError("HarnessResult output must be a mapping")
    if isinstance(artifacts, (str, bytes)) or not isinstance(artifacts, (list, tuple)):
        raise EvidenceValidationError(
            "HarnessResult artifacts must be a list or tuple of strings"
        )
    artifact_list: list[str] = []
    for artifact in artifacts:
        _require_text("artifact", artifact)
        artifact_list.append(artifact)
    if error is not None and not isinstance(error, str):
        raise EvidenceValidationError("HarnessResult error must be a string or None")
    return {
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "output": output,
        "artifacts": artifact_list,
        "error": error,
    }


def _infer_mapping_kind(mapping: Mapping[str, Any]) -> str:
    keys = set(mapping)
    if "decision_id" in keys:
        return "schedule_decision"
    if "evidence_id" in keys:
        return "plan_evidence"
    if "approval_id" in keys:
        return "approval_event"
    if "lease_id" in keys:
        return "resource_lease"
    if "ledger_id" in keys:
        return "budget_ledger"
    if {"run_id", "seq", "kind"} <= keys:
        return "run_event"
    if {"task_id", "run_id", "status"} <= keys:
        return "harness_result"
    raise EvidenceValidationError("cannot infer evidence kind from mapping")


def _load_schema_record(cls: type, mapping: Mapping[str, Any], label: str) -> Any:
    try:
        return cls.from_dict(mapping)
    except SchemaError as exc:
        raise EvidenceValidationError(f"invalid {label}: {exc}") from exc


def _looks_like_run_event(record: Any) -> bool:
    return all(
        hasattr(record, field_name)
        for field_name in ("run_id", "seq", "kind", "payload")
    ) and not hasattr(record, "status")


def _looks_like_harness_result(record: Any) -> bool:
    return all(
        hasattr(record, field_name)
        for field_name in ("task_id", "run_id", "status", "output")
    )


def _schedule_decision_key(decision: ScheduleDecision) -> tuple[str | int, ...]:
    return (
        "schedule_decision",
        decision.decision_id,
        decision.policy_version,
        decision.estimator_version,
    )


def _plan_evidence_key(evidence: PlanEvidence) -> tuple[str | int, ...]:
    return (
        "plan_evidence",
        evidence.evidence_id,
        evidence.plan_id,
        evidence.plan_version,
        evidence.replan_round,
        evidence.policy_version,
        evidence.estimator_version,
    )


def _run_event_key(run_id: str, seq: int) -> tuple[str | int, ...]:
    return ("run_event", run_id, seq)


def _harness_result_key(task_id: str, run_id: str) -> tuple[str | int, ...]:
    return ("harness_result", task_id, run_id)


def _lease_key(lease: ResourceLease) -> tuple[str | int, ...]:
    return ("resource_lease", lease.lease_id)


def _approval_key(event: ApprovalEvent) -> tuple[str | int, ...]:
    return ("approval_event", event.approval_id, event.seq)


def _time_key(value: float | None) -> str:
    if value is None:
        return "none"
    return canonical_json(float(value))


def _ledger_key(
    ledger: BudgetLedger, attempt: int | None, run_id: str | None
) -> tuple[str | int, ...]:
    if attempt is not None or run_id is not None:
        return (
            "budget_ledger",
            ledger.task_id,
            ledger.ledger_id,
            "settlement",
            attempt if attempt is not None else "attempt:none",
            run_id if run_id is not None else "run:none",
        )
    return (
        "budget_ledger",
        ledger.task_id,
        ledger.ledger_id,
        "snapshot",
        _time_key(ledger.updated_at_unix_s),
    )


def _evaluation_key(
    task_id: str, run_id: str, evaluator_version: str
) -> tuple[str | int, ...]:
    return ("evaluation", task_id, run_id, evaluator_version)


class EvidenceSink:
    """Append-only, deduplicated evidence store with optional local JSONL persistence."""

    def __init__(
        self,
        path: str | os.PathLike[str] | None = None,
        *,
        scrubber: SecretScrubber | None = None,
        strict_approval_chain: bool = True,
        strict_lease_fencing: bool = True,
    ) -> None:
        if not isinstance(strict_approval_chain, bool):
            raise EvidenceValidationError("strict_approval_chain must be a bool")
        if not isinstance(strict_lease_fencing, bool):
            raise EvidenceValidationError("strict_lease_fencing must be a bool")
        self._strict_approval_chain = strict_approval_chain
        self._strict_lease_fencing = strict_lease_fencing
        self._scrubber = scrubber if scrubber is not None else SecretScrubber()
        self._lock = threading.RLock()
        self._entries: list[EvidenceEntry] = []
        self._by_key: dict[tuple[str | int, ...], EvidenceEntry] = {}
        self._cursors: dict[str, int] = {}
        self._lease_tokens: dict[str, tuple[int, str]] = {}
        self._approval_tails: dict[str, ApprovalEvent] = {}
        self._path: pathlib.Path | None
        if path is None:
            self._path = None
        elif isinstance(path, os.PathLike):
            self._path = pathlib.Path(path)
        elif isinstance(path, str) and path.strip():
            self._path = pathlib.Path(path)
        else:
            raise EvidenceValidationError("path must be a non-empty filesystem path or None")
        if self._path is not None:
            self._load_file()

    @property
    def path(self) -> pathlib.Path | None:
        return self._path

    @property
    def entry_count(self) -> int:
        with self._lock:
            return len(self._entries)

    @property
    def entries(self) -> tuple[EvidenceEntry, ...]:
        with self._lock:
            return tuple(self._entries)

    def __len__(self) -> int:
        return self.entry_count

    def get_entry(self, key: tuple[str | int, ...] | str) -> EvidenceEntry | None:
        key_tuple = _validate_key(key)
        with self._lock:
            return self._by_key.get(key_tuple)

    def contains(self, key: tuple[str | int, ...] | str) -> bool:
        return self.get_entry(key) is not None

    # -- low level append -------------------------------------------------

    def _store_locked(
        self,
        kind: str,
        key: Any,
        payload: Mapping[str, Any],
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        *,
        precheck: Callable[[], None] | None = None,
        after_store: Callable[[], None] | None = None,
    ) -> AppendResult:
        if kind not in EVIDENCE_KINDS:
            raise EvidenceValidationError(f"unknown evidence kind {kind!r}")
        key_tuple = _validate_key(key)
        trace_context = _coerce_trace_context(trace)
        if not isinstance(payload, Mapping):
            raise EvidenceValidationError("evidence payload must be a mapping")
        safe_payload = self._scrubber.scrub(payload)
        if not isinstance(safe_payload, dict):
            raise EvidenceValidationError("evidence payload must serialize to a JSON object")
        try:
            payload_json = canonical_json(safe_payload)
        except SchemaError as exc:
            raise EvidenceValidationError(
                f"evidence payload must be JSON-serializable: {exc}"
            ) from exc
        stored_payload = json.loads(payload_json)
        fingerprint = _entry_fingerprint(kind, key_tuple, stored_payload)
        existing = self._by_key.get(key_tuple)
        if existing is not None:
            if existing.fingerprint != fingerprint:
                raise DuplicateEvidenceConflict(
                    f"evidence key {key_tuple!r} already exists with different content"
                )
            return AppendResult(entry=existing, appended=False)
        if precheck is not None:
            precheck()
        sequence = len(self._entries) + 1
        entry = EvidenceEntry(
            envelope_version=EVIDENCE_ENVELOPE_VERSION,
            sequence=sequence,
            kind=kind,
            key=key_tuple,
            payload_json=payload_json,
            fingerprint=fingerprint,
            trace=trace_context,
        )
        if self._path is not None:
            self._append_entry_to_file(entry)
        self._entries.append(entry)
        self._by_key[key_tuple] = entry
        if after_store is not None:
            after_store()
        return AppendResult(entry=entry, appended=True)

    # -- record appenders --------------------------------------------------

    def append_schedule_decision(
        self,
        decision: ScheduleDecision,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        if not isinstance(decision, ScheduleDecision):
            raise EvidenceValidationError(
                "append_schedule_decision requires a ScheduleDecision"
            )
        with self._lock:
            envelope = _build_envelope(metadata=metadata)
            payload = _attach_envelope(decision.to_dict(), envelope)
            key = (
                dedupe_key
                if dedupe_key is not None
                else _schedule_decision_key(decision)
            )
            return self._store_locked("schedule_decision", key, payload, trace)

    def append_plan_evidence(
        self,
        evidence: PlanEvidence,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        if not isinstance(evidence, PlanEvidence):
            raise EvidenceValidationError(
                "append_plan_evidence requires a PlanEvidence"
            )
        with self._lock:
            envelope = _build_envelope(metadata=metadata)
            payload = _attach_envelope(evidence.to_dict(), envelope)
            key = (
                dedupe_key
                if dedupe_key is not None
                else _plan_evidence_key(evidence)
            )
            return self._store_locked("plan_evidence", key, payload, trace)

    def append_budget_ledger(
        self,
        ledger: BudgetLedger,
        *,
        attempt: int | None = None,
        run_id: str | None = None,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        if not isinstance(ledger, BudgetLedger):
            raise EvidenceValidationError("append_budget_ledger requires a BudgetLedger")
        if attempt is not None:
            _require_int("attempt", attempt, minimum=0)
        if run_id is not None:
            _require_text("run_id", run_id)
        with self._lock:
            envelope = _build_envelope(
                metadata=metadata, attempt=attempt, run_id=run_id
            )
            payload = _attach_envelope(ledger.to_dict(), envelope)
            key = (
                dedupe_key
                if dedupe_key is not None
                else _ledger_key(ledger, attempt, run_id)
            )
            return self._store_locked("budget_ledger", key, payload, trace)

    def append_lease(
        self,
        lease: ResourceLease,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        if not isinstance(lease, ResourceLease):
            raise EvidenceValidationError("append_lease requires a ResourceLease")
        with self._lock:
            envelope = _build_envelope(metadata=metadata)
            payload = _attach_envelope(lease.to_dict(), envelope)
            key = dedupe_key if dedupe_key is not None else _lease_key(lease)
            return self._store_locked(
                "resource_lease",
                key,
                payload,
                trace,
                precheck=lambda: self._check_lease_locked(lease),
                after_store=lambda: self._remember_lease_locked(lease),
            )

    def append_approval_event(
        self,
        event: ApprovalEvent,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        if not isinstance(event, ApprovalEvent):
            raise EvidenceValidationError(
                "append_approval_event requires an ApprovalEvent"
            )
        with self._lock:
            envelope = _build_envelope(metadata=metadata)
            payload = _attach_envelope(event.to_dict(), envelope)
            key = dedupe_key if dedupe_key is not None else _approval_key(event)
            return self._store_locked(
                "approval_event",
                key,
                payload,
                trace,
                precheck=lambda: self._check_approval_locked(event),
                after_store=lambda: self._remember_approval_locked(event),
            )

    def _append_run_event_locked(
        self,
        event: Any,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        envelope: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        normalized = _normalize_run_event(event)
        run_id = normalized["run_id"]
        seq = normalized["seq"]
        payload: dict[str, Any] = {
            "run_id": run_id,
            "seq": seq,
            "kind": normalized["kind"],
            "payload": normalized["payload"],
        }
        if envelope:
            payload["envelope"] = dict(envelope)
        key = dedupe_key if dedupe_key is not None else _run_event_key(run_id, seq)

        def precheck() -> None:
            last = self._cursors.get(run_id, -1)
            if seq > last + 1:
                raise EventGapError(
                    f"run {run_id!r}: event seq {seq} leaves a gap after last_seq {last}"
                )
            if seq <= last:
                raise NonMonotonicEventError(
                    f"run {run_id!r}: event seq {seq} is not monotonic after last_seq {last}"
                )

        def after_store() -> None:
            self._cursors[run_id] = seq

        return self._store_locked(
            "run_event",
            key,
            payload,
            trace,
            precheck=precheck,
            after_store=after_store,
        )

    def append_run_event(
        self,
        event: Any,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        task_id: str | None = None,
        harness_id: str | None = None,
        idempotency_key: str | None = None,
        lease_id: str | None = None,
        fencing_token: int | None = None,
        attempt: int | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        with self._lock:
            envelope = _build_envelope(
                metadata=metadata,
                task_id=task_id,
                harness_id=harness_id,
                idempotency_key=idempotency_key,
                lease_id=lease_id,
                fencing_token=fencing_token,
                attempt=attempt,
            )
            return self._append_run_event_locked(
                event, trace=trace, envelope=envelope, dedupe_key=dedupe_key
            )

    ingest_event = append_run_event

    def ingest_events(
        self,
        events: Iterable[Any],
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        task_id: str | None = None,
        harness_id: str | None = None,
        idempotency_key: str | None = None,
        lease_id: str | None = None,
        fencing_token: int | None = None,
        attempt: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> list[AppendResult]:
        if isinstance(events, (str, bytes, Mapping)):
            raise EvidenceValidationError(
                "events must be an iterable of RunEvent records"
            )
        with self._lock:
            envelope = _build_envelope(
                metadata=metadata,
                task_id=task_id,
                harness_id=harness_id,
                idempotency_key=idempotency_key,
                lease_id=lease_id,
                fencing_token=fencing_token,
                attempt=attempt,
            )
            plans: list[dict[str, Any]] = []
            shadow_cursors = dict(self._cursors)
            shadow_fingerprints = {
                key: entry.fingerprint for key, entry in self._by_key.items()
            }
            for event in events:
                normalized = _normalize_run_event(event)
                run_id = normalized["run_id"]
                seq = normalized["seq"]
                payload: dict[str, Any] = {
                    "run_id": run_id,
                    "seq": seq,
                    "kind": normalized["kind"],
                    "payload": normalized["payload"],
                }
                if envelope:
                    payload["envelope"] = dict(envelope)
                key = _validate_key(_run_event_key(run_id, seq))
                safe_payload = self._scrubber.scrub(payload)
                if not isinstance(safe_payload, dict):
                    raise EvidenceValidationError(
                        "run event payload must serialize to a JSON object"
                    )
                try:
                    payload_json = canonical_json(safe_payload)
                except SchemaError as exc:
                    raise EvidenceValidationError(
                        f"run event payload must be JSON-serializable: {exc}"
                    ) from exc
                stored_payload = json.loads(payload_json)
                fingerprint = _entry_fingerprint("run_event", key, stored_payload)
                existing_fingerprint = shadow_fingerprints.get(key)
                if existing_fingerprint is not None:
                    if existing_fingerprint != fingerprint:
                        raise DuplicateEvidenceConflict(
                            f"evidence key {key!r} already exists with different content"
                        )
                    plans.append(normalized)
                    continue
                last = shadow_cursors.get(run_id, -1)
                if seq > last + 1:
                    raise EventGapError(
                        f"run {run_id!r}: event seq {seq} leaves a gap after last_seq {last}"
                    )
                if seq <= last:
                    raise NonMonotonicEventError(
                        f"run {run_id!r}: event seq {seq} is not monotonic after last_seq {last}"
                    )
                shadow_cursors[run_id] = seq
                shadow_fingerprints[key] = fingerprint
                plans.append(normalized)
            results: list[AppendResult] = []
            for normalized_event in plans:
                results.append(
                    self._append_run_event_locked(
                        normalized_event, trace=trace, envelope=envelope
                    )
                )
            return results

    def append_harness_result(
        self,
        result: Any,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        harness_id: str | None = None,
        idempotency_key: str | None = None,
        lease_id: str | None = None,
        fencing_token: int | None = None,
        attempt: int | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        normalized = _normalize_harness_result(result)
        with self._lock:
            envelope = _build_envelope(
                metadata=metadata,
                harness_id=harness_id,
                idempotency_key=idempotency_key,
                lease_id=lease_id,
                fencing_token=fencing_token,
                attempt=attempt,
            )
            payload = _attach_envelope(dict(normalized), envelope)
            key = (
                dedupe_key
                if dedupe_key is not None
                else _harness_result_key(normalized["task_id"], normalized["run_id"])
            )
            return self._store_locked("harness_result", key, payload, trace)

    def append_evaluation(
        self,
        task_id: str,
        *,
        run_id: str,
        evaluator_version: str,
        verdict: str,
        criteria: Iterable[Any] | None = None,
        details: Mapping[str, Any] | None = None,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
    ) -> AppendResult:
        _require_text("task_id", task_id)
        _require_text("run_id", run_id)
        _require_text("evaluator_version", evaluator_version)
        _require_text("verdict", verdict)
        if criteria is None:
            criteria_list: list[Any] = []
        elif isinstance(criteria, (str, bytes, Mapping)):
            raise EvidenceValidationError("criteria must be an iterable of criteria records")
        else:
            criteria_list = list(criteria)
        if details is not None and not isinstance(details, Mapping):
            raise EvidenceValidationError("details must be a mapping")
        with self._lock:
            envelope = _build_envelope(metadata=metadata)
            payload = {
                "task_id": task_id,
                "run_id": run_id,
                "evaluator_version": evaluator_version,
                "verdict": verdict,
                "criteria": criteria_list,
                "details": dict(details) if details is not None else {},
            }
            _attach_envelope(payload, envelope)
            key = (
                dedupe_key
                if dedupe_key is not None
                else _evaluation_key(task_id, run_id, evaluator_version)
            )
            return self._store_locked("evaluation", key, payload, trace)

    def append(
        self,
        record: Any,
        *,
        trace: TraceContext | Span | Mapping[str, Any] | None = None,
        dedupe_key: tuple[str | int, ...] | str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AppendResult:
        if isinstance(record, ScheduleDecision):
            return self.append_schedule_decision(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if isinstance(record, PlanEvidence):
            return self.append_plan_evidence(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if isinstance(record, BudgetLedger):
            return self.append_budget_ledger(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if isinstance(record, ResourceLease):
            return self.append_lease(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if isinstance(record, ApprovalEvent):
            return self.append_approval_event(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if isinstance(record, Mapping):
            kind = _infer_mapping_kind(record)
            if kind == "schedule_decision":
                return self.append_schedule_decision(
                    _load_schema_record(ScheduleDecision, record, "ScheduleDecision"),
                    trace=trace,
                    metadata=metadata,
                    dedupe_key=dedupe_key,
                )
            if kind == "plan_evidence":
                return self.append_plan_evidence(
                    _load_schema_record(PlanEvidence, record, "PlanEvidence"),
                    trace=trace,
                    metadata=metadata,
                    dedupe_key=dedupe_key,
                )
            if kind == "budget_ledger":
                return self.append_budget_ledger(
                    _load_schema_record(BudgetLedger, record, "BudgetLedger"),
                    trace=trace,
                    metadata=metadata,
                    dedupe_key=dedupe_key,
                )
            if kind == "resource_lease":
                return self.append_lease(
                    _load_schema_record(ResourceLease, record, "ResourceLease"),
                    trace=trace,
                    metadata=metadata,
                    dedupe_key=dedupe_key,
                )
            if kind == "approval_event":
                return self.append_approval_event(
                    _load_schema_record(ApprovalEvent, record, "ApprovalEvent"),
                    trace=trace,
                    metadata=metadata,
                    dedupe_key=dedupe_key,
                )
            if kind == "run_event":
                return self.append_run_event(
                    record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
                )
            if kind == "harness_result":
                return self.append_harness_result(
                    record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
                )
            raise EvidenceValidationError(
                f"unsupported inferred evidence kind {kind!r}"
            )
        if _looks_like_run_event(record):
            return self.append_run_event(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        if _looks_like_harness_result(record):
            return self.append_harness_result(
                record, trace=trace, metadata=metadata, dedupe_key=dedupe_key
            )
        raise EvidenceValidationError(
            f"unsupported evidence record type: {type(record).__name__}"
        )

    # -- state validation helpers -----------------------------------------

    def _check_lease_locked(self, lease: ResourceLease) -> None:
        if not self._strict_lease_fencing:
            return
        state = self._lease_tokens.get(lease.resource_id)
        if state is not None and lease.fencing_token <= state[0]:
            raise LeaseFencingError(
                f"lease {lease.lease_id!r} reuses stale fencing_token "
                f"{lease.fencing_token} for resource {lease.resource_id!r} "
                f"(last {state[0]})"
            )

    def _remember_lease_locked(self, lease: ResourceLease) -> None:
        previous = self._lease_tokens.get(lease.resource_id)
        if previous is None or lease.fencing_token > previous[0]:
            self._lease_tokens[lease.resource_id] = (
                lease.fencing_token,
                lease.lease_id,
            )

    def _check_approval_locked(self, event: ApprovalEvent) -> None:
        if not self._strict_approval_chain:
            return
        tail = self._approval_tails.get(event.approval_id)
        if tail is None:
            if event.seq != 0:
                raise ApprovalAuditError(
                    f"approval {event.approval_id!r} must start at seq 0; got {event.seq}"
                )
            if event.previous_event_fingerprint is not None:
                raise ApprovalAuditError(
                    "the first approval event must not reference a previous fingerprint"
                )
            return
        if event.task_id != tail.task_id:
            raise ApprovalAuditError(
                "approval event task_id must match the predecessor event"
            )
        if event.seq <= tail.seq:
            raise ApprovalAuditError(
                f"approval {event.approval_id!r}: seq {event.seq} is not monotonic "
                f"after last_seq {tail.seq}"
            )
        if event.seq > tail.seq + 1:
            raise ApprovalAuditError(
                f"approval {event.approval_id!r}: seq {event.seq} leaves a gap "
                f"after last_seq {tail.seq}"
            )
        event.follows(tail)

    def _remember_approval_locked(self, event: ApprovalEvent) -> None:
        tail = self._approval_tails.get(event.approval_id)
        if tail is None or event.seq > tail.seq:
            self._approval_tails[event.approval_id] = event

    # -- cursors, lookups and reading -------------------------------------

    def cursor(self, run_id: str) -> EventCursor:
        _require_text("run_id", run_id)
        with self._lock:
            last = self._cursors.get(run_id)
            return EventCursor(
                run_id=run_id, last_seq=last if last is not None else -1
            )

    def last_seq(self, run_id: str) -> int | None:
        _require_text("run_id", run_id)
        with self._lock:
            return self._cursors.get(run_id)

    def cursors(self) -> dict[str, int]:
        with self._lock:
            return {run_id: self._cursors[run_id] for run_id in sorted(self._cursors)}

    def last_fencing_token(self, resource_id: str) -> int | None:
        _require_text("resource_id", resource_id)
        with self._lock:
            state = self._lease_tokens.get(resource_id)
            return state[0] if state is not None else None

    def approval_tail(self, approval_id: str) -> ApprovalEvent | None:
        _require_text("approval_id", approval_id)
        with self._lock:
            return self._approval_tails.get(approval_id)

    def read_run_events(
        self, run_id: str, *, after_seq: int = -1
    ) -> tuple[dict[str, Any], ...]:
        _require_text("run_id", run_id)
        _require_int("after_seq", after_seq, minimum=-1)
        with self._lock:
            found: list[dict[str, Any]] = []
            for entry in self._entries:
                if entry.kind != "run_event":
                    continue
                payload = entry.payload
                if payload.get("run_id") == run_id and payload.get("seq", -1) > after_seq:
                    found.append(payload)
            return tuple(found)

    # -- deterministic export ---------------------------------------------

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            entries = [entry.to_dict() for entry in self._entries]
            cursors = {
                run_id: self._cursors[run_id] for run_id in sorted(self._cursors)
            }
        return {
            "envelope_version": EVIDENCE_ENVELOPE_VERSION,
            "entry_count": len(entries),
            "entries": entries,
            "cursors": cursors,
        }

    def to_dict(self) -> dict[str, Any]:
        return self.snapshot()

    def export_entries(self) -> list[dict[str, Any]]:
        with self._lock:
            return [entry.to_dict() for entry in self._entries]

    def export(self) -> list[dict[str, Any]]:
        return self.export_entries()

    def export_json(self) -> str:
        return canonical_json(self.snapshot())

    def export_jsonl(self) -> str:
        with self._lock:
            return "".join(
                canonical_json(entry.to_dict()) + "\n" for entry in self._entries
            )

    # -- optional local JSONL persistence ---------------------------------

    def _append_entry_to_file(self, entry: EvidenceEntry) -> None:
        path = self._path
        if path is None:
            return
        line = canonical_json(entry.to_dict())
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line)
                handle.write("\n")
        except OSError as exc:
            raise EvidencePersistenceError(
                f"cannot append evidence file {path}: {exc}"
            ) from exc

    def _load_file(self) -> None:
        path = self._path
        if path is None:
            return
        try:
            if not path.exists():
                return
            if not path.is_file():
                raise EvidencePersistenceError(
                    f"evidence path is not a regular file: {path}"
                )
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise EvidencePersistenceError(
                f"cannot read evidence file {path}: {exc}"
            ) from exc
        for line_number, raw_line in enumerate(text.splitlines(), start=1):
            if not raw_line.strip():
                continue
            try:
                data = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise EvidencePersistenceError(
                    f"{path}:{line_number}: invalid JSON: {exc}"
                ) from exc
            entry = self._entry_from_stored(path, line_number, data)
            self._register_loaded_entry(path, line_number, entry)

    def _entry_from_stored(
        self, path: pathlib.Path, line_number: int, data: Any
    ) -> EvidenceEntry:
        if not isinstance(data, Mapping):
            raise EvidencePersistenceError(
                f"{path}:{line_number}: evidence line must be a JSON object"
            )
        allowed = {
            "envelope_version",
            "sequence",
            "kind",
            "key",
            "payload",
            "fingerprint",
            "trace_id",
            "span_id",
            "parent_span_id",
            "trace_state",
            "trace_flags",
        }
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: unknown field(s): {unknown}"
            )
        required = (
            "envelope_version",
            "sequence",
            "kind",
            "key",
            "payload",
            "fingerprint",
        )
        missing = [name for name in required if name not in data]
        if missing:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: missing field(s): {missing}"
            )
        if data["envelope_version"] != EVIDENCE_ENVELOPE_VERSION:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: unsupported envelope_version "
                f"{data['envelope_version']!r}"
            )
        expected_sequence = len(self._entries) + 1
        sequence = data["sequence"]
        if (
            isinstance(sequence, bool)
            or not isinstance(sequence, int)
            or sequence != expected_sequence
        ):
            raise EvidencePersistenceError(
                f"{path}:{line_number}: sequence must be {expected_sequence}"
            )
        kind = data["kind"]
        if kind not in EVIDENCE_KINDS:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: unknown evidence kind {kind!r}"
            )
        try:
            key = _validate_key(data["key"])
        except EvidenceError as exc:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: invalid key: {exc}"
            ) from exc
        payload = data["payload"]
        if not isinstance(payload, Mapping):
            raise EvidencePersistenceError(
                f"{path}:{line_number}: payload must be a JSON object"
            )
        try:
            safe_payload = self._scrubber.scrub(payload)
        except EvidenceError as exc:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: payload is not JSON-serializable: {exc}"
            ) from exc
        if not isinstance(safe_payload, dict):
            raise EvidencePersistenceError(
                f"{path}:{line_number}: payload must be a JSON object"
            )
        if safe_payload != dict(payload):
            raise EvidencePersistenceError(
                f"{path}:{line_number}: stored payload contains unredacted secret-like values"
            )
        try:
            payload_json = canonical_json(safe_payload)
        except SchemaError as exc:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: payload is not JSON-serializable: {exc}"
            ) from exc
        stored_payload = json.loads(payload_json)
        fingerprint = _entry_fingerprint(kind, key, stored_payload)
        if data["fingerprint"] != fingerprint:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: entry fingerprint mismatch"
            )
        trace = self._trace_from_stored(path, line_number, data)
        return EvidenceEntry(
            envelope_version=EVIDENCE_ENVELOPE_VERSION,
            sequence=sequence,
            kind=kind,
            key=key,
            payload_json=payload_json,
            fingerprint=fingerprint,
            trace=trace,
        )

    def _trace_from_stored(
        self, path: pathlib.Path, line_number: int, data: Mapping[str, Any]
    ) -> TraceContext | None:
        trace_id = data.get("trace_id")
        span_id = data.get("span_id")
        parent = data.get("parent_span_id")
        state = data.get("trace_state")
        flags = data.get("trace_flags")
        if all(value is None for value in (trace_id, span_id, parent, state, flags)):
            return None
        if trace_id is None or span_id is None:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: trace_id and span_id must both be present"
            )
        try:
            return TraceContext(
                trace_id=trace_id,
                span_id=span_id,
                parent_span_id=parent,
                trace_state="" if state is None else state,
                trace_flags="01" if flags is None else flags,
            )
        except TraceContextError as exc:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: invalid trace metadata: {exc}"
            ) from exc

    def _register_loaded_entry(
        self, path: pathlib.Path, line_number: int, entry: EvidenceEntry
    ) -> None:
        if entry.key in self._by_key:
            raise EvidencePersistenceError(
                f"{path}:{line_number}: duplicate evidence key {entry.key!r}"
            )
        try:
            if entry.kind == "run_event":
                payload = entry.payload
                run_id = payload.get("run_id")
                seq = payload.get("seq")
                _require_text("run_id", run_id)
                _require_int("seq", seq, minimum=0)
                last = self._cursors.get(run_id, -1)
                if seq != last + 1:
                    raise EvidencePersistenceError(
                        f"{path}:{line_number}: run event seq {seq} does not follow "
                        f"last_seq {last}"
                    )
                self._cursors[run_id] = seq
            elif entry.kind == "approval_event":
                event = ApprovalEvent.from_dict(_strip_envelope(entry.payload))
                self._check_approval_locked(event)
                self._remember_approval_locked(event)
            elif entry.kind == "resource_lease":
                lease = ResourceLease.from_dict(_strip_envelope(entry.payload))
                self._check_lease_locked(lease)
                self._remember_lease_locked(lease)
        except (SchemaError, EvidenceError) as exc:
            if isinstance(exc, EvidencePersistenceError):
                raise
            raise EvidencePersistenceError(
                f"{path}:{line_number}: inconsistent evidence state: {exc}"
            ) from exc
        self._entries.append(entry)
        self._by_key[entry.key] = entry


__all__ = [
    "AppendResult",
    "DEFAULT_SERVICE_NAME",
    "DuplicateEvidenceConflict",
    "EVIDENCE_ENVELOPE_VERSION",
    "EVIDENCE_KINDS",
    "EventCursor",
    "EventGapError",
    "EvidenceCursorError",
    "EvidenceEntry",
    "EvidenceError",
    "EvidencePersistenceError",
    "EvidenceSink",
    "EvidenceValidationError",
    "HARNESS_RESULT_STATUSES",
    "InMemorySpanExporter",
    "JsonlSpanExporter",
    "NonMonotonicEventError",
    "NullSpanExporter",
    "RUN_EVENT_KINDS",
    "SPAN_ID_HEX_LEN",
    "SPAN_KINDS",
    "SPAN_STATUS_CODES",
    "SecretScrubber",
    "Span",
    "SpanExporter",
    "TRACE_ID_HEX_LEN",
    "TRACER_VERSION",
    "TraceContext",
    "TraceContextError",
    "Tracer",
    "deterministic_span_id",
    "deterministic_trace_id",
]
