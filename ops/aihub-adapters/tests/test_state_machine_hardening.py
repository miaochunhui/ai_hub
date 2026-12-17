"""State-machine hardening tests for the shared AIHub adapter base."""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import threading
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT.parent / "aihub-harness-contract"
for entry in (str(ROOT), str(CONTRACT_ROOT)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from harness_contract import HARNESS_CONTRACT_VERSION, TaskEnvelope  # noqa: E402
from aihub_adapters.common import (  # noqa: E402
    BaseHarnessAdapter,
    HarnessConflictError,
    leaf_descriptor,
)

TERMINAL_STATUS_BY_KIND = {
    "completed": "succeeded",
    "failed": "failed",
    "cancelled": "cancelled",
}


def make_task(task_id="task-1", idempotency_key="idem-1", input=None, task_kind="leaf_coding_task"):
    if input is None:
        input = {"prompt": "do the work"}
    return TaskEnvelope(
        task_id=task_id,
        task_kind=task_kind,
        contract_version=HARNESS_CONTRACT_VERSION,
        input=input,
        idempotency_key=idempotency_key,
    )


class StubAdapter(BaseHarnessAdapter):
    backend_name = "stub"

    def __init__(self, *, result_timeout_s=5.0):
        self.launch_tasks = []
        self.cancel_calls = 0
        self._record_lock = threading.Lock()
        super().__init__(
            leaf_descriptor(
                backend=self.backend_name,
                implementation_digest="sha256:stub-state-machine",
            ),
            result_timeout_s=result_timeout_s,
        )

    def _launch(self, run):
        with self._record_lock:
            self.launch_tasks.append(run.task)

    def _request_cancel(self, run):
        with self._record_lock:
            self.cancel_calls += 1

    def run_state(self, run_id):
        with self._lock:
            return self._lookup_locked(run_id)

    def finish(self, run_id, status="succeeded", *, output=None, error=None, artifacts=()):
        with self._lock:
            run = self._lookup_locked(run_id)
        return self._finish(run, status, output=output, artifacts=artifacts, error=error)

    def append(self, run_id, kind, payload):
        with self._lock:
            run = self._lookup_locked(run_id)
        return self._append_event(run, kind, payload)


class StateMachineHardeningTests(unittest.TestCase):
    def assert_json_primitives(self, value, path="value"):
        if value is None or isinstance(value, (str, bool, int, float)):
            return
        if isinstance(value, list):
            for index, item in enumerate(value):
                self.assert_json_primitives(item, f"{path}[{index}]")
            return
        if isinstance(value, dict):
            for key, item in value.items():
                self.assertIsInstance(key, str, f"{path} key must be a string")
                self.assert_json_primitives(item, f"{path}[{key!r}]")
            return
        self.fail(f"{path} is not a JSON primitive: {type(value).__name__}")

    def test_idempotency_identity_requires_key_and_content(self):
        adapter = StubAdapter()
        first = adapter.start(
            make_task(task_id="task-a", idempotency_key="idem-a", input={"prompt": "same"})
        )
        self.assertEqual(len(adapter.launch_tasks), 1)

        same = adapter.start(
            make_task(task_id="task-a", idempotency_key="idem-a", input={"prompt": "same"})
        )
        self.assertEqual(same, first)
        self.assertEqual(len(adapter.launch_tasks), 1)

        # Regression for the idempotency-key hole: a new key for an existing
        # task_id must conflict instead of silently returning the old run_id.
        with self.assertRaises(HarnessConflictError):
            adapter.start(
                make_task(task_id="task-a", idempotency_key="idem-new", input={"prompt": "same"})
            )
        # Same task_id/key with different content still conflicts.
        with self.assertRaises(HarnessConflictError):
            adapter.start(
                make_task(task_id="task-a", idempotency_key="idem-a", input={"prompt": "different"})
            )
        # A key owned by another task_id conflicts.
        with self.assertRaises(HarnessConflictError):
            adapter.start(
                make_task(task_id="task-b", idempotency_key="idem-a", input={"prompt": "same"})
            )
        self.assertEqual(len(adapter.launch_tasks), 1)

        # Rejected starts must not bind the proposed key to the existing task.
        second = adapter.start(
            make_task(task_id="task-c", idempotency_key="idem-new", input={"prompt": "other"})
        )
        self.assertNotEqual(second, first)
        self.assertEqual(len(adapter.launch_tasks), 2)

        # Terminal runs keep the same identity rules.
        self.assertTrue(adapter.finish(first, "succeeded", output={"ok": True}))
        with self.assertRaises(HarnessConflictError):
            adapter.start(
                make_task(task_id="task-a", idempotency_key="idem-other", input={"prompt": "same"})
            )
        self.assertEqual(
            adapter.start(
                make_task(task_id="task-a", idempotency_key="idem-a", input={"prompt": "same"})
            ),
            first,
        )
        self.assertEqual(len(adapter.launch_tasks), 2)

    def test_start_snapshots_input_against_caller_mutation(self):
        adapter = StubAdapter()
        caller_input = {
            "prompt": "original",
            "nested": {"items": [1, 2]},
            "meta": {"flag": True},
        }
        task = make_task(
            task_id="task-snapshot",
            idempotency_key="idem-snapshot",
            input=caller_input,
        )
        run_id = adapter.start(task)

        caller_input["prompt"] = "mutated"
        caller_input["nested"]["items"].append(3)
        caller_input["meta"]["flag"] = False
        caller_input["added"] = "later"

        expected = {
            "prompt": "original",
            "nested": {"items": [1, 2]},
            "meta": {"flag": True},
        }
        run = adapter.run_state(run_id)
        self.assertEqual(dict(run.task.input), expected)
        self.assertEqual(dict(adapter.launch_tasks[0].input), expected)
        self.assertIsNot(run.task.input, caller_input)
        self.assertIsNot(run.task.input["nested"], caller_input["nested"])
        self.assertIsNot(run.task.input["nested"]["items"], caller_input["nested"]["items"])

        # Canonical content is pinned to the snapshot, so the original content
        # stays idempotent while the mutated caller mapping conflicts.
        self.assertEqual(
            adapter.start(
                make_task(
                    task_id="task-snapshot",
                    idempotency_key="idem-snapshot",
                    input=expected,
                )
            ),
            run_id,
        )
        with self.assertRaises(HarnessConflictError):
            adapter.start(
                make_task(
                    task_id="task-snapshot",
                    idempotency_key="idem-snapshot",
                    input=dict(caller_input),
                )
            )

    def test_events_and_result_are_detached_json_copies(self):
        adapter = StubAdapter()
        run_id = adapter.start(
            make_task(task_id="task-copy", idempotency_key="idem-copy")
        )
        caller_payload = {"nested": {"items": [1, 2]}, "tags": ["a"], "count": 2}
        self.assertTrue(adapter.append(run_id, "progress", caller_payload))
        self.assertTrue(
            adapter.finish(
                run_id,
                "succeeded",
                output={"nested": {"items": [1, 2]}, "text": "done"},
                artifacts=["artifact.txt"],
            )
        )
        # Mutating the mapping passed into the state machine after recording
        # must not alter stored events/results.
        caller_payload["nested"]["items"].append(99)
        caller_payload["injected"] = "caller"

        baseline_events = copy.deepcopy(adapter.events(run_id))
        baseline_result = copy.deepcopy(adapter.result(run_id))
        self.assertEqual(len(baseline_events), 3)
        self.assertEqual(baseline_events[1].kind, "progress")
        self.assertEqual(baseline_events[1].payload["nested"]["items"], [1, 2])

        events = adapter.events(run_id)
        self.assertEqual(events, baseline_events)
        progress = [event for event in events if event.kind == "progress"][0]
        self.assertIsNot(adapter.events(run_id)[1], progress)
        payload = progress.payload
        payload["nested"]["items"].append(100)
        payload["tags"].append("mutated")
        payload["injected"] = "caller"
        payload.clear()
        self.assertEqual(adapter.events(run_id), baseline_events)

        result = adapter.result(run_id)
        self.assertEqual(result, baseline_result)
        self.assertIsNot(adapter.result(run_id), result)
        result.output["nested"]["items"].append(100)
        result.output["text"] = "mutated"
        result.output["injected"] = True
        fresh_result = adapter.result(run_id)
        self.assertEqual(fresh_result, baseline_result)
        self.assertEqual(
            dict(fresh_result.output),
            {"nested": {"items": [1, 2]}, "text": "done"},
        )
        self.assertEqual(fresh_result.artifacts, ("artifact.txt",))
        self.assertIsNone(fresh_result.error)
        self.assertIsNot(fresh_result.output, result.output)

        # Stored data and every returned copy are JSON-primitive only.
        stored = adapter.run_state(run_id)
        for event in stored.events:
            self.assert_json_primitives(dict(event.payload), f"stored.event[{event.seq}]")
            json.dumps(dict(event.payload))
        self.assert_json_primitives(dict(stored.result.output), "stored.result.output")
        for event in adapter.events(run_id):
            self.assert_json_primitives(dict(event.payload), f"event[{event.seq}]")
        self.assert_json_primitives(dict(fresh_result.output), "result.output")

        # Failed results also detach output and preserve the error text.
        failed_id = adapter.start(
            make_task(task_id="task-copy-fail", idempotency_key="idem-copy-fail")
        )
        self.assertTrue(
            adapter.finish(
                failed_id,
                "failed",
                output={"nested": {"items": [7]}},
                error="boom",
            )
        )
        failed_result = adapter.result(failed_id)
        self.assertEqual(failed_result.error, "boom")
        failed_result.output["nested"]["items"].append(8)
        failed_again = adapter.result(failed_id)
        self.assertEqual(failed_again.error, "boom")
        self.assertEqual(dict(failed_again.output), {"nested": {"items": [7]}})
        self.assert_json_primitives(dict(failed_again.output), "failed.result.output")

    def test_finish_uses_explicit_status_even_when_cancel_requested(self):
        adapter = StubAdapter()
        run_id = adapter.start(
            make_task(task_id="task-explicit-ok", idempotency_key="idem-explicit-ok")
        )
        adapter.cancel(run_id)
        self.assertEqual(adapter.cancel_calls, 1)
        self.assertTrue(adapter.run_state(run_id).cancel_requested)
        self.assertTrue(adapter.finish(run_id, "succeeded", output={"value": 7}))
        result = adapter.result(run_id)
        self.assertEqual(result.status, "succeeded")
        self.assertIsNone(result.error)
        events = adapter.events(run_id)
        self.assertEqual([event.kind for event in events], ["started", "completed"])
        self.assertEqual(events[-1].payload["status"], "succeeded")
        self.assertNotIn("error", events[-1].payload)

        # Write-once: later explicit terminal writes are no-ops.
        self.assertFalse(adapter.finish(run_id, "cancelled"))
        self.assertFalse(adapter.finish(run_id, "failed", error="late failure"))
        self.assertEqual(adapter.result(run_id), result)
        self.assertEqual(adapter.events(run_id), events)

        failed_id = adapter.start(
            make_task(task_id="task-explicit-fail", idempotency_key="idem-explicit-fail")
        )
        adapter.cancel(failed_id)
        self.assertTrue(
            adapter.finish(
                failed_id,
                "failed",
                output={"backend": "stub"},
                error="explicit failure",
            )
        )
        failed_result = adapter.result(failed_id)
        self.assertEqual(failed_result.status, "failed")
        self.assertEqual(failed_result.error, "explicit failure")
        failed_events = adapter.events(failed_id)
        self.assertEqual(failed_events[-1].kind, "failed")
        self.assertEqual(failed_events[-1].payload["status"], "failed")
        self.assertEqual(failed_events[-1].payload["error"], "explicit failure")

        cancelled_id = adapter.start(
            make_task(task_id="task-explicit-cancel", idempotency_key="idem-explicit-cancel")
        )
        adapter.cancel(cancelled_id)
        self.assertTrue(adapter.finish(cancelled_id, "cancelled"))
        self.assertEqual(adapter.result(cancelled_id).status, "cancelled")
        self.assertEqual(adapter.events(cancelled_id)[-1].kind, "cancelled")

    def test_invalid_or_non_json_finish_does_not_corrupt_state(self):
        adapter = StubAdapter()
        run_id = adapter.start(
            make_task(task_id="task-atomic", idempotency_key="idem-atomic")
        )
        with self.assertRaises(TypeError):
            adapter.append(run_id, "progress", {"bad": object()})
        self.assertEqual([event.kind for event in adapter.events(run_id)], ["started"])

        with self.assertRaises(ValueError):
            adapter.finish(run_id, "not-a-status")
        self.assertEqual([event.kind for event in adapter.events(run_id)], ["started"])

        with self.assertRaises(TypeError):
            adapter.finish(run_id, "succeeded", output={"bad": object()})
        events = adapter.events(run_id)
        self.assertEqual([event.kind for event in events], ["started"])
        self.assertEqual([event.seq for event in events], [0])
        self.assertFalse(adapter.run_state(run_id).terminal)
        self.assertIsNone(adapter.run_state(run_id).result)

        self.assertTrue(adapter.finish(run_id, "succeeded", output={"ok": True}))
        events = adapter.events(run_id)
        self.assertEqual([event.kind for event in events], ["started", "completed"])
        self.assertEqual([event.seq for event in events], [0, 1])
        self.assertEqual(adapter.result(run_id).status, "succeeded")
        self.assertFalse(adapter.finish(run_id, "failed", error="late"))
        self.assertEqual(adapter.events(run_id), events)

    def test_concurrent_appends_keep_contiguous_unique_seq(self):
        adapter = StubAdapter()
        run_id = adapter.start(
            make_task(task_id="task-seq", idempotency_key="idem-seq")
        )
        run = adapter.run_state(run_id)
        worker_count = 32
        barrier = threading.Barrier(worker_count)

        def worker(index):
            barrier.wait()
            adapter._append_event(run, "progress", {"worker": index, "nested": {"i": index}})

        threads = [
            threading.Thread(target=worker, args=(index,)) for index in range(worker_count)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))

        events = adapter.events(run_id)
        self.assertEqual([event.seq for event in events], list(range(worker_count + 1)))
        self.assertEqual(len({event.seq for event in events}), worker_count + 1)
        workers = sorted(
            event.payload["worker"] for event in events if event.kind == "progress"
        )
        self.assertEqual(workers, list(range(worker_count)))
        for event in events:
            self.assert_json_primitives(dict(event.payload), f"event[{event.seq}]")

    def test_concurrent_finish_writes_single_terminal_result(self):
        adapter = StubAdapter()
        run_id = adapter.start(
            make_task(task_id="task-race", idempotency_key="idem-race")
        )
        worker_count = 12
        barrier = threading.Barrier(worker_count)
        outcomes = []
        outcomes_lock = threading.Lock()

        def worker(index):
            barrier.wait()
            if index % 4 == 0:
                adapter.append(run_id, "progress", {"worker": index})
                return
            status = ("succeeded", "failed", "cancelled")[(index % 4) - 1]
            ok = adapter.finish(
                run_id,
                status,
                output={"worker": index},
                error="worker failure" if status == "failed" else None,
            )
            with outcomes_lock:
                outcomes.append(ok)

        threads = [
            threading.Thread(target=worker, args=(index,)) for index in range(worker_count)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))

        winners = [ok for ok in outcomes if ok]
        self.assertEqual(len(winners), 1)
        self.assertEqual(outcomes.count(False), len(outcomes) - 1)

        events = adapter.events(run_id)
        self.assertEqual([event.seq for event in events], list(range(len(events))))
        terminal_events = [
            event for event in events if event.kind in TERMINAL_STATUS_BY_KIND
        ]
        self.assertEqual(len(terminal_events), 1)
        self.assertEqual(events[-1].kind, terminal_events[0].kind)
        result = adapter.result(run_id)
        self.assertEqual(
            result.status, TERMINAL_STATUS_BY_KIND[terminal_events[0].kind]
        )
        self.assertEqual(terminal_events[0].payload["status"], result.status)
        self.assertEqual(adapter.result(run_id), result)
        self.assertEqual(adapter.events(run_id), events)
        self.assertFalse(adapter.finish(run_id, "succeeded"))

    def test_concurrent_identical_starts_share_single_run(self):
        adapter = StubAdapter()
        worker_count = 16
        barrier = threading.Barrier(worker_count)
        run_ids = []
        run_ids_lock = threading.Lock()

        def worker():
            barrier.wait()
            run_id = adapter.start(
                make_task(task_id="task-start-race", idempotency_key="idem-start-race")
            )
            with run_ids_lock:
                run_ids.append(run_id)

        threads = [threading.Thread(target=worker) for _ in range(worker_count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(run_ids), worker_count)
        self.assertEqual(len(set(run_ids)), 1)
        self.assertEqual(len(adapter.launch_tasks), 1)


if __name__ == "__main__":
    unittest.main()
