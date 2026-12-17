"""Tests for the AIHub control-plane P1 evidence sink and OTel metadata (stdlib unittest only)."""
from __future__ import annotations

import ast
import json
import os
import pathlib
import sys
import tempfile
import unittest
from dataclasses import dataclass
from typing import Any
from unittest import mock

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane.evidence import (
    AppendResult,
    DEFAULT_SERVICE_NAME,
    DuplicateEvidenceConflict,
    EVIDENCE_ENVELOPE_VERSION,
    EVIDENCE_KINDS,
    EventCursor,
    EventGapError,
    EvidenceCursorError,
    EvidenceEntry,
    EvidenceError,
    EvidencePersistenceError,
    EvidenceSink,
    EvidenceValidationError,
    HARNESS_RESULT_STATUSES,
    InMemorySpanExporter,
    JsonlSpanExporter,
    NonMonotonicEventError,
    NullSpanExporter,
    RUN_EVENT_KINDS,
    SPAN_ID_HEX_LEN,
    SPAN_KINDS,
    SPAN_STATUS_CODES,
    SecretScrubber,
    Span,
    SpanExporter,
    TRACE_ID_HEX_LEN,
    TraceContext,
    TraceContextError,
    Tracer,
    deterministic_span_id,
    deterministic_trace_id,
)
from aihub_control_plane.schemas import (
    ApprovalAuditError,
    ApprovalEvent,
    BudgetLedger,
    LeaseFencingError,
    PlanEvidence,
    ResourceLease,
    ScheduleDecision,
    canonical_json,
    compute_fingerprint,
)

_FP_A = "sha256:" + "a" * 64
_FP_B = "sha256:" + "b" * 64
_FP_C = "sha256:" + "c" * 64


@dataclass(frozen=True)
class FakeRunEvent:
    run_id: str
    seq: int
    kind: str
    payload: Any


@dataclass(frozen=True)
class FakeHarnessResult:
    task_id: str
    run_id: str
    status: str
    output: Any
    artifacts: tuple[str, ...] = ()
    error: str | None = None


class FakeClock:
    def __init__(self, start: int = 1000) -> None:
        self.value = start

    def __call__(self) -> int:
        self.value += 10
        return self.value


def _scrubber() -> SecretScrubber:
    return SecretScrubber(environ={})


def _sink(**kwargs: Any) -> EvidenceSink:
    kwargs.setdefault("scrubber", _scrubber())
    return EvidenceSink(**kwargs)


def _decision(**overrides: Any) -> ScheduleDecision:
    data: dict[str, Any] = {
        "decision_id": "decision-1",
        "plan_id": "plan-1",
        "task_id": "task-1",
        "subtask_id": "subtask-1",
        "decision": "scheduled",
        "reason": "critical path placement",
        "decided_at_unix_s": 1000.0,
        "policy_version": "policy.v1",
        "estimator_version": "estimator.v1",
        "selected_endpoint_id": "endpoint-1",
        "lease_id": "lease-1",
        "score": 0.75,
        "plan_evidence_fingerprint": _FP_A,
        "replan_round": 0,
    }
    data.update(overrides)
    return ScheduleDecision(**data)


def _plan_evidence(**overrides: Any) -> PlanEvidence:
    data: dict[str, Any] = {
        "evidence_id": "evidence-1",
        "plan_id": "plan-1",
        "plan_version": 2,
        "policy_version": "policy.v1",
        "estimator_version": "estimator.v1",
        "created_at_unix_s": 1001.0,
        "decisions": (_decision(),),
        "budget_ledger_fingerprint": _FP_B,
        "lease_fingerprints": (_FP_A,),
        "approval_fingerprints": (_FP_C,),
        "replan_round": 1,
        "replan_limit": 2,
        "exploration_enabled": False,
    }
    data.update(overrides)
    return PlanEvidence(**data)


def _lease(**overrides: Any) -> ResourceLease:
    data: dict[str, Any] = {
        "lease_id": "lease-1",
        "task_id": "task-1",
        "holder_id": "worker-1",
        "resource_id": "workspace-1",
        "fencing_token": 7,
        "acquired_at_unix_s": 1000.0,
        "expires_at_unix_s": 1060.0,
    }
    data.update(overrides)
    return ResourceLease(**data)


def _ledger(**overrides: Any) -> BudgetLedger:
    data: dict[str, Any] = {
        "ledger_id": "ledger-1",
        "task_id": "task-1",
        "currency": "USD",
        "currency_minor_unit": 2,
        "limit_minor_units": 1000,
        "reserved_minor_units": 250,
        "spent_minor_units": 100,
        "updated_at_unix_s": 1002.0,
    }
    data.update(overrides)
    return BudgetLedger(**data)


def _approval(**overrides: Any) -> ApprovalEvent:
    data: dict[str, Any] = {
        "approval_id": "approval-1",
        "task_id": "task-1",
        "seq": 0,
        "state": "pending",
        "actor_id": "planner-1",
        "action_fingerprint": _FP_A,
        "occurred_at_unix_s": 1000.0,
        "reason": "approval requested for deployment",
        "previous_event_fingerprint": None,
    }
    data.update(overrides)
    return ApprovalEvent(**data)


def _next_approval(previous: ApprovalEvent, **overrides: Any) -> ApprovalEvent:
    data: dict[str, Any] = {
        "approval_id": previous.approval_id,
        "task_id": previous.task_id,
        "seq": previous.seq + 1,
        "state": "approved",
        "actor_id": "reviewer-1",
        "action_fingerprint": previous.action_fingerprint,
        "occurred_at_unix_s": previous.occurred_at_unix_s + 5.0,
        "reason": "reviewed and approved",
        "previous_event_fingerprint": previous.fingerprint,
    }
    data.update(overrides)
    return ApprovalEvent(**data)


def _event(
    run_id: str = "run-1",
    seq: int = 0,
    kind: str = "started",
    payload: Any = None,
) -> FakeRunEvent:
    return FakeRunEvent(run_id=run_id, seq=seq, kind=kind, payload={} if payload is None else payload)


def _result(
    task_id: str = "task-1",
    run_id: str = "run-1",
    status: str = "succeeded",
    output: Any = None,
    artifacts: tuple[str, ...] = (),
    error: str | None = None,
) -> FakeHarnessResult:
    return FakeHarnessResult(
        task_id=task_id,
        run_id=run_id,
        status=status,
        output={} if output is None else output,
        artifacts=artifacts,
        error=error,
    )


def _populate(sink: EvidenceSink) -> None:
    sink.append_schedule_decision(_decision())
    sink.append_plan_evidence(_plan_evidence())
    sink.append_run_event(_event(seq=0, kind="started"))
    sink.append_run_event(_event(seq=1, kind="progress", payload={"step": 1}))
    sink.append_run_event(_event(seq=1, kind="progress", payload={"step": 1}))
    sink.append_harness_result(_result(output={"text": "ok"}))
    sink.append_budget_ledger(_ledger())
    sink.append_budget_ledger(_ledger(), attempt=0, run_id="run-1")
    sink.append_lease(_lease())
    approval = _approval()
    sink.append_approval_event(approval)
    sink.append_approval_event(_next_approval(approval))
    sink.append_evaluation(
        "task-1",
        run_id="run-1",
        evaluator_version="evaluator.v1",
        verdict="accepted",
        criteria=[{"criterion_id": "c1", "passed": True}],
    )


