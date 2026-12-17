import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT.parent / "aihub-harness-contract"
TESTS = pathlib.Path(__file__).resolve().parent
for entry in (str(ROOT), str(CONTRACT_ROOT), str(TESTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from harness_contract import HARNESS_CONTRACT_VERSION, TaskEnvelope  # noqa: E402
from aihub_adapters import DshHarnessAdapter  # noqa: E402
import support  # noqa: E402

DSH_BIN = support.find_dsh_bin()


def make_task(marker):
    return TaskEnvelope(
        task_id="task-dsh-real",
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": f"Reply with {marker} and finish."},
        idempotency_key="idem-dsh-real",
    )


@unittest.skipUnless(DSH_BIN, "DSH binary not available on this host")
class DshRealAdapterTests(unittest.TestCase):
    def _adapter(self, home, workspace, port, *, result_timeout_s=60.0):
        env = support.clean_dsh_env(home, {})
        return DshHarnessAdapter(
            workspace,
            dsh_bin=DSH_BIN,
            dsh_home=home,
            env=env,
            inherit_env=False,
            approval_policy="never",
            result_timeout_s=result_timeout_s,
        )

    def test_real_dsh_headless_local_stub_success_and_idempotency(self):
        marker = "DSH_REAL_ADAPTER_OK_6c1e"
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-real-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            with support.StubModelServer(marker) as server:
                home = support.make_dsh_home(base / "home", server.port)
                adapter = self._adapter(home, workspace, server.port)
                descriptor = adapter.describe()
                self.assertEqual(descriptor.backend, "dsh")
                self.assertTrue(descriptor.implementation_digest.startswith("sha256:"))
                self.assertIn("dsh_version=", descriptor.notes)
                task = make_task(marker)
                first = adapter.start(task)
                second = adapter.start(task)
                self.assertEqual(first, second)
                result = adapter.result(first)
                self.assertEqual(result.status, "succeeded", result.error)
                self.assertEqual(result.output["text"], marker)
                self.assertEqual(result.output["backend"], "dsh")
                self.assertTrue(result.output.get("backend_run_id"))
                events = adapter.events(first)
                self.assertEqual(events[0].kind, "started")
                self.assertEqual(events[-1].kind, "completed")
                self.assertEqual([event.seq for event in events], list(range(len(events))))
                self.assertGreaterEqual(len(server.post_requests), 1)
                request_count = len(server.post_requests)
                self.assertEqual(adapter.start(task), first)
                self.assertEqual(len(server.post_requests), request_count)
                for event in events:
                    json.dumps(dict(event.payload))
                json.dumps(dict(result.output))

    def test_real_dsh_headless_cancel(self):
        with tempfile.TemporaryDirectory(prefix="aihub-dsh-cancel-") as tmp:
            base = pathlib.Path(tmp)
            workspace = base / "work"
            workspace.mkdir()
            server = support.StubModelServer("LATE", block=True)
            try:
                home = support.make_dsh_home(base / "home", server.port)
                adapter = self._adapter(home, workspace, server.port, result_timeout_s=30.0)
                run_id = adapter.start(make_task("cancel"))
                self.assertTrue(server.wait_for_request(timeout=30), "DSH never reached the local model stub")
                adapter.cancel(run_id)
                result = adapter.result(run_id)
                self.assertEqual(result.status, "cancelled", result.error)
                events = adapter.events(run_id)
                self.assertEqual(events[-1].kind, "cancelled")
                self.assertEqual([event.seq for event in events], list(range(len(events))))
            finally:
                server.stop()


if __name__ == "__main__":
    unittest.main()
