import ast
import dataclasses
import json
import math
import pathlib
import subprocess
import sys
import unittest
from collections.abc import Mapping

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT.parent / "aihub-harness-contract"
TESTS = pathlib.Path(__file__).resolve().parent
for entry in (str(ROOT), str(CONTRACT_ROOT), str(TESTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from harness_contract import (  # noqa: E402
    ContractViolation,
    HARNESS_CONTRACT_VERSION,
    Harness,
    TaskEnvelope,
    assert_replacement_compatible,
    compatible_harnesses,
)
from aihub_adapters import (  # noqa: E402
    CAPABILITY_TAGS,
    INPUT_SCHEMA,
    LOGICAL_HARNESS_ID,
    OUTPUT_SCHEMA,
    TASK_KINDS,
    DshHarnessAdapter,
    HarnessConflictError,
    OpenHandsHarnessAdapter,
)
import support  # noqa: E402

DSH_BIN = support.find_dsh_bin()
PROVIDER_MODULE_ROOTS = frozenset(
    {"anthropic", "deepseek", "dsh", "litellm", "openai", "openhands", "pydantic"}
)


def make_task(**overrides):
    values = dict(
        task_id="task-1",
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": "Say hello and finish."},
        idempotency_key="idem-1",
    )
    values.update(overrides)
    return TaskEnvelope(**values)


def assert_json_payload(test_case, value, path="$"):
    """Recursively prove a payload is made of detached JSON primitives only."""
    if value is None or isinstance(value, (str, bool, int)):
        json.dumps(value, allow_nan=False)
        return
    if isinstance(value, float):
        test_case.assertTrue(math.isfinite(value), f"{path} must be a finite JSON number")
        json.dumps(value, allow_nan=False)
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            test_case.assertIsInstance(key, str, f"{path} has a non-string key: {key!r}")
            assert_json_payload(test_case, item, f"{path}[{key!r}]")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            assert_json_payload(test_case, item, f"{path}[{index}]")
        return
    test_case.fail(f"{path} is not a JSON primitive/object/array: {type(value)!r}")


class AdapterContractTests(unittest.TestCase):
    def test_adapters_are_protocol_conformant_and_have_same_scheduler_view(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            dsh = DshHarnessAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env(),
                inherit_env=False,
                implementation_digest="sha256:dsh-old",
            )
            openhands = OpenHandsHarnessAdapter(
                workspace,
                implementation_digest="sha256:oh-old",
            )
            self.assertIsInstance(dsh, Harness)
            self.assertIsInstance(openhands, Harness)
            dsh_desc = dsh.describe()
            oh_desc = openhands.describe()
            self.assertEqual(dsh.describe(), dsh_desc)
            self.assertEqual(openhands.describe(), oh_desc)
            expected_view = (
                LOGICAL_HARNESS_ID,
                TASK_KINDS,
                CAPABILITY_TAGS,
                INPUT_SCHEMA,
                OUTPUT_SCHEMA,
            )
            for desc in (dsh_desc, oh_desc):
                self.assertEqual(desc.harness_id, LOGICAL_HARNESS_ID)
                self.assertEqual(desc.contract_version, HARNESS_CONTRACT_VERSION)
                self.assertEqual(desc.scheduler_view, expected_view)
                json.dumps(dataclasses.asdict(desc), allow_nan=False)
                self.assertNotIn(desc.implementation_digest, repr(desc.scheduler_view))
            self.assertEqual(dsh_desc.scheduler_view, oh_desc.scheduler_view)
            self.assertEqual(dsh_desc.backend, "dsh")
            self.assertEqual(oh_desc.backend, "openhands")
            self.assertNotEqual(dsh_desc.backend, oh_desc.backend)
            self.assertNotEqual(dsh_desc.implementation_digest, oh_desc.implementation_digest)
            self.assertNotEqual(dsh_desc.notes, oh_desc.notes)
            self.assertTrue(assert_replacement_compatible(dsh_desc, oh_desc))
            self.assertTrue(assert_replacement_compatible(oh_desc, dsh_desc))
            self.assertEqual(
                compatible_harnesses([dsh_desc, oh_desc], "leaf_coding_task"),
                (LOGICAL_HARNESS_ID,),
            )
            self.assertEqual(
                compatible_harnesses([dsh_desc, oh_desc], "unknown_task_kind"), ()
            )

    @unittest.skipUnless(DSH_BIN, "real DSH binary is not installed on this host")
    def test_real_installed_dsh_and_openhands_descriptors_share_scheduler_view(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            dsh = DshHarnessAdapter(workspace, dsh_bin=DSH_BIN)
            openhands = OpenHandsHarnessAdapter(workspace)
            dsh_desc = dsh.describe()
            oh_desc = openhands.describe()
            self.assertEqual(dsh_desc.backend, "dsh")
            self.assertEqual(oh_desc.backend, "openhands")
            self.assertIn("dsh_version=", dsh_desc.notes)
            self.assertTrue(dsh_desc.implementation_digest.startswith("sha256:"))
            self.assertTrue(oh_desc.implementation_digest.startswith("sha256:"))
            self.assertNotEqual(
                dsh_desc.implementation_digest, oh_desc.implementation_digest
            )
            self.assertEqual(dsh_desc.scheduler_view, oh_desc.scheduler_view)
            self.assertNotIn(dsh_desc.implementation_digest, repr(dsh_desc.scheduler_view))
            self.assertNotIn(oh_desc.implementation_digest, repr(oh_desc.scheduler_view))
            self.assertTrue(assert_replacement_compatible(dsh_desc, oh_desc))
            self.assertTrue(assert_replacement_compatible(oh_desc, dsh_desc))
            self.assertEqual(
                compatible_harnesses([dsh_desc, oh_desc], "leaf_coding_task"),
                (LOGICAL_HARNESS_ID,),
            )

    def test_implementation_digest_change_is_replacement_compatible(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            old_dsh = DshHarnessAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env(),
                inherit_env=False,
                implementation_digest="sha256:old",
            )
            new_dsh = DshHarnessAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env(),
                inherit_env=False,
                implementation_digest="sha256:new",
            )
            old_oh = OpenHandsHarnessAdapter(workspace, implementation_digest="sha256:old")
            new_oh = OpenHandsHarnessAdapter(workspace, implementation_digest="sha256:new")
            for old, new in ((old_dsh, new_dsh), (old_oh, new_oh)):
                old_desc = old.describe()
                new_desc = new.describe()
                self.assertEqual(old_desc.backend, new_desc.backend)
                self.assertEqual(old_desc.implementation_digest, "sha256:old")
                self.assertEqual(new_desc.implementation_digest, "sha256:new")
                self.assertEqual(old_desc.scheduler_view, new_desc.scheduler_view)
                self.assertNotIn("sha256:old", repr(old_desc.scheduler_view))
                self.assertNotIn("sha256:new", repr(new_desc.scheduler_view))
                self.assertTrue(assert_replacement_compatible(old_desc, new_desc))
                self.assertTrue(assert_replacement_compatible(new_desc, old_desc))
            base_desc = old_oh.describe()
            digest_only = dataclasses.replace(base_desc, implementation_digest="sha256:third")
            self.assertEqual(digest_only.scheduler_view, base_desc.scheduler_view)
            self.assertTrue(assert_replacement_compatible(base_desc, digest_only))
            backend_only = dataclasses.replace(base_desc, backend="another-backend")
            self.assertEqual(backend_only.scheduler_view, base_desc.scheduler_view)
            self.assertTrue(assert_replacement_compatible(base_desc, backend_only))
            incompatible = (
                dataclasses.replace(base_desc, harness_id="aihub.leaf.other.v1"),
                dataclasses.replace(base_desc, task_kinds=("different_kind",)),
                dataclasses.replace(base_desc, input_schema=INPUT_SCHEMA + "-v2"),
                dataclasses.replace(base_desc, output_schema=OUTPUT_SCHEMA + "-v2"),
                dataclasses.replace(base_desc, capability_tags=CAPABILITY_TAGS[:-1]),
            )
            for replacement in incompatible:
                with self.assertRaises(ContractViolation):
                    assert_replacement_compatible(base_desc, replacement)

    def test_contract_layer_has_no_provider_sdk_imports(self):
        local_contract_modules = {path.stem for path in CONTRACT_ROOT.glob("*.py")}
        allowed_imports = set(sys.stdlib_module_names) | local_contract_modules | {"__future__"}
        imported_roots = set()
        for path in sorted(CONTRACT_ROOT.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                module_names = []
                if isinstance(node, ast.Import):
                    module_names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    self.assertEqual(node.level, 0, f"{path} uses a relative import")
                    if node.module:
                        module_names = [node.module]
                for name in module_names:
                    root = name.split(".")[0]
                    imported_roots.add(root)
                    self.assertNotIn(
                        root,
                        PROVIDER_MODULE_ROOTS,
                        f"{path} imports provider SDK module {name!r}",
                    )
                    self.assertNotIn(
                        root,
                        {"aihub_adapters"},
                        f"{path} imports concrete adapters via {name!r}",
                    )
                    self.assertIn(
                        root,
                        allowed_imports,
                        f"{path} imports non-stdlib module {name!r}",
                    )
                if isinstance(node, ast.Call):
                    func = node.func
                    dynamic = (
                        isinstance(func, ast.Name) and func.id == "__import__"
                    ) or (
                        isinstance(func, ast.Attribute) and func.attr == "import_module"
                    )
                    if (
                        dynamic
                        and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str)
                    ):
                        root = node.args[0].value.split(".")[0]
                        self.assertNotIn(
                            root,
                            PROVIDER_MODULE_ROOTS,
                            f"{path} dynamically imports {node.args[0].value!r}",
                        )
        self.assertNotIn("openhands", imported_roots)
        self.assertIn("harness_contract", imported_roots)
        isolation_script = "\n".join(
            [
                "import sys",
                f"sys.path.insert(0, {str(CONTRACT_ROOT)!r})",
                "import harness_contract",
                f"provider_roots = {sorted(PROVIDER_MODULE_ROOTS)!r}",
                "leaked = sorted({name.split('.')[0] for name in sys.modules} & set(provider_roots))",
                "assert not leaked, leaked",
                "assert 'aihub_adapters' not in sys.modules",
                "print('CONTRACT_ISOLATION_OK')",
            ]
        )
        proc = subprocess.run(
            [sys.executable, "-B", "-S", "-c", isolation_script],
            cwd=str(CONTRACT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("CONTRACT_ISOLATION_OK", proc.stdout)

    def test_openhands_sdk_is_imported_lazily(self):
        source_path = ROOT / "aihub_adapters" / "openhands.py"
        tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
        top_level_imports = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level_imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level_imports.append(node.module)
        for name in top_level_imports:
            self.assertNotIn(
                name.split(".")[0],
                PROVIDER_MODULE_ROOTS,
                f"openhands.py imports provider module at module scope: {name!r}",
            )
        sdk_imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if (
                    isinstance(func, ast.Attribute)
                    and func.attr == "import_module"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    sdk_imports.add(node.args[0].value)
        self.assertIn("openhands.sdk", sdk_imports)
        self.assertTrue(any(name.startswith("openhands.tools") for name in sdk_imports))

        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            sentinel_dir = base / "sentinel"
            sentinel_pkg = sentinel_dir / "openhands"
            sentinel_pkg.mkdir(parents=True)
            marker = base / "openhands-imported.txt"
            (sentinel_pkg / "__init__.py").write_text(
                "\n".join(
                    [
                        "import pathlib",
                        f"pathlib.Path({str(marker)!r}).write_text('imported', encoding='utf-8')",
                        "raise RuntimeError('sentinel openhands SDK import')",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            script = "\n".join(
                [
                    "import pathlib",
                    "import sys",
                    f"sys.path.insert(0, {str(CONTRACT_ROOT)!r})",
                    f"sys.path.insert(0, {str(ROOT)!r})",
                    f"sys.path.insert(0, {str(sentinel_dir)!r})",
                    "from aihub_adapters import OpenHandsHarnessAdapter",
                    "from harness_contract import HARNESS_CONTRACT_VERSION, TaskEnvelope",
                    f"workspace = pathlib.Path({str(workspace)!r})",
                    "adapter = OpenHandsHarnessAdapter("
                    "workspace, implementation_digest='sha256:lazy-test', result_timeout_s=10.0)",
                    "assert adapter.describe().backend == 'openhands'",
                    "assert 'openhands' not in sys.modules, sorted("
                    "name for name in sys.modules if name.startswith('openhands'))",
                    f"assert not pathlib.Path({str(marker)!r}).exists(), 'SDK imported before execution'",
                    "task = TaskEnvelope(task_id='lazy-1', task_kind='leaf_coding_task', "
                    "contract_version=HARNESS_CONTRACT_VERSION, input={'prompt': 'ping'}, "
                    "idempotency_key='lazy-idem')",
                    "run_id = adapter.start(task)",
                    "result = adapter.result(run_id)",
                    "assert result.status == 'failed', result.status",
                    "assert 'OpenHands SDK unavailable' in (result.error or ''), result.error",
                    f"assert pathlib.Path({str(marker)!r}).exists(), "
                    "'execution path did not import the SDK'",
                    "print('OPENHANDS_LAZY_IMPORT_OK')",
                ]
            )
            proc = subprocess.run(
                [sys.executable, "-B", "-S", "-c", script],
                cwd=str(base),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("OPENHANDS_LAZY_IMPORT_OK", proc.stdout)

    def test_input_validation_and_unknown_run_behavior_for_both_adapters(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            adapters = (
                (
                    "dsh",
                    DshHarnessAdapter(
                        workspace,
                        dsh_bin=str(fake),
                        env=support.fake_dsh_env({"FAKE_DSH_SCENARIO": "success"}),
                        inherit_env=False,
                        implementation_digest="sha256:fake-dsh",
                        result_timeout_s=10.0,
                    ),
                ),
                (
                    "openhands",
                    OpenHandsHarnessAdapter(
                        workspace,
                        implementation_digest="sha256:fake-openhands",
                        result_timeout_s=10.0,
                    ),
                ),
            )
            for label, adapter in adapters:
                with self.subTest(adapter=label):
                    for bad_task in ("not-a-task", {"task_id": "task-1"}):
                        with self.assertRaises(ContractViolation):
                            adapter.start(bad_task)
                    with self.assertRaises(ContractViolation):
                        adapter.start(make_task(task_kind="unknown_task_kind"))
                    for bad_input in (
                        {},
                        {"prompt": ""},
                        {"prompt": "   "},
                        {"prompt": 123},
                        {"prompt": ["not", "text"]},
                        {"prompt": "valid", "unsupported": object()},
                    ):
                        with self.assertRaises(ContractViolation):
                            adapter.start(make_task(input=bad_input))
                    for method in (adapter.events, adapter.result, adapter.cancel):
                        with self.assertRaises(KeyError):
                            method("missing-run")
            for bad_task_kwargs in (
                {"contract_version": "aihub.harness.v0"},
                {"input": ["not", "a", "mapping"]},
                {"task_id": ""},
                {"idempotency_key": "  "},
            ):
                with self.subTest(task_kwargs=bad_task_kwargs):
                    with self.assertRaises(ContractViolation):
                        make_task(**bad_task_kwargs)

    def test_idempotency_conflicts_and_repeated_start_semantics(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env({"FAKE_DSH_SCENARIO": "success"}),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
            )
            task = make_task()
            first = adapter.start(task)
            self.assertIsInstance(first, str)
            self.assertEqual(adapter.start(task), first)
            self.assertEqual(adapter.start(make_task()), first)
            with self.assertRaises(HarnessConflictError):
                adapter.start(make_task(input={"prompt": "different"}))
            with self.assertRaises(HarnessConflictError):
                adapter.start(make_task(task_id="task-2"))
            with self.assertRaises(HarnessConflictError):
                adapter.start(
                    make_task(
                        task_id="task-1",
                        idempotency_key="idem-9",
                        input={"prompt": "different"},
                    )
                )
            other = make_task(task_id="task-3", idempotency_key="idem-3")
            second = adapter.start(other)
            self.assertIsInstance(second, str)
            self.assertNotEqual(second, first)
            self.assertEqual(adapter.start(other), second)
            with self.assertRaises(HarnessConflictError):
                adapter.start(
                    make_task(task_id="task-3", idempotency_key="idem-3", input={"prompt": "changed"})
                )
            with self.assertRaises(HarnessConflictError):
                adapter.start(make_task(task_id="task-4", idempotency_key="idem-3"))
            first_result = adapter.result(first)
            second_result = adapter.result(second)
            self.assertEqual(first_result.task_id, "task-1")
            self.assertEqual(first_result.run_id, first)
            self.assertEqual(first_result.status, "succeeded")
            self.assertEqual(second_result.task_id, "task-3")
            self.assertEqual(second_result.status, "succeeded")

    def test_event_and_result_payloads_are_json_primitives(self):
        with support.temp_workspace() as tmp:
            base = pathlib.Path(tmp)
            fake = support.make_fake_dsh(base)
            workspace = base / "work"
            workspace.mkdir()
            for scenario, expected_status, terminal_kind in (
                ("success", "succeeded", "completed"),
                ("fail", "failed", "failed"),
            ):
                text = "PAYLOAD_OK" if scenario == "success" else "FAIL_IGNORED"
                adapter = DshHarnessAdapter(
                    workspace,
                    dsh_bin=str(fake),
                    env=support.fake_dsh_env(
                        {"FAKE_DSH_SCENARIO": scenario, "FAKE_DSH_TEXT": text}
                    ),
                    inherit_env=False,
                    implementation_digest="sha256:fake-dsh",
                    result_timeout_s=10.0,
                    cancel_grace_s=0.5,
                )
                task_id = f"task-{scenario}"
                run_id = adapter.start(
                    make_task(task_id=task_id, idempotency_key=f"idem-{scenario}")
                )
                result = adapter.result(run_id)
                self.assertEqual(result.status, expected_status, result.error)
                self.assertEqual(result.task_id, task_id)
                self.assertEqual(result.run_id, run_id)
                self.assertIsInstance(result.artifacts, tuple)
                self.assertTrue(all(isinstance(item, str) for item in result.artifacts))
                assert_json_payload(self, dict(result.output), f"{scenario}.result.output")
                if scenario == "success":
                    self.assertEqual(result.output["text"], text)
                    self.assertEqual(result.output["backend"], "dsh")
                    self.assertIsNone(result.error)
                else:
                    self.assertIsInstance(result.error, str)
                    self.assertIn("fake failure", result.error)
                events = adapter.events(run_id)
                self.assertEqual(
                    [event.seq for event in events], list(range(len(events)))
                )
                self.assertEqual(events[0].kind, "started")
                self.assertEqual(events[-1].kind, terminal_kind)
                self.assertEqual(adapter.events(run_id), tuple(events))
                self.assertEqual(adapter.result(run_id), result)
                for event in events:
                    assert_json_payload(
                        self,
                        dict(event.payload),
                        f"{scenario}.event[{event.seq}].payload",
                    )

            # Cancellation path also emits JSON-only payloads.
            pidfile = base / "cancel-pid.txt"
            cancel_adapter = DshHarnessAdapter(
                workspace,
                dsh_bin=str(fake),
                env=support.fake_dsh_env(
                    {
                        "FAKE_DSH_SCENARIO": "hang",
                        "FAKE_DSH_PIDFILE": str(pidfile),
                    }
                ),
                inherit_env=False,
                implementation_digest="sha256:fake-dsh",
                result_timeout_s=10.0,
                cancel_grace_s=0.5,
            )
            cancel_run = cancel_adapter.start(
                make_task(task_id="task-cancel", idempotency_key="idem-cancel")
            )
            self.assertTrue(
                support.wait_until(
                    lambda: any(
                        event.kind == "progress"
                        and event.payload.get("phase") == "session"
                        for event in cancel_adapter.events(cancel_run)
                    ),
                    timeout=10.0,
                ),
                "fake DSH never emitted its session event",
            )
            cancel_adapter.cancel(cancel_run)
            cancelled = cancel_adapter.result(cancel_run)
            self.assertEqual(cancelled.status, "cancelled", cancelled.error)
            self.assertIsNone(cancelled.error)
            assert_json_payload(self, dict(cancelled.output), "cancelled.result.output")
            cancel_events = cancel_adapter.events(cancel_run)
            self.assertEqual(
                [event.seq for event in cancel_events],
                list(range(len(cancel_events))),
            )
            self.assertEqual(cancel_events[-1].kind, "cancelled")
            for event in cancel_events:
                assert_json_payload(
                    self,
                    dict(event.payload),
                    f"cancelled.event[{event.seq}].payload",
                )


if __name__ == "__main__":
    unittest.main()
