"""Hardening tests for the OpenHands leaf adapter.

These tests use an in-process fake Conversation (injected through
`_load_sdk`) to exercise cancellation races, bounded cancel fallback,
budget forwarding, and loop teardown deterministically without credentials.
"""
from __future__ import annotations

import asyncio
import math
import os
import pathlib
import sys
import threading
import time
import types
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
from aihub_adapters.common import _RunState  # noqa: E402
import support  # noqa: E402


def make_task(task_id="task-openhands-hardening", prompt="Say hello and finish.", **overrides):
    values = dict(
        task_id=task_id,
        task_kind="leaf_coding_task",
        contract_version=HARNESS_CONTRACT_VERSION,
        input={"prompt": prompt},
        idempotency_key=f"idem-{task_id}",
    )
    values.update(overrides)
    return TaskEnvelope(**values)


class _FakeState:
    def __init__(self, status="finished", events=None):
        self.execution_status = status
        self.events = list(events or [])


class _FakeConversation:
    """Controllable Conversation stand-in for adapter hardening tests."""

    instances = []
    status = "finished"
    on_constructed = None
    on_close = None
    arun_impl = None
    interrupt_impl = None

    def __init__(self, **kwargs):
        self.kwargs = dict(kwargs)
        self.id = f"fake-conversation-{len(type(self).instances) + 1}"
        self.state = _FakeState(status=type(self).status)
        self.messages = []
        self.interrupt_calls = 0
        self.close_calls = 0
        self.closed = False
        type(self).instances.append(self)
        if type(self).on_constructed is not None:
            type(self).on_constructed(self, kwargs)

    def send_message(self, prompt):
        self.messages.append(prompt)

    async def arun(self):
        impl = type(self).arun_impl
        if impl is not None:
            await impl(self)

    def interrupt(self):
        self.interrupt_calls += 1
        impl = type(self).interrupt_impl
        if impl is not None:
            impl(self)

    def close(self):
        self.close_calls += 1
        self.closed = True
        if type(self).on_close is not None:
            type(self).on_close(self)


def _conversation_class(name, **attrs):
    namespace = {
        "instances": [],
        "status": "finished",
        "on_constructed": None,
        "on_close": None,
        "arun_impl": None,
        "interrupt_impl": None,
    }
    namespace.update(attrs)
    return type(name, (_FakeConversation,), namespace)


class MessageEvent:
    """Minimal stand-in for the SDK MessageEvent callback payload."""

    def __init__(self, text, source="agent", role="assistant"):
        self.source = source
        self.llm_message = types.SimpleNamespace(role=role, content=text)


class ObservationEvent:
    def __init__(self, text):
        self.source = "environment"
        self.tool_name = "terminal"
        self.tool_call_id = "call-secret-observation"
        self.observation = text


class ConversationErrorEvent:
    def __init__(self, error):
        self.source = "environment"
        self.error = error


