import dataclasses
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness_contract import (  # noqa: E402
    ContractViolation,
    HARNESS_CONTRACT_VERSION,
    Harness,
    HarnessDescriptor,
    HarnessResult,
    RunEvent,
    TaskEnvelope,
    assert_replacement_compatible,
    compatible_harnesses,
)


def make_descriptor(**overrides):
    values = dict(
        harness_id="demo-harness",
        backend="demo-backend",
        contract_version=HARNESS_CONTRACT_VERSION,
        task_kinds=("summarize", "classify"),
        input_schema="aihub://schemas/task-input/v1",
        output_schema="aihub://schemas/task-output/v1",
        capability_tags=("json", "artifacts"),
        implementation_digest="sha256:old",
    )
    values.update(overrides)
    return HarnessDescriptor(**values)


def make_task(**overrides):
    values = dict(
        task_id="task-1",
        task_kind="summarize",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"text": "small task"},
        idempotency_key="idem-1",
    )
    values.update(overrides)
    return TaskEnvelope(**values)


class FakeHarness:
    """In-memory harness used to prove the adapter boundary can be swapped."""

    def __init__(self, descriptor, label="impl-a"):
        self._descriptor = descriptor
        self._label = label
        self._runs = {}
        self._next = 0

    def describe(self):
        return self._descriptor

    def start(self, task):
        if task.task_id in self._runs:
            return self._runs[task.task_id]["run_id"]
        self._next += 1
        run_id = f"run-{self._next}"
        self._runs[task.task_id] = {
            "run_id": run_id,
            "events": [
                RunEvent(run_id=run_id, seq=0, kind="started", payload={"task_id": task.task_id}),
                RunEvent(run_id=run_id, seq=1, kind="completed", payload={"label": self._label}),
            ],
            "result": HarnessResult(
                task_id=task.task_id,
                run_id=run_id,
                status="succeeded",
                output={"label": self._label, "task_kind": task.task_kind},
                artifacts=("artifact://demo/result.json",),
            ),
        }
        return run_id

    def events(self, run_id):
        for entry in self._runs.values():
            if entry["run_id"] == run_id:
                return tuple(entry["events"])
        raise KeyError(run_id)

    def result(self, run_id):
        for entry in self._runs.values():
            if entry["run_id"] == run_id:
                return entry["result"]
        raise KeyError(run_id)

    def cancel(self, run_id):
        for entry in self._runs.values():
            if entry["run_id"] == run_id:
                return None
        raise KeyError(run_id)


class HarnessContractTests(unittest.TestCase):
    def test_descriptor_is_scheduler_view_without_implementation_digest(self):
        old = make_descriptor(implementation_digest="sha256:old")
        new = make_descriptor(implementation_digest="sha256:new", backend="another-backend")
        self.assertEqual(old.scheduler_view, new.scheduler_view)
        self.assertNotIn("sha256:old", str(old.scheduler_view))

    def test_descriptor_rejects_unsupported_contract_version(self):
        with self.assertRaises(ContractViolation):
            make_descriptor(contract_version="aihub.harness.v0")

    def test_replacement_allows_new_implementation_digest_and_backend(self):
        old = make_descriptor(implementation_digest="sha256:old", backend="dsh-old")
        new = make_descriptor(implementation_digest="sha256:new", backend="openhands-new")
        self.assertTrue(assert_replacement_compatible(old, new))
        self.assertEqual(compatible_harnesses([old], "summarize"), ("demo-harness",))
        self.assertEqual(compatible_harnesses([new], "summarize"), ("demo-harness",))

    def test_replacement_rejects_dropped_task_kind(self):
        old = make_descriptor()
        new = make_descriptor(task_kinds=("summarize",))
        with self.assertRaises(ContractViolation):
            assert_replacement_compatible(old, new)

    def test_replacement_rejects_changed_schema(self):
        old = make_descriptor()
        new = make_descriptor(output_schema="aihub://schemas/task-output/v2")
        with self.assertRaises(ContractViolation):
            assert_replacement_compatible(old, new)

    def test_replacement_rejects_dropped_capability_tag(self):
        old = make_descriptor()
        new = make_descriptor(capability_tags=("json",))
        with self.assertRaises(ContractViolation):
            assert_replacement_compatible(old, new)

    def test_harness_protocol_and_idempotent_start(self):
        harness = FakeHarness(make_descriptor(), label="impl-alpha")
        self.assertIsInstance(harness, Harness)
        task = make_task()
        first = harness.start(task)
        second = harness.start(task)
        self.assertEqual(first, second)
        events = harness.events(first)
        self.assertEqual([e.kind for e in events], ["started", "completed"])
        self.assertEqual([e.seq for e in events], [0, 1])
        result = harness.result(first)
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.output["label"], "impl-alpha")
        self.assertEqual(result.artifacts, ("artifact://demo/result.json",))

    def test_swapping_implementation_does_not_change_scheduler_selection(self):
        old_descriptor = make_descriptor(implementation_digest="sha256:old")
        new_descriptor = make_descriptor(implementation_digest="sha256:new")
        old_harness = FakeHarness(old_descriptor, label="impl-old")
        new_harness = FakeHarness(new_descriptor, label="impl-new")
        task = make_task()
        self.assertEqual(compatible_harnesses([old_descriptor], task.task_kind),
                         compatible_harnesses([new_descriptor], task.task_kind))
        self.assertTrue(assert_replacement_compatible(old_descriptor, new_descriptor))
        self.assertEqual(old_harness.describe().harness_id, new_harness.describe().harness_id)
        old_result = old_harness.result(old_harness.start(task))
        new_result = new_harness.result(new_harness.start(task))
        self.assertEqual(old_result.status, "succeeded")
        self.assertEqual(new_result.status, "succeeded")
        self.assertEqual(old_result.output["task_kind"], "summarize")
        self.assertEqual(new_result.output["task_kind"], "summarize")

    def test_contract_dataclasses_are_frozen(self):
        descriptor = make_descriptor()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            descriptor.harness_id = "mutated"


if __name__ == "__main__":
    unittest.main()
