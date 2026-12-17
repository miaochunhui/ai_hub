"""OpenHands Software Agent SDK leaf-harness adapter.

The OpenHands SDK is imported lazily inside the execution path; contract-visible
descriptors, events, and results contain JSON primitives only.
"""
from __future__ import annotations

import asyncio
import importlib
import importlib.metadata
import math
import os
import threading
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from .common import (
    ADAPTER_VERSION,
    BaseHarnessAdapter,
    HarnessConfigurationError,
    compute_implementation_digest,
    leaf_descriptor,
)

_MIN_POSITIVE_BUDGET_USD = 1e-9
_LOOP_SHUTDOWN_TIMEOUT_S = 5.0
_CANCEL_FORCE_TIMEOUT_S = 1.0
_TEARDOWN_TASK_TIMEOUT_S = 1.0
_SECRET_ENV_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD")
_SECRET_MIN_LENGTH = 6
_REDACTED = "[REDACTED]"


def _secret_env_values(env: Mapping[str, str] | None = None) -> tuple[str, ...]:
    """Return configured secret-like environment values that must never leak."""
    source = os.environ if env is None else env
    values: set[str] = set()
    for key, value in source.items():
        if not isinstance(key, str) or not isinstance(value, str):
            continue
        if len(value) < _SECRET_MIN_LENGTH or not value.strip():
            continue
        if any(marker in key.upper() for marker in _SECRET_ENV_MARKERS):
            values.add(value)
    # Longest first so overlapping secrets cannot leave a fragment behind.
    return tuple(sorted(values, key=len, reverse=True))


def _redact_text(text: str, secrets: Sequence[str] | None = None) -> str:
    if secrets is None:
        secrets = _secret_env_values()
    for secret in secrets:
        if secret and secret in text:
            text = text.replace(secret, _REDACTED)
    return text


def _redact_value(value: Any, secrets: Sequence[str] | None = None) -> Any:
    if secrets is None:
        secrets = _secret_env_values()
    if isinstance(value, str):
        return _redact_text(value, secrets)
    if isinstance(value, dict):
        return {key: _redact_value(item, secrets) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(item, secrets) for item in value]
    return value


def _brief(value: Any, limit: int = 4096) -> str:
    text = _redact_text(str(value))
    if len(text) <= limit:
        return text
    return text[: limit - 20] + "...[truncated]"


def _message_text(message: Any) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, (list, tuple)):
        parts: list[str] = []
        for block in content:
            text = getattr(block, "text", None)
            if isinstance(text, str):
                parts.append(text)
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    text = getattr(content, "text", None)
    return text if isinstance(text, str) else ""