class SecretScrubberTests(unittest.TestCase):
    def test_redacts_secret_keys_and_env_values(self) -> None:
        scrubber = SecretScrubber(
            environ={
                "OPENAI_API_KEY": "unit-test-env-secret-123",
                "PLAIN_SETTING": "harmless-value",
                "SHORT_TOKEN": "abc",
                "SERVICE_PASSWORD": "unit-test-password-456",
            },
            extra_secret_values=["extra-secret-value-789"],
        )
        payload = {
            "api_key": "raw-api-key-value",
            "Authorization": "Bearer raw-token-123456",
            "client_secret": {"nested": "raw-secret-structure"},
            "nested": {
                "password": "raw-password",
                "PLAIN_SETTING": "harmless-value",
                "note": "secrets unit-test-env-secret-123 extra-secret-value-789",
            },
            "items": [{"token": "raw-token"}],
            "text": "Authorization: Bearer raw-bearer-abcdef and sk-test-not-a-real-credential",
        }
        cleaned = scrubber.scrub(payload)
        self.assertEqual(cleaned["api_key"], "[REDACTED]")
        self.assertEqual(cleaned["Authorization"], "[REDACTED]")
        self.assertEqual(cleaned["client_secret"], "[REDACTED]")
        self.assertEqual(cleaned["nested"]["password"], "[REDACTED]")
        self.assertEqual(cleaned["nested"]["PLAIN_SETTING"], "harmless-value")
        self.assertEqual(cleaned["nested"]["note"], "secrets [REDACTED] [REDACTED]")
        self.assertEqual(cleaned["items"], [{"token": "[REDACTED]"}])
        rendered = json.dumps(cleaned)
        for secret in (
            "raw-api-key-value",
            "raw-token-123456",
            "raw-secret-structure",
            "raw-password",
            "unit-test-env-secret-123",
            "unit-test-password-456",
            "extra-secret-value-789",
            "raw-bearer-abcdef",
            "sk-test-not-a-real-credential",
        ):
            self.assertNotIn(secret, rendered)
        self.assertIn("[REDACTED]", cleaned["text"])

    def test_short_and_plain_env_values_are_not_redacted(self) -> None:
        scrubber = SecretScrubber(
            environ={"SHORT_TOKEN": "abc", "PLAIN_SETTING": "plain-value-123"}
        )
        self.assertEqual(
            scrubber.scrub({"text": "prefix abc suffix plain-value-123"}),
            {"text": "prefix abc suffix plain-value-123"},
        )
        short_extra = SecretScrubber(environ={}, extra_secret_values=["abc"])
        self.assertEqual(short_extra.scrub("abc"), "abc")

    def test_credential_shapes_are_redacted_from_text(self) -> None:
        scrubber = SecretScrubber(environ={})
        pem = "-----BEGIN RSA PRIVATE KEY-----\nFAKEPRIVATEKEYDATA\n-----END RSA PRIVATE KEY-----"
        url = "https://user:unit-test-url-password@example.invalid/repo"
        github = "ghp_" + "0123456789abcdef0123456789abcdef"
        aws = "AKIA" + "0123456789ABCDEF"
        slack = "xoxb-0123456789-abcdefghij"
        text = f"{pem} {url} {github} {aws} {slack}"
        cleaned = scrubber.scrub_text(text)
        for raw in (
            "FAKEPRIVATEKEYDATA",
            "unit-test-url-password",
            github,
            aws,
            slack,
        ):
            self.assertNotIn(raw, cleaned)
        self.assertIn("[REDACTED", cleaned)

    def test_assignment_text_is_redacted(self) -> None:
        scrubber = SecretScrubber(environ={})
        cleaned = scrubber.scrub_text("password=hunter2 token: abc-def-123 api_key=xyz")
        for raw in ("hunter2", "abc-def-123", "xyz"):
            self.assertNotIn(raw, cleaned)
        self.assertIn("password=[REDACTED]", cleaned)

    def test_invalid_values_are_rejected(self) -> None:
        scrubber = SecretScrubber(environ={})
        for value in (
            b"bytes",
            {1: "non-string-key"},
            {"a": object()},
            float("nan"),
            float("inf"),
            {1, 2},
        ):
            with self.assertRaises(EvidenceValidationError):
                scrubber.scrub(value)
        with self.assertRaises(EvidenceValidationError):
            scrubber.scrub_text(123)  # type: ignore[arg-type]

    def test_scrub_is_idempotent(self) -> None:
        scrubber = SecretScrubber(
            environ={"OPENAI_API_KEY": "unit-test-env-secret-123"}
        )
        source = {
            "api_key": "raw",
            "text": "Bearer abc123456 and unit-test-env-secret-123",
            "nested": ["password=x"],
        }
        once = scrubber.scrub(source)
        self.assertEqual(scrubber.scrub(once), once)


class DeterministicIdTests(unittest.TestCase):
    def test_trace_and_span_ids_are_deterministic_hex(self) -> None:
        for seed in ("seed-a", "seed-b", 7):
            trace = deterministic_trace_id(seed)
            span = deterministic_span_id(seed)
            self.assertRegex(trace, r"^[0-9a-f]{32}$")
            self.assertRegex(span, r"^[0-9a-f]{16}$")
            self.assertEqual(trace, deterministic_trace_id(seed))
            self.assertEqual(span, deterministic_span_id(seed))
            self.assertNotEqual(trace, "0" * 32)
            self.assertNotEqual(span, "0" * 16)
        self.assertNotEqual(
            deterministic_trace_id("seed-a"), deterministic_trace_id("seed-b")
        )
        self.assertNotEqual(
            deterministic_span_id("seed-a"), deterministic_span_id("seed-b")
        )
        self.assertNotEqual(
            deterministic_trace_id("a", "b"), deterministic_trace_id("ab")
        )
        self.assertEqual(TRACE_ID_HEX_LEN, 32)
        self.assertEqual(SPAN_ID_HEX_LEN, 16)

    def test_invalid_seed_parts_are_rejected(self) -> None:
        with self.assertRaises(TraceContextError):
            deterministic_trace_id()
        with self.assertRaises(TraceContextError):
            deterministic_trace_id("")
        with self.assertRaises(TraceContextError):
            deterministic_span_id(True)
        with self.assertRaises(TraceContextError):
            deterministic_span_id(1.5)


class TraceContextTests(unittest.TestCase):
    def _context(self, **overrides: Any) -> TraceContext:
        data: dict[str, Any] = {
            "trace_id": deterministic_trace_id("trace"),
            "span_id": deterministic_span_id("span"),
            "parent_span_id": None,
            "trace_state": "",
            "trace_flags": "01",
        }
        data.update(overrides)
        return TraceContext(**data)

    def test_round_trip_traceparent_and_child(self) -> None:
        root = self._context(trace_state="aihub=1, vendor=abc")
        self.assertEqual(root.trace_state, "aihub=1,vendor=abc")
        self.assertEqual(TraceContext.from_dict(root.to_dict()), root)
        parsed = TraceContext.from_traceparent(
            root.to_traceparent(), trace_state=root.trace_state
        )
        self.assertEqual(parsed, root)
        self.assertRegex(
            root.to_traceparent(), r"^00-[0-9a-f]{32}-[0-9a-f]{16}-01$"
        )
        parent = self._context(
            parent_span_id=deterministic_span_id("parent")
        )
        child = parent.child(
            deterministic_span_id("child"),
            trace_state="other=xyz",
            trace_flags="00",
        )
        self.assertEqual(child.parent_span_id, parent.span_id)
        self.assertEqual(child.trace_id, parent.trace_id)
        self.assertEqual(child.trace_state, "other=xyz")
        self.assertEqual(child.trace_flags, "00")

    def test_invalid_context_is_rejected(self) -> None:
        bad = (
            {"trace_id": "0" * 32},
            {"trace_id": "A" * 32},
            {"trace_id": "a" * 31},
            {"span_id": "0" * 16},
            {"span_id": "z" * 16},
            {"parent_span_id": deterministic_span_id("span")},
            {"trace_state": "BadKey=value"},
            {"trace_state": "key=value,broken"},
            {"trace_flags": "1"},
            {"trace_flags": "zz"},
        )
        for overrides in bad:
            with self.assertRaises(TraceContextError, msg=str(overrides)):
                self._context(**overrides)

    def test_invalid_from_dict_and_traceparent_are_rejected(self) -> None:
        with self.assertRaises(TraceContextError):
            TraceContext.from_dict({"trace_id": deterministic_trace_id("t")})
        with self.assertRaises(TraceContextError):
            TraceContext.from_dict(
                {
                    "trace_id": deterministic_trace_id("t"),
                    "span_id": deterministic_span_id("s"),
                    "unknown": 1,
                }
            )
        with self.assertRaises(TraceContextError):
            TraceContext.from_traceparent(
                "01-" + "a" * 32 + "-" + "b" * 16 + "-01"
            )
        with self.assertRaises(TraceContextError):
            TraceContext.from_traceparent("garbage")


