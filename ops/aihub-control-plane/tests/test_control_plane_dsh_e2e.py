"""Offline P1 control-plane -> P0 DSH adapter end-to-end integration test.

Runs the frozen P1 control-plane loop against the real ``DshHarnessAdapter``
with only the existing local OpenAI-compatible stub
(``ops/aihub-adapters/tests/support.py``) and an isolated ``DSH_HOME``.  No
real credentials and no external network are used: ``DEEPSEEK_API_KEY`` is
blanked by the helper env, the headless profile points at
``http://127.0.0.1:<stub-port>/v1`` with a synthetic local API key, and the
stub only listens on 127.0.0.1.

Run with the system Python from the repository root:

    python3 -B -m unittest discover -s ops/aihub-control-plane/tests \
        -p 'test_control_plane_dsh_e2e.py' -v

The integration executes in an isolated child interpreter of the system
Python (``--child`` mode of this file) and the parent test asserts its exit
status and structured report.  This mirrors test_engine_temporal_real.py and
keeps ``aihub_adapters`` out of the shared unittest discovery process, so the
existing import-boundary tests (test_acceptance_registry.py,
test_control_plane.py, test_scheduler.py, test_schemas.py) keep observing a
clean ``sys.modules``.  The test skips with an explicit reason when no DSH
binary is available on the host or when the binary cannot answer
``--version``.

Scope: this is an offline local-stub integration of the P1 loop + real P0 DSH
adapter.  It is not proof against a real model, a remote provider, or a
multi-level production deployment.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
OPS_ROOT = PACKAGE_ROOT.parent
CONTRACT_ROOT = OPS_ROOT / "aihub-harness-contract"
ADAPTERS_ROOT = OPS_ROOT / "aihub-adapters"
ADAPTER_TESTS = ADAPTERS_ROOT / "tests"
for _path in (CONTRACT_ROOT, PACKAGE_ROOT, ADAPTERS_ROOT, ADAPTER_TESTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from harness_contract import HARNESS_CONTRACT_VERSION  # noqa: E402
from aihub_control_plane.acceptance import VERDICT_ACCEPTED  # noqa: E402
from aihub_control_plane.control_plane import (  # noqa: E402
    OUTCOME_ACCEPTED,
    RUN_ACCEPTED,
    ControlPlane,
    SubtaskOptions,
)
from aihub_control_plane.registry import HarnessRegistry  # noqa: E402
from aihub_control_plane.schemas import (  # noqa: E402
    EndpointResourceProfile,
    SubtaskContract,
    VerifierMetadata,
)

TASK_ID = "task-dsh-e2e"
PLAN_ID = "plan-dsh-e2e"
MARKER = "DSH_P1_LOOP_E2E_OK_9f3a"
S1_PROMPT = f"Reply with {MARKER} and finish. (subtask s1)"
S2_PROMPT = f"Reply with {MARKER} and finish. (subtask s2)"
MARKER_CRITERION = json.dumps(
    {
        "criterion_id": "marker",
        "selector": "$.text",
        "operator": "contains",
        "expected": MARKER,
    }
)
PROFILE_ID = "profile-dsh-e2e"
ENDPOINT_ID = "endpoint-dsh-e2e"
WORKSPACE_REF = "ws-dsh-e2e"
COST_PER_RUN_MINOR_UNITS = 100
BUDGET_LIMIT_MINOR_UNITS = 500
REPORT_PREFIX = "P1_DSH_E2E_REPORT "
SKIP_PREFIX = "P1_DSH_E2E_SKIP "
CHILD_SKIP_EXIT = 77


class _DshUnavailable(RuntimeError):
    """Raised in child mode when the DSH binary cannot be used on this host."""


def _subtask(
    subtask_id: str, prompt: str, *, dependencies: tuple[str, ...] = ()
) -> SubtaskContract:
    return SubtaskContract(
        task_id=TASK_ID,
        subtask_id=subtask_id,
        task_kind="leaf_coding_task",
        harness_contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": prompt},
        acceptance_criteria=(MARKER_CRITERION,),
        verifier=VerifierMetadata(
            verifier_id="verifier.marker",
            verifier_version="verifier.v1",
            kind="command",
            entrypoint="python3 -B -m unittest -q",
            timeout_s=120.0,
            deterministic=True,
            parameters={"cwd": "workspace"},
        ),
        dependencies=dependencies,
        budget_limit_minor_units=BUDGET_LIMIT_MINOR_UNITS,
        budget_currency="USD",
        budget_currency_minor_unit=2,
    )


def _dsh_processes_for(home: pathlib.Path, workspace: pathlib.Path) -> list[str]:
    """Return descriptions of live processes still bound to the isolated DSH env."""
    proc_root = pathlib.Path("/proc")
    if not proc_root.is_dir():
        return []
    home_entry = f"DSH_HOME={home}".encode("utf-8")
    own_pid = os.getpid()
    found: list[str] = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid == own_pid:
            continue
        try:
            cwd: pathlib.Path | None = pathlib.Path(os.readlink(entry / "cwd")).resolve()
        except OSError:
            cwd = None
        try:
            cmdline = (
                (entry / "cmdline")
                .read_bytes()
                .replace(b"\x00", b" ")
                .decode("utf-8", "replace")
                .strip()
            )
        except OSError:
            continue
        if cwd is not None and (cwd == workspace or workspace in cwd.parents):
            found.append(f"pid={pid} cwd={cwd} cmdline={cmdline}")
            continue
        try:
            environ = (entry / "environ").read_bytes()
        except OSError:
            continue
        if home_entry in environ.split(b"\x00"):
            found.append(f"pid={pid} cmdline={cmdline}")
    return found


def _run_e2e(case: unittest.TestCase, dsh_bin: str) -> dict:
    """Execute the P1 -> real DSH adapter path and return a summary report."""
    import support
    from aihub_adapters import DshHarnessAdapter

    with support.StubModelServer(MARKER) as server:
        with tempfile.TemporaryDirectory(prefix="aihub-p1-dsh-e2e-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            home = support.make_dsh_home(base / "home", server.port)
            env = support.clean_dsh_env(home, {})
            # Offline/no-real-credentials guardrails: isolated DSH_HOME,
            # blank real provider key, synthetic local stub key only.
            case.assertEqual(env["DSH_HOME"], str(home))
            case.assertEqual(env["HOME"], str(home))
            case.assertEqual(env["DEEPSEEK_API_KEY"], "")
            case.assertEqual(env["LOCAL_STUB_API_KEY"], "local-test-key")
            patch_text = (home / "profiles" / "headless" / "cordis.patch.yml").read_text(
                encoding="utf-8"
            )
            case.assertIn(f"http://127.0.0.1:{server.port}/v1", patch_text)
            case.assertNotIn("api.deepseek.com", patch_text)

            adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=dsh_bin,
                dsh_home=home,
                env=env,
                inherit_env=False,
                approval_policy="never",
                result_timeout_s=120.0,
            )
            descriptor = adapter.describe()
            if "dsh_version=unavailable" in descriptor.notes:
                raise _DshUnavailable(
                    f"DSH binary {dsh_bin!r} did not answer --version on this host"
                )
            case.assertEqual(descriptor.harness_id, "aihub.leaf.coding.v1")
            case.assertEqual(descriptor.backend, "dsh")
            case.assertEqual(descriptor.task_kinds, ("leaf_coding_task",))
            case.assertTrue(descriptor.implementation_digest.startswith("sha256:"))

            registry = HarnessRegistry()
            registry.register(descriptor, adapter)
            profile = EndpointResourceProfile(
                profile_id=PROFILE_ID,
                endpoint_id=ENDPOINT_ID,
                harness_id=descriptor.harness_id,
                backend=descriptor.backend,
                max_concurrency=1,
                currency="USD",
                currency_minor_unit=2,
                cost_per_run_minor_units=COST_PER_RUN_MINOR_UNITS,
                harness_contract_version=HARNESS_CONTRACT_VERSION,
                capability_tags=descriptor.capability_tags,
                latency_p50_s=2.0,
                latency_p95_s=5.0,
                notes="local DSH adapter profile for offline P1 e2e",
            )
            cp = ControlPlane(registry=registry, profiles=[profile])

            s1 = _subtask("s1", S1_PROMPT)
            s2 = _subtask("s2", S2_PROMPT, dependencies=("s1",))
            submission = cp.submit(
                TASK_ID,
                [s1, s2],
                options={
                    "s1": SubtaskOptions(
                        approval_class="change_control",
                        workspace_ref=WORKSPACE_REF,
                    ),
                    "s2": SubtaskOptions(workspace_ref=WORKSPACE_REF),
                },
                plan_id=PLAN_ID,
            )

            # --- schedule decision + plan evidence at submit time ------------
            records = {r.subtask_id: r for r in submission.schedule.records}
            case.assertEqual(records["s1"].decision.decision, "scheduled")
            case.assertEqual(records["s2"].decision.decision, "scheduled")
            case.assertEqual((records["s1"].wave, records["s2"].wave), (0, 1))
            dispatch_s2 = submission.schedule.dispatch_for("s2")
            case.assertEqual(dispatch_s2.depends_on, ("s1",))
            case.assertEqual(dispatch_s2.depends_on_attempt_task_ids, ("s1:a1",))

            entries = cp.evidence.entries
            counts = Counter(entry.kind for entry in entries)
            case.assertEqual(counts["schedule_decision"], 2)
            case.assertEqual(counts["plan_evidence"], 1)
            case.assertEqual(counts["budget_ledger"], 1)  # ledger_opened only
            case.assertEqual(counts["approval_event"], 0)
            case.assertEqual(counts["resource_lease"], 0)
            case.assertEqual(counts["harness_result"], 0)
            plan_entry = next(e for e in entries if e.kind == "plan_evidence")
            case.assertEqual(
                plan_entry.payload["evidence_id"],
                submission.schedule.evidence.evidence_id,
            )
            decision_entries = [
                e for e in entries if e.kind == "schedule_decision"
            ]
            case.assertEqual(
                sorted(
                    item["decision_id"] for item in plan_entry.payload["decisions"]
                ),
                sorted(e.payload["decision_id"] for e in decision_entries),
            )
            ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
            case.assertEqual(ledger.limit_minor_units, 2 * BUDGET_LIMIT_MINOR_UNITS)
            case.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units), (0, 0)
            )
            case.assertEqual(
                server.post_requests, [], "submit must not dispatch the model"
            )

            # --- approval gate (only s1 requires approval) -------------------
            requests = cp.request_approvals(submission, requested_by="planner-e2e")
            case.assertEqual([r.task_id for r in requests], ["s1:a1"])
            approved = cp.approve(requests[0].approval_id, "reviewer-e2e")
            case.assertEqual(approved.state, "approved")
            approval_entries = [
                e for e in cp.evidence.entries if e.kind == "approval_event"
            ]
            case.assertEqual(
                [e.payload["state"] for e in approval_entries],
                ["pending", "approved"],
            )

            # --- run the DAG through the real DSH adapter --------------------
            result = cp.run(submission)
            case.assertEqual(result.status, RUN_ACCEPTED)
            case.assertTrue(result.accepted)
            case.assertEqual([o.subtask_id for o in result.outcomes], ["s1", "s2"])
            for outcome in result.outcomes:
                case.assertEqual(outcome.status, OUTCOME_ACCEPTED, outcome.error)
                case.assertTrue(outcome.accepted)
                case.assertEqual(outcome.verdict, VERDICT_ACCEPTED)
                case.assertEqual(len(outcome.attempts), 1)
                attempt = outcome.attempts[0]
                case.assertIsNone(attempt.error)
                case.assertIsNotNone(attempt.run_id)
                case.assertTrue(
                    attempt.run_id.startswith("dsh-"),
                    f"expected real adapter run id, got {attempt.run_id!r}",
                )
                case.assertEqual(attempt.settlement_kind, "fallback")
                case.assertEqual(
                    attempt.settlement_amount_minor_units,
                    COST_PER_RUN_MINOR_UNITS,
                )
                case.assertEqual(cp.leases.lease_state(attempt.lease_id), "released")
                case.assertTrue(attempt.evidence)
            attempts = [outcome.attempts[0] for outcome in result.outcomes]
            case.assertEqual([a.fencing_token for a in attempts], [1, 2])
            case.assertEqual(cp.leases.fencing_token(WORKSPACE_REF), 2)
            case.assertIsNone(cp.leases.current_lease(WORKSPACE_REF))

            # --- real DSH result evidence carries marker text ----------------
            harness_results = [
                e for e in cp.evidence.entries if e.kind == "harness_result"
            ]
            case.assertEqual(
                [e.payload["task_id"] for e in harness_results],
                ["s1:a1", "s2:a1"],
            )
            for entry, attempt in zip(harness_results, attempts):
                payload = entry.payload
                case.assertEqual(payload["status"], "succeeded")
                case.assertIsNone(payload["error"])
                case.assertEqual(payload["run_id"], attempt.run_id)
                case.assertEqual(payload["output"]["backend"], "dsh")
                case.assertTrue(payload["output"].get("backend_run_id"))
                case.assertEqual(payload["output"]["text"], MARKER)

            # Both subtask prompts reached the local stub (DAG order); the
            # stub was the only model endpoint configured in DSH_HOME.
            posts = server.post_requests
            case.assertGreaterEqual(len(posts), 2)
            for path, payload in posts:
                case.assertTrue(path.endswith("/chat/completions"), path)
                case.assertEqual(payload.get("model"), "stub-model")
            request_blobs = [json.dumps(payload) for _, payload in posts]
            s1_indexes = [
                i for i, blob in enumerate(request_blobs) if S1_PROMPT in blob
            ]
            s2_indexes = [
                i for i, blob in enumerate(request_blobs) if S2_PROMPT in blob
            ]
            case.assertTrue(s1_indexes, "s1 prompt never reached the local stub")
            case.assertTrue(s2_indexes, "s2 prompt never reached the local stub")
            case.assertLess(min(s1_indexes), min(s2_indexes))

            # --- acceptance evaluated ----------------------------------------
            case.assertEqual(len(cp.evaluator.records), 2)
            for verdict in cp.evaluator.records:
                case.assertTrue(verdict.accepted)
                case.assertEqual(verdict.harness_status, "succeeded")
            evaluation_entries = [
                e for e in cp.evidence.entries if e.kind == "evaluation"
            ]
            case.assertEqual(
                [e.payload["verdict"] for e in evaluation_entries],
                [VERDICT_ACCEPTED, VERDICT_ACCEPTED],
            )
            case.assertEqual(
                [e.payload["task_id"] for e in evaluation_entries],
                ["s1:a1", "s2:a1"],
            )
            for entry, attempt in zip(evaluation_entries, attempts):
                case.assertEqual(entry.payload["run_id"], attempt.run_id)
                details = entry.payload["details"]
                case.assertTrue(details["accepted"])
                case.assertEqual(details["failed_criteria"], [])
                case.assertTrue(entry.payload["criteria"])
                case.assertTrue(
                    all(item["passed"] for item in entry.payload["criteria"])
                )

            # --- budget reserve/settlement -----------------------------------
            ledger = cp.budget_ledger.get_ledger(TASK_ID, "USD")
            case.assertEqual(
                (ledger.reserved_minor_units, ledger.spent_minor_units),
                (0, 2 * COST_PER_RUN_MINOR_UNITS),
            )
            for attempt in attempts:
                reservation = cp.budget_ledger.get_reservation(
                    attempt.budget_reservation_id
                )
                case.assertEqual(reservation.status, "committed")
                case.assertEqual(
                    reservation.settled_minor_units, COST_PER_RUN_MINOR_UNITS
                )
                case.assertTrue(reservation.fallback)
            budget_entries = [
                e for e in cp.evidence.entries if e.kind == "budget_ledger"
            ]
            # 1 ledger_opened + 2 reserves + 2 fallback settlements.
            case.assertEqual(len(budget_entries), 5)
            case.assertEqual(budget_entries[-1].payload["reserved_minor_units"], 0)
            case.assertEqual(
                budget_entries[-1].payload["spent_minor_units"],
                2 * COST_PER_RUN_MINOR_UNITS,
            )
            case.assertEqual(
                budget_entries[-1].payload["updated_at_unix_s"],
                ledger.updated_at_unix_s,
            )

            # --- lease evidence ----------------------------------------------
            lease_entries = [
                e for e in cp.evidence.entries if e.kind == "resource_lease"
            ]
            case.assertEqual(
                [e.payload["fencing_token"] for e in lease_entries], [1, 2]
            )
            case.assertEqual(
                sorted(e.payload["lease_id"] for e in lease_entries),
                sorted(a.lease_id for a in attempts),
            )

            # --- run events ingested cursor-based -----------------------------
            run_event_entries = [
                e for e in cp.evidence.entries if e.kind == "run_event"
            ]
            case.assertTrue(
                any(
                    e.payload["payload"].get("backend") == "dsh"
                    for e in run_event_entries
                ),
                "expected DSH adapter run events in evidence",
            )
            for outcome in result.outcomes:
                last_seq = cp.evidence.last_seq(outcome.run_id)
                case.assertIsNotNone(last_seq)
                case.assertGreaterEqual(last_seq, 1)
                events = cp.evidence.read_run_events(outcome.run_id)
                case.assertEqual(len(events), last_seq + 1)
                case.assertEqual(
                    [event["seq"] for event in events],
                    list(range(last_seq + 1)),
                )
                case.assertEqual(events[0]["kind"], "started")
                case.assertEqual(events[-1]["kind"], "completed")
            counts = Counter(e.kind for e in cp.evidence.entries)
            case.assertEqual(
                counts["run_event"],
                sum(cp.evidence.last_seq(o.run_id) + 1 for o in result.outcomes),
            )
            case.assertEqual(counts["schedule_decision"], 2)
            case.assertEqual(counts["plan_evidence"], 1)
            case.assertEqual(counts["approval_event"], 2)
            case.assertEqual(counts["resource_lease"], 2)
            case.assertEqual(counts["harness_result"], 2)
            case.assertEqual(counts["evaluation"], 2)
            case.assertEqual(counts["budget_ledger"], 5)

            # --- evidence trace/span ids -------------------------------------
            plan_trace_id = submission.plan_trace_id
            case.assertEqual(
                {e.trace_id for e in cp.evidence.entries}, {plan_trace_id}
            )
            case.assertEqual(result.trace_id, plan_trace_id)
            case.assertIsNotNone(result.span_id)
            span_ids = {span["span_id"] for span in cp.tracer.spans}
            case.assertIn(result.span_id, span_ids)
            case.assertEqual(len(result.evidence), cp.evidence.entry_count)
            for ref in result.evidence:
                entry = cp.evidence.get_entry(ref.key)
                case.assertIsNotNone(entry)
                case.assertEqual(entry.sequence, ref.sequence)
                case.assertEqual(entry.fingerprint, ref.fingerprint)
                case.assertEqual(entry.trace_id, ref.trace_id)
                case.assertEqual(entry.span_id, ref.span_id)
                case.assertEqual(ref.trace_id, plan_trace_id)
                case.assertTrue(ref.span_id)
                case.assertIn(ref.span_id, span_ids)
            for outcome in result.outcomes:
                for ref in outcome.evidence:
                    case.assertEqual(ref.trace_id, plan_trace_id)
                    case.assertIsNotNone(cp.evidence.get_entry(ref.key))

            # --- replay is a pure cache hit (no second DSH run) --------------
            entries_before = cp.evidence.entry_count
            posts_before = len(server.post_requests)
            replay = cp.run(submission)
            case.assertIs(replay, result)
            case.assertEqual(cp.evidence.entry_count, entries_before)
            case.assertEqual(len(server.post_requests), posts_before)

            # --- no lingering DSH processes ----------------------------------
            lingering = _dsh_processes_for(home, workspace)
            if lingering:
                support.wait_until(
                    lambda: not _dsh_processes_for(home, workspace),
                    timeout=10.0,
                )
                lingering = _dsh_processes_for(home, workspace)
            case.assertEqual(
                lingering, [], f"lingering DSH processes remain: {lingering!r}"
            )

            report = {
                "run_accepted": result.accepted,
                "outcome_statuses": [o.status for o in result.outcomes],
                "harness_result_statuses": [
                    e.payload["status"] for e in harness_results
                ],
                "harness_result_texts": [
                    e.payload["output"]["text"] for e in harness_results
                ],
                "evaluation_verdicts": [
                    e.payload["verdict"] for e in evaluation_entries
                ],
                "approval_states": [e.payload["state"] for e in approval_entries],
                "lease_fencing_tokens": [
                    e.payload["fencing_token"] for e in lease_entries
                ],
                "budget_ledger_entries": len(budget_entries),
                "budget_reserved_minor_units": ledger.reserved_minor_units,
                "settled_spent_minor_units": ledger.spent_minor_units,
                "plan_trace_id": plan_trace_id,
                "trace_ids": sorted(
                    {str(e.trace_id) for e in cp.evidence.entries}
                ),
                "all_evidence_trace_ids_match_plan": all(
                    e.trace_id == plan_trace_id for e in cp.evidence.entries
                )
                and all(ref.trace_id == plan_trace_id for ref in result.evidence),
                "stub_post_requests": len(posts),
                "dsh_run_count": sum(
                    1 for a in attempts if a.run_id and a.run_id.startswith("dsh-")
                ),
                "lingering_dsh_processes": len(lingering),
                "evidence_entry_count": cp.evidence.entry_count,
            }
            return report


class ControlPlaneDshE2ETests(unittest.TestCase):
    def test_control_plane_loop_dispatches_through_real_dsh_adapter(self) -> None:
        # Stdlib-only helper import; adapter modules stay out of this process.
        import support

        dsh_bin = support.find_dsh_bin()
        if not dsh_bin:
            self.skipTest(
                "DSH binary not available on this host (install dsh or set AIHUB_DSH_BIN)"
            )
        proc = subprocess.run(
            [sys.executable, "-B", str(pathlib.Path(__file__).resolve()), "--child"],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
        if proc.returncode == CHILD_SKIP_EXIT:
            self.skipTest(
                proc.stdout.strip()
                or "DSH unavailable in child environment (no skip reason reported)"
            )
        self.assertEqual(
            proc.returncode,
            0,
            "P1+DshHarnessAdapter e2e child failed "
            f"(exit {proc.returncode})\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        reports = [
            line for line in proc.stdout.splitlines() if line.startswith(REPORT_PREFIX)
        ]
        self.assertEqual(len(reports), 1, f"missing child report; stdout={proc.stdout!r}")
        report = json.loads(reports[0][len(REPORT_PREFIX):])
        self.assertTrue(report["run_accepted"])
        self.assertEqual(
            report["outcome_statuses"], [OUTCOME_ACCEPTED, OUTCOME_ACCEPTED]
        )
        self.assertEqual(
            report["harness_result_statuses"], ["succeeded", "succeeded"]
        )
        self.assertEqual(report["harness_result_texts"], [MARKER, MARKER])
        self.assertEqual(
            report["evaluation_verdicts"], [VERDICT_ACCEPTED, VERDICT_ACCEPTED]
        )
        self.assertEqual(report["approval_states"], ["pending", "approved"])
        self.assertEqual(report["lease_fencing_tokens"], [1, 2])
        self.assertEqual(report["budget_ledger_entries"], 5)
        self.assertEqual(report["budget_reserved_minor_units"], 0)
        self.assertEqual(
            report["settled_spent_minor_units"], 2 * COST_PER_RUN_MINOR_UNITS
        )
        self.assertTrue(report["plan_trace_id"])
        self.assertEqual(report["trace_ids"], [report["plan_trace_id"]])
        self.assertTrue(report["all_evidence_trace_ids_match_plan"])
        self.assertGreaterEqual(report["stub_post_requests"], 2)
        self.assertEqual(report["dsh_run_count"], 2)
        self.assertEqual(report["lingering_dsh_processes"], 0)
        print(f"P1+DshHarnessAdapter e2e OK: {json.dumps(report, sort_keys=True)}")


def _main(argv: list[str]) -> int:
    case = unittest.TestCase()
    try:
        import support

        dsh_bin = support.find_dsh_bin()
        if not dsh_bin:
            print(
                SKIP_PREFIX
                + "DSH binary not available on this host (install dsh or set AIHUB_DSH_BIN)"
            )
            return CHILD_SKIP_EXIT
        report = _run_e2e(case, dsh_bin)
    except _DshUnavailable as exc:
        print(SKIP_PREFIX + str(exc))
        return CHILD_SKIP_EXIT
    print(REPORT_PREFIX + json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    if "--child" in sys.argv[1:]:
        raise SystemExit(_main(sys.argv))
    unittest.main(verbosity=2)
