"""Tests for the AIHub control-plane P1 acceptance evaluator and harness registry.

Run with the system Python, from the repository root:

    python3 -B -m unittest discover -s ops/aihub-control-plane/tests \
        -p 'test_acceptance_registry.py' -v
"""
from __future__ import annotations

import ast
import dataclasses
import json
import pathlib
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = PACKAGE_ROOT.parent / "aihub-harness-contract"
for _path in (CONTRACT_ROOT, PACKAGE_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from harness_contract import (  # noqa: E402
    HARNESS_CONTRACT_VERSION,
    ContractViolation,
    Harness,
    HarnessDescriptor,
    HarnessResult,
)
from aihub_control_plane.acceptance import (  # noqa: E402
    ACCEPTANCE_EVALUATOR_VERSION,
    ACCEPTANCE_OPERATORS,
    ACCEPTANCE_VERDICTS,
    VERDICT_ACCEPTANCE_FAILED,
    VERDICT_ACCEPTED,
    VERDICT_CANCELLED,
    VERDICT_HARNESS_FAILED,
    AcceptanceConflictError,
    AcceptanceCriteriaError,
    AcceptanceCriterion,
    AcceptanceError,
    AcceptanceEvaluationError,
    AcceptanceEvaluator,
    AcceptanceVerdict,
    CriterionEvaluation,
    criteria_digest,
    evaluate_acceptance,
    parse_criteria,
    parse_json_path,
    resolve_json_path,
    result_fingerprint,
)
from aihub_control_plane.registry import (  # noqa: E402
    REGISTRY_SNAPSHOT_VERSION,
    STATE_DISABLED,
    STATE_ENABLED,
    STATE_REMOVED,
    HarnessAlreadyRegisteredError,
    HarnessDisabledError,
    HarnessNotFoundError,
    HarnessRegistration,
    HarnessRegistry,
    HarnessRemovedError,
    HarnessReplacementError,
    HarnessUnavailableError,
    RegistryError,
    compute_descriptor_digest,
    compute_scheduler_view_digest,
    descriptor_digest,
    descriptor_snapshot,
    scheduler_view_digest,
)
from aihub_control_plane.schemas import compute_fingerprint  # noqa: E402


def _output() -> dict[str, Any]:
    return {
        "text": "PASS: all green",
        "score": 0.92,
        "count": 3,
        "tags": ["unit", "integration"],
        "flags": {"ok": True, "retries": 2},
        "nested": {"items": [{"name": "alpha"}, {"name": "beta"}]},
        "empty": None,
    }


def _result(**overrides: Any) -> HarnessResult:
    values: dict[str, Any] = {
        "task_id": "task-1",
        "run_id": "run-1",
        "status": "succeeded",
        "output": _output(),
        "artifacts": ("artifact://run-1/report.json",),
    }
    values.update(overrides)
    return HarnessResult(**values)


def _descriptor(**overrides: Any) -> HarnessDescriptor:
    values: dict[str, Any] = {
        "harness_id": "aihub.leaf.test.v1",
        "backend": "dsh",
        "contract_version": HARNESS_CONTRACT_VERSION,
        "task_kinds": ("leaf_coding_task",),
        "input_schema": "aihub://schemas/test-input/v1",
        "output_schema": "aihub://schemas/test-output/v1",
        "capability_tags": ("coding-agent", "local-workspace"),
        "implementation_digest": "sha256:" + "a" * 64,
        "notes": "initial registration",
    }
    values.update(overrides)
    return HarnessDescriptor(**values)


def _descriptor_mapping(**overrides: Any) -> dict[str, Any]:
    data = descriptor_snapshot(_descriptor())
    data.update(overrides)
    return data


def _evaluation(verdict: AcceptanceVerdict, criterion_id: str) -> CriterionEvaluation:
    for evaluation in verdict.criteria:
        if evaluation.criterion_id == criterion_id:
            return evaluation
    raise AssertionError(f"criterion {criterion_id!r} not found in verdict")


class FakeHarness:
    """In-memory fake satisfying the Harness protocol; registry never calls it."""

    def __init__(self, descriptor: HarnessDescriptor, label: str = "fake") -> None:
        self._descriptor = descriptor
        self.label = label
        self.calls: list[str] = []

    def describe(self) -> HarnessDescriptor:
        self.calls.append("describe")
        return self._descriptor

    def start(self, task: Any) -> str:
        self.calls.append("start")
        return f"{self.label}-run"

    def events(self, run_id: str) -> tuple[Any, ...]:
        self.calls.append("events")
        return ()

    def result(self, run_id: str) -> HarnessResult:
        self.calls.append("result")
        return HarnessResult(
            task_id="task-1",
            run_id=run_id,
            status="succeeded",
            output={"text": "ok"},
        )

    def cancel(self, run_id: str) -> None:
        self.calls.append("cancel")


class AcceptanceOperatorTests(unittest.TestCase):
    def test_equality_threshold_exists_in_and_contains_pass(self) -> None:
        criteria = [
            {"criterion_id": "eq_text", "selector": "$.text", "operator": "eq", "expected": "PASS: all green"},
            {"criterion_id": "eq_bool", "selector": "$.flags.ok", "operator": "eq", "expected": True},
            {"criterion_id": "gte_score", "selector": "score", "operator": "gte", "expected": 0.9},
            {"criterion_id": "lt_count", "selector": "count", "operator": "lt", "threshold": 5},
            {"criterion_id": "exists_nested", "selector": "$.nested.items[0].name", "operator": "exists"},
            {"criterion_id": "missing_not_exists", "selector": "$.nope", "operator": "not_exists"},
            {"criterion_id": "in_tags", "selector": "$.tags", "operator": "in", "expected": [["unit", "integration"], ["other"]]},
            {"criterion_id": "contains_text", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "contains_list", "selector": "$.tags", "operator": "contains", "expected": "unit"},
            {"criterion_id": "contains_dict", "selector": "$.flags", "operator": "contains", "expected": "ok"},
            {"criterion_id": "ne_score", "selector": "$.score", "operator": "ne", "expected": 0.1},
            {"criterion_id": "not_contains", "selector": "$.text", "operator": "not_contains", "expected": "FAIL"},
            {"criterion_id": "not_in", "selector": "$.count", "operator": "not_in", "expected": [1, 2]},
            {"criterion_id": "bracket_key", "selector": "$['text']", "operator": "contains", "expected": "green"},
            {"criterion_id": "root_eq", "selector": "$", "operator": "eq", "expected": _output()},
        ]
        verdict = evaluate_acceptance(_result(), criteria)
        self.assertTrue(verdict.accepted)
        self.assertEqual(verdict.verdict, VERDICT_ACCEPTED)
        self.assertEqual(verdict.harness_status, "succeeded")
        self.assertEqual(verdict.failed_criteria, ())
        self.assertEqual(len(verdict.criteria), len(criteria))
        self.assertTrue(all(evaluation.passed for evaluation in verdict.criteria))
        self.assertEqual(
            [evaluation.criterion_id for evaluation in verdict.criteria],
            sorted(item["criterion_id"] for item in criteria),
        )

    def test_bool_number_and_type_strictness(self) -> None:
        result = _result(
            output={
                "flag": True,
                "one": 1,
                "float_one": 1.0,
                "score": "high",
                "text": "abc",
            }
        )
        criteria = [
            {"criterion_id": "bool_is_not_one", "selector": "$.flag", "operator": "eq", "expected": 1},
            {"criterion_id": "one_equals_float", "selector": "$.one", "operator": "eq", "expected": 1.0},
            {"criterion_id": "float_equals_one", "selector": "$.float_one", "operator": "eq", "expected": 1},
            {"criterion_id": "threshold_type", "selector": "$.score", "operator": "gte", "expected": 1},
            {"criterion_id": "contains_type", "selector": "$.text", "operator": "contains", "expected": 1},
        ]
        verdict = evaluate_acceptance(result, criteria)
        self.assertEqual(verdict.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertFalse(verdict.accepted)
        self.assertEqual(
            verdict.failed_criteria,
            ("bool_is_not_one", "contains_type", "threshold_type"),
        )
        self.assertEqual(_evaluation(verdict, "bool_is_not_one").reason, "value_mismatch")
        self.assertTrue(_evaluation(verdict, "one_equals_float").passed)
        self.assertTrue(_evaluation(verdict, "float_equals_one").passed)
        self.assertEqual(_evaluation(verdict, "threshold_type").reason, "type_mismatch")
        self.assertEqual(_evaluation(verdict, "contains_type").reason, "type_mismatch")

    def test_exists_treats_null_as_absent_and_missing_fields_fail_closed(self) -> None:
        result = _result(
            output={
                "empty": None,
                "present": 0,
                "nested": {"x": None},
                "items": [{"name": "alpha"}],
            }
        )
        criteria = [
            {"criterion_id": "exists_empty", "selector": "$.empty", "operator": "exists"},
            {"criterion_id": "exists_zero", "selector": "$.present", "operator": "exists"},
            {"criterion_id": "exists_nested_null", "selector": "$.nested.x", "operator": "exists"},
            {"criterion_id": "not_exists_empty", "selector": "$.empty", "operator": "not_exists"},
            {"criterion_id": "exists_missing", "selector": "$.missing.deep", "operator": "exists"},
            {"criterion_id": "not_exists_missing", "selector": "$.missing", "operator": "not_exists"},
            {"criterion_id": "eq_missing", "selector": "$.missing", "operator": "eq", "expected": "x"},
            {"criterion_id": "contains_missing", "selector": "$.missing", "operator": "contains", "expected": "x"},
            {"criterion_id": "in_missing", "selector": "$.missing", "operator": "in", "expected": ["x"]},
            {"criterion_id": "index_out_of_range", "selector": "$.items[5].name", "operator": "exists"},
            {"criterion_id": "wrong_container_index", "selector": "$.nested[0]", "operator": "exists"},
        ]
        verdict = evaluate_acceptance(result, criteria)
        self.assertEqual(verdict.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(
            verdict.failed_criteria,
            (
                "contains_missing",
                "eq_missing",
                "exists_empty",
                "exists_missing",
                "exists_nested_null",
                "in_missing",
                "index_out_of_range",
                "wrong_container_index",
            ),
        )
        for criterion_id in (
            "contains_missing",
            "eq_missing",
            "exists_empty",
            "exists_missing",
            "in_missing",
            "index_out_of_range",
        ):
            self.assertEqual(_evaluation(verdict, criterion_id).reason, "missing_field")
        self.assertEqual(
            _evaluation(verdict, "exists_nested_null").reason, "missing_field"
        )
        self.assertEqual(
            _evaluation(verdict, "wrong_container_index").reason, "missing_field"
        )
        self.assertTrue(_evaluation(verdict, "exists_zero").passed)
        self.assertTrue(_evaluation(verdict, "not_exists_empty").passed)
        self.assertTrue(_evaluation(verdict, "not_exists_missing").passed)

    def test_threshold_boundaries(self) -> None:
        result = _result(output={"low": 0, "high": 10})
        criteria = [
            {"criterion_id": "gt_pass", "selector": "$.high", "operator": "gt", "expected": 0},
            {"criterion_id": "gt_fail", "selector": "$.high", "operator": "gt", "expected": 10},
            {"criterion_id": "gte_pass", "selector": "$.low", "operator": "gte", "expected": 0},
            {"criterion_id": "lt_fail", "selector": "$.low", "operator": "lt", "expected": 0},
            {"criterion_id": "lte_pass", "selector": "$.high", "operator": "lte", "expected": 10},
        ]
        verdict = evaluate_acceptance(result, criteria)
        self.assertEqual(verdict.failed_criteria, ("gt_fail", "lt_fail"))
        self.assertEqual(
            set(ACCEPTANCE_OPERATORS),
            {
                "eq", "ne", "gt", "gte", "lt", "lte",
                "exists", "not_exists", "in", "not_in",
                "contains", "not_contains",
            },
        )


class AcceptanceCriteriaValidationTests(unittest.TestCase):
    def test_free_text_and_malformed_criteria_rejected(self) -> None:
        valid_result = _result()
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(["unit tests pass"])
        with self.assertRaises(AcceptanceCriteriaError):
            evaluate_acceptance(valid_result, ["unit tests pass"])
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria([])
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(None)  # type: ignore[arg-type]
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(
                {
                    "criterion_id": "not-a-list",
                    "selector": "$.text",
                    "operator": "exists",
                }
            )
        bad_criteria = [
            ("unknown field", {"criterion_id": "a", "selector": "$.text", "operator": "exists", "bogus": 1}),
            ("unknown operator", {"criterion_id": "a", "selector": "$.text", "operator": "regex", "expected": ".*"}),
            ("eq missing expected", {"criterion_id": "a", "selector": "$.text", "operator": "eq"}),
            ("exists with expected", {"criterion_id": "a", "selector": "$.text", "operator": "exists", "expected": "x"}),
            ("in non-list expected", {"criterion_id": "a", "selector": "$.text", "operator": "in", "expected": "x"}),
            ("threshold non-number", {"criterion_id": "a", "selector": "$.score", "operator": "gt", "expected": "1"}),
            ("malformed selector", {"criterion_id": "a", "selector": "$.items[", "operator": "exists"}),
            ("empty selector", {"criterion_id": "a", "selector": "  ", "operator": "exists"}),
            ("artifact-only comparison", {"criterion_id": "a", "artifact_ids": ["a"], "operator": "eq", "expected": "x"}),
            ("artifact-only not_exists", {"criterion_id": "a", "artifact_ids": ["a"], "operator": "not_exists"}),
            ("no selector or artifact", {"criterion_id": "a", "operator": "exists"}),
            ("unknown predicate key", {"criterion_id": "a", "selector": "$.x", "predicate": {"op": "eq", "value": 1, "bogus": 2}}),
            ("ambiguous selector alias", {"criterion_id": "a", "selector": "$.x", "path": "$.y", "operator": "exists"}),
            ("ambiguous predicate/operator", {"criterion_id": "a", "selector": "$.x", "predicate": "exists", "operator": "exists"}),
            ("predicate/operator conflict", {"criterion_id": "a", "selector": "$.x", "operator": "exists", "predicate": {"operator": "exists"}}),
            ("non-json expected", {"criterion_id": "a", "selector": "$.x", "operator": "eq", "expected": object()}),
            ("blank criterion_id", {"criterion_id": "  ", "selector": "$.x", "operator": "exists"}),
            ("non-bool required", {"criterion_id": "a", "selector": "$.x", "operator": "exists", "required": "yes"}),
            ("duplicate artifact ids", {"criterion_id": "a", "artifact_ids": ["a", "a"]}),
            ("bad artifact type", {"criterion_id": "a", "artifact_ids": [1]}),
            ("bad evaluator mapping", {"criterion_id": "a", "selector": "$.x", "operator": "exists", "evaluator": {"name": "x", "bogus": 1}}),
            ("evaluator conflict", {"criterion_id": "a", "selector": "$.x", "operator": "exists", "evaluator": "x", "evaluator_name": "y"}),
        ]
        for label, criterion in bad_criteria:
            with self.subTest(label):
                with self.assertRaises(AcceptanceCriteriaError):
                    parse_criteria([criterion])

        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(
                [
                    {"criterion_id": "same", "selector": "$.text", "operator": "exists"},
                    {"criterion_id": "same", "selector": "$.score", "operator": "exists"},
                ]
            )
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(
                [
                    {
                        "criterion_id": "optional",
                        "selector": "$.text",
                        "operator": "exists",
                        "required": False,
                    }
                ]
            )
        with self.assertRaises(AcceptanceCriteriaError):
            parse_criteria(
                [
                    {"criterion_id": "a", "selector": "$.x", "operator": "eq", "expected": float("nan")}
                ]
            )

        with self.assertRaises(AcceptanceCriteriaError):
            AcceptanceCriterion("a", "$.x", "eq")
        with self.assertRaises(AcceptanceCriteriaError):
            AcceptanceCriterion("a")

    def test_mapping_aliases_predicate_forms_and_roundtrip(self) -> None:
        criteria = [
            {"id": "a", "path": "$.score", "predicate": "gte", "threshold": 0.9},
            {"criterion_id": "b", "selector": "$.text", "predicate": {"operator": "contains", "value": "PASS"}},
            {"criterion_id": "c", "json_path": "$.flags.ok", "operator": "eq", "value": True, "required": False},
            {"criterion_id": "d", "selector": "$.count", "op": ">=", "operand": 3, "evaluator": {"name": "custom", "version": "2"}},
            {"criterion_id": "e", "selector": "$.tags[0]", "operator": "in", "threshold": ["unit", "other"]},
        ]
        verdict = evaluate_acceptance(_result(), criteria)
        self.assertTrue(verdict.accepted)
        self.assertEqual(_evaluation(verdict, "d").evaluator_name, "custom")
        self.assertEqual(_evaluation(verdict, "d").evaluator_version, "2")
        self.assertEqual(_evaluation(verdict, "a").evaluator_name, "structured_predicate")

        parsed = parse_criteria(criteria)
        self.assertEqual([item.criterion_id for item in parsed], ["a", "b", "c", "d", "e"])
        for criterion in parsed:
            self.assertEqual(AcceptanceCriterion.from_mapping(criterion.to_dict()), criterion)
        json.dumps([criterion.to_dict() for criterion in parsed])

    def test_required_vs_optional_criteria(self) -> None:
        optional_failure = [
            {"criterion_id": "req", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "opt", "selector": "$.text", "operator": "contains", "expected": "NOPE", "required": False},
        ]
        verdict = evaluate_acceptance(_result(), optional_failure)
        self.assertTrue(verdict.accepted)
        self.assertEqual(verdict.failed_criteria, ())
        self.assertFalse(_evaluation(verdict, "opt").passed)
        self.assertEqual(_evaluation(verdict, "opt").reason, "value_mismatch")

        required_failure = [
            {"criterion_id": "req", "selector": "$.text", "operator": "contains", "expected": "NOPE"},
            {"criterion_id": "opt", "selector": "$.text", "operator": "contains", "expected": "PASS", "required": False},
        ]
        verdict = evaluate_acceptance(_result(), required_failure)
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(verdict.failed_criteria, ("req",))

    def test_criteria_order_does_not_change_evidence(self) -> None:
        criteria_a = [
            {"criterion_id": "a", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "b", "selector": "$.score", "operator": "gte", "expected": 0.9},
            {"criterion_id": "c", "selector": "$.count", "operator": "lt", "expected": 5},
        ]
        criteria_b = list(reversed(criteria_a))
        first = evaluate_acceptance(_result(), criteria_a)
        second = evaluate_acceptance(_result(), criteria_b)
        self.assertEqual(first, second)
        self.assertEqual(first.evidence_id, second.evidence_id)
        self.assertEqual(first.criteria_digest, second.criteria_digest)
        self.assertEqual(criteria_digest(criteria_a), criteria_digest(criteria_b))

    def test_succeeded_with_failed_criterion_is_acceptance_failed_not_harness_error(self) -> None:
        criteria = [
            {"criterion_id": "c1", "selector": "$.text", "operator": "eq", "expected": "PASS"}
        ]
        verdict = evaluate_acceptance(_result(output={"text": "FAIL"}), criteria)
        self.assertEqual(verdict.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(verdict.verdict, "acceptance_failed")
        self.assertNotEqual(verdict.verdict, VERDICT_HARNESS_FAILED)
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.harness_status, "succeeded")
        self.assertEqual(verdict.failed_criteria, ("c1",))
        self.assertIsNone(verdict.harness_error)

    def test_failed_and_cancelled_results_are_not_accepted(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        failed_result = _result(status="failed", error="harness exploded")
        failed = evaluate_acceptance(failed_result, criteria)
        self.assertEqual(failed.verdict, VERDICT_HARNESS_FAILED)
        self.assertFalse(failed.accepted)
        self.assertEqual(failed.harness_status, "failed")
        self.assertEqual(failed.harness_error, "harness exploded")

        cancelled_result = _result(status="cancelled", error=None)
        cancelled = evaluate_acceptance(cancelled_result, criteria)
        self.assertEqual(cancelled.verdict, VERDICT_CANCELLED)
        self.assertFalse(cancelled.accepted)
        self.assertEqual(cancelled.harness_status, "cancelled")
        self.assertIsNone(cancelled.harness_error)
        self.assertEqual(set(ACCEPTANCE_VERDICTS), {"accepted", "acceptance_failed", "harness_failed", "cancelled"})

    def test_result_type_validation_and_non_json_output(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        with self.assertRaises(AcceptanceEvaluationError):
            evaluate_acceptance("not-a-result", criteria)  # type: ignore[arg-type]
        with self.assertRaises(AcceptanceEvaluationError):
            result_fingerprint(_result(output={"bad": object()}))  # type: ignore[arg-type]
        bad_result = _result(output={"bad": object()})  # type: ignore[arg-type]
        with self.assertRaises(AcceptanceEvaluationError):
            evaluate_acceptance(bad_result, criteria)
        with self.assertRaises(AcceptanceCriteriaError):
            evaluate_acceptance(_result(), criteria, evaluator_name=" ")
        with self.assertRaises(AcceptanceCriteriaError):
            AcceptanceEvaluator(evaluator_version="")

    def test_json_path_parser_and_resolver(self) -> None:
        self.assertEqual(parse_json_path("$"), ())
        self.assertEqual(parse_json_path("text"), ("text",))
        self.assertEqual(parse_json_path("$.text"), ("text",))
        self.assertEqual(parse_json_path("$.nested.items[0].name"), ("nested", "items", 0, "name"))
        self.assertEqual(parse_json_path("$['weird-key']"), ("weird-key",))
        self.assertEqual(parse_json_path('$["k"]'), ("k",))
        self.assertEqual(parse_json_path("$.a[1]['b']"), ("a", 1, "b"))
        invalid_paths = [
            "",
            "   ",
            "$.",
            "$x",
            "$.a..b",
            "$.a[",
            "$.a[-1]",
            "$.a[]",
            "$['x]",
            "a[0]b",
            "$[abc]",
        ]
        for path in invalid_paths:
            with self.subTest(path=path):
                with self.assertRaises(AcceptanceCriteriaError):
                    parse_json_path(path)

        output = {"text": "x", "empty": None, "items": [{"name": "a"}], "nested": {"k": 1}}
        self.assertEqual(resolve_json_path(output, "$"), (True, output))
        self.assertEqual(resolve_json_path(output, "$.items[0].name"), (True, "a"))
        self.assertEqual(resolve_json_path(output, "$.empty"), (True, None))
        self.assertEqual(resolve_json_path(output, "$.missing"), (False, None))
        self.assertEqual(resolve_json_path(output, "$.items[5]"), (False, None))
        self.assertEqual(resolve_json_path(output, "$.items.name"), (False, None))
        with self.assertRaises(AcceptanceEvaluationError):
            resolve_json_path(["not", "a", "mapping"], "$")  # type: ignore[arg-type]

    def test_verdict_roundtrip_and_tamper_rejection(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "score", "selector": "$.score", "operator": "gte", "expected": 0.9},
        ]
        verdict = evaluate_acceptance(_result(), criteria)
        data = verdict.to_dict()
        self.assertEqual(data["evidence_id"], verdict.evidence_id)
        self.assertEqual(data["evidence_id"], verdict.fingerprint)
        self.assertEqual(verdict.evidence, data)
        self.assertEqual(
            verdict.replay_key,
            ("task-1", "run-1", ACCEPTANCE_EVALUATOR_VERSION),
        )
        self.assertTrue(json.dumps(data))
        roundtrip = AcceptanceVerdict.from_dict(json.loads(json.dumps(data)))
        self.assertEqual(roundtrip, verdict)
        self.assertEqual(roundtrip.evidence_id, verdict.evidence_id)

        tampered = dict(data)
        tampered["evidence_id"] = "sha256:" + "0" * 64
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = json.loads(json.dumps(data))
        tampered["criteria"][0]["actual"] = "tampered"
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = json.loads(json.dumps(data))
        tampered["verdict"] = VERDICT_HARNESS_FAILED
        tampered["accepted"] = False
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = dict(data)
        tampered["schema_version"] = "aihub.acceptance.v2"
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = dict(data)
        tampered["unexpected"] = 1
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = dict(data)
        del tampered["criteria"]
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        tampered = json.loads(json.dumps(data))
        tampered["failed_criteria"] = ["text"]
        with self.assertRaises(AcceptanceError):
            AcceptanceVerdict.from_dict(tampered)

        with self.assertRaises(dataclasses.FrozenInstanceError):
            verdict.verdict = VERDICT_HARNESS_FAILED  # type: ignore[misc]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            verdict.criteria[0].criterion_id = "mutated"  # type: ignore[misc]

    def test_result_fingerprint_and_criteria_digest_are_deterministic(self) -> None:
        first = _result()
        second = _result()
        changed = _result(output={**_output(), "text": "changed"})
        self.assertEqual(result_fingerprint(first), result_fingerprint(second))
        self.assertNotEqual(result_fingerprint(first), result_fingerprint(changed))
        self.assertTrue(result_fingerprint(first).startswith("sha256:"))

        criteria = [
            {"criterion_id": "a", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "b", "selector": "$.score", "operator": "gte", "expected": 0.9},
        ]
        changed_criteria = [
            {"criterion_id": "a", "selector": "$.text", "operator": "contains", "expected": "FAIL"},
            criteria[1],
        ]
        self.assertEqual(criteria_digest(criteria), criteria_digest(list(reversed(criteria))))
        self.assertNotEqual(criteria_digest(criteria), criteria_digest(changed_criteria))


class AcceptanceArtifactTests(unittest.TestCase):
    def test_required_artifacts_fail_closed_globally(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        missing = evaluate_acceptance(
            _result(artifacts=()),
            criteria,
            required_artifacts=["artifact://required/report.json"],
        )
        self.assertEqual(missing.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertFalse(missing.accepted)
        self.assertEqual(
            missing.missing_artifacts, ("artifact://required/report.json",)
        )
        self.assertEqual(missing.failed_criteria, ())
        self.assertTrue(all(evaluation.passed for evaluation in missing.criteria))

        present = evaluate_acceptance(
            _result(artifacts=("artifact://required/report.json",)),
            criteria,
            required_artifacts=("artifact://required/report.json",),
        )
        self.assertTrue(present.accepted)
        self.assertEqual(present.missing_artifacts, ())
        self.assertEqual(present.verdict, VERDICT_ACCEPTED)

    def test_criterion_artifact_ids_fail_closed(self) -> None:
        criteria = [
            {
                "criterion_id": "report",
                "selector": "$.text",
                "operator": "contains",
                "expected": "PASS",
                "artifact_ids": ["artifact://a", "artifact://b"],
            },
            {"criterion_id": "plain", "selector": "$.text", "operator": "contains", "expected": "PASS"},
        ]
        missing_both = evaluate_acceptance(_result(artifacts=()), criteria)
        self.assertEqual(missing_both.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(missing_both.failed_criteria, ("report",))
        evaluation = _evaluation(missing_both, "report")
        self.assertFalse(evaluation.passed)
        self.assertEqual(evaluation.missing_artifacts, ("artifact://a", "artifact://b"))
        self.assertEqual(evaluation.reason, "missing_artifact")
        self.assertTrue(_evaluation(missing_both, "plain").passed)

        missing_one = evaluate_acceptance(_result(artifacts=("artifact://a",)), criteria)
        self.assertFalse(missing_one.accepted)
        self.assertEqual(
            _evaluation(missing_one, "report").missing_artifacts, ("artifact://b",)
        )

        present = evaluate_acceptance(
            _result(artifacts=("artifact://a", "artifact://b")), criteria
        )
        self.assertTrue(present.accepted)
        self.assertTrue(_evaluation(present, "report").passed)
        self.assertEqual(_evaluation(present, "report").reason, "ok")

    def test_artifact_only_criterion(self) -> None:
        criteria = [{"criterion_id": "artifact_only", "artifact_id": "artifact://x"}]
        missing = evaluate_acceptance(_result(artifacts=()), criteria)
        evaluation = _evaluation(missing, "artifact_only")
        self.assertEqual(missing.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(missing.failed_criteria, ("artifact_only",))
        self.assertFalse(evaluation.passed)
        self.assertIsNone(evaluation.selector)
        self.assertEqual(evaluation.operator, "exists")
        self.assertFalse(evaluation.actual_present)
        self.assertFalse(evaluation.expected_provided)
        self.assertEqual(evaluation.reason, "missing_artifact")
        self.assertEqual(evaluation.missing_artifacts, ("artifact://x",))

        present = evaluate_acceptance(
            _result(artifacts=("artifact://x",)), criteria
        )
        self.assertTrue(present.accepted)
        self.assertTrue(_evaluation(present, "artifact_only").passed)
        self.assertEqual(_evaluation(present, "artifact_only").reason, "ok")

    def test_combined_path_and_artifact_requires_both(self) -> None:
        criteria = [
            {
                "criterion_id": "both",
                "selector": "$.text",
                "operator": "eq",
                "expected": "PASS",
                "artifact_ids": ["artifact://x"],
            }
        ]
        failed = evaluate_acceptance(_result(output={"text": "FAIL"}, artifacts=()), criteria)
        evaluation = _evaluation(failed, "both")
        self.assertFalse(evaluation.passed)
        self.assertEqual(evaluation.reason, "value_mismatch,missing_artifact")
        self.assertEqual(evaluation.missing_artifacts, ("artifact://x",))
        self.assertEqual(failed.failed_criteria, ("both",))

        passed = evaluate_acceptance(
            _result(output={"text": "PASS"}, artifacts=("artifact://x",)), criteria
        )
        self.assertTrue(passed.accepted)

    def test_evaluator_default_required_artifacts(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        evaluator = AcceptanceEvaluator(required_artifacts=("artifact://default.json",))
        missing = evaluator.evaluate(_result(artifacts=()), criteria)
        self.assertEqual(missing.verdict, VERDICT_ACCEPTANCE_FAILED)
        self.assertEqual(missing.missing_artifacts, ("artifact://default.json",))
        self.assertEqual(len(evaluator), 1)
        with self.assertRaises(AcceptanceConflictError):
            evaluator.evaluate(
                _result(artifacts=()),
                criteria,
                required_artifacts=("artifact://extra.json",),
            )

        evaluator2 = AcceptanceEvaluator(required_artifacts=("artifact://default.json",))
        present = evaluator2.evaluate(
            _result(artifacts=("artifact://default.json", "artifact://extra.json")),
            criteria,
            required_artifacts=("artifact://extra.json",),
        )
        self.assertTrue(present.accepted)
        self.assertEqual(
            present.required_artifacts,
            ("artifact://default.json", "artifact://extra.json"),
        )
        self.assertEqual(present.missing_artifacts, ())


class AcceptanceEvaluatorTests(unittest.TestCase):
    def test_replay_is_idempotent_and_stores_one_record(self) -> None:
        evaluator = AcceptanceEvaluator()
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"},
            {"criterion_id": "score", "selector": "$.score", "operator": "gte", "expected": 0.9},
        ]
        first = evaluator.evaluate(_result(), criteria)
        second = evaluator.evaluate(_result(), criteria)
        self.assertIs(first, second)
        self.assertEqual(first.evidence_id, second.evidence_id)
        self.assertEqual(len(evaluator), 1)
        self.assertEqual(evaluator.records, (first,))
        self.assertEqual(evaluator.export_evidence(), [first.to_dict()])
        self.assertIs(evaluator.get_verdict("task-1", "run-1"), first)
        self.assertIsNone(evaluator.get_verdict("task-1", "other-run"))
        self.assertIsNone(evaluator.get_verdict("task-1", "run-1", "other-version"))
        self.assertTrue(json.dumps(evaluator.export_evidence()))

    def test_replay_conflict_for_same_key_with_different_request(self) -> None:
        evaluator = AcceptanceEvaluator()
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        result = _result()
        stored = evaluator.evaluate(result, criteria)
        with self.assertRaises(AcceptanceConflictError):
            evaluator.evaluate(
                result,
                [
                    {
                        "criterion_id": "text",
                        "selector": "$.text",
                        "operator": "contains",
                        "expected": "FAIL",
                    }
                ],
            )
        with self.assertRaises(AcceptanceConflictError):
            evaluator.evaluate(
                _result(output={**_output(), "text": "DIFFERENT"}), criteria
            )
        with self.assertRaises(AcceptanceConflictError):
            evaluator.evaluate(
                result, criteria, required_artifacts=("artifact://extra",)
            )
        self.assertEqual(len(evaluator), 1)
        self.assertIs(evaluator.get_verdict("task-1", "run-1"), stored)

    def test_new_evaluator_version_creates_new_record(self) -> None:
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        first = AcceptanceEvaluator(evaluator_version="v1").evaluate(_result(), criteria)
        second = AcceptanceEvaluator(evaluator_version="v2").evaluate(_result(), criteria)
        self.assertTrue(first.accepted and second.accepted)
        self.assertEqual(first.evaluator_version, "v1")
        self.assertEqual(second.evaluator_version, "v2")
        self.assertEqual(first.replay_key, ("task-1", "run-1", "v1"))
        self.assertEqual(second.replay_key, ("task-1", "run-1", "v2"))
        self.assertNotEqual(first.evidence_id, second.evidence_id)

    def test_invalid_criteria_record_nothing(self) -> None:
        evaluator = AcceptanceEvaluator()
        with self.assertRaises(AcceptanceCriteriaError):
            evaluator.evaluate(_result(), ["free text"])
        self.assertEqual(len(evaluator), 0)
        self.assertEqual(evaluator.records, ())
        self.assertEqual(evaluator.export_evidence(), [])

    def test_concurrent_replays_return_one_record(self) -> None:
        evaluator = AcceptanceEvaluator()
        result = _result()
        criteria = [
            {"criterion_id": "text", "selector": "$.text", "operator": "contains", "expected": "PASS"}
        ]
        with ThreadPoolExecutor(max_workers=8) as pool:
            verdicts = list(
                pool.map(lambda _: evaluator.evaluate(result, criteria), range(16))
            )
        self.assertEqual(len(evaluator), 1)
        self.assertTrue(all(verdict is verdicts[0] for verdict in verdicts))


class RegistryRegistrationTests(unittest.TestCase):
    def test_register_stores_snapshot_digest_and_opaque_ref(self) -> None:
        descriptor = _descriptor()
        fake = FakeHarness(descriptor)
        self.assertIsInstance(fake, Harness)
        registry = HarnessRegistry()
        registration = registry.register(descriptor, fake)
        self.assertEqual(registration.harness_id, descriptor.harness_id)
        self.assertEqual(registration.state, STATE_ENABLED)
        self.assertEqual(registration.revision, 1)
        self.assertIs(registration.descriptor, descriptor)
        self.assertIs(registration.implementation_ref, fake)
        self.assertEqual(registration.descriptor_digest, descriptor_digest(descriptor))
        self.assertEqual(registration.descriptor_digest, compute_descriptor_digest(descriptor))
        self.assertEqual(registration.snapshot_digest, registration.descriptor_digest)
        self.assertEqual(
            registration.scheduler_view_digest, scheduler_view_digest(descriptor)
        )
        self.assertEqual(
            registration.scheduler_view_digest,
            compute_scheduler_view_digest(descriptor),
        )
        self.assertIs(registry.resolve(descriptor.harness_id), fake)
        self.assertIs(registry.resolve_registration(descriptor.harness_id), registration)
        self.assertIs(registry.get(descriptor.harness_id), registration)
        self.assertIs(registry.get_registration(descriptor.harness_id), registration)
        self.assertEqual(registry.descriptor(descriptor.harness_id), descriptor)
        self.assertEqual(registry.state(descriptor.harness_id), STATE_ENABLED)
        self.assertEqual(
            registry.snapshot_digest(descriptor.harness_id), registration.descriptor_digest
        )
        self.assertEqual(
            registry.scheduler_view_digest(descriptor.harness_id),
            registration.scheduler_view_digest,
        )
        self.assertEqual(fake.calls, [])
        self.assertEqual(len(registry), 1)
        self.assertIn(descriptor.harness_id, registry)

        evidence = registration.to_dict()
        self.assertNotIn("implementation_ref", evidence)
        self.assertEqual(evidence["schema_version"], REGISTRY_SNAPSHOT_VERSION)
        self.assertEqual(evidence["descriptor"], descriptor_snapshot(descriptor))
        self.assertEqual(evidence["descriptor"]["backend"], "dsh")
        self.assertEqual(
            evidence["descriptor"]["implementation_digest"], "sha256:" + "a" * 64
        )
        self.assertEqual(evidence["descriptor"]["notes"], "initial registration")
        self.assertTrue(json.dumps(evidence))

        snapshot = registry.snapshot()
        payload = {key: value for key, value in snapshot.items() if key != "snapshot_digest"}
        self.assertEqual(snapshot["snapshot_digest"], compute_fingerprint(payload))
        self.assertEqual(snapshot, registry.snapshot())
        self.assertNotIn("implementation_ref", json.dumps(snapshot))

        with self.assertRaises(dataclasses.FrozenInstanceError):
            registration.state = STATE_DISABLED  # type: ignore[misc]

    def test_descriptor_mapping_registration_and_validation(self) -> None:
        registry = HarnessRegistry()
        mapping = _descriptor_mapping(
            task_kinds=["leaf_coding_task", "second"],
            capability_tags=["coding-agent"],
        )
        registration = registry.register(mapping, "ref://fake")
        self.assertEqual(registration.descriptor.task_kinds, ("leaf_coding_task", "second"))
        self.assertEqual(registration.descriptor.capability_tags, ("coding-agent",))
        self.assertEqual(registry.resolve(registration.harness_id), "ref://fake")
        self.assertEqual(len(registry), 1)

        invalid_mappings = [
            {key: value for key, value in _descriptor_mapping().items() if key != "backend"},
            {**_descriptor_mapping(), "bogus": 1},
            _descriptor_mapping(task_kinds="leaf_coding_task"),
            _descriptor_mapping(contract_version="aihub.harness.v2"),
            _descriptor_mapping(harness_id="   "),
        ]
        for mapping in invalid_mappings:
            with self.subTest(mapping=mapping):
                with self.assertRaises(ContractViolation):
                    registry.register(mapping, "ref://other")
        self.assertEqual(len(registry), 1)

        with self.assertRaises(RegistryError):
            registry.register("not-a-descriptor", "ref")  # type: ignore[arg-type]
        with self.assertRaises(RegistryError):
            registry.register(_descriptor(harness_id="other"), None)
        with self.assertRaises(RegistryError):
            registry.register(_descriptor(harness_id="other"), "   ")
        self.assertEqual(len(registry), 1)
        with self.assertRaises(RegistryError):
            HarnessRegistration(
                harness_id="h",
                descriptor=_descriptor(harness_id="different"),
                implementation_ref=object(),
            )

    def test_duplicate_register_rejected_and_preserves_original(self) -> None:
        registry = HarnessRegistry()
        descriptor = _descriptor()
        fake = FakeHarness(descriptor, label="original")
        original = registry.register(descriptor, fake)
        replacement = _descriptor(backend="openhands")
        with self.assertRaises(HarnessAlreadyRegisteredError):
            registry.register(replacement, FakeHarness(replacement, label="replacement"))
        self.assertIs(registry.get(descriptor.harness_id), original)
        self.assertIs(registry.resolve(descriptor.harness_id), fake)
        self.assertEqual(len(registry.history(descriptor.harness_id)), 1)
        self.assertEqual(len(registry), 1)
        self.assertEqual(fake.calls, [])

    def test_descriptor_digest_covers_audit_fields_scheduler_view_does_not(self) -> None:
        base = _descriptor()
        base_digest = descriptor_digest(base)
        base_view = scheduler_view_digest(base)
        audit_only_changes = [
            _descriptor(backend="openhands"),
            _descriptor(implementation_digest="sha256:" + "b" * 64),
            _descriptor(notes="changed notes"),
        ]
        for changed in audit_only_changes:
            self.assertNotEqual(descriptor_digest(changed), base_digest)
            self.assertEqual(scheduler_view_digest(changed), base_view)

        view_changes = [
            _descriptor(task_kinds=("leaf_coding_task", "extra")),
            _descriptor(capability_tags=("coding-agent",)),
            _descriptor(input_schema="aihub://schemas/test-input/v2"),
            _descriptor(output_schema="aihub://schemas/test-output/v2"),
        ]
        for changed in view_changes:
            self.assertNotEqual(scheduler_view_digest(changed), base_view)
            self.assertNotEqual(descriptor_digest(changed), base_digest)
        self.assertNotEqual(descriptor_digest(base), descriptor_digest(_descriptor(notes="x")))


class RegistryReplacementTests(unittest.TestCase):
    def test_compatible_update_swaps_ref_and_increments_revision(self) -> None:
        registry = HarnessRegistry()
        base = _descriptor()
        first_fake = FakeHarness(base, label="first")
        original = registry.register(base, first_fake)
        replacement = _descriptor(
            backend="openhands",
            implementation_digest="sha256:" + "c" * 64,
            task_kinds=("leaf_coding_task", "extra_kind"),
            capability_tags=("coding-agent", "local-workspace", "new-tag"),
            notes="compatible replacement",
        )
        second_fake = FakeHarness(replacement, label="second")
        updated = registry.update(base.harness_id, replacement, second_fake)
        self.assertEqual(updated.revision, 2)
        self.assertEqual(updated.state, STATE_ENABLED)
        self.assertIs(updated.descriptor, replacement)
        self.assertNotEqual(updated.descriptor_digest, original.descriptor_digest)
        self.assertNotEqual(updated.scheduler_view_digest, original.scheduler_view_digest)
        self.assertIs(registry.resolve(base.harness_id), second_fake)
        self.assertEqual(first_fake.calls, [])
        self.assertEqual(second_fake.calls, [])
        history = registry.history(base.harness_id)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0], original)
        self.assertEqual(history[1], updated)
        self.assertEqual(history[0].descriptor.task_kinds, ("leaf_coding_task",))
        self.assertIs(registry.get(base.harness_id), updated)

    def test_update_without_ref_keeps_existing_ref(self) -> None:
        registry = HarnessRegistry()
        base = _descriptor()
        fake = FakeHarness(base)
        registry.register(base, fake)
        replacement = _descriptor(capability_tags=("coding-agent", "local-workspace", "extra"))
        updated = registry.update(base.harness_id, replacement)
        self.assertEqual(updated.revision, 2)
        self.assertIs(registry.resolve(base.harness_id), fake)
        self.assertEqual(fake.calls, [])

    def test_backend_only_replacement_keeps_scheduler_view_digest(self) -> None:
        registry = HarnessRegistry()
        base = _descriptor()
        original = registry.register(base, FakeHarness(base, label="dsh"))
        replacement = _descriptor(
            backend="openhands", implementation_digest="sha256:" + "d" * 64
        )
        new_fake = FakeHarness(replacement, label="openhands")
        updated = registry.update(base.harness_id, replacement, new_fake)
        self.assertEqual(
            updated.scheduler_view_digest, original.scheduler_view_digest
        )
        self.assertNotEqual(updated.descriptor_digest, original.descriptor_digest)
        self.assertIs(registry.resolve(base.harness_id), new_fake)

    def test_incompatible_replacements_rejected_and_preserve_current(self) -> None:
        registry = HarnessRegistry()
        base = _descriptor()
        fake = FakeHarness(base)
        original = registry.register(base, fake)
        cases = {
            "drop task kind with extra": _descriptor(task_kinds=("other_kind",)),
            "drop capability tag": _descriptor(capability_tags=("coding-agent",)),
            "input schema change": _descriptor(input_schema="aihub://schemas/test-input/v2"),
            "output schema change": _descriptor(output_schema="aihub://schemas/test-output/v2"),
        }
        for label, replacement in cases.items():
            with self.subTest(label):
                with self.assertRaises(HarnessReplacementError) as caught:
                    registry.update(base.harness_id, replacement, FakeHarness(replacement))
                self.assertIsInstance(caught.exception, ContractViolation)
                self.assertIsInstance(caught.exception, RegistryError)
                self.assertIs(registry.get(base.harness_id), original)
                self.assertIs(registry.resolve(base.harness_id), fake)
                self.assertEqual(len(registry.history(base.harness_id)), 1)
                self.assertEqual(fake.calls, [])

        mapping_cases = {
            "drop all task kinds": _descriptor_mapping(task_kinds=[]),
            "contract version change": _descriptor_mapping(contract_version="aihub.harness.v2"),
            "missing required field": {
                key: value for key, value in _descriptor_mapping().items() if key != "backend"
            },
            "unknown descriptor field": {**_descriptor_mapping(), "bogus": 1},
        }
        for label, mapping in mapping_cases.items():
            with self.subTest(label):
                with self.assertRaises(HarnessReplacementError):
                    registry.update(base.harness_id, mapping, FakeHarness(base))
                self.assertIs(registry.get(base.harness_id), original)
                self.assertIs(registry.resolve(base.harness_id), fake)

        other_id = _descriptor(harness_id="different.harness.v1")
        with self.assertRaises(HarnessReplacementError):
            registry.update(base.harness_id, other_id, FakeHarness(other_id))
        self.assertIs(registry.get(base.harness_id), original)
        self.assertIs(registry.resolve(base.harness_id), fake)

        self.assertTrue(issubclass(HarnessReplacementError, ContractViolation))
        self.assertTrue(issubclass(HarnessReplacementError, RegistryError))

    def test_update_unknown_harness_not_found(self) -> None:
        registry = HarnessRegistry()
        with self.assertRaises(HarnessNotFoundError):
            registry.update("missing", _descriptor(), FakeHarness(_descriptor()))


class RegistryLifecycleTests(unittest.TestCase):
    def test_disable_fails_closed_and_enable_restores(self) -> None:
        registry = HarnessRegistry()
        descriptor = _descriptor()
        fake = FakeHarness(descriptor)
        original = registry.register(descriptor, fake)
        disabled = registry.disable(descriptor.harness_id)
        self.assertEqual(disabled.state, STATE_DISABLED)
        self.assertEqual(disabled.revision, 2)
        self.assertEqual(disabled.descriptor_digest, original.descriptor_digest)
        with self.assertRaises(HarnessDisabledError):
            registry.resolve(descriptor.harness_id)
        with self.assertRaises(HarnessDisabledError):
            registry.resolve_registration(descriptor.harness_id)
        self.assertIs(registry.disable(descriptor.harness_id), disabled)
        self.assertEqual(registry.state(descriptor.harness_id), STATE_DISABLED)
        self.assertEqual(registry.get(descriptor.harness_id), disabled)
        self.assertEqual(registry.descriptor(descriptor.harness_id), descriptor)
        self.assertEqual(registry.descriptors(), ())
        self.assertEqual(registry.descriptors(include_disabled=True), (descriptor,))
        self.assertEqual(fake.calls, [])

        replacement = _descriptor(capability_tags=("coding-agent", "local-workspace", "new"))
        new_fake = FakeHarness(replacement, label="new")
        updated = registry.update(descriptor.harness_id, replacement, new_fake)
        self.assertEqual(updated.state, STATE_DISABLED)
        self.assertEqual(updated.revision, 3)
        with self.assertRaises(HarnessDisabledError):
            registry.resolve(descriptor.harness_id)

        enabled = registry.enable(descriptor.harness_id)
        self.assertEqual(enabled.state, STATE_ENABLED)
        self.assertEqual(enabled.revision, 4)
        self.assertIs(registry.resolve(descriptor.harness_id), new_fake)
        self.assertEqual(registry.descriptors(), (replacement,))
        self.assertIs(registry.enable(descriptor.harness_id), enabled)
        self.assertEqual(len(registry.history(descriptor.harness_id)), 4)

    def test_remove_is_terminal_and_idempotent(self) -> None:
        registry = HarnessRegistry()
        descriptor = _descriptor()
        fake = FakeHarness(descriptor)
        original = registry.register(descriptor, fake)
        removed = registry.remove(descriptor.harness_id)
        self.assertEqual(removed.state, STATE_REMOVED)
        self.assertEqual(removed.revision, 2)
        self.assertNotEqual(removed.descriptor_digest, "")
        with self.assertRaises(HarnessRemovedError):
            registry.resolve(descriptor.harness_id)
        with self.assertRaises(HarnessRemovedError):
            registry.resolve_registration(descriptor.harness_id)
        self.assertEqual(registry.descriptors(), ())
        self.assertEqual(
            registry.descriptors(include_removed=True), (descriptor,)
        )
        self.assertIs(registry.get(descriptor.harness_id), removed)
        self.assertIs(registry.remove(descriptor.harness_id), removed)
        self.assertEqual(registry.history(descriptor.harness_id)[-1], removed)
        self.assertEqual(registry.history(descriptor.harness_id)[0], original)

        compatible = _descriptor(capability_tags=("coding-agent", "local-workspace", "extra"))
        with self.assertRaises(HarnessRemovedError):
            registry.update(descriptor.harness_id, compatible, FakeHarness(compatible))
        with self.assertRaises(HarnessRemovedError):
            registry.register(compatible, FakeHarness(compatible))
        with self.assertRaises(HarnessRemovedError):
            registry.enable(descriptor.harness_id)
        with self.assertRaises(HarnessRemovedError):
            registry.disable(descriptor.harness_id)
        self.assertIs(registry.get(descriptor.harness_id), removed)
        self.assertEqual(len(registry), 1)
        self.assertEqual(fake.calls, [])

    def test_disable_then_remove_and_descriptor_filtering(self) -> None:
        registry = HarnessRegistry()
        descriptors = {
            "a": _descriptor(harness_id="a"),
            "b": _descriptor(harness_id="b"),
            "c": _descriptor(harness_id="c"),
        }
        for harness_id, descriptor in descriptors.items():
            registry.register(descriptor, FakeHarness(descriptor, label=harness_id))
        registry.disable("a")
        registry.remove("b")
        self.assertEqual(registry.descriptors(), (descriptors["c"],))
        self.assertEqual(
            registry.descriptors(include_disabled=True),
            (descriptors["a"], descriptors["c"]),
        )
        self.assertEqual(
            registry.descriptors(include_removed=True),
            (descriptors["b"], descriptors["c"]),
        )
        self.assertEqual(
            registry.descriptors(include_disabled=True, include_removed=True),
            (descriptors["a"], descriptors["b"], descriptors["c"]),
        )
        self.assertEqual(
            [item.harness_id for item in registry.registrations()], ["a", "b", "c"]
        )
        self.assertEqual(
            [item.harness_id for item in registry.registrations(include_disabled=False)],
            ["b", "c"],
        )
        self.assertEqual(
            [item.harness_id for item in registry.registrations(include_removed=False)],
            ["a", "c"],
        )
        self.assertEqual(
            [
                item.harness_id
                for item in registry.registrations(
                    include_disabled=False, include_removed=False
                )
            ],
            ["c"],
        )

    def test_not_found_and_snapshot_evidence(self) -> None:
        registry = HarnessRegistry()
        self.assertNotIn("missing", registry)
        self.assertEqual(len(registry), 0)
        self.assertEqual(registry.descriptors(), ())
        self.assertEqual(registry.registrations(), ())
        for operation in (
            registry.resolve,
            registry.resolve_registration,
            registry.get,
            registry.descriptor,
            registry.state,
            registry.snapshot_digest,
            registry.scheduler_view_digest,
            registry.history,
            registry.disable,
            registry.enable,
            registry.remove,
        ):
            with self.subTest(operation=operation.__name__):
                with self.assertRaises(HarnessNotFoundError):
                    operation("missing")

        descriptor_b = _descriptor(harness_id="b")
        descriptor_a = _descriptor(harness_id="a", backend="openhands")
        registry.register(descriptor_b, FakeHarness(descriptor_b, label="b"))
        registry.register(descriptor_a, FakeHarness(descriptor_a, label="a"))
        snapshot_one = registry.snapshot()
        snapshot_two = registry.snapshot()
        self.assertEqual(snapshot_one, snapshot_two)
        payload = {
            key: value for key, value in snapshot_one.items() if key != "snapshot_digest"
        }
        self.assertEqual(
            snapshot_one["snapshot_digest"], compute_fingerprint(payload)
        )
        self.assertEqual(
            [item["harness_id"] for item in snapshot_one["registrations"]], ["a", "b"]
        )
        self.assertTrue(json.dumps(snapshot_one))
        self.assertNotIn("implementation_ref", json.dumps(snapshot_one))
        registry.disable("a")
        snapshot_disabled = registry.snapshot()
        self.assertNotEqual(
            snapshot_disabled["snapshot_digest"], snapshot_one["snapshot_digest"]
        )
        self.assertEqual(
            snapshot_disabled["registrations"][0]["state"], STATE_DISABLED
        )


class ImportBoundaryTests(unittest.TestCase):
    STDLIB_IMPORTS = {
        "__future__",
        "json",
        "math",
        "re",
        "sys",
        "threading",
        "collections",
        "dataclasses",
        "pathlib",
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
        "aihub_adapters",
    )

    def _package_file(self, name: str) -> pathlib.Path:
        return PACKAGE_ROOT / "aihub_control_plane" / name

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

    def test_new_modules_import_only_stdlib_harness_contract_and_schemas(self) -> None:
        for filename in ("acceptance.py", "registry.py"):
            with self.subTest(filename=filename):
                modules = self._imported_modules(self._package_file(filename))
                roots = {
                    module.split(".")[0]
                    for module in modules
                    if not module.startswith(".")
                }
                self.assertTrue(roots)
                self.assertLessEqual(roots, self.STDLIB_IMPORTS | {"harness_contract"})
                for module in modules:
                    for forbidden in self.PROVIDER_ROOTS:
                        self.assertNotIn(
                            forbidden,
                            module.lower(),
                            msg=f"provider/adapter import {module!r}",
                        )
                relative = {module for module in modules if module.startswith(".")}
                self.assertLessEqual(relative, {".schemas"})

    def test_no_provider_or_adapter_modules_loaded(self) -> None:
        loaded_roots = {module.split(".")[0] for module in sys.modules}
        for forbidden in (
            "openhands",
            "openai",
            "anthropic",
            "litellm",
            "temporalio",
            "hatchet",
            "aihub_adapters",
        ):
            self.assertNotIn(forbidden, loaded_roots, msg=f"loaded {forbidden}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
