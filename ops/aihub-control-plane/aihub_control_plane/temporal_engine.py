"""Temporal execution engine adapter for the AIHub ExecutionEngine SPI.

Chosen durable engine (see preflight-engine.md): Temporal 1.32.3 dev server with
SQLite + ``temporalio`` 1.38.0 Python SDK. This module imports ``temporalio``
conditionally at import time so the control-plane package remains importable under
the system Python without the SDK; a real run requires the Temporal Python 3.12
venv. Only this engine module imports the durable-engine SDK (never schema/scheduler
layers).

Design:
  * one Temporal workflow ID per SPI submission: ``<prefix>:<workflow_id>:<attempt_id>``
    with ``WorkflowIDReusePolicy.REJECT_DUPLICATE``; the spec fingerprint is stored
    in Temporal memo so duplicate/conflicting submissions are detected server-side.
  * durable global idempotency-key uniqueness: before the run workflow is started, a
    deterministic claim workflow (``<prefix>-idem:<sha256(idempotency_key)>``, type
    ``AihubIdempotencyClaimWorkflow``) is started with ``REJECT_DUPLICATE``; its memo
    binds the key to exactly one ``(workflow_id, attempt_id, spec_fingerprint)``. A
    fresh engine instance reads that memo and fails closed with ``EngineConflictError``
    when the key is reused for another workflow/attempt or a different spec. Uniqueness
    is bounded by Temporal workflow retention, like run-workflow ID dedup.
  * one generic durable workflow (``AihubRunWorkflow``) handles optional approval
    signal wait, optional durable timer, then one activity (``aihub_execute_step``)
    with the spec RetryPolicy; cancellation and deadlines use Temporal execution
    timeout/cancellation; standalone timers use ``AihubTimerWorkflow``.
  * approval decisions are durable in workflow history: an approved run returns an
    envelope carrying the activity result plus ``approval_decision``; rejected or
    conflicting runs fail with ApplicationError details carrying the decision. Both are
    readable via ``handle.result()`` with no live worker, so same-decision replay is an
    idempotent no-op and conflicting replay raises ``EngineConflictError`` after a
    restart. Post-approval conflicting signals fail the workflow closed even while a
    durable timer or activity is in progress.
  * synchronous SPI facade over an owned background asyncio loop thread; the
    temporalio async Client (or an injected test double with the same async shape)
    is driven via ``_run``.
"""
from __future__ import annotations

import asyncio
import hashlib
import inspect
import threading
import time
from collections.abc import Callable, Mapping
from datetime import timedelta
from typing import Any

from .engine import (
    ApprovalDecision,
    CancelResult,
    EngineCapabilities,
    EngineConflictError,
    EngineError,
    EngineNotFoundError,
    EngineStateError,
    EngineTimeoutError,
    EngineUnavailableError,
    EngineValidationError,
    ExecutionEngine,
    ExecutionRecord,
    RecoveryReport,
    SubmissionResult,
    TimerRecord,
    WorkflowSpec,
    _require_number,
    _require_text,
    attempt_index,
    derive_retry_spec,
    next_attempt_id,
)
from .schemas import compute_fingerprint

try:  # pragma: no cover - branch depends on installed SDK
    import temporalio as _temporalio
    from temporalio import activity as _temporal_activity
    from temporalio import workflow as _temporal_workflow
    from temporalio.common import RetryPolicy as _TemporalRetryPolicy
    from temporalio.common import WorkflowIDReusePolicy as _TemporalWorkflowIDReusePolicy
    from temporalio.exceptions import ApplicationError as _TemporalApplicationError
except ImportError:  # system Python without temporalio: module still importable
    _temporalio = None
    _temporal_activity = None
    _temporal_workflow = None
    _TemporalRetryPolicy = None
    _TemporalWorkflowIDReusePolicy = None
    _TemporalApplicationError = None

STEP_ACTIVITY_NAME = "aihub_execute_step"
WORKFLOW_TYPE = "AihubRunWorkflow"
TIMER_WORKFLOW_TYPE = "AihubTimerWorkflow"
IDEMPOTENCY_CLAIM_WORKFLOW_TYPE = "AihubIdempotencyClaimWorkflow"
DEFAULT_TASK_QUEUE = "aihub-control-plane"
DEFAULT_WORKFLOW_ID_PREFIX = "aihub"

_UNSET = object()


def _status_name(value: Any) -> str:
    if value is None:
        return ""
    name = getattr(value, "name", None)
    if isinstance(name, str):
        return name.upper()
    text = str(value)
    if "." in text:
        text = text.rsplit(".", 1)[-1]
    return text.upper()


def _is_not_found(exc: BaseException) -> bool:
    names = {type(item).__name__ for item in type(exc).__mro__}
    if any("NotFound" in name for name in names):
        return True
    text = str(exc).lower()
    return "not found" in text or "no workflow" in text


def _is_already_started(exc: BaseException) -> bool:
    names = {type(item).__name__ for item in type(exc).__mro__}
    if any("AlreadyStarted" in name for name in names):
        return True
    text = str(exc).lower()
    return "already started" in text or "already exists" in text or "already running" in text


def _format_exception(exc: BaseException | None) -> str:
    if exc is None:
        return "unknown_error"
    parts = [f"{type(exc).__name__}: {exc}"]
    cause = getattr(exc, "cause", None)
    seen = {id(exc)}
    while cause is not None and id(cause) not in seen and len(parts) < 5:
        seen.add(id(cause))
        parts.append(f"cause {type(cause).__name__}: {cause}")
        cause = getattr(cause, "cause", None)
    return " | ".join(parts)


