"""Tests for the AIHub control-plane P1 schemas (stdlib unittest only)."""
from __future__ import annotations

import ast
import dataclasses
import json
import pathlib
import sys
import unittest
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from aihub_control_plane import (
    APPROVAL_EVENT_VERSION,
    APPROVAL_STATES,
    APPROVAL_TRANSITIONS,
    BUDGET_LEDGER_VERSION,
    ENDPOINT_RESOURCE_PROFILE_VERSION,
    HARNESS_CONTRACT_VERSION,
    PLAN_EVIDENCE_VERSION,
    RESOURCE_LEASE_VERSION,
    SCHEMA_VERSIONS,
    SCHEDULE_DECISION_OUTCOMES,
    SCHEDULE_DECISION_VERSION,
    SUBTASK_CONTRACT_VERSION,
    VERIFIER_KINDS,
    ApprovalAuditError,
    ApprovalEvent,
    BudgetLedger,
    EndpointResourceProfile,
    FingerprintMismatchError,
    LeaseFencingError,
    MissingFieldError,
    PlanEvidence,
    ResourceLease,
    ScheduleDecision,
    SchemaValidationError,
    SchemaVersionError,
    SubtaskContract,
    UnknownFieldError,
    VerifierMetadata,
    assert_fencing_token_monotonic,
    canonical_json,
    compute_fingerprint,
    verify_fingerprint,
)

_FP_A = "sha256:" + "a" * 64
_FP_B = "sha256:" + "b" * 64
_FP_C = "sha256:" + "c" * 64
_FP_D = "sha256:" + "d" * 64


def _endpoint_profile(**overrides: Any) -> EndpointResourceProfile:
    data: dict[str, Any] = {
        "profile_id": "profile-1",
        "endpoint_id": "endpoint-1",
        "harness_id": "aihub.leaf.coding.v1",
        "backend": "dsh",
        "max_concurrency": 4,
        "currency": "USD",
        "currency_minor_unit": 2,
        "cost_per_run_minor_units": 125,
        "harness_contract_version": "aihub.harness.v1",
        "capability_tags": ("coding", "test"),
        "latency_p50_s": 1.5,
        "latency_p95_s": 4.0,
        "notes": "stub profile",
    }
    data.update(overrides)
    return EndpointResourceProfile(**data)


def _verifier(**overrides: Any) -> VerifierMetadata:
    data: dict[str, Any] = {
        "verifier_id": "verifier.pytest",
        "verifier_version": "verifier.v1",
        "kind": "command",
        "entrypoint": "python3 -m pytest -q",
        "timeout_s": 120.0,
        "deterministic": True,
        "parameters": {"cwd": "repo", "args": ["-q"]},
    }
    data.update(overrides)
    return VerifierMetadata(**data)


def _subtask(**overrides: Any) -> SubtaskContract:
    data: dict[str, Any] = {
        "task_id": "task-1",
        "subtask_id": "subtask-1",
        "task_kind": "coding.patch",
        "harness_contract_version": "aihub.harness.v1",
        "input": {"prompt": "fix bug", "files": ["a.py"], "nested": {"k": [1, 2]}},
        "acceptance_criteria": ("unit tests pass", "output matches schema"),
        "verifier": _verifier(),
        "dependencies": ("subtask-0",),
        "deadline_unix_s": 2000.0,
        "budget_limit_minor_units": 500,
        "budget_currency": "USD",
        "budget_currency_minor_unit": 2,
    }
    data.update(overrides)
    return SubtaskContract(**data)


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


