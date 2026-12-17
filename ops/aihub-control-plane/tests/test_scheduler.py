"""Tests for the AIHub control-plane P1 scheduler (stdlib unittest only)."""
from __future__ import annotations

import ast
import json
import pathlib
import sys
import unittest
from typing import Any

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = PACKAGE_ROOT.parent / "aihub-harness-contract"
for _path in (CONTRACT_ROOT, PACKAGE_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from harness_contract import (  # noqa: E402
    ContractViolation,
    HarnessDescriptor,
    TaskEnvelope,
)
from aihub_control_plane.schemas import (  # noqa: E402
    HARNESS_CONTRACT_VERSION,
    EndpointResourceProfile,
    PlanEvidence,
    ScheduleDecision,
    SubtaskContract,
    VerifierMetadata,
    compute_fingerprint,
)
from aihub_control_plane.scheduler import (  # noqa: E402
    CAPACITY_REJECTION_CODES,
    CandidateFilterResult,
    CapabilityMatch,
    CompiledDAG,
    CyclicDAGError,
    DAGCompileError,
    DispatchPlan,
    DuplicateSubtaskError,
    ESTIMATOR_VERSION,
    EndpointState,
    HardFilterResult,
    POLICY_CAPABILITY_GREEDY,
    POLICY_ROUND_ROBIN,
    POLICY_VERSIONS,
    REASON_BUDGET_CURRENCY_MISMATCH,
    REASON_BUDGET_CURRENCY_UNSUPPORTED,
    REASON_BUDGET_MINOR_UNIT_MISMATCH,
    REASON_CONTRACT_VERSION_MISMATCH,
    REASON_DEADLINE_EXPIRED,
    REASON_DEADLINE_INFEASIBLE,
    REASON_DEPENDENCY_UNRESOLVED,
    REASON_HARNESS_DESCRIPTOR_MISSING,
    REASON_INPUT_SCHEMA_MISMATCH,
    REASON_ISOLATION_CLASS_MISMATCH,
    REASON_MAX_CONCURRENCY_EXHAUSTED,
    REASON_MISSING_ACCEPTANCE_CRITERIA,
    REASON_MISSING_BUDGET,
    REASON_MISSING_CAPABILITY_TAGS,
    REASON_MISSING_DEADLINE,
    REASON_MISSING_VERIFIER,
    REASON_NO_CANDIDATES,
    REASON_NON_POSITIVE_BUDGET,
    REASON_OUTPUT_SCHEMA_MISMATCH,
    REASON_PROFILE_DISABLED,
    REASON_PROFILE_UNHEALTHY,
    REASON_REPLACEMENT_INCOMPATIBLE,
    REASON_RESOURCE_CONSTRAINT_UNMET,
    REASON_TASK_KIND_UNSUPPORTED,
    REASON_UNKNOWN_CAPABILITY_TAG,
    REASON_UNKNOWN_RESOURCE_CONSTRAINT,
    SCHEDULER_RESULT_SCHEMA_VERSION,
    ScheduleResult,
    SchedulingContractError,
    SchedulingRequirements,
    SubtaskScheduleRecord,
    UnknownDependencyError,
    build_dispatch_plan,
    build_task_envelope,
    budget_cap_usd,
    capability_matching,
    compile_subtask_dag,
    descriptor_snapshot_digest,
    hard_filter_endpoints,
    make_attempt_task_id,
    make_idempotency_key,
    match_capabilities,
    schedule_baseline,
    verify_replacement_compatibility,
)

NOW = 1000.0


def _verifier(**overrides: Any) -> VerifierMetadata:
    data: dict[str, Any] = {
        "verifier_id": "verifier.pytest",
        "verifier_version": "verifier.v1",
        "kind": "command",
        "entrypoint": "python3 -m pytest -q",
        "timeout_s": 120.0,
        "deterministic": True,
        "parameters": {"cwd": "repo"},
    }
    data.update(overrides)
    return VerifierMetadata(**data)


def _descriptor(**overrides: Any) -> HarnessDescriptor:
    data: dict[str, Any] = {
        "harness_id": "aihub.leaf.coding.v1",
        "backend": "dsh",
        "contract_version": HARNESS_CONTRACT_VERSION,
        "task_kinds": ("coding.patch", "test.run"),
        "input_schema": "aihub.input.coding.v1",
        "output_schema": "aihub.output.coding.v1",
        "capability_tags": ("coding", "test", "python"),
        "implementation_digest": "impl-v1",
        "notes": "stub descriptor",
    }
    data.update(overrides)
    return HarnessDescriptor(**data)


def _profile(**overrides: Any) -> EndpointResourceProfile:
    data: dict[str, Any] = {
        "profile_id": "profile-1",
        "endpoint_id": "endpoint-1",
        "harness_id": "aihub.leaf.coding.v1",
        "backend": "dsh",
        "max_concurrency": 2,
        "currency": "USD",
        "currency_minor_unit": 2,
        "cost_per_run_minor_units": 100,
        "harness_contract_version": HARNESS_CONTRACT_VERSION,
        "capability_tags": ("coding", "test"),
        "latency_p50_s": 1.0,
        "latency_p95_s": 2.0,
        "notes": "stub profile",
    }
    data.update(overrides)
    return EndpointResourceProfile(**data)


def _subtask(**overrides: Any) -> SubtaskContract:
    data: dict[str, Any] = {
        "task_id": "task-1",
        "subtask_id": "subtask-1",
        "task_kind": "coding.patch",
        "harness_contract_version": HARNESS_CONTRACT_VERSION,
        "input": {"prompt": "fix bug", "files": ["a.py"]},
        "acceptance_criteria": ("unit tests pass",),
        "verifier": _verifier(),
        "dependencies": (),
        "deadline_unix_s": 5000.0,
        "budget_limit_minor_units": 500,
        "budget_currency": "USD",
        "budget_currency_minor_unit": 2,
    }
    data.update(overrides)
    return SubtaskContract(**data)


def _unbudgeted_subtask(**overrides: Any) -> SubtaskContract:
    data: dict[str, Any] = {
        "budget_limit_minor_units": None,
        "budget_currency": None,
        "budget_currency_minor_unit": None,
    }
    data.update(overrides)
    return _subtask(**data)


def _filter(
    subtask: Any = None,
    profiles: Any = None,
    descriptors: Any = None,
    **kwargs: Any,
) -> HardFilterResult:
    return hard_filter_endpoints(
        _subtask() if subtask is None else subtask,
        [_profile()] if profiles is None else profiles,
        [_descriptor()] if descriptors is None else descriptors,
        NOW,
        **kwargs,
    )


def _reason_payload(decision: ScheduleDecision) -> dict[str, Any]:
    payload = json.loads(decision.reason)
    if not isinstance(payload, dict):
        raise AssertionError("decision reason must decode to a JSON object")
    return payload


def _codes(decision: ScheduleDecision) -> list[str]:
    return list(_reason_payload(decision)["decision_codes"])


class DAGCompileTests(unittest.TestCase):
    def _graph(self, **overrides: Any) -> list[SubtaskContract]:
        return [
            _subtask(subtask_id="subtask-a", input={"prompt": "a"}, **overrides),
            _subtask(
                subtask_id="subtask-b",
                dependencies=("subtask-a",),
                input={"prompt": "b"},
            ),
            _subtask(
                subtask_id="subtask-c",
                dependencies=("subtask-a",),
                input={"prompt": "c"},
            ),
            _subtask(
                subtask_id="subtask-d",
                dependencies=("subtask-b", "subtask-c"),
                input={"prompt": "d"},
            ),
        ]

    def test_topological_order_is_deterministic_and_order_independent(self) -> None:
        subtasks = self._graph()
        first = compile_subtask_dag(subtasks)
        second = compile_subtask_dag(list(reversed(subtasks)))
        third = compile_subtask_dag([subtasks[1], subtasks[3], subtasks[0], subtasks[2]])
        expected = ("subtask-a", "subtask-b", "subtask-c", "subtask-d")
        self.assertEqual(first.topological_order, expected)
        self.assertEqual(second.topological_order, expected)
        self.assertEqual(third.topological_order, expected)
        self.assertEqual(first.graph_digest, second.graph_digest)
        self.assertEqual(first.graph_digest, third.graph_digest)
        self.assertEqual(first.input_digest, second.input_digest)
        self.assertTrue(first.graph_digest.startswith("sha256:"))
        self.assertTrue(first.input_digest.startswith("sha256:"))
        self.assertEqual(
            first.dependencies["subtask-d"],
            ("subtask-b", "subtask-c"),
        )
        self.assertEqual(first.dependents["subtask-a"], ("subtask-b", "subtask-c"))
        self.assertIsInstance(first, CompiledDAG)
        self.assertEqual([st.subtask_id for st in first.subtasks], list(expected))
        self.assertEqual(first.subtask_digests["subtask-a"], first.subtask_digests["subtask-a"])
        self.assertEqual(first.to_dict()["topological_order"], list(expected))

    def test_dependency_tuple_order_does_not_change_graph_digest(self) -> None:
        a = _subtask(subtask_id="subtask-a")
        b = _subtask(subtask_id="subtask-b")
        x1 = _subtask(subtask_id="subtask-x", dependencies=("subtask-a", "subtask-b"))
        x2 = _subtask(subtask_id="subtask-x", dependencies=("subtask-b", "subtask-a"))
        first = compile_subtask_dag([a, b, x1])
        second = compile_subtask_dag([x2, b, a])
        self.assertEqual(first.graph_digest, second.graph_digest)
        self.assertEqual(first.topological_order, ("subtask-a", "subtask-b", "subtask-x"))

    def test_unknown_dependency_is_rejected(self) -> None:
        with self.assertRaises(UnknownDependencyError) as ctx:
            compile_subtask_dag(
                [_subtask(subtask_id="subtask-b", dependencies=("missing-dep",))]
            )
        self.assertIsInstance(ctx.exception, DAGCompileError)
        self.assertEqual(
            ctx.exception.missing_dependencies,
            {"subtask-b": ("missing-dep",)},
        )
        self.assertIn("missing-dep", str(ctx.exception))

    def test_cycle_is_detected_with_cycle_path(self) -> None:
        cyclic = [
            _subtask(subtask_id="subtask-a", dependencies=("subtask-c",)),
            _subtask(subtask_id="subtask-b", dependencies=("subtask-a",)),
            _subtask(subtask_id="subtask-c", dependencies=("subtask-b",)),
        ]
        with self.assertRaises(CyclicDAGError) as ctx:
            compile_subtask_dag(cyclic)
        self.assertIsInstance(ctx.exception, DAGCompileError)
        self.assertEqual(set(ctx.exception.cycle), {"subtask-a", "subtask-b", "subtask-c"})
        self.assertEqual(ctx.exception.cycle[0], ctx.exception.cycle[-1])
        self.assertIn("cycle", str(ctx.exception).lower())
        cycle_from_self = [
            _subtask(subtask_id="subtask-z", dependencies=("subtask-y",)),
            _subtask(subtask_id="subtask-y", dependencies=("subtask-z",)),
        ]
        with self.assertRaises(CyclicDAGError):
            compile_subtask_dag(cycle_from_self)

    def test_duplicate_subtask_id_is_rejected(self) -> None:
        with self.assertRaises(DuplicateSubtaskError) as ctx:
            compile_subtask_dag(
                [
                    _subtask(subtask_id="dup"),
                    _subtask(subtask_id="dup", input={"prompt": "other"}),
                ]
            )
        self.assertEqual(ctx.exception.duplicate_ids, ("dup",))

    def test_digest_changes_with_input_and_deadline(self) -> None:
        base = compile_subtask_dag([_subtask(subtask_id="subtask-a")])
        changed_input = compile_subtask_dag(
            [_subtask(subtask_id="subtask-a", input={"prompt": "other"})]
        )
        changed_deadline = compile_subtask_dag(
            [_subtask(subtask_id="subtask-a", deadline_unix_s=9000.0)]
        )
        self.assertNotEqual(base.graph_digest, changed_input.graph_digest)
        self.assertNotEqual(base.input_digest, changed_input.input_digest)
        self.assertNotEqual(base.graph_digest, changed_deadline.graph_digest)
        self.assertEqual(base.input_digest, changed_deadline.input_digest)

    def test_empty_and_malformed_inputs(self) -> None:
        empty = compile_subtask_dag([])
        self.assertEqual(empty.topological_order, ())
        self.assertEqual(empty.subtasks, ())
        self.assertEqual(compile_subtask_dag([]).graph_digest, empty.graph_digest)
        with self.assertRaises(DAGCompileError):
            compile_subtask_dag([object()])
        with self.assertRaises(DAGCompileError):
            compile_subtask_dag("not-a-list")  # type: ignore[arg-type]


class CapabilityMatchingTests(unittest.TestCase):
    def test_subset_match_and_missing_tags(self) -> None:
        descriptor = _descriptor()
        ok = match_capabilities(descriptor, ("coding", "python"))
        self.assertIsInstance(ok, CapabilityMatch)
        self.assertTrue(ok.compatible)
        self.assertEqual(ok.matched_capability_tags, ("coding", "python"))
        self.assertEqual(ok.missing_capability_tags, ())
        self.assertEqual(ok.unknown_capability_tags, ())
        self.assertEqual(ok.harness_id, "aihub.leaf.coding.v1")

        missing = match_capabilities(descriptor, ("coding", "gpu"))
        self.assertFalse(missing.compatible)
        self.assertEqual(missing.matched_capability_tags, ("coding",))
        self.assertEqual(missing.missing_capability_tags, ("gpu",))
        self.assertEqual(missing.to_dict()["missing_capability_tags"], ["gpu"])

    def test_unknown_vocabulary_tag_fails_closed(self) -> None:
        descriptor = _descriptor(capability_tags=("coding", "gpu"))
        result = match_capabilities(
            descriptor,
            ("coding", "gpu"),
            tag_vocabulary=("coding", "test"),
        )
        self.assertFalse(result.compatible)
        self.assertEqual(result.unknown_capability_tags, ("gpu",))
        self.assertEqual(result.matched_capability_tags, ("coding",))
        self.assertEqual(result.missing_capability_tags, ())
        # A vocabulary that includes every required tag permits matching.
        allowed = match_capabilities(
            descriptor,
            ("coding", "gpu"),
            tag_vocabulary=("coding", "gpu", "test"),
        )
        self.assertTrue(allowed.compatible)
        self.assertEqual(allowed.matched_capability_tags, ("coding", "gpu"))

    def test_capability_matching_is_by_logical_harness_scheduler_view(self) -> None:
        dsh = _descriptor(harness_id="h-b", backend="dsh", implementation_digest="a")
        other = _descriptor(
            harness_id="h-b",
            backend="openhands",
            implementation_digest="b",
            notes="different backend, same scheduler view",
        )
        h_a = _descriptor(
            harness_id="h-a",
            task_kinds=("test.run",),
            capability_tags=("test",),
        )
        first = capability_matching([dsh, h_a], ("coding",))
        second = capability_matching([h_a, other], ("coding",))
        self.assertEqual([item.harness_id for item in first], ["h-a", "h-b"])
        self.assertEqual(
            [item.compatible for item in first],
            [item.compatible for item in second],
        )
        self.assertFalse(first[0].compatible)
        self.assertTrue(first[1].compatible)
        # Audit-only fields do not change capability matching.
        self.assertEqual(
            match_capabilities(dsh, ("coding",)).to_dict(),
            match_capabilities(other, ("coding",)).to_dict(),
        )
        # task_kind filter uses descriptor.task_kinds only.
        filtered = capability_matching([dsh, h_a], ("coding",), task_kind="coding.patch")
        self.assertEqual([item.harness_id for item in filtered], ["h-b"])


class HardFilterTests(unittest.TestCase):
    def test_base_candidate_is_eligible(self) -> None:
        subtask = _subtask()
        profile = _profile()
        result = _filter(subtask, [profile], [_descriptor()])
        self.assertIsInstance(result, HardFilterResult)
        self.assertEqual(len(result.candidates), 1)
        candidate = result.candidates[0]
        self.assertIsInstance(candidate, CandidateFilterResult)
        self.assertTrue(candidate.eligible)
        self.assertEqual(candidate.rejections, ())
        self.assertEqual(candidate.rejection_codes, ())
        self.assertEqual(candidate.harness_id, "aihub.leaf.coding.v1")
        self.assertEqual(candidate.endpoint_id, "endpoint-1")
        self.assertEqual(candidate.profile_id, "profile-1")
        self.assertEqual(candidate.max_concurrency, 2)
        self.assertEqual(candidate.active_runs, 0)
        self.assertEqual(candidate.profile_fingerprint, profile.fingerprint)
        self.assertEqual(
            candidate.descriptor_snapshot_digest,
            descriptor_snapshot_digest(_descriptor()),
        )
        self.assertEqual(result.eligible, (candidate,))
        self.assertEqual(result.rejected, ())
        self.assertEqual(result.rejection_codes, {})
        self.assertEqual(result.to_dict()["eligible_keys"], [candidate.candidate_key])

    def test_missing_capability_tag_rejected(self) -> None:
        result = _filter(
            requirements=SchedulingRequirements(required_capability_tags=("coding", "gpu"))
        )
        candidate = result.candidates[0]
        self.assertFalse(candidate.eligible)
        self.assertEqual(candidate.rejection_codes, (REASON_MISSING_CAPABILITY_TAGS,))
        self.assertIn("gpu", candidate.rejections[0].message)
        self.assertEqual(candidate.matched_capability_tags, ("coding",))
        self.assertEqual(result.rejection_codes[candidate.candidate_key], (REASON_MISSING_CAPABILITY_TAGS,))

    def test_unknown_capability_tag_rejected_with_vocabulary(self) -> None:
        descriptor = _descriptor(capability_tags=("coding", "unknown-tag"))
        result = _filter(
            profiles=[_profile()],
            descriptors=[descriptor],
            requirements={"required_capability_tags": ["coding", "unknown-tag"]},
            tag_vocabulary=["coding", "test"],
        )
        candidate = result.candidates[0]
        self.assertFalse(candidate.eligible)
        self.assertIn(REASON_UNKNOWN_CAPABILITY_TAG, candidate.rejection_codes)
        self.assertNotIn(REASON_MISSING_CAPABILITY_TAGS, candidate.rejection_codes)
        self.assertEqual(candidate.matched_capability_tags, ("coding",))

    def test_task_kind_unsupported_rejected(self) -> None:
        result = _filter(_subtask(task_kind="deploy.production"))
        candidate = result.candidates[0]
        self.assertFalse(candidate.eligible)
        self.assertEqual(candidate.rejection_codes, (REASON_TASK_KIND_UNSUPPORTED,))
        self.assertIn("deploy.production", candidate.rejections[0].message)

    def test_input_and_output_schema_mismatch_rejected(self) -> None:
        input_result = _filter(
            requirements=SchedulingRequirements(input_schema="aihub.input.other.v1")
        )
        self.assertEqual(
            input_result.candidates[0].rejection_codes,
            (REASON_INPUT_SCHEMA_MISMATCH,),
        )
        output_result = _filter(
            requirements=SchedulingRequirements(output_schema="aihub.output.other.v1")
        )
        self.assertEqual(
            output_result.candidates[0].rejection_codes,
            (REASON_OUTPUT_SCHEMA_MISMATCH,),
        )
        both = _filter(
            requirements=SchedulingRequirements(
                input_schema="bad.in",
                output_schema="bad.out",
            )
        )
        self.assertEqual(
            both.candidates[0].rejection_codes,
            (REASON_INPUT_SCHEMA_MISMATCH, REASON_OUTPUT_SCHEMA_MISMATCH),
        )
        matching = _filter(
            requirements=SchedulingRequirements(
                input_schema="aihub.input.coding.v1",
                output_schema="aihub.output.coding.v1",
            )
        )
        self.assertTrue(matching.candidates[0].eligible)

    def test_contract_version_mismatch_rejected(self) -> None:
        descriptor = _descriptor()
        object.__setattr__(descriptor, "contract_version", "aihub.harness.v2")
        result = _filter(descriptors=[descriptor])
        self.assertEqual(
            result.candidates[0].rejection_codes,
            (REASON_CONTRACT_VERSION_MISMATCH,),
        )
        profile = _profile()
        object.__setattr__(profile, "harness_contract_version", "aihub.harness.v2")
        profile_result = _filter(profiles=[profile])
        self.assertEqual(
            profile_result.candidates[0].rejection_codes,
            (REASON_CONTRACT_VERSION_MISMATCH,),
        )
        subtask = _subtask()
        object.__setattr__(subtask, "harness_contract_version", "aihub.harness.v2")
        subtask_result = _filter(subtask=subtask)
        self.assertEqual(
            subtask_result.candidates[0].rejection_codes,
            (REASON_CONTRACT_VERSION_MISMATCH,),
        )

    def test_profile_disabled_and_unhealthy_rejected(self) -> None:
        disabled = _filter(endpoint_states={"profile-1": EndpointState(enabled=False)})
        self.assertEqual(disabled.candidates[0].rejection_codes, (REASON_PROFILE_DISABLED,))
        unhealthy = _filter(endpoint_states={"profile-1": EndpointState(healthy=False)})
        self.assertEqual(unhealthy.candidates[0].rejection_codes, (REASON_PROFILE_UNHEALTHY,))
        both = _filter(
            endpoint_states={"profile-1": {"enabled": False, "healthy": False}}
        )
        self.assertEqual(
            both.candidates[0].rejection_codes,
            (REASON_PROFILE_DISABLED, REASON_PROFILE_UNHEALTHY),
        )
        # Endpoint state may be keyed by endpoint_id as well as profile_id.
        by_endpoint = _filter(endpoint_states={"endpoint-1": EndpointState(healthy=False)})
        self.assertEqual(by_endpoint.candidates[0].rejection_codes, (REASON_PROFILE_UNHEALTHY,))
        # A planner-extended profile object may carry enabled/healthy directly.
        profile = _profile()
        object.__setattr__(profile, "enabled", False)
        by_profile = _filter(profiles=[profile])
        self.assertEqual(by_profile.candidates[0].rejection_codes, (REASON_PROFILE_DISABLED,))

    def test_max_concurrency_exhausted_rejected(self) -> None:
        saturated = _filter(endpoint_states={"profile-1": EndpointState(active_runs=2)})
        self.assertEqual(
            saturated.candidates[0].rejection_codes,
            (REASON_MAX_CONCURRENCY_EXHAUSTED,),
        )
        self.assertEqual(saturated.candidates[0].active_runs, 2)
        self.assertEqual(saturated.candidates[0].max_concurrency, 2)
        over = _filter(endpoint_states={"profile-1": EndpointState(active_runs=3)})
        self.assertEqual(
            over.candidates[0].rejection_codes,
            (REASON_MAX_CONCURRENCY_EXHAUSTED,),
        )
        available = _filter(endpoint_states={"profile-1": EndpointState(active_runs=1)})
        self.assertTrue(available.candidates[0].eligible)

    def test_isolation_class_requirements(self) -> None:
        requirement = SchedulingRequirements(isolation_class="local-workspace")
        missing = _filter(requirements=requirement)
        self.assertEqual(
            missing.candidates[0].rejection_codes,
            (REASON_ISOLATION_CLASS_MISMATCH,),
        )
        local_profile = _profile(
            capability_tags=("coding", "test", "isolation:local-workspace")
        )
        matched = _filter(profiles=[local_profile], requirements=requirement)
        self.assertTrue(matched.candidates[0].eligible)
        container = _filter(
            profiles=[local_profile],
            requirements=SchedulingRequirements(isolation_class="container"),
        )
        self.assertEqual(
            container.candidates[0].rejection_codes,
            (REASON_ISOLATION_CLASS_MISMATCH,),
        )
        resource_form = _filter(
            profiles=[local_profile],
            requirements={
                "resource_constraints": {"isolation_class": "local-workspace"}
            },
        )
        self.assertTrue(resource_form.candidates[0].eligible)
        state_form = _filter(
            endpoint_states={
                "profile-1": EndpointState(
                    attributes={"isolation_class": "local-workspace"}
                )
            },
            requirements=requirement,
        )
        self.assertTrue(state_form.candidates[0].eligible)
        extended_profile = _profile()
        object.__setattr__(extended_profile, "isolation_class", "local-workspace")
        extended = _filter(profiles=[extended_profile], requirements=requirement)
        self.assertTrue(extended.candidates[0].eligible)

    def test_resource_constraints(self) -> None:
        state = {
            "profile-1": EndpointState(
                attributes={
                    "network_egress": "none",
                    "workspace_locality": "local-workspace",
                }
            )
        }
        matches = _filter(
            endpoint_states=state,
            requirements={
                "resource_constraints": {
                    "network_egress": "none",
                    "workspace_locality": "local-workspace",
                }
            },
        )
        self.assertTrue(matches.candidates[0].eligible)
        mismatches = _filter(
            endpoint_states=state,
            requirements={
                "resource_constraints": {"network_egress": "internet"}
            },
        )
        self.assertEqual(
            mismatches.candidates[0].rejection_codes,
            (REASON_RESOURCE_CONSTRAINT_UNMET,),
        )
        profile_tags = _filter(
            profiles=[_profile(capability_tags=("coding", "workspace_locality:local-workspace"))],
            requirements={
                "resource_constraints": {"workspace_locality": "local-workspace"}
            },
        )
        self.assertTrue(profile_tags.candidates[0].eligible)
        required_tags = _filter(
            requirements={
                "resource_constraints": {"required_profile_tags": ["coding", "gpu"]}
            },
        )
        self.assertEqual(
            required_tags.candidates[0].rejection_codes,
            (REASON_RESOURCE_CONSTRAINT_UNMET,),
        )
        missing_profile_tag = _filter(
            requirements={"resource_constraints": {"required_profile_tags": ["coding"]}}
        )
        self.assertTrue(missing_profile_tag.candidates[0].eligible)
        unknown = _filter(
            requirements={"resource_constraints": {"gpu_count": 1}}
        )
        self.assertEqual(
            unknown.candidates[0].rejection_codes,
            (REASON_UNKNOWN_RESOURCE_CONSTRAINT,),
        )

    def test_budget_missing_rejected_when_required(self) -> None:
        subtask = _unbudgeted_subtask()
        rejected = _filter(
            subtask=subtask,
            requirements=SchedulingRequirements(require_budget_cap=True),
        )
        self.assertEqual(rejected.candidates[0].rejection_codes, (REASON_MISSING_BUDGET,))
        allowed = _filter(subtask=subtask)
        self.assertTrue(allowed.candidates[0].eligible)
        with_budget = _filter(
            subtask=_subtask(),
            requirements=SchedulingRequirements(require_budget_cap=True),
        )
        self.assertTrue(with_budget.candidates[0].eligible)

    def test_non_positive_budget_rejected_when_required(self) -> None:
        zero = _subtask(budget_limit_minor_units=0)
        rejected = _filter(
            subtask=zero,
            requirements={"require_budget_cap": True},
        )
        self.assertEqual(
            rejected.candidates[0].rejection_codes,
            (REASON_NON_POSITIVE_BUDGET,),
        )
        # Without the requirement an explicit zero budget is allowed through the filter.
        allowed = _filter(subtask=zero)
        self.assertTrue(allowed.candidates[0].eligible)
        # Planner-extended subtask with an explicit budget_cap_usd attribute.
        extended = _unbudgeted_subtask()
        object.__setattr__(extended, "budget_cap_usd", 0.0)
        extended_result = _filter(subtask=extended)
        self.assertEqual(
            extended_result.candidates[0].rejection_codes,
            (REASON_NON_POSITIVE_BUDGET,),
        )
        positive = _unbudgeted_subtask()
        object.__setattr__(positive, "budget_cap_usd", 2.5)
        self.assertTrue(_filter(subtask=positive).candidates[0].eligible)

    def test_budget_currency_rules(self) -> None:
        non_usd = _subtask(budget_currency="EUR")
        unsupported = _filter(
            subtask=non_usd,
            profiles=[_profile(currency="EUR")],
        )
        self.assertEqual(
            unsupported.candidates[0].rejection_codes,
            (REASON_BUDGET_CURRENCY_UNSUPPORTED,),
        )
        mismatch = _filter(
            subtask=_subtask(),
            profiles=[_profile(currency="EUR")],
        )
        self.assertEqual(
            mismatch.candidates[0].rejection_codes,
            (REASON_BUDGET_CURRENCY_MISMATCH,),
        )

    def test_budget_minor_unit_must_match_profile(self) -> None:
        mismatch = _filter(
            subtask=_subtask(
                budget_limit_minor_units=100,
                budget_currency_minor_unit=2,
            ),
            profiles=[_profile(currency_minor_unit=6, cost_per_run_minor_units=70000)],
            requirements=SchedulingRequirements(require_budget_cap=True),
        )
        candidate = mismatch.candidates[0]
        self.assertFalse(candidate.eligible)
        self.assertEqual(candidate.rejection_codes, (REASON_BUDGET_MINOR_UNIT_MISMATCH,))
        message = candidate.rejections[0].message
        self.assertIn("profile currency_minor_unit 6", message)
        self.assertIn("budget_currency_minor_unit 2", message)
        self.assertIn("USD", message)
        # Matching currency and minor unit is eligible; cap conversion follows the
        # contract's declared minor unit (micro-USD here: 1_000_000 -> 1.0 USD).
        matching_subtask = _subtask(
            budget_limit_minor_units=1_000_000,
            budget_currency_minor_unit=6,
        )
        matching = _filter(
            subtask=matching_subtask,
            profiles=[_profile(currency_minor_unit=6, cost_per_run_minor_units=70000)],
            requirements=SchedulingRequirements(require_budget_cap=True),
        )
        self.assertTrue(matching.candidates[0].eligible)
        self.assertEqual(matching.candidates[0].rejections, ())
        self.assertEqual(budget_cap_usd(matching_subtask), 1.0)
        # Currency mismatch still fails closed when minor units differ as well.
        currency_mismatch = _filter(
            subtask=_subtask(budget_currency="USD"),
            profiles=[_profile(currency="EUR", currency_minor_unit=6)],
        )
        self.assertEqual(
            currency_mismatch.candidates[0].rejection_codes,
            (REASON_BUDGET_CURRENCY_MISMATCH,),
        )

    def test_deadline_rules(self) -> None:
        expired = _filter(_subtask(deadline_unix_s=NOW))
        self.assertEqual(expired.candidates[0].rejection_codes, (REASON_DEADLINE_EXPIRED,))
        past = _filter(_subtask(deadline_unix_s=NOW - 1.0))
        self.assertEqual(past.candidates[0].rejection_codes, (REASON_DEADLINE_EXPIRED,))
        infeasible = _filter(
            _subtask(deadline_unix_s=NOW + 5.0),
            requirements={"min_duration_s": 10.0},
        )
        self.assertEqual(
            infeasible.candidates[0].rejection_codes,
            (REASON_DEADLINE_INFEASIBLE,),
        )
        boundary = _filter(
            _subtask(deadline_unix_s=NOW + 10.0),
            requirements={"min_duration_s": 10.0},
        )
        self.assertTrue(boundary.candidates[0].eligible)
        missing = _filter(
            _subtask(deadline_unix_s=None),
            requirements={"require_deadline": True},
        )
        self.assertEqual(missing.candidates[0].rejection_codes, (REASON_MISSING_DEADLINE,))
        unbounded = _filter(_subtask(deadline_unix_s=None))
        self.assertTrue(unbounded.candidates[0].eligible)

    def test_missing_acceptance_criteria_and_verifier_rejected(self) -> None:
        no_acceptance = _subtask()
        object.__setattr__(no_acceptance, "acceptance_criteria", ())
        result = _filter(subtask=no_acceptance)
        self.assertEqual(
            result.candidates[0].rejection_codes,
            (REASON_MISSING_ACCEPTANCE_CRITERIA,),
        )
        blank_acceptance = _subtask()
        object.__setattr__(blank_acceptance, "acceptance_criteria", ("   ",))
        blank_result = _filter(subtask=blank_acceptance)
        self.assertEqual(
            blank_result.candidates[0].rejection_codes,
            (REASON_MISSING_ACCEPTANCE_CRITERIA,),
        )
        no_verifier = _subtask()
        object.__setattr__(no_verifier, "verifier", None)
        verifier_result = _filter(subtask=no_verifier)
        self.assertEqual(
            verifier_result.candidates[0].rejection_codes,
            (REASON_MISSING_VERIFIER,),
        )

    def test_missing_descriptor_rejected(self) -> None:
        result = _filter(profiles=[_profile()], descriptors=[])
        candidate = result.candidates[0]
        self.assertFalse(candidate.eligible)
        self.assertEqual(
            candidate.rejection_codes,
            (REASON_HARNESS_DESCRIPTOR_MISSING,),
        )
        self.assertEqual(candidate.descriptor_snapshot_digest, "")

    def test_rejection_reasons_recorded_per_candidate(self) -> None:
        profiles = [
            _profile(profile_id="profile-1", endpoint_id="endpoint-1"),
            _profile(profile_id="profile-2", endpoint_id="endpoint-2"),
        ]
        result = _filter(
            profiles=profiles,
            endpoint_states={"profile-1": EndpointState(enabled=False)},
        )
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(
            [candidate.profile_id for candidate in result.candidates],
            ["profile-1", "profile-2"],
        )
        first, second = result.candidates
        self.assertFalse(first.eligible)
        self.assertTrue(second.eligible)
        self.assertEqual(first.rejection_codes, (REASON_PROFILE_DISABLED,))
        self.assertEqual(result.eligible, (second,))
        self.assertEqual(result.rejected, (first,))
        self.assertEqual(
            result.rejection_codes,
            {first.candidate_key: (REASON_PROFILE_DISABLED,)},
        )
        self.assertEqual(
            result.rejection_codes_for_endpoint("endpoint-1"),
            (REASON_PROFILE_DISABLED,),
        )
        self.assertEqual(result.rejection_codes_for_endpoint("endpoint-2"), ())
        with self.assertRaises(SchedulingContractError):
            result.rejection_codes_for_endpoint("missing")

    def test_backend_and_implementation_digest_are_not_filter_predicates(self) -> None:
        dsh = _descriptor(backend="dsh", implementation_digest="impl-1", notes="one")
        other = _descriptor(
            backend="openhands",
            implementation_digest="impl-2",
            notes="two",
        )
        dsh_result = _filter(descriptors=[dsh])
        other_result = _filter(descriptors=[other])
        self.assertTrue(dsh_result.candidates[0].eligible)
        self.assertTrue(other_result.candidates[0].eligible)
        self.assertEqual(dsh_result.candidates[0].rejection_codes, ())
        self.assertEqual(other_result.candidates[0].rejection_codes, ())
        self.assertNotEqual(
            dsh_result.candidates[0].descriptor_snapshot_digest,
            other_result.candidates[0].descriptor_snapshot_digest,
        )
        self.assertNotEqual(
            descriptor_snapshot_digest(dsh),
            descriptor_snapshot_digest(other),
        )
        # A rejection is unchanged when only audit fields change.
        rejected_dsh = _filter(
            descriptors=[dsh],
            requirements={"required_capability_tags": ["gpu"]},
        )
        rejected_other = _filter(
            descriptors=[other],
            requirements={"required_capability_tags": ["gpu"]},
        )
        self.assertEqual(
            rejected_dsh.candidates[0].rejection_codes,
            rejected_other.candidates[0].rejection_codes,
        )
        self.assertEqual(
            rejected_dsh.candidates[0].rejection_codes,
            (REASON_MISSING_CAPABILITY_TAGS,),
        )

    def test_replacement_compatibility_is_checked_in_hard_filter(self) -> None:
        old = _descriptor()
        compatible = _descriptor(
            backend="openhands",
            implementation_digest="impl-2",
            task_kinds=("coding.patch", "test.run", "review.run"),
            capability_tags=("coding", "test", "python", "review"),
        )
        ok = _filter(descriptors=[compatible], previous_descriptors=[old])
        self.assertTrue(ok.candidates[0].eligible)
        incompatible = _descriptor(capability_tags=("coding", "test"))
        rejected = _filter(descriptors=[incompatible], previous_descriptors=[old])
        self.assertEqual(
            rejected.candidates[0].rejection_codes,
            (REASON_REPLACEMENT_INCOMPATIBLE,),
        )
        dropped_kind = _descriptor(task_kinds=("coding.patch",))
        kind_rejected = _filter(descriptors=[dropped_kind], previous_descriptors=[old])
        self.assertEqual(
            kind_rejected.candidates[0].rejection_codes,
            (REASON_REPLACEMENT_INCOMPATIBLE,),
        )
        schema_changed = _descriptor(input_schema="aihub.input.coding.v2")
        schema_rejected = _filter(
            descriptors=[schema_changed], previous_descriptors=[old]
        )
        self.assertEqual(
            schema_rejected.candidates[0].rejection_codes,
            (REASON_REPLACEMENT_INCOMPATIBLE,),
        )

    def test_requirements_can_be_carried_on_extended_subtask(self) -> None:
        subtask = _subtask()
        object.__setattr__(subtask, "required_capability_tags", ("gpu",))
        object.__setattr__(subtask, "isolation_class", "container")
        object.__setattr__(subtask, "input_schema", "aihub.input.other.v1")
        result = _filter(subtask=subtask)
        self.assertEqual(
            result.candidates[0].rejection_codes,
            (
                REASON_MISSING_CAPABILITY_TAGS,
                REASON_INPUT_SCHEMA_MISMATCH,
                REASON_ISOLATION_CLASS_MISMATCH,
            ),
        )
        self.assertEqual(
            set(result.requirements.required_capability_tags),
            {"gpu"},
        )
        budget_subtask = _unbudgeted_subtask()
        object.__setattr__(budget_subtask, "require_budget_cap", True)
        budget_result = _filter(subtask=budget_subtask)
        self.assertEqual(
            budget_result.candidates[0].rejection_codes,
            (REASON_MISSING_BUDGET,),
        )

    def test_invalid_scheduler_inputs_raise_contract_errors(self) -> None:
        with self.assertRaises(SchedulingContractError):
            _filter(requirements={"not_a_field": 1})
        with self.assertRaises(SchedulingContractError):
            _filter(endpoint_states=["not-a-mapping"])
        with self.assertRaises(SchedulingContractError):
            _filter(endpoint_states={"profile-1": {"unknown": True}})
        with self.assertRaises(SchedulingContractError):
            hard_filter_endpoints(_subtask(), [_profile()], [_descriptor()], 0.0)
        with self.assertRaises(SchedulingContractError):
            SchedulingRequirements(required_capability_tags="coding")
        with self.assertRaises(SchedulingContractError):
            SchedulingRequirements(resource_constraints={"required_profile_tags": "coding"})
        with self.assertRaises(SchedulingContractError):
            SchedulingRequirements(isolation_class="")
        conflicting = _subtask()
        object.__setattr__(conflicting, "input_schema", "aihub.input.attr.v1")
        with self.assertRaises(SchedulingContractError):
            _filter(
                subtask=conflicting,
                requirements={"input_schema": "aihub.input.explicit.v1"},
            )
        with self.assertRaises(SchedulingContractError):
            _filter(profiles=[_profile(), _profile()])
        bad_minor_unit = _profile()
        object.__setattr__(bad_minor_unit, "currency_minor_unit", 7)
        with self.assertRaises(SchedulingContractError):
            _filter(profiles=[bad_minor_unit])


class ReplacementCompatibilityTests(unittest.TestCase):
    def test_superset_and_audit_changes_are_compatible(self) -> None:
        old = _descriptor()
        new = _descriptor(
            backend="openhands",
            implementation_digest="impl-v2",
            notes="replacement",
            task_kinds=("coding.patch", "test.run", "review.run"),
            capability_tags=("coding", "test", "python", "review"),
        )
        self.assertEqual(
            verify_replacement_compatibility([old], [new]),
            {"aihub.leaf.coding.v1": True},
        )
        self.assertEqual(
            verify_replacement_compatibility([old], [new], profiles=[_profile()]),
            {"aihub.leaf.coding.v1": True},
        )
        # backend/implementation_digest changes are observable in snapshot digests.
        self.assertNotEqual(descriptor_snapshot_digest(old), descriptor_snapshot_digest(new))

    def test_incompatible_replacements_raise(self) -> None:
        old = _descriptor()
        cases = {
            "dropped-tag": _descriptor(capability_tags=("coding", "test")),
            "dropped-kind": _descriptor(task_kinds=("coding.patch",)),
            "input-schema": _descriptor(input_schema="aihub.input.coding.v2"),
            "output-schema": _descriptor(output_schema="aihub.output.coding.v2"),
        }
        for name, new in cases.items():
            with self.subTest(name=name):
                with self.assertRaises(ContractViolation):
                    verify_replacement_compatibility([old], [new])
        changed_version = _descriptor()
        object.__setattr__(changed_version, "contract_version", "aihub.harness.v2")
        with self.assertRaises(ContractViolation):
            verify_replacement_compatibility([old], [changed_version])

    def test_profile_restricted_replacement_checks(self) -> None:
        old_h1 = _descriptor(harness_id="h-1")
        old_h2 = _descriptor(harness_id="h-2")
        new_h1 = _descriptor(harness_id="h-1", backend="openhands")
        incompatible_h2 = _descriptor(
            harness_id="h-2",
            capability_tags=("coding",),
        )
        profile_h1 = _profile(
            profile_id="profile-h1",
            endpoint_id="endpoint-h1",
            harness_id="h-1",
        )
        # Without profiles, the incompatible h-2 replacement is checked and rejected.
        with self.assertRaises(ContractViolation):
            verify_replacement_compatibility([old_h1, old_h2], [new_h1, incompatible_h2])
        # With profiles limited to h-1, only h-1 is checked.
        self.assertEqual(
            verify_replacement_compatibility(
                [old_h1, old_h2], [new_h1, incompatible_h2], profiles=[profile_h1]
            ),
            {"h-1": True},
        )
        # A profile-bound harness removed from the new snapshot fails closed.
        profile_h2 = _profile(
            profile_id="profile-h2",
            endpoint_id="endpoint-h2",
            harness_id="h-2",
        )
        with self.assertRaises(ContractViolation):
            verify_replacement_compatibility(
                [old_h1, old_h2], [new_h1], profiles=[profile_h1, profile_h2]
            )


class DispatchPlanTests(unittest.TestCase):
    def test_attempt_task_id_and_idempotency_key_are_deterministic(self) -> None:
        subtask = _subtask()
        self.assertEqual(make_attempt_task_id("subtask-1"), "subtask-1:a1")
        self.assertEqual(make_attempt_task_id("subtask-1", 2), "subtask-1:a2")
        with self.assertRaises(SchedulingContractError):
            make_attempt_task_id("subtask-1", 0)
        key = make_idempotency_key(subtask)
        self.assertRegex(key, r"^sha256:[0-9a-f]{64}$")
        self.assertEqual(key, make_idempotency_key(subtask))
        self.assertNotEqual(key, make_idempotency_key(subtask, 2))
        self.assertNotEqual(
            key,
            make_idempotency_key(subtask, task_graph_id="task-graph-other"),
        )
        changed_input = _subtask(input={"prompt": "different"})
        self.assertNotEqual(key, make_idempotency_key(changed_input))
        other_task = _subtask(task_id="task-2")
        self.assertNotEqual(key, make_idempotency_key(other_task))

    def test_build_task_envelope(self) -> None:
        subtask = _subtask()
        envelope = build_task_envelope(subtask)
        self.assertIsInstance(envelope, TaskEnvelope)
        self.assertEqual(envelope.task_id, "subtask-1:a1")
        self.assertEqual(envelope.task_kind, "coding.patch")
        self.assertEqual(envelope.contract_version, HARNESS_CONTRACT_VERSION)
        self.assertEqual(dict(envelope.input), dict(subtask.input))
        self.assertEqual(envelope.idempotency_key, make_idempotency_key(subtask))
        self.assertEqual(envelope.deadline_unix_s, 5000.0)
        self.assertEqual(envelope.budget_usd, 5.0)
        # The envelope input is a defensive copy.
        envelope.input["prompt"] = "mutated"
        self.assertEqual(subtask.input["prompt"], "fix bug")
        second = build_task_envelope(subtask, attempt_no=2)
        self.assertEqual(second.task_id, "subtask-1:a2")
        self.assertNotEqual(second.idempotency_key, envelope.idempotency_key)
        unbudgeted = build_task_envelope(_unbudgeted_subtask(deadline_unix_s=None))
        self.assertIsNone(unbudgeted.budget_usd)
        self.assertIsNone(unbudgeted.deadline_unix_s)

    def test_budget_cap_usd_conversion(self) -> None:
        self.assertEqual(budget_cap_usd(_subtask()), 5.0)
        self.assertEqual(
            budget_cap_usd(_subtask(budget_limit_minor_units=123, budget_currency_minor_unit=3)),
            0.123,
        )
        self.assertEqual(
            budget_cap_usd(
                _subtask(budget_limit_minor_units=100, budget_currency_minor_unit=0)
            ),
            100.0,
        )
        self.assertIsNone(budget_cap_usd(_unbudgeted_subtask()))
        with self.assertRaises(SchedulingContractError):
            budget_cap_usd(_subtask(budget_currency="EUR"))
        extended = _unbudgeted_subtask()
        object.__setattr__(extended, "budget_cap_usd", 1.25)
        self.assertEqual(budget_cap_usd(extended), 1.25)

    def test_build_dispatch_plan(self) -> None:
        subtask = _subtask(dependencies=("subtask-0",))
        graph_digest = "sha256:" + "a" * 64
        plan = build_dispatch_plan(
            subtask,
            harness_id="aihub.leaf.coding.v1",
            profile_id="profile-1",
            endpoint_id="endpoint-1",
            plan_id="plan-1",
            decision_id="decision-1",
            attempt_no=1,
            graph_digest=graph_digest,
            depends_on_attempt_task_ids=("subtask-0:a1",),
        )
        self.assertIsInstance(plan, DispatchPlan)
        self.assertEqual(plan.plan_id, "plan-1")
        self.assertEqual(plan.decision_id, "decision-1")
        self.assertEqual(plan.task_id, "task-1")
        self.assertEqual(plan.subtask_id, "subtask-1")
        self.assertEqual(plan.attempt_no, 1)
        self.assertEqual(plan.attempt_task_id, "subtask-1:a1")
        self.assertEqual(plan.harness_id, "aihub.leaf.coding.v1")
        self.assertEqual(plan.profile_id, "profile-1")
        self.assertEqual(plan.endpoint_id, "endpoint-1")
        self.assertEqual(plan.depends_on, ("subtask-0",))
        self.assertEqual(plan.depends_on_attempt_task_ids, ("subtask-0:a1",))
        self.assertEqual(plan.graph_digest, graph_digest)
        self.assertEqual(plan.input_digest, compute_fingerprint(subtask.input))
        self.assertIsInstance(plan.envelope, TaskEnvelope)
        self.assertEqual(plan.deadline_unix_s, 5000.0)
        self.assertEqual(plan.budget_usd, 5.0)
        serialized = plan.to_dict()
        self.assertEqual(serialized["envelope"]["task_id"], "subtask-1:a1")
        self.assertEqual(serialized["envelope"]["budget_usd"], 5.0)
        json.dumps(serialized, sort_keys=True)
        second = build_dispatch_plan(
            subtask,
            harness_id="aihub.leaf.coding.v1",
            profile_id="profile-1",
            endpoint_id="endpoint-1",
            plan_id="plan-1",
            decision_id="decision-1",
            attempt_no=2,
            graph_digest=graph_digest,
            depends_on_attempt_task_ids=("subtask-0:a1",),
        )
        self.assertEqual(second.attempt_task_id, "subtask-1:a2")
        self.assertNotEqual(second.idempotency_key, plan.idempotency_key)
        with self.assertRaises(SchedulingContractError):
            build_dispatch_plan(
                subtask,
                harness_id="h",
                profile_id="p",
                endpoint_id="e",
                attempt_no=0,
            )


class ScheduleBaselineTests(unittest.TestCase):
    def _chain(self) -> list[SubtaskContract]:
        return [
            _subtask(subtask_id="subtask-c", dependencies=("subtask-b",), input={"prompt": "c"}),
            _subtask(subtask_id="subtask-b", dependencies=("subtask-a",), input={"prompt": "b"}),
            _subtask(subtask_id="subtask-a", input={"prompt": "a"}),
        ]

    def _independent(self, count: int = 4) -> list[SubtaskContract]:
        return [
            _subtask(subtask_id=f"subtask-{name}", input={"prompt": name})
            for name in ("a", "b", "c", "d")[:count]
        ]

    def test_baseline_plan_evidence_and_dispatch_plans(self) -> None:
        subtasks = self._chain()
        result = schedule_baseline(
            subtasks,
            [_profile(max_concurrency=2)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            plan_id="plan-1",
        )
        self.assertIsInstance(result, ScheduleResult)
        self.assertEqual(result.graph.topological_order, ("subtask-a", "subtask-b", "subtask-c"))
        self.assertEqual(result.policy, POLICY_CAPABILITY_GREEDY)
        self.assertEqual(result.policy_version, POLICY_VERSIONS[POLICY_CAPABILITY_GREEDY])
        self.assertEqual(result.estimator_version, ESTIMATOR_VERSION)
        self.assertEqual(len(result.decisions), 3)
        self.assertEqual(
            [decision.decision for decision in result.decisions],
            ["scheduled", "scheduled", "scheduled"],
        )
        self.assertEqual(
            [decision.subtask_id for decision in result.decisions],
            ["subtask-a", "subtask-b", "subtask-c"],
        )
        self.assertEqual(len({decision.decision_id for decision in result.decisions}), 3)
        for decision in result.decisions:
            self.assertEqual(decision.selected_endpoint_id, "endpoint-1")
            self.assertEqual(decision.policy_version, POLICY_VERSIONS[POLICY_CAPABILITY_GREEDY])
            self.assertEqual(decision.estimator_version, ESTIMATOR_VERSION)
            self.assertEqual(decision.decided_at_unix_s, NOW)
            self.assertEqual(decision.score, 3.0)
            self.assertEqual(decision.task_id, "task-1")
            payload = _reason_payload(decision)
            self.assertEqual(payload["outcome"], "scheduled")
            self.assertEqual(payload["graph_digest"], result.graph_digest)
            self.assertEqual(payload["input_digest"], result.input_digest)
            self.assertEqual(payload["subtask_input_digest"], result.graph.input_digests[decision.subtask_id])
            self.assertEqual(payload["descriptor_snapshot_digest"], result.descriptor_snapshot_digest)
            self.assertEqual(payload["profile_snapshot_digest"], result.profile_snapshot_digest)
            self.assertEqual(len(payload["candidate_set"]), 1)
            self.assertTrue(payload["candidate_set"][0]["eligible"])
            self.assertEqual(payload["candidate_set"][0]["endpoint_id"], "endpoint-1")
            self.assertEqual(payload["selected"]["endpoint_id"], "endpoint-1")
            self.assertEqual(payload["requirements"]["require_budget_cap"], False)
            self.assertEqual(payload["attempt"]["task_id"], f"{decision.subtask_id}:a1")
            self.assertEqual(payload["attempt"]["attempt_no"], 1)
            self.assertTrue(payload["attempt"]["idempotency_key"].startswith("sha256:"))
        self.assertEqual([p["wave"] for p in (_reason_payload(d) for d in result.decisions)], [0, 1, 2])
        self.assertEqual(len(result.dispatches), 3)
        self.assertEqual(
            [dispatch.subtask_id for dispatch in result.dispatches],
            ["subtask-a", "subtask-b", "subtask-c"],
        )
        by_subtask = {dispatch.subtask_id: dispatch for dispatch in result.dispatches}
        self.assertEqual(by_subtask["subtask-a"].attempt_task_id, "subtask-a:a1")
        self.assertEqual(by_subtask["subtask-a"].depends_on_attempt_task_ids, ())
        self.assertEqual(by_subtask["subtask-b"].depends_on, ("subtask-a",))
        self.assertEqual(by_subtask["subtask-b"].depends_on_attempt_task_ids, ("subtask-a:a1",))
        self.assertEqual(
            by_subtask["subtask-c"].depends_on_attempt_task_ids,
            ("subtask-b:a1",),
        )
        self.assertEqual(len({d.idempotency_key for d in result.dispatches}), 3)
        for dispatch in result.dispatches:
            self.assertIsInstance(dispatch.envelope, TaskEnvelope)
            self.assertEqual(dispatch.envelope.contract_version, HARNESS_CONTRACT_VERSION)
            self.assertEqual(dispatch.envelope.task_kind, "coding.patch")
            self.assertEqual(dispatch.envelope.budget_usd, 5.0)
            self.assertEqual(dispatch.envelope.deadline_unix_s, 5000.0)
            self.assertEqual(dispatch.graph_digest, result.graph_digest)
            self.assertEqual(dispatch.decision_id, result.decision_for(dispatch.subtask_id).decision_id)
        evidence = result.evidence
        self.assertIsInstance(evidence, PlanEvidence)
        self.assertEqual(evidence.policy_version, POLICY_VERSIONS[POLICY_CAPABILITY_GREEDY])
        self.assertEqual(evidence.estimator_version, ESTIMATOR_VERSION)
        self.assertEqual(evidence.plan_id, "plan-1")
        self.assertEqual(evidence.plan_version, 1)
        self.assertEqual(evidence.created_at_unix_s, NOW)
        self.assertEqual(len(evidence.decisions), 3)
        self.assertTrue(evidence.fingerprint.startswith("sha256:"))
        self.assertEqual(evidence.fingerprint, result.evidence_fingerprint)
        self.assertEqual(PlanEvidence.from_dict(evidence.to_dict()), evidence)
        self.assertEqual(PlanEvidence.from_dict(json.loads(json.dumps(evidence.to_dict()))), evidence)
        self.assertEqual(result.fingerprint, result.fingerprint)
        self.assertEqual(len(result.records), 3)
        for record in result.records:
            self.assertIsInstance(record, SubtaskScheduleRecord)
            self.assertIsInstance(record.requirements, SchedulingRequirements)
            self.assertTrue(record.candidates)
            self.assertEqual(record.decision.decision, "scheduled")
        serialized = result.to_dict()
        self.assertEqual(serialized["schema_version"], SCHEDULER_RESULT_SCHEMA_VERSION)
        self.assertEqual(serialized["graph_digest"], result.graph_digest)
        self.assertEqual(serialized["input_digest"], result.input_digest)
        json.dumps(serialized, sort_keys=True)

    def test_capacity_is_enforced_per_wave_and_dependencies_defers(self) -> None:
        subtasks = [
            _subtask(subtask_id="subtask-a", input={"prompt": "a"}),
            _subtask(subtask_id="subtask-b", input={"prompt": "b"}),
            _subtask(subtask_id="subtask-c", dependencies=("subtask-a",), input={"prompt": "c"}),
            _subtask(subtask_id="subtask-d", dependencies=("subtask-b",), input={"prompt": "d"}),
        ]
        result = schedule_baseline(
            subtasks,
            [_profile(max_concurrency=1)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            plan_id="plan-capacity",
        )
        outcomes = {decision.subtask_id: decision for decision in result.decisions}
        self.assertEqual(outcomes["subtask-a"].decision, "scheduled")
        self.assertEqual(outcomes["subtask-b"].decision, "deferred")
        self.assertEqual(_codes(outcomes["subtask-b"]), [REASON_MAX_CONCURRENCY_EXHAUSTED])
        self.assertIsNone(outcomes["subtask-b"].selected_endpoint_id)
        # subtask-c lives in wave 1 and does not consume wave-0 capacity.
        self.assertEqual(outcomes["subtask-c"].decision, "scheduled")
        self.assertEqual(outcomes["subtask-c"].selected_endpoint_id, "endpoint-1")
        self.assertEqual(outcomes["subtask-d"].decision, "deferred")
        self.assertEqual(_codes(outcomes["subtask-d"]), [REASON_DEPENDENCY_UNRESOLVED])
        self.assertEqual(outcomes["subtask-d"].selected_endpoint_id, None)
        payload_b = _reason_payload(outcomes["subtask-b"])
        self.assertEqual(payload_b["wave"], 0)
        self.assertEqual(payload_b["candidate_set"][0]["active_runs"], 1)
        self.assertEqual(payload_b["candidate_set"][0]["max_concurrency"], 1)
        self.assertIn(REASON_MAX_CONCURRENCY_EXHAUSTED, CAPACITY_REJECTION_CODES)
        self.assertEqual(
            result.dispatched_subtask_ids,
            ("subtask-a", "subtask-c"),
        )
        self.assertEqual(len(result.dispatches), 2)
        self.assertEqual(result.dispatch_for("subtask-c").depends_on_attempt_task_ids, ("subtask-a:a1",))

    def test_capacity_multiple_endpoints_and_round_robin(self) -> None:
        profiles = [
            _profile(profile_id="profile-1", endpoint_id="endpoint-1", max_concurrency=1),
            _profile(profile_id="profile-2", endpoint_id="endpoint-2", max_concurrency=1),
        ]
        subtasks = self._independent(4)
        greedy = schedule_baseline(
            subtasks,
            profiles,
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
        )
        self.assertEqual(
            [decision.decision for decision in greedy.decisions],
            ["scheduled", "scheduled", "deferred", "deferred"],
        )
        self.assertEqual(
            [decision.selected_endpoint_id for decision in greedy.decisions[:2]],
            ["endpoint-1", "endpoint-2"],
        )
        self.assertEqual(_codes(greedy.decisions[2]), [REASON_MAX_CONCURRENCY_EXHAUSTED])
        self.assertEqual(_codes(greedy.decisions[3]), [REASON_MAX_CONCURRENCY_EXHAUSTED])
        self.assertEqual(greedy.dispatched_subtask_ids, ("subtask-a", "subtask-b"))

        wide_profiles = [
            _profile(profile_id="profile-1", endpoint_id="endpoint-1", max_concurrency=2),
            _profile(profile_id="profile-2", endpoint_id="endpoint-2", max_concurrency=2),
        ]
        round_robin = schedule_baseline(
            subtasks,
            wide_profiles,
            [_descriptor()],
            NOW,
            policy=POLICY_ROUND_ROBIN,
            plan_id="plan-rr",
        )
        self.assertEqual(round_robin.policy_version, POLICY_VERSIONS[POLICY_ROUND_ROBIN])
        self.assertEqual(
            [decision.decision for decision in round_robin.decisions],
            ["scheduled", "scheduled", "scheduled", "scheduled"],
        )
        self.assertEqual(
            [decision.selected_endpoint_id for decision in round_robin.decisions],
            ["endpoint-1", "endpoint-2", "endpoint-1", "endpoint-2"],
        )
        self.assertEqual(
            [decision.score for decision in round_robin.decisions],
            [None, None, None, None],
        )
        self.assertEqual(round_robin.evidence.policy_version, POLICY_VERSIONS[POLICY_ROUND_ROBIN])

    def test_dependency_unresolved_and_rejected_outcomes(self) -> None:
        subtasks = [
            _subtask(subtask_id="subtask-a", task_kind="unsupported.kind"),
            _subtask(subtask_id="subtask-b", dependencies=("subtask-a",)),
        ]
        result = schedule_baseline(
            subtasks,
            [_profile(max_concurrency=2)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
        )
        decisions = {decision.subtask_id: decision for decision in result.decisions}
        self.assertEqual(decisions["subtask-a"].decision, "rejected")
        self.assertEqual(_codes(decisions["subtask-a"]), [REASON_TASK_KIND_UNSUPPORTED])
        payload_a = _reason_payload(decisions["subtask-a"])
        self.assertEqual(payload_a["candidate_set"][0]["rejection_codes"], [REASON_TASK_KIND_UNSUPPORTED])
        self.assertEqual(payload_a["candidate_set"][0]["rejections"][0]["code"], REASON_TASK_KIND_UNSUPPORTED)
        self.assertEqual(decisions["subtask-b"].decision, "deferred")
        self.assertEqual(_codes(decisions["subtask-b"]), [REASON_DEPENDENCY_UNRESOLVED])
        payload_b = _reason_payload(decisions["subtask-b"])
        self.assertEqual(payload_b["unresolved_dependencies"], ["subtask-a"])
        # subtask-b would have been eligible on its own candidate; dependency blocks it.
        self.assertTrue(payload_b["candidate_set"][0]["eligible"])
        self.assertEqual(result.dispatches, ())
        self.assertEqual(len(result.evidence.decisions), 2)

    def test_no_candidates_and_missing_descriptor_outcomes(self) -> None:
        no_candidates = schedule_baseline(
            [_subtask()], [], [_descriptor()], NOW, policy=POLICY_CAPABILITY_GREEDY
        )
        decision = no_candidates.decisions[0]
        self.assertEqual(decision.decision, "rejected")
        self.assertEqual(_codes(decision), [REASON_NO_CANDIDATES])
        self.assertEqual(_reason_payload(decision)["candidate_set"], [])
        self.assertEqual(no_candidates.dispatches, ())

        missing_descriptor = schedule_baseline(
            [_subtask()], [_profile()], [], NOW, policy=POLICY_CAPABILITY_GREEDY
        )
        decision = missing_descriptor.decisions[0]
        self.assertEqual(decision.decision, "rejected")
        self.assertIn(REASON_HARNESS_DESCRIPTOR_MISSING, _codes(decision))
        self.assertIsNone(decision.selected_endpoint_id)

    def test_per_subtask_requirements(self) -> None:
        subtasks = [
            _subtask(subtask_id="subtask-a", input={"prompt": "a"}),
            _subtask(subtask_id="subtask-b", input={"prompt": "b"}),
            _subtask(subtask_id="subtask-c", input={"prompt": "c"}),
        ]
        requirements = {
            "subtask-a": {"required_capability_tags": ["gpu"]},
            "subtask-b": {"required_capability_tags": ["coding", "python"]},
        }
        result = schedule_baseline(
            subtasks,
            [_profile(max_concurrency=2)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            requirements=requirements,
        )
        decisions = {decision.subtask_id: decision for decision in result.decisions}
        self.assertEqual(decisions["subtask-a"].decision, "rejected")
        self.assertEqual(_codes(decisions["subtask-a"]), [REASON_MISSING_CAPABILITY_TAGS])
        self.assertEqual(decisions["subtask-b"].decision, "scheduled")
        self.assertEqual(decisions["subtask-c"].decision, "scheduled")
        self.assertEqual(result.dispatched_subtask_ids, ("subtask-b", "subtask-c"))
        payload_b = _reason_payload(decisions["subtask-b"])
        self.assertEqual(payload_b["requirements"]["required_capability_tags"], ["coding", "python"])
        payload_c = _reason_payload(decisions["subtask-c"])
        self.assertEqual(payload_c["requirements"]["required_capability_tags"], [])
        # A single requirements mapping applies to every subtask.
        uniform = schedule_baseline(
            [subtasks[0]],
            [_profile()],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            requirements={"required_capability_tags": ["gpu"]},
        )
        self.assertEqual(uniform.decisions[0].decision, "rejected")
        self.assertEqual(_codes(uniform.decisions[0]), [REASON_MISSING_CAPABILITY_TAGS])
        with self.assertRaises(SchedulingContractError):
            schedule_baseline(
                [subtasks[0]],
                [_profile()],
                [_descriptor()],
                NOW,
                requirements={"missing-subtask": {}},
            )

    def test_budget_minor_unit_mismatch_rejects_before_dispatch_plan(self) -> None:
        mismatch = _subtask(
            subtask_id="subtask-mismatch",
            budget_limit_minor_units=100,
            budget_currency_minor_unit=2,
        )
        result = schedule_baseline(
            [mismatch],
            [_profile(currency_minor_unit=6, cost_per_run_minor_units=70000)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
        )
        decision = result.decisions[0]
        self.assertEqual(decision.decision, "rejected")
        self.assertEqual(_codes(decision), [REASON_BUDGET_MINOR_UNIT_MISMATCH])
        self.assertEqual(result.dispatches, ())

    def test_budget_required_and_deadline_rejections_in_schedule(self) -> None:
        subtasks = [
            _unbudgeted_subtask(subtask_id="subtask-a"),
            _subtask(subtask_id="subtask-b"),
        ]
        result = schedule_baseline(
            subtasks,
            [_profile(max_concurrency=2)],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            requirements={
                "subtask-a": {"require_budget_cap": True},
                "subtask-b": {"require_budget_cap": True},
            },
        )
        decisions = {decision.subtask_id: decision for decision in result.decisions}
        self.assertEqual(decisions["subtask-a"].decision, "rejected")
        self.assertEqual(_codes(decisions["subtask-a"]), [REASON_MISSING_BUDGET])
        self.assertEqual(decisions["subtask-b"].decision, "scheduled")
        self.assertEqual(result.dispatch_for("subtask-b").envelope.budget_usd, 5.0)

        expired = schedule_baseline(
            [_subtask(deadline_unix_s=NOW)],
            [_profile()],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
        )
        self.assertEqual(expired.decisions[0].decision, "rejected")
        self.assertEqual(
            _codes(expired.decisions[0]),
            [REASON_DEADLINE_EXPIRED],
        )
        self.assertEqual(expired.dispatches, ())

    def test_deterministic_replay_and_order_invariance(self) -> None:
        subtasks = self._independent(4)
        profiles = [
            _profile(profile_id="profile-1", endpoint_id="endpoint-1", max_concurrency=2),
            _profile(profile_id="profile-2", endpoint_id="endpoint-2", max_concurrency=2),
        ]
        descriptors = [
            _descriptor(),
            _descriptor(
                harness_id="aihub.leaf.review.v1",
                task_kinds=("review.run",),
                capability_tags=("review",),
            ),
        ]
        for policy in (POLICY_CAPABILITY_GREEDY, POLICY_ROUND_ROBIN):
            with self.subTest(policy=policy):
                first = schedule_baseline(
                    subtasks,
                    profiles,
                    descriptors,
                    NOW,
                    policy=policy,
                    plan_id="plan-replay",
                )
                second = schedule_baseline(
                    subtasks,
                    profiles,
                    descriptors,
                    NOW,
                    policy=policy,
                    plan_id="plan-replay",
                )
                shuffled = schedule_baseline(
                    list(reversed(subtasks)),
                    list(reversed(profiles)),
                    list(reversed(descriptors)),
                    NOW,
                    policy=policy,
                    plan_id="plan-replay",
                )
                self.assertEqual(first.to_dict(), second.to_dict())
                self.assertEqual(first.to_dict(), shuffled.to_dict())
                self.assertEqual(first.fingerprint, second.fingerprint)
                self.assertEqual(first.fingerprint, shuffled.fingerprint)
                self.assertEqual(first.evidence.fingerprint, second.evidence.fingerprint)
                self.assertEqual(first.graph_digest, shuffled.graph_digest)
                self.assertEqual(first.input_digest, shuffled.input_digest)
                self.assertEqual(first.descriptor_snapshot_digest, shuffled.descriptor_snapshot_digest)
                self.assertEqual(first.profile_snapshot_digest, shuffled.profile_snapshot_digest)
                self.assertEqual(
                    [decision.decision_id for decision in first.decisions],
                    [decision.decision_id for decision in shuffled.decisions],
                )
                self.assertEqual(
                    [dispatch.idempotency_key for dispatch in first.dispatches],
                    [dispatch.idempotency_key for dispatch in shuffled.dispatches],
                )

    def test_policy_versions_replan_fields_and_unknown_policy(self) -> None:
        self.assertEqual(
            set(POLICY_VERSIONS),
            {POLICY_CAPABILITY_GREEDY, POLICY_ROUND_ROBIN},
        )
        result = schedule_baseline(
            [_subtask()],
            [_profile()],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
            plan_id="plan-replan",
            plan_version=3,
            replan_round=1,
            replan_limit=2,
            policy_version="aihub.scheduler.custom.v9",
            estimator_version="aihub.estimator.custom.v2",
            exploration_enabled=False,
            budget_ledger_fingerprint="sha256:" + "b" * 64,
        )
        self.assertEqual(result.policy_version, "aihub.scheduler.custom.v9")
        self.assertEqual(result.estimator_version, "aihub.estimator.custom.v2")
        self.assertEqual(result.evidence.policy_version, "aihub.scheduler.custom.v9")
        self.assertEqual(result.evidence.estimator_version, "aihub.estimator.custom.v2")
        self.assertEqual(result.evidence.plan_version, 3)
        self.assertEqual(result.evidence.replan_round, 1)
        self.assertEqual(result.evidence.replan_limit, 2)
        self.assertEqual(result.evidence.budget_ledger_fingerprint, "sha256:" + "b" * 64)
        self.assertEqual(result.decisions[0].policy_version, "aihub.scheduler.custom.v9")
        self.assertEqual(result.decisions[0].replan_round, 1)
        with self.assertRaises(SchedulingContractError):
            schedule_baseline(
                [_subtask()],
                [_profile()],
                [_descriptor()],
                NOW,
                policy="unknown_policy",
            )
        with self.assertRaises(SchedulingContractError):
            schedule_baseline(
                [_subtask()],
                [_profile()],
                [_descriptor()],
                NOW,
                replan_round=3,
                replan_limit=2,
            )

    def test_empty_dag_schedule(self) -> None:
        result = schedule_baseline(
            [],
            [_profile()],
            [_descriptor()],
            NOW,
            policy=POLICY_CAPABILITY_GREEDY,
        )
        self.assertEqual(result.decisions, ())
        self.assertEqual(result.dispatches, ())
        self.assertEqual(result.evidence.decisions, ())
        self.assertEqual(result.evidence.policy_version, POLICY_VERSIONS[POLICY_CAPABILITY_GREEDY])
        self.assertEqual(result.graph.topological_order, ())


class ImportBoundaryTests(unittest.TestCase):
    STDLIB_IMPORTS = {
        "__future__",
        "collections",
        "dataclasses",
        "heapq",
        "json",
        "math",
        "pathlib",
        "sys",
        "typing",
    }
    ALLOWED_PROJECT_IMPORTS = {"aihub_control_plane", "harness_contract"}
    FORBIDDEN_IMPORT_ROOTS = (
        "aihub_adapters",
        "openhands",
        "openai",
        "anthropic",
        "litellm",
        "dsh",
        "deepseek",
        "langgraph",
        "langchain",
        "temporalio",
        "hatchet",
        "subprocess",
    )
    FORBIDDEN_LOADED_ROOTS = (
        "aihub_adapters",
        "openhands",
        "openai",
        "anthropic",
        "litellm",
        "dsh",
        "deepseek",
        "langgraph",
        "langchain",
        "temporalio",
        "hatchet",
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

    def test_scheduler_imports_only_stdlib_schemas_and_harness_contract(self) -> None:
        modules = self._imported_modules(self._package_file("scheduler.py"))
        self.assertTrue(modules)
        relative = {module for module in modules if module.startswith(".")}
        self.assertEqual(relative, {".schemas"})
        roots = {module.split(".")[0] for module in modules if not module.startswith(".")}
        self.assertLessEqual(roots, self.STDLIB_IMPORTS | self.ALLOWED_PROJECT_IMPORTS)
        self.assertIn("harness_contract", roots)
        for module in modules:
            lowered = module.lower()
            for forbidden in self.FORBIDDEN_IMPORT_ROOTS:
                self.assertNotIn(forbidden, lowered, msg=f"forbidden import {module!r}")

    def test_no_provider_or_adapter_modules_loaded(self) -> None:
        loaded_roots = {module.split(".")[0] for module in sys.modules}
        for forbidden in self.FORBIDDEN_LOADED_ROOTS:
            self.assertNotIn(
                forbidden,
                loaded_roots,
                msg=f"loaded forbidden module {forbidden}",
            )
        self.assertNotIn("aihub_adapters", loaded_roots)
        # harness_contract is the one allowed project dependency of the scheduler.
        self.assertIn("harness_contract", loaded_roots)


if __name__ == "__main__":
    unittest.main(verbosity=2)