class OpenHandsHarnessAdapter(BaseHarnessAdapter):
    """Run one leaf task through an OpenHands SDK Conversation."""

    backend_name = "openhands"

    def __init__(
        self,
        workspace: str | Path,
        *,
        agent_factory: Callable[[Any], Any] | None = None,
        implementation_digest: str | None = None,
        result_timeout_s: float | None = None,
        persistence_dir: str | Path | None = None,
        max_iteration_per_run: int = 500,
        cancel_grace_s: float = 5.0,
    ) -> None:
        self.workspace = Path(workspace).resolve()
        if not self.workspace.is_dir():
            raise HarnessConfigurationError(f"workspace does not exist or is not a directory: {self.workspace}")
        self._agent_factory = agent_factory
        self._persistence_dir = str(persistence_dir) if persistence_dir is not None else None
        self._max_iteration_per_run = max_iteration_per_run
        self._cancel_grace_s = max(0.0, float(cancel_grace_s))
        self._explicit_digest = implementation_digest
        super().__init__(self._build_descriptor(), result_timeout_s=result_timeout_s)

    def _build_descriptor(self):
        if self._explicit_digest is not None:
            digest = self._explicit_digest
            version = "explicit"
            notes = (
                "AIHub leaf adapter for OpenHands Software Agent SDK; "
                "adapter=" + ADAPTER_VERSION + "; implementation_digest=explicit"
            )
        else:
            try:
                version = importlib.metadata.version("openhands-sdk")
            except importlib.metadata.PackageNotFoundError:
                version = "unavailable"
            digest = compute_implementation_digest(
                ("aihub-adapters:openhands", ADAPTER_VERSION, version)
            )
            notes = (
                "AIHub leaf adapter for OpenHands Software Agent SDK; "
                f"openhands_sdk_version={version}; adapter={ADAPTER_VERSION}"
            )
        return leaf_descriptor(backend=self.backend_name, implementation_digest=digest, notes=notes)

    @staticmethod
    def _secret_env_values(env: Mapping[str, str] | None = None) -> tuple[str, ...]:
        return _secret_env_values(env)

    @staticmethod
    def _redact_text(text: str, secrets: Sequence[str] | None = None) -> str:
        return _redact_text(text, secrets)

    @classmethod
    def _redact_value(cls, value: Any, secrets: Sequence[str] | None = None) -> Any:
        if secrets is None:
            secrets = cls._secret_env_values()
        return _redact_value(value, secrets)

    def _finish_failure(
        self, run, error: str, *, output: Mapping[str, Any] | None = None
    ) -> bool:
        return super()._finish_failure(
            run,
            _redact_text(str(error)),
            output=_redact_value(dict(output or {})),
        )

    def _finish_success(
        self, run, *, output: Mapping[str, Any], artifacts: Iterable[str] = ()
    ) -> bool:
        return super()._finish_success(
            run,
            output=_redact_value(dict(output)),
            artifacts=artifacts,
        )

    @staticmethod
    def _load_sdk() -> tuple[Any, Any, Any, Any, Any, Any]:
        # Offline-safe defaults before the SDK/liteLLM import.
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")
        sdk = importlib.import_module("openhands.sdk")
        tools_mod = importlib.import_module("openhands.tools.terminal")
        pydantic = importlib.import_module("pydantic")
        return (
            sdk.Agent,
            sdk.Conversation,
            sdk.LLM,
            sdk.Tool,
            tools_mod.TerminalTool,
            pydantic.SecretStr,
        )

    def _build_agent(self, run):
        if self._agent_factory is not None:
            return self._agent_factory(run.task)
        Agent, _Conversation, LLM, Tool, TerminalTool, SecretStr = self._load_sdk()
        model = os.environ.get("OPENHANDS_MODEL")
        api_key = os.environ.get("OPENHANDS_API_KEY")
        if not model or not api_key:
            raise HarnessConfigurationError(
                "OpenHands adapter requires agent_factory or OPENHANDS_MODEL and OPENHANDS_API_KEY"
            )
        llm_kwargs: dict[str, Any] = {
            "model": model,
            "api_key": SecretStr(api_key),
            "num_retries": 0,
        }
        base_url = os.environ.get("OPENHANDS_BASE_URL")
        if base_url:
            llm_kwargs["base_url"] = base_url
        llm = LLM(**llm_kwargs)
        return Agent(llm=llm, tools=[Tool(name=TerminalTool.name)])

    def _launch(self, run) -> None:
        thread = threading.Thread(
            target=self._worker,
            args=(run,),
            name=f"aihub-openhands-{run.run_id[:16]}",
            daemon=True,
        )
        self._set_backend(run, "thread", thread)
        thread.start()

    def _worker(self, run) -> None:
        loop: asyncio.AbstractEventLoop | None = None
        try:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self._set_backend(run, "loop", loop)
                loop.run_until_complete(self._execute(run))
            except BaseException as exc:
                if self._cancel_requested(run):
                    self._finish_cancelled(run, output={"backend": self.backend_name})
                else:
                    self._finish_failure(
                        run,
                        f"{type(exc).__name__}: {exc}",
                        output={"backend": self.backend_name},
                    )
        finally:
            try:
                if loop is not None:
                    self._teardown_loop(loop)
            finally:
                conversation = self._get_backend(run, "conversation")
                if conversation is not None:
                    try:
                        conversation.close()
                    except Exception:
                        pass
                    self._set_backend(run, "conversation", None)
                try:
                    asyncio.set_event_loop(None)
                except Exception:
                    pass
                if loop is not None:
                    try:
                        loop.close()
                    except Exception:
                        pass
                if not self._is_terminal(run):
                    if self._cancel_requested(run):
                        self._finish_cancelled(run, output={"backend": self.backend_name})
                    else:
                        self._finish_failure(
                            run,
                            "OpenHands worker stopped without a terminal result",
                            output={"backend": self.backend_name},
                        )

    @staticmethod
    def _run_loop_bounded(
        loop: asyncio.AbstractEventLoop, coro: Any, timeout: float
    ) -> bool:
        """Run one loop coroutine for at most *timeout* without awaiting cancellation."""
        task = None
        try:
            task = loop.create_task(coro)
            _done, pending = loop.run_until_complete(asyncio.wait({task}, timeout=timeout))
            if pending:
                task.cancel()
                return False
            try:
                task.result()
            except BaseException:
                pass
            return True
        except BaseException:
            if task is not None:
                if not task.done():
                    try:
                        task.cancel()
                    except Exception:
                        pass
            else:
                try:
                    coro.close()
                except Exception:
                    pass
            return False

    def _teardown_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Cancel leftover tasks and release loop resources before closing."""
        try:
            pending = [task for task in asyncio.all_tasks(loop) if not task.done()]
        except Exception:
            pending = []
        for task in pending:
            try:
                task.cancel()
            except Exception:
                pass
        if pending:
            # asyncio.wait does not wait for cancellation to complete, so a task
            # that swallows CancelledError cannot hang loop teardown.
            try:
                loop.run_until_complete(
                    asyncio.wait(set(pending), timeout=_TEARDOWN_TASK_TIMEOUT_S)
                )
            except BaseException:
                pass
            for task in pending:
                if task.done():
                    try:
                        task.exception()
                    except BaseException:
                        pass
        try:
            self._run_loop_bounded(
                loop, loop.shutdown_asyncgens(), _LOOP_SHUTDOWN_TIMEOUT_S
            )
        except BaseException:
            pass
        try:
            executor_shutdown = loop.shutdown_default_executor(
                timeout=_LOOP_SHUTDOWN_TIMEOUT_S
            )
        except TypeError:
            try:
                executor_shutdown = loop.shutdown_default_executor()
            except BaseException:
                executor_shutdown = None
        except BaseException:
            executor_shutdown = None
        if executor_shutdown is not None:
            self._run_loop_bounded(loop, executor_shutdown, _LOOP_SHUTDOWN_TIMEOUT_S)

    async def _execute(self, run) -> None:
        prompt = self._extract_prompt(run.task)
        if self._cancel_requested(run):
            # Cancellation arrived before spawn: skip SDK setup entirely and
            # resolve promptly as cancelled.
            self._finish_cancelled(run, output={"backend": self.backend_name})
            return
        try:
            Agent, Conversation, _LLM, _Tool, _TerminalTool, _SecretStr = self._load_sdk()
        except Exception as exc:
            self._finish_failure(
                run,
                f"OpenHands SDK unavailable: {type(exc).__name__}: {exc}",
                output={"backend": self.backend_name},
            )
            return
        conversation = None
        try:
            if self._cancel_requested(run):
                self._finish_cancelled(run, output={"backend": self.backend_name})
                return
            agent = self._build_agent(run)
            conversation_kwargs: dict[str, Any] = {
                "agent": agent,
                "workspace": str(self.workspace),
                "callbacks": [lambda event: self._on_event(run, event)],
                "visualizer": None,
                "delete_on_close": False,
                "max_iteration_per_run": self._max_iteration_per_run,
            }
            if self._persistence_dir is not None:
                conversation_kwargs["persistence_dir"] = self._persistence_dir
            budget = self._resolve_budget(run.task)
            if budget is not None:
                conversation_kwargs["max_budget_per_run"] = budget
            conversation = Conversation(**conversation_kwargs)
            self._set_backend(run, "conversation", conversation)
            conversation_id = str(getattr(conversation, "id", ""))
            self._set_backend(run, "conversation_id", conversation_id or None)
            cancel_event = asyncio.Event()
            self._set_backend(run, "cancel_event", cancel_event)
            if self._cancel_requested(run):
                self._finish_cancelled(
                    run,
                    output={"backend": self.backend_name, "backend_run_id": conversation_id or None},
                )
                return
            conversation.send_message(prompt)
            if self._cancel_requested(run):
                self._finish_cancelled(
                    run,
                    output={"backend": self.backend_name, "backend_run_id": conversation_id or None},
                )
                return
            await self._run_conversation(run, conversation, cancel_event)
            if not self._is_terminal(run):
                self._finalize(run, conversation)
        except asyncio.CancelledError:
            self._finish_cancelled(
                run,
                output={"backend": self.backend_name, "backend_run_id": self._get_backend(run, "conversation_id")},
            )
        except Exception as exc:
            if self._cancel_requested(run):
                self._finish_cancelled(
                    run,
                    output={"backend": self.backend_name, "backend_run_id": self._get_backend(run, "conversation_id")},
                )
            else:
                self._finish_failure(
                    run,
                    f"{type(exc).__name__}: {exc}",
                    output={"backend": self.backend_name, "backend_run_id": self._get_backend(run, "conversation_id")},
                )
        finally:
            if conversation is not None:
                try:
                    conversation.close()
                except Exception:
                    pass
                self._set_backend(run, "conversation", None)

    @staticmethod
    def _resolve_budget(task: Any) -> float | None:
        """Return a positive SDK budget cap for task.budget_usd, else None."""
        raw = getattr(task, "budget_usd", None)
        if raw is None:
            return None
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(value):
            return None
        if value <= 0.0:
            return _MIN_POSITIVE_BUDGET_USD
        return value

    async def _run_conversation(
        self, run, conversation: Any, cancel_event: asyncio.Event
    ) -> None:
        """Run conversation.arun() with a bounded interrupt grace on cancel."""
        arun_task = asyncio.ensure_future(conversation.arun())
        cancel_task = asyncio.ensure_future(cancel_event.wait())
        stubborn_arun = False
        try:
            done, _ = await asyncio.wait(
                {arun_task, cancel_task}, return_when=asyncio.FIRST_COMPLETED
            )
            if arun_task in done:
                await arun_task
                return
            # Cancellation won the race while arun was still running. Give the
            # conversation a bounded grace window to stop cleanly (an interrupt
            # can race an almost-finished run, and _finalize preserves a natural
            # finished status). Only force-cancel once the grace expires.
            try:
                conversation.interrupt()
            except Exception:
                pass
            done_grace, _ = await asyncio.wait({arun_task}, timeout=self._cancel_grace_s)
            if arun_task in done_grace:
                await arun_task
                return
            arun_task.cancel()
            if not arun_task.done():
                # A coroutine that swallows CancelledError must not hold the
                # terminal cancelled result hostage: wait only a bounded time.
                await asyncio.wait({arun_task}, timeout=_CANCEL_FORCE_TIMEOUT_S)
            stubborn_arun = not arun_task.done()
            self._finish_cancelled(
                run,
                output={
                    "backend": self.backend_name,
                    "backend_run_id": self._get_backend(run, "conversation_id"),
                },
            )
        finally:
            if not cancel_task.done():
                cancel_task.cancel()
            if not arun_task.done():
                arun_task.cancel()
            pending = {task for task in (cancel_task, arun_task) if not task.done()}
            if pending and not stubborn_arun:
                # Bounded cleanup: never await a task that may ignore cancel.
                try:
                    await asyncio.wait(pending, timeout=_CANCEL_FORCE_TIMEOUT_S)
                except BaseException:
                    pass
            for task in (cancel_task, arun_task):
                if task.done():
                    try:
                        task.exception()
                    except BaseException:
                        pass

    def _on_event(self, run, event: Any) -> None:
        try:
            name = type(event).__name__
            source = getattr(event, "source", None)
            payload: dict[str, Any] = {
                "backend": self.backend_name,
                "event": name,
            }
            if isinstance(source, str):
                payload["source"] = source
            if name == "MessageEvent":
                message = getattr(event, "llm_message", None)
                role = getattr(message, "role", None)
                if isinstance(role, str):
                    payload["role"] = role
                payload["text"] = _brief(_message_text(message))
            elif name in ("ActionEvent",):
                for attr in ("tool_name", "tool_call_id"):
                    value = getattr(event, attr, None)
                    if value is not None:
                        payload[attr] = _brief(value, 256)
            elif name in ("ObservationEvent", "ObservationBaseEvent"):
                for attr in ("tool_name", "tool_call_id"):
                    value = getattr(event, attr, None)
                    if value is not None:
                        payload[attr] = _brief(value, 256)
                observation = getattr(event, "observation", None)
                if observation is not None:
                    payload["text"] = _brief(observation)
            elif name in ("ConversationErrorEvent", "AgentErrorEvent"):
                for attr in ("error", "message", "detail"):
                    value = getattr(event, attr, None)
                    if value is not None:
                        payload["error"] = _brief(value)
                        break
            self._append_event(run, "progress", _redact_value(payload))
        except Exception:
            # Event normalization must never crash the SDK callback path.
            pass

    def _finalize(self, run, conversation: Any) -> None:
        conversation_id = self._get_backend(run, "conversation_id")
        state = conversation.state
        execution_status = state.execution_status
        status_value = str(getattr(execution_status, "value", execution_status))
        events = list(state.events)
        text = ""
        for event in reversed(events):
            if type(event).__name__ == "MessageEvent" and getattr(event, "source", None) == "agent":
                text = _message_text(getattr(event, "llm_message", None))
                break
        output: dict[str, Any] = {
            "backend": self.backend_name,
            "backend_run_id": conversation_id,
            "execution_status": status_value,
            "text": _redact_text(text),
        }
        # Natural completion wins a cancel race: once the SDK reports
        # execution_status="finished", the run produced a real result and is not
        # rewritten as cancelled just because cancel() arrived before finalization.
        # Cancellation only wins when the SDK ended paused/cancelled and cancel
        # was requested.
        if status_value == "finished":
            self._finish_success(run, output=output)
            return
        if self._cancel_requested(run) and status_value in ("paused", "cancelled"):
            self._finish_cancelled(
                run,
                output={"backend": self.backend_name, "backend_run_id": conversation_id},
            )
            return
        error = ""
        for event in reversed(events):
            name = type(event).__name__
            if name in ("ConversationErrorEvent", "AgentErrorEvent"):
                for attr in ("error", "message", "detail"):
                    value = getattr(event, attr, None)
                    if value is not None and str(value).strip():
                        error = _brief(value)
                        break
                if error:
                    break
        if not error:
            error = f"OpenHands conversation ended with execution_status={status_value}"
        self._finish_failure(run, error, output=output)

    def _request_cancel(self, run) -> None:
        loop = self._get_backend(run, "loop")
        conversation = self._get_backend(run, "conversation")
        cancel_event = self._get_backend(run, "cancel_event")
        if cancel_event is not None:
            if isinstance(loop, asyncio.AbstractEventLoop) and loop.is_running():
                try:
                    loop.call_soon_threadsafe(cancel_event.set)
                except RuntimeError:
                    pass
            else:
                try:
                    cancel_event.set()
                except Exception:
                    pass
        if conversation is None:
            return
        if isinstance(loop, asyncio.AbstractEventLoop) and loop.is_running():
            loop.call_soon_threadsafe(conversation.interrupt)
        else:
            conversation.interrupt()