def _evidence(**overrides: Any) -> PlanEvidence:
    decision_1 = _decision()
    decision_2 = _decision(
        decision_id="decision-2",
        subtask_id="subtask-2",
        selected_endpoint_id="endpoint-2",
    )
    data: dict[str, Any] = {
        "evidence_id": "evidence-1",
        "plan_id": "plan-1",
        "plan_version": 2,
        "policy_version": "policy.v1",
        "estimator_version": "estimator.v1",
        "created_at_unix_s": 1001.0,
        "decisions": (decision_1, decision_2),
        "budget_ledger_fingerprint": _FP_B,
        "lease_fingerprints": (_FP_A, _FP_B),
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
        "resource_id": "endpoint-1",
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


def _samples() -> list[tuple[type, Any]]:
    return [
        (EndpointResourceProfile, _endpoint_profile()),
        (SubtaskContract, _subtask()),
        (ScheduleDecision, _decision()),
        (PlanEvidence, _evidence()),
        (ResourceLease, _lease()),
        (BudgetLedger, _ledger()),
        (ApprovalEvent, _approval()),
    ]


def _json_round_trip(cls: type, sample: Any) -> Any:
    encoded = json.dumps(sample.to_dict(), allow_nan=False)
    return cls.from_dict(json.loads(encoded))


class RequiredFieldTests(unittest.TestCase):
    def test_from_dict_rejects_every_missing_required_field(self) -> None:
        for cls, sample in _samples():
            complete = sample.to_dict()
            required = ["schema_version"] + [
                item.name
                for item in dataclasses.fields(cls)
                if item.name != "schema_version"
                and item.default is dataclasses.MISSING
                and item.default_factory is dataclasses.MISSING
            ]
            for name in required:
                wire = dict(complete)
                wire.pop(name)
                with self.subTest(schema=cls.__name__, missing=name):
                    with self.assertRaises(MissingFieldError):
                        cls.from_dict(wire)

    def test_subtask_missing_acceptance_fields_rejected(self) -> None:
        wire = _subtask().to_dict()
        missing_criteria = dict(wire)
        missing_criteria.pop("acceptance_criteria")
        with self.assertRaises(MissingFieldError):
            SubtaskContract.from_dict(missing_criteria)
        missing_verifier = dict(wire)
        missing_verifier.pop("verifier")
        with self.assertRaises(MissingFieldError):
            SubtaskContract.from_dict(missing_verifier)
        empty = dict(wire)
        empty["acceptance_criteria"] = []
        with self.assertRaises(SchemaValidationError):
            SubtaskContract.from_dict(empty)
        nested = dict(wire)
        nested["verifier"] = dict(wire["verifier"])
        nested["verifier"].pop("verifier_version")
        with self.assertRaises(MissingFieldError):
            SubtaskContract.from_dict(nested)

    def test_constructors_reject_missing_required_arguments(self) -> None:
        base = {
            "task_id": "task-1",
            "subtask_id": "subtask-1",
            "task_kind": "coding.patch",
            "harness_contract_version": "aihub.harness.v1",
            "input": {},
            "verifier": _verifier(),
        }
        with self.assertRaises(TypeError):
            SubtaskContract(**base)
        without_verifier = {key: value for key, value in base.items() if key != "verifier"}
        with self.assertRaises(TypeError):
            SubtaskContract(acceptance_criteria=("ok",), **without_verifier)
        with self.assertRaises(TypeError):
            EndpointResourceProfile(profile_id="p")
        with self.assertRaises(TypeError):
            ResourceLease(
                lease_id="l",
                task_id="t",
                holder_id="h",
                resource_id="r",
                acquired_at_unix_s=1.0,
                expires_at_unix_s=2.0,
            )
        with self.assertRaises(TypeError):
            ApprovalEvent(
                approval_id="a",
                task_id="t",
                seq=0,
                state="pending",
                actor_id="actor",
                occurred_at_unix_s=1.0,
                reason="requested",
            )

    def test_missing_schema_version_in_wire_data_rejected(self) -> None:
        for cls, sample in _samples():
            wire = sample.to_dict()
            wire.pop("schema_version")
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(MissingFieldError):
                    cls.from_dict(wire)

    def test_unknown_fields_and_non_mapping_data_rejected(self) -> None:
        for cls, sample in _samples():
            wire = sample.to_dict()
            wire["extra_field"] = "nope"
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(UnknownFieldError):
                    cls.from_dict(wire)
        wire = _verifier().to_dict()
        wire["extra"] = 1
        with self.assertRaises(UnknownFieldError):
            VerifierMetadata.from_dict(wire)
        with self.assertRaises(SchemaValidationError):
            EndpointResourceProfile.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]
        with self.assertRaises(SchemaValidationError):
            SubtaskContract.from_dict("nope")  # type: ignore[arg-type]

    def test_from_dict_rejects_invalid_values(self) -> None:
        invalid = {
            EndpointResourceProfile: ("max_concurrency", 0),
            SubtaskContract: ("acceptance_criteria", []),
            ScheduleDecision: ("decision", "unknown"),
            PlanEvidence: ("plan_version", 0),
            ResourceLease: ("fencing_token", 0),
            BudgetLedger: ("limit_minor_units", -5),
            ApprovalEvent: ("state", "unknown"),
        }
        for cls, sample in _samples():
            field_name, bad_value = invalid[cls]
            wire = sample.to_dict()
            wire[field_name] = bad_value
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(SchemaValidationError):
                    cls.from_dict(wire)


