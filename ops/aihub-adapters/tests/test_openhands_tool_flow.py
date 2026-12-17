"""Real OpenHands SDK Conversation test for the leaf adapter tool flow.

The adapter drives a real SDK Conversation with TestLLM and the terminal
tool: the scripted assistant first calls ``terminal`` to echo a marker, then
returns a final assistant message. No provider credentials or network are used.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import pathlib
import sys
import unittest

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

MARKER = "OPENHANDS_TOOL_FLOW_ECHO_7f3a"
FINAL_TEXT = "OPENHANDS_TOOL_FLOW_FINAL_9c2d"
PROMPT = "Run the terminal echo command, then finish with the final marker."
TOOL_CALL_ID = "call_terminal_flow_1"
_JSON_SCALAR_TYPES = (str, int, float, bool, type(None))


def assert_json_primitive_tree(test, value, path="value"):
    """Assert a value is composed only of plain JSON scalar/list/dict types."""
    if type(value) in _JSON_SCALAR_TYPES:
        return
    if type(value) is list:
        for index, item in enumerate(value):
            assert_json_primitive_tree(test, item, f"{path}[{index}]")
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                test.fail(f"{path} has non-string key {key!r} of type {type(key)!r}")
            assert_json_primitive_tree(test, item, f"{path}[{key!r}]")
        return
    test.fail(
        f"{path} is not a JSON primitive: {type(value).__module__}.{type(value).__name__}"
    )


def make_task():
    return TaskEnvelope(
        task_id="task-openhands-tool-flow",
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": PROMPT},
        idempotency_key="idem-openhands-tool-flow",
    )


@unittest.skipUnless(HAS_OPENHANDS, "OpenHands SDK is not installed in this Python environment")
class OpenHandsToolFlowTests(unittest.TestCase):
    def _agent_factory(self, calls):
        from openhands.sdk import Agent, Message, TextContent, Tool
        from openhands.sdk.llm import MessageToolCall
        from openhands.sdk.testing import TestLLM
        from openhands.tools.terminal import TerminalTool

        def factory(task):
            calls.append(task.task_id)
            llm = TestLLM.from_messages(
                [
                    Message(
                        role="assistant",
                        content=[TextContent(text="")],
                        tool_calls=[
                            MessageToolCall(
                                id=TOOL_CALL_ID,
                                name=TerminalTool.name,
                                arguments=json.dumps({"command": f"echo {MARKER}"}),
                                origin="completion",
                            )
                        ],
                    ),
                    Message(role="assistant", content=[TextContent(text=FINAL_TEXT)]),
                ]
            )
            return Agent(llm=llm, tools=[Tool(name=TerminalTool.name)])

        return factory

    def test_terminal_tool_call_progress_is_json_and_terminal_stays_immutable(self):
        with support.temp_workspace() as tmp:
            workspace = pathlib.Path(tmp) / "work"
            workspace.mkdir()
            calls = []
            adapter = OpenHandsHarnessAdapter(
                workspace,
                agent_factory=self._agent_factory(calls),
                implementation_digest="sha256:oh-tool-flow-test",
                result_timeout_s=60.0,
            )
            task = make_task()
            run_id = adapter.start(task)
            result = adapter.result(run_id)

            self.assertEqual(result.status, "succeeded", result.error)
            self.assertIsNone(result.error)
            self.assertEqual(len(calls), 1)
            self.assertEqual(result.output.get("backend"), "openhands")
            self.assertEqual(result.output.get("execution_status"), "finished")
            self.assertEqual(result.output.get("text"), FINAL_TEXT)
            self.assertTrue(result.output.get("backend_run_id"))

            events = adapter.events(run_id)
            self.assertEqual(events[0].kind, "started")
            self.assertEqual(events[-1].kind, "completed")
            self.assertEqual(events[-1].payload.get("status"), "succeeded")
            self.assertEqual([event.seq for event in events], list(range(len(events))))

            # Result output and every event payload must be JSON primitives only.
            self.assertIs(type(result.output), dict)
            assert_json_primitive_tree(self, result.output, "result.output")
            self.assertEqual(
                json.loads(json.dumps(result.output)),
                result.output,
            )
            for event in events:
                self.assertIs(type(event.payload), dict, f"event {event.seq} payload is not a dict")
                assert_json_primitive_tree(self, event.payload, f"event[{event.seq}].payload")
                self.assertEqual(
                    json.loads(json.dumps(event.payload)),
                    event.payload,
                    f"event {event.seq} payload does not round-trip as JSON",
                )

            progress = [event for event in events if event.kind == "progress"]
            self.assertTrue(progress)
            for event in progress:
                self.assertEqual(event.payload.get("backend"), "openhands")
                self.assertIs(type(event.payload.get("event")), str)

            action_events = [e for e in progress if e.payload.get("event") == "ActionEvent"]
            observation_events = [e for e in progress if e.payload.get("event") == "ObservationEvent"]
            message_events = [e for e in progress if e.payload.get("event") == "MessageEvent"]
            self.assertEqual(len(action_events), 1)
            self.assertEqual(len(observation_events), 1)

            action = action_events[0].payload
            self.assertEqual(action.get("source"), "agent")
            self.assertEqual(action.get("tool_name"), "terminal")
            self.assertEqual(action.get("tool_call_id"), TOOL_CALL_ID)

            observation = observation_events[0].payload
            self.assertEqual(observation.get("source"), "environment")
            self.assertEqual(observation.get("tool_name"), "terminal")
            self.assertEqual(observation.get("tool_call_id"), TOOL_CALL_ID)
            self.assertIs(type(observation.get("text")), str)
            self.assertIn(MARKER, observation["text"])

            user_messages = [
                e for e in message_events if e.payload.get("source") == "user"
            ]
            self.assertTrue(
                any(
                    e.payload.get("role") == "user" and e.payload.get("text") == PROMPT
                    for e in user_messages
                ),
                "missing normalized user MessageEvent payload",
            )
            agent_messages = [
                e
                for e in message_events
                if e.payload.get("source") == "agent"
                and e.payload.get("role") == "assistant"
                and e.payload.get("text") == FINAL_TEXT
            ]
            self.assertEqual(
                len(agent_messages),
                1,
                "missing normalized final assistant MessageEvent payload",
            )

            action_seq = action_events[0].seq
            observation_seq = observation_events[0].seq
            final_seq = agent_messages[0].seq
            self.assertLess(action_seq, observation_seq)
            self.assertLess(observation_seq, final_seq)
            self.assertLess(final_seq, events[-1].seq)

            # A completed run is terminal: cancel/restart must not change it.
            snapshot_result = copy.deepcopy(result)
            snapshot_events = copy.deepcopy(tuple(events))
            self.assertIsNone(adapter.cancel(run_id))
            self.assertEqual(adapter.start(task), run_id)
            self.assertEqual(adapter.result(run_id), snapshot_result)
            self.assertEqual(adapter.events(run_id), snapshot_events)
            self.assertEqual(len(calls), 1)
            self.assertEqual(adapter.events(run_id)[-1].kind, "completed")
            self.assertEqual(adapter.result(run_id).status, "succeeded")


if __name__ == "__main__":
    unittest.main()