def _to_timestamp(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    timestamp = getattr(value, "timestamp", None)
    if callable(timestamp):
        return float(timestamp())
    return None


def _extract_run_envelope(value: Any) -> tuple[Any, dict[str, Any] | None]:
    """Unwrap the durable AihubRunWorkflow result envelope when present.

    Approval workflows return an envelope with marker ``aihub_run_envelope`` = 1,
    the activity ``result`` and the durable ``approval_decision`` so approval
    state is readable via ``handle.result()`` even with no live worker.
    Non-approval workflows and legacy histories return the raw activity result
    and are passed through unchanged.
    """
    if isinstance(value, Mapping) and value.get("aihub_run_envelope") == 1:
        return value.get("result"), dict(value)
    return value, None


def _approval_meta_from_exception(exc: BaseException | None) -> dict[str, Any]:
    """Extract ``aihub_approval`` metadata from ApplicationError details."""
    if exc is None:
        return {}
    seen: set[int] = set()
    queue: list[BaseException] = [exc]
    while queue:
        current = queue.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        details = getattr(current, "details", None)
        candidates: list[Any]
        if details is None:
            candidates = []
        elif isinstance(details, Mapping):
            candidates = [details]
        elif isinstance(details, (list, tuple)):
            candidates = list(details)
        else:
            candidates = [details]
        for item in candidates:
            if isinstance(item, Mapping):
                meta = item.get("aihub_approval")
                if isinstance(meta, Mapping):
                    return dict(meta)
        cause = getattr(current, "cause", None)
        if not isinstance(cause, BaseException):
            cause = current.__cause__
        if isinstance(cause, BaseException) and id(cause) not in seen:
            queue.append(cause)
    return {}


# ---------------------------------------------------------------------------
# Durable Temporal workflows/activities (registered only when SDK is present)
# ---------------------------------------------------------------------------
if _temporal_workflow is not None:

    @_temporal_workflow.defn(name=WORKFLOW_TYPE)
    class AihubRunWorkflow:
        """Generic durable execution workflow: approval wait -> timer -> activity.

        Approval decisions are made durable in workflow history: an approved run
        returns a result envelope carrying the activity result plus approval
        metadata, and rejected/conflicting runs fail with ApplicationError details
        carrying the same metadata. Both are readable with no live worker.
        A conflicting approval signal (post-approval or otherwise) fails the run
        closed even while waiting on a timer or executing the activity.
        """

        def __init__(self) -> None:
            self._phase = "starting"
            self._approval_key: str | None = None
            self._approval_digest: str | None = None
            self._approval_required = False
            self._decisions: dict[str, dict[str, Any]] = {}
            self._conflict: str | None = None

        def _approval_meta(self, decision: str | None) -> dict[str, Any]:
            return {
                "approval_key": self._approval_key,
                "decision": decision,
                "action_fingerprint": self._approval_digest,
                "conflict": self._conflict,
            }

        def _conflict_error(self) -> _TemporalApplicationError:
            decision = None
            if self._approval_key is not None:
                stored = self._decisions.get(self._approval_key)
                if stored is not None:
                    decision = stored.get("decision")
            return _TemporalApplicationError(
                self._conflict or "approval_conflict",
                {"aihub_approval": self._approval_meta(decision)},
                non_retryable=True,
            )

        async def _wait_or_conflict(self, coro: Any) -> Any:
            task = asyncio.create_task(coro)
            await _temporal_workflow.wait_condition(
                lambda: self._conflict is not None or task.done()
            )
            if self._conflict is not None:
                task.cancel()
                try:
                    await task
                except BaseException:
                    pass
                raise self._conflict_error()
            return await task

        @_temporal_workflow.run
        async def run(self, spec: dict[str, Any]) -> Any:
            self._approval_key = spec.get("approval_key")
            self._approval_digest = spec.get("approval_digest")
            self._approval_required = bool(spec.get("approval_required"))
            decision_payload: dict[str, Any] | None = None
            if self._approval_required:
                self._phase = "waiting_approval"
                key = self._approval_key
                if any(decision_key != key for decision_key in self._decisions):
                    raise _TemporalApplicationError(
                        "approval_key_mismatch",
                        {"aihub_approval": self._approval_meta(None)},
                        non_retryable=True,
                    )
                await _temporal_workflow.wait_condition(
                    lambda: key in self._decisions or self._conflict is not None
                )
                if self._conflict is not None:
                    raise self._conflict_error()
                decision_payload = self._decisions[key]
                if decision_payload.get("action_fingerprint") != self._approval_digest:
                    raise _TemporalApplicationError(
                        "approval_binding_mismatch",
                        {"aihub_approval": self._approval_meta(None)},
                        non_retryable=True,
                    )
                if decision_payload.get("decision") != "approved":
                    raise _TemporalApplicationError(
                        "approval_rejected",
                        {
                            "aihub_approval": self._approval_meta(
                                decision_payload.get("decision")
                            )
                        },
                        non_retryable=True,
                    )
            timer_seconds = spec.get("timer_seconds")
            if timer_seconds is not None:
                self._phase = "timer"
                await self._wait_or_conflict(
                    _temporal_workflow.sleep(timedelta(seconds=float(timer_seconds)))
                )
            self._phase = "executing"
            retry_dict = spec.get("retry_policy")
            if isinstance(retry_dict, Mapping):
                retry_policy = _TemporalRetryPolicy(
                    initial_interval=timedelta(seconds=float(retry_dict["initial_interval_s"])),
                    backoff_coefficient=float(retry_dict["backoff_coefficient"]),
                    maximum_interval=timedelta(seconds=float(retry_dict["max_interval_s"])),
                    maximum_attempts=int(retry_dict["max_attempts"]),
                    non_retryable_error_types=list(
                        retry_dict.get("non_retryable_error_types", ())
                    ),
                )
            else:
                retry_policy = _TemporalRetryPolicy(maximum_attempts=1)
            payload = {
                "workflow_id": spec.get("workflow_id"),
                "attempt_id": spec.get("attempt_id"),
                "workflow_type": spec.get("workflow_type"),
                "input": spec.get("input", {}),
                "metadata": spec.get("metadata", {}),
            }
            result = await self._wait_or_conflict(
                _temporal_workflow.execute_activity(
                    STEP_ACTIVITY_NAME,
                    payload,
                    start_to_close_timeout=timedelta(seconds=120),
                    retry_policy=retry_policy,
                )
            )
            self._phase = "completed"
            if self._approval_required:
                decision = None
                if isinstance(decision_payload, Mapping):
                    decision = decision_payload.get("decision")
                return {
                    "aihub_run_envelope": 1,
                    "result": result,
                    "approval_key": self._approval_key,
                    "approval_decision": decision,
                    "action_fingerprint": self._approval_digest,
                }
            return result

        @_temporal_workflow.signal(name="approval")
        def approval(self, payload: dict[str, Any]) -> None:
            key = payload.get("approval_key")
            if not self._approval_required:
                self._conflict = "workflow_not_waiting_approval"
                return
            existing = self._decisions.get(key)
            if existing is not None:
                if (
                    existing.get("decision") != payload.get("decision")
                    or existing.get("action_fingerprint") != payload.get("action_fingerprint")
                ):
                    self._conflict = "approval_conflict"
                return
            if key != self._approval_key:
                self._conflict = "approval_key_mismatch"
                return
            self._decisions[key] = dict(payload)

        @_temporal_workflow.query(name="phase")
        def phase(self) -> str:
            return self._phase

        @_temporal_workflow.query(name="approval_state")
        def approval_state(self) -> dict[str, Any]:
            key = self._approval_key
            decision = None
            if key is not None and key in self._decisions:
                decision = self._decisions[key].get("decision")
            return {"approval_key": key, "decision": decision, "conflict": self._conflict}

    @_temporal_workflow.defn(name=TIMER_WORKFLOW_TYPE)
    class AihubTimerWorkflow:
        """Standalone durable timer workflow keyed by timer_id."""

        @_temporal_workflow.run
        async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
            await _temporal_workflow.sleep(timedelta(seconds=float(payload["duration_s"])))
            return {"timer_id": payload.get("timer_id"), "fired": True}

    @_temporal_workflow.defn(name=IDEMPOTENCY_CLAIM_WORKFLOW_TYPE)
    class AihubIdempotencyClaimWorkflow:
        """Durable idempotency-key registry entry keyed by key hash in the workflow ID.

        The claim is started with REJECT_DUPLICATE before the run workflow, and its
        memo carries the bound (idempotency_key, workflow_id, attempt_id, spec
        fingerprint). A fresh engine instance reads the memo on already-started and
        fails closed if the key is bound to any other submission. The workflow body
        is intentionally trivial; the binding is durable from start time via memo.
        """

        @_temporal_workflow.run
        async def run(self, claim: dict[str, Any]) -> dict[str, Any]:
            return dict(claim)

else:  # pragma: no cover - only when temporalio is absent
    AihubRunWorkflow = None  # type: ignore[assignment]
    AihubTimerWorkflow = None  # type: ignore[assignment]
    AihubIdempotencyClaimWorkflow = None  # type: ignore[assignment]


def make_step_activity(handler: Callable[[dict[str, Any]], Any]) -> Callable[..., Any]:
    """Build the ``aihub_execute_step`` activity around a (sync or async) handler."""
    if _temporal_activity is None:
        raise EngineUnavailableError(
            "temporalio is not installed in this Python; use the Temporal Python 3.12 venv"
        )
    if not callable(handler):
        raise EngineValidationError("step_handler must be callable")

    async def _execute(payload: dict[str, Any]) -> Any:
        outcome = handler(payload)
        if inspect.isawaitable(outcome):
            outcome = await outcome
        if outcome is None:
            return {}
        if not isinstance(outcome, Mapping):
            return {"value": outcome}
        return dict(outcome)

    return _temporal_activity.defn(name=STEP_ACTIVITY_NAME)(_execute)


class TemporalWorkerHandle:
    """Handle for a background Temporal worker started on the engine loop."""

    def __init__(
        self,
        engine: "TemporalExecutionEngine",
        task: "asyncio.Task[Any]",
        stop_event: asyncio.Event,
        task_queue: str,
    ) -> None:
        self._engine = engine
        self._task = task
        self._stop_event = stop_event
        self.task_queue = task_queue
        self._stopped = False

    @property
    def stopped(self) -> bool:
        return self._stopped or self._task.done()

    def stop(self, timeout: float = 10.0) -> None:
        if self._stopped:
            return
        self._stopped = True
        engine = self._engine
        task = self._task
        stop_event = self._stop_event

        async def _stop() -> None:
            stop_event.set()
            try:
                await asyncio.wait_for(task, timeout=timeout)
            except BaseException:
                if not task.done():
                    task.cancel()
                try:
                    await task
                except BaseException:
                    pass

        try:
            engine._run(_stop(), timeout=timeout + 5.0)
        except Exception:
            pass
        try:
            engine._workers.remove(self)
        except ValueError:
            pass


class TemporalExecutionEngine(ExecutionEngine):
    """Durable ExecutionEngine adapter backed by a Temporal server + worker."""

    def __init__(
        self,
        client: Any,
        *,
        namespace: str = "default",
        task_queue: str = DEFAULT_TASK_QUEUE,
        workflow_type: str = WORKFLOW_TYPE,
        timer_workflow_type: str = TIMER_WORKFLOW_TYPE,
        idempotency_workflow_type: str = IDEMPOTENCY_CLAIM_WORKFLOW_TYPE,
        workflow_id_prefix: str = DEFAULT_WORKFLOW_ID_PREFIX,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if client is None:
            raise EngineValidationError("client is required (use TemporalExecutionEngine.connect for a real client)")
        self._setup(
            client,
            namespace=namespace,
            task_queue=task_queue,
            workflow_type=workflow_type,
            timer_workflow_type=timer_workflow_type,
            idempotency_workflow_type=idempotency_workflow_type,
            workflow_id_prefix=workflow_id_prefix,
            clock=clock,
        )
        self._start_loop()

    def _setup(
        self,
        client: Any,
        *,
        namespace: str,
        task_queue: str,
        workflow_type: str,
        timer_workflow_type: str,
        idempotency_workflow_type: str,
        workflow_id_prefix: str,
        clock: Callable[[], float] | None,
    ) -> None:
        _require_text("namespace", namespace)
        _require_text("task_queue", task_queue)
        _require_text("workflow_type", workflow_type)
        _require_text("timer_workflow_type", timer_workflow_type)
        _require_text("idempotency_workflow_type", idempotency_workflow_type)
        _require_text("workflow_id_prefix", workflow_id_prefix)
        self._client = client
        self._namespace = namespace
        self._task_queue = task_queue
        self._workflow_type = workflow_type
        self._timer_workflow_type = timer_workflow_type
        self._idempotency_workflow_type = idempotency_workflow_type
        self._prefix = workflow_id_prefix
        self._clock = clock or time.time
        self._specs: dict[tuple[str, str], WorkflowSpec] = {}
        self._signals: dict[tuple[str, str], ApprovalDecision] = {}
        self._workers: list[TemporalWorkerHandle] = []
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._closed = False

    def _start_loop(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._loop_main,
            name=f"aihub-temporal-engine-{id(self)}",
            daemon=True,
        )
        self._thread.start()

    def _loop_main(self) -> None:
        assert self._loop is not None
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    @classmethod
    def connect(
        cls,
        address: str,
        *,
        namespace: str = "default",
        task_queue: str = DEFAULT_TASK_QUEUE,
        workflow_type: str = WORKFLOW_TYPE,
        timer_workflow_type: str = TIMER_WORKFLOW_TYPE,
        idempotency_workflow_type: str = IDEMPOTENCY_CLAIM_WORKFLOW_TYPE,
        workflow_id_prefix: str = DEFAULT_WORKFLOW_ID_PREFIX,
        clock: Callable[[], float] | None = None,
    ) -> "TemporalExecutionEngine":
        """Connect a real temporalio Client on the engine loop and return the engine."""
        if _temporalio is None:
            raise EngineUnavailableError(
                "temporalio is not installed in this Python; use the Temporal Python 3.12 venv"
            )
        engine = cls.__new__(cls)
        engine._setup(
            None,
            namespace=namespace,
            task_queue=task_queue,
            workflow_type=workflow_type,
            timer_workflow_type=timer_workflow_type,
            idempotency_workflow_type=idempotency_workflow_type,
            workflow_id_prefix=workflow_id_prefix,
            clock=clock,
        )
        engine._start_loop()

        async def _connect() -> Any:
            from temporalio.client import Client

            return await Client.connect(address, namespace=namespace)

        try:
            engine._client = engine._run(_connect(), timeout=30.0)
        except BaseException:
            engine.close()
            raise
        return engine

    def _run(self, coro: Any, timeout: float | None = None) -> Any:
        if self._closed:
            coro.close()
            raise EngineUnavailableError("engine is closed")
        assert self._loop is not None
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return future.result(timeout)
        except TimeoutError as exc:
            future.cancel()
            raise EngineTimeoutError("Temporal operation timed out") from exc
        except EngineError:
            raise
        except Exception as exc:
            text = str(exc)
            if "temporal" in text.lower() and (
                "connect" in text.lower() or "unavailable" in text.lower() or "rpc" in text.lower()
            ):
                raise EngineUnavailableError(_format_exception(exc)) from exc
            raise

    def close(self) -> None:
        if self._closed:
            return
        for worker in list(self._workers):
            try:
                worker.stop(timeout=5.0)
            except Exception:
                pass
        self._workers.clear()
        self._closed = True
        loop = self._loop
        thread = self._thread
        if loop is not None:
            try:
                loop.call_soon_threadsafe(loop.stop)
            except RuntimeError:
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=5.0)
        if loop is not None:
            try:
                loop.close()
            except Exception:
                pass
        self._loop = None
        self._thread = None

    @property
    def capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_name="temporal",
            durable=True,
            notes=("Temporal Python SDK client; one workflow per (workflow_id, attempt_id) with "
                   "durable timer/approval/timer; server-side idempotency via deterministic "
                   "idempotency-claim workflow + run workflow memo + "
                   "WorkflowIDReusePolicy.REJECT_DUPLICATE; approval decision durable in "
                   "workflow result envelope / failure details"),
        )

    # -- helpers -----------------------------------------------------------
    def _physical_id(self, workflow_id: str, attempt_id: str) -> str:
        return f"{self._prefix}:{workflow_id}:{attempt_id}"

    def _timer_physical_id(self, timer_id: str) -> str:
        return f"{self._prefix}-timer:{timer_id}"

    def _idempotency_physical_id(self, idempotency_key: str) -> str:
        digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
        return f"{self._prefix}-idem:{digest}"

    def _validate_ids(self, workflow_id: Any, attempt_id: Any) -> tuple[str, str]:
        return _require_text("workflow_id", workflow_id), _require_text("attempt_id", attempt_id)

    async def _query_soft(self, handle: Any, name: str, timeout: float = 2.0) -> Any:
        try:
            return await asyncio.wait_for(handle.query(name), timeout=timeout)
        except Exception:
            return None

    async def _memo_dict(self, desc: Any) -> dict[str, Any]:
        """Decode Temporal memo across SDK shapes (async method in 1.38, attr in fakes)."""
        memo = getattr(desc, "memo", None)
        if memo is None:
            return {}
        if callable(memo):
            try:
                memo = memo()
            except Exception:
                return {}
        if inspect.isawaitable(memo):
            try:
                memo = await memo
            except Exception:
                return {}
        if isinstance(memo, Mapping):
            return dict(memo)
        return {}

    async def _describe(self, handle: Any, workflow_id: str, attempt_id: str) -> Any:
        try:
            return await handle.describe()
        except Exception as exc:
            if _is_not_found(exc):
                raise EngineNotFoundError(
                    f"unknown execution workflow_id={workflow_id!r} attempt_id={attempt_id!r}"
                ) from exc
            raise EngineError(f"failed to describe execution: {_format_exception(exc)}") from exc

    async def _build_record(
        self,
        workflow_id: str,
        attempt_id: str,
        handle: Any,
        *,
        desc: Any = None,
        known_result: Any = _UNSET,
        known_error: Any = _UNSET,
        known_approval: Mapping[str, Any] | None = None,
    ) -> ExecutionRecord:
        if desc is None:
            desc = await self._describe(handle, workflow_id, attempt_id)
        raw = _status_name(getattr(desc, "status", None))
        approval_decision: str | None = None
        if raw in ("RUNNING", "PAUSED"):
            phase_value = await self._query_soft(handle, "phase")
            phase = phase_value if isinstance(phase_value, str) else None
            status = "waiting_approval" if phase == "waiting_approval" else "running"
        elif raw == "COMPLETED":
            status, phase = "completed", "completed"
        elif raw == "FAILED":
            status, phase = "failed", "failed"
        elif raw == "CANCELED":
            status, phase = "canceled", "canceled"
        elif raw == "TIMED_OUT":
            status, phase = "timed_out", "timed_out"
        elif raw == "TERMINATED":
            status, phase = "failed", "terminated"
        else:
            raise EngineError(f"unsupported Temporal workflow status: {raw!r}")
        cached_spec = self._specs.get((workflow_id, attempt_id))
        ask_approval = (
            raw in ("RUNNING", "PAUSED")
            or status in ("failed", "timed_out")
            or (cached_spec is not None and cached_spec.approval_required)
        )
        if ask_approval:
            approval_state = await self._query_soft(handle, "approval_state")
            if isinstance(approval_state, Mapping):
                decision = approval_state.get("decision")
                if decision in ("approved", "rejected"):
                    approval_decision = decision
        memo = await self._memo_dict(desc)
        submission_fp = None
        if isinstance(memo, Mapping):
            candidate_fp = memo.get("aihub_spec_fingerprint")
            if isinstance(candidate_fp, str):
                submission_fp = candidate_fp
        start_ts = _to_timestamp(getattr(desc, "start_time", None))
        close_ts = _to_timestamp(getattr(desc, "close_time", None))
        result_obj: Mapping[str, Any] | None = None
        error: str | None = None
        if status == "completed":
            if known_result is not _UNSET:
                value = known_result
            else:
                try:
                    value = await handle.result()
                except Exception as exc:
                    value = None
                    error = _format_exception(exc)
                    meta = _approval_meta_from_exception(exc)
                    if meta.get("decision") in ("approved", "rejected"):
                        approval_decision = meta["decision"]
            if error is None:
                value, envelope = _extract_run_envelope(value)
                if envelope is not None:
                    envelope_decision = envelope.get("approval_decision")
                    if envelope_decision in ("approved", "rejected"):
                        approval_decision = envelope_decision
                if value is not None:
                    if isinstance(value, Mapping):
                        result_obj = dict(value)
                    else:
                        result_obj = {"value": value}
                else:
                    result_obj = {}
        elif status in ("failed", "canceled", "timed_out"):
            if known_error is not _UNSET:
                error = known_error
                if known_approval is not None:
                    meta = dict(known_approval)
                else:
                    meta = {}
            else:
                try:
                    await handle.result()
                    meta = {}
                except Exception as exc:
                    error = _format_exception(exc)
                    meta = _approval_meta_from_exception(exc)
            if meta.get("decision") in ("approved", "rejected"):
                approval_decision = meta["decision"]
            if error is None:
                if status == "timed_out":
                    error = "deadline_exceeded"
                elif status == "canceled":
                    error = "canceled"
                elif phase == "terminated":
                    error = "workflow_terminated"
                else:
                    error = "workflow_failed"
        timer_fired = bool(
            cached_spec is not None
            and cached_spec.timer_seconds is not None
            and phase in ("executing", "completed")
        )
        return ExecutionRecord(
            workflow_id=workflow_id,
            attempt_id=attempt_id,
            execution_id=str(getattr(desc, "run_id", None) or "unknown"),
            status=status,
            phase=phase,
            submission_fingerprint=submission_fp,
            submitted_at_unix_s=start_ts,
            updated_at_unix_s=close_ts or start_ts,
            result=result_obj,
            error=error,
            approval_decision=approval_decision,
            timer_fired=timer_fired,
            cancellation_requested=(status == "canceled"),
        )

    async def _timer_from_handle(
        self, timer_id: str, handle: Any, *, desc: Any = None, now: float | None = None
    ) -> TimerRecord:
        if desc is None:
            desc = await handle.describe()
        memo = await self._memo_dict(desc)
        if "aihub_duration_s" not in memo:
            raise EngineError("timer workflow is missing aihub_duration_s memo")
        duration = float(memo["aihub_duration_s"])
        raw = _status_name(getattr(desc, "status", None))
        start_ts = _to_timestamp(getattr(desc, "start_time", None))
        if start_ts is None:
            start_ts = float(now if now is not None else self._clock())
        close_ts = _to_timestamp(getattr(desc, "close_time", None))
        error: str | None = None
        if raw == "COMPLETED":
            state = "fired"
            fired_at: float | None = close_ts if close_ts is not None else start_ts + duration
        elif raw in ("RUNNING", "PAUSED"):
            state = "pending"
            fired_at = None
        elif raw == "CANCELED":
            state = "canceled"
            fired_at = None
        elif raw in ("FAILED", "TERMINATED", "TIMED_OUT"):
            state = "failed"
            fired_at = None
            error = f"timer_workflow_{raw.lower()}"
        else:
            raise EngineError(f"unsupported Temporal timer status: {raw!r}")
        if state == "fired" and fired_at is not None and fired_at < start_ts:
            fired_at = start_ts
        return TimerRecord(
            timer_id=timer_id,
            duration_s=duration,
            state=state,
            created_at_unix_s=start_ts,
            due_at_unix_s=start_ts + duration,
            fired_at_unix_s=fired_at,
            error=error,
        )

    # -- worker ------------------------------------------------------------
    def start_worker(
        self,
        step_handler: Callable[[dict[str, Any]], Any],
        *,
        task_queue: str | None = None,
        workflows: list[Any] | None = None,
    ) -> TemporalWorkerHandle:
        """Start a Temporal worker running the run, timer and idempotency-claim workflows."""
        if _temporal_workflow is None:
            raise EngineUnavailableError(
                "temporalio is not installed in this Python; use the Temporal Python 3.12 venv"
            )
        if self._closed:
            raise EngineUnavailableError("engine is closed")
        queue = task_queue or self._task_queue
        _require_text("task_queue", queue)
        if workflows is not None:
            workflow_list = list(workflows)
        else:
            workflow_list = [AihubRunWorkflow, AihubTimerWorkflow]
        if (
            AihubIdempotencyClaimWorkflow is not None
            and AihubIdempotencyClaimWorkflow not in workflow_list
        ):
            workflow_list.append(AihubIdempotencyClaimWorkflow)
        activity_fn = make_step_activity(step_handler)
        client = self._client

        async def _start() -> tuple[asyncio.Task[Any], asyncio.Event]:
            from temporalio.worker import Worker

            worker = Worker(
                client,
                task_queue=queue,
                workflows=workflow_list,
                activities=[activity_fn],
            )
            stop_event = asyncio.Event()
            ready_event = asyncio.Event()

            async def _main() -> None:
                async with worker:
                    ready_event.set()
                    await stop_event.wait()

            task = asyncio.create_task(_main())
            ready_wait = asyncio.create_task(ready_event.wait())
            try:
                done, _ = await asyncio.wait(
                    {task, ready_wait},
                    timeout=15.0,
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                if not ready_wait.done():
                    ready_wait.cancel()
            if task in done:
                exc = task.exception() if not task.cancelled() else None
                raise EngineError(
                    f"Temporal worker failed to start: {_format_exception(exc) if exc else 'exited'}"
                )
            if not ready_event.is_set():
                task.cancel()
                raise EngineError("timed out waiting for Temporal worker to start")
            return task, stop_event

        task, stop_event = self._run(_start(), timeout=20.0)
        handle = TemporalWorkerHandle(self, task, stop_event, queue)
        self._workers.append(handle)
        return handle

    # -- SPI ---------------------------------------------------------------
    def submit_workflow(self, spec: WorkflowSpec) -> SubmissionResult:
        if not isinstance(spec, WorkflowSpec):
            raise EngineValidationError("spec must be a WorkflowSpec")
        key = (spec.workflow_id, spec.attempt_id)
        fingerprint = spec.fingerprint
        for existing_key, existing_spec in self._specs.items():
            if existing_spec.idempotency_key == spec.idempotency_key:
                if existing_key != key or existing_spec.fingerprint != fingerprint:
                    raise EngineConflictError(
                        "idempotency_key already bound to a different submission: "
                        f"{spec.idempotency_key!r}"
                    )
        if key in self._specs:
            existing_spec = self._specs[key]
            if existing_spec.fingerprint != fingerprint:
                raise EngineConflictError(
                    f"submission key {key!r} already exists with a different spec/fingerprint"
                )
            record = self.query(spec.workflow_id, spec.attempt_id)
            return SubmissionResult(record=record, deduplicated=True)
        return self._run(self._submit_async(spec))

    async def _ensure_idempotency_claim(self, spec: WorkflowSpec) -> None:
        """Durably bind ``idempotency_key`` to one (workflow_id, attempt_id, fingerprint).

        A deterministic claim workflow keyed by the key hash is started with
        REJECT_DUPLICATE before the run workflow. Any fresh engine instance that
        already sees the claim reads its memo and fails closed with
        EngineConflictError if the key is bound to another workflow/attempt or a
        different spec fingerprint. Temporal retention bounds this registry exactly
        like it bounds run-workflow ID dedup.
        """
        physical = self._idempotency_physical_id(spec.idempotency_key)
        memo = {
            "aihub_kind": "idempotency_claim",
            "aihub_idempotency_key": spec.idempotency_key,
            "aihub_workflow_id": spec.workflow_id,
            "aihub_attempt_id": spec.attempt_id,
            "aihub_spec_fingerprint": spec.fingerprint,
        }
        payload = {
            "idempotency_key": spec.idempotency_key,
            "workflow_id": spec.workflow_id,
            "attempt_id": spec.attempt_id,
            "spec_fingerprint": spec.fingerprint,
        }
        kwargs: dict[str, Any] = {
            "id": physical,
            "task_queue": spec.task_queue,
            "memo": memo,
        }
        if _TemporalWorkflowIDReusePolicy is not None:
            kwargs["id_reuse_policy"] = _TemporalWorkflowIDReusePolicy.REJECT_DUPLICATE
        try:
            await self._client.start_workflow(
                self._idempotency_workflow_type, payload, **kwargs
            )
        except Exception as exc:
            if not _is_already_started(exc):
                raise EngineError(
                    f"failed to record idempotency claim for {spec.idempotency_key!r}: "
                    f"{_format_exception(exc)}"
                ) from exc
            handle = self._client.get_workflow_handle(physical)
            try:
                desc = await handle.describe()
            except Exception as desc_exc:
                if _is_not_found(desc_exc):
                    raise EngineError(
                        f"idempotency claim {physical!r} reported already-started but is not found"
                    ) from desc_exc
                raise EngineError(
                    f"failed to describe idempotency claim {physical!r}: "
                    f"{_format_exception(desc_exc)}"
                ) from desc_exc
            existing = await self._memo_dict(desc)
            existing_key = existing.get("aihub_idempotency_key")
            existing_wf = existing.get("aihub_workflow_id")
            existing_attempt = existing.get("aihub_attempt_id")
            existing_fp = existing.get("aihub_spec_fingerprint")
            if (
                existing_key != spec.idempotency_key
                or existing_wf != spec.workflow_id
                or existing_attempt != spec.attempt_id
            ):
                raise EngineConflictError(
                    "idempotency_key already bound to a different submission: "
                    f"{spec.idempotency_key!r} (existing workflow_id={existing_wf!r} "
                    f"attempt_id={existing_attempt!r})"
                ) from exc
            if existing_fp != spec.fingerprint:
                raise EngineConflictError(
                    f"idempotency_key {spec.idempotency_key!r} already bound to a "
                    "different spec/fingerprint"
                ) from exc

    async def _submit_async(self, spec: WorkflowSpec) -> SubmissionResult:
        key = (spec.workflow_id, spec.attempt_id)
        physical = self._physical_id(spec.workflow_id, spec.attempt_id)
        run_handle = self._client.get_workflow_handle(physical)
        existing_desc = None
        try:
            existing_desc = await run_handle.describe()
        except Exception as exc:
            if not _is_not_found(exc):
                raise EngineError(
                    f"failed to describe execution {physical!r}: {_format_exception(exc)}"
                ) from exc
        if existing_desc is not None:
            memo_existing = await self._memo_dict(existing_desc)
            existing_fp = memo_existing.get("aihub_spec_fingerprint")
            if existing_fp != spec.fingerprint:
                raise EngineConflictError(
                    f"execution {physical!r} already exists with a different spec fingerprint"
                )
            await self._ensure_idempotency_claim(spec)
            self._specs[key] = spec
            record = await self._build_record(
                spec.workflow_id, spec.attempt_id, run_handle, desc=existing_desc
            )
            return SubmissionResult(record=record, deduplicated=True)
        await self._ensure_idempotency_claim(spec)
        memo = {
            "aihub_workflow_id": spec.workflow_id,
            "aihub_attempt_id": spec.attempt_id,
            "aihub_idempotency_key": spec.idempotency_key,
            "aihub_spec_fingerprint": spec.fingerprint,
        }
        kwargs: dict[str, Any] = {
            "id": physical,
            "task_queue": spec.task_queue,
            "memo": memo,
        }
        if spec.deadline_seconds is not None:
            kwargs["execution_timeout"] = timedelta(seconds=float(spec.deadline_seconds))
        if _TemporalWorkflowIDReusePolicy is not None:
            kwargs["id_reuse_policy"] = _TemporalWorkflowIDReusePolicy.REJECT_DUPLICATE
        try:
            handle = await self._client.start_workflow(
                self._workflow_type, spec.to_dict(), **kwargs
            )
        except Exception as exc:
            if _is_already_started(exc):
                handle = self._client.get_workflow_handle(physical)
                desc = await self._describe(handle, spec.workflow_id, spec.attempt_id)
                memo_existing = await self._memo_dict(desc)
                existing_fp = memo_existing.get("aihub_spec_fingerprint")
                if existing_fp != spec.fingerprint:
                    raise EngineConflictError(
                        f"execution {physical!r} already exists with a different spec fingerprint"
                    ) from exc
                self._specs[key] = spec
                record = await self._build_record(
                    spec.workflow_id, spec.attempt_id, handle, desc=desc
                )
                return SubmissionResult(record=record, deduplicated=True)
            raise EngineError(
                f"failed to start workflow {physical!r}: {_format_exception(exc)}"
            ) from exc
        self._specs[key] = spec
        desc = await self._describe(handle, spec.workflow_id, spec.attempt_id)
        record = await self._build_record(
            spec.workflow_id, spec.attempt_id, handle, desc=desc
        )
        return SubmissionResult(record=record, deduplicated=False)

    def query(self, workflow_id: str, attempt_id: str) -> ExecutionRecord:
        wf, attempt = self._validate_ids(workflow_id, attempt_id)
        return self._run(self._query_async(wf, attempt))

    async def _query_async(self, workflow_id: str, attempt_id: str) -> ExecutionRecord:
        handle = self._client.get_workflow_handle(
            self._physical_id(workflow_id, attempt_id)
        )
        desc = await self._describe(handle, workflow_id, attempt_id)
        return await self._build_record(workflow_id, attempt_id, handle, desc=desc)

    def await_result(
        self, workflow_id: str, attempt_id: str, timeout_s: float | None = None
    ) -> ExecutionRecord:
        wf, attempt = self._validate_ids(workflow_id, attempt_id)
        if timeout_s is not None:
            timeout_s = _require_number("timeout_s", timeout_s)
        outer = None if timeout_s is None else timeout_s + 10.0
        return self._run(self._await_result_async(wf, attempt, timeout_s), timeout=outer)

    async def _await_result_async(
        self, workflow_id: str, attempt_id: str, timeout_s: float | None
    ) -> ExecutionRecord:
        handle = self._client.get_workflow_handle(
            self._physical_id(workflow_id, attempt_id)
        )
        desc = await self._describe(handle, workflow_id, attempt_id)
        try:
            if timeout_s is None:
                value = await handle.result()
            else:
                value = await asyncio.wait_for(handle.result(), timeout=timeout_s)
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise EngineTimeoutError(
                f"execution workflow_id={workflow_id!r} attempt_id={attempt_id!r} did not "
                f"become terminal within {timeout_s}s"
            ) from exc
        except Exception as exc:
            desc = await self._describe(handle, workflow_id, attempt_id)
            record = await self._build_record(
                workflow_id,
                attempt_id,
                handle,
                desc=desc,
                known_error=_format_exception(exc),
                known_approval=_approval_meta_from_exception(exc),
            )
            if record.is_terminal:
                return record
            raise EngineError(
                f"await_result failed while execution still running: {_format_exception(exc)}"
            ) from exc
        desc = await self._describe(handle, workflow_id, attempt_id)
        return await self._build_record(
            workflow_id, attempt_id, handle, desc=desc, known_result=value
        )

    def signal_approval(
        self, workflow_id: str, attempt_id: str, decision: ApprovalDecision
    ) -> ExecutionRecord:
        if not isinstance(decision, ApprovalDecision):
            raise EngineValidationError("decision must be an ApprovalDecision")
        wf, attempt = self._validate_ids(workflow_id, attempt_id)
        key = (wf, attempt)
        cached = self._specs.get(key)
        if cached is not None:
            if not cached.approval_required:
                raise EngineValidationError("workflow spec does not require approval")
            if decision.approval_key != cached.approval_key:
                raise EngineValidationError(
                    f"approval_key mismatch: expected {cached.approval_key!r}, "
                    f"got {decision.approval_key!r}"
                )
            if decision.action_fingerprint != cached.approval_digest:
                raise EngineValidationError(
                    "action_fingerprint does not match the spec approval_digest"
                )
        existing = self._signals.get(key)
        if existing is not None:
            if (
                existing.decision != decision.decision
                or existing.action_fingerprint != decision.action_fingerprint
                or existing.approval_key != decision.approval_key
            ):
                raise EngineConflictError(
                    f"conflicting approval decision for {key!r}: already "
                    f"{existing.decision!r}, got {decision.decision!r}"
                )
            return self.query(wf, attempt)
        return self._run(self._signal_async(wf, attempt, decision))

    @staticmethod
    def _terminal_signal_result(
        workflow_id: str,
        attempt_id: str,
        record: ExecutionRecord,
        decision: ApprovalDecision,
    ) -> ExecutionRecord:
        if record.approval_decision == decision.decision:
            return record
        if record.approval_decision is not None or "approval_conflict" in (record.error or ""):
            raise EngineConflictError(
                f"conflicting approval decision for {(workflow_id, attempt_id)!r}: "
                f"durable decision {record.approval_decision!r}, got {decision.decision!r}"
            )
        raise EngineStateError(
            f"cannot signal approval for terminal execution (status={record.status})"
        )

    async def _signal_async(
        self, workflow_id: str, attempt_id: str, decision: ApprovalDecision
    ) -> ExecutionRecord:
        handle = self._client.get_workflow_handle(
            self._physical_id(workflow_id, attempt_id)
        )
        desc = await self._describe(handle, workflow_id, attempt_id)
        record = await self._build_record(workflow_id, attempt_id, handle, desc=desc)
        if record.is_terminal:
            return self._terminal_signal_result(workflow_id, attempt_id, record, decision)
        try:
            await handle.signal("approval", decision.to_dict())
        except Exception as exc:
            if not _is_not_found(exc):
                raise EngineError(f"failed to signal approval: {_format_exception(exc)}") from exc
            try:
                desc2 = await handle.describe()
                record2 = await self._build_record(
                    workflow_id, attempt_id, handle, desc=desc2
                )
            except Exception:
                raise EngineNotFoundError(
                    f"unknown execution workflow_id={workflow_id!r} attempt_id={attempt_id!r}"
                ) from exc
            if record2.is_terminal:
                return self._terminal_signal_result(
                    workflow_id, attempt_id, record2, decision
                )
            raise EngineNotFoundError(
                f"unknown execution workflow_id={workflow_id!r} attempt_id={attempt_id!r}"
            ) from exc
        self._signals[(workflow_id, attempt_id)] = decision
        deadline = time.monotonic() + 2.0
        while True:
            state = await self._query_soft(handle, "approval_state", timeout=0.5)
            if isinstance(state, Mapping):
                if state.get("conflict") is not None:
                    raise EngineConflictError(
                        f"conflicting approval decision for {(workflow_id, attempt_id)!r}: "
                        f"{state.get('conflict')!r}"
                    )
                if state.get("decision") in ("approved", "rejected"):
                    break
            else:
                try:
                    desc_now = await handle.describe()
                except Exception:
                    desc_now = None
                if desc_now is not None and _status_name(
                    getattr(desc_now, "status", None)
                ) not in ("RUNNING", "PAUSED"):
                    break
            if time.monotonic() >= deadline:
                break
            await asyncio.sleep(0.05)
        desc = await self._describe(handle, workflow_id, attempt_id)
        record = await self._build_record(workflow_id, attempt_id, handle, desc=desc)
        if record.is_terminal:
            return self._terminal_signal_result(workflow_id, attempt_id, record, decision)
        return record

    def cancel(self, workflow_id: str, attempt_id: str, reason: str = "") -> CancelResult:
        if not isinstance(reason, str):
            raise EngineValidationError("reason must be a string")
        wf, attempt = self._validate_ids(workflow_id, attempt_id)
        return self._run(self._cancel_async(wf, attempt, reason))

    async def _cancel_async(
        self, workflow_id: str, attempt_id: str, reason: str
    ) -> CancelResult:
        handle = self._client.get_workflow_handle(
            self._physical_id(workflow_id, attempt_id)
        )
        desc = await self._describe(handle, workflow_id, attempt_id)
        record = await self._build_record(workflow_id, attempt_id, handle, desc=desc)
        if record.is_terminal:
            return CancelResult(workflow_id, attempt_id, False, True, record)
        try:
            await handle.cancel()
        except Exception as exc:
            if _is_not_found(exc):
                raise EngineNotFoundError(
                    f"unknown execution workflow_id={workflow_id!r} attempt_id={attempt_id!r}"
                ) from exc
            try:
                desc2 = await handle.describe()
                record2 = await self._build_record(
                    workflow_id, attempt_id, handle, desc=desc2
                )
            except Exception:
                record2 = record
            if record2.is_terminal:
                return CancelResult(workflow_id, attempt_id, False, True, record2)
            raise EngineError(f"failed to cancel execution: {_format_exception(exc)}") from exc
        try:
            desc2 = await handle.describe()
            record2 = await self._build_record(workflow_id, attempt_id, handle, desc=desc2)
        except Exception:
            record2 = record
        return CancelResult(workflow_id, attempt_id, True, False, record2)

    def start_timer(self, timer_id: str, duration_s: float) -> TimerRecord:
        timer = _require_text("timer_id", timer_id)
        duration = _require_number("duration_s", duration_s)
        return self._run(self._start_timer_async(timer, duration))

    async def _start_timer_async(self, timer_id: str, duration: float) -> TimerRecord:
        physical = self._timer_physical_id(timer_id)
        now = float(self._clock())
        fingerprint = compute_fingerprint(
            {"kind": "aihub.timer.v1", "timer_id": timer_id, "duration_s": duration}
        )
        memo = {
            "aihub_kind": "timer",
            "aihub_timer_id": timer_id,
            "aihub_duration_s": duration,
            "aihub_timer_fingerprint": fingerprint,
        }
        kwargs: dict[str, Any] = {"id": physical, "task_queue": self._task_queue, "memo": memo}
        if _TemporalWorkflowIDReusePolicy is not None:
            kwargs["id_reuse_policy"] = _TemporalWorkflowIDReusePolicy.REJECT_DUPLICATE
        try:
            handle = await self._client.start_workflow(
                self._timer_workflow_type,
                {"timer_id": timer_id, "duration_s": duration},
                **kwargs,
            )
        except Exception as exc:
            if not _is_already_started(exc):
                raise EngineError(
                    f"failed to start timer {timer_id!r}: {_format_exception(exc)}"
                ) from exc
            handle = self._client.get_workflow_handle(physical)
            try:
                desc = await handle.describe()
            except Exception as desc_exc:
                if _is_not_found(desc_exc):
                    raise EngineError(
                        f"timer {timer_id!r} reported already-started but is not found"
                    ) from desc_exc
                raise EngineError(
                    f"failed to describe timer {timer_id!r}: {_format_exception(desc_exc)}"
                ) from desc_exc
            memo_existing = await self._memo_dict(desc)
            existing_fp = memo_existing.get("aihub_timer_fingerprint")
            if existing_fp != fingerprint:
                raise EngineConflictError(
                    f"timer_id {timer_id!r} already exists with different duration"
                ) from exc
            return await self._timer_from_handle(timer_id, handle, desc=desc, now=now)
        try:
            desc = await handle.describe()
            return await self._timer_from_handle(timer_id, handle, desc=desc, now=now)
        except Exception:
            return TimerRecord(
                timer_id=timer_id,
                duration_s=duration,
                state="pending",
                created_at_unix_s=now,
                due_at_unix_s=now + duration,
            )

    def await_timer(self, timer_id: str, timeout_s: float | None = None) -> TimerRecord:
        timer = _require_text("timer_id", timer_id)
        if timeout_s is not None:
            timeout_s = _require_number("timeout_s", timeout_s)
        outer = None if timeout_s is None else timeout_s + 10.0
        return self._run(self._await_timer_async(timer, timeout_s), timeout=outer)

    async def _await_timer_async(
        self, timer_id: str, timeout_s: float | None
    ) -> TimerRecord:
        physical = self._timer_physical_id(timer_id)
        handle = self._client.get_workflow_handle(physical)
        try:
            desc = await handle.describe()
        except Exception as exc:
            if _is_not_found(exc):
                raise EngineNotFoundError(f"unknown timer_id {timer_id!r}") from exc
            raise EngineError(f"failed to describe timer {timer_id!r}: {_format_exception(exc)}") from exc
        raw = _status_name(getattr(desc, "status", None))
        now = float(self._clock())
        if raw not in ("RUNNING", "PAUSED"):
            return await self._timer_from_handle(timer_id, handle, desc=desc, now=now)
        try:
            if timeout_s is None:
                await handle.result()
            else:
                await asyncio.wait_for(handle.result(), timeout=timeout_s)
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise EngineTimeoutError(
                f"timer {timer_id!r} did not fire within {timeout_s}s"
            ) from exc
        except Exception as exc:
            try:
                desc = await handle.describe()
            except Exception as desc_exc:
                if _is_not_found(desc_exc):
                    raise EngineNotFoundError(f"unknown timer_id {timer_id!r}") from desc_exc
                raise EngineError(
                    f"failed to describe timer {timer_id!r}: {_format_exception(desc_exc)}"
                ) from desc_exc
            record = await self._timer_from_handle(timer_id, handle, desc=desc, now=now)
            if record.state in ("failed", "canceled"):
                return record
            raise EngineError(f"failed to await timer {timer_id!r}: {_format_exception(exc)}") from exc
        desc = await handle.describe()
        return await self._timer_from_handle(timer_id, handle, desc=desc, now=now)

    def retry(
        self,
        workflow_id: str,
        previous_attempt_id: str,
        *,
        reason: str = "",
        max_attempts: int | None = None,
        spec: WorkflowSpec | None = None,
    ) -> SubmissionResult:
        if not isinstance(reason, str):
            raise EngineValidationError("reason must be a string")
        if max_attempts is not None:
            if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
                raise EngineValidationError("max_attempts must be an integer >= 1")
        wf, prev_attempt = self._validate_ids(workflow_id, previous_attempt_id)
        prev_record = self.query(wf, prev_attempt)
        if not prev_record.is_terminal:
            raise EngineStateError(
                f"cannot retry non-terminal execution (status={prev_record.status})"
            )
        if prev_record.status not in ("failed", "timed_out"):
            raise EngineStateError(
                f"retry is only allowed after failed/timed_out; status={prev_record.status}"
            )
        if spec is not None:
            if not isinstance(spec, WorkflowSpec):
                raise EngineValidationError("spec must be a WorkflowSpec")
            if spec.workflow_id != wf:
                raise EngineValidationError("explicit retry spec must match workflow_id")
            if spec.attempt_id == prev_attempt:
                raise EngineValidationError("explicit retry spec must use a new attempt_id")
            candidate_attempt = spec.attempt_id
            candidate_spec = spec
        else:
            prev_spec = self._specs.get((wf, prev_attempt))
            if prev_spec is None:
                raise EngineStateError(
                    "previous WorkflowSpec is not cached in this engine instance; pass "
                    "spec= reconstructed from durable control-plane records"
                )
            candidate_attempt = next_attempt_id(prev_attempt)
            candidate_spec = derive_retry_spec(
                prev_spec, new_attempt_id=candidate_attempt, reason=reason
            )
        if max_attempts is not None and attempt_index(candidate_attempt) > max_attempts:
            raise EngineStateError(
                f"retry limit exceeded: attempt {candidate_attempt!r} index "
                f"{attempt_index(candidate_attempt)} > max_attempts={max_attempts}"
            )
        return self.submit_workflow(candidate_spec)

    def resume(self, workflow_id: str, attempt_id: str) -> SubmissionResult:
        wf, attempt = self._validate_ids(workflow_id, attempt_id)
        return self._run(self._resume_async(wf, attempt))

    async def _resume_async(self, workflow_id: str, attempt_id: str) -> SubmissionResult:
        handle = self._client.get_workflow_handle(
            self._physical_id(workflow_id, attempt_id)
        )
        desc = await self._describe(handle, workflow_id, attempt_id)
        record = await self._build_record(workflow_id, attempt_id, handle, desc=desc)
        return SubmissionResult(record=record, deduplicated=True)

    def recover(self, *, prefix: str | None = None) -> RecoveryReport:
        if prefix is not None and not isinstance(prefix, str):
            raise EngineValidationError("prefix must be a string or None")
        return self._run(self._recover_async(prefix))

    async def _collect_workflows(self, query: str | None) -> list[Any]:
        result = self._client.list_workflows(query)
        items: list[Any] = []
        if hasattr(result, "__aiter__"):
            async for item in result:
                items.append(item)
        else:
            if inspect.isawaitable(result):
                result = await result
            for item in result:
                items.append(item)
        return items

    async def _recover_async(self, prefix: str | None) -> RecoveryReport:
        search_prefix = f"{self._prefix}:"
        try:
            infos = await self._collect_workflows('ExecutionStatus = "Running"')
        except Exception:
            try:
                infos = await self._collect_workflows(None)
            except Exception as exc:
                raise EngineError(
                    f"failed to list Temporal workflows for recovery: {_format_exception(exc)}"
                ) from exc
        recovered: list[ExecutionRecord] = []
        notes: list[str] = []
        for info in infos:
            if isinstance(info, Mapping):
                physical = info.get("id")
            else:
                physical = getattr(info, "id", None)
            if not isinstance(physical, str) or not physical.startswith(search_prefix):
                continue
            handle = self._client.get_workflow_handle(physical)
            try:
                desc = await handle.describe()
            except Exception as exc:
                notes.append(f"describe failed for {physical}: {_format_exception(exc)}")
                continue
            memo = await self._memo_dict(desc)
            wf = memo.get("aihub_workflow_id")
            attempt = memo.get("aihub_attempt_id")
            if not isinstance(wf, str) or not isinstance(attempt, str):
                rest = physical[len(search_prefix):]
                if ":" not in rest:
                    notes.append(f"cannot map physical workflow id {physical!r} to logical ids")
                    continue
                wf, attempt = rest.rsplit(":", 1)
            if prefix is not None and not wf.startswith(prefix):
                continue
            try:
                record = await self._build_record(wf, attempt, handle, desc=desc)
            except Exception as exc:
                notes.append(f"record build failed for {physical}: {_format_exception(exc)}")
                continue
            if not record.is_terminal:
                recovered.append(record)
        return RecoveryReport(recovered=tuple(recovered), terminal=(), notes=tuple(notes))


__all__ = [
    "DEFAULT_TASK_QUEUE",
    "DEFAULT_WORKFLOW_ID_PREFIX",
    "IDEMPOTENCY_CLAIM_WORKFLOW_TYPE",
    "STEP_ACTIVITY_NAME",
    "TIMER_WORKFLOW_TYPE",
    "WORKFLOW_TYPE",
    "AihubIdempotencyClaimWorkflow",
    "AihubRunWorkflow",
    "AihubTimerWorkflow",
    "TemporalExecutionEngine",
    "TemporalWorkerHandle",
    "make_step_activity",
]