class SchemaVersionTests(unittest.TestCase):
    def test_schema_versions_are_declared_unique_and_exposed(self) -> None:
        expected_names = {
            "EndpointResourceProfile",
            "SubtaskContract",
            "ScheduleDecision",
            "PlanEvidence",
            "ResourceLease",
            "BudgetLedger",
            "ApprovalEvent",
        }
        self.assertEqual(set(SCHEMA_VERSIONS), expected_names)
        self.assertEqual(len(set(SCHEMA_VERSIONS.values())), len(expected_names))
        self.assertTrue(all(version.endswith(".v1") for version in SCHEMA_VERSIONS.values()))
        self.assertEqual(HARNESS_CONTRACT_VERSION, "aihub.harness.v1")
        self.assertEqual(ENDPOINT_RESOURCE_PROFILE_VERSION, "aihub.endpoint_resource_profile.v1")
        self.assertEqual(SUBTASK_CONTRACT_VERSION, "aihub.subtask_contract.v1")
        self.assertEqual(SCHEDULE_DECISION_VERSION, "aihub.schedule_decision.v1")
        self.assertEqual(PLAN_EVIDENCE_VERSION, "aihub.plan_evidence.v1")
        self.assertEqual(RESOURCE_LEASE_VERSION, "aihub.resource_lease.v1")
        self.assertEqual(BUDGET_LEDGER_VERSION, "aihub.budget_ledger.v1")
        self.assertEqual(APPROVAL_EVENT_VERSION, "aihub.approval_event.v1")
        for cls, sample in _samples():
            with self.subTest(schema=cls.__name__):
                self.assertEqual(sample.schema_version, SCHEMA_VERSIONS[cls.__name__])
                self.assertEqual(cls.SCHEMA_VERSION, sample.schema_version)

    def test_wrong_schema_version_rejected_by_constructor(self) -> None:
        for cls, sample in _samples():
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(SchemaVersionError):
                    dataclasses.replace(sample, schema_version="aihub.wrong.v1")

    def test_wrong_schema_version_rejected_by_from_dict(self) -> None:
        for cls, sample in _samples():
            wire = sample.to_dict()
            wire["schema_version"] = "aihub.wrong.v1"
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(SchemaVersionError):
                    cls.from_dict(wire)

    def test_wrong_harness_contract_version_rejected(self) -> None:
        with self.assertRaises(SchemaVersionError):
            _endpoint_profile(harness_contract_version="aihub.harness.v2")
        with self.assertRaises(SchemaVersionError):
            _subtask(harness_contract_version="aihub.harness.v2")
        wire = _endpoint_profile().to_dict()
        wire["harness_contract_version"] = "aihub.harness.v2"
        with self.assertRaises(SchemaVersionError):
            EndpointResourceProfile.from_dict(wire)
        wire = _subtask().to_dict()
        wire["harness_contract_version"] = "aihub.harness.v2"
        with self.assertRaises(SchemaVersionError):
            SubtaskContract.from_dict(wire)

    def test_policy_estimator_and_verifier_versions_required(self) -> None:
        for kwargs in ({"policy_version": ""}, {"estimator_version": " "}):
            with self.subTest(decision=kwargs):
                with self.assertRaises(SchemaValidationError):
                    dataclasses.replace(_decision(), **kwargs)
            with self.subTest(evidence=kwargs):
                with self.assertRaises(SchemaValidationError):
                    dataclasses.replace(_evidence(), **kwargs)
        with self.assertRaises(SchemaValidationError):
            _verifier(verifier_version="")
        with self.assertRaises(SchemaValidationError):
            _verifier(verifier_id=" ")


class RoundTripTests(unittest.TestCase):
    def test_all_schemas_round_trip_through_json(self) -> None:
        for cls, sample in _samples():
            with self.subTest(schema=cls.__name__):
                wire = sample.to_dict()
                restored = _json_round_trip(cls, sample)
                self.assertEqual(restored, sample)
                self.assertEqual(restored.to_dict(), wire)
                self.assertEqual(restored.fingerprint, sample.fingerprint)
                self.assertEqual(restored.schema_version, sample.schema_version)
                self.assertIsInstance(json.dumps(wire, allow_nan=False), str)

    def test_verifier_round_trip(self) -> None:
        verifier = _verifier()
        wire = json.loads(json.dumps(verifier.to_dict(), allow_nan=False))
        restored = VerifierMetadata.from_dict(wire)
        self.assertEqual(restored, verifier)
        self.assertEqual(restored.to_dict(), verifier.to_dict())

    def test_to_dict_returns_fresh_copies(self) -> None:
        profile = _endpoint_profile()
        profile_wire = profile.to_dict()
        profile_wire["capability_tags"].append("mutated")
        self.assertEqual(profile.capability_tags, ("coding", "test"))
        self.assertNotIn("mutated", profile.to_dict()["capability_tags"])

        subtask = _subtask()
        subtask_wire = subtask.to_dict()
        subtask_wire["input"]["nested"]["k"].append(3)
        subtask_wire["verifier"]["parameters"]["args"].append("--mutated")
        self.assertEqual(subtask.input["nested"]["k"], [1, 2])
        self.assertEqual(subtask.verifier.parameters["args"], ["-q"])

        evidence = _evidence()
        evidence_wire = evidence.to_dict()
        evidence_wire["decisions"][0]["reason"] = "mutated"
        evidence_wire["lease_fingerprints"].append(_FP_D)
        self.assertEqual(evidence.decisions[0].reason, "critical path placement")
        self.assertEqual(evidence.lease_fingerprints, (_FP_A, _FP_B))
        self.assertEqual(evidence.fingerprint, _evidence().fingerprint)

    def test_constructor_deep_copies_mapping_fields(self) -> None:
        payload = {"nested": {"k": [1, 2]}, "flag": True}
        params = {"args": ["-q"]}
        contract = _subtask(input=payload, verifier=_verifier(parameters=params))
        payload["nested"]["k"].append(3)
        payload["new"] = 1
        params["args"].append("--x")
        self.assertEqual(contract.input, {"nested": {"k": [1, 2]}, "flag": True})
        self.assertEqual(contract.verifier.parameters, {"args": ["-q"]})
        self.assertIsNot(contract.input, payload)
        self.assertIsNot(contract.verifier.parameters, params)

    def test_sequence_fields_are_canonicalized_to_tuples(self) -> None:
        profile = _endpoint_profile(capability_tags=["coding", "test"])
        self.assertEqual(profile.capability_tags, ("coding", "test"))
        self.assertEqual(profile, _endpoint_profile())

        contract = _subtask(
            acceptance_criteria=["unit tests pass", "output matches schema"],
            dependencies=["subtask-0"],
        )
        self.assertEqual(contract, _subtask())
        self.assertIsInstance(contract.acceptance_criteria, tuple)

        decision = _decision()
        evidence = _evidence(
            decisions=[decision.to_dict()],
            lease_fingerprints=[_FP_A, _FP_B],
            approval_fingerprints=[_FP_C],
            replan_round=0,
        )
        self.assertEqual(evidence.decisions, (decision,))
        self.assertEqual(evidence.lease_fingerprints, (_FP_A, _FP_B))
        self.assertEqual(evidence.approval_fingerprints, (_FP_C,))
        self.assertIsInstance(evidence.decisions, tuple)
        self.assertEqual(_json_round_trip(PlanEvidence, evidence), evidence)

    def test_nested_schema_mappings_are_coerced(self) -> None:
        contract = _subtask(verifier=_subtask().to_dict()["verifier"])
        self.assertIsInstance(contract.verifier, VerifierMetadata)
        self.assertEqual(contract.verifier, _verifier())
        evidence = _evidence(
            decisions=[
                _decision().to_dict(),
                _decision(
                    decision_id="decision-2",
                    subtask_id="subtask-2",
                    selected_endpoint_id="endpoint-2",
                ).to_dict(),
            ]
        )
        self.assertEqual(evidence, _evidence())
        self.assertIsInstance(evidence.decisions[0], ScheduleDecision)