class TracerTests(unittest.TestCase):
    def test_parent_child_relationships_and_json_export(self) -> None:
        exporter = InMemorySpanExporter(scrubber=_scrubber())
        tracer = Tracer(exporter=exporter, scrubber=_scrubber(), clock=FakeClock())
        with tracer.start_as_current_span(
            "root",
            seed="root-seed",
            trace_state="aihub=1",
            attributes={"task_id": "task-1", "api_key": "raw-secret"},
        ) as root:
            self.assertIs(tracer.current_span(), root)
            root.add_event("queued", {"token": "raw-token"}, time_unix_nano=5)
            with tracer.start_as_current_span("child", seed="child-seed") as child:
                self.assertIs(tracer.current_span(), child)
                self.assertEqual(child.context.parent_span_id, root.context.span_id)
                child.set_status("OK")
                with tracer.start_as_current_span(
                    "grandchild", seed="grandchild-seed"
                ) as grandchild:
                    self.assertIs(tracer.current_span(), grandchild)
                    grandchild.set_attribute("note", "plain")
        self.assertIsNone(tracer.current_span())
        spans = exporter.spans
        self.assertEqual(
            [span["name"] for span in spans], ["grandchild", "child", "root"]
        )
        by_name = {span["name"]: span for span in spans}
        root_span = by_name["root"]
        child_span = by_name["child"]
        grand_span = by_name["grandchild"]
        self.assertIsNone(root_span["parent_span_id"])
        self.assertEqual(child_span["parent_span_id"], root_span["span_id"])
        self.assertEqual(grand_span["parent_span_id"], child_span["span_id"])
        for span in spans:
            self.assertEqual(span["trace_id"], root_span["trace_id"])
            self.assertRegex(span["trace_id"], r"^[0-9a-f]{32}$")
            self.assertRegex(span["span_id"], r"^[0-9a-f]{16}$")
            self.assertEqual(span["trace_state"], "aihub=1")
            self.assertEqual(span["trace_flags"], "01")
            self.assertEqual(span["service_name"], DEFAULT_SERVICE_NAME)
            self.assertIsNotNone(span["end_time_unix_nano"])
            self.assertGreaterEqual(span["end_time_unix_nano"], span["start_time_unix_nano"])
        self.assertEqual(
            root_span["attributes"],
            {"api_key": "[REDACTED]", "task_id": "task-1"},
        )
        self.assertEqual(
            root_span["events"],
            [
                {
                    "name": "queued",
                    "time_unix_nano": 5,
                    "attributes": {"token": "[REDACTED]"},
                }
            ],
        )
        self.assertEqual(child_span["status"], {"code": "OK", "message": ""})
        self.assertEqual(grand_span["attributes"], {"note": "plain"})
        self.assertEqual(grand_span["kind"], "internal")
        self.assertIsInstance(exporter, SpanExporter)
        self.assertEqual(len(exporter), 3)
        self.assertEqual(tracer.spans, spans)

    def test_explicit_parent_and_trace_state_override(self) -> None:
        tracer = Tracer(scrubber=_scrubber(), clock=FakeClock())
        parent = TraceContext(
            trace_id=deterministic_trace_id("t"),
            span_id=deterministic_span_id("p"),
            trace_state="vendor=abc",
        )
        with tracer.start_as_current_span(
            "child",
            parent=parent,
            seed="c",
            trace_state="other=xyz",
            trace_flags="00",
        ) as span:
            self.assertEqual(span.context.parent_span_id, parent.span_id)
            self.assertEqual(span.context.trace_id, parent.trace_id)
            self.assertEqual(span.context.trace_state, "other=xyz")
            self.assertEqual(span.context.trace_flags, "00")
        with tracer.start_as_current_span(
            "mapped", parent=parent.to_dict(), seed="m"
        ):
            pass
        spans = tracer.spans
        self.assertEqual({span["name"] for span in spans}, {"child", "mapped"})
        mapped = next(span for span in spans if span["name"] == "mapped")
        self.assertEqual(mapped["parent_span_id"], parent.span_id)
        self.assertEqual(mapped["trace_state"], "vendor=abc")

    def test_deterministic_ids_repeat_across_tracers(self) -> None:
        def record() -> list[dict[str, Any]]:
            tracer = Tracer(scrubber=_scrubber(), clock=FakeClock())
            with tracer.start_as_current_span("root", seed="root-seed"):
                with tracer.start_as_current_span("child", seed="child-seed"):
                    pass
                with tracer.start_as_current_span("auto-child"):
                    pass
            with tracer.start_as_current_span("auto-root"):
                pass
            return tracer.spans

        first = record()
        second = record()
        self.assertEqual(first, second)
        self.assertEqual(len(first), 4)

    def test_auto_traces_are_unique_and_have_children(self) -> None:
        tracer = Tracer(scrubber=_scrubber(), clock=FakeClock())
        with tracer.start_as_current_span("root-a"):
            with tracer.start_as_current_span("child-a"):
                pass
        with tracer.start_as_current_span("root-b"):
            pass
        spans = tracer.spans
        trace_ids = {span["trace_id"] for span in spans}
        self.assertEqual(len(trace_ids), 2)
        self.assertEqual(
            sum(1 for span in spans if span["parent_span_id"] is None), 2
        )
        child = next(span for span in spans if span["name"] == "child-a")
        root_a = next(span for span in spans if span["name"] == "root-a")
        self.assertEqual(child["parent_span_id"], root_a["span_id"])

    def test_exception_marks_error_and_scrubs_secret(self) -> None:
        secret = "unit-test-env-secret-123"
        tracer = Tracer(
            scrubber=SecretScrubber(environ={"AIHUB_TRACE_TEST_TOKEN": secret}),
            clock=FakeClock(),
        )
        with self.assertRaises(RuntimeError):
            with tracer.start_as_current_span("failing", seed="fail-seed"):
                raise RuntimeError(f"boom {secret}")
        spans = tracer.spans
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0]["status"]["code"], "ERROR")
        self.assertIn("RuntimeError", spans[0]["status"]["message"])
        self.assertIn("[REDACTED]", spans[0]["status"]["message"])
        self.assertNotIn(secret, json.dumps(spans))
        self.assertIsNone(tracer.current_span())

    def test_span_validation_and_post_end_noops(self) -> None:
        tracer = Tracer(scrubber=_scrubber(), clock=FakeClock())
        with self.assertRaises(EvidenceValidationError):
            tracer.start_span("bad-kind", kind="not-a-kind")
        with self.assertRaises(EvidenceValidationError):
            tracer.start_span("bad-attrs", attributes=[("a", "b")])  # type: ignore[arg-type]
        with self.assertRaises(TraceContextError):
            tracer.start_span("bad-parent", parent=object())  # type: ignore[arg-type]
        span = tracer.start_span("working", seed="working-seed")
        with self.assertRaises(EvidenceValidationError):
            span.set_status("BAD")
        with self.assertRaises(EvidenceValidationError):
            span.set_attribute("obj", object())
        span.set_attribute("ok", "value")
        span.add_event("event")
        span.end()
        span.set_attribute("late", "ignored")
        span.add_event("late", time_unix_nano=1)
        span.set_status("ERROR")
        span.end()
        snapshot = span.to_dict()
        self.assertEqual(snapshot["attributes"], {"ok": "value"})
        self.assertEqual([event["name"] for event in snapshot["events"]], ["event"])
        self.assertEqual(snapshot["status"]["code"], "UNSET")
        early = tracer.start_span("early", seed="early-seed")
        with self.assertRaises(EvidenceValidationError):
            early.end(end_time_unix_nano=early.start_time_unix_nano - 1)
        self.assertFalse(early.is_ended)
        self.assertTrue(span.is_ended)
        self.assertFalse(span.is_recording)

    def test_span_exporter_validation_batch_and_jsonl(self) -> None:
        exporter = InMemorySpanExporter(scrubber=_scrubber())
        valid: dict[str, Any] = {
            "name": "remote",
            "trace_id": deterministic_trace_id("t"),
            "span_id": deterministic_span_id("s"),
            "start_time_unix_nano": 1,
            "end_time_unix_nano": 2,
            "attributes": {"api_key": "raw"},
            "events": [],
            "status": {"code": "OK", "message": ""},
            "kind": "client",
        }
        exporter.export(valid)
        self.assertEqual(len(exporter), 1)
        recorded = exporter.spans
        self.assertEqual(recorded[0]["attributes"], {"api_key": "[REDACTED]"})
        recorded[0]["attributes"]["api_key"] = "mutated"
        recorded.append({})
        self.assertEqual(len(exporter), 1)
        self.assertEqual(
            exporter.spans[0]["attributes"], {"api_key": "[REDACTED]"}
        )
        with self.assertRaises(EvidenceValidationError):
            exporter.export({"name": "missing-ids"})
        with self.assertRaises(TraceContextError):
            exporter.export(
                {
                    "name": "zero",
                    "trace_id": "0" * 32,
                    "span_id": deterministic_span_id("s"),
                    "start_time_unix_nano": 1,
                }
            )
        second = dict(valid, span_id=deterministic_span_id("s2"))
        exporter.export_batch([valid, second])
        self.assertEqual(len(exporter), 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "spans" / "spans.jsonl"
            jsonl = JsonlSpanExporter(path, scrubber=_scrubber())
            jsonl.export(valid)
            jsonl.export(second)
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(
                json.loads(lines[0])["attributes"], {"api_key": "[REDACTED]"}
            )
            self.assertEqual(
                json.loads(lines[1])["span_id"], deterministic_span_id("s2")
            )
        NullSpanExporter().export(valid)
        exporter.clear()
        self.assertEqual(len(exporter), 0)


class EvidenceTraceMetadataTests(unittest.TestCase):
    def test_evidence_entry_records_trace_and_span_fields(self) -> None:
        sink = _sink()
        tracer = Tracer(scrubber=_scrubber(), clock=FakeClock())
        with tracer.start_as_current_span(
            "root", seed="trace-root", trace_state="aihub=1"
        ) as root:
            with tracer.start_as_current_span("child", seed="trace-child") as child:
                result = sink.append_schedule_decision(_decision(), trace=child)
                self.assertTrue(result.appended)
                entry = result.entry
                data = entry.to_dict()
                self.assertEqual(data["trace_id"], root.context.trace_id)
                self.assertEqual(data["span_id"], child.context.span_id)
                self.assertEqual(data["parent_span_id"], root.context.span_id)
                self.assertEqual(data["trace_state"], "aihub=1")
                self.assertEqual(data["trace_flags"], "01")
                self.assertRegex(data["trace_id"], r"^[0-9a-f]{32}$")
                self.assertRegex(data["span_id"], r"^[0-9a-f]{16}$")
                self.assertRegex(data["parent_span_id"], r"^[0-9a-f]{16}$")
                self.assertEqual(entry.trace_id, data["trace_id"])
                self.assertEqual(entry.span_id, data["span_id"])
                self.assertEqual(entry.parent_span_id, data["parent_span_id"])
                self.assertEqual(entry.trace_state, "aihub=1")
        second = sink.append_plan_evidence(
            _plan_evidence(), trace=root.context.to_dict()
        )
        self.assertEqual(
            second.entry.to_dict()["trace_id"], root.context.trace_id
        )
        third = sink.append_run_event(_event(seq=0, kind="started"))
        for field_name in (
            "trace_id",
            "span_id",
            "parent_span_id",
            "trace_state",
            "trace_flags",
        ):
            self.assertIsNone(third.entry.to_dict()[field_name])

    def test_invalid_trace_arguments_are_rejected(self) -> None:
        sink = _sink()
        with self.assertRaises(TraceContextError):
            sink.append_schedule_decision(
                _decision(),
                trace={"trace_id": "bad", "span_id": deterministic_span_id("s")},
            )
        with self.assertRaises(EvidenceValidationError):
            sink.append_schedule_decision(
                _decision(), trace="not-a-context"  # type: ignore[arg-type]
            )
        self.assertEqual(len(sink), 0)


class RunEventCursorTests(unittest.TestCase):
    def test_sequential_ingest_and_cursor_tracking(self) -> None:
        sink = _sink()
        self.assertEqual(sink.cursor("run-1"), EventCursor("run-1", -1))
        self.assertEqual(sink.cursor("run-1").next_seq, 0)
        self.assertFalse(sink.cursor("run-1").has_events)
        self.assertIsNone(sink.last_seq("run-1"))
        first = sink.ingest_event(
            _event(seq=0, kind="started", payload={"task_id": "task-1"})
        )
        self.assertIsInstance(first, AppendResult)
        self.assertTrue(first.appended)
        self.assertFalse(first.duplicate)
        self.assertEqual(first.sequence, 1)
        self.assertEqual(first.entry.kind, "run_event")
        self.assertEqual(first.entry.key, ("run_event", "run-1", 0))
        self.assertEqual(sink.last_seq("run-1"), 0)
        self.assertEqual(sink.cursor("run-1"), EventCursor("run-1", 0))
        second = sink.append_run_event(
            {"run_id": "run-1", "seq": 1, "kind": "progress", "payload": {"step": 1}}
        )
        third = sink.append_run_event(_event(seq=2, kind="completed"))
        self.assertTrue(second.appended)
        self.assertTrue(third.appended)
        self.assertEqual(sink.last_seq("run-1"), 2)
        self.assertEqual(sink.cursors(), {"run-1": 2})
        self.assertEqual(len(sink), 3)
        payloads = sink.read_run_events("run-1")
        self.assertEqual([payload["seq"] for payload in payloads], [0, 1, 2])
        self.assertEqual(payloads[0]["payload"], {"task_id": "task-1"})
        self.assertEqual(
            [payload["seq"] for payload in sink.read_run_events("run-1", after_seq=0)],
            [1, 2],
        )
        self.assertEqual(sink.read_run_events("other-run"), ())
        other = sink.append_run_event(_event(run_id="run-2", seq=0, kind="started"))
        self.assertTrue(other.appended)
        self.assertEqual(sink.cursors(), {"run-1": 2, "run-2": 0})

    def test_idempotent_duplicate_replay(self) -> None:
        sink = _sink()
        event = _event(seq=0, kind="started", payload={"task_id": "task-1"})
        first = sink.append_run_event(event)
        second = sink.append_run_event(
            _event(seq=0, kind="started", payload={"task_id": "task-1"})
        )
        self.assertTrue(first.appended)
        self.assertFalse(second.appended)
        self.assertTrue(second.duplicate)
        self.assertEqual(second.entry.sequence, first.entry.sequence)
        self.assertEqual(second.entry.fingerprint, first.entry.fingerprint)
        self.assertEqual(len(sink), 1)
        self.assertEqual(sink.last_seq("run-1"), 0)
        third = sink.append_run_event(_event(seq=1, kind="progress"))
        self.assertTrue(third.appended)

    def test_conflicting_duplicate_fails_closed(self) -> None:
        sink = _sink()
        sink.append_run_event(_event(seq=0, kind="started", payload={"step": 1}))
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_run_event(_event(seq=0, kind="started", payload={"step": 2}))
        self.assertEqual(len(sink), 1)
        self.assertEqual(sink.last_seq("run-1"), 0)
        self.assertTrue(
            sink.append_run_event(
                _event(seq=1, kind="progress", payload={"step": 2})
            ).appended
        )

    def test_gap_fails_closed_without_advancing_cursor(self) -> None:
        sink = _sink()
        with self.assertRaises(EventGapError):
            sink.append_run_event(_event(seq=1, kind="started"))
        self.assertEqual(len(sink), 0)
        self.assertIsNone(sink.last_seq("run-1"))
        sink.append_run_event(_event(seq=0, kind="started"))
        sink.append_run_event(_event(seq=1, kind="progress"))
        with self.assertRaises(EventGapError):
            sink.append_run_event(_event(seq=3, kind="completed"))
        self.assertEqual(len(sink), 2)
        self.assertEqual(sink.last_seq("run-1"), 1)
        self.assertTrue(
            sink.append_run_event(_event(seq=2, kind="completed")).appended
        )
        self.assertEqual(sink.last_seq("run-1"), 2)

    def test_non_monotonic_unseen_sequence_fails_closed(self) -> None:
        sink = _sink()
        custom_key = ("custom", "event-0")
        sink.append_run_event(
            _event(seq=0, kind="started"), dedupe_key=custom_key
        )
        self.assertEqual(sink.last_seq("run-1"), 0)
        with self.assertRaises(NonMonotonicEventError):
            sink.append_run_event(_event(seq=0, kind="started"))
        self.assertEqual(len(sink), 1)
        replay = sink.append_run_event(
            _event(seq=0, kind="started"), dedupe_key=custom_key
        )
        self.assertFalse(replay.appended)

    def test_batch_ingest_is_atomic_for_gap_and_conflict(self) -> None:
        sink = _sink()
        sink.append_run_event(_event(seq=0, kind="started"))
        with self.assertRaises(EventGapError):
            sink.ingest_events(
                [_event(seq=1, kind="progress"), _event(seq=3, kind="completed")]
            )
        self.assertEqual(len(sink), 1)
        self.assertEqual(sink.last_seq("run-1"), 0)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.ingest_events(
                [
                    _event(seq=1, kind="progress"),
                    _event(seq=0, kind="started", payload={"changed": True}),
                ]
            )
        self.assertEqual(len(sink), 1)
        self.assertEqual(sink.last_seq("run-1"), 0)
        results = sink.ingest_events(
            [_event(seq=1, kind="progress"), _event(seq=2, kind="completed")]
        )
        self.assertEqual([result.appended for result in results], [True, True])
        self.assertEqual(sink.last_seq("run-1"), 2)

    def test_batch_handles_duplicates_within_and_across_batches(self) -> None:
        sink = _sink()
        sink.append_run_event(_event(seq=0, kind="started"))
        results = sink.ingest_events(
            [
                _event(seq=0, kind="started"),
                _event(seq=1, kind="progress"),
                _event(seq=1, kind="progress"),
                _event(seq=2, kind="completed"),
            ]
        )
        self.assertEqual(
            [result.appended for result in results], [False, True, False, True]
        )
        self.assertEqual(len(sink), 3)
        self.assertEqual(sink.last_seq("run-1"), 2)

    def test_envelope_fields_are_recorded_and_validated(self) -> None:
        sink = _sink()
        result = sink.append_run_event(
            _event(seq=0, kind="started", payload={"task_id": "task-1"}),
            task_id="task-1",
            harness_id="aihub.leaf.coding.v1",
            idempotency_key="idem-1",
            lease_id="lease-1",
            fencing_token=7,
            attempt=0,
            metadata={"collector": "local"},
        )
        payload = result.entry.payload
        self.assertEqual(
            payload["envelope"],
            {
                "collector": "local",
                "task_id": "task-1",
                "harness_id": "aihub.leaf.coding.v1",
                "idempotency_key": "idem-1",
                "lease_id": "lease-1",
                "fencing_token": 7,
                "attempt": 0,
            },
        )
        self.assertEqual(payload["run_id"], "run-1")
        self.assertEqual(payload["seq"], 0)
        self.assertEqual(payload["kind"], "started")
        self.assertEqual(payload["payload"], {"task_id": "task-1"})
        self.assertEqual(
            sink.read_run_events("run-1")[0]["envelope"], payload["envelope"]
        )
        with self.assertRaises(EvidenceValidationError):
            sink.append_run_event(
                _event(seq=1, kind="progress"), metadata={"task_id": "override"}
            )
        with self.assertRaises(EvidenceValidationError):
            sink.append_run_event(_event(seq=1, kind="progress"), fencing_token=0)
        with self.assertRaises(EvidenceValidationError):
            sink.append_run_event(_event(seq=1, kind="progress"), task_id="")
        self.assertEqual(sink.last_seq("run-1"), 0)

    def test_malformed_run_events_are_rejected(self) -> None:
        sink = _sink()
        bad_events: list[Any] = [
            {"seq": 0, "kind": "started"},
            {"run_id": "run-1", "kind": "started"},
            {"run_id": "run-1", "seq": -1, "kind": "started"},
            {"run_id": "run-1", "seq": 0, "kind": "unknown"},
            {"run_id": "run-1", "seq": 0, "kind": "started", "payload": []},
            {"run_id": "run-1", "seq": 0, "kind": "started", "extra": 1},
            FakeRunEvent(run_id="", seq=0, kind="started", payload={}),
            FakeRunEvent(run_id="run-1", seq=True, kind="started", payload={}),
        ]
        for bad in bad_events:
            with self.assertRaises(EvidenceValidationError, msg=repr(bad)):
                sink.append_run_event(bad)
        self.assertEqual(len(sink), 0)
        with self.assertRaises(EvidenceValidationError):
            sink.ingest_events("not-events")
        with self.assertRaises(EvidenceValidationError):
            sink.ingest_events({"run_id": "r", "seq": 0, "kind": "started"})


class RecordAppendTests(unittest.TestCase):
    def test_schedule_decision_dedupe_and_versioned_keys(self) -> None:
        sink = _sink()
        decision = _decision()
        first = sink.append_schedule_decision(decision)
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.payload, decision.to_dict())
        self.assertEqual(
            first.entry.key,
            ("schedule_decision", "decision-1", "policy.v1", "estimator.v1"),
        )
        self.assertIsNone(first.entry.to_dict()["trace_id"])
        replay = sink.append(_decision())
        self.assertFalse(replay.appended)
        self.assertTrue(replay.duplicate)
        self.assertEqual(len(sink), 1)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_schedule_decision(_decision(reason="different reasoning"))
        self.assertEqual(len(sink), 1)
        versioned = sink.append_schedule_decision(
            _decision(policy_version="policy.v2")
        )
        self.assertTrue(versioned.appended)
        self.assertNotEqual(versioned.entry.key, first.entry.key)
        with_metadata = sink.append_schedule_decision(
            _decision(decision_id="decision-meta"), metadata={"source": "test"}
        )
        self.assertEqual(
            with_metadata.entry.payload["envelope"], {"source": "test"}
        )
        self.assertEqual(len(sink), 3)
        with self.assertRaises(EvidenceValidationError):
            sink.append_schedule_decision({"not": "a decision"})  # type: ignore[arg-type]

    def test_plan_evidence_dedupe_and_estimator_versions(self) -> None:
        sink = _sink()
        evidence = _plan_evidence()
        first = sink.append_plan_evidence(evidence)
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.payload, evidence.to_dict())
        self.assertEqual(
            first.entry.key,
            (
                "plan_evidence",
                "evidence-1",
                "plan-1",
                2,
                1,
                "policy.v1",
                "estimator.v1",
            ),
        )
        self.assertFalse(sink.append(_plan_evidence()).appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_plan_evidence(_plan_evidence(created_at_unix_s=9999.0))
        self.assertEqual(len(sink), 1)
        new_estimator = sink.append_plan_evidence(
            _plan_evidence(estimator_version="estimator.v2")
        )
        self.assertTrue(new_estimator.appended)
        self.assertNotEqual(new_estimator.entry.key, first.entry.key)

    def test_budget_ledger_snapshot_and_settlement_dedupe(self) -> None:
        sink = _sink()
        ledger = _ledger()
        first = sink.append_budget_ledger(ledger)
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.payload, ledger.to_dict())
        self.assertTrue(
            sink.contains(("budget_ledger", "task-1", "ledger-1", "snapshot", "1002.0"))
        )
        self.assertFalse(sink.append(_ledger()).appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_budget_ledger(_ledger(spent_minor_units=101))
        self.assertEqual(len(sink), 1)
        updated = sink.append_budget_ledger(
            _ledger(updated_at_unix_s=1003.0, spent_minor_units=101)
        )
        self.assertTrue(updated.appended)
        settlement = sink.append_budget_ledger(
            _ledger(spent_minor_units=101), attempt=1, run_id="run-1"
        )
        self.assertTrue(settlement.appended)
        self.assertEqual(
            settlement.entry.payload["envelope"], {"attempt": 1, "run_id": "run-1"}
        )
        self.assertTrue(
            sink.contains(
                ("budget_ledger", "task-1", "ledger-1", "settlement", 1, "run-1")
            )
        )
        replay = sink.append_budget_ledger(
            _ledger(spent_minor_units=101), attempt=1, run_id="run-1"
        )
        self.assertFalse(replay.appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_budget_ledger(
                _ledger(spent_minor_units=102), attempt=1, run_id="run-1"
            )
        other_attempt = sink.append_budget_ledger(
            _ledger(spent_minor_units=101), attempt=2, run_id="run-1"
        )
        self.assertTrue(other_attempt.appended)
        self.assertTrue(sink.append_budget_ledger(_ledger(updated_at_unix_s=None)).appended)
        self.assertFalse(sink.append_budget_ledger(_ledger(updated_at_unix_s=None)).appended)

    def test_resource_lease_dedupe_and_fencing(self) -> None:
        sink = _sink()
        lease = _lease()
        first = sink.append_lease(lease)
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.key, ("resource_lease", "lease-1"))
        self.assertEqual(sink.last_fencing_token("workspace-1"), 7)
        self.assertFalse(sink.append(_lease()).appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_lease(_lease(expires_at_unix_s=1070.0))
        self.assertEqual(len(sink), 1)
        second = sink.append_lease(_lease(lease_id="lease-2", fencing_token=8))
        self.assertTrue(second.appended)
        self.assertEqual(sink.last_fencing_token("workspace-1"), 8)
        for stale in (
            _lease(lease_id="lease-3", fencing_token=8),
            _lease(lease_id="lease-4", fencing_token=6),
        ):
            with self.assertRaises(LeaseFencingError):
                sink.append_lease(stale)
        self.assertEqual(len(sink), 2)
        other = sink.append_lease(
            _lease(lease_id="lease-5", resource_id="workspace-2", fencing_token=1)
        )
        self.assertTrue(other.appended)
        self.assertEqual(sink.last_fencing_token("workspace-2"), 1)
        self.assertIsNone(sink.last_fencing_token("missing-resource"))
        relaxed = EvidenceSink(scrubber=_scrubber(), strict_lease_fencing=False)
        relaxed.append_lease(_lease(lease_id="lease-a", fencing_token=9))
        self.assertTrue(
            relaxed.append_lease(
                _lease(lease_id="lease-b", fencing_token=2)
            ).appended
        )
        self.assertEqual(relaxed.last_fencing_token("workspace-1"), 9)

    def test_approval_event_chain_dedupe_and_fail_closed(self) -> None:
        sink = _sink()
        a0 = _approval()
        first = sink.append_approval_event(a0)
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.key, ("approval_event", "approval-1", 0))
        self.assertEqual(sink.approval_tail("approval-1"), a0)
        self.assertFalse(sink.append(a0).appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_approval_event(_approval(reason="changed request"))
        self.assertEqual(len(sink), 1)
        a1 = _next_approval(a0)
        self.assertTrue(sink.append_approval_event(a1).appended)
        self.assertFalse(sink.append_approval_event(_next_approval(a0)).appended)
        self.assertEqual(sink.approval_tail("approval-1"), a1)
        with self.assertRaises(ApprovalAuditError):
            sink.append_approval_event(
                _next_approval(a1, state="revoked", previous_event_fingerprint=_FP_B)
            )
        with self.assertRaises(ApprovalAuditError):
            sink.append_approval_event(
                _next_approval(
                    a1,
                    state="revoked",
                    seq=4,
                    previous_event_fingerprint=a1.fingerprint,
                )
            )
        with self.assertRaises(ApprovalAuditError):
            sink.append_approval_event(
                _next_approval(a1, state="revoked", task_id="other-task")
            )
        self.assertEqual(sink.approval_tail("approval-1"), a1)
        self.assertEqual(len(sink), 2)
        with self.assertRaises(ApprovalAuditError):
            _sink().append_approval_event(_approval(seq=1))
        with self.assertRaises(ApprovalAuditError):
            _sink().append_approval_event(_approval(previous_event_fingerprint=_FP_A))
        relaxed = EvidenceSink(scrubber=_scrubber(), strict_approval_chain=False)
        self.assertTrue(
            relaxed.append_approval_event(
                _approval(seq=2, previous_event_fingerprint=_FP_A)
            ).appended
        )

    def test_evaluation_dedupe_by_evaluator_version(self) -> None:
        sink = _sink()
        criteria = [{"criterion_id": "c1", "passed": True}]
        first = sink.append_evaluation(
            "task-1",
            run_id="run-1",
            evaluator_version="evaluator.v1",
            verdict="accepted",
            criteria=criteria,
            details={"score": 1},
        )
        self.assertTrue(first.appended)
        self.assertEqual(
            first.entry.key, ("evaluation", "task-1", "run-1", "evaluator.v1")
        )
        payload = first.entry.payload
        self.assertEqual(payload["verdict"], "accepted")
        self.assertEqual(payload["criteria"], criteria)
        self.assertEqual(payload["details"], {"score": 1})
        replay = sink.append_evaluation(
            "task-1",
            run_id="run-1",
            evaluator_version="evaluator.v1",
            verdict="accepted",
            criteria=criteria,
            details={"score": 1},
        )
        self.assertFalse(replay.appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_evaluation(
                "task-1",
                run_id="run-1",
                evaluator_version="evaluator.v1",
                verdict="rejected",
            )
        new_version = sink.append_evaluation(
            "task-1",
            run_id="run-1",
            evaluator_version="evaluator.v2",
            verdict="accepted",
        )
        self.assertTrue(new_version.appended)
        self.assertEqual(len(sink), 2)
        with self.assertRaises(EvidenceValidationError):
            sink.append_evaluation(
                "task-1",
                run_id="run-1",
                evaluator_version="evaluator.v3",
                verdict="accepted",
                criteria="bad",  # type: ignore[arg-type]
            )

    def test_harness_result_dedupe_envelope_and_validation(self) -> None:
        sink = _sink()
        result = _result(output={"text": "hello", "count": 2}, artifacts=("artifact-1",))
        first = sink.append_harness_result(
            result,
            attempt=0,
            harness_id="aihub.leaf.coding.v1",
            idempotency_key="idem-1",
            lease_id="lease-1",
            fencing_token=7,
        )
        self.assertTrue(first.appended)
        self.assertEqual(first.entry.key, ("harness_result", "task-1", "run-1"))
        payload = first.entry.payload
        self.assertEqual(payload["task_id"], "task-1")
        self.assertEqual(payload["run_id"], "run-1")
        self.assertEqual(payload["status"], "succeeded")
        self.assertEqual(payload["output"], {"text": "hello", "count": 2})
        self.assertEqual(payload["artifacts"], ["artifact-1"])
        self.assertIsNone(payload["error"])
        self.assertEqual(
            payload["envelope"],
            {
                "harness_id": "aihub.leaf.coding.v1",
                "idempotency_key": "idem-1",
                "lease_id": "lease-1",
                "fencing_token": 7,
                "attempt": 0,
            },
        )
        replay = sink.append_harness_result(
            _result(output={"text": "hello", "count": 2}, artifacts=("artifact-1",)),
            attempt=0,
            harness_id="aihub.leaf.coding.v1",
            idempotency_key="idem-1",
            lease_id="lease-1",
            fencing_token=7,
        )
        self.assertFalse(replay.appended)
        with self.assertRaises(DuplicateEvidenceConflict):
            sink.append_harness_result(_result(output={"text": "different"}))
        self.assertEqual(len(sink), 1)
        self.assertTrue(sink.append_harness_result(_result(run_id="run-2")).appended)
        mapping = {
            "task_id": "task-1",
            "run_id": "run-3",
            "status": "failed",
            "output": {},
            "artifacts": [],
            "error": "boom",
        }
        self.assertTrue(sink.append(mapping).appended)
        for bad in (
            {"task_id": "task-1", "run_id": "run-x", "status": "unknown"},
            {"task_id": "task-1", "run_id": "run-x", "status": "succeeded", "output": []},
            {"task_id": "task-1", "run_id": "run-x", "status": "succeeded", "artifacts": [""]},
            {"task_id": "task-1", "run_id": "run-x", "status": "succeeded", "error": 5},
            {"task_id": "task-1", "run_id": "run-x", "status": "succeeded", "extra": 1},
            {"task_id": "", "run_id": "run-x", "status": "succeeded"},
        ):
            with self.assertRaises(EvidenceValidationError, msg=repr(bad)):
                sink.append_harness_result(bad)
        with self.assertRaises(EvidenceValidationError):
            sink.append_harness_result(
                FakeHarnessResult(task_id="task-1", run_id="run-y", status="bogus", output={})
            )

    def test_generic_append_dispatch_for_all_record_kinds(self) -> None:
        sink = _sink()
        decision = _decision()
        evidence = _plan_evidence()
        lease = _lease()
        ledger = _ledger()
        approval = _approval()
        self.assertTrue(sink.append(decision).appended)
        self.assertTrue(sink.append(evidence).appended)
        self.assertTrue(sink.append(lease).appended)
        self.assertTrue(sink.append(ledger).appended)
        self.assertTrue(sink.append(approval).appended)
        self.assertTrue(sink.append(_event(seq=0, kind="started")).appended)
        self.assertTrue(sink.append(_result()).appended)
        self.assertEqual(len(sink), 7)
        self.assertFalse(sink.append(decision.to_dict()).appended)
        self.assertFalse(sink.append(evidence.to_dict()).appended)
        self.assertFalse(sink.append(lease.to_dict()).appended)
        self.assertFalse(sink.append(ledger.to_dict()).appended)
        self.assertFalse(sink.append(approval.to_dict()).appended)
        self.assertFalse(
            sink.append(
                {"run_id": "run-1", "seq": 0, "kind": "started", "payload": {}}
            ).appended
        )
        self.assertFalse(
            sink.append(
                {
                    "task_id": "task-1",
                    "run_id": "run-1",
                    "status": "succeeded",
                    "output": {},
                    "artifacts": [],
                    "error": None,
                }
            ).appended
        )
        self.assertEqual(len(sink), 7)
        for bad in (None, 42, object(), {"unknown": 1}):
            with self.assertRaises(EvidenceValidationError, msg=repr(bad)):
                sink.append(bad)

    def test_get_entry_contains_and_invalid_inputs(self) -> None:
        sink = _sink()
        self.assertFalse(sink.contains(("missing",)))
        self.assertIsNone(sink.get_entry(("missing",)))
        result = sink.append_schedule_decision(_decision())
        self.assertTrue(sink.contains(result.entry.key))
        self.assertIs(sink.get_entry(result.entry.key), result.entry)
        self.assertTrue(sink.contains(result.entry.key))
        with self.assertRaises(EvidenceValidationError):
            sink.get_entry(())
        with self.assertRaises(EvidenceValidationError):
            sink.append_schedule_decision(_decision(), dedupe_key=())
        with self.assertRaises(EvidenceValidationError):
            sink.append_schedule_decision(_decision(), dedupe_key=("",))
        with self.assertRaises(EvidenceValidationError):
            sink.append_schedule_decision(_decision(), metadata={"task_id": "override"})
        self.assertEqual(len(sink), 1)


class SecretSafeEvidenceTests(unittest.TestCase):
    def test_default_scrubber_reads_env_and_export_is_safe(self) -> None:
        secret = "unit-test-env-secret-777777"
        with mock.patch.dict(
            os.environ, {"AIHUB_EVIDENCE_TEST_API_KEY": secret}, clear=False
        ):
            sink = EvidenceSink()
            result = _result(
                output={
                    "text": f"leaked {secret} here",
                    "api_key": "raw-api-key",
                    "Authorization": "Bearer raw-token-123456",
                },
                error="sk-test-not-a-real-credential",
            )
            appended = sink.append_harness_result(result, harness_id="aihub.leaf.coding.v1")
            entry = appended.entry
            payload = entry.payload
            self.assertEqual(
                payload["output"]["text"], "leaked [REDACTED] here"
            )
            self.assertEqual(payload["output"]["api_key"], "[REDACTED]")
            self.assertEqual(payload["output"]["Authorization"], "[REDACTED]")
            self.assertEqual(payload["error"], "[REDACTED]")
            for rendered in (
                json.dumps(entry.to_dict()),
                sink.export_json(),
                sink.export_jsonl(),
            ):
                self.assertNotIn(secret, rendered)
                self.assertNotIn("raw-api-key", rendered)
                self.assertNotIn("raw-token-123456", rendered)
                self.assertNotIn("sk-test-not-a-real-credential", rendered)
                self.assertIn("[REDACTED]", rendered)

    def test_span_export_scrubs_secrets(self) -> None:
        secret = "unit-test-env-secret-888888"
        tracer = Tracer(
            scrubber=SecretScrubber(environ={}, extra_secret_values=[secret]),
            clock=FakeClock(),
        )
        with tracer.start_as_current_span(
            "root",
            seed="secret-span",
            attributes={"api_key": "raw-secret-key", "note": f"value {secret}"},
        ) as span:
            span.add_event("leak", {"token": "raw-token"})
            span.set_status("ERROR", f"failed with {secret}")
        rendered = json.dumps(tracer.spans)
        self.assertNotIn(secret, rendered)
        self.assertNotIn("raw-secret-key", rendered)
        self.assertNotIn("raw-token", rendered)
        self.assertIn("[REDACTED]", rendered)


class ExportAndPersistenceTests(unittest.TestCase):
    def test_in_memory_deterministic_export_and_immutability(self) -> None:
        first = _sink()
        second = _sink()
        _populate(first)
        _populate(second)
        self.assertEqual(first.export_json(), second.export_json())
        self.assertEqual(first.export_jsonl(), second.export_jsonl())
        self.assertEqual(first.snapshot(), second.snapshot())
        self.assertEqual(first.export(), first.export_entries())
        entries = first.export_entries()
        self.assertEqual(
            [entry["sequence"] for entry in entries],
            list(range(1, len(entries) + 1)),
        )
        self.assertEqual(first.snapshot()["cursors"], {"run-1": 1})
        self.assertEqual(first.snapshot()["entry_count"], len(entries))
        self.assertEqual(first.snapshot()["envelope_version"], EVIDENCE_ENVELOPE_VERSION)
        self.assertTrue(all(entry["kind"] in EVIDENCE_KINDS for entry in entries))
        snapshot = first.snapshot()
        snapshot["entries"][0]["payload"]["mutated"] = True
        self.assertNotIn("mutated", first.export_json())
        payload = first.entries[0].payload
        payload["mutated"] = True
        self.assertNotIn("mutated", first.entries[0].payload)
        lines = first.export_jsonl().splitlines()
        self.assertEqual([json.loads(line) for line in lines], entries)
        self.assertEqual(json.loads(first.export_json()), first.snapshot())
        self.assertEqual(first.path, None)

    def test_file_persistence_round_trip_and_state_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "evidence" / "evidence.jsonl"
            sink = EvidenceSink(path=path, scrubber=_scrubber())
            decision = _decision()
            evidence = _plan_evidence()
            lease = _lease()
            ledger = _ledger()
            a0 = _approval()
            a1 = _next_approval(a0)
            trace = TraceContext(
                trace_id=deterministic_trace_id("persist"),
                span_id=deterministic_span_id("persist-span"),
                trace_state="aihub=1",
            )
            sink.append_schedule_decision(decision, trace=trace)
            sink.append_plan_evidence(evidence)
            sink.append_run_event(_event(seq=0, kind="started"))
            sink.append_run_event(_event(seq=1, kind="progress", payload={"step": 1}))
            sink.append_harness_result(_result(output={"text": "ok"}))
            sink.append_budget_ledger(ledger)
            sink.append_lease(lease)
            sink.append_approval_event(a0)
            sink.append_approval_event(a1)
            exported = sink.export_json()
            reloaded = EvidenceSink(path=path, scrubber=_scrubber())
            self.assertEqual(reloaded.export_json(), exported)
            self.assertEqual(len(reloaded), len(sink))
            self.assertEqual(reloaded.last_seq("run-1"), 1)
            self.assertEqual(reloaded.cursor("run-1"), EventCursor("run-1", 1))
            self.assertEqual(reloaded.last_fencing_token("workspace-1"), 7)
            self.assertEqual(reloaded.approval_tail("approval-1"), a1)
            self.assertEqual(
                reloaded.export_entries()[0]["trace_id"], trace.trace_id
            )
            self.assertFalse(reloaded.append_schedule_decision(decision).appended)
            self.assertFalse(reloaded.append_run_event(_event(seq=0, kind="started")).appended)
            self.assertTrue(
                reloaded.append_run_event(_event(seq=2, kind="completed")).appended
            )
            with self.assertRaises(EventGapError):
                reloaded.append_run_event(_event(seq=4, kind="failed"))
            self.assertTrue(
                reloaded.append_approval_event(
                    _next_approval(a1, state="revoked")
                ).appended
            )
            with self.assertRaises(LeaseFencingError):
                reloaded.append_lease(
                    _lease(lease_id="lease-stale", fencing_token=6)
                )
            again = EvidenceSink(path=path, scrubber=_scrubber())
            self.assertEqual(again.export_json(), reloaded.export_json())
            self.assertEqual(path.read_text(encoding="utf-8"), reloaded.export_jsonl())

    def test_file_path_creation_and_invalid_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "nested" / "evidence.jsonl"
            sink = EvidenceSink(path=path, scrubber=_scrubber())
            self.assertEqual(sink.path, path)
            self.assertFalse(path.exists())
            self.assertTrue(sink.append_schedule_decision(_decision()).appended)
            self.assertTrue(path.exists())
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1)
            reloaded = EvidenceSink(path=path, scrubber=_scrubber())
            self.assertEqual(reloaded.export_json(), sink.export_json())
        with self.assertRaises(EvidenceValidationError):
            EvidenceSink(path="", scrubber=_scrubber())  # type: ignore[arg-type]
        with self.assertRaises(EvidenceValidationError):
            EvidenceSink(scrubber=_scrubber(), strict_approval_chain=1)  # type: ignore[arg-type]
        with self.assertRaises(EvidenceValidationError):
            EvidenceSink(scrubber=_scrubber(), strict_lease_fencing=0)  # type: ignore[arg-type]

    def test_corrupt_jsonl_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            bad_json = base / "bad_json.jsonl"
            bad_json.write_text("not-json\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=bad_json, scrubber=_scrubber())
            good_sink = _sink()
            good_sink.append_schedule_decision(_decision())
            line = good_sink.export_jsonl().strip()
            bad_fp = base / "bad_fp.jsonl"
            data = json.loads(line)
            data["fingerprint"] = "sha256:" + "0" * 64
            bad_fp.write_text(json.dumps(data) + "\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=bad_fp, scrubber=_scrubber())
            dup_seq = base / "dup_seq.jsonl"
            dup_seq.write_text(line + "\n" + line + "\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=dup_seq, scrubber=_scrubber())
            bad_seq = base / "bad_seq.jsonl"
            data = json.loads(line)
            data["sequence"] = 2
            bad_seq.write_text(json.dumps(data) + "\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=bad_seq, scrubber=_scrubber())
            raw_payload = {
                "task_id": "task-1",
                "run_id": "run-1",
                "status": "succeeded",
                "output": {"api_key": "raw-value"},
                "artifacts": [],
                "error": None,
            }
            key = ["harness_result", "task-1", "run-1"]
            raw_entry = {
                "envelope_version": EVIDENCE_ENVELOPE_VERSION,
                "sequence": 1,
                "kind": "harness_result",
                "key": key,
                "payload": raw_payload,
                "fingerprint": compute_fingerprint(
                    {
                        "envelope_version": EVIDENCE_ENVELOPE_VERSION,
                        "kind": "harness_result",
                        "key": key,
                        "payload": raw_payload,
                    }
                ),
                "trace_id": None,
                "span_id": None,
                "parent_span_id": None,
                "trace_state": None,
                "trace_flags": None,
            }
            secret_file = base / "secret.jsonl"
            secret_file.write_text(canonical_json(raw_entry) + "\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=secret_file, scrubber=_scrubber())
            event_sink = _sink()
            event_sink.append_run_event(_event(seq=0, kind="started"))
            ev_data = json.loads(event_sink.export_jsonl().strip())
            ev_data["payload"]["seq"] = 1
            ev_data["fingerprint"] = compute_fingerprint(
                {
                    "envelope_version": EVIDENCE_ENVELOPE_VERSION,
                    "kind": "run_event",
                    "key": ev_data["key"],
                    "payload": ev_data["payload"],
                }
            )
            gap_file = base / "gap.jsonl"
            gap_file.write_text(canonical_json(ev_data) + "\n", encoding="utf-8")
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=gap_file, scrubber=_scrubber())
            lease_sink = _sink()
            lease_sink.append_lease(_lease(fencing_token=5))
            lease_sink.append_lease(_lease(lease_id="lease-2", fencing_token=6))
            lease_lines = lease_sink.export_jsonl().splitlines()
            stale_lease = json.loads(lease_lines[1])
            stale_lease["payload"]["fencing_token"] = 4
            stale_lease["fingerprint"] = compute_fingerprint(
                {
                    "envelope_version": EVIDENCE_ENVELOPE_VERSION,
                    "kind": "resource_lease",
                    "key": stale_lease["key"],
                    "payload": stale_lease["payload"],
                }
            )
            lease_file = base / "lease_stale.jsonl"
            lease_file.write_text(
                lease_lines[0] + "\n" + canonical_json(stale_lease) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=lease_file, scrubber=_scrubber())
            approval_sink = _sink()
            a0 = _approval()
            approval_sink.append_approval_event(a0)
            approval_sink.append_approval_event(_next_approval(a0))
            approval_lines = approval_sink.export_jsonl().splitlines()
            gap_approval = json.loads(approval_lines[1])
            gap_approval["payload"]["seq"] = 3
            gap_approval["payload"]["previous_event_fingerprint"] = a0.fingerprint
            gap_approval["fingerprint"] = compute_fingerprint(
                {
                    "envelope_version": EVIDENCE_ENVELOPE_VERSION,
                    "kind": "approval_event",
                    "key": gap_approval["key"],
                    "payload": gap_approval["payload"],
                }
            )
            approval_file = base / "approval_gap.jsonl"
            approval_file.write_text(
                approval_lines[0] + "\n" + canonical_json(gap_approval) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(EvidencePersistenceError):
                EvidenceSink(path=approval_file, scrubber=_scrubber())


class ImportBoundaryTests(unittest.TestCase):
    STDLIB_IMPORTS = {
        "__future__",
        "abc",
        "collections",
        "contextvars",
        "dataclasses",
        "hashlib",
        "json",
        "math",
        "os",
        "pathlib",
        "re",
        "threading",
        "time",
        "typing",
    }
    PROVIDER_ROOTS = (
        "openhands",
        "openai",
        "anthropic",
        "litellm",
        "langgraph",
        "langchain",
        "temporalio",
        "hatchet",
        "dsh",
        "deepseek",
        "google",
        "cohere",
        "mistralai",
        "autogen",
        "crewai",
        "transformers",
        "agno",
        "opentelemetry",
    )

    def _package_file(self, name: str) -> pathlib.Path:
        return pathlib.Path(__file__).resolve().parents[1] / "aihub_control_plane" / name

    @staticmethod
    def _imported_modules(path: pathlib.Path) -> set[str]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    modules.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    modules.add("." * node.level + (node.module or ""))
                else:
                    modules.add(node.module or "")
        return modules

    def test_evidence_module_imports_only_stdlib_and_schemas(self) -> None:
        modules = self._imported_modules(self._package_file("evidence.py"))
        roots = {module.split(".")[0] for module in modules if not module.startswith(".")}
        relative = {module for module in modules if module.startswith(".")}
        self.assertLessEqual(roots, self.STDLIB_IMPORTS)
        self.assertLessEqual(relative, {".schemas"})
        for module in modules:
            for forbidden in self.PROVIDER_ROOTS:
                self.assertNotIn(
                    forbidden, module.lower(), msg=f"provider-like import {module!r}"
                )

    def test_evidence_module_does_not_import_harness_adapters_or_contract(self) -> None:
        modules = self._imported_modules(self._package_file("evidence.py"))
        for forbidden in (
            "harness_contract",
            "aihub_adapters",
            "opentelemetry",
            "openhands",
            "openai",
            "dsh",
        ):
            self.assertFalse(
                any(forbidden in module.lower() for module in modules),
                msg=forbidden,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