class OpenHandsHardeningTests(unittest.TestCase):
    def _adapter(self, workspace, conversation_cls, **kwargs):
        adapter = OpenHandsHarnessAdapter(
            workspace,
            agent_factory=lambda task: object(),
            implementation_digest="sha256:oh-hardening",
            result_timeout_s=10.0,
            **kwargs,
        )
        patcher = mock.patch.object(
            adapter,
            "_load_sdk",
            return_value=(object, conversation_cls, object, object, object, object),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        return adapter

    @staticmethod
    def _workspace(tmp):
        workspace = pathlib.Path(tmp) / "work"
        workspace.mkdir()
        return workspace

    def test_finished_status_wins_over_racing_cancel(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            arun_started = threading.Event()
            release = threading.Event()

            async def arun(conversation):
                conversation.state.execution_status = "finished"
                arun_started.set()
                while not release.is_set():
                    await asyncio.sleep(0.01)

            cls = _conversation_class("RacingFinishedConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls)
            run_id = adapter.start(make_task(task_id="task-openhands-race"))
            self.assertTrue(arun_started.wait(5.0), "fake conversation never started")
            # The conversation already reached finished, but arun has not
            # returned yet when cancel() lands.
            adapter.cancel(run_id)
            release.set()
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertEqual(result.output.get("execution_status"), "finished")
            self.assertEqual(adapter.events(run_id)[-1].kind, "completed")
            conv = cls.instances[0]
            self.assertTrue(support.wait_until(lambda: conv.closed, timeout=5.0))
            self.assertEqual(conv.close_calls, 1)

    def test_bounded_cancel_fallback_when_interrupt_stalls(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            started = threading.Event()
            arun_cancelled = threading.Event()

            async def arun(conversation):
                started.set()
                try:
                    await asyncio.sleep(30)
                except asyncio.CancelledError:
                    arun_cancelled.set()
                    raise

            cls = _conversation_class("StalledCancelConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls, cancel_grace_s=0.2)
            run_id = adapter.start(make_task(task_id="task-openhands-stall-cancel"))
            self.assertTrue(started.wait(5.0), "fake conversation never started")
            started_at = time.monotonic()
            adapter.cancel(run_id)
            result = adapter.result(run_id)
            elapsed = time.monotonic() - started_at
            self.assertEqual(result.status, "cancelled", result.error)
            self.assertLess(elapsed, 3.0, "cancel fallback was not bounded by cancel_grace_s")
            conv = cls.instances[0]
            self.assertGreaterEqual(conv.interrupt_calls, 1)
            self.assertTrue(arun_cancelled.wait(5.0), "arun task was not force-cancelled")
            self.assertTrue(support.wait_until(lambda: conv.closed, timeout=5.0))
            self.assertEqual(conv.close_calls, 1)

    def test_loop_teardown_cancels_leftover_tasks_and_shuts_down_asyncgens(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            background_cancelled = threading.Event()
            agen_closed = threading.Event()

            async def arun(conversation):
                async def background():
                    try:
                        await asyncio.sleep(30)
                    finally:
                        background_cancelled.set()

                conversation.background_task = asyncio.get_running_loop().create_task(background())

                async def agen():
                    try:
                        yield "value"
                    finally:
                        agen_closed.set()

                generator = agen()
                await generator.__anext__()
                conversation.async_generator = generator

            cls = _conversation_class("TeardownConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls)
            run_id = adapter.start(make_task(task_id="task-openhands-teardown"))
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            conv = cls.instances[0]
            self.assertTrue(
                support.wait_until(lambda: conv.background_task.cancelled(), timeout=5.0),
                "leftover asyncio task survived loop teardown",
            )
            self.assertTrue(background_cancelled.is_set())
            self.assertTrue(
                support.wait_until(lambda: agen_closed.is_set(), timeout=5.0),
                "pending async generator was not shut down",
            )
            self.assertTrue(support.wait_until(lambda: conv.closed, timeout=5.0))
            self.assertEqual(conv.close_calls, 1)

    def test_cancel_is_bounded_when_arun_swallows_cancelled_error(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            started = threading.Event()
            swallow_seen = threading.Event()
            release = threading.Event()

            async def arun(conversation):
                started.set()
                while not release.is_set():
                    try:
                        await asyncio.sleep(30)
                    except asyncio.CancelledError:
                        swallow_seen.set()
                        continue

            cls = _conversation_class("SwallowingCancelConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls, cancel_grace_s=0.2)
            run_id = adapter.start(make_task(task_id="task-openhands-swallow-cancel"))
            self.assertTrue(started.wait(5.0), "fake conversation never started")
            started_at = time.monotonic()
            try:
                adapter.cancel(run_id)
                result = adapter.result(run_id)
                elapsed = time.monotonic() - started_at
            finally:
                release.set()
            self.assertEqual(result.status, "cancelled", result.error)
            self.assertIsNone(result.error)
            events = adapter.events(run_id)
            self.assertEqual(events[-1].kind, "cancelled")
            self.assertEqual(events[-1].payload.get("status"), "cancelled")
            self.assertEqual([event.seq for event in events], list(range(len(events))))
            self.assertLess(
                elapsed,
                3.0,
                "cancel was not bounded when arun swallowed CancelledError",
            )
            self.assertTrue(swallow_seen.wait(5.0), "arun task was never force-cancelled")
            conv = cls.instances[0]
            self.assertGreaterEqual(conv.interrupt_calls, 1)

    def test_loop_teardown_is_bounded_when_leftover_task_swallows_cancel(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            background_started = threading.Event()
            cancel_swallowed = threading.Event()
            release = threading.Event()

            async def arun(conversation):
                async def background():
                    background_started.set()
                    while not release.is_set():
                        try:
                            await asyncio.sleep(30)
                        except asyncio.CancelledError:
                            cancel_swallowed.set()
                            continue

                conversation.background_task = asyncio.get_running_loop().create_task(
                    background()
                )
                await asyncio.sleep(0.02)

            cls = _conversation_class(
                "SwallowingTeardownConversation", arun_impl=arun
            )
            adapter = self._adapter(workspace, cls)
            run_id = adapter.start(make_task(task_id="task-openhands-swallow-teardown"))
            result = adapter.result(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            try:
                self.assertTrue(
                    background_started.wait(5.0),
                    "background task never started",
                )
                self.assertTrue(
                    cancel_swallowed.wait(5.0),
                    "leftover task was not cancelled during teardown",
                )
                thread = adapter._runs[run_id].backend["thread"]
                thread.join(timeout=3.0)
                self.assertFalse(
                    thread.is_alive(),
                    "loop teardown hung on a task that swallows CancelledError",
                )
            finally:
                release.set()

    def test_secret_env_values_are_redacted_from_errors_and_events(self):
        secret = "sk-openhands-hardening-secret-8f2a"
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)

            async def arun(conversation):
                callback = conversation.kwargs["callbacks"][0]
                callback(MessageEvent(f"assistant said {secret}"))
                callback(ObservationEvent(f"command output {secret}"))
                callback(ConversationErrorEvent(f"provider error: {secret}"))
                raise RuntimeError(f"backend exploded with {secret}")

            cls = _conversation_class("SecretFailingConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls)
            with mock.patch.dict(os.environ, {"AIHUB_HARDENING_API_KEY": secret}):
                run_id = adapter.start(make_task(task_id="task-openhands-secret-error"))
                result = adapter.result(run_id)
                events = adapter.events(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("[REDACTED]", result.error or "")
            self.assertNotIn(secret, result.error or "")
            self.assertNotIn(secret, str(dict(result.output)))
            self.assertEqual(events[-1].kind, "failed")
            self.assertEqual(events[-1].payload.get("status"), "failed")
            self.assertNotIn(secret, str(dict(events[-1].payload)))
            self.assertIn("[REDACTED]", str(dict(events[-1].payload)))
            progress = [event for event in events if event.kind == "progress"]
            self.assertEqual(len(progress), 3)
            joined = "\n".join(str(dict(event.payload)) for event in events)
            self.assertNotIn(secret, joined)
            self.assertGreaterEqual(joined.count("[REDACTED]"), 4)

    def test_secret_env_values_are_redacted_from_success_text(self):
        secret = "sk-openhands-success-secret-4c1d"
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)

            async def arun(conversation):
                callback = conversation.kwargs["callbacks"][0]
                final_event = MessageEvent(f"final answer uses {secret}")
                conversation.state.events.append(final_event)
                callback(final_event)

            cls = _conversation_class("SecretSuccessConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls)
            with mock.patch.dict(os.environ, {"AIHUB_HARDENING_TOKEN": secret}):
                run_id = adapter.start(make_task(task_id="task-openhands-secret-success"))
                result = adapter.result(run_id)
                events = adapter.events(run_id)
            self.assertEqual(result.status, "succeeded", result.error)
            self.assertIn("[REDACTED]", result.output.get("text", ""))
            self.assertNotIn(secret, result.output.get("text", ""))
            joined = "\n".join(str(dict(event.payload)) for event in events)
            self.assertNotIn(secret, joined)
            self.assertIn("[REDACTED]", joined)

    def test_cancel_requested_before_sdk_import_finishes_cancelled(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            adapter = OpenHandsHarnessAdapter(
                workspace,
                agent_factory=lambda task: object(),
                implementation_digest="sha256:oh-hardening",
            )
            task = make_task(task_id="task-openhands-preload-cancel")
            run = _RunState(
                task=task,
                run_id="openhands-preload-cancel-test",
                canonical_input="{}",
            )
            run.cancel_requested = True
            load_calls = []

            def fail_load():
                load_calls.append(True)
                raise AssertionError("SDK import should be skipped for cancelled runs")

            with mock.patch.object(adapter, "_load_sdk", side_effect=fail_load):
                asyncio.run(adapter._execute(run))
            self.assertEqual(load_calls, [])
            self.assertIsNotNone(run.result)
            self.assertEqual(run.result.status, "cancelled")
            self.assertEqual(run.events[-1].kind, "cancelled")

    def test_conversation_closed_when_run_raises(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)

            async def arun(conversation):
                raise RuntimeError("fake conversation exploded")

            cls = _conversation_class("FailingConversation", arun_impl=arun)
            adapter = self._adapter(workspace, cls)
            run_id = adapter.start(make_task(task_id="task-openhands-fail-close"))
            result = adapter.result(run_id)
            self.assertEqual(result.status, "failed")
            self.assertIn("fake conversation exploded", result.error or "")
            conv = cls.instances[0]
            self.assertTrue(support.wait_until(lambda: conv.closed, timeout=5.0))
            self.assertEqual(conv.close_calls, 1)

    def test_task_budget_is_forwarded_to_conversation(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            cases = [
                ("task-budget-none", None, None),
                ("task-budget-positive", 12.5, 12.5),
                ("task-budget-zero", 0.0, "positive-clamped"),
            ]
            for task_id, budget, expected in cases:
                with self.subTest(budget=budget):
                    cls = _conversation_class("BudgetConversation")
                    adapter = self._adapter(workspace, cls)
                    overrides = {}
                    if budget is not None:
                        overrides["budget_usd"] = budget
                    run_id = adapter.start(make_task(task_id=task_id, **overrides))
                    result = adapter.result(run_id)
                    self.assertEqual(result.status, "succeeded", result.error)
                    kwargs = cls.instances[0].kwargs
                    if expected is None:
                        self.assertNotIn("max_budget_per_run", kwargs)
                    elif expected == "positive-clamped":
                        self.assertIn("max_budget_per_run", kwargs)
                        forwarded = kwargs["max_budget_per_run"]
                        self.assertIsInstance(forwarded, float)
                        self.assertGreater(forwarded, 0.0)
                        self.assertTrue(math.isfinite(forwarded))
                    else:
                        self.assertEqual(kwargs["max_budget_per_run"], expected)

    def test_finalize_cancels_only_when_cancellation_won(self):
        with support.temp_workspace() as tmp:
            workspace = self._workspace(tmp)
            adapter = OpenHandsHarnessAdapter(
                workspace,
                agent_factory=lambda task: object(),
                implementation_digest="sha256:oh-hardening",
            )
            cases = [
                ("finished", True, "succeeded"),
                ("finished", False, "succeeded"),
                ("paused", True, "cancelled"),
                ("cancelled", True, "cancelled"),
                ("paused", False, "failed"),
                ("error", True, "failed"),
                ("error", False, "failed"),
            ]
            for status, cancel_requested, expected in cases:
                with self.subTest(status=status, cancel_requested=cancel_requested):
                    task = make_task(
                        task_id=f"task-openhands-finalize-{status}-{cancel_requested}"
                    )
                    run = _RunState(
                        task=task,
                        run_id="openhands-finalize-test",
                        canonical_input="{}",
                    )
                    run.cancel_requested = cancel_requested
                    conversation = types.SimpleNamespace(
                        state=types.SimpleNamespace(execution_status=status, events=[])
                    )
                    adapter._finalize(run, conversation)
                    self.assertIsNotNone(run.result)
                    self.assertEqual(run.result.status, expected)


if __name__ == "__main__":
    unittest.main()