class FingerprintTests(unittest.TestCase):
    def test_fingerprint_is_stable_and_replayable(self) -> None:
        for cls, sample in _samples():
            with self.subTest(schema=cls.__name__):
                fingerprint = sample.fingerprint
                self.assertRegex(fingerprint, r"^sha256:[0-9a-f]{64}$")
                self.assertEqual(fingerprint, compute_fingerprint(sample.to_dict()))
                self.assertEqual(fingerprint, cls.from_dict(sample.to_dict()).fingerprint)
                self.assertEqual(fingerprint, _json_round_trip(cls, sample).fingerprint)
                self.assertEqual(fingerprint, sample.fingerprint)

    def test_fingerprint_changes_on_semantic_change(self) -> None:
        profile = _endpoint_profile()
        contract = _subtask()
        decision = _decision()
        evidence = _evidence()
        lease = _lease()
        ledger = _ledger()
        approval = _approval()
        pairs = [
            (
                profile,
                dataclasses.replace(
                    profile,
                    cost_per_run_minor_units=profile.cost_per_run_minor_units + 1,
                ),
            ),
            (
                contract,
                dataclasses.replace(
                    contract,
                    acceptance_criteria=contract.acceptance_criteria + ("new criterion",),
                ),
            ),
            (decision, dataclasses.replace(decision, reason="different reason")),
            (evidence, dataclasses.replace(evidence, replan_round=evidence.replan_round + 1)),
            (lease, dataclasses.replace(lease, fencing_token=lease.fencing_token + 1)),
            (
                ledger,
                dataclasses.replace(
                    ledger, spent_minor_units=ledger.spent_minor_units + 1
                ),
            ),
            (approval, dataclasses.replace(approval, actor_id="other-actor")),
        ]
        for original, changed in pairs:
            with self.subTest(schema=type(original).__name__):
                self.assertNotEqual(original.fingerprint, changed.fingerprint)
                with self.assertRaises(FingerprintMismatchError):
                    verify_fingerprint(changed, original.fingerprint)

    def test_version_is_part_of_fingerprint(self) -> None:
        for cls, sample in _samples():
            wire = sample.to_dict()
            wire["schema_version"] = sample.schema_version + "-next"
            with self.subTest(schema=cls.__name__):
                self.assertNotEqual(compute_fingerprint(wire), sample.fingerprint)

    def test_canonical_json_and_fingerprint_ignore_mapping_order(self) -> None:
        first = {"b": 1, "a": {"y": 2, "x": [3, 4]}, "c": (5, 6)}
        second = {"c": [5, 6], "a": {"x": [3, 4], "y": 2}, "b": 1}
        self.assertEqual(canonical_json(first), canonical_json(second))
        self.assertEqual(compute_fingerprint(first), compute_fingerprint(second))
        self.assertEqual(canonical_json({"a": (1, 2)}), '{"a":[1,2]}')
        a = _subtask(input={"a": 1, "b": {"x": 2, "y": 3}})
        b = _subtask(input={"b": {"y": 3, "x": 2}, "a": 1})
        self.assertEqual(a, b)
        self.assertEqual(a.fingerprint, b.fingerprint)

    def test_verify_fingerprint_accepts_and_rejects(self) -> None:
        lease = _lease()
        verify_fingerprint(lease, lease.fingerprint)
        verify_fingerprint(lease.to_dict(), lease.fingerprint)
        with self.assertRaises(SchemaValidationError):
            verify_fingerprint(lease, "not-a-fingerprint")
        with self.assertRaises(FingerprintMismatchError):
            verify_fingerprint(lease, "sha256:" + "f" * 64)
        self.assertNotEqual(_lease().fingerprint, _lease(fencing_token=8).fingerprint)

    def test_non_json_payloads_rejected_by_fingerprint_helpers(self) -> None:
        payloads = [
            {"x": float("nan")},
            {"x": float("inf")},
            {"x": float("-inf")},
            {"x": object()},
            {1: "a"},
        ]
        for payload in payloads:
            with self.subTest(payload=repr(payload)):
                with self.assertRaises(SchemaValidationError):
                    compute_fingerprint(payload)


