import importlib.util
import json
import os
import pathlib
import sys
import unittest
from unittest import mock

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT.parent / "aihub-harness-contract"
TESTS = pathlib.Path(__file__).resolve().parent
for entry in (str(ROOT), str(CONTRACT_ROOT), str(TESTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from harness_contract import HARNESS_CONTRACT_VERSION, TaskEnvelope  # noqa: E402
from aihub_adapters import OpenHandsHarnessAdapter  # noqa: E402
import support  # noqa: E402

try:
    HAS_OPENHANDS = importlib.util.find_spec("openhands") is not None
except (ImportError, ModuleNotFoundError):
    HAS_OPENHANDS = False


def make_task(task_id="task-openhands", prompt="Say hello and finish.", **overrides):
    values = dict(
        task_id=task_id,
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": prompt},
        idempotency_key=f"idem-{task_id}",
    )
    values.update(overrides)
    return TaskEnvelope(**values)


@unittest.skipUnless(HAS_OPENHANDS, "OpenHands SDK is not installed in this Python environment")
class OpenHandsAdapterTests(unittest.TestCase):
    def _agent_factory(self, messages, calls):
        from openhands.sdk import Agent, Message, TextContent, Tool
        from openhands.sdk.testing import TestLLM
        from openhands.tools.terminal import TerminalTool

        def factory(task):
            calls.append(task.task_id)
            scripted = [
                Message(role=item.get("role", "assistant"), content=[TextContent(text=item["text"])])
                for item in messages
            ]
            llm = TestLLM.from_messages(scripted)
            return Agent(llm=llm, tools=[Tool(name=TerminalTool.name)])

        return factory

    def test_success_idempotent_events_and_terminal_immutability(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            calls = []
            marker = "OPENHANDS_ADAPTER_OK_51b7"
            adapter = OpenHandsHarnessAdapter(
                workspace,
                agent_factory=self._agent_factory([{"role": "assistant", "text": marker}], calls),
                implementation_digest="sha256:oh-test",
                result_timeout_s=30.0,
            )
            task = make_task()
            first = adapter.start(task)
            second = adapter.start(task)
            self.assertEqual(first, second)
            result = adapter.result(first)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertEqual(result.output["text"], marker)
            self.assertEqual(result.output["backend"], "openhands")
            self.assertTrue(result.output.get("backend_run_id"))
            self.assertEqual(len(calls), 1)
            events = adapter.events(first)
            self.assertEqual(events[0].kind, "started")
            self.assertEqual(events[-1].kind, "completed")
            self.assertEqual([event.seq for event in events], list(range(len(events))))
            self.assertEqual(events, adapter.events(first))
            for event in events:
                json.dumps(dict(event.payload))
            json.dumps(dict(result.output))
            snapshot_events = tuple(events)
            adapter.cancel(first)
            self.assertEqual(adapter.result(first), result)
            self.assertEqual(adapter.events(first), snapshot_events)

    def test_cancel_inflight_interrupts_llm_request(self):
        from pydantic import SecretStr

        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            server = support.StubModelServer("LATE_REPLY", block=True)
            try:
                from openhands.sdk import Agent, LLM, Tool
                from openhands.tools.terminal import TerminalTool

                def factory(task):
                    llm = LLM(
                        model="openai/gpt-4o-mini",
                        api_key=SecretStr("sk-local-stub"),
                        base_url=server.base_url,
                        num_retries=0,
                        timeout=30,
                    )
                    return Agent(llm=llm, tools=[Tool(name=TerminalTool.name)])

                adapter = OpenHandsHarnessAdapter(
                    workspace,
                    agent_factory=factory,
                    implementation_digest="sha256:oh-cancel-test",
                    result_timeout_s=15.0,
                )
                run_id = adapter.start(make_task(prompt="Wait for a slow reply."))
                self.assertTrue(server.wait_for_request(timeout=20), "OpenHands never reached the local model stub")
                adapter.cancel(run_id)
                result = adapter.result(run_id)
                self.assertEqual(result.status, "cancelled", result.error)
                events = adapter.events(run_id)
                self.assertEqual(events[-1].kind, "cancelled")
                self.assertEqual([event.seq for event in events], list(range(len(events))))
            finally:
                server.stop()

    def test_factory_failure_does_not_fabricate_success(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()

            def broken_factory(task):
                raise RuntimeError("factory exploded")

            adapter = OpenHandsHarnessAdapter(
                workspace,
                agent_factory=broken_factory,
                implementation_digest="sha256:oh-test",
                result_timeout_s=20.0,
            )
            run_id = adapter.start(make_task())
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("factory exploded", result.error or "")
            self.assertEqual(adapter.events(run_id)[-1].kind, "failed")

    def test_missing_model_configuration_fails_without_success(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            adapter = OpenHandsHarnessAdapter(
                workspace,
                implementation_digest="sha256:oh-test",
                result_timeout_s=20.0,
            )
            with mock.patch.dict(
                os.environ,
                {"OPENHANDS_MODEL": "", "OPENHANDS_API_KEY": "", "OPENHANDS_BASE_URL": ""},
                clear=False,
            ):
                run_id = adapter.start(make_task())
                result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("requires agent_factory", result.error or "")
            self.assertEqual(adapter.events(run_id)[-1].kind, "failed")


if __name__ == "__main__":
    unittest.main()