class EndpointResourceProfileTests(unittest.TestCase):
    def test_valid_profile_round_trip(self) -> None:
        profile = _endpoint_profile()
        self.assertEqual(_json_round_trip(EndpointResourceProfile, profile), profile)
        self.assertEqual(profile.currency, "USD")
        self.assertEqual(profile.currency_minor_unit, 2)
        self.assertEqual(profile.cost_per_run_minor_units, 125)

    def test_invalid_profile_fields_rejected(self) -> None:
        cases = {
            "empty profile_id": {"profile_id": "   "},
            "empty endpoint_id": {"endpoint_id": ""},
            "empty harness_id": {"harness_id": ""},
            "empty backend": {"backend": ""},
            "zero concurrency": {"max_concurrency": 0},
            "bool concurrency": {"max_concurrency": True},
            "float concurrency": {"max_concurrency": 1.5},
            "negative cost": {"cost_per_run_minor_units": -1},
            "bool cost": {"cost_per_run_minor_units": True},
            "lowercase currency": {"currency": "usd"},
            "short currency": {"currency": "US"},
            "negative minor unit": {"currency_minor_unit": -1},
            "too large minor unit": {"currency_minor_unit": 7},
            "bool minor unit": {"currency_minor_unit": True},
            "nan latency": {"latency_p50_s": float("nan")},
            "infinite latency": {"latency_p95_s": float("inf")},
            "zero latency": {"latency_p50_s": 0.0},
            "p95 below p50": {"latency_p50_s": 5.0, "latency_p95_s": 4.0},
            "duplicate tag": {"capability_tags": ("coding", "coding")},
            "blank tag": {"capability_tags": ("coding", " ")},
            "tag wrong type": {"capability_tags": "coding"},
            "non-string notes": {"notes": 5},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _endpoint_profile(**overrides)

    def test_frozen(self) -> None:
        profile = _endpoint_profile()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            profile.max_concurrency = 8


class VerifierMetadataTests(unittest.TestCase):
    def test_valid_verifier_round_trip(self) -> None:
        verifier = _verifier()
        self.assertEqual(VerifierMetadata.from_dict(verifier.to_dict()), verifier)
        self.assertEqual(verifier.kind, "command")
        self.assertTrue(verifier.deterministic)

    def test_invalid_verifier_fields_rejected(self) -> None:
        cases = {
            "empty verifier_id": {"verifier_id": ""},
            "empty verifier_version": {"verifier_version": " "},
            "unknown kind": {"kind": "magic"},
            "empty entrypoint": {"entrypoint": ""},
            "zero timeout": {"timeout_s": 0.0},
            "negative timeout": {"timeout_s": -1.0},
            "nan timeout": {"timeout_s": float("nan")},
            "non-bool deterministic": {"deterministic": "yes"},
            "non-mapping parameters": {"parameters": ["x"]},
            "non-json parameters": {"parameters": {"x": object()}},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _verifier(**overrides)
        wire = _verifier().to_dict()
        wire.pop("entrypoint")
        with self.assertRaises(MissingFieldError):
            VerifierMetadata.from_dict(wire)
        self.assertEqual(set(VERIFIER_KINDS), {"command", "test_suite", "rubric", "human", "schema"})


class SubtaskContractTests(unittest.TestCase):
    def test_valid_contract_round_trip(self) -> None:
        contract = _subtask()
        self.assertEqual(_json_round_trip(SubtaskContract, contract), contract)
        self.assertEqual(contract.budget_currency, "USD")
        self.assertEqual(contract.budget_currency_minor_unit, 2)
        self.assertEqual(contract.verifier, _verifier())

    def test_invalid_contract_fields_rejected(self) -> None:
        verifier_wire = _verifier().to_dict()
        cases = {
            "empty acceptance criteria": {"acceptance_criteria": ()},
            "blank acceptance criterion": {"acceptance_criteria": ("ok", " ")},
            "duplicate criteria": {"acceptance_criteria": ("same", "same")},
            "criteria wrong type": {"acceptance_criteria": "criterion"},
            "empty task_id": {"task_id": ""},
            "empty subtask_id": {"subtask_id": ""},
            "empty task_kind": {"task_kind": " "},
            "self dependency": {"dependencies": ("subtask-1",)},
            "duplicate dependency": {"dependencies": ("dep", "dep")},
            "dependency wrong type": {"dependencies": "dep"},
            "negative deadline": {"deadline_unix_s": -1.0},
            "nan deadline": {"deadline_unix_s": float("nan")},
            "negative budget": {"budget_limit_minor_units": -1},
            "budget missing currency": {"budget_currency": None},
            "budget bad currency": {"budget_currency": "usd"},
            "budget missing minor unit": {"budget_currency_minor_unit": None},
            "budget currency without limit": {"budget_limit_minor_units": None},
            "non-object input": {"input": ["not", "object"]},
            "non-json input": {"input": {"x": object()}},
            "nan input": {"input": {"x": float("nan")}},
            "non-string input key": {"input": {1: "x"}},
            "invalid verifier kind": {"verifier": {**verifier_wire, "kind": "magic"}},
            "blank verifier version": {
                "verifier": {**verifier_wire, "verifier_version": " "}
            },
            "bad verifier type": {"verifier": "verifier"},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _subtask(**overrides)

    def test_contract_without_budget_is_valid(self) -> None:
        contract = _subtask(
            budget_limit_minor_units=None,
            budget_currency=None,
            budget_currency_minor_unit=None,
            deadline_unix_s=None,
        )
        self.assertIsNone(contract.budget_limit_minor_units)
        self.assertIsNone(contract.deadline_unix_s)
        self.assertEqual(_json_round_trip(SubtaskContract, contract), contract)

    def test_frozen(self) -> None:
        contract = _subtask()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            contract.acceptance_criteria = ("changed",)


class ScheduleDecisionTests(unittest.TestCase):
    def test_valid_decision_round_trip(self) -> None:
        decision = _decision()
        self.assertEqual(_json_round_trip(ScheduleDecision, decision), decision)
        deferred = _decision(
            decision="deferred",
            selected_endpoint_id=None,
            lease_id=None,
        )
        self.assertEqual(_json_round_trip(ScheduleDecision, deferred), deferred)
        self.assertEqual(
            set(SCHEDULE_DECISION_OUTCOMES), {"scheduled", "deferred", "rejected"}
        )

    def test_invalid_decision_fields_rejected(self) -> None:
        cases = {
            "unknown decision": {"decision": "maybe"},
            "scheduled without endpoint": {"selected_endpoint_id": None},
            "blank endpoint": {"selected_endpoint_id": " "},
            "blank lease": {"lease_id": ""},
            "blank reason": {"reason": ""},
            "blank policy version": {"policy_version": " "},
            "blank estimator version": {"estimator_version": ""},
            "zero decided_at": {"decided_at_unix_s": 0.0},
            "nan decided_at": {"decided_at_unix_s": float("nan")},
            "nan score": {"score": float("nan")},
            "negative replan round": {"replan_round": -1},
            "bool replan round": {"replan_round": True},
            "bad evidence fingerprint": {"plan_evidence_fingerprint": "deadbeef"},
            "empty decision_id": {"decision_id": ""},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _decision(**overrides)


class PlanEvidenceTests(unittest.TestCase):
    def test_valid_evidence_round_trip(self) -> None:
        evidence = _evidence()
        self.assertEqual(_json_round_trip(PlanEvidence, evidence), evidence)
        self.assertEqual(len(evidence.decisions), 2)
        self.assertFalse(evidence.exploration_enabled)
        self.assertEqual(evidence.replan_round, 1)
        self.assertEqual(evidence.replan_limit, 2)

    def test_default_exploration_disabled_and_replan_bounded(self) -> None:
        evidence = PlanEvidence(
            evidence_id="evidence-1",
            plan_id="plan-1",
            plan_version=1,
            policy_version="policy.v1",
            estimator_version="estimator.v1",
            created_at_unix_s=1000.0,
        )
        self.assertFalse(evidence.exploration_enabled)
        self.assertEqual(evidence.replan_round, 0)
        self.assertEqual(evidence.replan_limit, 0)
        with self.assertRaises(SchemaValidationError):
            _evidence(replan_round=1, replan_limit=0)
        with self.assertRaises(SchemaValidationError):
            _evidence(replan_round=3, replan_limit=2)

    def test_invalid_evidence_fields_rejected(self) -> None:
        cases = {
            "zero plan_version": {"plan_version": 0},
            "bool plan_version": {"plan_version": True},
            "zero created_at": {"created_at_unix_s": 0.0},
            "nan created_at": {"created_at_unix_s": float("nan")},
            "blank policy version": {"policy_version": ""},
            "blank estimator version": {"estimator_version": " "},
            "negative replan round": {"replan_round": -1},
            "negative replan limit": {"replan_limit": -1},
            "duplicate decisions": {"decisions": (_decision(), _decision())},
            "decision wrong type": {"decisions": "nope"},
            "decision entry wrong type": {"decisions": (object(),)},
            "bad budget fingerprint": {"budget_ledger_fingerprint": "sha256:abc"},
            "bad lease fingerprint": {"lease_fingerprints": ("sha256:zz",)},
            "duplicate lease fingerprint": {"lease_fingerprints": (_FP_A, _FP_A)},
            "bad approval fingerprint": {"approval_fingerprints": ("nope",)},
            "lease fingerprints wrong type": {"lease_fingerprints": _FP_A},
            "non-bool exploration": {"exploration_enabled": "false"},
            "empty evidence_id": {"evidence_id": ""},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _evidence(**overrides)
        with self.assertRaises(SchemaValidationError):
            _evidence(decisions=({"decision": "bogus"},))


class ResourceLeaseTests(unittest.TestCase):
    def test_valid_lease_round_trip(self) -> None:
        lease = _lease()
        self.assertEqual(_json_round_trip(ResourceLease, lease), lease)
        self.assertEqual(lease.fencing_token, 7)
        self.assertEqual(lease.acquired_at_unix_s, 1000.0)
        self.assertEqual(lease.expires_at_unix_s, 1060.0)

    def test_invalid_lease_fields_rejected(self) -> None:
        cases = {
            "zero fencing token": {"fencing_token": 0},
            "negative fencing token": {"fencing_token": -1},
            "bool fencing token": {"fencing_token": True},
            "float fencing token": {"fencing_token": 1.5},
            "zero acquired": {"acquired_at_unix_s": 0.0},
            "nan acquired": {"acquired_at_unix_s": float("nan")},
            "nan expires": {"expires_at_unix_s": float("nan")},
            "equal expiry": {"expires_at_unix_s": 1000.0},
            "expiry before acquire": {"expires_at_unix_s": 999.0},
            "empty lease_id": {"lease_id": " "},
            "empty task_id": {"task_id": ""},
            "empty holder_id": {"holder_id": ""},
            "empty resource_id": {"resource_id": ""},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _lease(**overrides)

    def test_expiry_boundary(self) -> None:
        lease = _lease()
        self.assertFalse(lease.is_expired(1000.0))
        self.assertFalse(lease.is_expired(1059.999))
        self.assertTrue(lease.is_expired(1060.0))
        self.assertTrue(lease.is_expired(1061.0))
        with self.assertRaises(SchemaValidationError):
            lease.is_expired(float("nan"))
        with self.assertRaises(SchemaValidationError):
            lease.is_expired(-1.0)

    def test_fencing_token_monotonic(self) -> None:
        older = _lease(fencing_token=7)
        newer = _lease(fencing_token=8)
        newer.ensure_supersedes(older)
        assert_fencing_token_monotonic(7, 8)
        with self.assertRaises(LeaseFencingError):
            _lease(fencing_token=7).ensure_supersedes(older)
        with self.assertRaises(LeaseFencingError):
            _lease(fencing_token=6).ensure_supersedes(older)
        with self.assertRaises(LeaseFencingError):
            _lease(fencing_token=9, resource_id="endpoint-2").ensure_supersedes(older)
        with self.assertRaises(SchemaValidationError):
            newer.ensure_supersedes("not-a-lease")  # type: ignore[arg-type]
        with self.assertRaises(LeaseFencingError):
            assert_fencing_token_monotonic(7, 7)
        with self.assertRaises(LeaseFencingError):
            assert_fencing_token_monotonic(7, 6)
        with self.assertRaises(SchemaValidationError):
            assert_fencing_token_monotonic(0, 1)
        with self.assertRaises(SchemaValidationError):
            assert_fencing_token_monotonic(1, True)


class BudgetLedgerTests(unittest.TestCase):
    def test_valid_ledger_round_trip(self) -> None:
        ledger = _ledger()
        self.assertEqual(_json_round_trip(BudgetLedger, ledger), ledger)
        self.assertEqual(ledger.available_minor_units, 650)
        wire = ledger.to_dict()
        self.assertEqual(wire["currency"], "USD")
        self.assertEqual(wire["currency_minor_unit"], 2)
        self.assertEqual(wire["limit_minor_units"], 1000)
        self.assertEqual(wire["reserved_minor_units"], 250)
        self.assertEqual(wire["spent_minor_units"], 100)

    def test_invalid_ledger_fields_rejected(self) -> None:
        cases = {
            "negative limit": {"limit_minor_units": -1},
            "negative reserved": {"reserved_minor_units": -1},
            "negative spent": {"spent_minor_units": -1},
            "bool limit": {"limit_minor_units": True},
            "float limit": {"limit_minor_units": 10.0},
            "over limit": {"reserved_minor_units": 900, "spent_minor_units": 101},
            "lowercase currency": {"currency": "usd"},
            "bad currency": {"currency": "US"},
            "negative minor unit": {"currency_minor_unit": -1},
            "too large minor unit": {"currency_minor_unit": 7},
            "bool minor unit": {"currency_minor_unit": True},
            "zero updated_at": {"updated_at_unix_s": 0.0},
            "nan updated_at": {"updated_at_unix_s": float("nan")},
            "empty ledger_id": {"ledger_id": ""},
            "empty task_id": {"task_id": ""},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _ledger(**overrides)

    def test_exact_limit_is_allowed(self) -> None:
        ledger = _ledger(reserved_minor_units=400, spent_minor_units=600)
        self.assertEqual(ledger.available_minor_units, 0)
        self.assertEqual(_json_round_trip(BudgetLedger, ledger), ledger)
        zero = _ledger(limit_minor_units=0, reserved_minor_units=0, spent_minor_units=0)
        self.assertEqual(zero.available_minor_units, 0)


class ApprovalEventTests(unittest.TestCase):
    def test_valid_approval_chain_and_authorization(self) -> None:
        pending = _approval()
        self.assertEqual(_json_round_trip(ApprovalEvent, pending), pending)
        self.assertFalse(pending.authorizes(_FP_A))
        self.assertEqual(set(APPROVAL_STATES), {"pending", "approved", "denied", "revoked", "expired"})
        self.assertEqual(APPROVAL_TRANSITIONS["pending"], ("approved", "denied", "expired"))
        approved = _next_approval(pending)
        approved.follows(pending)
        self.assertTrue(approved.authorizes(_FP_A))
        self.assertFalse(approved.authorizes(_FP_B))
        revoked = _next_approval(
            approved,
            seq=2,
            state="revoked",
            previous_event_fingerprint=approved.fingerprint,
            reason="revoked after review",
            occurred_at_unix_s=1010.0,
        )
        revoked.follows(approved)
        self.assertFalse(revoked.authorizes(_FP_A))
        self.assertEqual(pending.fingerprint, _approval().fingerprint)
        self.assertNotEqual(pending.fingerprint, approved.fingerprint)
        self.assertNotEqual(approved.fingerprint, revoked.fingerprint)
        self.assertEqual(_json_round_trip(ApprovalEvent, revoked), revoked)

    def test_invalid_approval_transitions_and_chains_rejected(self) -> None:
        pending = _approval()
        with self.assertRaises(ApprovalAuditError):
            _next_approval(pending, state="revoked").follows(pending)
        approved = _next_approval(pending)
        with self.assertRaises(ApprovalAuditError):
            _next_approval(
                approved,
                seq=2,
                state="pending",
                previous_event_fingerprint=approved.fingerprint,
            ).follows(approved)
        with self.assertRaises(ApprovalAuditError):
            _next_approval(pending, seq=3).follows(pending)
        with self.assertRaises(ApprovalAuditError):
            _next_approval(pending, previous_event_fingerprint=_FP_D).follows(pending)
        with self.assertRaises(ApprovalAuditError):
            _next_approval(pending, approval_id="approval-2").follows(pending)
        with self.assertRaises(SchemaValidationError):
            approved.follows("not-an-event")  # type: ignore[arg-type]

    def test_invalid_approval_fields_rejected(self) -> None:
        cases = {
            "unknown state": {"state": "maybe"},
            "negative seq": {"seq": -1},
            "bool seq": {"seq": True},
            "float seq": {"seq": 1.5},
            "non-fingerprint action": {"action_fingerprint": "approved"},
            "malformed previous": {"previous_event_fingerprint": "sha256:abc"},
            "zero time": {"occurred_at_unix_s": 0.0},
            "nan time": {"occurred_at_unix_s": float("nan")},
            "empty actor": {"actor_id": " "},
            "empty reason": {"reason": ""},
            "empty task_id": {"task_id": ""},
            "empty approval_id": {"approval_id": ""},
        }
        for label, overrides in cases.items():
            with self.subTest(label):
                with self.assertRaises(SchemaValidationError):
                    _approval(**overrides)
        with self.assertRaises(SchemaValidationError):
            _approval().authorizes("bad")
        with self.assertRaises(SchemaValidationError):
            _approval(previous_event_fingerprint="")

    def test_approval_events_are_frozen(self) -> None:
        pending = _approval()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            pending.state = "approved"
        with self.assertRaises(dataclasses.FrozenInstanceError):
            pending.previous_event_fingerprint = _FP_D


class FrozenSchemaTests(unittest.TestCase):
    def test_all_schemas_are_frozen(self) -> None:
        for cls, sample in _samples():
            field_name = dataclasses.fields(sample)[0].name
            with self.subTest(schema=cls.__name__):
                with self.assertRaises(dataclasses.FrozenInstanceError):
                    setattr(sample, field_name, "tampered")
        verifier = _verifier()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            verifier.kind = "human"


class ImportBoundaryTests(unittest.TestCase):
    STDLIB_IMPORTS = {
        "__future__",
        "hashlib",
        "json",
        "math",
        "re",
        "collections",
        "dataclasses",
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

    def test_schemas_module_imports_only_stdlib(self) -> None:
        modules = self._imported_modules(self._package_file("schemas.py"))
        roots = {module.split(".")[0] for module in modules}
        self.assertTrue(roots)
        self.assertLessEqual(roots, self.STDLIB_IMPORTS)
        self.assertFalse(any(module.startswith(".") for module in modules))
        for module in modules:
            for forbidden in self.PROVIDER_ROOTS:
                self.assertNotIn(
                    forbidden,
                    module.lower(),
                    msg=f"provider-like import {module!r}",
                )

    def test_init_module_uses_relative_imports_only(self) -> None:
        modules = self._imported_modules(self._package_file("__init__.py"))
        self.assertTrue(modules)
        for module in modules:
            self.assertTrue(
                module == "__future__" or module.startswith("."),
                msg=f"unexpected non-relative import {module!r}",
            )
            for forbidden in self.PROVIDER_ROOTS:
                self.assertNotIn(forbidden, module.lower())

    def test_no_provider_or_adapter_modules_loaded(self) -> None:
        loaded_roots = {module.split(".")[0] for module in sys.modules}
        for forbidden in self.PROVIDER_ROOTS:
            self.assertNotIn(forbidden, loaded_roots, msg=f"loaded provider module {forbidden}")
        self.assertNotIn("aihub_adapters", loaded_roots)


if __name__ == "__main__":
    unittest.main(verbosity=2)
